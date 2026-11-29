> **Research Demonstrator : Anthony Maregesi Chamba Muganda** · MIT licence (see LICENSE) · Not a production wallet.

# POL-001 Change control and release gates (public edition)

The clauses of the maintainer's change-control policy that apply to this public repository. The policy
also governs records that are not published (see `docs/PUBLICATION.md`).

## Policy

1. No silent changes. Every change is declared in `CHANGELOG.md`, tested, reversible and visible in Git history.
2. Every requirement has a BDD scenario. Every feature has an adversarial test. CI fails otherwise.
3. Nothing is released unless all five gates pass: feature freeze, BDD completion, security validation, adversarial tests, owner approval. Owner approval is a named human decision and cannot be automated.
4. A requirement that is not built is written as an executable specification that fails strictly, not left out.
5. Every documentation file carries the document marking on its first line (text decided by the owner under OD-1).
6. This repository is generated from the source repository and is not edited directly. Its firmware must assemble to the same bytes as the reviewed source, and it may contain no reference to a record that is not published.

## Test mapping

| Clause | Enforced by |
|---|---|
| 1 | Pull request template; reviewer |
| 2, 4 | `python tools/check_traceability.py`; `xfail_strict = true` in `pyproject.toml` |
| 3 | The maintainer's release record; CI jobs |
| 5 | `python tools/apply_marking.py --check` (CI job `quality`) |
| 6 | The maintainer's publication check, run before every edition; `MANIFEST.sha256` |

## Rollback plan

Republish the previous edition.
