"""Cortex-M4 test harness: loads the firmware ELF into Unicorn and drives it.

What this emulates and what it does not (see core/architecture/ARCHITECTURE.md):

* Instructions: Unicorn (QEMU) Cortex-M4 model, Thumb-2 including UDIV/MLS/CLZ.
* Peripherals: the illustrative NFC, TRNG and GPIO registers declared in wallet_fw.s,
  modelled in Python by ``Peripherals``. NVIC writes are recorded, not acted on.
* Exceptions: not delivered by hardware. Tests call handlers as ordinary functions
  (``call("NFC_IRQHandler")``), which is how the code paths are exercised. Interrupt
  preemption timing is therefore NOT tested here; the race the design closes is argued
  in ARCHITECTURE.md and tested at the protocol level (busy frames are dropped).
* Cycle timing: not modelled. "Constant time" is checked as an identical count of
  executed instructions, which is necessary but not sufficient on real silicon.
"""

from __future__ import annotations

import struct
import subprocess
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from elftools.elf.elffile import ELFFile
from elftools.elf.sections import SymbolTableSection
from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_MCLASS, UC_MODE_THUMB, Uc, UcError
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_R2,
    UC_ARM_REG_R3,
    UC_ARM_REG_R4,
    UC_ARM_REG_R5,
    UC_ARM_REG_R6,
    UC_ARM_REG_R7,
    UC_ARM_REG_R8,
    UC_ARM_REG_R9,
    UC_ARM_REG_R10,
    UC_ARM_REG_R11,
    UC_ARM_REG_SP,
    UC_CPU_ARM_CORTEX_M4,
)

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "firmware" / "wallet_fw.s"
LDS = ROOT / "src" / "firmware" / "wallet_fw.ld"

FLASH, FLASH_SIZE = 0x08000000, 0x80000
RAM, RAM_SIZE = 0x20000000, 0x10000
MMIO, MMIO_SIZE = 0x40020000, 0x10000
SCS, SCS_SIZE = 0xE000E000, 0x1000
SENTINEL = 0x0807FF00  # return address for called routines; inside mapped flash, never code

ARG_REGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
CALLEE_SAVED = (
    UC_ARM_REG_R4,
    UC_ARM_REG_R5,
    UC_ARM_REG_R6,
    UC_ARM_REG_R7,
    UC_ARM_REG_R8,
    UC_ARM_REG_R9,
    UC_ARM_REG_R10,
    UC_ARM_REG_R11,
)

# Register offsets inside the MMIO window (base 0x40020000)
LED_OUT = 0x000C
TRNG_CTRL, TRNG_STAT, TRNG_DATA = 0x5000, 0x5004, 0x5008
NFC_CTRL, NFC_STAT, NFC_RXFIFO, NFC_TXFIFO, NFC_INTEN, NFC_INTSTAT = (
    0x6000,
    0x6004,
    0x6008,
    0x600C,
    0x6010,
    0x6014,
)
NVIC_ISER0 = 0x100  # inside the SCS window


class FirmwareFault(AssertionError):
    """The firmware touched unmapped memory, hung, or did not return."""


def build(out_dir: Path, *, demo: bool = True, source: Path = SRC, linker: Path = LDS) -> Path:
    """Assemble and link; return the ELF path. Raises CalledProcessError with stderr on failure."""
    out_dir.mkdir(parents=True, exist_ok=True)
    obj, elf = out_dir / "fw.o", out_dir / "fw.elf"
    flags = ["-mcpu=cortex-m4", "-mthumb", "--fatal-warnings"]
    if demo:
        flags += ["--defsym", "WALLET_DEMO=1"]
    subprocess.run(
        ["arm-none-eabi-as", *flags, str(source), "-o", str(obj)], check=True, capture_output=True, text=True
    )
    subprocess.run(
        ["arm-none-eabi-ld", "-T", str(linker), "--fatal-warnings", str(obj), "-o", str(elf)],
        check=True,
        capture_output=True,
        text=True,
    )
    return elf


