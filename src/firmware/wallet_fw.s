@ =============================================================================
@ wallet_fw.s - Crypto Charity Wallet, recognition firmware (research demonstrator)
@
@ Target    : ARM Cortex-M4, Thumb-2, GNU as (.syntax unified). '@' starts a comment.
@ Brief     : core/requirements/BRIEF.md     Protocol : core/design/APDU_PROTOCOL.md
@ Limitations: docs/KNOWN_LIMITATIONS.md (this is a research demonstrator, not a wallet)
@
@ Build profiles (ADR-0002). There is exactly one buildable profile today:
@   arm-none-eabi-as -mcpu=cortex-m4 -mthumb --defsym WALLET_DEMO=1 wallet_fw.s
@ Without WALLET_DEMO the assembler stops with .error: signature verification and
@ secure boot are stubs, so a production image must not be producible (fail closed).
@
@ Calling convention: AAPCS. r0-r3, r12 are scratch; r4-r11 are preserved by every
@ routine; the stack stays 8-byte aligned at every call. Enforced by
@ core/tests/unit/test_aapcs.py for every routine listed there.
@
@ Hardware model: MMIO addresses and peripheral behaviour are ILLUSTRATIVE (a
@ generic Cortex-M4 part). The flash log is a RAM mirror with NOR semantics
@ (programming can only clear bits). See core/architecture/ARCHITECTURE.md.
@ =============================================================================

    .syntax unified
    .cpu cortex-m4
    .thumb

    .ifndef WALLET_DEMO
    .error "production build refused: ECDSA and secure boot are stubs (ADR-0002); assemble with --defsym WALLET_DEMO=1 for the demonstrator"
    .else
    .if WALLET_DEMO - 1
    .error "production build refused: WALLET_DEMO must be exactly 1 (ADR-0002)"
    .endif
    .endif

@ ------------------------------------------------------------- MMIO (illustrative)
    .equ TRNG_BASE,        0x40025000
    .equ TRNG_CTRL,        TRNG_BASE + 0x00     @ bit0 enable
    .equ TRNG_STAT,        TRNG_BASE + 0x04     @ bit0 data ready
    .equ TRNG_DATA,        TRNG_BASE + 0x08

    .equ NFC_BASE,         0x40026000
    .equ NFC_CTRL,         NFC_BASE + 0x00      @ bit0 enable
    .equ NFC_STAT,         NFC_BASE + 0x04
    .equ NFC_RXFIFO,       NFC_BASE + 0x08      @ read pops one byte; first byte of a frame is its length
    .equ NFC_TXFIFO,       NFC_BASE + 0x0C      @ write pushes one byte; length byte first
    .equ NFC_INTEN,        NFC_BASE + 0x10      @ bit0 RX frame interrupt enable
    .equ NFC_INTSTAT,      NFC_BASE + 0x14      @ bit0 RX frame ready; write 1 to clear
    .equ NFC_INT_RX,       0x1

    .equ GPIO_LED_BASE,    0x40020000
    .equ GPIO_LED_OUT,     GPIO_LED_BASE + 0x0C

    .equ NVIC_ISER0,       0xE000E100           @ architectural (ARMv7-M)
    .equ NFC_IRQn,         0                    @ illustrative interrupt numbers
    .equ TRNG_IRQn,        1

@ ------------------------------------------------------------- donation log
    .equ FLASH_LOG_BASE,   0x08040000           @ real part: reserved region outside the image (see linker script)
    .equ FLASH_SIZE,       0x00004000           @ 16 KiB
    .equ FLASH_PAGE,       0x00000400           @ 1 KiB erase unit (real part)
    .equ LOG_SLOT_SIZE,    16                   @ [seq u32 | amount u32 | crc32 u32 | reserved, left erased]
    .equ LOG_SLOTS,        FLASH_SIZE / LOG_SLOT_SIZE   @ 1024; power of two, slots never straddle a page

