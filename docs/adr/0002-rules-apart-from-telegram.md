# ADR-0002: Keep business rules out of the Telegram layer

**Status:** Accepted
**Date:** 2026-12-15
**Deciders:** Gabriel Barros

## Context

A bot is easy to write as one file of handlers that parse, store and reply. It
is also hard to test, because every test needs the Telegram library or the
network, and hard to move: a client who prefers WhatsApp would need the logic
rewritten.

## Decision

All rules live in caixa.py, which knows nothing about Telegram: parsing, the
ledger, summaries, reply texts and the Excel export. bot.py is a thin layer
that turns a command into a call and sends back the text it receives.

## Options Considered

### Option A: Everything in the handlers

**Pros:** Least code and files.

**Cons:** Tests need Telegram objects everywhere; the logic is tied to one channel.

### Option B: Rules module plus a thin bot layer

**Pros:** Most behaviour is tested with plain Python; the channel can change.

**Cons:** Two files and a small amount of glue.

### Option C: Ports and adapters framework

**Pros:** Maximum flexibility.

**Cons:** Far more structure than a one-command-per-line bot needs.

## Trade-off Analysis

The thin layer is cheap and pays back immediately in tests, which is the
reason to choose it. A full ports-and-adapters structure would be speculative
for one channel.

## Consequences

**Easier:**

- The ledger and summaries are tested without Telegram, a token or a network.
- The handlers are tested with simple stand-in objects.

**Harder:**

- A new feature touches two files: the rule and the command that exposes it.
