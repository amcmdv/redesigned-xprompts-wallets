> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# xPrompts-Wallets: Crypto Charity Wallet recognition firmware

ARM Cortex-M4 assembly that accepts a donation over NFC, records it in a CRC-protected log, and answers
with a recognition token: `Thanks: #<id>`. A research demonstrator of how rules of recognition can live
directly at the hardware level ([brief](core/requirements/BRIEF.md)).

**Status: 0.1.0, public edition.** Assembles, boots and meets the brief in a Cortex-M4 emulator, with a
test suite that runs on every change. **Not a wallet and not for a real device:** signature verification
and secure boot are demonstrator stubs, there is no replay protection, and the log cannot erase. The source
refuses to assemble anything but the demonstrator image until those are replaced
([ADR-0002](core/design/ADR-0002-build-profiles.md)). Every open limitation, with its severity and the path
to fixing it, is in [`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md).

## What it does

```
reader → DONATE    80 30 | amount u32 LE | signature[64]     device → 90 00
reader → GET_RECOG 80 40                                     device → NDEF Text "Thanks: #12" | 90 00
```

- **DONATE** is checked (length, non-zero amount, signature stub), written into an erased 16-byte log slot, read back, and only then committed and acknowledged.
- **GET_RECOG** returns one NDEF Text record naming the last donation, once.
- The donation id survives a restart: it is recovered from the log at boot.
- Every refusal answers with an ISO/IEC 7816-4 status word and changes nothing.

Full wire format: [`core/design/APDU_PROTOCOL.md`](core/design/APDU_PROTOCOL.md).

## What is in this repository

| Path | Contents |
|---|---|
| `src/firmware/` | `wallet_fw.s` (the firmware, GNU as syntax) and `wallet_fw.ld` (linker script) |
| [`core/requirements/`](core/requirements/REQUIREMENTS.md) | The brief and the requirements derived from it |
| [`core/design/`](core/design/FEATURES.md) | Feature definitions, the wire protocol, and three architecture decision records |
| [`core/architecture/`](core/architecture/ARCHITECTURE.md) | How the firmware is built, and what the emulator does and does not prove |
| [`core/security/`](core/security/THREAT_MODEL.md) | STRIDE threat model of 0.1.0 |
| [`core/policies/`](core/policies/README.md) | Change control and fail-closed firmware policies |
| `core/tests/` | Unit, BDD, adversarial and integration tests in a Cortex-M4 emulator |
| [`docs/`](docs/PUBLICATION.md) | Known limitations, traceability matrix, and what this public edition contains and withholds |
| `tools/` | Traceability gate and document-marking check |

## Build

GNU binutils for Arm (`sudo apt-get install binutils-arm-none-eabi`) and GNU make.

```bash
make firmware             # build/wallet_fw_demo.{elf,hex,lst,map}; warnings are errors
make production-refused   # proves a production image cannot be built
```

Equivalent by hand:

```bash
arm-none-eabi-as -mcpu=cortex-m4 -mthumb --defsym WALLET_DEMO=1 src/firmware/wallet_fw.s -o wallet_fw.o
arm-none-eabi-ld -T src/firmware/wallet_fw.ld wallet_fw.o -o wallet_fw.elf
arm-none-eabi-objcopy -O ihex wallet_fw.elf wallet_fw.hex
```

The memory map and peripheral registers are **illustrative** (a generic Cortex-M4 part), so the image is
for the emulator, not for a board, until a target part is chosen (open decision OD-2).

## Test

Python 3.11 or later.

```bash
python -m venv .venv && . .venv/bin/activate
pip install --require-hashes --no-deps -r requirements/dev.lock
pytest        # the full suite, in the Unicorn Cortex-M4 emulator
make gates    # build, production refusal, tests, traceability, marking
```

The tests load the linked image into Unicorn's Cortex-M4 model, model the NFC, TRNG and GPIO registers in
Python, and call routines and interrupt handlers directly. They are the "test simulation" the brief asks
for: they check that `APDU_Handle_DONATE` sets `_recog_ready` and increments `_seq_counter`, and that
`APDU_Handle_GETREC` builds `Thanks: #<id>` in `_tx_buf`, among much else. What emulation does and does
not prove is set out in [`ARCHITECTURE.md`](core/architecture/ARCHITECTURE.md#what-the-emulator-proves-and-what-it-does-not).

Two scenarios are executable specifications of requirements that are **not built** and fail on purpose
(`xfail_strict`): a replayed donation must be refused (REQ-S05) and a forged signature must be refused
(REQ-S06).

## Path to real hardware

From the brief (BR-4):

1. Choose the target part and port the registers, flash geometry and NFC driver (OD-2).
2. Real ECDSA P-256 with an anti-replay counter, through a secure element or the part's accelerator ([ADR-0003](core/design/ADR-0003-signature-and-secure-boot.md), OD-5).
3. Page erase, brown-out safety and a MAC over the log (L-04, L-05).
4. Secure boot from an immutable first stage (L-03).

## About this edition

This repository is generated from the maintainer's private source repository and is not edited directly:
changes are made there, reviewed, and republished. The published firmware is checked to assemble to the
same bytes as the reviewed source, and every file is listed with its SHA-256 in
[`MANIFEST.sha256`](MANIFEST.sha256). The firmware is a rebuild of an earlier proof of concept that never
built; that history, the code review and its working records are held privately. What is withheld and why:
[`docs/PUBLICATION.md`](docs/PUBLICATION.md).

## Where to start reading

1. [`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md): what this firmware does not do, and why that matters.
2. [`core/requirements/BRIEF.md`](core/requirements/BRIEF.md) and [`REQUIREMENTS.md`](core/requirements/REQUIREMENTS.md): what it is meant to do.
3. [`core/architecture/ARCHITECTURE.md`](core/architecture/ARCHITECTURE.md): how it does it.
4. [`src/firmware/wallet_fw.s`](src/firmware/wallet_fw.s): the firmware.

## Licence

MIT. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
