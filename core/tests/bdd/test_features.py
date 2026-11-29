"""Executable specification: binds every scenario in ./features to step code."""

from __future__ import annotations

import struct
import subprocess
import sys
import zlib
from pathlib import Path

import pytest
from emulator import (
    CALLEE_SAVED,
    GETREC,
    ROOT,
    SRC,
    Device,
    build,
    donate_frame,
    ndef_text,
    status,
)
from pytest_bdd import given, parsers, scenarios, then, when

scenarios(
    "donation_intake.feature",
    "recognition_token.feature",
    "donation_log.feature",
    "nfc_transport.feature",
    "boot_and_build.feature",
    "entropy_health.feature",
    "repository_governance.feature",
)

SLOT = 16


@pytest.fixture
def ctx() -> dict[str, object]:
    return {}


def _dev(ctx: dict[str, object]) -> Device:
    dev = ctx["device"]
    assert isinstance(dev, Device)
    return dev


def _send(ctx: dict[str, object], frame: bytes) -> None:
    ctx["last_frame"] = frame
    ctx["response"] = _dev(ctx).apdu(frame)


# ------------------------------------------------------------------ given
@given("a freshly reset device")
def fresh(ctx: dict[str, object], device: Device) -> None:
    ctx["device"] = device


@given(parsers.parse("{count:d} donations have been accepted"))
def donations(ctx: dict[str, object], count: int) -> None:
    for _ in range(count):
        assert status(_dev(ctx).apdu(donate_frame(1))) == 0x9000


@given(parsers.parse("the committed donation id is {value:d}"))
def committed(ctx: dict[str, object], value: int) -> None:
    _dev(ctx).set_u32("_seq_counter", value)


@given("a recognition token is marked ready")
def mark_ready(ctx: dict[str, object]) -> None:
    _dev(ctx).set_u32("_recog_ready", 1)


@given(parsers.parse("log slot {slot:d} is not erased"))
def slot_not_erased(ctx: dict[str, object], slot: int) -> None:
    dev = _dev(ctx)
    dev.write(dev.addr("_flash_mirror") + slot * SLOT, b"\x00")


@given(parsers.parse("one bit of log slot {slot:d} is flipped"))
def flip_bit(ctx: dict[str, object], slot: int) -> None:
    dev = _dev(ctx)
    address = dev.addr("_flash_mirror") + slot * SLOT + 4  # low byte of the amount
    dev.write(address, bytes([dev.read(address, 1)[0] ^ 0x01]))


@given("every log slot is occupied")
def log_full(ctx: dict[str, object]) -> None:
    dev = _dev(ctx)
    dev.write("_flash_mirror", b"\x00" * 0x4000)


@given("a donation frame has been received but not yet handled")
def pending(ctx: dict[str, object]) -> None:
    _dev(ctx).nfc_receive(donate_frame(42))


# ------------------------------------------------------------------ when
@when(parsers.parse("a donation of {amount:d} is sent with the demonstrator signature"))
def send_donation(ctx: dict[str, object], amount: int) -> None:
    _send(ctx, donate_frame(amount))


@when("the same donation frame is sent again")
def replay(ctx: dict[str, object]) -> None:
    frame = ctx["last_frame"]
    assert isinstance(frame, bytes)
    _send(ctx, frame)


@when(parsers.parse('the frame "{hexframe}" is sent'))
def send_frame(ctx: dict[str, object], hexframe: str) -> None:
    _send(ctx, bytes.fromhex(hexframe))


@when("GET_RECOG is sent")
def send_getrec(ctx: dict[str, object]) -> None:
    _send(ctx, GETREC)


@when("the device restarts keeping its log")
def restart(ctx: dict[str, object]) -> None:
    dev = _dev(ctx)
    log = dev.read("_flash_mirror", 0x4000)
    fresh_dev = Device(dev.elf_path)
    fresh_dev.reset()  # the simulation erases its mirror at reset ...
    fresh_dev.write("_flash_mirror", log)  # ... so restore what a real flash would have kept
    fresh_dev.call("Log_Recover_Seq")
    ctx["device"] = fresh_dev


