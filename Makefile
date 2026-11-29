# Build and verification entry points. Requires GNU make and arm-none-eabi binutils
# (Ubuntu: apt-get install binutils-arm-none-eabi). Tests need Python 3.11+ and requirements/dev.lock.

CROSS   ?= arm-none-eabi-
AS      := $(CROSS)as
LD      := $(CROSS)ld
OBJCOPY := $(CROSS)objcopy
OBJDUMP := $(CROSS)objdump
SIZE    := $(CROSS)size

SRC     := src/firmware/wallet_fw.s
LDS     := src/firmware/wallet_fw.ld
OUT     := build
ASFLAGS := -mcpu=cortex-m4 -mthumb --fatal-warnings
NAME    := wallet_fw_demo

.PHONY: all firmware production-refused test gates clean

all: firmware

firmware: $(OUT)/$(NAME).elf $(OUT)/$(NAME).hex $(OUT)/$(NAME).lst
	$(SIZE) $(OUT)/$(NAME).elf

$(OUT)/$(NAME).o: $(SRC) | $(OUT)
	$(AS) $(ASFLAGS) --defsym WALLET_DEMO=1 $< -o $@

$(OUT)/$(NAME).elf: $(OUT)/$(NAME).o $(LDS)
	$(LD) -T $(LDS) -Map=$(OUT)/$(NAME).map --fatal-warnings $< -o $@

$(OUT)/$(NAME).hex: $(OUT)/$(NAME).elf
	$(OBJCOPY) -O ihex $< $@

$(OUT)/$(NAME).lst: $(OUT)/$(NAME).elf
	$(OBJDUMP) -d -S $< > $@

# Fail-closed check (REQ-S01): assembling without WALLET_DEMO must fail.
production-refused: | $(OUT)
	@if $(AS) $(ASFLAGS) $(SRC) -o $(OUT)/production.o 2>$(OUT)/production.err; then \
	  echo "production build was NOT refused"; exit 1; \
	else grep -q "production build refused" $(OUT)/production.err && echo "production build refused: OK"; fi

test: firmware
	pytest

gates: firmware production-refused test
	python tools/check_traceability.py
	python tools/apply_marking.py --check

$(OUT):
	mkdir -p $(OUT)

clean:
	rm -rf $(OUT)
