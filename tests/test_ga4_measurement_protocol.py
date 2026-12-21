import asyncio
import os
import io
import logging
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient
import httpx
from api.main import app
from api import ga4_measurement as mp


class MeasurementProtocolTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            'CDE_GOOGLE_ANALYTICS_ENABLED': '1', 'CDE_CLARITY_ENABLED': '0',
            'CDE_ANALYTICS_TEST_MODE': '1', 'CDE_GA4_MP_TEST_MEASUREMENT_ID': 'G-S8J333KLY6',
            'CDE_GA4_MP_TEST_API_SECRET': 'synthetic_secret',
        }, clear=False)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.client = TestClient(app, base_url='https://civicdecisionengine.ie')
        self.headers = {'Origin': 'https://civicdecisionengine.ie', 'Sec-Fetch-Site': 'same-origin'}
        self.good = {'client_id': '12345.67890', 'event': 'page_view',
                     'source': 'search', 'consent': True}

    def post(self, data=None, headers=None, url='/_public-analytics-event'):
        return self.client.post(url, json=self.good if data is None else data,
                                headers=self.headers if headers is None else headers)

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
            self.post(self.good | {'event': 'information_engagement'})
            self.post(self.good | {'client_id': '12345.67891'})
        values = [call.args[2]['client_id'] for call in send.await_args_list]
        self.assertEqual(values[0], values[1])
        self.assertNotEqual(values[0], values[2])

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

    def test_rate_cap_and_provider_failure_do_not_disclose_secret(self):
        with patch.object(mp, '_admit', return_value=False), patch.object(mp, 'send_measurement', new_callable=AsyncMock) as send:
            self.assertEqual(self.post().status_code, 429)
            send.assert_not_awaited()
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=False):
            response = self.post()
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('synthetic_secret', response.text)
        with patch.object(mp, 'send_measurement', new_callable=AsyncMock, side_effect=RuntimeError('synthetic_secret')):
            response = self.post()
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('synthetic_secret', response.text)

    def test_missing_secret_fails_closed(self):
        with patch.dict(os.environ, {'CDE_GA4_MP_TEST_API_SECRET': ''}):
            self.assertEqual(self.post().status_code, 403)

    def test_secret_value_accepts_printable_characters_without_logging(self):
        with patch.dict(os.environ, {'CDE_GA4_MP_TEST_API_SECRET': 'synthetic+/=é'}):
            with patch.object(mp, 'send_measurement', new_callable=AsyncMock, return_value=True) as send:
                response = self.post()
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
        env = {'CDE_GOOGLE_ANALYTICS_ENABLED':'1', 'CDE_CLARITY_ENABLED':'0',
               'CDE_ANALYTICS_TEST_MODE':'1', 'CDE_GA4_MP_TEST_MEASUREMENT_ID':'G-S8J333KLY6',
               'CDE_GA4_MP_TEST_API_SECRET':'synthetic_secret'}
        started, release = asyncio.Event(), asyncio.Event()
        async def inert_provider(*args):
            self.assertNotIn('cde_admin_session', str(args[2]))
            self.assertNotIn('user_id', args[2])
            started.set()
            await release.wait()
            return True
        body = {'client_id':'12345.67890','event':'page_view','source':'direct_or_unknown','consent':True}
        headers = {'Origin':'https://civicdecisionengine.ie','Sec-Fetch-Site':'same-origin'}
        with patch.dict(os.environ, env, clear=False), patch.object(mp, 'send_measurement', side_effect=inert_provider):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://civicdecisionengine.ie') as client:
                pending = asyncio.create_task(client.post('/_public-analytics-event', json=body, headers=headers))
                await asyncio.wait_for(started.wait(), timeout=2)
                refused = await client.post('/_public-analytics-event', json=body,
                                            headers=headers | {'Cookie':'cde_admin_session=synthetic'})
                self.assertEqual(refused.status_code, 403)
                release.set()
                self.assertEqual((await pending).status_code, 204)


if __name__ == '__main__':
    unittest.main()
