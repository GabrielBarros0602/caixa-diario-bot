# ADR-0004: Fix the time zone to America/Sao_Paulo and inject the clock

**Status:** Accepted
**Date:** 2026-12-15
**Deciders:** Gabriel Barros

## Context

Today and this month are the questions the bot answers, so the definition of a
day matters. A server in UTC would roll the day over at 21:00 in Brazil, and
an entry made at 22:00 would land on tomorrow. Tests also need to place
entries on chosen dates, including the last day of a month and of a year.

## Decision

Compute every date in ZoneInfo('America/Sao_Paulo'). Caixa takes the clock as
a parameter, defaulting to the real time, so tests substitute a controllable
one.

## Options Considered

### Option A: The machine's local time zone

**Pros:** No configuration.

**Cons:** Wrong on any server not set to Brazil; tests depend on the machine.

### Option B: UTC everywhere

**Pros:** Standard for storage.

**Cons:** The user's day does not match the UTC day.

### Option C: Fixed Sao Paulo zone plus an injected clock

**Pros:** Correct day boundaries and deterministic tests.

**Cons:** Not usable as is for a user in another zone.

## Trade-off Analysis

The client base is Brazilian, so one fixed zone is correct and simple. Making
it configurable can wait until a user outside Brazil exists.

## Consequences

**Easier:**

- Month and year boundaries are covered by tests that move the clock.
- Behaviour is identical on a laptop and on a server.

**Harder:**

- tzdata must be installed on Windows (see requirements.txt).
- Another time zone needs a change to the constant.
