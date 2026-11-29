> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# POL-002 Fail-closed firmware

Version 1.0, effective on merge of the governed baseline (0.1.0).

## Policy

1. A security function that is a stub must make a production build impossible, not merely be documented (ADR-0002).
2. Every refusal leaves state unchanged and answers with a status word; no path fails open or silently.
3. A durable effect is acknowledged only after it is durable (write, read back, then commit and reply).
4. Every routine follows AAPCS; every routine added is listed in `core/tests/unit/test_aapcs.py`.
5. Faults halt with interrupts masked.

## Test mapping

| Clause | Enforced by |
|---|---|
| 1 | `test_no_flag_value_other_than_one_produces_an_image`; `make production-refused` in CI |
| 2 | `test_random_frames_never_fault_and_only_valid_donations_change_state`; REQ-F05 scenarios |
| 3 | `test_a_bit_that_fails_to_program_is_caught_by_read_back`; REQ-R02 scenarios |
| 4 | `test_routine_preserves_callee_saved_registers` |
| 5 | Vector-table scenario; `Default_Handler` in `wallet_fw.s` |

## Impact assessment

None at run time beyond the read-back (16 bytes per donation). Adding a routine costs one line in the AAPCS test.

## Rollback plan

Revert the commit. Re-opening clause 1 re-opens L-01 and L-03 as High risks.
