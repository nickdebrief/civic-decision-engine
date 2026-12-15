# CDE Platform Stage 84 — Governed Retention Decision-Record Foundation

## Ratified scope

Stage 84 is a private, non-executing retention decision-record foundation. The
programme owner has ratified both synthetic retention-decision modelling and
the bounded managed-boundary assurance controls described here. Neither records
nor observations grant operational retention authority.

## Synthetic decision-record foundation

Immutable, append-only history records synthetic subjects, policies, authority
fixtures, inventories, assessments, decisions, reviews, approvals, holds, hold
actions, and recurring reviews. Subjects, policies, authorities, and decisions
are revision-bound. Inventory models primary storage, attachments, backups,
replicas, logs, exports, and recovery bundles. Synthetic review, eligibility,
proposal, independent review, owner decision, hold, invalidation, and recurring
review transitions use idempotent receipts, expected versions, and atomic
SQLite transactions.

## Non-executing managed-boundary assurance

The foundation records managed-store inventory, writer-coverage evidence,
fence epochs, authoritative inventory digests, and cross-store fence bindings.
It can observe configured filesystem metadata and sanitised runtime process/
descriptor topology without reading retained contents or executing commands.
Unknown, absent, stale, malformed, unbound, or incomplete coverage fails
closed. Writer fences provide boundary assurance only; they do not enforce a
real retention action or establish operational authority.

## Admission and authority boundary

Private authenticated inspection is available, but real-subject admission and
the retention POST route reject without retaining request material. Coverage
evaluation always returns operational and execution authorization as false.
Passing tests, recorded synthetic decisions, or observed metadata do not grant
authority for operational retention.

## Explicit exclusions

Stage 84 does not admit real retention subjects or operational policies; create
real holds; schedule or enforce retention; dispose, delete, redact, restore, or
export; execute runtime commands; perform production recovery or custody work;
or automatically execute retention. It also does not authorize live Gmail,
OAuth, mailbox access, or mailbox synchronisation.

## Provenance and acceptance

The original foundation is `766be491b2ee4d05e5cb435319e00b3ea54a9f48`.
Canonical additions are `85b1ee3` (test classification), `f1a922c`
(fail-closed admission), `686cef1` (managed boundaries and writer fencing),
`2c27aa9` (sanitised observability), and `b74f6df` (topology observation).
The Stage 84 unit and ASGI containment tests, ledger validation, and governed
suite provide acceptance evidence. The implementation is merged in canonical
history; deployment and production-verification evidence are unavailable.
Accordingly, this record uses `Implemented · merged · pending deployment` and
does not claim operational activation or formal deployment closure.
