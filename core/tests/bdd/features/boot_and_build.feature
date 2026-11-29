# Research Demonstrator : Anthony Maregesi Chamba Muganda · MIT licence (see LICENSE) · Not a production wallet.
@FEAT-05
Feature: Boot and build profiles
  Only the demonstrator profile can be built; it boots to an armed main loop.

  @REQ-S01
  Scenario: A production image cannot be built
    When the firmware is assembled without the demonstrator flag
    Then assembly fails with "production build refused"

  @REQ-S01
  Scenario: The demonstrator image says what it is
    When the firmware is assembled with the demonstrator flag
    Then the image contains "WALLET-DEMO-BUILD"

  @REQ-R04
  Scenario: Reset arms the interrupts it needs
    Given a freshly reset device
    Then NVIC interrupts 0 and 1 are enabled
    And the NFC receive interrupt is enabled

  @REQ-E02
  Scenario: The documented build works with stock binutils
    When the firmware is assembled with the demonstrator flag
    Then the vector table is at the start of flash with Thumb entry points

  @REQ-E01
  Scenario: Routines respect the calling convention
    Given a freshly reset device
    When CRC32 is called with callee-saved registers marked
    Then the callee-saved registers are unchanged
