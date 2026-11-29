> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# Project brief

**Version 1, 2026-11-29.** Source: the owner's statement under "What are you trying to achieve?" in the
claude.ai Project `xPrompts-Wallets`, copied word for word and numbered so that it can be cited. Wording,
spelling and grammar are the owner's and are not corrected here. A change to this file is a change to the
brief and needs the owner's approval (CODEOWNERS).

## Clauses

**BR-1 Purpose.** "Crypto Charity Wallet — Recognition Firmware. This is a ARM Cortex‑M4 assembly skeleton that implements the core mechanics of this Scenario shows how rules of recognition can live directly at the hardware level"

**BR-2 Donate.** "Accept a DONATE APDU (amount + signature), verify in constant‑time (stubbed), append a donation record to a flash‑like log with CRC32, and set a recognition‑ready flag."

**BR-3 Recognise.** "Upon GET_RECOG, return a tiny NDEF-like payload: Thanks: #<id> where <id> is a monotonic sequence counter (record ID)."

**BR-4 Path to real hardware.** "Extending the software to work with real hardware":
- BR-4.1 "Replace NFC stubs with your chip’s ISO14443 or NFC-A peripheral driver."
- BR-4.2 "Implement true ECDSA (secp256r1) using constant‑time big‑int (Montgomery multiplication) or your MCU’s crypto accelerator."
- BR-4.3 "Swap the flash mirror for actual erase/program routines and verify via readback + CRC."
- BR-4.4 "Add anti‑replay (monotonic counters from RTC/secure element) and tamper inputs for lockout."

**BR-5 The scenario.**
- BR-5.1 "Low-level control: direct MMIO for TRNG, NFC, GPIO; interrupt handlers for NFC APDUs and TRNG readiness."
- BR-5.2 "Security primitives: memcmp_ct for constant‑time comparisons. Verify_Donation_Signature_Ct shows the calling convention and zeroisation pattern (replace with real ECDSA). SecureBoot_Verify demonstrates constant‑time firmware hash checking (replace with real hashing)."
- BR-5.3 "Durability: Flash_Append_Record maintains a compact log [seq|amount|crc] with simple wear‑leveling via modulo slotting (replace with real page erases and verify‑after‑write)."

**BR-6 Test simulation.** "The test simulation, that can be built upon i.e. single‑step the control flow and validate that: APDU_Handle_DONATE sets _recog_ready and increments _seq_counter. APDU_Handle_GETREC builds a response in _tx_buf that contains Thanks: #<id>."

## How each clause is served (0.1.0)

| Clause | Served by | State |
|---|---|---|
| BR-1 | `src/firmware/wallet_fw.s` | Built (demonstrator profile only, ADR-0002) |
| BR-2 | FEAT-01, FEAT-03; REQ-F01, REQ-F03, REQ-S03 | Built. Signature check is the stub the brief asks for (L-01) |
| BR-3 | FEAT-02; REQ-F02, REQ-F04 | Built. The id now survives a restart |
| BR-4.1 | L-06, OD-2, OD-3 | Not started: needs a target part |
| BR-4.2 | REQ-S06, ADR-0003 | Specified as a failing scenario; not built |
| BR-4.3 | REQ-F03, REQ-R02 | Read-back verification built; erase not built (L-05) |
| BR-4.4 | REQ-S05, OD-5 | Specified as a failing scenario; not built |
| BR-5.1 | FEAT-04, FEAT-06 | Built against illustrative registers |
| BR-5.2 | REQ-S03, REQ-S04; FEAT-05 | `memcmp_ct` built and tested. Secure boot is an explicit bypass (L-03) |
| BR-5.3 | FEAT-03 | Built with 16-byte slots; "wear-levelling" is not claimed (L-05) |
| BR-6 | `core/tests/` (Unicorn emulator) | Built: both named checks are BDD scenarios, within a suite of 134 tests |
