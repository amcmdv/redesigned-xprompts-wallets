> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# ADR-0002: Build profiles and fail-closed gating

Status: accepted for 0.1.0.

## Context

The signature check accepts the all-zero signature (L-01) and secure boot is a bypass (L-03).
Both are what the brief asks for in a demonstrator ("stubbed"). The danger is an image with these stubs
reaching a device that holds value, through a forgotten flag or a copy-paste build line.

## Options

| Technology/Approach | Initial Cost | Maintenance Overhead | Security Risk | Scale Limit | Verdict |
|---|---|---|---|---|---|
| One build, stubs documented in comments | None | None | High: nothing stops the image being flashed | n/a | Rejected (the original's position) |
| Runtime flag that disables DONATE unless set | Low | Low | Medium: a flag in flash can be flipped; the stub code is still present | n/a | Rejected |
| Assembly refuses unless `WALLET_DEMO` is exactly 1; demo image embeds a marker string | Low | Low | Low: no production image can be produced at all until real primitives replace the stubs | n/a | **Chosen** |

## Decision

1. `wallet_fw.s` stops with `.error` unless `WALLET_DEMO` is defined and equal to 1. `WALLET_DEMO=0` and other values are refused (tested; the first draft used `.ifndef` alone, which `--defsym WALLET_DEMO=0` would have passed).
2. The demonstrator image contains `WALLET-DEMO-BUILD: SIGNATURE AND SECURE BOOT ARE STUBS - NOT FOR DEVICES`.
3. A production profile is added only together with the ADR-0003 implementation, and its gate removes the stubs from the source rather than skipping them.

## Consequences

- `make firmware` builds the demonstrator; `make production-refused` proves the gate in CI.
- A marker string can be stripped by someone determined; the gate's purpose is to stop accidents, not insiders.