@dataclass
class Peripherals:
    rx: deque[int] = field(default_factory=deque)
    tx: list[int] = field(default_factory=list)
    intstat: int = 0
    inten: int = 0
    nfc_ctrl: int = 0
    trng_ctrl: int = 0
    trng_samples: deque[int] = field(default_factory=deque)
    led_writes: list[int] = field(default_factory=list)
    nvic_iser0: int = 0
    rx_underflow: int = 0

    def read(self, off: int) -> int:
        if off == NFC_RXFIFO:
            if not self.rx:
                self.rx_underflow += 1
                return 0
            return self.rx.popleft()
        if off == NFC_INTSTAT:
            return self.intstat
        if off == NFC_INTEN:
            return self.inten
        if off == NFC_CTRL:
            return self.nfc_ctrl
        if off == TRNG_STAT:
            return 1 if self.trng_samples else 0
        if off == TRNG_DATA:
            return self.trng_samples.popleft() if self.trng_samples else 0
        if off == TRNG_CTRL:
            return self.trng_ctrl
        return 0

    def write(self, off: int, value: int) -> None:
        if off == NFC_TXFIFO:
            self.tx.append(value & 0xFF)
        elif off == NFC_INTSTAT:
            self.intstat &= ~value  # write-1-to-clear
        elif off == NFC_INTEN:
            self.inten = value
        elif off == NFC_CTRL:
            self.nfc_ctrl = value
        elif off == TRNG_CTRL:
            self.trng_ctrl = value
        elif off == LED_OUT:
            self.led_writes.append(value)


