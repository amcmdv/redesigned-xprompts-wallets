> **Research Demonstrator : Anthony Maregesi Chamba Muganda** · MIT licence (see LICENSE) · Not a production wallet.

# Known limitations and open decisions

What 0.1.0 does not do, as found by its code review and threat model. Each limitation has a public id
(L-nn) used throughout the documents and the firmware comments. Severity is for a hypothetical deployment
on a real device; in emulation none of these causes harm. Requirements marked **not built** are written
as tests that fail on purpose until the limitation is removed.

## Limitations

| Id | Severity | Limitation | Consequence | Status and path |
|---|---|---|---|---|
| L-01 | Critical | Signature verification is a demonstrator stub. It accepts exactly the all-zero 64-byte signature and does not bind the amount. | Anyone in radio range can create a donation record. | Open. A production image cannot be built (ADR-0002). Real ECDSA P-256: ADR-0003; REQ-S06 is a strictly failing specification |
| L-02 | High | No anti-replay. An accepted DONATE frame can be sent again. | Each replay creates a new record and a new id. | Open. Monotonic counter inside the signed message (OD-5); REQ-S05 is a strictly failing specification |
| L-03 | High | Secure boot is an explicit bypass that reports success. | A replaced image would run. | Open. Needs an immutable first stage that verifies the image before jumping to it (ADR-0003) |
| L-04 | Medium | The per-record CRC-32 detects accidental corruption only. | Anyone able to write the log can forge a record with a valid CRC and move the counter forward. | Open. Needs a MAC keyed by a device secret (ADR-0003). Guarded by `test_known_limitation_crc_is_not_tamper_evidence` |
| L-05 | High | The log never erases or compacts. It holds 1,024 records of 16 bytes and then refuses donations with status 6A84 rather than overwrite. The erase at reset is a simulation that a real part must not perform. | Availability ends after 1,024 donations. | Partly addressed: writes only into erased slots, read back before commit, refuse when full. Page erase or compaction for the chosen part (OD-2) |
| L-06 | Medium | Frames use a compact length-prefixed format, not full ISO/IEC 7816-4 APDUs (no P1, P2, Lc, Le). The NFC, TRNG and GPIO registers are illustrative. | Phones and standard readers cannot talk to it without a custom stack; the image runs only in the emulator. | Open (OD-2, OD-3) |
| L-07 | Low | The entropy health test is a repetition count test with a demonstrator cutoff; there is no adaptive proportion test, and nothing consumes the entropy yet. | None until entropy feeds nonces or keys. | Partly addressed. Cutoffs from the measured min-entropy of the real source (OD-2) |
| L-08 | Low | The recognition token is not bound to the donor: whoever sends GET_RECOG next receives it, and readiness is lost at reset. | The wrong person can collect recognition. | Open. Product decision on binding the token to a session or donor identifier |
| L-09 | Low | The toolchain and CI actions are not pinned exactly: binutils comes from the runner's Ubuntu packages, actions are referenced by major tag. | A changed dependency could alter a build or a check. | Accepted for a single-maintainer project. Pin to commit SHAs before accepting outside contributions |

## Decisions

| Id | Decision | Options | Recommendation |
|---|---|---|---|
| OD-1 | Ownership and document marking | Keep the interim marking; or adopt a final marking | **Decided 2026-11-29:** stays MIT and personal; every document is marked with the author's name |
| OD-2 | Target part: MCU, NFC controller, optional secure element | Any Cortex-M4 part with an NFC front end; with or without a crypto accelerator or secure element | Choose by the criteria in ADR-0003: secure element support first |
| OD-3 | Command framing | Keep the compact framing; or ISO/IEC 7816-4 APDUs under ISO 14443-4 | ISO/IEC 7816-4, so phones and standard readers work |
| OD-4 | Language boundary | Assembly for protocol, log and drivers; vetted library or hardware for cryptography | As ADR-0001 |
| OD-5 | Anti-replay design | Monotonic counter in the signed message; or a reader challenge signed by the donor | Counter: no extra round trip, and it orders the log |

## Not modelled

Physical attacks (glitching, probing, debug-port access), radio-layer attacks, key provisioning and the
supply chain of the part. These need OD-2 and ADR-0003 first.
