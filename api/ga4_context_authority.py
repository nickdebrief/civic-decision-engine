"""GA4-only recovery-root context authority.

This is deliberately outside the governed SQLite database.  It protects
ordinary database-only restoration from reviving an old admission ledger.  It
does not, and cannot, detect restoration of the whole authority volume.
"""
from __future__ import annotations

import contextlib
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - supported runtime is POSIX
    fcntl = None

_SCHEMA = 'cde.ga4.context-authority.v1'
_BOUNDARY = 'database_only_v1'


def configured_root() -> Path | None:
    value = os.getenv('CDE_GA4_CONTEXT_AUTHORITY_ROOT', '')
    if not value:
        return None
    root = Path(value)
    try:
        if root.is_symlink() or not root.is_dir():
            return None
        return root.resolve(strict=True)
    except OSError:
        return None


def _key(secret: str) -> bytes:
    return hmac.new(secret.encode('utf-8'), b'cde-ga4-context-authority-v1', hashlib.sha256).digest()


def _paths(root: Path) -> tuple[Path, Path]:
    return root / 'authority.json', root / 'authority.lock'


def _mac(secret: str, payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return hmac.new(_key(secret), canonical, hashlib.sha256).hexdigest()


def _validate(secret: str, item: object) -> dict | None:
    if not isinstance(item, dict) or set(item) != {'schema', 'epoch', 'enabled', 'established_at', 'operation_id', 'mac'}:
        return None
    payload = {key: item[key] for key in item if key != 'mac'}
    if (payload['schema'] != _SCHEMA or not isinstance(payload['epoch'], int) or payload['epoch'] < 1
            or not isinstance(payload['enabled'], bool) or not isinstance(payload['established_at'], int)
            or not isinstance(payload['operation_id'], str) or not 16 <= len(payload['operation_id']) <= 96
            or not all(c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in payload['operation_id'])
            or not isinstance(item['mac'], str) or not hmac.compare_digest(item['mac'], _mac(secret, payload))):
        return None
    return payload


@contextlib.contextmanager
def guard(secret: str, exclusive: bool = False):
    """Lock, validate, and yield current authority; failure is fail-closed."""
    root = configured_root()
    if root is None or os.getenv('CDE_GA4_SUPPORTED_RESTORE_BOUNDARY') != _BOUNDARY or fcntl is None:
        yield None
        return
    record, lock = _paths(root)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
            try:
                with record.open('rb') as handle:
                    authority = _validate(secret, json.loads(handle.read().decode('utf-8')))
            except FileNotFoundError:
                authority = None
            yield authority
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
    except (OSError, ValueError, UnicodeDecodeError):
        yield None


def _write_locked(secret: str, root: Path, payload: dict) -> bool:
    record, _ = _paths(root)
    encoded = json.dumps(payload | {'mac': _mac(secret, payload)}, sort_keys=True, separators=(',', ':')).encode('utf-8')
    temporary = root / ('.authority-' + secrets.token_urlsafe(12) + '.tmp')
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, encoded)
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(temporary, record)
        directory = os.open(root, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        return True
    except OSError:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def establish(secret: str, *, enable: bool = True) -> bool:
    """Create a fresh authority or advance it under an exclusive fence."""
    root = configured_root()
    if root is None or os.getenv('CDE_GA4_SUPPORTED_RESTORE_BOUNDARY') != _BOUNDARY:
        return False
    with guard(secret, exclusive=True) as previous:
        epoch = 1 if previous is None else previous['epoch'] + 1
        payload = {'schema': _SCHEMA, 'epoch': epoch, 'enabled': enable,
                   'established_at': int(time.time()), 'operation_id': secrets.token_urlsafe(18)}
        return _write_locked(secret, root, payload)


def disable_for_unsupported_operation(secret: str) -> bool:
    """Operational kill switch required before unsupported clone/volume work."""
    root = configured_root()
    if root is None:
        return False
    with guard(secret, exclusive=True) as previous:
        if previous is None:
            return False
        payload = previous | {'enabled': False, 'established_at': int(time.time()), 'operation_id': secrets.token_urlsafe(18)}
        return _write_locked(secret, root, payload)
