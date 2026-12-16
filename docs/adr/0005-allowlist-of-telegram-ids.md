# ADR-0005: Restrict the bot with an allowlist of Telegram ids

**Status:** Accepted
**Date:** 2026-12-15
**Deciders:** Gabriel Barros

## Context

A Telegram bot is public: anyone who finds its username can message it. The
bot records financial entries, so the owner needs a way to keep strangers out
without building a login system.

## Decision

Read ALLOWED_IDS from the environment, a comma-separated list of Telegram user
ids. When it is set, anyone else gets 'Este bot é privado.' and nothing is
stored. When it is empty the bot still works, each person sees only their own
data, and a warning is logged at start.

## Options Considered

### Option A: No restriction

**Pros:** Nothing to configure.

**Cons:** Strangers can write entries and consume the owner's storage.

### Option B: Allowlist in the environment

**Pros:** A few lines of code and no state.

**Cons:** The owner must look up ids once (a bot such as @userinfobot shows them).

### Option C: Passphrase or invite command

**Pros:** No need to know ids.

**Cons:** Secrets typed in chat; a flow to design, store and revoke.

## Trade-off Analysis

An allowlist is the smallest mechanism that actually keeps strangers out. Per-
user isolation (ADR-0003) already limits the damage when the list is left
empty, so open mode is a warned default and not a hole.

## Consequences

**Easier:**

- Access control without any stored credentials.
- Updates without a sender or a message are ignored safely.

**Harder:**

- Adding a person means editing .env and restarting the bot.
