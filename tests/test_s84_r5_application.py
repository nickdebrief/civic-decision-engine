"""Real ASGI synthetic regression for MBOX disclosure governance."""
import hashlib
import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from api.document_intake import store_pending_document, update_intake_status
from api.routes import admin_session, documents

MBOX = (b'From synthetic@example.test Tue Jul 21 10:30:00 2026\n'
        b'From: synthetic@example.test\nTo: reader@example.test\n'
        b'Subject: private-canary-739\nDate: Tue, 21 Jul 2026 10:30:00 +0000\n'
        b'Message-ID: <synthetic@example.test>\nMIME-Version: 1.0\n'
        b'Content-Type: multipart/mixed; boundary="synthetic"\n\n'
        b'--synthetic\nContent-Type: text/plain\n\nprivate-body-canary-739\n'
        b'--synthetic\nContent-Type: text/plain\nContent-Disposition: attachment; filename="private-canary.txt"\n\n'
        b'attachment-private-canary-739\n--synthetic--\n')

class MboxApplicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'pending'
        self.db = Path(self.tmp.name) / 'records.db'
        sqlite3.connect(self.db).close()
        self.env = patch.dict(os.environ, {'CDE_DOCUMENT_INTAKE_ROOT':str(self.root), 'RECORDS_DB_PATH':str(self.db), 'CDE_ADMIN_SESSION_SECRET':'synthetic-session-secret','ADMIN_USERNAME':'synthetic-admin','ADMIN_PASSWORD':'synthetic-password'}, clear=False)
        self.env.start(); self.addCleanup(self.env.stop)
        self.dbpatch = patch.object(admin_session, 'DB_PATH', self.db)
        self.dbpatch.start(); self.addCleanup(self.dbpatch.stop)
        app = FastAPI(); app.include_router(admin_session.router); app.include_router(documents.router)
        self.client = TestClient(app, base_url='http://testserver')
        self.addCleanup(self.client.close)
        self.item = store_pending_document(data=MBOX, original_filename='synthetic.mbox', content_type='application/mbox', title='Synthetic mailbox', institution_source='Synthetic', document_date='2026-07-21', category='Synthetic', description='Approved synthetic metadata', visibility='private', notes='Synthetic notes', root=self.root)
        self.ident = self.item['intake_id']
        for status in ('under_review','approved','published'):
            self.item = update_intake_status(self.ident,status,actor='synthetic-admin',actor_role='admin',note='synthetic lifecycle',root=self.root,lifecycle_db_path=self.db)
        self.session = admin_session.create_admin_session('synthetic-admin')

    def form(self, client):
        response=client.get('/admin/document-intake/'+self.ident+'/mbox-disclosure')
        self.assertEqual(response.status_code,200)
        m=re.search(r'name="token" value="([^"]+)"',response.text)
        self.assertIsNotNone(m)
        return m.group(1)

    def action(self, client, token, action):
        return client.post('/api/admin/session/document-intake/'+self.ident+'/mbox-disclosure',data={'token':token,'action':action,'rationale':'synthetic authorization','acknowledged':'1'},follow_redirects=False)

    def test_grant_withdrawal_archive_and_publication_paths(self):
        base='/documents/'+self.ident
        self.assertEqual(self.client.get(base+'/download').status_code,404)
        page=self.client.get(base)
        self.assertEqual(page.status_code,200)
        self.assertIn('Approved synthetic metadata',page.text)
        self.assertNotIn('private-body-canary-739',page.text)
        self.assertNotIn('private-canary-739',self.client.get('/api/mailbox/graph').text)
        self.assertNotIn(self.ident,[x['intake_id'] for x in __import__('api.document_intake',fromlist=['list_published_documents']).list_published_documents(query='private-canary-739',root=self.root)])
        self.assertEqual(self.client.get('/admin/document-intake/'+self.ident+'/mbox-disclosure').status_code,401)
        self.client.cookies.set(admin_session.SESSION_COOKIE_NAME,self.session)
        token=self.form(self.client)
        self.assertEqual(self.action(self.client,'invalid.token','grant_complete').status_code,409)
        self.assertEqual(self.action(self.client,token,'grant_complete').status_code,303)
        authorized_page=self.client.get(base+'?message=0')
        self.assertEqual(authorized_page.status_code,200)
        self.assertIn('no-store',authorized_page.headers.get('cache-control',''))
        self.assertIn('private-canary-739',authorized_page.text)
        graph=self.client.get('/api/mailbox/graph')
        self.assertEqual(graph.status_code,200)
        self.assertIn('no-store',graph.headers.get('cache-control',''))
        self.assertIn('private-canary-739',graph.text)
        allowed=self.client.get(base+'/download')
        self.assertEqual(allowed.status_code,200)
        self.assertEqual(hashlib.sha256(allowed.content).hexdigest(),hashlib.sha256(MBOX).hexdigest())
        self.assertIn('no-store',allowed.headers.get('cache-control',''))
        self.assertEqual(self.action(self.client,token,'grant_complete').status_code,409)
        fresh=self.form(self.client)
        self.assertEqual(self.action(self.client,fresh,'withdraw').status_code,303)
        self.assertEqual(self.client.get(base+'/download').status_code,404)
        self.assertNotIn('private-body-canary-739',self.client.get(base).text)
        self.assertNotIn('private-canary-739',self.client.get('/api/mailbox/graph').text)
        self.assertEqual(self.action(self.client,fresh,'grant_complete').status_code,409)
        update_intake_status(self.ident,'archived',actor='synthetic-admin',actor_role='admin',note='synthetic archival',root=self.root,lifecycle_db_path=self.db)
        self.assertEqual(self.client.get(base+'/download').status_code,404)
        self.assertEqual(self.client.get('/admin/document-intake/'+self.ident+'/mbox-disclosure').status_code,409)

    def test_other_published_document_keeps_independent_lifecycle(self):
        pdf = b'%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF\n'
        item = store_pending_document(data=pdf, original_filename='synthetic.pdf', content_type='application/pdf', title='Synthetic attachment representation', institution_source='Synthetic', document_date='2026-07-21', category='Synthetic', description='Separate document', visibility='private', notes='Separate decision required', root=self.root)
        url='/documents/'+item['intake_id']+'/download'
        self.assertEqual(self.client.get(url).status_code,404)
        for state in ('under_review','approved','published'):
            update_intake_status(item['intake_id'],state,actor='synthetic-admin',actor_role='admin',note='independent publication',root=self.root,lifecycle_db_path=self.db)
        self.assertEqual(self.client.get(url).status_code,200)
        self.assertEqual(self.client.get('/documents/'+self.ident+'/download').status_code,404)

    def test_public_transmission_search_uses_real_document_resolution(self):
        from api import public_transmissions as trm
        from api.routes import transmissions
        from fastapi import FastAPI
        self.dbpatch2 = patch.object(trm, 'DB_PATH', self.db)
        self.dbpatch2.start(); self.addCleanup(self.dbpatch2.stop)
        conn=trm.get_db()
        try:
            transmission=trm.create_transmission(conn,title='Synthetic governed transmission',summary='Synthetic public summary',sender='Synthetic sender',recipient='Synthetic recipient',transmission_date='2026-07-21',communication_method='email',subject='Synthetic cover',covering_message='Synthetic covering text',external_reference='SYNTH',transmission_identifier='SYNTH-1',admin_notes='Synthetic',publication_status='pending',public_visibility=False,actor='synthetic-admin')
            for state in ('review','approved','published'):
                transmission=trm.update_transmission_status(conn,transmission['id'],new_status=state,public_visibility=state=='published',actor='synthetic-admin',note='Synthetic decision')
            trm.add_transmission_attachment(conn,transmission_id=transmission['id'],object_type='published_document',object_reference=self.ident,actor='synthetic-admin',root=self.root)
        finally:
            conn.close()
        app=FastAPI();app.include_router(transmissions.router);client=TestClient(app,base_url='http://testserver');self.addCleanup(client.close)
        self.assertNotIn('Synthetic governed transmission',client.get('/transmissions',params={'q':'private-canary-739'}).text)
        self.client.cookies.set(admin_session.SESSION_COOKIE_NAME,self.session)
        self.assertEqual(self.action(self.client,self.form(self.client),'grant_complete').status_code,303)
        self.assertIn('Synthetic governed transmission',client.get('/transmissions',params={'q':'private-canary-739'}).text)
        self.assertEqual(self.action(self.client,self.form(self.client),'withdraw').status_code,303)
        self.assertNotIn('Synthetic governed transmission',client.get('/transmissions',params={'q':'private-canary-739'}).text)

    def test_extracted_attachment_requires_its_own_publication(self):
        from api.email_attachment_preservation import list_archive_attachments
        pdf=b'%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF\n'
        synthetic=MBOX.replace(b'Content-Type: text/plain\nContent-Disposition: attachment; filename="private-canary.txt"\n\nattachment-private-canary-739', b'Content-Type: application/pdf\nContent-Disposition: attachment; filename="synthetic.pdf"\n\n'+pdf)
        source=store_pending_document(data=synthetic,original_filename='attachment-fixture.mbox',content_type='application/mbox',title='Synthetic source for attachment',institution_source='Synthetic',document_date='2026-07-21',category='Synthetic',description='Synthetic',visibility='private',notes='Synthetic',root=self.root)
        relationships=list_archive_attachments(source['intake_id'],root=self.root)
        ids=[r['attachment_document_id'] for r in relationships if r.get('attachment_document_id')]
        self.assertEqual(len(ids),1)
        url='/documents/'+ids[0]+'/download'
        self.assertEqual(self.client.get(url).status_code,404)
        for state in ('under_review','approved','published'):
            update_intake_status(ids[0],state,actor='synthetic-admin',actor_role='admin',note='Independent attachment publication',root=self.root,lifecycle_db_path=self.db)
        self.assertEqual(self.client.get(url).status_code,200)
        self.assertEqual(self.client.get('/documents/'+self.ident+'/download').status_code,404)

    def test_durable_archive_before_sidecar_projection_remains_private(self):
        from api.document_lifecycle_events import record_lifecycle_decision
        self.client.cookies.set(admin_session.SESSION_COOKIE_NAME,self.session)
        self.assertEqual(self.action(self.client,self.form(self.client),'grant_complete').status_code,303)
        keys=[e.get('lifecycle_decision_key') for e in self.item.get('status_history',[]) if e.get('lifecycle_decision_key')]
        record_lifecycle_decision(intake_id=self.ident,document_identifier=self.item.get('document_identifier'),previous_status='published',new_status='archived',actor='synthetic-admin',actor_role='admin',rationale='Synthetic unprojected archival',sha256_hash=self.item['sha256_hash'],sha512_hash=self.item.get('sha512_hash'),applied_decision_keys=keys,db_path=self.db)
        response=self.client.get('/documents/'+self.ident)
        self.assertEqual(response.status_code,404)
        self.assertEqual(self.client.get('/documents/'+self.ident+'/download').status_code,404)
        from api.document_intake import list_published_documents
        from api.record_document_associations import published_document_context
        self.assertNotIn(self.ident, [d['intake_id'] for d in list_published_documents(root=self.root)])
        self.assertIsNone(published_document_context(self.ident, root=self.root))
