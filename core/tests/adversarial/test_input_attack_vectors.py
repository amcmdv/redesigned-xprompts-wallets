"""Hostile frames over NFC. Fail closed: refuse, never fault, never change state."""

from __future__ import annotations

import random

import pytest
from emulator import GETREC, Device, donate_frame, status

ALLOWED = {0x9000, 0x6700, 0x6982, 0x6985, 0x6A80, 0x6A84, 0x6D00, 0x6E00}


@pytest.mark.feat("FEAT-01", "FEAT-02", "FEAT-04")
@pytest.mark.req("REQ-F05", "REQ-S02")
def test_random_frames_never_fault_and_only_valid_donations_change_state(device: Device) -> None:
    rng = random.Random(20261129)
    for _ in range(400):
        length = rng.choice([rng.randint(1, 8), 70, rng.randint(1, 240)])
        frame = bytearray(rng.randbytes(length))
        if rng.random() < 0.5:
            frame[0] = 0x80
        if rng.random() < 0.3 and length > 1:
            frame[1] = rng.choice([0x30, 0x40])
        before = (device.u32("_seq_counter"), device.read("_flash_mirror", 0x4000))
        response = device.apdu(bytes(frame))
        assert len(response) >= 2 and status(response) in ALLOWED
        if status(response) != 0x9000 or frame[:2] != b"\x80\x30":
            assert (device.u32("_seq_counter"), device.read("_flash_mirror", 0x4000)) == before
    assert device.u32("_rx_dropped") == 0  # every one of these lengths is acceptable


@pytest.mark.feat("FEAT-01")
@pytest.mark.req("REQ-F05")
@pytest.mark.parametrize("length", [69, 71, 240])
def test_donate_of_wrong_length_is_refused(device: Device, length: int) -> None:
    frame = (donate_frame(5) + bytes(200))[:length]
    assert status(device.apdu(frame)) == 0x6700
    assert device.u32("_seq_counter") == 0


@pytest.mark.feat("FEAT-01")
@pytest.mark.req("REQ-S06")
def test_every_single_byte_signature_change_is_refused_by_the_stub(device: Device) -> None:
    for position in range(64):
        signature = bytearray(64)
        signature[position] = 1
        assert status(device.apdu(donate_frame(5, bytes(signature)))) == 0x6982
    assert device.u32("_seq_counter") == 0


@pytest.mark.feat("FEAT-02")
@pytest.mark.req("REQ-F05")
def test_get_recog_with_trailing_data_is_refused_and_keeps_the_token(device: Device) -> None:
    device.apdu(donate_frame(5))
    assert status(device.apdu(GETREC + b"\x00")) == 0x6700
    assert device.u32("_recog_ready") == 1


@pytest.mark.feat("FEAT-04")
@pytest.mark.req("REQ-S02")
def test_declared_length_longer_than_the_bytes_present_does_not_fault(device: Device) -> None:
    device.periph.rx.extend([200, 0x80, 0x30])  # declares 200, delivers 2
    device.periph.intstat |= 1
    device.call("NFC_IRQHandler")
    response = device.service()
    assert status(response) == 0x6700
    assert device.read("_tx_buf", 256)[2:] == bytes(254)  # nothing written past the reply
