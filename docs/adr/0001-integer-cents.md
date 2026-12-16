# ADR-0001: Represent money as integer cents

**Status:** Accepted
**Date:** 2026-12-15
**Deciders:** Gabriel Barros

## Context

The bot adds up what a small shop sold and spent in a day. A total that is off
by a cent, or a sum of 0.1 and 0.2 that is not 0.3, destroys trust in a cash
tool. Brazilian users also type amounts in several ways: 35, 35,50, 35.50, R$
35,50, 1.234,50.

## Decision

Parse what the user typed into an integer number of cents at the edge and keep
integers everywhere: in the domain objects, in SQLite and in sums. Format to
R$ only when producing text. Reject ambiguous input instead of guessing, for
example 1,234 or 12,345 with a comma followed by three digits, and cap a
single amount at R$ 1.000.000,00.

## Options Considered

### Option A: float reais

**Pros:** Natural to read and write.

**Cons:** Sums drift; equality on money is unreliable.

### Option B: decimal.Decimal

**Pros:** Exact.

**Cons:** Needs a string column in SQLite or a conversion layer, and arithmetic that is heavier than the problem requires.

### Option C: integer cents

**Pros:** Exact, trivially summed, stored natively as INTEGER with a CHECK > 0.

**Cons:** A conversion at the input and output edges; the unit is implicit in the name.

## Trade-off Analysis

Cents are the simplest exact representation and SQLite stores them natively,
so sums can even be done in SQL if ever needed. Rejecting ambiguous input
costs the user a retry but prevents a silent R$ 1.234,00 recorded as R$ 1,23.

## Consequences

**Easier:**

- Totals are exact by construction.
- The database can enforce centavos > 0.

**Harder:**

- Every number shown to the user passes through formatar_brl.
- Rejected inputs show an example of the right format.
