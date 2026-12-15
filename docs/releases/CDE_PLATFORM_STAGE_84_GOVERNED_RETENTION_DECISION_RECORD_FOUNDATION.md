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
The ratified release record was merged by rebase through
[#496](https://github.com/nickdebrief/civic-decision-engine/pull/496) as
`394763a1ca031f2bcb672afac7b2a2dfabd2f8c2`.

The Stage 84 unit and ASGI containment tests, ledger validation, and governed
suite provide acceptance evidence. Railway deployment
`94a1f8a1-6084-4215-b550-a58865d8564a` completed successfully for that exact
canonical revision. Bounded logs recorded successful pre-deploy gates and
application startup. Anonymous verification returned HTTP 200 for `/` and
`/records`, HTTP 401 for `/admin/governed-retention-register`, HTTP 404 for a
plausible public Stage 84 path, and no Stage 84 content in the public root or
records responses. No authenticated inspection, submission, or operational
retention action occurred. Accordingly, the ledger records
`Implemented · merged · deployed`; this records deployment evidence only and
does not claim operational retention activation.
