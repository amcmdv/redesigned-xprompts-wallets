> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# Architecture

Version 0.1.0, as built. Research demonstrator. Not deployed to any device.

## Purpose

Show, in ARM Cortex-M4 assembly, how a device can accept a signed donation over NFC, record it
durably, and hand back a recognition token "Thanks: #<id>" (BRIEF.md). 0.1.0 makes those mechanics
correct and tested in emulation, so that the remaining work (real cryptography, a real part) starts from
a sound base.

## Boundaries

In scope: one assembly source, its linker script, a build, and an emulator-based test suite.

Out of scope in 0.1.0: a real MCU and its register map; a real NFC stack; real ECDSA, anti-replay or
secure boot (specified, not built: REQ-S05, REQ-S06, ADR-0003); flash erase; key provisioning.

## Structure

```mermaid
flowchart LR
  subgraph untrusted [Untrusted]
    R[NFC reader]
  end
  subgraph isr [Handler mode]
    N[NFC_IRQHandler<br/>ack, copy or drop] -->|_rx_buf, _rx_len, _job_pending=1| M
    T[TRNG_IRQHandler<br/>repetition count test]
  end
  subgraph thread [Thread mode]
    M[Main_Loop<br/>mask, test flag, WFI] --> S[Main_Service_Once]
    S --> A[APDU_Handle]
    A --> D[APDU_Handle_DONATE] --> V[Verify_Donation_Signature_Ct<br/>DEMO STUB] 
    D --> F[Flash_Append_Record<br/>erased check, program, read back, commit]
    A --> G[APDU_Handle_GETREC<br/>NDEF Text record]
    S --> X[NFC_Transmit_Response] --> R
    S --> Z[Buffers_Scrub] -->|_job_pending=0| N
  end
  F --> L[(Log: 1024 × 16-byte slots<br/>RAM mirror in simulation)]
  B[Reset_Handler] -->|SecureBoot bypass, erase sim log,<br/>Log_Recover_Seq, NVIC on| M
  L -->|boot| B
  R -->|LEN + frame| N
```

## Memory map (illustrative part)

| Region | Address | Size | Contents |
|---|---|---|---|
| Flash, image | 0x08000000 | 256 KiB | `.isr_vector` (72 bytes) at the origin, then `.text` and `.rodata` (about 1.4 KiB today) |
| Flash, log (real part) | 0x08040000 | 16 KiB | Reserved for the donation log (`FLASH_LOG_BASE`); the linker script stops the image reaching it |
| RAM | 0x20000000 | 64 KiB | `.bss` (state, buffers, 16 KiB log mirror), 2 KiB reserved stack; `_estack` = 0x20010000 |
| Peripherals | 0x40020000.. | | GPIO LED, TRNG, NFC: **illustrative registers**, not any vendor's |
| NVIC | 0xE000E100 | | `NVIC_ISER0`, architectural |

## Data flow

1. **Reset.** Copy .data, zero .bss, `SecureBoot_Verify` (bypass) before any peripheral, erase the simulated log, `Log_Recover_Seq`, enable TRNG, NFC and NVIC, blink, unmask interrupts, enter `Main_Loop`.
2. **Receive.** `NFC_IRQHandler` acknowledges `NFC_INTSTAT`, reads the length byte, and copies the frame into `_rx_buf` (then sets `_job_pending`) or drains and drops it.
3. **Handle.** `Main_Loop` sees `_job_pending`; `Main_Service_Once` calls `APDU_Handle`, which dispatches on CLA and INS and always leaves a status word.
4. **Donate.** Length, amount, signature stub, then the log append. The id is committed only after the slot reads back exactly.
5. **Recognise.** The last committed id is printed into an NDEF Text record.
6. **Release.** Transmit, scrub `_rx_buf` and `_rx_len`, barrier, clear `_job_pending`.

## Concurrency

One interrupt producer (`NFC_IRQHandler`) and one thread consumer (`Main_Service_Once`) share `_rx_buf`
through `_job_pending`, which transfers ownership:

- The handler writes the buffer only when the flag is 0, and sets it to 1 after a `DMB`.
- The main loop writes the flag back to 0 only after the reply is sent and the buffer scrubbed, after a `DMB`.
- `Main_Loop` reads the flag with interrupts masked (`CPSID I`) and executes `WFI` still masked; WFI wakes on a pending interrupt regardless of PRIMASK, which then runs at `CPSIE I`. A frame cannot arrive between the test and the sleep unnoticed.
- Frames arriving while the main loop owns the buffer are dropped and counted, never merged.

`TRNG_IRQHandler` shares nothing with thread mode except its own fault latch.

## Failure modes

| Failure | Detection | Behaviour | Test |
|---|---|---|---|
| Malformed frame | APDU layer | Status word, no state change | `donation_intake.feature`, `test_input_attack_vectors.py` |
| Frame while busy, empty or > 240 bytes | ISR | Drained, dropped, counted | `nfc_transport.feature`, `test_overload.py` |
| Signature refused | Stub | 6982, no state change | `test_every_single_byte_signature_change_is_refused_by_the_stub` |
| Target slot not erased, log full | `Mem_Is_Erased` | 6A84, id unchanged | `donation_log.feature`, `test_overload.py` |
| Bit fails to program | Read-back with `memcmp_ct` | 6A84, id unchanged | `test_a_bit_that_fails_to_program_is_caught_by_read_back` |
| Counter at 2^32 - 1 | Carry on increment | 6A84, no wrap | `test_counter_at_its_limit_refuses_rather_than_wraps` |
| Corrupt, torn or misplaced record | CRC and slot check at boot | Ignored | `test_data_corruption.py` |
| Forged record with a valid CRC | None | **Accepted** (L-04) | `test_known_limitation_crc_is_not_tamper_evidence` |
| Replayed DONATE | None | **Accepted** (L-02) | Strict xfail, REQ-S05 |
| Stuck entropy source | Repetition count | Fault latched, source off | `entropy_health.feature` |
| Secure boot failure | `SecureBoot_Verify` | Halt in `Boot_Fail` (unreachable: bypass) | n/a |
| Hard fault | Vector | Halt, interrupts masked | Vector-table scenario |

## What the emulator proves, and what it does not

The suite runs the linked image in Unicorn's Cortex-M4 model (`core/tests/emulator.py`).

| Proven in emulation | Not proven |
|---|---|
| Every instruction encodes and executes as intended on an ARMv7-M Thumb-2 core | Behaviour on a specific silicon part |
| Protocol behaviour, NDEF bytes, log format, CRC against `zlib` | Real NFC timing, field loss, anti-collision |
| AAPCS preservation for 23 routines | Interrupt preemption at every instruction boundary (handlers are called as functions) |
| Data-independent instruction counts for secret-handling routines | Cycle-exact constant time, power or EM side channels |
| NOR programming semantics (bits only clear) in the simulated log | Erase timing, endurance, brown-out mid-write |

## Layout choices

| Deviation | Reason |
|---|---|
| Source in `src/firmware/` as assembly, not a Python package | The product is firmware; Python appears only in tests and tools. |
| No value chain model, capability model, security cards, regulatory catalogue or project board | Scaled to a single-file demonstrator with one maintainer. Add them if the project moves towards a device that holds value. |
| No `infrastructure/` | Nothing is deployed. |
| This is a public edition | Generated from a private source repository; see `docs/PUBLICATION.md` for what is withheld and why. |
| Document marking | Interim marking on every document; the final text is open decision OD-1. |