@ ------------------------------------------------------------- protocol (core/design/APDU_PROTOCOL.md)
    .equ APDU_CLA,         0x80
    .equ APDU_INS_DONATE,  0x30
    .equ APDU_INS_GETREC,  0x40
    .equ RX_MAX,           240                  @ largest accepted frame
    .equ BUF_SIZE,         256
    .equ DONATE_LEN,       2 + 4 + 64           @ CLA INS | amount (u32 LE) | signature (64)
    .equ THANKS_LEN,       9                    @ "Thanks: #"
    .equ NDEF_FIXED,       7                    @ header, type len, payload len, 'T', status, 'e', 'n'

    .equ SW_OK,                     0x9000
    .equ SW_WRONG_LENGTH,           0x6700
    .equ SW_SECURITY_NOT_SATISFIED, 0x6982
    .equ SW_CONDITIONS_NOT_SATISFIED, 0x6985
    .equ SW_WRONG_DATA,             0x6A80
    .equ SW_NOT_ENOUGH_MEMORY,      0x6A84
    .equ SW_INS_NOT_SUPPORTED,      0x6D00
    .equ SW_CLA_NOT_SUPPORTED,      0x6E00

    .equ TRNG_RCT_CUTOFF,  4                    @ demo value; derive from SP 800-90B 4.4.1 for a real source
    .equ LED_DELAY,        0x4000

@ ============================================================= state (.bss)
    .section .bss
    .align 2
    .global _recog_ready, _seq_counter, _job_pending, _rx_len, _rx_dropped, _tx_len
    .global _trng_prev, _trng_repeat, _trng_fault, _rx_buf, _tx_buf, _rec_buf, _digits, _flash_mirror
_recog_ready:   .space 4            @ 1 after a successful DONATE, cleared by GET_RECOG
_seq_counter:   .space 4            @ last committed donation id; recovered from the log at boot
_job_pending:   .space 4            @ 1 = _rx_buf owned by the main loop; ISR refuses new frames
_rx_len:        .space 4
_rx_dropped:    .space 4            @ frames refused (busy, empty or oversize)
_tx_len:        .space 4
_trng_prev:     .space 4
_trng_repeat:   .space 4
_trng_fault:    .space 4            @ latched by the repetition count test
_rx_buf:        .space BUF_SIZE
_tx_buf:        .space BUF_SIZE
_rec_buf:       .space LOG_SLOT_SIZE
_digits:        .space 12
    .align 3
_flash_mirror:  .space FLASH_SIZE   @ SIMULATION of the flash log region

@ ============================================================= constants (.rodata)
    .section .rodata
    .align 2
    .global _thanks, _demo_marker
_thanks:        .ascii "Thanks: #"
    .align 2
_demo_marker:   .asciz "WALLET-DEMO-BUILD: SIGNATURE AND SECURE BOOT ARE STUBS - NOT FOR DEVICES"

@ ============================================================= vector table
    .section .isr_vector, "a", %progbits
    .align 2
    .global g_vectors
g_vectors:
    .word _estack                   @ 0  initial MSP (linker script)
    .word Reset_Handler             @ 1
    .word NMI_Handler               @ 2
    .word HardFault_Handler         @ 3
    .word Default_Handler           @ 4  MemManage
    .word Default_Handler           @ 5  BusFault
    .word Default_Handler           @ 6  UsageFault
    .word 0, 0, 0, 0                @ 7-10 reserved
    .word SVC_Handler               @ 11
    .word Default_Handler           @ 12 DebugMonitor
    .word 0                         @ 13 reserved
    .word PendSV_Handler            @ 14
    .word SysTick_Handler           @ 15
    .word NFC_IRQHandler            @ 16 IRQ0
    .word TRNG_IRQHandler           @ 17 IRQ1

@ ============================================================= exception handlers
    .text
    .global Default_Handler, NMI_Handler, HardFault_Handler, SVC_Handler, PendSV_Handler, SysTick_Handler

    .thumb_func
NMI_Handler:
    .thumb_func
HardFault_Handler:
    .thumb_func
Default_Handler:
    cpsid   i                       @ fail closed: halt with interrupts masked
    b       .

    .thumb_func
SVC_Handler:
    .thumb_func
PendSV_Handler:
    .thumb_func
SysTick_Handler:
    bx      lr                      @ unused

@ ============================================================= reset
    .global Reset_Handler
    .thumb_func
Reset_Handler:
    cpsid   i
    ldr     r0, =_sidata            @ copy .data (empty today; kept so future data is initialised)
    ldr     r1, =_sdata
    ldr     r2, =_edata
