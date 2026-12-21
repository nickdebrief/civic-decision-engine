import asyncio
import concurrent.futures
import os
import io
import logging
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient
import httpx
from api.main import app
from api import ga4_measurement as mp
from api import ga4_context_authority as authority


class MeasurementProtocolTests(unittest.TestCase):
    def setUp(self):
        self.replay_db = tempfile.TemporaryDirectory()
        self.addCleanup(self.replay_db.cleanup)
        self.authority_root = tempfile.TemporaryDirectory()
        self.addCleanup(self.authority_root.cleanup)
        self.env = patch.dict(os.environ, {
            'CDE_GOOGLE_ANALYTICS_ENABLED': '1', 'CDE_CLARITY_ENABLED': '0',
            'CDE_ANALYTICS_TEST_MODE': '1', 'CDE_GA4_MP_TEST_MEASUREMENT_ID': 'G-S8J333KLY6',
            'CDE_GA4_MP_TEST_API_SECRET': 'synthetic_secret',
            'RECORDS_DB_PATH': os.path.join(self.replay_db.name, 'records.db'),
            'CDE_GA4_CONTEXT_AUTHORITY_ROOT': self.authority_root.name,
            'CDE_GA4_SUPPORTED_RESTORE_BOUNDARY': 'database_only_v1',
        }, clear=False)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.assertTrue(authority.establish('synthetic_secret'))
        self.client = TestClient(app, base_url='https://civicdecisionengine.ie')
        self.headers = {'Origin': 'https://civicdecisionengine.ie', 'Sec-Fetch-Site': 'same-origin'}
        self.good = {'client_id': '12345.67890', 'event': 'page_view',
                     'source': 'search', 'consent': True,
                     'context': mp.page_context('synthetic_secret', '/understanding-the-record')}

    def post(self, data=None, headers=None, url='/_public-analytics-event'):
        return self.client.post(url, json=self.good if data is None else data,
                                headers=self.headers if headers is None else headers)

    def fresh_context(self, path='/understanding-the-record'):
        return mp.page_context('synthetic_secret', path)

    def test_explicit_consent_fixed_payload_and_no_raw_data(self):
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=True) as send:
            response = self.post()
        self.assertEqual(response.status_code, 204)
        measurement, secret, payload = send.await_args.args
        self.assertEqual(measurement, 'G-S8J333KLY6')
        self.assertEqual(secret, 'synthetic_secret')
        self.assertEqual(set(payload), {'client_id', 'consent', 'events'})
        self.assertNotEqual(payload['client_id'], self.good['client_id'])
        self.assertRegex(payload['client_id'], r'^[1-9][0-9]*\.[1-9][0-9]*$')
        self.assertEqual(payload['events'][0]['params'], {
            'page_location': 'https://civicdecisionengine.ie/understanding-the-record',
            'page_title': 'Understanding the Record', 'page_referrer': '', 'cde_source_class': 'search'})
        self.assertEqual(payload['consent'], {'ad_user_data':'DENIED','ad_personalization':'DENIED'})
        self.assertNotIn('user_id', str(payload))

    def test_document_identifier_is_stable_only_for_the_same_random_value(self):
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=True) as send:
            self.post()
            self.post(self.good | {'context': self.fresh_context()})
            self.post(self.good | {'client_id': '12345.67891', 'context': self.fresh_context()})
        values = [call.args[2]['client_id'] for call in send.await_args_list]
        # Provider tasks may complete in either order; the same source random
        # value must nevertheless yield exactly one repeated pseudonym.
        self.assertEqual(len(set(values)), 2)
        self.assertIn(2, [values.count(value) for value in set(values)])

    def test_controller_sequence_admits_one_page_view_then_one_engagement_with_same_context(self):
        """Permanent regression: the controller intentionally reuses its context."""
        context = self.fresh_context()
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=True) as send:
            page_view = self.post(self.good | {'event': 'page_view', 'context': context})
            engagement = self.post(self.good | {'event': 'information_engagement', 'context': context})
        self.assertEqual(page_view.status_code, 204)
        self.assertEqual(engagement.status_code, 204)
        self.assertEqual(send.await_count, 2)
        self.assertEqual([call.args[2]['events'][0]['name'] for call in send.await_args_list],
                         ['page_view', 'information_engagement'])

    def test_disabled_or_wrong_test_property_never_sends(self):
        with patch.dict(os.environ, {'CDE_GOOGLE_ANALYTICS_ENABLED': '0'}), patch.object(mp, 'send_measurement', new_callable=AsyncMock) as send:
            self.assertEqual(self.post().status_code, 403)
            send.assert_not_awaited()
        with patch.dict(os.environ, {'CDE_GA4_MP_TEST_MEASUREMENT_ID': 'G-8405RVT76Q'}), patch.object(mp, 'send_measurement', new_callable=AsyncMock) as send:
            self.assertEqual(self.post().status_code, 403)
            send.assert_not_awaited()

    def test_credentials_and_cross_origin_fail_closed(self):
        for extra in ({'Cookie':'cde_admin_session=synthetic'}, {'Authorization':'Bearer synthetic'},
                      {'X-CDE-Admin-Token':'synthetic'}, {'Origin':'https://evil.example'},
                      {'Sec-Fetch-Site':'cross-site'}):
            with self.subTest(extra=extra), patch.object(mp, 'send_measurement', new_callable=AsyncMock) as send:
                self.assertEqual(self.post(headers=self.headers | extra).status_code, 403)
                send.assert_not_awaited()

    def test_unknown_data_and_invalid_consent_are_rejected(self):
        variants = [self.good | {'case':'synthetic'}, self.good | {'consent':False},
                    self.good | {'event':'record_view'}, self.good | {'event':[]},
                    self.good | {'source':'https://example.test/private?case=synthetic'},
                    self.good | {'client_id':'user@example.test'}, self.good | {'source':{}}]
        for data in variants:
            with self.subTest(data=data), patch.object(mp, 'send_measurement', new_callable=AsyncMock) as send:
                self.assertEqual(self.post(data).status_code, 400)
                send.assert_not_awaited()
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock) as send:
            self.assertEqual(self.post(url='/_public-analytics-event?record=synthetic').status_code, 403)
            send.assert_not_awaited()

    def test_context_binds_fixed_detail_metadata_and_refuses_substitution(self):
        context = mp.page_context('synthetic_secret', '/documents/D-SYNTHETIC')
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=True) as send:
            self.assertEqual(self.post(self.good | {'context': context}).status_code, 204)
        params = send.await_args.args[2]['events'][0]['params']
        self.assertEqual(params['page_location'], 'https://civicdecisionengine.ie/documents/detail')
        self.assertEqual(params['page_title'], 'Document Detail')
        self.assertNotIn('D-SYNTHETIC', str(params))
        forged = context.rsplit('.', 2)[0] + '.record_detail.' + context.rsplit('.', 1)[1]
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock) as send:
            self.assertEqual(self.post(self.good | {'context': forged}).status_code, 403)
            send.assert_not_awaited()

    def test_context_expiry_replay_and_cross_route_reuse_fail_closed(self):
        with patch.object(mp.time, 'time', return_value=1_000):
            context = mp.page_context('synthetic_secret', '/documents/D-SYNTHETIC')
        with patch.object(mp.time, 'time', return_value=1_301):
            self.assertIsNone(mp.context_metadata('synthetic_secret', context))
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=True) as send:
            context = mp.page_context('synthetic_secret', '/documents/D-SYNTHETIC')
            body = self.good | {'context': context}
            self.assertEqual(self.post(body).status_code, 204)
            # The second submission could originate from a replay or another
            # route: it is rejected without accepting caller-supplied paths.
            self.assertEqual(self.post(body).status_code, 403)
            send.assert_awaited_once()

    def test_event_specific_duplicates_and_reordered_engagement_fail_closed(self):
        context = self.fresh_context()
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=True) as send:
            self.assertEqual(self.post(self.good | {'event': 'information_engagement', 'context': context}).status_code, 403)
            self.assertEqual(self.post(self.good | {'event': 'page_view', 'context': context}).status_code, 204)
            self.assertEqual(self.post(self.good | {'event': 'page_view', 'context': context}).status_code, 403)
            self.assertEqual(self.post(self.good | {'event': 'information_engagement', 'context': context}).status_code, 204)
            self.assertEqual(self.post(self.good | {'event': 'information_engagement', 'context': context}).status_code, 403)
            self.assertEqual(send.await_count, 2)

    def test_concurrent_duplicate_admission_is_atomic(self):
        context = self.fresh_context()
        def submit():
            return mp.admit_context_event('synthetic_secret', context, 'page_view')
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: submit(), range(2)))
        self.assertEqual(sum(value is not None for value in results), 1)

    def test_database_restore_cannot_revive_context_after_authority_advance(self):
        context = self.fresh_context()
        self.assertIsNotNone(mp.admit_context_event('synthetic_secret', context, 'page_view'))
        # This models a database-only restoration: the external-to-database
        # authority advances before the restored database can be re-enabled.
        self.assertTrue(authority.establish('synthetic_secret'))
        self.assertIsNone(mp.context_metadata('synthetic_secret', context))
        self.assertIsNone(mp.admit_context_event('synthetic_secret', context, 'information_engagement'))

    def test_missing_or_disabled_authority_fails_closed(self):
        self.assertTrue(authority.disable_for_unsupported_operation('synthetic_secret'))
        self.assertIsNone(self.fresh_context())
        self.assertTrue(authority.establish('synthetic_secret'))
        self.assertIsNotNone(self.fresh_context())

    def test_cleanup_is_bounded_and_removes_only_long_expired_security_rows(self):
        import sqlite3
        self.assertTrue(mp.cleanup_expired_admissions(now=100_000))
        conn = sqlite3.connect(os.environ['RECORDS_DB_PATH'])
        try:
            conn.executemany('INSERT INTO ga4_context_event_admissions VALUES (?, ?, ?)',
                             [(bytes(str(i), 'ascii'), 'page_view', 1) for i in range(300)])
            conn.commit()
        finally:
            conn.close()
        self.assertTrue(mp.cleanup_expired_admissions(now=100_000))
        conn = sqlite3.connect(os.environ['RECORDS_DB_PATH'])
        try:
            self.assertEqual(conn.execute('SELECT count(*) FROM ga4_context_event_admissions').fetchone()[0], 0)
        finally:
            conn.close()

    def test_provider_failure_consumes_event_without_retrying_external_delivery(self):
        context = self.fresh_context()
        body = self.good | {'context': context}
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=False) as send:
            self.assertEqual(self.post(body).status_code, 503)
            self.assertEqual(self.post(body).status_code, 403)
            send.assert_awaited_once()

    def test_detail_and_verification_reject_information_engagement(self):
        for path in ('/documents/D-SYNTHETIC', '/records/R-SYNTHETIC', '/verify/R-SYNTHETIC'):
            with self.subTest(path=path), patch.object(mp, 'send_measurement', new_callable=AsyncMock) as send:
                body = self.good | {'event': 'information_engagement', 'context': mp.page_context('synthetic_secret', path)}
                self.assertEqual(self.post(body).status_code, 403)
                send.assert_not_awaited()

    def test_rate_cap_and_provider_failure_do_not_disclose_secret(self):
        with patch.object(mp, '_admit', return_value=False), patch.object(mp, 'send_measurement', new_callable=AsyncMock) as send:
            self.assertEqual(self.post().status_code, 429)
            send.assert_not_awaited()
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=False):
            response = self.post(self.good | {'context': self.fresh_context()})
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('synthetic_secret', response.text)
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, side_effect=RuntimeError('synthetic_secret')):
            response = self.post(self.good | {'context': self.fresh_context()})
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('synthetic_secret', response.text)

    def test_missing_secret_fails_closed(self):
        with patch.dict(os.environ, {'CDE_GA4_MP_TEST_API_SECRET': ''}):
            self.assertEqual(self.post().status_code, 403)

    def test_secret_value_accepts_printable_characters_without_logging(self):
        with patch.dict(os.environ, {'CDE_GA4_MP_TEST_API_SECRET': 'synthetic+/=é'}):
            self.assertTrue(authority.establish('synthetic+/=é'))
            with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=True) as send:
                response = self.post(self.good | {'context': mp.page_context('synthetic+/=é', '/understanding-the-record')})
            self.assertEqual(response.status_code, 204)
            self.assertNotIn('synthetic', response.text)
            send.assert_awaited_once()
        for value in ('', 'test secret', 'test\nsecret'):
            with self.subTest(value=value), patch.dict(os.environ, {'CDE_GA4_MP_TEST_API_SECRET': value}):
                self.assertEqual(self.post().status_code, 403)

    def test_provider_transport_redacts_errors_and_rejects_redirects(self):
        synthetic_secret = 'test+secret/='
        sink = io.StringIO()
        handler = logging.StreamHandler(sink)
        root = logging.getLogger()
        root.addHandler(handler)
        self.addCleanup(root.removeHandler, handler)
        opener = MagicMock()
        opener.open.side_effect = OSError('synthetic exception includes ' + synthetic_secret)
        with patch.object(mp.urllib.request, 'build_opener', return_value=opener) as build:
            self.assertFalse(mp._send_blocking('G-S8J333KLY6', synthetic_secret, {'events': []}))
        self.assertNotIn(synthetic_secret, sink.getvalue())
        self.assertIsInstance(build.call_args.args[0], mp._NoRedirect)
        self.assertIsNone(mp._NoRedirect().redirect_request(None, None, 302, '', {}, 'https://elsewhere.test'))


