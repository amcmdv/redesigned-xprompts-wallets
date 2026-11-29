> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# Feature definitions

One section per feature: requirements served, executable specification, behaviour, edge cases and
failure handling. Scenario files are in `core/tests/bdd/features/`. Routine names are labels in
`src/firmware/wallet_fw.s`.

## FEAT-01 Donation intake

- **Requirements:** REQ-F01, REQ-F05, REQ-S03, REQ-S04, REQ-S05 (not built), REQ-S06 (not built).
- **BDD:** `donation_intake.feature`. **Adversarial:** `test_input_attack_vectors.py`, `test_overload.py`.
- **Behaviour:** `APDU_Handle_DONATE` checks the length (70), refuses a zero amount, calls `Verify_Donation_Signature_Ct`, then `Flash_Append_Record`. Only when the record has been written and read back does it set `_recog_ready` and reply 9000.

```
reader → 46 80 30 F4 01 00 00 <64 × 00>        (length 0x46 = 70; amount 500; demo signature)
device → 02 90 00                                (length 2; SW 9000)
```

- **Edge cases:** 69 or 71 bytes → 6700. Amount 0 → 6A80. Any non-zero signature byte → 6982 (demo stub). Counter at 0xFFFFFFFF → 6A84, no wrap.
- **Failure handling:** every refusal leaves `_seq_counter`, `_recog_ready` and the log unchanged. **Known limitations:** the signature stub accepts the all-zero signature and ignores the amount (L-01); replays are accepted (L-02).

## FEAT-02 Recognition token

- **Requirements:** REQ-F02, REQ-F05.
- **BDD:** `recognition_token.feature`. **Adversarial:** `test_input_attack_vectors.py`.
- **Behaviour:** `APDU_Handle_GETREC` converts the last committed id to decimal (via `udiv10`, least significant first into `_digits`), then emits an NDEF short Text record with the digits most significant first and the payload length computed, then SW 9000, and clears `_recog_ready`.

```
device → 1C D1 01 0D 54 02 65 6E "Thanks: #12" 90 00     (payload 3 + 9 + 2 = 13 = 0x0D)
```

- **Edge cases:** id 0..4294967295 (1 to 10 digits; largest reply 28 bytes). Second GET_RECOG → 6985. GET_RECOG with any trailing byte → 6700 and the token stays ready.
- **Failure handling:** none needed beyond status words; the routine cannot fail once the flag is set. **Known limitation:** the token goes to whoever asks next and readiness is lost at reset (L-08).

## FEAT-03 Donation log

- **Requirements:** REQ-F03, REQ-F04, REQ-R02.
- **BDD:** `donation_log.feature`. **Adversarial:** `test_data_corruption.py`, `test_overload.py`.
- **Behaviour:** 1024 slots of 16 bytes in a 16 KiB region (`_flash_mirror` in simulation; `FLASH_LOG_BASE` reserved on a real part). `Flash_Program` models NOR flash: programming can only clear bits. `Flash_Append_Record` requires the target slot to be erased, programs it, reads it back with `memcmp_ct`, and only then commits the id. `Log_Recover_Seq` rebuilds the id at boot.
- **Edge cases:** log full after 1024 records (no erase yet) → 6A84 for every later donation. A record whose seq does not map to its slot is ignored.
- **Failure handling:** fail closed with 6A84; the id is never consumed by a failed write. **Known limitations:** no page erase (L-05); CRC is not tamper evidence (L-04).

## FEAT-04 NFC transport and main loop

- **Requirements:** REQ-F05, REQ-S02, REQ-R01.
- **BDD:** `nfc_transport.feature`. **Adversarial:** `test_input_attack_vectors.py`, `test_overload.py`, `test_dependency_failure.py`.
- **Behaviour:** `NFC_IRQHandler` acknowledges the interrupt, reads the length byte, and either copies the frame into `_rx_buf` and sets `_job_pending`, or drains and drops it (busy, empty or longer than 240) and increments `_rx_dropped`. `Main_Loop` tests `_job_pending` with interrupts masked and sleeps with WFI; `Main_Service_Once` handles, transmits, scrubs and only then releases the buffer.
- **Edge cases:** a declared length longer than the bytes present reads zeroes from the empty FIFO and is then refused by the APDU layer. An interrupt without the RX bit reads nothing.
- **Failure handling:** frames are dropped rather than corrupted; the reader retries. **Not tested here:** real preemption timing (the emulator calls handlers as functions; see ARCHITECTURE.md).

## FEAT-05 Boot and build profiles

- **Requirements:** REQ-S01, REQ-R04, REQ-E01, REQ-E02.
- **BDD:** `boot_and_build.feature`. **Adversarial:** `test_permission_escalation.py`, `test_dependency_failure.py`.
- **Behaviour:** the source refuses to assemble unless `WALLET_DEMO` is exactly 1 (ADR-0002). `Reset_Handler` copies .data, zeroes .bss, runs `SecureBoot_Verify` (demonstrator bypass) before touching peripherals, erases the simulated log, recovers the id, enables TRNG, NFC and the NVIC, blinks the LED and enters the main loop.
- **Edge cases:** `WALLET_DEMO=0` and `WALLET_DEMO=2` are refused like no flag at all.
- **Failure handling:** a failed secure boot (not reachable in the demonstrator) halts in `Boot_Fail`; faults halt with interrupts masked.

## FEAT-06 Entropy source health

- **Requirements:** REQ-R03.
- **BDD:** `entropy_health.feature`. **Adversarial:** `test_dependency_failure.py`.
- **Behaviour:** `TRNG_IRQHandler` keeps the last sample and counts consecutive repeats; at 4 repeats (demo cutoff) it latches `_trng_fault` and disables the source.
- **Known limitations:** the cutoff is not derived from a measured min-entropy; there is no adaptive proportion test; nothing consumes the entropy yet (L-07).
