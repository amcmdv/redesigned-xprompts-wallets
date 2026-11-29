> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# Security

## This is not a secure device

The demonstrator **accepts forged donations** (the signature stub accepts 64 zero bytes, L-01), **accepts
replays** (L-02), has **no secure boot** (L-03), and its log checksum is **not tamper evidence** (L-04).
The source refuses to assemble anything but the demonstrator image for that reason
([ADR-0002](core/design/ADR-0002-build-profiles.md)). Do not flash it to a device that handles real value,
keys or donor data. Details and remediation paths: [`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md).

## Reporting

Report a suspected vulnerability privately to the repository owner through their GitHub profile. Do not
open a public issue for it. This is a single-maintainer research project and no response time is
committed. The limitations listed in `docs/KNOWN_LIMITATIONS.md` are known and need no report.

## Supported versions

Only the latest public edition on `main`.

## Position

- Threat model: [`core/security/THREAT_MODEL.md`](core/security/THREAT_MODEL.md).
- Policies: [`core/policies/`](core/policies/README.md) (POL-002: fail-closed firmware).
- Path to real cryptography and secure boot: [`core/design/ADR-0003-signature-and-secure-boot.md`](core/design/ADR-0003-signature-and-secure-boot.md).

## Principles applied

Fail closed: every refusal changes nothing and says so. Acknowledge only what is durable. Keep secrets out
of memory once used. Make insecure builds impossible rather than documented. Each is enforced by tests in
`core/tests/`.
