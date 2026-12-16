# ADR-0003: Store entries in SQLite, isolated per user

**Status:** Accepted
**Date:** 2026-12-15
**Deciders:** Gabriel Barros

## Context

The bot may be used by more than one person, for example an owner and an
employee, and each should see only their own entries. The data is small,
written a few times a day, and the client runs it on one machine with no
server.

## Decision

One SQLite file with a single lancamentos table. Every row carries the
Telegram user id, every query filters by it, and undo removes only the last
entry of the person who asked.

## Options Considered

### Option A: One database file per user

**Pros:** Isolation by construction.

**Cons:** Files to create and find; harder to back up.

### Option B: One table with a user id column

**Pros:** One file, one schema, simple backup.

**Cons:** Isolation depends on every query remembering the filter.

### Option C: PostgreSQL

**Pros:** Roles, concurrency, scale.

**Cons:** A server to run for a few rows a day.

## Trade-off Analysis

The single-table design keeps operations simple. Its weakness, a forgotten
filter, is contained by having all queries in one class and a test that proves
one user cannot read or undo another's entries.

## Consequences

**Easier:**

- One file to copy as a backup.
- An index on (usuario_id, dia) keeps the daily view fast.

**Harder:**

- Every new query must carry the user filter; the isolation test is the safety net.
