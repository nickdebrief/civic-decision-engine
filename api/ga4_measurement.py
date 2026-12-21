"""Narrow, default-off first-party GA4 Measurement Protocol collection."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

from fastapi import APIRouter, Request
from fastapi.responses import Response
from api.public_origin import google_analytics_is_enabled
from api import ga4_context_authority

router = APIRouter()
_CLIENT = re.compile(r'[1-9][0-9]{0,9}\.[1-9][0-9]{0,9}\Z')
_EVENTS = frozenset({'page_view', 'information_engagement'})
_SOURCES = frozenset({'search', 'external', 'direct_or_unknown'})
_CONTEXT_TTL_SECONDS = 300
_PHYSICAL_RETENTION_SECONDS = 24 * 60 * 60
_CLEANUP_BATCH = 256
_CLEANUP_MAX_BATCHES = 8
_CLEANUP_MAX_SECONDS = 1.0
_CLEANUP_INTERVAL_SECONDS = 300
_ROUTE_METADATA = {
    '/': ('home', '/home', 'Civic Decision Engine', frozenset(_EVENTS)),
    '/understanding-the-record': ('orientation', '/understanding-the-record', 'Understanding the Record', frozenset(_EVENTS)),
    '/understanding-the-record/synthetic-example': ('orientation_example', '/understanding-the-record/example', 'Understanding the Record Example', frozenset({'page_view'})),
    '/archive': ('archive_list', '/archive', 'Public Archive', frozenset(_EVENTS)),
    '/associations': ('association_list', '/associations', 'Associations', frozenset(_EVENTS)),
    '/collections': ('collection_list', '/collections', 'Collections', frozenset(_EVENTS)),
    '/conditions': ('condition_list', '/conditions', 'Conditions', frozenset(_EVENTS)),
    '/conditions/map': ('condition_map', '/conditions/map', 'Condition Map', frozenset(_EVENTS)),
    '/determinations': ('determination_list', '/determinations', 'Published Determinations', frozenset(_EVENTS)),
    '/documents': ('document_list', '/documents', 'Public Documents', frozenset(_EVENTS)),
    '/records': ('record_list', '/records', 'Public Records', frozenset(_EVENTS)),
    '/transmissions': ('transmission_list', '/transmissions', 'Public Transmissions', frozenset(_EVENTS)),
    '/traceability': ('traceability', '/traceability', 'Traceability', frozenset(_EVENTS)),
    '/stats': ('statistics', '/stats', 'Statistics', frozenset(_EVENTS)),
    '/stats/timeline': ('statistics_timeline', '/stats/timeline', 'Statistics Timeline', frozenset(_EVENTS)),
    '/graph': ('graph', '/graph', 'Graph', frozenset(_EVENTS)),
    '/patterns': ('patterns', '/patterns', 'Patterns', frozenset(_EVENTS)),
    '/api/docs': ('api_docs', '/api/docs', 'API Documentation', frozenset({'page_view'})),
}
_lock = threading.Lock()
_outbound_slots = threading.BoundedSemaphore(8)
_window = 0.0
_count = 0
_cleanup_lock = threading.Lock()
_cleanup_healthy = True
_cleanup_last = {'ok': True, 'rows': 0, 'remaining': 0, 'at': 0}


def route_metadata(path: str):
    """Return only Founder-approved fixed metadata for an exact public path."""
    direct = _ROUTE_METADATA.get(path)
    if direct is not None:
        return direct
    for pattern, value in (
        (r'/associations/[^/]+', ('association_detail', '/associations/detail', 'Association Detail', frozenset({'page_view'}))),
        (r'/collections/[^/]+', ('collection_detail', '/collections/detail', 'Collection Detail', frozenset({'page_view'}))),
        (r'/conditions/[^/]+', ('condition_detail', '/conditions/detail', 'Condition Detail', frozenset({'page_view'}))),
        (r'/determinations/[^/]+', ('determination_detail', '/determinations/detail', 'Determination Detail', frozenset({'page_view'}))),
        (r'/documents/[^/]+', ('document_detail', '/documents/detail', 'Document Detail', frozenset({'page_view'}))),
        (r'/records/[^/]+', ('record_detail', '/records/detail', 'Record Detail', frozenset({'page_view'}))),
        (r'/transmissions/[^/]+', ('transmission_detail', '/transmissions/detail', 'Transmission Detail', frozenset({'page_view'}))),
        (r'/verify/[^/]+', ('record_verify', '/records/verify', 'Record Verification', frozenset({'page_view'}))),
    ):
        if re.fullmatch(pattern, path):
            return value
    return None


def canonical_information_request_filter(request: Request, path: str | None = None) -> bool:
    """Require an exact, anonymous, query-free canonical public HTML context."""
    scope = request.scope
    expected_path = path or scope.get('path')
    if (scope.get('type') != 'http' or scope.get('method') != 'GET'
            or not isinstance(expected_path, str)
            or scope.get('path') != expected_path
            or scope.get('raw_path') != expected_path.encode('utf-8')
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


def _context_key(secret: str) -> bytes:
    return hmac.new(secret.encode('utf-8'), b'cde-ga4-page-context-v1', hashlib.sha256).digest()


def page_context(secret: str, path: str) -> str | None:
    """Mint a short-lived opaque binding for the rendered fixed route family."""
    metadata = route_metadata(path)
    if metadata is None:
        return None
    with ga4_context_authority.guard(secret) as authority:
        if authority is None or not authority['enabled']:
            return None
        issued = int(time.time())
        nonce = secrets.token_urlsafe(12)
        body = f"{issued}.{nonce}.{metadata[0]}.{authority['epoch']}".encode('ascii')
        signature = hmac.new(_context_key(secret), body, hashlib.sha256).hexdigest()
        return body.decode('ascii') + '.' + signature


def context_metadata(secret: str, token: object):
    """Validate an opaque rendered-page context; callers cannot select metadata."""
    if not isinstance(token, str) or len(token) > 256:
        return None
    parts = token.split('.')
    if len(parts) != 5 or not parts[0].isdigit() or not re.fullmatch(r'[A-Za-z0-9_-]{16,64}', parts[1]) or not re.fullmatch(r'[a-z_]{1,48}', parts[2]) or not parts[3].isdigit() or not re.fullmatch(r'[0-9a-f]{64}', parts[4]):
        return None
    issued = int(parts[0])
    if issued > int(time.time()) + 5 or int(time.time()) - issued > _CONTEXT_TTL_SECONDS:
        return None
    body = '.'.join(parts[:4]).encode('ascii')
    expected = hmac.new(_context_key(secret), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(parts[4], expected):
        return None
    with ga4_context_authority.guard(secret) as authority:
        if authority is None or not authority['enabled'] or authority['epoch'] != int(parts[3]):
            return None
    for metadata in list(_ROUTE_METADATA.values()) + [
        ('association_detail', '/associations/detail', 'Association Detail', frozenset({'page_view'})),
        ('collection_detail', '/collections/detail', 'Collection Detail', frozenset({'page_view'})),
        ('condition_detail', '/conditions/detail', 'Condition Detail', frozenset({'page_view'})),
        ('determination_detail', '/determinations/detail', 'Determination Detail', frozenset({'page_view'})),
        ('document_detail', '/documents/detail', 'Document Detail', frozenset({'page_view'})),
        ('record_detail', '/records/detail', 'Record Detail', frozenset({'page_view'})),
        ('transmission_detail', '/transmissions/detail', 'Transmission Detail', frozenset({'page_view'})),
        ('record_verify', '/records/verify', 'Record Verification', frozenset({'page_view'})),
    ]:
        if metadata[0] == parts[2]:
            return metadata
    return None


def _replay_database() -> Path:
    """Use the existing service database; no analytics service is introduced."""
    return Path(os.getenv('RECORDS_DB_PATH', 'records.db'))


def cleanup_status() -> dict:
    """Small operational state only; it contains no analytics subject data."""
    with _cleanup_lock:
        return dict(_cleanup_last) | {'healthy': _cleanup_healthy,
                                      'interval_seconds': _CLEANUP_INTERVAL_SECONDS,
                                      'maximum_rows_per_run': _CLEANUP_BATCH * _CLEANUP_MAX_BATCHES}


def cleanup_expired_admissions(now: int | None = None) -> bool:
    """Delete only bounded, long-expired GA4 security rows.

    This is GA4-specific housekeeping, not a general retention executor.
    Downtime can delay the 24-hour operational target; a failure returns false
    so callers deny new analytics admission rather than silently retaining
    unbounded state.
    """
    global _cleanup_healthy, _cleanup_last
    started = time.monotonic()
    removed = 0
    remaining = 0
    try:
        conn = sqlite3.connect(_replay_database(), timeout=2, isolation_level=None)
        try:
            conn.execute('''CREATE TABLE IF NOT EXISTS ga4_context_event_admissions (
                context_digest BLOB NOT NULL, event_name TEXT NOT NULL,
                expires_at INTEGER NOT NULL,
                PRIMARY KEY(context_digest, event_name))''')
            cutoff = (int(time.time()) if now is None else now) - _PHYSICAL_RETENTION_SECONDS
            for _ in range(_CLEANUP_MAX_BATCHES):
                if time.monotonic() - started >= _CLEANUP_MAX_SECONDS:
                    break
                conn.execute('BEGIN IMMEDIATE')
                cursor = conn.execute('''DELETE FROM ga4_context_event_admissions WHERE rowid IN (
                    SELECT rowid FROM ga4_context_event_admissions WHERE expires_at <= ?
                    ORDER BY expires_at LIMIT ?)''', (cutoff, _CLEANUP_BATCH))
                conn.execute('COMMIT')
                deleted = cursor.rowcount
                removed += deleted
                if deleted < _CLEANUP_BATCH:
                    break
            remaining = conn.execute('SELECT count(*) FROM ga4_context_event_admissions WHERE expires_at <= ?',
                                     (cutoff,)).fetchone()[0]
            with _cleanup_lock:
                _cleanup_healthy = True
                _cleanup_last = {'ok': True, 'rows': removed, 'remaining': remaining, 'at': int(time.time())}
            return True
        finally:
            conn.close()
    except (sqlite3.Error, OSError):
        with _cleanup_lock:
            _cleanup_healthy = False
            _cleanup_last = {'ok': False, 'rows': removed, 'remaining': remaining, 'at': int(time.time())}
        return False


async def periodic_cleanup(stop: asyncio.Event) -> None:
    """GA4-only idle maintenance; failure disables analytics but not the app."""
    while not stop.is_set():
        cleanup_expired_admissions()
        try:
            await asyncio.wait_for(stop.wait(), timeout=_CLEANUP_INTERVAL_SECONDS)
        except asyncio.TimeoutError:
            pass


def admit_context_event(secret: str, token: object, event: str):
    """Atomically admit each permitted event once for a rendered context.

    The existing durable service database stores only a keyed digest, event name
    and short expiry.  It stores no token, visitor identifier, path or content.
    SQLite's unique key is the cross-process admission boundary for the
    supported one-replica topology.  A database failure therefore fails closed.
    """
    metadata = context_metadata(secret, token)
    if metadata is None or not isinstance(token, str) or event not in metadata[3]:
        return None
    if not cleanup_expired_admissions() or not cleanup_status()['healthy']:
        return None
    issued = int(token.split('.', 1)[0])
    expires = issued + _CONTEXT_TTL_SECONDS
    digest = hmac.new(_context_key(secret), token.encode('ascii'), hashlib.sha256).digest()
    try:
        # Hold the shared authority lock through SQLite commit.  Authority
        # advancement takes the exclusive lock, so a stale context cannot be
        # admitted concurrently with a boundary transition.
        with ga4_context_authority.guard(secret) as authority:
            if authority is None or not authority['enabled'] or authority['epoch'] != int(token.split('.')[3]):
                return None
            conn = sqlite3.connect(_replay_database(), timeout=2, isolation_level=None)
            try:
                conn.execute('BEGIN IMMEDIATE')
                conn.execute('''CREATE TABLE IF NOT EXISTS ga4_context_event_admissions (
                    context_digest BLOB NOT NULL,
                    event_name TEXT NOT NULL CHECK(event_name IN ('page_view', 'information_engagement')),
                    expires_at INTEGER NOT NULL,
                    PRIMARY KEY(context_digest, event_name)
                )''')
                conn.execute('DELETE FROM ga4_context_event_admissions WHERE expires_at <= ?', (int(time.time()),))
                if event == 'information_engagement':
                    row = conn.execute('SELECT 1 FROM ga4_context_event_admissions WHERE context_digest = ? AND event_name = ?',
                                       (digest, 'page_view')).fetchone()
                    if row is None:
                        conn.execute('ROLLBACK')
                        return None
                conn.execute('INSERT INTO ga4_context_event_admissions(context_digest, event_name, expires_at) VALUES (?, ?, ?)',
                             (digest, event, expires))
                conn.execute('COMMIT')
            finally:
                conn.close()
    except (sqlite3.Error, OSError):
        return None
    return metadata


def eligible(request: Request) -> bool:
    if (request.headers.get('origin') != 'https://civicdecisionengine.ie'
            or request.headers.get('sec-fetch-site', 'same-origin') != 'same-origin'
            or request.headers.getlist('cookie')
            or request.scope.get('query_string') != b''
            or any(request.headers.get(name) for name in (
                'authorization', 'proxy-authorization', 'x-cde-admin-token',
                'x-forwarded-user', 'x-remote-user', 'remote-user',
                'x-auth-request-user', 'x-authenticated-user'))):
        return False
    return True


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
    if (not isinstance(item, dict) or set(item) != {'client_id', 'event', 'source', 'consent', 'context'}
            or item.get('consent') is not True
            or not isinstance(item.get('client_id'), str) or not _CLIENT.fullmatch(item['client_id'])
            or not isinstance(item.get('event'), str) or not isinstance(item.get('source'), str)
            or item.get('event') not in _EVENTS or item.get('source') not in _SOURCES):
        return Response(status_code=400, headers={'Cache-Control': 'no-store'})
    metadata = admit_context_event(cfg[1], item.get('context'), item['event'])
    if metadata is None:
        return Response(status_code=403, headers={'Cache-Control': 'no-store'})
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
                   'page_location': 'https://civicdecisionengine.ie' + metadata[1],
                   'page_title': metadata[2], 'page_referrer': '',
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