class Device:
    """One powered-on device: memory, peripherals and the loaded image."""

    def __init__(self, elf_path: Path) -> None:
        self.elf_path = elf_path
        self.periph = Peripherals()
        self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        self.uc.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
        self.uc.mem_map(FLASH, FLASH_SIZE)
        self.uc.mem_map(RAM, RAM_SIZE)
        self.uc.mmio_map(MMIO, MMIO_SIZE, self._mmio_read, None, self._mmio_write, None)
        self.uc.mmio_map(SCS, SCS_SIZE, self._scs_read, None, self._scs_write, None)
        self.symbols: dict[str, int] = {}
        with elf_path.open("rb") as handle:
            elf = ELFFile(handle)
            for segment in elf.iter_segments():
                if segment["p_type"] == "PT_LOAD" and segment["p_filesz"]:
                    self.uc.mem_write(segment["p_paddr"], segment.data())
            for section in elf.iter_sections():
                if isinstance(section, SymbolTableSection):
                    for sym in section.iter_symbols():
                        if sym.name and sym["st_info"]["type"] in ("STT_FUNC", "STT_OBJECT", "STT_NOTYPE"):
                            self.symbols.setdefault(sym.name, sym["st_value"])
        self.instructions = 0
        self._counting = False
        self.uc.hook_add(UC_HOOK_CODE, self._count)

    # ---------------------------------------------------------------- MMIO
    def _mmio_read(self, uc: Uc, off: int, size: int, data: object) -> int:
        return self.periph.read(off)

    def _mmio_write(self, uc: Uc, off: int, size: int, value: int, data: object) -> None:
        self.periph.write(off, value)

    def _scs_read(self, uc: Uc, off: int, size: int, data: object) -> int:
        return self.periph.nvic_iser0 if off == NVIC_ISER0 else 0

    def _scs_write(self, uc: Uc, off: int, size: int, value: int, data: object) -> None:
        if off == NVIC_ISER0:
            self.periph.nvic_iser0 |= value

    def _count(self, uc: Uc, address: int, size: int, data: object) -> None:
        if self._counting:
            self.instructions += 1

    # ---------------------------------------------------------------- memory helpers
    def addr(self, name: str) -> int:
        return self.symbols[name] & ~1

    def read(self, name_or_addr: str | int, size: int) -> bytes:
        address = self.addr(name_or_addr) if isinstance(name_or_addr, str) else name_or_addr
        return bytes(self.uc.mem_read(address, size))

    def write(self, name_or_addr: str | int, data: bytes) -> None:
        address = self.addr(name_or_addr) if isinstance(name_or_addr, str) else name_or_addr
        self.uc.mem_write(address, data)

    def u32(self, name: str) -> int:
        return int(struct.unpack("<I", self.read(name, 4))[0])

    def set_u32(self, name: str, value: int) -> None:
        self.write(name, struct.pack("<I", value & 0xFFFFFFFF))

    # ---------------------------------------------------------------- execution
    def _run(self, start: int, until: int, limit: int) -> int:
        self.instructions = 0
        self._counting = True
        try:
            self.uc.emu_start(start | 1, until & ~1, count=limit)
        except UcError as exc:
            pc = self.uc.reg_read(UC_ARM_REG_PC)
            raise FirmwareFault(f"fault at pc={pc:#010x}: {exc}") from exc
        finally:
            self._counting = False
        pc = self.uc.reg_read(UC_ARM_REG_PC)
        if pc & ~1 != until & ~1:
            raise FirmwareFault(f"did not reach {until:#010x} within {limit} instructions (pc={pc:#010x})")
        return self.instructions

    def call(self, routine: str, *args: int, limit: int = 2_000_000) -> int:
        """Call a routine as an AAPCS function; return r0."""
        for reg, value in zip(ARG_REGS, args, strict=False):
            self.uc.reg_write(reg, value & 0xFFFFFFFF)
        self.uc.reg_write(UC_ARM_REG_LR, SENTINEL | 1)
        if self.uc.reg_read(UC_ARM_REG_SP) == 0:
            self.uc.reg_write(UC_ARM_REG_SP, self.initial_sp)
        self._run(self.symbols[routine], SENTINEL, limit)
        return int(self.uc.reg_read(UC_ARM_REG_R0))

    def call_with_canaries(self, routine: str, *args: int) -> tuple[int, dict[int, int], int, int]:
        """Call with r4-r11 seeded; return (r0, {reg: value after}, sp before, sp after)."""
        canaries = {reg: 0xC0DE0000 + i for i, reg in enumerate(CALLEE_SAVED)}
        for reg, value in canaries.items():
            self.uc.reg_write(reg, value)
        sp_before = self.initial_sp - 0x100
        self.uc.reg_write(UC_ARM_REG_SP, sp_before)
        r0 = self.call(routine, *args)
        after = {reg: int(self.uc.reg_read(reg)) for reg in CALLEE_SAVED}
        diffs = {reg: after[reg] for reg in CALLEE_SAVED if after[reg] != canaries[reg]}
        return r0, diffs, sp_before, int(self.uc.reg_read(UC_ARM_REG_SP))

    @property
    def initial_sp(self) -> int:
        return int(struct.unpack("<I", self.read(FLASH, 4))[0])

    def reset(self, limit: int = 3_000_000) -> int:
        """Run Reset_Handler until it enters Main_Loop. Returns instructions executed."""
        self.uc.reg_write(UC_ARM_REG_SP, self.initial_sp)
        reset_vector = struct.unpack("<I", self.read(FLASH + 4, 4))[0]
        return self._run(reset_vector, self.addr("Main_Loop"), limit)

    # ---------------------------------------------------------------- protocol helpers
    def nfc_receive(self, frame: bytes, *, length: int | None = None) -> None:
        """Present one frame on the NFC FIFO and run the RX interrupt handler."""
        declared = len(frame) if length is None else length
        self.periph.rx.extend([declared & 0xFF, *frame])
        self.periph.intstat |= 1
        self.call("NFC_IRQHandler")

    def service(self) -> bytes:
        """Run one main-loop service step; return the transmitted frame (without its length byte)."""
        self.periph.tx.clear()
        self.call("Main_Service_Once")
        if not self.periph.tx:
            return b""
        length, body = self.periph.tx[0], bytes(self.periph.tx[1:])
        assert length == len(body), f"length byte {length} does not match {len(body)} bytes sent"
        return body

    def apdu(self, frame: bytes) -> bytes:
        self.nfc_receive(frame)
        return self.service()


def donate_frame(amount: int, signature: bytes = bytes(64)) -> bytes:
    return bytes([0x80, 0x30]) + struct.pack("<I", amount) + signature


GETREC = bytes([0x80, 0x40])


def status(response: bytes) -> int:
    return (response[-2] << 8) | response[-1]


def ndef_text(response: bytes) -> str:
    """Decode the NDEF Text record in a GET_RECOG response (strict)."""
    body = response[:-2]
    assert body[0] == 0xD1 and body[1] == 0x01 and body[3] == 0x54, body.hex()
    payload = body[4:]
    assert body[2] == len(payload), f"NDEF payload length {body[2]} != {len(payload)}"
    assert payload[0] == 0x02 and payload[1:3] == b"en", payload.hex()
    return payload[3:].decode("utf-8")