1:  cmp     r1, r2
    bhs     2f
    ldr     r3, [r0], #4
    str     r3, [r1], #4
    b       1b
2:  ldr     r0, =_sbss              @ zero .bss
    ldr     r1, =_ebss
    movs    r2, #0
3:  cmp     r0, r1
    bhs     4f
    str     r2, [r0], #4
    b       3b
4:  bl      SecureBoot_Verify       @ before any peripheral is touched
    cmp     r0, #1
    bne     Boot_Fail
    bl      Flash_Sim_Erase         @ SIMULATION: a real part keeps its log across resets
    bl      Log_Recover_Seq
    bl      TRNG_Init
    bl      NFC_Init
    bl      LED_Blink_Once
    cpsie   i
    b       Main_Loop

    .thumb_func
Boot_Fail:
    cpsid   i
1:  bl      LED_Blink_Once
    b       1b

@ ============================================================= main loop
@ The ISR only buffers a frame and sets _job_pending. All parsing, crypto and
@ flash work happens here, at thread level. The flag is tested with interrupts
@ masked; WFI still wakes on a pending interrupt, which then runs at CPSIE.
@ This closes the lost-wake-up window of a plain "wfi; check" loop.
    .global Main_Loop
    .thumb_func
Main_Loop:
    cpsid   i
    ldr     r0, =_job_pending
    ldr     r1, [r0]
    cbnz    r1, 1f
    wfi
    cpsie   i
    b       Main_Loop
1:  cpsie   i
    bl      Main_Service_Once
    b       Main_Loop

@ One unit of main-loop work: handle, reply, scrub, release the buffer.
    .global Main_Service_Once
    .thumb_func
Main_Service_Once:
    push    {r4, lr}
    ldr     r4, =_job_pending
    ldr     r0, [r4]
    cbz     r0, 9f
    bl      APDU_Handle
    bl      NFC_Transmit_Response
    bl      Buffers_Scrub           @ the signature never outlives its APDU
    dmb
    movs    r0, #0
    str     r0, [r4]                @ release _rx_buf to the ISR last
9:  pop     {r4, pc}

@ ============================================================= LED
    .global LED_Blink_Once
    .thumb_func
LED_Blink_Once:
    ldr     r0, =GPIO_LED_OUT
    movs    r1, #1
    str     r1, [r0]
    ldr     r2, =LED_DELAY
1:  subs    r2, r2, #1
    bne     1b
    movs    r1, #0
    str     r1, [r0]
    bx      lr

@ ============================================================= interrupts
    .global NFC_Init, TRNG_Init
    .thumb_func
NFC_Init:
    ldr     r0, =NFC_INTEN
    movs    r1, #NFC_INT_RX
    str     r1, [r0]
    ldr     r0, =NFC_CTRL
    movs    r1, #1
    str     r1, [r0]
    ldr     r0, =NVIC_ISER0         @ without this no peripheral interrupt is ever delivered
    movs    r1, #((1 << NFC_IRQn) | (1 << TRNG_IRQn))
    str     r1, [r0]
    bx      lr

    .thumb_func
TRNG_Init:
    ldr     r0, =TRNG_CTRL
    movs    r1, #1
    str     r1, [r0]
    bx      lr

@ TRNG ready: repetition count test (SP 800-90B 4.4.1 shape). A source that
@ repeats the same word TRNG_RCT_CUTOFF times is latched faulty and disabled.
@ No consumer of entropy exists yet (L-07).
    .global TRNG_IRQHandler
    .thumb_func
TRNG_IRQHandler:
    ldr     r0, =TRNG_STAT
    ldr     r1, [r0]
    tst     r1, #1
    beq     9f
    ldr     r0, =TRNG_DATA
    ldr     r1, [r0]
    ldr     r0, =_trng_prev
    ldr     r2, [r0]
    str     r1, [r0]                @ always track the newest sample
    ldr     r3, =_trng_repeat
    cmp     r1, r2
    bne     1f
    ldr     r12, [r3]
    adds    r12, r12, #1
    str     r12, [r3]
    cmp     r12, #TRNG_RCT_CUTOFF
    blo     9f
    ldr     r0, =_trng_fault
    movs    r1, #1
    str     r1, [r0]
    ldr     r0, =TRNG_CTRL
    movs    r1, #0
    str     r1, [r0]
    b       9f
