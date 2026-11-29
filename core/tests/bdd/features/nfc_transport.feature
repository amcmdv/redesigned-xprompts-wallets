# Research Demonstrator : Anthony Maregesi Chamba Muganda · MIT licence (see LICENSE) · Not a production wallet.
@FEAT-04
Feature: NFC transport and main loop
  The interrupt handler only buffers frames; the main loop handles them.

  @REQ-R01
  Scenario: A frame that arrives while the buffer is busy is dropped
    Given a freshly reset device
    And a donation frame has been received but not yet handled
    When a GET_RECOG frame arrives
    Then 1 frame has been dropped
    And handling the pending frame gives status 9000

  @REQ-S02
  Scenario Outline: Frames of unacceptable length are drained and dropped
    Given a freshly reset device
    When a frame declaring length <length> arrives
    Then 1 frame has been dropped
    And no job is pending
    And the receive FIFO is empty

    Examples:
      | length |
      | 0      |
      | 241    |
      | 255    |

  @REQ-F05
  Scenario: Every handled APDU gets exactly one reply
    Given a freshly reset device
    When the frame "80" is sent
    Then exactly one reply frame was transmitted
