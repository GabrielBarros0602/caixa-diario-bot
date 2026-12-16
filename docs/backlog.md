# Backlog

Ordered by value. Done items are removed, not ticked: the commit history is the record.

## Next

- [ ] **Run once against Telegram and keep a real screenshot** for the README. The chat image used
      so far is a simulation built from the real handler replies.
- [ ] **Test main()**: environment parsing and the empty-ALLOWED_IDS warning, with the polling call
      replaced.
- [ ] **Edit a previous entry** (`/corrigir`), for the case where undo of the last one is not enough.

## Later

- [ ] **Daily summary at a fixed hour** pushed to the owner, using the job queue.
- [ ] **Categories** for expenses (stock, rent, other) and a breakdown in the monthly sheet.
- [ ] **Configurable time zone** if a user outside Brazil appears (ADR-0004).

## Known limitations

- One instance per token: two pollers conflict (ADR-0006).
- No schema migrations: the first schema change needs an ADR and a conversion step.
