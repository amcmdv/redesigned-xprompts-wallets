> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# Requirements

Baseline 0.1.0, derived from the brief (`BRIEF.md`) and from the findings of the code review
(held privately; open items are public in `docs/KNOWN_LIMITATIONS.md`). Every requirement has at least one BDD scenario;
`tools/check_traceability.py` enforces this in CI and generates `docs/TRACEABILITY.md`.
"Not built" requirements are written as executable specifications that fail strictly (`@xfail`):
CI goes red the day one starts passing without this table being updated.

## Functional

| ID | Requirement | Feature | Origin |
|---|---|---|---|
| REQ-F01 | Accept a DONATE frame of exactly 70 bytes (CLA 0x80, INS 0x30, amount u32 little-endian, signature 64 bytes) with a non-zero amount and a signature the verifier accepts: make the record durable, commit the next id, set the recognition-ready flag, reply 9000. | FEAT-01 | BR-2 |
| REQ-F02 | When a token is ready, reply to GET_RECOG with one NDEF Text record "Thanks: #<id>" (id = last committed id, decimal, most significant digit first, exact payload length) followed by 9000, and clear the flag. When none is ready, reply 6985. | FEAT-02 | BR-3 |
| REQ-F03 | A log record is a 16-byte slot [seq, amount, CRC-32 of seq and amount, reserved] at slot seq mod 1024. It is written only into a fully erased slot and read back before the id is committed. | FEAT-03 | BR-2, BR-4.3, BR-5.3, L-05 |
| REQ-F04 | The id is monotonic across restarts: at boot it is recovered as the highest seq among slots that are not erased, whose CRC matches, and that sit in the slot their seq maps to. | FEAT-03 | BR-3 |
| REQ-F05 | Every frame that reaches the main loop gets exactly one reply ending in an ISO/IEC 7816-4 status word; a refused frame changes no state. | FEAT-01, FEAT-02, FEAT-04 | - |

## Quality

| ID | Attribute | Requirement | Feature | Origin |
|---|---|---|---|---|
| REQ-S01 | Security | No image can be built unless the demonstrator flag is exactly 1; the demonstrator image carries a marker string saying its security functions are stubs. | FEAT-05 | L-01, L-03; ADR-0002 |
| REQ-S02 | Security | A frame of length 0 or greater than 240 is drained from the FIFO, dropped and counted; no write ever lands outside a buffer. | FEAT-04 | Length cap of the proof of concept |
| REQ-S03 | Security | Routines that handle secret-dependent data (signature check, constant-time compare, erased check) execute a number of instructions that does not depend on the data. | FEAT-01 | BR-2, BR-5.2 |
| REQ-S04 | Security | The receive buffer and its length are zeroised after every APDU, before the buffer is released to the interrupt handler. | FEAT-01 | BR-5.2 |
| REQ-S05 | Security | A DONATE that has been accepted once is refused if replayed. **Not built** (L-02, OD-5). | FEAT-01 | BR-4.4 |
| REQ-S06 | Security | A DONATE is accepted only with a valid ECDSA P-256 signature, by an authorised key, over the amount and its anti-replay counter. **Not built**: the demonstrator stub accepts the all-zero signature (L-01, ADR-0003). | FEAT-01 | BR-4.2 |
| REQ-R01 | Reliability | The interrupt handler never writes a buffer the main loop owns: frames arriving while it is busy are dropped and counted; the buffer is released only after the reply is sent and the buffer scrubbed; the interrupt is acknowledged every time. | FEAT-04 | - |
| REQ-R02 | Reliability | A target slot that is not erased, a write that does not read back, a full log, or an exhausted counter is refused with 6A84 and leaves the id unchanged. A corrupt, torn or misplaced record is ignored at recovery. | FEAT-03 | BR-4.3, L-05 |
| REQ-R03 | Reliability | The entropy source is health-tested with a repetition count test; reaching the cutoff latches a fault and disables the source. | FEAT-06 | BR-5.1; L-07 |
| REQ-R04 | Reliability | Reset places a vector table with Thumb entry points at the flash origin, zeroes .bss, enables the NFC and TRNG interrupts in the NVIC and the peripheral, and reaches the main loop; faults halt with interrupts masked. | FEAT-05 | - |
| REQ-E01 | Engineering | Every routine preserves r4-r11 and the stack pointer (AAPCS). | FEAT-05 | - |
| REQ-E02 | Engineering | The image builds from the repository with stock GNU binutils, the checked-in linker script and `make firmware`, with warnings treated as errors, and stays out of the flash region reserved for the log. | FEAT-05 | - |
| REQ-G02 | Governance | Every documentation file carries the document marking on its first line. | Repository | POL-001 clause 7; OD-1 |
| REQ-G03 | Governance | Every requirement has a BDD scenario and every feature an adversarial test; the traceability matrix is current. | Repository | POL-001 clause 2 |
