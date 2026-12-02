"""Append-only, explicit complete-original MBOX disclosure decisions.

Absence of a readable and valid current decision always denies disclosure.
This module does not authorize access on its own: callers must also apply the
normal published-lifecycle and file eligibility checks.
"""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_HEX = re.compile(r"[0-9a-f]{64}\Z")
_SCHEMA = """CREATE TABLE IF NOT EXISTS mbox_disclosure_decisions (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 intake_id TEXT NOT NULL, source_sha256 TEXT NOT NULL,
 publication_decision_key TEXT NOT NULL,
 action TEXT NOT NULL CHECK(action IN ('grant_complete','withdraw')),
 includes_correspondence INTEGER NOT NULL CHECK(includes_correspondence IN (0,1)),
 includes_attachments INTEGER NOT NULL CHECK(includes_attachments IN (0,1)),
 actor TEXT NOT NULL, actor_role TEXT NOT NULL, rationale TEXT NOT NULL,
 decided_at TEXT NOT NULL
)"""


def _valid_time(value: Any) -> bool:
    try:
        parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except (ValueError, TypeError, OverflowError):
        return False


def record_decision(db_path: Path, *, intake_id: str, source_sha256: str,
                    publication_decision_key: str, action: str,
                    actor: str, actor_role: str, rationale: str,
                    includes_correspondence: bool, includes_attachments: bool,
                    expected_latest_id: int | None = None) -> None:
    """Atomically append an explicit decision bound to the current publication.

    Database schema creation is additive; callers must authenticate the actor
    and verify the document is a published MBOX before invoking this function.
    """
    if not all(_HEX.fullmatch(str(v)) for v in (intake_id, source_sha256, publication_decision_key)):
        raise ValueError('mbox_disclosure_identity_invalid')
    if action not in {'grant_complete', 'withdraw'} or not str(actor).strip() or actor_role != 'admin' or not str(rationale).strip() or len(rationale) > 500:
        raise ValueError('mbox_disclosure_decision_invalid')
    if type(includes_correspondence) is not bool or type(includes_attachments) is not bool:
        raise ValueError('mbox_disclosure_scope_invalid')
    if action == 'grant_complete' and not (includes_correspondence and includes_attachments):
        raise ValueError('mbox_disclosure_scope_incomplete')
    conn = sqlite3.connect(db_path, timeout=30)
    try:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute(_SCHEMA)
        conn.execute("CREATE TRIGGER IF NOT EXISTS mbox_disclosure_no_update BEFORE UPDATE ON mbox_disclosure_decisions BEGIN SELECT RAISE(ABORT, 'mbox_disclosure_append_only'); END")
        conn.execute("CREATE TRIGGER IF NOT EXISTS mbox_disclosure_no_delete BEFORE DELETE ON mbox_disclosure_decisions BEGIN SELECT RAISE(ABORT, 'mbox_disclosure_append_only'); END")
        latest = conn.execute('SELECT id FROM mbox_disclosure_decisions WHERE intake_id=? ORDER BY id DESC LIMIT 1', (intake_id,)).fetchone()
        if expected_latest_id is not None and (latest[0] if latest else 0) != expected_latest_id:
            raise ValueError('mbox_disclosure_decision_stale')
        row = conn.execute('SELECT decision_key,new_status,sha256_hash FROM document_lifecycle_decision_events WHERE intake_id=? ORDER BY decision_sequence DESC, id DESC LIMIT 1', (intake_id,)).fetchone()
        if not row or row != (publication_decision_key, 'published', source_sha256):
            raise ValueError('mbox_disclosure_publication_stale')
        conn.execute('INSERT INTO mbox_disclosure_decisions (intake_id,source_sha256,publication_decision_key,action,includes_correspondence,includes_attachments,actor,actor_role,rationale,decided_at) VALUES (?,?,?,?,?,?,?,?,?,?)', (intake_id, source_sha256, publication_decision_key, action, int(includes_correspondence), int(includes_attachments), actor.strip(), actor_role, rationale.strip(), datetime.now(timezone.utc).isoformat().replace('+00:00','Z')))
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def complete_disclosure_allowed(item: dict[str, Any], db_path: Path) -> bool:
    """Fail closed for absent, malformed, stale or withdrawn authority."""
    intake = str(item.get('intake_id') or '')
    digest = str(item.get('sha256_hash') or '')
    if item.get('status') != 'published' or not _HEX.fullmatch(intake) or not _HEX.fullmatch(digest) or not Path(db_path).is_file():
        return False
    try:
        conn = sqlite3.connect(f'{Path(db_path).resolve().as_uri()}?mode=ro', uri=True)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute('BEGIN')
            decision = conn.execute('SELECT * FROM mbox_disclosure_decisions WHERE intake_id=? ORDER BY id DESC LIMIT 1', (intake,)).fetchone()
            lifecycle = conn.execute('SELECT decision_key,new_status,sha256_hash FROM document_lifecycle_decision_events WHERE intake_id=? ORDER BY decision_sequence DESC,id DESC LIMIT 1', (intake,)).fetchone()
        finally:
            conn.close()
        if decision is None or lifecycle is None:
            return False
        return (decision['action'] == 'grant_complete' and decision['includes_correspondence'] == 1 and decision['includes_attachments'] == 1 and decision['source_sha256'] == digest and decision['publication_decision_key'] == lifecycle['decision_key'] and lifecycle['new_status'] == 'published' and lifecycle['sha256_hash'] == digest and isinstance(decision['actor'], str) and bool(decision['actor'].strip()) and decision['actor_role'] == 'admin' and isinstance(decision['rationale'], str) and bool(decision['rationale'].strip()) and len(decision['rationale']) <= 500 and _valid_time(decision['decided_at']))
    except (OSError, sqlite3.Error, KeyError, IndexError, TypeError, ValueError):
        return False


def latest_decision(db_path: Path, intake_id: str) -> dict[str, Any] | None:
    """Read latest administrative attribution without creating a database."""
    if not Path(db_path).is_file() or not _HEX.fullmatch(str(intake_id)):
        return None
    try:
        conn = sqlite3.connect(f"{Path(db_path).resolve().as_uri()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            row = conn.execute("SELECT * FROM mbox_disclosure_decisions WHERE intake_id=? ORDER BY id DESC LIMIT 1", (intake_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()
    except (OSError, sqlite3.Error):
        return None
