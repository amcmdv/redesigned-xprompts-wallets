"""Peripheral misbehaviour: stuck entropy, spurious and repeated interrupts."""

from __future__ import annotations

import pytest
from emulator import Device, donate_frame, status


@pytest.mark.feat("FEAT-06")
@pytest.mark.req("REQ-R03")
def test_stuck_entropy_latches_after_exactly_the_cutoff(device: Device) -> None:
    for _ in range(4):  # first sample + 3 repeats: below the cutoff of 4 repeats
        device.periph.trng_samples.append(0x5A5A5A5A)
        device.call("TRNG_IRQHandler")
    assert device.u32("_trng_fault") == 0
    device.periph.trng_samples.append(0x5A5A5A5A)
    device.call("TRNG_IRQHandler")
    assert device.u32("_trng_fault") == 1 and device.periph.trng_ctrl == 0


@pytest.mark.feat("FEAT-06")
@pytest.mark.req("REQ-R03")
def test_entropy_interrupt_without_data_reads_nothing(device: Device) -> None:
    device.call("TRNG_IRQHandler")
    assert device.u32("_trng_repeat") == 0 and device.u32("_trng_fault") == 0


@pytest.mark.feat("FEAT-04")
@pytest.mark.req("REQ-S02", "REQ-R01")
def test_spurious_nfc_interrupt_touches_no_fifo(device: Device) -> None:
    device.periph.rx.extend([2, 0x80, 0x40])
    device.call("NFC_IRQHandler")  # INTSTAT clear
    assert len(device.periph.rx) == 3 and device.u32("_job_pending") == 0


@pytest.mark.feat("FEAT-04")
@pytest.mark.req("REQ-R01")
def test_interrupt_is_acknowledged_so_it_cannot_refire_forever(device: Device) -> None:
    device.nfc_receive(donate_frame(1))
    assert device.periph.intstat & 1 == 0


@pytest.mark.feat("FEAT-05")
@pytest.mark.req("REQ-R04")
def test_service_with_nothing_pending_transmits_nothing(device: Device) -> None:
    assert device.service() == b""
    assert status(device.apdu(donate_frame(1))) == 0x9000
