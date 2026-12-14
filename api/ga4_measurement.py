"""Narrow, default-off first-party GA4 Measurement Protocol collection."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from fastapi import APIRouter, Request
from fastapi.responses import Response
from api.public_origin import google_analytics_is_enabled

router = APIRouter()
_CLIENT = re.compile(r'[1-9][0-9]{0,9}\.[1-9][0-9]{0,9}\Z')
_EVENTS = frozenset({'page_view', 'information_engagement'})
_SOURCES = frozenset({'search', 'external', 'direct_or_unknown'})
_lock = threading.Lock()
_outbound_slots = threading.BoundedSemaphore(8)
_window = 0.0
_count = 0


def canonical_information_request_filter(request: Request) -> bool:
    """Require the exact anonymous public page using only raw ASGI data."""
    scope = request.scope
    if (scope.get('type') != 'http' or scope.get('method') != 'GET'
            or scope.get('path') != '/understanding-the-record'
            or scope.get('raw_path') != b'/understanding-the-record'
            or scope.get('query_string') != b'' or scope.get('root_path', '') != ''
            or any(key in scope for key in ('user', 'auth', 'session'))):
        return False
    headers = scope.get('headers')
    if not isinstance(headers, (list, tuple)) or any(
            not isinstance(pair, (list, tuple)) or len(pair) != 2
            or not all(isinstance(value, bytes) for value in pair) for pair in headers):
        return False
    if any(not re.fullmatch(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+", name)
           or any(byte < 32 and byte != 9 or byte == 127 for byte in value)
           for name, value in headers):
        return False
    hosts = [value.lower() for name, value in headers if name.lower() == b'host']
    if len(hosts) != 1 or hosts[0] not in {b'civicdecisionengine.ie', b'civicdecisionengine.ie:443'}:
        return False
    names = {name.lower() for name, _ in headers}
    return not names.intersection({b'cookie', b'authorization', b'proxy-authorization',
        b'x-cde-admin-token', b'x-forwarded-user', b'x-remote-user', b'remote-user',
        b'x-auth-request-user', b'x-authenticated-user'})


def configuration():
    """Never print or return secrets to the client; test mode has a fixed ID."""
    if not google_analytics_is_enabled():
        return None
    if os.getenv('CDE_ANALYTICS_TEST_MODE') == '1':
        measurement = os.getenv('CDE_GA4_MP_TEST_MEASUREMENT_ID', '')
        secret = os.getenv('CDE_GA4_MP_TEST_API_SECRET', '')
        if measurement != 'G-S8J333KLY6':
            return None
    else:
        measurement = 'G-8405RVT76Q'
        secret = os.getenv('CDE_GA4_MP_API_SECRET', '')
    # Google does not document an alphabet for this value. urllib URL-encodes
    # it; reject empty, oversized, whitespace or control characters only.
    if not (1 <= len(secret) <= 512 and all(c.isprintable() and not c.isspace() for c in secret)):
        return None
    return measurement, secret


def eligible(request: Request) -> bool:
    if (request.headers.get('origin') != 'https://civicdecisionengine.ie'
            or request.headers.get('sec-fetch-site', 'same-origin') != 'same-origin'
            or request.headers.getlist('cookie')
            or request.scope.get('query_string') != b''):
        return False
    scope = dict(request.scope)
    scope.update(method='GET', path='/understanding-the-record', raw_path=b'/understanding-the-record')
    return canonical_information_request_filter(Request(scope))


def _admit() -> bool:
    """A bounded per-process volume cap; intentionally stores no IP or identity."""
    global _window, _count
    now = time.monotonic()
    with _lock:
        if now - _window >= 60:
            _window, _count = now, 0
        if _count >= 120:
            return False
        _count += 1
        return True


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _send_blocking(measurement: str, secret: str, payload: dict) -> bool:
    # urllib does not emit HTTP request INFO logs by default. Deployment
    # instrumentation must not record outgoing URLs: they contain a secret.
    try:
        query = urllib.parse.urlencode({'measurement_id': measurement, 'api_secret': secret})
        request = urllib.request.Request('https://region1.google-analytics.com/mp/collect?' + query,
                                         data=json.dumps(payload).encode('utf-8'),
                                         headers={'Content-Type': 'application/json'}, method='POST')
        with urllib.request.build_opener(_NoRedirect()).open(request, timeout=4.0) as response:
            return 200 <= response.status < 300
    except Exception:
        # No exception text is logged: it can include the secret-bearing URL.
        return False


async def send_measurement(measurement: str, secret: str, payload: dict) -> bool:
    return await asyncio.to_thread(_send_blocking, measurement, secret, payload)


@router.post('/_public-analytics-event', include_in_schema=False)
async def collect(request: Request):
    cfg = configuration()
    if cfg is None or not eligible(request):
        return Response(status_code=403, headers={'Cache-Control': 'no-store'})
    if request.headers.get('content-type', '').split(';', 1)[0].strip().lower() != 'application/json':
        return Response(status_code=400, headers={'Cache-Control': 'no-store'})
    data = bytearray()
    async for part in request.stream():
        data.extend(part)
        if len(data) > 512:
            return Response(status_code=413, headers={'Cache-Control': 'no-store'})
    try:
        item = json.loads(data)
    except (ValueError, UnicodeDecodeError):
        return Response(status_code=400, headers={'Cache-Control': 'no-store'})
    if (not isinstance(item, dict) or set(item) != {'client_id', 'event', 'source', 'consent'}
            or item.get('consent') is not True
            or not isinstance(item.get('client_id'), str) or not _CLIENT.fullmatch(item['client_id'])
            or not isinstance(item.get('event'), str) or not isinstance(item.get('source'), str)
            or item.get('event') not in _EVENTS or item.get('source') not in _SOURCES):
        return Response(status_code=400, headers={'Cache-Control': 'no-store'})
    if not _admit() or not _outbound_slots.acquire(blocking=False):
        return Response(status_code=429, headers={'Cache-Control': 'no-store'})
    # Transform the random document value with a domain-separated keyed hash.
    # This prevents direct reflection of an arbitrary caller-supplied number
    # into Google while keeping a stable pseudonym within the document.
    digest = hmac.new(cfg[1].encode('utf-8'), b'cde-ga4-document-v1:' + item['client_id'].encode('ascii'), hashlib.sha256).digest()
    provider_client_id = f'{int.from_bytes(digest[:4], "big") + 1}.{int.from_bytes(digest[4:8], "big") + 1}'
    payload = {'client_id': provider_client_id,
               'consent': {'ad_user_data': 'DENIED', 'ad_personalization': 'DENIED'},
               'events': [{'name': item['event'], 'params': {
                   'page_location': 'https://civicdecisionengine.ie/understanding-the-record',
                   'page_title': 'Understanding the Record', 'page_referrer': '',
                   'cde_source_class': item['source']}}]}
    task = asyncio.create_task(send_measurement(*cfg, payload))
    task.add_done_callback(lambda _: _outbound_slots.release())
    try:
        # A disconnected visitor must not release capacity while the already
        # authorised provider request is still running in a worker thread.
        ok = await asyncio.shield(task)
    except Exception:
        ok = False
    return Response(status_code=204 if ok else 503, headers={'Cache-Control': 'no-store'})
