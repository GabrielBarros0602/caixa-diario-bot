# ADR-0006: Receive updates by long polling, not webhook

**Status:** Accepted
**Date:** 2026-12-15
**Deciders:** Gabriel Barros

## Context

Telegram can deliver messages by webhook, where Telegram calls a public HTTPS
address, or by polling, where the bot asks for them. The client runs this on
an ordinary PC or a cheap VPS, usually without a domain name or a certificate.

## Decision

Use python-telegram-bot's run_polling. The process opens outbound connections
only, so it needs no public address, certificate or port forwarding.

## Options Considered

### Option A: Webhook

**Pros:** Lower latency; scales across instances.

**Cons:** Needs a public HTTPS endpoint, a domain and certificate handling.

### Option B: Long polling

**Pros:** Works anywhere there is outbound internet.

**Cons:** Only one instance may poll a token at a time.

## Trade-off Analysis

Latency of a second is irrelevant for logging a sale, while the setup cost of
a webhook is real for a non-technical client. One instance is all this bot
will ever run.

## Consequences

**Easier:**

- Runs on a laptop, a Raspberry Pi or a small VPS with no network configuration.

**Harder:**

- Two copies running with the same token conflict; stopping the first one before starting another is required.
