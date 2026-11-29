> **Research Demonstrator : Anthony Maregesi Chamba Muganda** · MIT licence (see LICENSE) · Not a production wallet.

# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions: [Semantic Versioning](https://semver.org/).
Public editions are numbered `<version>-public.<n>`; see [`docs/PUBLICATION.md`](docs/PUBLICATION.md).

## [0.1.0-public.2] - 2026-11-29

### Changed
- Document marking decided by the owner (OD-1): every document now carries `Research Demonstrator : Anthony Maregesi Chamba Muganda · MIT licence (see LICENSE) · Not a production wallet.` in place of the interim `DRAFT · UNDER REVIEW`. The licence is unchanged (MIT).

## [0.1.0-public.1] - 2026-11-29

First public edition of 0.1.0.

### Added
- `docs/KNOWN_LIMITATIONS.md`: every open limitation (L-01 to L-09) and open decision (OD-1 to OD-5).
- `docs/PUBLICATION.md`: what this edition contains, what it withholds and why, and how it is checked.
- `MANIFEST.sha256`: SHA-256 of every published file.
- Regression test `test_each_accepted_record_is_written_to_the_slot_its_id_maps_to`.

## [0.1.0] - 2026-11-29

First reviewed baseline: a rebuild of the original proof of concept, which did not assemble.

### Added
- `src/firmware/wallet_fw.s`: the firmware in GNU unified syntax for the Cortex-M4, and `src/firmware/wallet_fw.ld`.
- Build profiles: the source refuses to assemble unless `WALLET_DEMO` is exactly 1, and the image carries a demonstrator marker (ADR-0002, REQ-S01).
- ISO/IEC 7816-4 status words for every refusal; protocol written down in `core/design/APDU_PROTOCOL.md`.
- Id recovery from the log at boot; read-back verification before commit; repetition count test on the entropy source.
- Cortex-M4 emulator harness (`core/tests/emulator.py`, Unicorn) and the unit, BDD, adversarial and integration suites. REQ-S05 (anti-replay) and REQ-S06 (real signatures) written first as strictly failing specifications.
- Brief, requirements, features, ADR-0001 to ADR-0003, architecture, threat model, policies POL-001 and POL-002, traceability matrix, CI, Dependabot, secret scan.
- `Makefile` with `firmware`, `production-refused`, `test` and `gates`.

### Changed (compared with the proof of concept)
- A DONATE is 70 bytes. The token's digits read most significant first and its NDEF length is computed. GET_RECOG replies end in `90 00`.
- The log uses 16-byte slots, places each record by its id, uses IEEE CRC-32, and refuses when full instead of overwriting.
- The interrupt handler only buffers frames and acknowledges the interrupt; the main loop owns parsing; frames arriving while busy are dropped and counted.
- Every routine follows the Arm procedure call standard (AAPCS); secure boot returns, as an explicit bypass; the NVIC is enabled.
