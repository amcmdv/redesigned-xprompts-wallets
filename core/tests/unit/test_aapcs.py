"""Every routine preserves r4-r11 and SP (AAPCS). This class of defect corrupted
memory in the original proof of concept: CRC32, memcmp_ct and udiv10 clobbered registers
their callers relied on."""

from __future__ import annotations

import pytest
from emulator import CALLEE_SAVED, Device, donate_frame


def _args(device: Device, routine: str) -> tuple[int, ...]:
    buf = device.addr("_tx_buf")
    return {
        "CRC32": (buf, 16),
        "memcmp_ct": (buf, buf + 64, 16),
        "Mem_Is_Erased": (buf, 16),
        "Load_U32_LE": (buf,),
        "udiv10": (4294967295,),
        "Flash_Program": (buf, buf + 64, 16),
        "Verify_Donation_Signature_Ct": (buf, buf),
        "Append_Status": (0x9000,),
        "Flash_Append_Record": (device.addr("_rx_buf") + 2,),
    }.get(routine, ())


ROUTINES = [
    "CRC32",
    "memcmp_ct",
    "Mem_Is_Erased",
    "Load_U32_LE",
    "udiv10",
    "Flash_Program",
    "Flash_Sim_Erase",
    "Log_Recover_Seq",
    "Verify_Donation_Signature_Ct",
    "SecureBoot_Verify",
    "Append_Status",
    "Buffers_Scrub",
    "Flash_Append_Record",
    "APDU_Handle",
    "APDU_Handle_DONATE",
    "APDU_Handle_GETREC",
    "NFC_Init",
    "TRNG_Init",
    "TRNG_IRQHandler",
    "NFC_IRQHandler",
    "NFC_Transmit_Response",
    "Main_Service_Once",
    "LED_Blink_Once",
]


@pytest.mark.req("REQ-E01")
@pytest.mark.parametrize("routine", ROUTINES)
def test_routine_preserves_callee_saved_registers(device: Device, routine: str) -> None:
    device.write("_rx_buf", donate_frame(9))
    device.set_u32("_rx_len", 70)
    device.set_u32("_recog_ready", 1)
    device.set_u32("_job_pending", 1)
    _, diffs, sp_before, sp_after = device.call_with_canaries(routine, *_args(device, routine))
    assert not diffs, {f"r{4 + CALLEE_SAVED.index(reg)}": hex(v) for reg, v in diffs.items()}
    assert sp_before == sp_after
