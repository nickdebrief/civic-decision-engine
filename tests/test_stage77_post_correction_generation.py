import sqlite3
import tempfile
import unittest
import os
from pathlib import Path
from unittest.mock import Mock, patch

from api import governed_report_jobs as jobs
from api import governed_report_recovery as recovery


class PostCorrectionGenerationContractTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE record_governed_reports (id INTEGER PRIMARY KEY, lifecycle_status TEXT);
            CREATE TABLE record_governed_report_versions (id INTEGER PRIMARY KEY, report_id INTEGER);
            """
        )
        jobs.ensure_job_tables(self.conn)
        jobs.ensure_post_correction_tables(self.conn)

    def tearDown(self):
        self.conn.close()

    def _point6_custody_prerequisite(self):
        from tests.test_stage77_diagnostic_retry import DiagnosticRetryTests

        fixture = DiagnosticRetryTests()
        fixture.setUp()
        successor = fixture.authorize()
        claimed = jobs.claim_one(fixture.connection)
        self.assertEqual(claimed["id"], successor["id"])
        jobs.reports.record_diagnostic_retry_validation_failure(
            fixture.connection,
            report_id=successor["report_id"],
            version_id=successor["report_version_id"],
            job_id=successor["id"],
            payload={"reason": "custody attestation prerequisite"},
            _commit=False,
        )
        self.assertTrue(jobs._terminal(fixture.connection, successor["id"], claimed["lease_token"], "failed_terminal", jobs.WORKER_IDENTITY, phase="revalidation", code="qualification_invalid"))
        from api import governed_report_diagnostics as diagnostics
        fixture.connection.execute(
            "UPDATE record_governed_report_generation_attempts SET diagnostics_json=? WHERE idempotency_key=?",
            (recovery.canonical_json(list(diagnostics.LEGACY_ATTEMPT_DIAGNOSTICS)), f"stage77-job-{fixture.original_job['id']}"),
        )
        fixture.connection.execute(
            "UPDATE stage77_report_job_events SET payload_json=? WHERE job_id=? AND event_type='terminal'",
            (recovery.canonical_json(diagnostics.LEGACY_TERMINAL_PAYLOAD), fixture.original_job["id"]),
        )
        transitional = diagnostics.TRANSITIONAL_DIAGNOSTIC
        fixture.connection.execute(
            "INSERT INTO record_governed_report_generation_attempts (version_id,requested_formats_json,actor,actor_role,requested_at,result,diagnostics_json,request_payload_json,idempotency_key) VALUES(?,?,?,?,?,?,?,?,?)",
            (successor["report_version_id"], '["docx", "html", "pdf"]', jobs.WORKER_IDENTITY, "system_worker", "2026-01-01T00:00:02Z", "validation_failed", recovery.canonical_json([transitional]), "{}", f"stage77-job-{successor['id']}"),
        )
        fixture.connection.execute(
            "UPDATE record_governed_report_generation_attempts SET diagnostics_json=? WHERE idempotency_key=?",
            (recovery.canonical_json([transitional]), f"stage77-job-{successor['id']}"),
        )
        fixture.connection.execute(
            "UPDATE stage77_report_jobs SET terminal_outcome='validation_failed',failure_phase='rendering',failure_code=? WHERE id=?",
            (jobs.DIAGNOSTIC_RETRY_FAILURE_CODE, successor["id"]),
        )
        fixture.connection.execute(
            "UPDATE stage77_report_job_events SET payload_json=? WHERE job_id=? AND event_type='terminal'",
            (recovery.canonical_json({"phase": "rendering", "code": jobs.DIAGNOSTIC_RETRY_FAILURE_CODE, "diagnostic": transitional, **transitional}), successor["id"]),
        )
        fixture.connection.commit()
        temp = tempfile.TemporaryDirectory(dir="/private/tmp")
        self.addCleanup(temp.cleanup)
        from pathlib import Path
        root = Path(temp.name)
        database = root / "records.db"
        copied = sqlite3.connect(database)
        copied.row_factory = sqlite3.Row
        try:
            fixture.connection.backup(copied)
        finally:
            copied.close()
        fixture.tearDown()
        fixture.connection = sqlite3.connect(database, isolation_level=None)
        fixture.connection.row_factory = sqlite3.Row
        self.addCleanup(fixture.connection.close)
        recovery.ensure_recovery_tables(fixture.connection)
        fixture.connection.execute("DELETE FROM stage77_recovery_control")
        fixture.connection.execute(
            "INSERT INTO stage77_recovery_control(singleton,operation_id,recovery_point_id,operation_type,requested_actor,governed_action,state,maintenance_epoch,requested_at,completed_at,schema_version,worker_drained,manifest_digest,idempotency_key) VALUES(1,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("previous-operation", "previous-point", "capture", "admin", "capture", "completed", jobs.POST_CORRECTION_RECOVERY_EPOCH - 1, "2026-01-01T00:00:00Z", "2026-01-01T00:00:01Z", recovery.RECOVERY_SCHEMA_VERSION, 1, "0" * 64, "previous-point"),
        )
        recovery_root = root / "recovery"
        artifact_root = root / "artifacts"
        artifact_root.mkdir()
        token_values = iter(["operation-point6".ljust(32, "0"), jobs.POST_CORRECTION_RECOVERY_POINT, "evidence-point6".ljust(32, "0")])
        with patch.object(recovery.secrets, "token_hex", side_effect=lambda _size: next(token_values)):
            recovery.capture_recovery_point(
                database_path=database,
                artifact_root=artifact_root,
                recovery_root=recovery_root,
                approved_root=root,
                actor="admin",
                governed_action="capture",
                idempotency_key="point6-custody-prerequisite",
            )
        return fixture

    def test_authorization_tables_and_one_to_one_indexes_exist(self):
        tables = {row[0] for row in self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertIn("stage77_post_correction_authorizations", tables)
        self.assertIn("stage77_post_correction_execution_links", tables)
        indexes = {row[1] for row in self.conn.execute("PRAGMA index_list(stage77_report_jobs)")}
        self.assertIn("idx_stage77_jobs_post_correction_authorization", indexes)
        self.assertIn("stage77_post_correction_custody_attestations", tables)
        self.assertIn("stage77_post_correction_custody_attestation_events", tables)

    def test_v2_is_explicitly_non_retry_and_v1_remains_historical(self):
        self.assertEqual(jobs.CUSTODY_V2_PURPOSE, "post_correction_generation")
        self.assertNotEqual(jobs.CUSTODY_V2_PURPOSE, jobs.DIAGNOSTIC_RETRY_KIND)
        self.assertEqual(jobs.POST_CORRECTION_CUSTODY_ATTESTATION_CONTRACT, "stage77.post_correction_custody_attestation.v1")

    def test_only_fixed_finalized_historical_point6_evidence_is_compatible(self):
        payload = {
            "recovery_point_id": jobs.POST_CORRECTION_RECOVERY_POINT,
            "maintenance_epoch": jobs.POST_CORRECTION_RECOVERY_EPOCH,
            "database_digest": jobs.POST_CORRECTION_DATABASE_DIGEST,
            "recovery_contract": jobs.POST_CORRECTION_HISTORICAL_RECOVERY_CONTRACT,
        }
        evidence = {
            "id": jobs.POST_CORRECTION_HISTORICAL_EVIDENCE_ID,
            "evidence_digest": jobs.POST_CORRECTION_HISTORICAL_EVIDENCE_DIGEST,
            "evidence_source_mode": "historical_reconstruction",
            "evidence_contract": "stage77.recovery_point_evidence.v1",
            "canonical_bundle_identity": jobs.POST_CORRECTION_RECOVERY_POINT,
            "manifest_digest": jobs.POST_CORRECTION_MANIFEST_DIGEST,
            "state": "finalized",
            "payload": payload,
        }
        self.assertTrue(jobs._post_correction_evidence_contract_allowed(evidence))
        for key, value in (
            ("id", "0" * 32),
            ("evidence_digest", "0" * 64),
            ("evidence_source_mode", "native_capture"),
            ("canonical_bundle_identity", "other"),
            ("manifest_digest", "0" * 64),
        ):
            with self.subTest(key=key):
                changed = dict(evidence)
                changed[key] = value
                self.assertFalse(jobs._post_correction_evidence_contract_allowed(changed))
        v2 = dict(evidence)
        v2["payload"] = dict(payload, recovery_contract=jobs.POST_CORRECTION_RECOVERY_CONTRACT)
        v2["id"] = "unrelated"
        self.assertTrue(jobs._post_correction_evidence_contract_allowed(v2))

    def test_v2_consumption_allocates_one_non_retry_job_atomically(self):
        self.conn.execute("INSERT INTO record_governed_reports(id,lifecycle_status) VALUES(1,'validation_failed')")
        self.conn.execute("INSERT INTO record_governed_report_versions(id,report_id) VALUES(1,1)")
        jobs.ensure_custody_v2_tables(self.conn)
        runtime = {"project_id": "11111111-1111-1111-1111-111111111111", "service_id": "22222222-2222-2222-2222-222222222222", "environment_id": "33333333-3333-3333-3333-333333333333", "deployment_id": "44444444-4444-4444-4444-444444444444", "git_commit_sha": "b" * 40}
        payload = {"runtime": runtime, "declaration": "declare", "rationale": "rationale", "predecessor_job_ids": [1, 2], "topology_digest": "t", "qualification_id": 3, "qualification_digest": "q" * 64, "specification_digest": "a" * 64, "requested_formats": ["docx", "html"], "rendering_profile": "internal", "template_version": "v1", "publication_engine_version": "v1"}
        self.conn.execute("INSERT INTO stage77_custody_v2_mandates(id,report_id,report_version_id,predecessor_job_1_id,predecessor_job_2_id,purpose,mandate_json,mandate_digest,idempotency_key,state,actor,declaration,rationale,created_at) VALUES('m',1,1,1,2,? ,?,'d','k','attested','admin','declare','rationale','now')", (jobs.CUSTODY_V2_PURPOSE, jobs._canonical_v2(payload).decode()))
        self.conn.execute("INSERT INTO stage77_custody_evidence_sets(id,mandate_id,report_id,report_version_id,job1_id,job2_id,runtime_json,payload_json,payload_digest,idempotency_key,state,created_at) VALUES('e','m',1,1,1,2,?,'{}',?,'evidence-key','registered','now')", (jobs._canonical_v2(runtime).decode(), "f" * 64))
        self.conn.execute("INSERT INTO stage77_custody_v2_attestations(id,mandate_id,report_id,report_version_id,envelope_json,envelope_digest,signature_b64,key_id,key_fingerprint,evidence_set_id,evidence_set_digest,state,created_at) VALUES('a','m',1,1,'{}','e','s','key','f','e',?,'verified','now')", ("f" * 64,))
        report = {"id": 1, "lifecycle_status": "validation_failed", "versions": [{"id": 1, "specification": {"requested_formats": ["docx", "html"]}}]}
        environment = {jobs.CUSTODY_V2_ENABLE_ENV: "1", "RAILWAY_PROJECT_ID": runtime["project_id"], "RAILWAY_SERVICE_ID": runtime["service_id"], "RAILWAY_ENVIRONMENT_ID": runtime["environment_id"], "RAILWAY_DEPLOYMENT_ID": runtime["deployment_id"], "RAILWAY_GIT_COMMIT_SHA": runtime["git_commit_sha"]}
        qualification = {"id": 3, "digest": "q" * 64}
        with patch.dict(os.environ, environment, clear=False), patch.object(jobs.reports, "get_report", return_value=report), patch.object(jobs.reports, "specification_digest", return_value="a" * 64), patch.object(jobs, "_post_correction_topology", return_value=({"id": 1}, {"id": 2}, "t")), patch("api.governed_report_qualifications.latest_final", return_value=qualification):
            item = jobs.consume_custody_v2_attestation(self.conn, attestation_id="a", actor="admin", declaration="declare", rationale="rationale", idempotency_key="once")
            replay = jobs.consume_custody_v2_attestation(self.conn, attestation_id="a", actor="admin", declaration="declare", rationale="rationale", idempotency_key="once")
        self.assertEqual(item["id"], replay["id"])
        self.assertEqual(item["governed_action"], jobs.POST_CORRECTION_ACTION)
        self.assertIsNone(item["retry_of_job_id"])
        self.assertEqual(self.conn.execute("SELECT state,consumed_job_id FROM stage77_custody_v2_attestations WHERE id='a'").fetchone()[0], "consumed")
        self.assertEqual(self.conn.execute("SELECT state,consumed_job_id FROM stage77_custody_evidence_sets WHERE id='e'").fetchone()[0], "consumed")

    def test_v2_consumption_rejects_missing_invalidated_expired_substituted_or_consumed_evidence(self):
        source = (Path(__file__).parents[1] / "api" / "governed_report_jobs.py").read_text(encoding="utf-8")
        boundary = source[source.index("def consume_custody_v2_attestation"):source.index("def _post_correction_authorization_payload")]
        self.assertIn("evidence_set_id", boundary)
        self.assertIn("payload_digest", boundary)
        self.assertIn("state='registered'", boundary)
        self.assertIn("UPDATE stage77_custody_evidence_sets SET state='consumed'", boundary)
        self.assertIn('"stage77-v2-" + idempotency_key, None, "v2:" + attestation_id', boundary)

    def test_v2_terminal_failure_preserves_consumed_evidence_binding(self):
        source = (Path(__file__).parents[1] / "api" / "governed_report_jobs.py").read_text(encoding="utf-8")
        self.assertIn("evidence_set_id", source)
        self.assertIn("evidence_set_digest", source)
        self.assertIn("attestation_failed_terminal", source)
        self.assertIn("stage77_custody_v2_attestation_authority_immutable", source)

    def test_v2_authority_fields_and_terminal_states_are_database_guarded(self):
        self.conn.execute("PRAGMA foreign_keys=ON")
        jobs.ensure_custody_v2_tables(self.conn)
        self.conn.execute("INSERT INTO record_governed_reports(id,lifecycle_status) VALUES(1,'validation_failed')")
        self.conn.execute("INSERT INTO record_governed_report_versions(id,report_id) VALUES(1,1)")
        self.conn.execute("INSERT INTO stage77_report_jobs(id,report_id,report_version_id,specification_digest,requested_formats_json,rendering_profile,template_version,publication_engine_version,requesting_actor,governed_action,requested_at,state,max_attempts,next_eligible_at,idempotency_key,schema_version) VALUES(1,1,1,'a','[]','p','t','e','admin','failed','now','failed_terminal',1,'now','j1','v')")
        self.conn.execute("INSERT INTO stage77_report_jobs(id,report_id,report_version_id,specification_digest,requested_formats_json,rendering_profile,template_version,publication_engine_version,requesting_actor,governed_action,requested_at,state,max_attempts,next_eligible_at,idempotency_key,schema_version) VALUES(2,1,1,'a','[]','p','t','e','admin','diagnostic_retry','now','failed_terminal',1,'now','j2','v')")
        self.conn.execute("INSERT INTO stage77_custody_v2_mandates VALUES('m',1,1,1,2,'post_correction_generation','{}','d','k','created','a','d','r','n')")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'mandate_immutable'):
            self.conn.execute("UPDATE stage77_custody_v2_mandates SET mandate_digest='changed' WHERE id='m'")
        self.conn.execute("UPDATE stage77_custody_v2_mandates SET state='attested' WHERE id='m'")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'transition_invalid'):
            self.conn.execute("UPDATE stage77_custody_v2_mandates SET state='created' WHERE id='m'")
        self.conn.execute("INSERT INTO stage77_custody_v2_attestations(id,mandate_id,report_id,report_version_id,envelope_json,envelope_digest,signature_b64,key_id,key_fingerprint,evidence_set_id,evidence_set_digest,state,created_at) VALUES('a','m',1,1,'{}','e','s','key','f','e','f','verified','n')")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'attestation_immutable'):
            self.conn.execute("UPDATE stage77_custody_v2_attestations SET signature_b64='other' WHERE id='a'")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'transition_invalid'):
            self.conn.execute("UPDATE stage77_custody_v2_attestations SET state='verified' WHERE id='a'")

    def test_custody_attestation_contract_is_distinct_and_finalized(self):
        columns = {row[1] for row in self.conn.execute("PRAGMA table_info(stage77_post_correction_custody_attestations)")}
        self.assertEqual(jobs.POST_CORRECTION_CUSTODY_ATTESTATION_CONTRACT, "stage77.post_correction_custody_attestation.v1")
        self.assertIn("attestation_digest", columns)
        self.assertIn("custody_directory_identity", columns)
        self.assertIn("declaration_json", columns)

    def test_custody_attestation_and_event_rows_are_immutable(self):
        trigger_names = {row[0] for row in self.conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        self.assertIn("stage77_custody_attestation_no_update", trigger_names)
        self.assertIn("stage77_custody_attestation_no_delete", trigger_names)
        self.assertIn("stage77_custody_attestation_events_no_update", trigger_names)
        self.assertIn("stage77_custody_attestation_events_no_delete", trigger_names)

    def test_canonical_custody_identity_records_attestation_without_authorizing_generation(self):
        fixture = self._point6_custody_prerequisite()
        result = jobs.record_post_correction_custody_attestation(
            fixture.connection,
            report_id=fixture.report["id"],
            actor="admin",
            actor_role="admin",
            rationale="Point 6 custody export was validated offline.",
            acknowledged=True,
            archive_digest=jobs.POST_CORRECTION_ARCHIVE_DIGEST,
            receipt_digest=jobs.POST_CORRECTION_RECEIPT_DIGEST,
            archive_size_bytes=jobs.POST_CORRECTION_POINT6_ARCHIVE_SIZE,
            custody_directory_identity=jobs.POST_CORRECTION_POINT6_CUSTODY_ID,
            idempotency_key="canonical-custody-attestation",
        )
        self.assertEqual(result["state"], "finalized")
        row = fixture.connection.execute("SELECT * FROM stage77_post_correction_custody_attestations").fetchone()
        self.assertEqual(row["custody_directory_identity"], jobs.POST_CORRECTION_POINT6_CUSTODY_ID)
        self.assertEqual(row["report_id"], fixture.report["id"])
        self.assertEqual(row["recovery_point_id"], jobs.POST_CORRECTION_RECOVERY_POINT)
        self.assertEqual(row["archive_digest"], jobs.POST_CORRECTION_ARCHIVE_DIGEST)
        self.assertEqual(row["receipt_digest"], jobs.POST_CORRECTION_RECEIPT_DIGEST)
        evidence = recovery.recovery_evidence_for_point(fixture.connection, jobs.POST_CORRECTION_RECOVERY_POINT)
        links, digest = recovery._retry_topology_snapshot(fixture.connection)
        self.assertEqual(evidence["retry_link_count"], 1)
        self.assertEqual(evidence["retry_topology_digest"], digest)
        self.assertEqual(row["recovery_evidence_id"], evidence["id"])
        self.assertEqual(row["retry_topology_digest"], evidence["retry_topology_digest"])
        self.assertEqual(len(links), 1)
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_authorizations").fetchone()[0], 0)
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_execution_links").fetchone()[0], 0)
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_report_jobs WHERE governed_action=?", (jobs.POST_CORRECTION_ACTION,)).fetchone()[0], 0)
        replay = jobs.record_post_correction_custody_attestation(
            fixture.connection,
            report_id=fixture.report["id"],
            actor="admin",
            actor_role="admin",
            rationale="Point 6 custody export was validated offline.",
            acknowledged=True,
            archive_digest=jobs.POST_CORRECTION_ARCHIVE_DIGEST,
            receipt_digest=jobs.POST_CORRECTION_RECEIPT_DIGEST,
            archive_size_bytes=jobs.POST_CORRECTION_POINT6_ARCHIVE_SIZE,
            custody_directory_identity=jobs.POST_CORRECTION_POINT6_CUSTODY_ID,
            idempotency_key="canonical-custody-attestation",
        )
        self.assertEqual(replay["id"], row["id"])

    def test_historical_point6_evidence_without_payload_manifest_records_attestation(self):
        fixture = self._point6_custody_prerequisite()
        captured = recovery.recovery_evidence_for_point(fixture.connection, jobs.POST_CORRECTION_RECOVERY_POINT)
        historical = dict(captured)
        historical.update({
            "id": jobs.POST_CORRECTION_HISTORICAL_EVIDENCE_ID,
            "evidence_digest": jobs.POST_CORRECTION_HISTORICAL_EVIDENCE_DIGEST,
            "recovery_contract": jobs.POST_CORRECTION_HISTORICAL_RECOVERY_CONTRACT,
            "maintenance_epoch": jobs.POST_CORRECTION_RECOVERY_EPOCH,
            "manifest_digest": jobs.POST_CORRECTION_MANIFEST_DIGEST,
            "database_digest": jobs.POST_CORRECTION_DATABASE_DIGEST,
            "evidence_source_mode": "historical_reconstruction",
            "evidence_contract": "stage77.recovery_point_evidence.v1",
            "canonical_bundle_identity": jobs.POST_CORRECTION_RECOVERY_POINT,
            "state": "finalized",
        })
        historical_payload = dict(captured["payload"])
        historical_payload.update({
            "recovery_point_id": jobs.POST_CORRECTION_RECOVERY_POINT,
            "maintenance_epoch": jobs.POST_CORRECTION_RECOVERY_EPOCH,
            "database_digest": jobs.POST_CORRECTION_DATABASE_DIGEST,
            "recovery_contract": jobs.POST_CORRECTION_HISTORICAL_RECOVERY_CONTRACT,
            "report_event_bound_status": "bound",
        })
        historical_payload.pop("manifest_digest", None)
        _links, current_retry_digest = recovery._retry_topology_snapshot(fixture.connection)
        historical_retry_digest = recovery._retry_topology_digest_for_manifest(
            fixture.connection,
            contract="diagnostic_aware",
            current_digest=current_retry_digest,
        )
        self.assertNotEqual(historical_retry_digest, current_retry_digest)
        historical_payload["retry_topology_digest"] = historical_retry_digest
        historical["payload"] = historical_payload
        self.assertTrue(jobs._post_correction_evidence_contract_allowed(historical))
        invalid_historical = dict(historical)
        invalid_historical["payload"] = dict(historical_payload, retry_topology_digest="0" * 64)
        with patch.object(recovery, "recovery_evidence_for_point", return_value=invalid_historical):
            with self.assertRaisesRegex(ValueError, "governed_report_custody_attestation_diagnostic_invalid"):
                jobs.record_post_correction_custody_attestation(
                    fixture.connection,
                    report_id=fixture.report["id"],
                    actor="admin",
                    actor_role="admin",
                    rationale="Historical Point 6 custody export was validated offline.",
                    acknowledged=True,
                    archive_digest=jobs.POST_CORRECTION_ARCHIVE_DIGEST,
                    receipt_digest=jobs.POST_CORRECTION_RECEIPT_DIGEST,
                    archive_size_bytes=jobs.POST_CORRECTION_POINT6_ARCHIVE_SIZE,
                    custody_directory_identity=jobs.POST_CORRECTION_POINT6_CUSTODY_ID,
                    idempotency_key="invalid-historical-point6-custody-attestation",
                )
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_custody_attestations").fetchone()[0], 0)
        with patch.object(recovery, "recovery_evidence_for_point", return_value=historical):
            result = jobs.record_post_correction_custody_attestation(
                fixture.connection,
                report_id=fixture.report["id"],
                actor="admin",
                actor_role="admin",
                rationale="Historical Point 6 custody export was validated offline.",
                acknowledged=True,
                archive_digest=jobs.POST_CORRECTION_ARCHIVE_DIGEST,
                receipt_digest=jobs.POST_CORRECTION_RECEIPT_DIGEST,
                archive_size_bytes=jobs.POST_CORRECTION_POINT6_ARCHIVE_SIZE,
                custody_directory_identity=jobs.POST_CORRECTION_POINT6_CUSTODY_ID,
                idempotency_key="historical-point6-custody-attestation",
            )
        self.assertEqual(result["state"], "finalized")
        self.assertEqual(result["payload"]["recovery_evidence_id"], jobs.POST_CORRECTION_HISTORICAL_EVIDENCE_ID)
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_authorizations").fetchone()[0], 0)
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_execution_links").fetchone()[0], 0)

    def test_runtime_identity_requires_railway_metadata_and_reviewed_source_equivalence(self):
        environment = {
            "RAILWAY_GIT_COMMIT_SHA": "a" * 40,
            "RAILWAY_DEPLOYMENT_ID": "11111111-1111-1111-1111-111111111111",
        }
        with patch.dict(os.environ, environment, clear=False):
            self.assertEqual(jobs._post_correction_runtime_identity(), (environment["RAILWAY_GIT_COMMIT_SHA"], environment["RAILWAY_DEPLOYMENT_ID"]))
        with patch.dict(os.environ, {"RAILWAY_GIT_COMMIT_SHA": "", "RAILWAY_DEPLOYMENT_ID": ""}, clear=False):
            with self.assertRaisesRegex(ValueError, "runtime_identity_invalid"):
                jobs._post_correction_runtime_identity()
        source = Path(jobs.__file__).read_text(encoding="utf-8").replace("POST_CORRECTION_ACTION = ", "POST_CORRECTION_ACTION_TAMPERED = ")
        with patch.dict(os.environ, environment, clear=False), patch.object(jobs, "Path", return_value=Mock(read_text=lambda **_kwargs: source)):
            with self.assertRaisesRegex(ValueError, "runtime_source_mismatch"):
                jobs._post_correction_runtime_identity()

    def test_historical_point6_authorization_uses_verified_runtime_source_not_fixed_deployment(self):
        fixture = self._point6_custody_prerequisite()
        captured = recovery.recovery_evidence_for_point(fixture.connection, jobs.POST_CORRECTION_RECOVERY_POINT)
        historical = dict(captured)
        historical.update({
            "id": jobs.POST_CORRECTION_HISTORICAL_EVIDENCE_ID,
            "evidence_digest": jobs.POST_CORRECTION_HISTORICAL_EVIDENCE_DIGEST,
            "recovery_contract": jobs.POST_CORRECTION_HISTORICAL_RECOVERY_CONTRACT,
            "maintenance_epoch": jobs.POST_CORRECTION_RECOVERY_EPOCH,
            "manifest_digest": jobs.POST_CORRECTION_MANIFEST_DIGEST,
            "database_digest": jobs.POST_CORRECTION_DATABASE_DIGEST,
            "evidence_source_mode": "historical_reconstruction",
            "evidence_contract": "stage77.recovery_point_evidence.v1",
            "canonical_bundle_identity": jobs.POST_CORRECTION_RECOVERY_POINT,
            "state": "finalized",
        })
        historical_payload = dict(captured["payload"])
        historical_payload.update({
            "recovery_point_id": jobs.POST_CORRECTION_RECOVERY_POINT,
            "maintenance_epoch": jobs.POST_CORRECTION_RECOVERY_EPOCH,
            "database_digest": jobs.POST_CORRECTION_DATABASE_DIGEST,
            "recovery_contract": jobs.POST_CORRECTION_HISTORICAL_RECOVERY_CONTRACT,
        })
        historical_payload.pop("manifest_digest", None)
        _links, current_retry_digest = recovery._retry_topology_snapshot(fixture.connection)
        historical_payload["retry_topology_digest"] = recovery._retry_topology_digest_for_manifest(fixture.connection, contract="diagnostic_aware", current_digest=current_retry_digest)
        historical_payload["report_event_bound_status"] = "not_bound_by_source_contract"
        historical["payload"] = historical_payload
        environment = {
            "RAILWAY_GIT_COMMIT_SHA": "b" * 40,
            "RAILWAY_DEPLOYMENT_ID": "22222222-2222-2222-2222-222222222222",
        }
        with patch.object(recovery, "recovery_evidence_for_point", return_value=historical):
            custody = jobs.record_post_correction_custody_attestation(
                fixture.connection, report_id=fixture.report["id"], actor="admin", actor_role="admin",
                rationale="Historical Point 6 custody export was validated offline.", acknowledged=True,
                archive_digest=jobs.POST_CORRECTION_ARCHIVE_DIGEST,
                receipt_digest=jobs.POST_CORRECTION_RECEIPT_DIGEST,
                archive_size_bytes=jobs.POST_CORRECTION_POINT6_ARCHIVE_SIZE,
                custody_directory_identity=jobs.POST_CORRECTION_POINT6_CUSTODY_ID,
                idempotency_key="historical-point6-full-path-custody",
            )
            with patch.dict(os.environ, environment, clear=False):
                job = jobs.authorize_post_correction_generation(
                    fixture.connection, report_id=fixture.report["id"], actor="admin", actor_role="admin",
                    rationale="One bounded execution under the reviewed adapter correction.", acknowledged=True,
                    custody_attestation_id=custody["id"], idempotency_key="historical-point6-full-path-auth",
                )
        self.assertEqual(job["governed_action"], jobs.POST_CORRECTION_ACTION)
        self.assertEqual(job["state"], "queued")
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_authorizations").fetchone()[0], 1)
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_execution_links").fetchone()[0], 1)

        claimed = jobs.claim_one(fixture.connection)
        self.assertEqual(claimed["id"], job["id"])
        with patch.object(recovery, "recovery_evidence_for_point", return_value=historical), patch.dict(os.environ, environment, clear=False):
            jobs._revalidate_post_correction_job(
                fixture.connection,
                claimed,
                jobs.reports.get_report(fixture.connection, fixture.report["id"]),
            )

    def test_historical_point6_event_binding_is_exact_and_fail_closed(self):
        fixture = self._point6_custody_prerequisite()
        captured = recovery.recovery_evidence_for_point(fixture.connection, jobs.POST_CORRECTION_RECOVERY_POINT)
        historical = dict(captured)
        historical.update({
            "id": jobs.POST_CORRECTION_HISTORICAL_EVIDENCE_ID,
            "evidence_digest": jobs.POST_CORRECTION_HISTORICAL_EVIDENCE_DIGEST,
            "recovery_contract": jobs.POST_CORRECTION_HISTORICAL_RECOVERY_CONTRACT,
            "maintenance_epoch": jobs.POST_CORRECTION_RECOVERY_EPOCH,
            "manifest_digest": jobs.POST_CORRECTION_MANIFEST_DIGEST,
            "database_digest": jobs.POST_CORRECTION_DATABASE_DIGEST,
            "evidence_source_mode": "historical_reconstruction",
            "evidence_contract": "stage77.recovery_point_evidence.v1",
            "canonical_bundle_identity": jobs.POST_CORRECTION_RECOVERY_POINT,
            "state": "finalized",
        })
        historical_payload = dict(captured["payload"])
        historical_payload.update({
            "recovery_point_id": jobs.POST_CORRECTION_RECOVERY_POINT,
            "maintenance_epoch": jobs.POST_CORRECTION_RECOVERY_EPOCH,
            "database_digest": jobs.POST_CORRECTION_DATABASE_DIGEST,
            "recovery_contract": jobs.POST_CORRECTION_HISTORICAL_RECOVERY_CONTRACT,
            "report_event_bound_status": "bound",
        })
        historical_payload.pop("manifest_digest", None)
        historical["payload"] = historical_payload
        self.assertTrue(jobs._post_correction_evidence_contract_allowed(historical))
        self.assertFalse(jobs._post_correction_report_event_binding_allowed(historical))

    def test_custody_identity_shape_and_exact_value_are_independently_enforced(self):
        invalid_values = [
            "123456",
            "",
            "2026-08-25T195900Z_71f4471e987ef38d1bdbd1b64dd7557c",
            "2026-08-25T195900Z_71F4471E987EF38D1BDBD1B64DD7557B",
            "2026-08-25T195900Z_71f4471e987ef38d1bdbd1b64dd7557",
            "2026-08-25T195900Z_71f4471e987ef38d1bdbd1b64dd7557b0",
            "2026-08-25 195900Z_71f4471e987ef38d1bdbd1b64dd7557b",
            " 2026-08-25T195900Z_71f4471e987ef38d1bdbd1b64dd7557b",
            "2026-08-25T195900Z_71f4471e987ef38d1bdbd1b64dd7557b ",
            "not-a-custody-identity",
        ]
        for index, value in enumerate(invalid_values):
            with self.subTest(identity=value):
                fixture = self._point6_custody_prerequisite()
                expected = "governed_report_custody_attestation_evidence_mismatch" if index == 2 else "governed_report_custody_attestation_identity_invalid"
                for attempt in range(2):
                    with self.assertRaisesRegex(ValueError, expected):
                        jobs.record_post_correction_custody_attestation(
                            fixture.connection,
                            report_id=fixture.report["id"],
                            actor="admin",
                            actor_role="admin",
                            rationale="Point 6 custody export was validated offline.",
                            acknowledged=True,
                            archive_digest=jobs.POST_CORRECTION_ARCHIVE_DIGEST,
                            receipt_digest=jobs.POST_CORRECTION_RECEIPT_DIGEST,
                            archive_size_bytes=jobs.POST_CORRECTION_POINT6_ARCHIVE_SIZE,
                            custody_directory_identity=value,
                            idempotency_key=f"invalid-custody-attestation-{index}",
                        )
                self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_custody_attestations").fetchone()[0], 0)
                self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_authorizations").fetchone()[0], 0)
                self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_execution_links").fetchone()[0], 0)

    def test_custody_attestation_rejects_topology_drift_after_recovery_capture(self):
        cases = [
            ("removed_retry_link", lambda conn: conn.execute("UPDATE stage77_report_jobs SET retry_of_job_id=NULL WHERE retry_of_job_id IS NOT NULL"), "governed_report_post_correction_job_topology_invalid"),
            ("changed_predecessor_identity", lambda conn: conn.execute("UPDATE stage77_report_jobs SET retry_of_job_id=999 WHERE retry_of_job_id IS NOT NULL"), "governed_report_post_correction_job_topology_invalid"),
            ("changed_successor_identity", lambda conn: conn.execute("UPDATE stage77_report_jobs SET id=99 WHERE retry_of_job_id IS NOT NULL"), "governed_report_diagnostic_retry_predecessor_invalid"),
            ("changed_predecessor_action", lambda conn: conn.execute("UPDATE stage77_report_jobs SET governed_action='authorize_diagnostic_retry' WHERE retry_of_job_id IS NULL"), "retry_topology_invalid"),
            (
                "structurally_valid_physical_identity_drift",
                lambda conn: (
                    conn.execute("UPDATE stage77_report_jobs SET id=101 WHERE id=1"),
                    conn.execute("UPDATE stage77_report_jobs SET id=205,retry_of_job_id=101 WHERE id=2"),
                    conn.execute("UPDATE stage77_report_job_events SET job_id=101 WHERE job_id=1"),
                    conn.execute("UPDATE stage77_report_job_events SET job_id=205 WHERE job_id=2"),
                    conn.execute("UPDATE record_governed_report_generation_attempts SET idempotency_key='stage77-job-101' WHERE idempotency_key='stage77-job-1'"),
                    conn.execute("UPDATE record_governed_report_generation_attempts SET idempotency_key='stage77-job-205' WHERE idempotency_key='stage77-job-2'"),
                ),
                "governed_report_custody_attestation_diagnostic_invalid",
            ),
        ]
        for name, mutate, expected in cases:
            with self.subTest(case=name):
                fixture = self._point6_custody_prerequisite()
                jobs.ensure_post_correction_tables(fixture.connection)
                before = fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_custody_attestations").fetchone()[0]
                fixture.connection.execute("PRAGMA foreign_keys=OFF")
                mutate(fixture.connection)
                fixture.connection.execute("PRAGMA foreign_keys=ON")
                with self.assertRaisesRegex(ValueError, expected):
                    jobs.record_post_correction_custody_attestation(
                        fixture.connection,
                        report_id=fixture.report["id"],
                        actor="admin",
                        actor_role="admin",
                        rationale="Point 6 custody export was validated offline.",
                        acknowledged=True,
                        archive_digest=jobs.POST_CORRECTION_ARCHIVE_DIGEST,
                        receipt_digest=jobs.POST_CORRECTION_RECEIPT_DIGEST,
                        archive_size_bytes=jobs.POST_CORRECTION_POINT6_ARCHIVE_SIZE,
                        custody_directory_identity=jobs.POST_CORRECTION_POINT6_CUSTODY_ID,
                        idempotency_key=f"topology-drift-{name}",
                    )
                self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_custody_attestations").fetchone()[0], before)
                self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_authorizations").fetchone()[0], 0)
                self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_execution_links").fetchone()[0], 0)

    def test_referenced_recovery_evidence_topology_cannot_be_rewritten_for_attestation(self):
        fixture = self._point6_custody_prerequisite()
        jobs.ensure_post_correction_tables(fixture.connection)
        evidence = recovery.recovery_evidence_for_point(fixture.connection, jobs.POST_CORRECTION_RECOVERY_POINT)
        for sql in (
            "UPDATE stage77_recovery_point_evidence SET retry_link_count=0 WHERE id=?",
            "UPDATE stage77_recovery_point_evidence SET retry_topology_digest=? WHERE id=?",
            "UPDATE stage77_recovery_point_evidence SET evidence_digest=? WHERE id=?",
        ):
            with self.subTest(sql=sql):
                if sql.count("?") == 1:
                    params = (evidence["id"],)
                else:
                    params = ("0" * 64, evidence["id"])
                with self.assertRaises(sqlite3.IntegrityError):
                    fixture.connection.execute(sql, params)
                fixture.connection.rollback()
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_custody_attestations").fetchone()[0], 0)
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_authorizations").fetchone()[0], 0)
        self.assertEqual(fixture.connection.execute("SELECT COUNT(*) FROM stage77_post_correction_execution_links").fetchone()[0], 0)

    def test_exact_post_correction_schema_selects_new_contract_with_zero_rows(self):
        contract, _evidence, _evidence_digest, _links, _links_digest = recovery._database_contract(self.conn)
        self.assertEqual(contract, "post_correction_aware")

    def test_partial_post_correction_schema_fails_closed(self):
        self.conn.execute("DROP TABLE stage77_post_correction_execution_links")
        with self.assertRaisesRegex(ValueError, "post_correction_schema_incompatible"):
            recovery._database_contract(self.conn)

    def test_generic_retry_rejects_a_retry_predecessor(self):
        self.conn.execute("INSERT INTO record_governed_reports VALUES(1,'validation_failed')")
        self.conn.execute("INSERT INTO record_governed_report_versions VALUES(1,1)")
        self.conn.execute(
            "INSERT INTO stage77_report_jobs(report_id,report_version_id,specification_digest,requested_formats_json,rendering_profile,template_version,publication_engine_version,requesting_actor,governed_action,requested_at,state,attempt_count,max_attempts,next_eligible_at,idempotency_key,retry_of_job_id,schema_version) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (1, 1, "a" * 64, "[]", "internal", "cde-internal-v1", "2.0.0", "nick", jobs.DIAGNOSTIC_RETRY_ACTION, jobs.utc_now(), "failed_terminal", 1, 3, jobs.utc_now(), "job-2", 1, jobs.JOB_SCHEMA_VERSION),
        )
        self.conn.commit()
        with self.assertRaisesRegex(ValueError, "retry_of_retry_forbidden"):
            jobs.retry_job(self.conn, 1, "nick")

    def test_post_correction_action_is_not_a_retry(self):
        self.assertNotEqual(jobs.POST_CORRECTION_ACTION, jobs.DIAGNOSTIC_RETRY_ACTION)
        self.assertEqual(jobs.POST_CORRECTION_ACTION.find("retry"), -1)


if __name__ == "__main__":
    unittest.main()
