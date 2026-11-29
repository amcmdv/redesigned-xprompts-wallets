"""Flash log corruption: torn, flipped, misplaced and forged records."""

from __future__ import annotations

import struct
import zlib

import pytest
from emulator import GETREC, Device, donate_frame, ndef_text, status

SLOT = 16


def _restart(device: Device) -> Device:
    log = device.read("_flash_mirror", 0x4000)
    fresh = Device(device.elf_path)
    fresh.reset()
    fresh.write("_flash_mirror", log)
    fresh.call("Log_Recover_Seq")
    return fresh


@pytest.mark.feat("FEAT-03")
@pytest.mark.req("REQ-R02")
@pytest.mark.parametrize("bit", range(0, 96, 5))
def test_any_single_bit_flip_in_the_newest_record_is_detected(device: Device, bit: int) -> None:
    for _ in range(2):
        device.apdu(donate_frame(77))
    address = device.addr("_flash_mirror") + 2 * SLOT + bit // 8
    device.write(address, bytes([device.read(address, 1)[0] ^ (1 << (bit % 8))]))
    assert _restart(device).u32("_seq_counter") == 1


@pytest.mark.feat("FEAT-03")
@pytest.mark.req("REQ-F03")
def test_each_accepted_record_is_written_to_the_slot_its_id_maps_to(device: Device) -> None:
    """Each record lands in the slot its id maps to, with the IEEE CRC-32 of seq and amount."""
    amounts = [500, 1, 77, 0xFFFFFFFF, 12345]
    for amount in amounts:
        assert status(device.apdu(donate_frame(amount))) == 0x9000
    for seq, amount in enumerate(amounts, start=1):
        record = device.read(device.addr("_flash_mirror") + seq * SLOT, 12)
        assert record == struct.pack("<III", seq, amount, zlib.crc32(struct.pack("<II", seq, amount)))
    erased = device.read(device.addr("_flash_mirror") + (len(amounts) + 1) * SLOT, SLOT * 8)
    assert erased == b"\xff" * len(erased)


@pytest.mark.feat("FEAT-03")
@pytest.mark.req("REQ-R02")
def test_a_valid_record_in_the_wrong_slot_is_ignored(device: Device) -> None:
    record = struct.pack("<II", 900, 1)
    device.write(device.addr("_flash_mirror") + 5 * SLOT, record + struct.pack("<I", zlib.crc32(record)))
    assert _restart(device).u32("_seq_counter") == 0


@pytest.mark.feat("FEAT-03")
@pytest.mark.req("REQ-F04")
def test_known_limitation_crc_is_not_tamper_evidence(device: Device) -> None:
    """L-04 (open): anyone able to write the log can forge a record with a
    correct CRC and push the counter forward. Integrity against tampering needs a
    MAC under a device key or a secure element counter."""
    seq = 1000
    record = struct.pack("<II", seq, 1)
    slot = seq & 1023
    device.write(device.addr("_flash_mirror") + slot * SLOT, record + struct.pack("<I", zlib.crc32(record)))
    forged = _restart(device)
    assert forged.u32("_seq_counter") == seq
    forged.apdu(donate_frame(1))
    assert ndef_text(forged.apdu(GETREC)) == "Thanks: #1001"


@pytest.mark.feat("FEAT-03")
@pytest.mark.req("REQ-R02")
def test_a_bit_that_fails_to_program_is_caught_by_read_back(device: Device) -> None:
    """Simulate a stuck-at-1 cell: corrupt the slot at the moment verify starts."""
    from unicorn import UC_HOOK_CODE

    slot1 = device.addr("_flash_mirror") + SLOT
    entry = device.addr("memcmp_ct")

    def stuck(uc: object, address: int, size: int, data: object) -> None:
        device.write(slot1, b"\xff")

    handle = device.uc.hook_add(UC_HOOK_CODE, stuck, begin=entry, end=entry)
    try:
        response = device.apdu(donate_frame(500))
    finally:
        device.uc.hook_del(handle)
    assert status(response) == 0x6A84
    assert device.u32("_seq_counter") == 0
    assert device.u32("_recog_ready") == 0
