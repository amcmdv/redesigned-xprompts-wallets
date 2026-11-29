"""Build-profile abuse: every route to an image without real crypto must be refused."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from emulator import SRC


def _assemble(tmp_path: Path, *flags: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["arm-none-eabi-as", "-mcpu=cortex-m4", "-mthumb", *flags, str(SRC), "-o", str(tmp_path / "x.o")],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.feat("FEAT-05")
@pytest.mark.req("REQ-S01")
@pytest.mark.parametrize("flags", [(), ("--defsym", "WALLET_DEMO=0"), ("--defsym", "WALLET_DEMO=2")])
def test_no_flag_value_other_than_one_produces_an_image(tmp_path: Path, flags: tuple[str, ...]) -> None:
    result = _assemble(tmp_path, *flags)
    assert result.returncode != 0
    assert "production build refused" in result.stderr


@pytest.mark.feat("FEAT-05")
@pytest.mark.req("REQ-S01")
def test_the_stubs_cannot_hide_their_names(elf: Path) -> None:
    data = elf.read_bytes()
    assert b"WALLET-DEMO-BUILD" in data
    assert b"Verify_Donation_Signature_Ct" in data and b"SecureBoot_Verify" in data
