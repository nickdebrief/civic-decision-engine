"""Synthetic SQLite verification for S84-R5 disclosure decisions."""
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from api.mbox_disclosure import complete_disclosure_allowed, record_decision

I = 'a'*64
D = 'b'*64
P = 'c'*64

class DisclosureDecisionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name)/'records.db'
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute('CREATE TABLE document_lifecycle_decision_events (id INTEGER PRIMARY KEY, intake_id TEXT, decision_sequence INTEGER, decision_key TEXT, new_status TEXT, sha256_hash TEXT)')
            conn.execute('INSERT INTO document_lifecycle_decision_events VALUES (1,?,1,?,?,?)', (I,P,'published',D))
        self.item = {'intake_id':I,'sha256_hash':D,'status':'published'}

    def decision(self, action='grant_complete', correspondence=True, attachments=True):
        record_decision(self.db,intake_id=I,source_sha256=D,publication_decision_key=P,action=action,actor='synthetic_admin',actor_role='admin',rationale='synthetic decision',includes_correspondence=correspondence,includes_attachments=attachments)

    def test_grant_and_withdrawal(self):
        self.assertFalse(complete_disclosure_allowed(self.item,self.db))
        self.decision()
        self.assertTrue(complete_disclosure_allowed(self.item,self.db))
        self.decision('withdraw',False,False)
        self.assertFalse(complete_disclosure_allowed(self.item,self.db))

    def test_incomplete_grant_is_rejected_without_state_change(self):
        with self.assertRaisesRegex(ValueError,'scope_incomplete'):
            self.decision(attachments=False)
        self.assertFalse(complete_disclosure_allowed(self.item,self.db))

    def test_archival_and_new_publication_invalidate_prior_grant(self):
        self.decision()
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute('INSERT INTO document_lifecycle_decision_events VALUES (2,?,2,?,?,?)',(I,'d'*64,'archived',D))
        self.assertFalse(complete_disclosure_allowed(self.item,self.db))
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute('INSERT INTO document_lifecycle_decision_events VALUES (3,?,3,?,?,?)',(I,'e'*64,'published',D))
        self.assertFalse(complete_disclosure_allowed(self.item,self.db))
        with self.assertRaisesRegex(ValueError,'publication_stale'):
            self.decision()

    def test_invalid_identity_and_missing_database_fail_closed(self):
        self.assertFalse(complete_disclosure_allowed(self.item, self.db.parent/'missing'))
        self.decision()
        self.assertFalse(complete_disclosure_allowed({**self.item,'sha256_hash':'0'*64},self.db))
        self.assertFalse(complete_disclosure_allowed({**self.item,'status':'archived'},self.db))

    def test_decision_history_cannot_be_updated_or_deleted(self):
        self.decision()
        conn = sqlite3.connect(self.db)
        self.addCleanup(conn.close)
        for statement in ("UPDATE mbox_disclosure_decisions SET action='withdraw'", "DELETE FROM mbox_disclosure_decisions"):
            with self.assertRaisesRegex(sqlite3.IntegrityError, 'append_only'):
                conn.execute(statement)
        self.assertTrue(complete_disclosure_allowed(self.item, self.db))

    def test_public_file_boundary_honours_bound_grant_and_withdrawal(self):
        from unittest.mock import patch
        from api import document_intake
        item = {**self.item, 'document_type':'mbox'}
        self.decision()
        with patch.object(document_intake, 'load_published_document', return_value=item), patch.object(document_intake, 'intake_document_file', return_value=(Path('/synthetic'), item)), patch.dict('os.environ', {'RECORDS_DB_PATH':str(self.db)}):
            self.assertEqual(document_intake.published_document_file(I)[0],Path('/synthetic'))
            self.decision('withdraw',False,False)
            with self.assertRaisesRegex(ValueError,'disclosure_not_authorized'):
                document_intake.published_document_file(I)

    def test_stale_confirmation_and_failed_insert_are_atomic(self):
        self.decision()
        with self.assertRaisesRegex(ValueError, 'decision_stale'):
            record_decision(self.db,intake_id=I,source_sha256=D,publication_decision_key=P,action='withdraw',actor='admin',actor_role='admin',rationale='stale',includes_correspondence=False,includes_attachments=False,expected_latest_id=0)
        self.assertTrue(complete_disclosure_allowed(self.item,self.db))
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute("CREATE TRIGGER synthetic_abort BEFORE INSERT ON mbox_disclosure_decisions BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.decision('withdraw',False,False)
        self.assertTrue(complete_disclosure_allowed(self.item,self.db))
        with closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM mbox_disclosure_decisions').fetchone()[0],1)

    def test_malformed_database_decision_fails_closed(self):
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute("CREATE TABLE mbox_disclosure_decisions (id INTEGER PRIMARY KEY, intake_id TEXT, action TEXT)")
            conn.execute("INSERT INTO mbox_disclosure_decisions VALUES (1, ?, 'grant_complete')", (I,))
        self.assertFalse(complete_disclosure_allowed(self.item,self.db))

    def test_public_transmission_search_omits_withheld_mbox_projection(self):
        from unittest.mock import patch
        from api import public_transmissions
        item = {**self.item, 'document_type':'mbox', 'title':'Synthetic public metadata',
                'email_metadata':{'source_format':'mbox','messages':[{'subject_decoded':'withheld-subject-canary'}]}}
        conn = sqlite3.connect(':memory:')
        self.addCleanup(conn.close)
        with patch.object(public_transmissions.rda, 'published_document_context', return_value=item), patch.dict('os.environ', {'RECORDS_DB_PATH':str(self.db)}):
            denied = public_transmissions.resolve_public_object(conn, 'published_document', I, root=self.db.parent/'pending')
            self.assertNotIn('withheld-subject-canary', denied['search_text'])
            self.decision()
            allowed = public_transmissions.resolve_public_object(conn, 'published_document', I, root=self.db.parent/'pending')
            self.assertIn('withheld-subject-canary', allowed['search_text'])
            self.decision('withdraw',False,False)
            withdrawn = public_transmissions.resolve_public_object(conn, 'published_document', I, root=self.db.parent/'pending')
            self.assertNotIn('withheld-subject-canary', withdrawn['search_text'])

    def test_interrupted_uncommitted_insert_recovers_prior_grant(self):
        import subprocess,sys
        self.decision()
        script = '''import os,sqlite3,sys
c=sqlite3.connect(sys.argv[1]);c.execute("BEGIN IMMEDIATE")
c.execute("INSERT INTO mbox_disclosure_decisions (intake_id,source_sha256,publication_decision_key,action,includes_correspondence,includes_attachments,actor,actor_role,rationale,decided_at) VALUES (?,?,?,?,?,?,?,?,?,?)",(sys.argv[2],sys.argv[3],sys.argv[4],"withdraw",0,0,"synthetic-admin","admin","synthetic interruption","2026-12-02T00:00:00Z"))
os._exit(73)
'''
        child=subprocess.run([sys.executable,'-c',script,str(self.db),I,D,P],check=False)
        self.assertEqual(child.returncode,73)
        self.assertTrue(complete_disclosure_allowed(self.item,self.db))
        with closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM mbox_disclosure_decisions').fetchone()[0],1)
        self.decision('withdraw',False,False)
        self.assertFalse(complete_disclosure_allowed(self.item,self.db))

    def test_additive_schema_creation_preserves_legacy_lifecycle_and_creates_no_implicit_grant(self):
        with closing(sqlite3.connect(self.db)) as conn:
            before=conn.execute('SELECT * FROM document_lifecycle_decision_events').fetchall()
        self.assertFalse(complete_disclosure_allowed(self.item,self.db))
        self.decision()
        self.decision('withdraw',False,False)
        with closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(before,conn.execute('SELECT * FROM document_lifecycle_decision_events').fetchall())
            self.assertEqual(2,conn.execute('SELECT count(*) FROM mbox_disclosure_decisions').fetchone()[0])
        self.assertFalse(complete_disclosure_allowed(self.item,self.db))