@when("a GET_RECOG frame arrives")
def getrec_arrives(ctx: dict[str, object]) -> None:
    _dev(ctx).nfc_receive(GETREC)


@when(parsers.parse("a frame declaring length {length:d} arrives"))
def odd_length(ctx: dict[str, object], length: int) -> None:
    _dev(ctx).nfc_receive(bytes(length), length=length)


@when("the firmware is assembled without the demonstrator flag", target_fixture="build_result")
def assemble_production(tmp_path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["arm-none-eabi-as", "-mcpu=cortex-m4", "-mthumb", str(SRC), "-o", str(tmp_path / "p.o")],
        capture_output=True,
        text=True,
        check=False,
    )


@when("the firmware is assembled with the demonstrator flag", target_fixture="image")
def assemble_demo(tmp_path: Path) -> Path:
    return build(tmp_path)


@when("CRC32 is called with callee-saved registers marked", target_fixture="aapcs")
def crc_canaries(ctx: dict[str, object]) -> tuple[dict[int, int], int, int]:
    dev = _dev(ctx)
    _, diffs, sp_before, sp_after = dev.call_with_canaries("CRC32", dev.addr("_thanks"), 9)
    return diffs, sp_before, sp_after


@when(parsers.parse("the entropy source delivers the same word {times:d} times"))
def stuck(ctx: dict[str, object], times: int) -> None:
    dev = _dev(ctx)
    for _ in range(times):
        dev.periph.trng_samples.append(0xDEADBEEF)
        dev.call("TRNG_IRQHandler")


@when(parsers.parse("the entropy source delivers {count:d} different words"))
def varying(ctx: dict[str, object], count: int) -> None:
    dev = _dev(ctx)
    for value in range(1, count + 1):
        dev.periph.trng_samples.append(value * 0x9E3779B1 & 0xFFFFFFFF)
        dev.call("TRNG_IRQHandler")


# ------------------------------------------------------------------ then
@then(parsers.parse("the response status is {code}"))
def response_status(ctx: dict[str, object], code: str) -> None:
    response = ctx["response"]
    assert isinstance(response, bytes) and len(response) >= 2
    assert status(response) == int(code, 16), response.hex()


@then(parsers.parse("the donation counter is {value:d}"))
def counter(ctx: dict[str, object], value: int) -> None:
    assert _dev(ctx).u32("_seq_counter") == value


@then("a recognition token is ready")
def token_ready(ctx: dict[str, object]) -> None:
    assert _dev(ctx).u32("_recog_ready") == 1


@then("no recognition token is ready")
def token_not_ready(ctx: dict[str, object]) -> None:
    assert _dev(ctx).u32("_recog_ready") == 0


@then(parsers.parse("log slot {slot:d} holds donation {seq:d} of amount {amount:d} with a valid checksum"))
def slot_holds(ctx: dict[str, object], slot: int, seq: int, amount: int) -> None:
    dev = _dev(ctx)
    raw = dev.read(dev.addr("_flash_mirror") + slot * SLOT, SLOT)
    got_seq, got_amount, crc, reserved = struct.unpack("<IIII", raw)
    assert (got_seq, got_amount) == (seq, amount)
    assert crc == zlib.crc32(raw[:8])
    assert reserved == 0xFFFFFFFF


@then("the receive buffer is all zeroes")
def rx_zero(ctx: dict[str, object]) -> None:
    dev = _dev(ctx)
    assert dev.read("_rx_buf", 256) == bytes(256)
    assert dev.u32("_rx_len") == 0


@then(parsers.parse('the token text is "{text}"'))
def token_text(ctx: dict[str, object], text: str) -> None:
    response = ctx["response"]
    assert isinstance(response, bytes)
    assert status(response) == 0x9000
    assert ndef_text(response) == text


