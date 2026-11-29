"""Floods and exhaustion: busy buffer, full log, counter at its limit."""

from __future__ import annotations

import pytest
from emulator import GETREC, Device, donate_frame, ndef_text, status


@pytest.mark.feat("FEAT-04")
@pytest.mark.req("REQ-R01")
def test_flood_while_busy_never_overwrites_the_pending_frame(device: Device) -> None:
    device.nfc_receive(donate_frame(123))
    pending = device.read("_rx_buf", 70)
    for _ in range(300):
        device.nfc_receive(GETREC + bytes(100))
    assert device.read("_rx_buf", 70) == pending
    assert device.u32("_rx_dropped") == 300
    assert status(device.service()) == 0x9000
    assert device.u32("_seq_counter") == 1


@pytest.mark.feat("FEAT-03")
@pytest.mark.req("REQ-R02")
def test_log_holds_exactly_1024_records_then_refuses(device: Device) -> None:
    for expected in range(1, 1025):
        assert status(device.apdu(donate_frame(1))) == 0x9000, expected
    assert device.u32("_seq_counter") == 1024
    assert status(device.apdu(donate_frame(1))) == 0x6A84
    assert device.u32("_seq_counter") == 1024
    assert ndef_text(device.apdu(GETREC)) == "Thanks: #1024"


@pytest.mark.feat("FEAT-01")
@pytest.mark.req("REQ-R02")
def test_counter_at_its_limit_refuses_rather_than_wraps(device: Device) -> None:
    device.set_u32("_seq_counter", 0xFFFFFFFF)
    assert status(device.apdu(donate_frame(1))) == 0x6A84
    assert device.u32("_seq_counter") == 0xFFFFFFFF
