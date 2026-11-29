"""The documented build, the image layout, boot, and a full session across a restart."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from emulator import GETREC, ROOT, Device, donate_frame, ndef_text, status


@pytest.mark.req("REQ-E02")
def test_makefile_builds_and_refuses_production(tmp_path: Path) -> None:
    out = tmp_path / "build"
    for target in ("firmware", "production-refused"):
        result = subprocess.run(
            ["make", "-C", str(ROOT), f"OUT={out}", target], capture_output=True, text=True, check=False
        )
        assert result.returncode == 0, result.stdout + result.stderr
    assert (out / "wallet_fw_demo.hex").read_text().startswith(":")


@pytest.mark.req("REQ-E02")
def test_image_stays_out_of_the_reserved_log_region(elf: Path) -> None:
    out = subprocess.run(["arm-none-eabi-size", "-A", str(elf)], capture_output=True, text=True, check=True).stdout
    sizes = {line.split()[0]: int(line.split()[1]) for line in out.splitlines() if line.startswith(".")}
    assert 0x08000000 + sizes[".isr_vector"] + sizes[".text"] < 0x08040000
    assert sizes.get(".data", 0) == 0
    assert sizes[".bss"] + sizes[".stack_reserve"] <= 64 * 1024


@pytest.mark.req("REQ-R04", "REQ-F04")
def test_reset_reaches_the_main_loop_armed_and_erased(cold: Device) -> None:
    cold.write("_seq_counter", b"\xaa\xaa\xaa\xaa")  # garbage before .bss is zeroed
    executed = cold.reset()
    assert executed < 1_000_000
    assert cold.u32("_seq_counter") == 0
    assert cold.read("_flash_mirror", 0x4000) == b"\xff" * 0x4000
    assert cold.periph.led_writes == [1, 0]
    assert cold.periph.nvic_iser0 & 0b11 == 0b11 and cold.periph.trng_ctrl == 1 and cold.periph.nfc_ctrl == 1


@pytest.mark.req("REQ-F01", "REQ-F02", "REQ-F04")
def test_session_survives_restart(device: Device) -> None:
    for amount in (10, 20, 30):
        assert status(device.apdu(donate_frame(amount))) == 0x9000
    assert ndef_text(device.apdu(GETREC)) == "Thanks: #3"
    log = device.read("_flash_mirror", 0x4000)
    again = Device(device.elf_path)
    again.reset()
    again.write("_flash_mirror", log)
    again.call("Log_Recover_Seq")
    assert status(again.apdu(GETREC)) == 0x6985  # readiness is not persisted, by design
    assert status(again.apdu(donate_frame(40))) == 0x9000
    assert ndef_text(again.apdu(GETREC)) == "Thanks: #4"
