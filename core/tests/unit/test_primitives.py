"""Primitives against reference implementations (Python zlib, integer arithmetic)."""

from __future__ import annotations

import random
import struct
import zlib

import pytest
from emulator import Device

SCRATCH = "_tx_buf"


@pytest.mark.req("REQ-F03")
@pytest.mark.parametrize("length", [0, 1, 2, 7, 8, 9, 31, 64, 200])
def test_crc32_matches_ieee_reference(device: Device, length: int) -> None:
    data = random.Random(length).randbytes(length)
    device.write(SCRATCH, data)
    assert device.call("CRC32", device.addr(SCRATCH), length) == zlib.crc32(data)


@pytest.mark.req("REQ-F02")
@pytest.mark.parametrize("value", [0, 1, 9, 10, 11, 99, 100, 123456789, 0x7FFFFFFF, 0xFFFFFFFF])
def test_udiv10_quotient_and_remainder(device: Device, value: int) -> None:
    device.call("udiv10", value)
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1

    assert device.uc.reg_read(UC_ARM_REG_R0) == value // 10
    assert device.uc.reg_read(UC_ARM_REG_R1) == value % 10


@pytest.mark.req("REQ-S03")
@pytest.mark.parametrize(("a", "b", "equal"), [(b"", b"", True), (b"abc", b"abc", True), (b"abc", b"abd", False)])
def test_memcmp_ct_result(device: Device, a: bytes, b: bytes, equal: bool) -> None:
    base = device.addr(SCRATCH)
    device.write(base, a)
    device.write(base + 128, b)
    assert (device.call("memcmp_ct", base, base + 128, len(a)) == 0) is equal


@pytest.mark.req("REQ-S03")
def test_memcmp_ct_time_is_independent_of_where_the_difference_is(device: Device) -> None:
    base = device.addr(SCRATCH)
    reference = bytes(32)
    counts = set()
    for position in [None, 0, 15, 31]:
        other = bytearray(reference)
        if position is not None:
            other[position] = 0xFF
        device.write(base, reference)
        device.write(base + 128, bytes(other))
        device.call("memcmp_ct", base, base + 128, 32)
        counts.add(device.instructions)
    assert len(counts) == 1


@pytest.mark.req("REQ-S03", "REQ-R02")
def test_erased_check_result_and_time(device: Device) -> None:
    base = device.addr(SCRATCH)
    counts = []
    for data, expected in [(b"\xff" * 16, 1), (b"\xff" * 15 + b"\xfe", 0), (b"\x00" * 16, 0)]:
        device.write(base, data)
        assert device.call("Mem_Is_Erased", base, 16) == expected
        counts.append(device.instructions)
    assert len(set(counts)) == 1


@pytest.mark.req("REQ-F01")
def test_amount_is_little_endian_and_alignment_free(device: Device) -> None:
    base = device.addr(SCRATCH) + 1  # deliberately unaligned
    device.write(base, struct.pack("<I", 0xA1B2C3D4))
    assert device.call("Load_U32_LE", base) == 0xA1B2C3D4


@pytest.mark.req("REQ-S06")
@pytest.mark.parametrize("position", [0, 31, 63])
def test_demo_stub_rejects_any_nonzero_signature_byte(device: Device, position: int) -> None:
    sig = bytearray(64)
    sig[position] = 0x80
    base = device.addr(SCRATCH)
    device.write(base, bytes(sig))
    assert device.call("Verify_Donation_Signature_Ct", base, base) == 0