1:  movs    r12, #0
    str     r12, [r3]
9:  bx      lr

@ NFC RX: acknowledge, then copy one frame into _rx_buf, or drain and drop it
@ when it is empty, oversize, or the main loop still owns the buffer.
    .global NFC_IRQHandler
    .thumb_func
NFC_IRQHandler:
    push    {r4-r6, lr}
    ldr     r0, =NFC_INTSTAT
    ldr     r1, [r0]
    tst     r1, #NFC_INT_RX
    beq     9f
    movs    r1, #NFC_INT_RX
    str     r1, [r0]                @ write-1-to-clear, or a level interrupt re-fires forever
    ldr     r4, =NFC_RXFIFO
    ldrb    r5, [r4]                @ frame length
    ldr     r0, =_job_pending
    ldr     r1, [r0]
    cbnz    r1, 7f                  @ busy: never overwrite a buffer being parsed
    cbz     r5, 7f
    cmp     r5, #RX_MAX
    bhi     7f
    ldr     r6, =_rx_buf
    movs    r2, #0
1:  cmp     r2, r5
    bhs     2f
    ldrb    r3, [r4]
    strb    r3, [r6, r2]
    adds    r2, r2, #1
    b       1b
2:  ldr     r0, =_rx_len
    str     r5, [r0]
    dmb                             @ buffer and length visible before the flag
    ldr     r0, =_job_pending
    movs    r1, #1
    str     r1, [r0]
    b       9f
7:  movs    r2, #0                  @ drain the frame so the FIFO stays in step
3:  cmp     r2, r5
    bhs     4f
    ldrb    r3, [r4]
    adds    r2, r2, #1
    b       3b
4:  ldr     r0, =_rx_dropped
    ldr     r1, [r0]
    adds    r1, r1, #1
    str     r1, [r0]
9:  pop     {r4-r6, pc}

    .global NFC_Transmit_Response
    .thumb_func
NFC_Transmit_Response:
    ldr     r0, =_tx_len
    ldr     r1, [r0]
    cbz     r1, 9f
    ldr     r2, =NFC_TXFIFO
    strb    r1, [r2]                @ length byte first
    ldr     r3, =_tx_buf
    adds    r1, r3, r1              @ end pointer
1:  cmp     r3, r1
    bhs     2f
    ldrb    r12, [r3], #1
    strb    r12, [r2]
    b       1b
2:  movs    r1, #0
    str     r1, [r0]
9:  bx      lr

    .pool

@ ============================================================= APDU layer
    .global APDU_Handle
    .thumb_func
