# Architecture Decision Records: caixa-diario-bot

Decisions that shaped the daily cash bot. Each record states the context, the
choice, the options that were weighed and what the choice makes easier or
harder.

An ADR is immutable once accepted. If a decision changes, write a new ADR that supersedes
the old one and update the status of the old one; never rewrite history.

| ADR | Title | Status |
|-----|-------|--------|
| [0001](0001-integer-cents.md) | Represent money as integer cents | Accepted |
| [0002](0002-rules-apart-from-telegram.md) | Keep business rules out of the Telegram layer | Accepted |
| [0003](0003-sqlite-per-user.md) | Store entries in SQLite, isolated per user | Accepted |
| [0004](0004-sao-paulo-time-zone-and-injected-clock.md) | Fix the time zone to America/Sao_Paulo and inject the clock | Accepted |
| [0005](0005-allowlist-of-telegram-ids.md) | Restrict the bot with an allowlist of Telegram ids | Accepted |
| [0006](0006-long-polling.md) | Receive updates by long polling, not webhook | Accepted |
