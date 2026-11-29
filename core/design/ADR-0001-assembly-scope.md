> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# ADR-0001: What stays in assembly

Status: accepted for 0.1.0. Revisit when the target part is chosen (OD-2).

## Context

The brief (BR-1) makes hand-written ARM Cortex-M4 assembly the point of the project: recognition rules
visible instruction by instruction. The review found that every defect that stopped the original from
running was an assembly-level error (syntax, encoding, calling convention), not a design error. Assembly makes correctness depend on discipline that tooling enforces for C.

## Assumptions

- Scale: one device, one maintainer, a few hundred instructions. No fleet.
- Budget: no paid toolchain. Cost of commercial alternatives: insufficient data to verify.
- Compliance: no real funds, keys or personal data; no regulatory regime applies to the demonstrator.

## Options

| Technology/Approach | Initial Cost | Maintenance Overhead | Security Risk | Scale Limit | Verdict |
|---|---|---|---|---|---|
| All assembly, including ECDSA P-256 | Very high: constant-time big-integer and curve arithmetic by hand | Very high: no peer-reviewed reference to diff against | High: timing and fault side channels are easy to introduce and hard to test | Fine for one part; not portable | Rejected |
| Assembly for protocol, log and drivers; vetted library or hardware for cryptography | Low: today's code plus an integration | Medium: AAPCS enforced by `test_aapcs.py`; library updates tracked | Medium: the protocol surface is small and fully tested; cryptography inherits the library's assurance | One part family at a time | **Chosen** |
| Rewrite in C with a vendor HAL | Medium: rewrite and re-test | Low: compiler enforces the calling convention | Medium: larger surface from the HAL | Portable across vendors | Rejected for now: defeats BR-1 |
| Rust (embedded) | High: rewrite, new toolchain | Medium | Low for memory safety | Portable | Rejected for now: defeats BR-1 |

## Decision

1. Protocol, log, transport, boot and primitives stay in assembly, as the brief requires.
2. Cryptographic verification and secure boot do not get written by hand in assembly; ADR-0003 chooses the path.
3. AAPCS is a tested requirement (REQ-E01), because the original's fatal defects were all calling-convention breaks.

## Consequences

- Correctness rests on the emulator suite. It proves instruction-level behaviour and data-independent instruction counts, not cycle timing or interrupt preemption on silicon (ARCHITECTURE.md, "What the emulator proves").
- Any C or vendor code added under ADR-0003 must be called through AAPCS-compliant entry points and listed in `test_aapcs.py`.
