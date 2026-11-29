> **DRAFT · UNDER REVIEW** · xPrompts-Wallets research demonstrator · MIT licence (see LICENSE) · Not a production wallet.

# Policies

Changing a policy needs, in the same change: an impact assessment, the tests that enforce it, and a
rollback plan. A policy with no enforcing test is not in force.

| ID | Policy | Enforced by |
|---|---|---|
| POL-001 | Change control and release gates (public edition) | CI workflow, `tools/check_traceability.py`, `tools/apply_marking.py` |
| POL-002 | Fail-closed firmware | `boot_and_build.feature`, `test_permission_escalation.py`, `test_aapcs.py` |
