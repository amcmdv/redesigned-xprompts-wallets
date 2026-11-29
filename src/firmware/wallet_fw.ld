/*
 * wallet_fw.ld - linker script for the demonstrator (generic Cortex-M4, illustrative map).
 *
 * FLASH 0x08000000, 256 KiB: vector table first, then code and constants.
 * 0x08040000 onwards is reserved for the donation log on a real part (FLASH_LOG_BASE
 * in wallet_fw.s); the image must never reach it, which the FLASH length enforces.
 * RAM 0x20000000, 64 KiB: .data, .bss (including the simulated log mirror), stack.
 */
ENTRY(Reset_Handler)

MEMORY
{
  FLASH (rx)  : ORIGIN = 0x08000000, LENGTH = 256K
  RAM   (rwx) : ORIGIN = 0x20000000, LENGTH = 64K
}

_estack     = ORIGIN(RAM) + LENGTH(RAM);
_stack_size = 0x800;   /* 2 KiB reserved; the link fails if .bss leaves less */

SECTIONS
{
  .isr_vector : ALIGN(4)
  {
    KEEP(*(.isr_vector))
  } > FLASH

  .text : ALIGN(4)
  {
    *(.text*)
    *(.rodata*)
    . = ALIGN(4);
  } > FLASH

  _sidata = LOADADDR(.data);
  .data : ALIGN(4)
  {
    _sdata = .;
    *(.data*)
    . = ALIGN(4);
    _edata = .;
  } > RAM AT > FLASH

  .bss (NOLOAD) : ALIGN(4)
  {
    _sbss = .;
    *(.bss*)
    *(COMMON)
    . = ALIGN(4);
    _ebss = .;
  } > RAM

  .stack_reserve (NOLOAD) : ALIGN(8)
  {
    . = . + _stack_size;
  } > RAM
}