class InFlightTransitionTests(unittest.IsolatedAsyncioTestCase):
    async def test_anonymous_request_may_finish_but_new_authenticated_request_is_refused(self):
        root = tempfile.TemporaryDirectory()
        self.addAsyncCleanup(root.cleanup)
        env = {'CDE_GOOGLE_ANALYTICS_ENABLED':'1', 'CDE_CLARITY_ENABLED':'0',
               'CDE_ANALYTICS_TEST_MODE':'1', 'CDE_GA4_MP_TEST_MEASUREMENT_ID':'G-S8J333KLY6',
               'CDE_GA4_MP_TEST_API_SECRET':'synthetic_secret',
               'CDE_GA4_CONTEXT_AUTHORITY_ROOT': root.name,
               'CDE_GA4_SUPPORTED_RESTORE_BOUNDARY':'database_only_v1'}
        started, release = asyncio.Event(), asyncio.Event()
        async def inert_provider(*args):
            self.assertNotIn('cde_admin_session', str(args[2]))
            self.assertNotIn('user_id', args[2])
            started.set()
            await release.wait()
            return True
        headers = {'Origin':'https://civicdecisionengine.ie','Sec-Fetch-Site':'same-origin'}
        with patch.dict(os.environ, env, clear=False), patch.object(mp, 'send_measurement', side_effect=inert_provider):
            self.assertTrue(authority.establish('synthetic_secret'))
            body = {'client_id':'12345.67890','event':'page_view','source':'direct_or_unknown','consent':True,
                    'context': mp.page_context('synthetic_secret', '/understanding-the-record')}
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://civicdecisionengine.ie') as client:
                pending = asyncio.create_task(client.post('/_public-analytics-event', json=body, headers=headers))
                await asyncio.wait_for(started.wait(), timeout=2)
                # Admission is already durable before provider I/O.  A later
                # authority advance blocks new contexts, but cannot retract an
                # already admitted external request.
                self.assertTrue(authority.establish('synthetic_secret'))
                refused = await client.post('/_public-analytics-event', json=body,
                                            headers=headers | {'Cookie':'cde_admin_session=synthetic'})
                self.assertEqual(refused.status_code, 403)
                release.set()
                self.assertEqual((await pending).status_code, 204)


if __name__ == '__main__':
    unittest.main()