@then(parsers.parse('after one more donation the token text is "{text}"'))
def one_more(ctx: dict[str, object], text: str) -> None:
    dev = _dev(ctx)
    assert status(dev.apdu(donate_frame(1))) == 0x9000
    assert ndef_text(dev.apdu(GETREC)) == text


@then(parsers.parse("{count:d} frame has been dropped"))
def dropped(ctx: dict[str, object], count: int) -> None:
    assert _dev(ctx).u32("_rx_dropped") == count


@then(parsers.parse("handling the pending frame gives status {code}"))
def handle_pending(ctx: dict[str, object], code: str) -> None:
    dev = _dev(ctx)
    assert status(dev.service()) == int(code, 16)
    assert dev.u32("_job_pending") == 0


@then("no job is pending")
def no_job(ctx: dict[str, object]) -> None:
    assert _dev(ctx).u32("_job_pending") == 0


@then("the receive FIFO is empty")
def fifo_empty(ctx: dict[str, object]) -> None:
    dev = _dev(ctx)
    assert not dev.periph.rx and dev.periph.rx_underflow == 0


@then("exactly one reply frame was transmitted")
def one_reply(ctx: dict[str, object]) -> None:
    tx = _dev(ctx).periph.tx
    assert tx and tx[0] == len(tx) - 1 == 2


@then(parsers.parse('assembly fails with "{text}"'))
def assembly_fails(build_result: subprocess.CompletedProcess[str], text: str) -> None:
    assert build_result.returncode != 0
    assert text in build_result.stderr


@then(parsers.parse('the image contains "{text}"'))
def image_contains(image: Path, text: str) -> None:
    assert text.encode() in image.read_bytes()


@then("NVIC interrupts 0 and 1 are enabled")
def nvic(ctx: dict[str, object]) -> None:
    assert _dev(ctx).periph.nvic_iser0 & 0b11 == 0b11


@then("the NFC receive interrupt is enabled")
def inten(ctx: dict[str, object]) -> None:
    assert _dev(ctx).periph.inten & 1


@then("the vector table is at the start of flash with Thumb entry points")
def vectors(image: Path) -> None:
    dev = Device(image)
    words = struct.unpack("<18I", dev.read(0x08000000, 72))
    assert words[0] == 0x20010000  # _estack
    assert words[1] == dev.symbols["Reset_Handler"] | 1
    for index in (1, 2, 3, 4, 5, 6, 11, 12, 14, 15, 16, 17):
        assert words[index] & 1, f"vector {index} lacks the Thumb bit"
    assert words[16] == dev.symbols["NFC_IRQHandler"] | 1
    assert words[17] == dev.symbols["TRNG_IRQHandler"] | 1


@then("the callee-saved registers are unchanged")
def unchanged(aapcs: tuple[dict[int, int], int, int]) -> None:
    diffs, sp_before, sp_after = aapcs
    assert not diffs and sp_before == sp_after
    assert len(CALLEE_SAVED) == 8


@then("the entropy fault is latched")
def fault_latched(ctx: dict[str, object]) -> None:
    assert _dev(ctx).u32("_trng_fault") == 1


@then("the entropy source is disabled")
def trng_disabled(ctx: dict[str, object]) -> None:
    assert _dev(ctx).periph.trng_ctrl == 0


@then("the entropy fault is not latched")
def fault_clear(ctx: dict[str, object]) -> None:
    assert _dev(ctx).u32("_trng_fault") == 0


@then("the marking check passes")
def marking_ok() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "apply_marking.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout


@then("the traceability check passes")
def traceability_ok() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "check_traceability.py")], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout


@then("checking an all-zero and a random signature executes the same number of instructions")
def sig_constant_time(ctx: dict[str, object]) -> None:
    dev = _dev(ctx)
    sig = dev.addr("_rx_buf") + 6
    msg = dev.addr("_rx_buf") + 2
    counts = []
    for signature in (bytes(64), bytes(range(1, 65))):
        dev.write(sig, signature)
        dev.call("Verify_Donation_Signature_Ct", msg, sig)
        counts.append(dev.instructions)
    assert counts[0] == counts[1]
