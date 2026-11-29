> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# Threat model

Method: STRIDE per feature. Scope: 0.1.0 as built, assuming it were flashed to a device at a charity
collection point. Assume breach: each row asks what happens when the control in front has failed.

## Assets

| Asset | Why it matters |
|---|---|
| Donation log (seq, amount) | The record of what was given. Integrity matters more than secrecy; amounts linked to a person become personal data. |
| Recognition id | Social proof; forging or replaying it inflates totals. |
| Verification key (future) | Whoever can sign donations controls the log. Not present in 0.1.0. |
| Firmware image | Whoever replaces it controls everything. |

## Entry points

1. NFC frames (contactless, attacker in radio range). 2. Flash contents (physical access, debug port). 3. The build (anyone producing an image). 4. The entropy source (fault or manipulation).

## Threats by feature

| Feature | Threat (STRIDE) | Control | Verified by | Residual |
|---|---|---|---|---|
| FEAT-01 | **S** Forged donation | Signature check | `test_every_single_byte_signature_change_is_refused_by_the_stub` | **L-01: stub accepts the all-zero signature. Any reader can forge.** Production build refused (ADR-0002). |
| FEAT-01 | **T/R** Replay of a captured DONATE | None | Strict xfail REQ-S05 | **L-02: replay accepted.** |
| FEAT-01 | **T** Malformed or oversized frame corrupts memory | Length checks; bounded copies; status words | `test_input_attack_vectors.py` (400 seeded frames) | None found in emulation. |
| FEAT-01 | **I** Signature left in RAM | Whole receive buffer scrubbed before release | `donation_intake.feature` | Registers are not scrubbed (AAPCS scratch registers hold fragments briefly). |
| FEAT-01 | **I** Timing reveals secret comparison results | Data-independent routines | Instruction-count tests | Cycle timing on silicon not measured. |
| FEAT-02 | **S** Someone else collects the token | None | `test_session_survives_restart` | L-08: token goes to whoever asks next. |
| FEAT-03 | **T** Log edited to add or remove donations | CRC per record; slot consistency | `test_data_corruption.py` | **L-04: CRC is not a MAC; a forged record with a valid CRC is accepted.** |
| FEAT-03 | **D** Log filled to stop donations | Refuse when full | `test_log_holds_exactly_1024_records_then_refuses` | Combined with L-01 and L-02, a reader can fill the log at will. |
| FEAT-03 | **T** Power loss mid-write | Read-back before commit; torn records ignored at boot | `test_a_bit_that_fails_to_program_is_caught_by_read_back` | Brown-out behaviour of a real part untested. |
| FEAT-04 | **D** Frame flood | Busy frames dropped and counted; interrupt acknowledged | `test_overload.py` | Radio-level jamming out of scope. |
| FEAT-05 | **E** Stub image flashed to a device | Assembly refused unless `WALLET_DEMO` = 1; marker string | `test_permission_escalation.py` | A determined insider can edit the source. |
| FEAT-05 | **T/E** Malicious image | Secure boot | n/a | **L-03: bypass.** Needs an immutable first stage (ADR-0003). |
| FEAT-06 | **T** Stuck or biased entropy | Repetition count test | `entropy_health.feature` | No adaptive proportion test; no consumer yet (L-07). |

## Not modelled

Physical attacks (glitching, probing, debug-port access), radio-layer attacks, key provisioning and
supply chain of the part. These need the target part (OD-2) and ADR-0003 first.
