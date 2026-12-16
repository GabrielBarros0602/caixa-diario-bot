# Contributing to caixa-diario-bot

Solo project, but the conventions are enforced as if it were not. The commit history is part
of the deliverable: it should be possible to read it end to end and understand both what the
code does and why it was built that way.

## Commit convention

[Conventional Commits](https://www.conventionalcommits.org/), with the types below.

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

| Type | Use for |
|---|---|
| `feat` | new behaviour visible to a user |
| `fix` | corrects broken behaviour |
| `refactor` | changes structure without changing behaviour |
| `perf` | changes behaviour only in how fast or cheap it is |
| `test` | adds or changes tests, nothing else |
| `docs` | documentation, including ADRs and the backlog |
| `build` | dependency manifests and tool configuration |
| `ci` | GitHub Actions workflows |
| `style` | formatting only, zero logic change |
| `chore` | repository plumbing that fits none of the above |
| `revert` | reverts a previous commit |

### Scopes

The scope is the part of the code affected. Required whenever a single area is touched.

| Scope | Area |
|---|---|
| `values` | parsing and formatting money |
| `ledger` | the SQLite store and its queries |
| `texts` | reply wording |
| `export` | the Excel workbook |
| `bot` | Telegram handlers and access control |
| `adr` | architecture decision records |
| `tooling` | linters, type checker, test configuration |
| `deps` | dependency manifests |
| `repo` | repository plumbing |

### Subject line

- Imperative mood: `add`, not `added` or `adds`
- Lowercase after the colon, no trailing period
- 72 characters maximum
- English

### Body

Optional. Say **why**, not what: the diff already says what. Wrap at 80 columns.

### Footer

Reference the decision a commit implements, so `git log --grep "ADR-0003"` lists every
change that decision produced:

```
Refs: ADR-0003
```

### Anti-patterns

- `wip`, `update files`, `changes`, `fix stuff`: say what changed
- One commit mixing a refactor with a feature: split it; the refactor goes first
- A commit that leaves the test suite red
- A single commit containing a whole feature set

No `Co-Authored-By` trailer, and no tool named in a commit or pull request body. The
decisions and their reasoning are the author's, and the commit records the reasoning.

## Branches and pull requests

Branch names use the commit types as prefixes: `feat/export-month`, `fix/robots-server-error`,
`docs/adr-0007`. The pull request title follows the commit convention.

Protect `main` in the repository settings: require a pull request and a passing `Checks`
status, allow **rebase merging** and disable squash merging. Squashing collapses a branch
into one commit and destroys the atomic history this project treats as a deliverable. Do not
require approvals on a solo repository: GitHub does not let an author approve their own pull
request.

## Verification

CI is the second check, not the first. Before pushing, run each command on its own line so a
failure in the middle cannot hide in the scrollback:

```powershell
ruff check .
ruff format --check .
mypy
pytest --cov --cov-fail-under=85
```

When something cannot be verified, say so plainly and name what would verify it.

## Decisions

A non-trivial decision gets an ADR in `docs/adr/`, numbered in sequence and added to the
index in `docs/adr/README.md`. An accepted ADR is immutable: a decision that changes gets a
new record that supersedes the old one.

## Language

Commit messages, ADRs and the engineering documents (this file, the backlog)
are written in English. The program itself is deliberately in Portuguese: identifiers,
docstrings, user-facing text and the README, because the people who use these tools are
Brazilian small-business owners and the README doubles as the page a client reads. Each README
ends with a short English summary. If a change touches user-facing text, keep it Portuguese.

## Dependencies

`requirements.txt` holds what the program needs; `requirements-dev.txt` adds the checks.
Versions are lower bounds, not pins: this is a small tool and a pin would only age. If a
release breaks it, the failing check names the cause and the bound moves in a `build(deps)`
commit.
