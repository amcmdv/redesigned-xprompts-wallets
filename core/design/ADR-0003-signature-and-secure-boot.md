> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# ADR-0003: Signature verification, anti-replay and secure boot

Status: **proposed**. Blocked on the target part (OD-2) and the anti-replay design (OD-5).

## Context

REQ-S05 (anti-replay) and REQ-S06 (authentic donations) are specified and fail strictly. BR-4.2 names
ECDSA secp256r1 with constant-time big-integer arithmetic "or your MCU's crypto accelerator"; BR-4.4 names
monotonic counters "from RTC/secure element". Secure boot cannot be done by the image verifying itself
(L-03). The tamper gap in the log (L-04) has the same root: there is no device secret.

## Assumptions

- Signature: ECDSA P-256, raw r‖s (64 bytes), over SHA-256 of `amount ‖ counter`. Key provisioning process: not yet defined.
- Unit cost, latency per verification and power budget of each option: **insufficient data to verify** until a part is chosen. No figures are given below for that reason.

## Options

| Technology/Approach | Initial Cost | Maintenance Overhead | Security Risk | Scale Limit | Verdict |
|---|---|---|---|---|---|
| Hand-written assembly ECDSA (Montgomery multiplication) | Very high | Very high | High: side channels, no reference implementation to diff | One part | Rejected (ADR-0001) |
| Vetted software library called through AAPCS (candidates to evaluate: a PSA Crypto implementation, a small dedicated ECC library) | Medium | Medium: track upstream advisories | Medium: verify the library's constant-time claims on the chosen core before adoption | Flash and RAM of the part | Candidate if the part has no accelerator |
| MCU crypto accelerator (PKA) through the vendor driver | Medium | Medium: vendor driver updates | Medium: depends on vendor countermeasures; check the part's published security target | Part family | Candidate once OD-2 is made |
| External secure element holding the verification key, a monotonic counter and a log MAC key | Medium: board change | Low | Lowest: counters and keys outside the MCU; also closes L-04 | One element per device | **Preferred**, subject to OD-2 |

Secure boot, independent of the above: an immutable first-stage loader (ROM bootloader or a write-protected
first flash sector) verifies the application image's signature before jumping to it; the application never
verifies itself.

## Decision (proposed)

1. Prefer a secure element for verification key, counter and log MAC; fall back to the accelerator, then to a vetted library.
2. Anti-replay by a monotonic counter inside the signed message, checked strictly greater than the last accepted value and stored durably (OD-5).
3. Secure boot in an immutable first stage, with the application image signed at release.

## Consequences

- The DONATE frame grows by the counter field: protocol change, tracked in APDU_PROTOCOL.md when decided.
- The strictly failing scenarios for REQ-S05 and REQ-S06 become the acceptance tests.