APDU_Handle:
    push    {r4, lr}
    ldr     r0, =_tx_len
    movs    r1, #0
    str     r1, [r0]
    ldr     r0, =_rx_len
    ldr     r1, [r0]
    cmp     r1, #2
    blo     7f
    ldr     r4, =_rx_buf
    ldrb    r2, [r4]                @ CLA: header bytes are public; ordinary compares
    cmp     r2, #APDU_CLA
    bne     6f
    ldrb    r2, [r4, #1]            @ INS
    cmp     r2, #APDU_INS_DONATE
    bne     1f
    bl      APDU_Handle_DONATE
    b       9f
1:  cmp     r2, #APDU_INS_GETREC
    bne     5f
    bl      APDU_Handle_GETREC
    b       9f
5:  ldr     r0, =SW_INS_NOT_SUPPORTED
    b       8f
6:  ldr     r0, =SW_CLA_NOT_SUPPORTED
    b       8f
7:  ldr     r0, =SW_WRONG_LENGTH
8:  bl      Append_Status
9:  pop     {r4, pc}

@ DONATE: CLA INS | amount u32 LE | signature[64]. On success the record is
@ durable (written and read back) before the id is committed or acknowledged.
    .global APDU_Handle_DONATE
    .thumb_func
APDU_Handle_DONATE:
    push    {r4-r6, lr}
    ldr     r0, =_rx_len
    ldr     r0, [r0]
    cmp     r0, #DONATE_LEN
    bne     7f
    ldr     r4, =_rx_buf + 2        @ amount
    mov     r0, r4
    bl      Load_U32_LE
    cbz     r0, 4f                  @ a zero donation is refused
    mov     r0, r4                  @ message
    adds    r1, r4, #4              @ signature
    bl      Verify_Donation_Signature_Ct
    cbz     r0, 6f
    mov     r0, r4
    bl      Flash_Append_Record
    cbz     r0, 5f
    ldr     r0, =_recog_ready
    movs    r1, #1
    str     r1, [r0]
    ldr     r0, =SW_OK
    b       8f
4:  ldr     r0, =SW_WRONG_DATA
    b       8f
5:  ldr     r0, =SW_NOT_ENOUGH_MEMORY
    b       8f
6:  ldr     r0, =SW_SECURITY_NOT_SATISFIED
    b       8f
7:  ldr     r0, =SW_WRONG_LENGTH
8:  bl      Append_Status
    pop     {r4-r6, pc}

@ GET_RECOG: one-shot NDEF Text record "Thanks: #<id>" (most significant digit
@ first, payload length computed), then SW 9000.
    .global APDU_Handle_GETREC
    .thumb_func
APDU_Handle_GETREC:
    push    {r4-r8, lr}
    ldr     r0, =_rx_len
    ldr     r0, [r0]
    cmp     r0, #2
    bne     7f
    ldr     r0, =_recog_ready
    ldr     r0, [r0]
    cmp     r0, #0
    beq     6f
    ldr     r0, =_seq_counter
    ldr     r6, [r0]                @ value to print
    ldr     r5, =_digits
    movs    r7, #0                  @ digit count
1:  mov     r0, r6
    bl      udiv10                  @ r0 = quotient, r1 = remainder
    adds    r1, r1, #'0'
    strb    r1, [r5, r7]            @ least significant first, into scratch
    adds    r7, r7, #1
    mov     r6, r0
    cmp     r6, #0
    bne     1b
    ldr     r4, =_tx_buf
    movs    r0, #0xD1               @ MB | ME | SR | TNF well-known
    strb    r0, [r4, #0]
    movs    r0, #0x01               @ type length
    strb    r0, [r4, #1]
    adds    r0, r7, #(3 + THANKS_LEN)
    strb    r0, [r4, #2]            @ payload length = status + "en" + text
    movs    r0, #0x54               @ 'T'
    strb    r0, [r4, #3]
    movs    r0, #0x02               @ UTF-8, language code length 2
    strb    r0, [r4, #4]
    movs    r0, #'e'
    strb    r0, [r4, #5]
    movs    r0, #'n'
    strb    r0, [r4, #6]
    ldr     r1, =_thanks
    movs    r2, #0
2:  cmp     r2, #THANKS_LEN
    bhs     3f
    ldrb    r0, [r1, r2]
    adds    r3, r2, #NDEF_FIXED
    strb    r0, [r4, r3]
    adds    r2, r2, #1
    b       2b
3:  movs    r2, #(NDEF_FIXED + THANKS_LEN)
4:  subs    r7, r7, #1              @ copy digits most significant first
    blt     5f
    ldrb    r0, [r5, r7]
    strb    r0, [r4, r2]
    adds    r2, r2, #1
    b       4b
5:  ldr     r0, =_tx_len
    str     r2, [r0]
    ldr     r0, =_recog_ready
    movs    r1, #0
    str     r1, [r0]
    ldr     r0, =SW_OK
    b       8f
6:  ldr     r0, =SW_CONDITIONS_NOT_SATISFIED
    b       8f
7:  ldr     r0, =SW_WRONG_LENGTH
8:  bl      Append_Status
    pop     {r4-r8, pc}

@ r0 = status word; appended big-endian at _tx_buf[_tx_len], _tx_len += 2.
    .global Append_Status
    .thumb_func
Append_Status:
    ldr     r1, =_tx_len
    ldr     r2, [r1]
    ldr     r3, =_tx_buf
    add     r3, r3, r2
    lsr     r12, r0, #8
    strb    r12, [r3]
    strb    r0, [r3, #1]
    adds    r2, r2, #2
    str     r2, [r1]
    bx      lr

@ Zeroise the receive buffer (it held the signature) and its length.
    .global Buffers_Scrub
    .thumb_func
Buffers_Scrub:
    ldr     r0, =_rx_buf
    movs    r1, #0
    movs    r2, #(BUF_SIZE / 4)
1:  str     r1, [r0], #4
    subs    r2, r2, #1
    bne     1b
    ldr     r0, =_rx_len
    str     r1, [r0]
    bx      lr

    .pool

@ ============================================================= donation log
@ r0 = pointer to amount (u32 LE) -> r0 = 1 committed, 0 refused.
@ Order: pick slot for seq+1, require it erased, program, read back, then commit
@ the counter. A failed write leaves _seq_counter unchanged.
    .global Flash_Append_Record
    .thumb_func
Flash_Append_Record:
    push    {r4-r8, lr}
    bl      Load_U32_LE
    mov     r7, r0                  @ amount
    ldr     r0, =_seq_counter
    ldr     r5, [r0]
    adds    r5, r5, #1              @ candidate id, not yet committed
    beq     8f                      @ counter exhausted at 2^32 - 1: refuse rather than wrap
    ldr     r0, =(LOG_SLOTS - 1)
    and     r1, r5, r0
    lsls    r1, r1, #4              @ * LOG_SLOT_SIZE
    ldr     r6, =_flash_mirror
    add     r6, r6, r1
    mov     r0, r6
    movs    r1, #LOG_SLOT_SIZE
    bl      Mem_Is_Erased
    cbz     r0, 8f                  @ log full (no page erase yet: L-05) or corrupt
    ldr     r4, =_rec_buf
    str     r5, [r4, #0]
    str     r7, [r4, #4]
    mov     r0, r4
    movs    r1, #8
    bl      CRC32
    str     r0, [r4, #8]
    mvn     r0, #0
    str     r0, [r4, #12]           @ reserved word stays erased
    mov     r0, r6
    mov     r1, r4
    movs    r2, #LOG_SLOT_SIZE
    bl      Flash_Program
    mov     r0, r6                  @ verify after write
    mov     r1, r4
    movs    r2, #LOG_SLOT_SIZE
    bl      memcmp_ct
    cbnz    r0, 8f
    ldr     r0, =_seq_counter
    str     r5, [r0]                @ commit
    movs    r0, #1
    b       9f
8:  movs    r0, #0
9:  pop     {r4-r8, pc}

@ SIMULATION of NOR programming: r0 = dst, r1 = src, r2 = len. dst &= src.
    .global Flash_Program
    .thumb_func
Flash_Program:
    push    {r4, lr}
1:  cbz     r2, 2f
    ldrb    r3, [r0]
    ldrb    r4, [r1], #1
    ands    r3, r3, r4
    strb    r3, [r0], #1
    subs    r2, r2, #1
    b       1b
2:  pop     {r4, pc}

@ SIMULATION: erase the whole log mirror to 0xFF (a real part does not do this at boot).
    .global Flash_Sim_Erase
    .thumb_func
Flash_Sim_Erase:
    ldr     r0, =_flash_mirror
    mvn     r1, #0
    ldr     r2, =(FLASH_SIZE / 4)
1:  str     r1, [r0], #4
    subs    r2, r2, #1
    bne     1b
    bx      lr

@ Recover the last committed id: the highest seq among slots that are not erased,
@ whose CRC matches, and that sit in the slot their seq maps to. A torn or corrupt
@ record is ignored. CRC32 detects accidents, not tampering (L-04).
    .global Log_Recover_Seq
    .thumb_func
Log_Recover_Seq:
    push    {r4-r8, lr}
    ldr     r4, =_flash_mirror
    movs    r7, #0                  @ slot index
    movs    r6, #0                  @ highest valid seq
1:  ldr     r0, =LOG_SLOTS
    cmp     r7, r0
    bhs     3f
    mov     r0, r4
    movs    r1, #LOG_SLOT_SIZE
    bl      Mem_Is_Erased
    cbnz    r0, 2f
    mov     r0, r4
    movs    r1, #8
    bl      CRC32
    ldr     r1, [r4, #8]
    cmp     r0, r1
    bne     2f
    ldr     r0, [r4, #0]
    ldr     r1, =(LOG_SLOTS - 1)
    and     r1, r0, r1
    cmp     r1, r7
    bne     2f
    cmp     r0, r6
    it      hi
    movhi   r6, r0
2:  adds    r4, r4, #LOG_SLOT_SIZE
    adds    r7, r7, #1
    b       1b
3:  ldr     r0, =_seq_counter
    str     r6, [r0]
    pop     {r4-r8, pc}

    .pool

@ ============================================================= primitives
@ CRC-32 (IEEE 802.3, reflected, poly 0xEDB88320): r0 = ptr, r1 = len -> r0.
    .global CRC32
    .thumb_func
CRC32:
    mvn     r2, #0
    ldr     r12, =0xEDB88320
1:  cbz     r1, 4f
    ldrb    r3, [r0], #1
    eors    r2, r2, r3
    movs    r3, #8
2:  lsrs    r2, r2, #1              @ carry = bit shifted out
    it      cs
    eorcs   r2, r2, r12
    subs    r3, r3, #1
    bne     2b
    subs    r1, r1, #1
    b       1b
4:  mvns    r0, r2
    bx      lr

@ Constant-time compare: r0 = a, r1 = b, r2 = len -> r0 = 0 if equal.
@ Running time depends on len only, never on the data.
    .global memcmp_ct
    .thumb_func
memcmp_ct:
    push    {r4, lr}
    movs    r3, #0
1:  cbz     r2, 2f
    ldrb    r12, [r0], #1
    ldrb    r4, [r1], #1
    eor     r12, r12, r4
    orr     r3, r3, r12
    subs    r2, r2, #1
    b       1b
2:  mov     r0, r3
    pop     {r4, pc}

@ r0 = ptr, r1 = len -> r0 = 1 if every byte is 0xFF. Data-independent time.
    .global Mem_Is_Erased
    .thumb_func
Mem_Is_Erased:
    movs    r2, #0xFF
1:  cbz     r1, 2f
    ldrb    r3, [r0], #1
    ands    r2, r2, r3
    subs    r1, r1, #1
    b       1b
2:  cmp     r2, #0xFF
    ite     eq
    moveq   r0, #1
    movne   r0, #0
    bx      lr

@ r0 = ptr -> r0 = little-endian u32 (byte loads: no alignment assumption).
    .global Load_U32_LE
    .thumb_func
Load_U32_LE:
    ldrb    r1, [r0, #0]
    ldrb    r2, [r0, #1]
    orr     r1, r1, r2, lsl #8
    ldrb    r2, [r0, #2]
    orr     r1, r1, r2, lsl #16
    ldrb    r2, [r0, #3]
    orr     r0, r1, r2, lsl #24
    bx      lr

@ r0 = n -> r0 = n / 10, r1 = n % 10. Hardware UDIV; touches r0-r2 only.
    .global udiv10
    .thumb_func
udiv10:
    movs    r2, #10
    udiv    r1, r0, r2
    mls     r2, r1, r2, r0
    mov     r0, r1
    mov     r1, r2
    bx      lr

@ ============================================================= DEMO STUBS (ADR-0002)
@ Assembled only with WALLET_DEMO. Neither is a security control.

@ r0 = message (amount), r1 = signature[64] -> r0 = 1 accept, 0 reject.
@ DEMO: accepts exactly the all-zero signature and ignores the message, so any
@ party can forge a donation (L-01). Time depends on nothing secret; the
@ result is formed without a branch (CLZ). Replace with ECDSA P-256 (ADR-0003).
    .global Verify_Donation_Signature_Ct
    .thumb_func
Verify_Donation_Signature_Ct:
    movs    r2, #64
    movs    r3, #0
1:  ldrb    r12, [r1], #1
    orr     r3, r3, r12
    subs    r2, r2, #1
    bne     1b
    clz     r0, r3                  @ 32 only when r3 == 0
    lsrs    r0, r0, #5
    bx      lr

@ DEMO BYPASS: no image hash is computed or compared; returns 1. A real secure
@ boot belongs in an immutable boot stage that verifies this image's signature
@ before jumping to it (L-03), not in the image verifying itself.
    .global SecureBoot_Verify
    .thumb_func
SecureBoot_Verify:
    movs    r0, #1
    bx      lr

    .pool
    .end
