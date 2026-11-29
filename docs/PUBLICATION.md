> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# About this public edition

**Edition 0.1.0-public.1** of xPrompts-Wallets 0.1.0.

This repository is the public edition of a private source repository. It is generated, not edited: the
maintainer makes and reviews changes in the source repository, then regenerates and republishes this one.
Pull requests here are welcome as proposals and are applied upstream.

## What is checked every time it is generated

| Check | Meaning |
|---|---|
| Same firmware | `src/firmware/wallet_fw.s` here assembles to exactly the same bytes as the reviewed source. Only comments may differ, where they referred to records that are not published |
| Allowlist | Nothing is published unless it is on an explicit list; documents that needed rewording are replaced by public versions |
| No internal references | No identifier, path or name of a record that is not published appears anywhere |
| Complete traceability | Every requirement has a BDD scenario and every feature an adversarial test ([`TRACEABILITY.md`](TRACEABILITY.md)) |
| Marking | Every document carries the marking on its first line |
| Integrity | Every file is listed with its SHA-256 in [`MANIFEST.sha256`](../MANIFEST.sha256): `sha256sum -c MANIFEST.sha256` |

CI in this repository then re-runs the build, the production-refusal check, the full test suite, the
traceability and marking checks, and a secret scan.

## What is published

The firmware and linker script; the brief, requirements, features, protocol, decision records,
architecture and threat model; the policies; the full test suite and emulator harness; the traceability
and marking tools; and the [known limitations](KNOWN_LIMITATIONS.md).

## What is withheld, and why

| Withheld | Why |
|---|---|
| The original proof-of-concept source | Superseded and never built. Kept privately as evidence for the review, unchanged |
| The code review, its findings register, change register and root-cause analysis | Internal evidence records with line-level detail of defects in code that is not published. Their conclusions that bear on use of this firmware are published as [known limitations](KNOWN_LIMITATIONS.md) |
| Focused review records and their draft public reports | A review is published only as a public report that an independent reviewer and the owner have approved. None is approved yet |
| Quality metrics, improvement actions and work journals | Internal process records |
| Release-gate records and repository-settings records | Internal process and infrastructure records |
| The original pitch deck | Its claims are being revised to match what the demonstrator does |

## History in one paragraph

The firmware began in August 2025 as a proof of concept written against the brief. It did not assemble.
In November 2026 it was reviewed, rebuilt in GNU syntax for the Cortex-M4, and given an emulator test
suite, requirements, a threat model and fail-closed build profiles. That rebuild is 0.1.0, published here.
Later review work confirmed defects in the proof of concept that 0.1.0 had already removed; each is
guarded by a regression test in `core/tests/`.

## Reporting

See [`SECURITY.md`](../SECURITY.md).
