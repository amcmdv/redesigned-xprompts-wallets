# Research Demonstrator : Anthony Maregesi Chamba Muganda · MIT licence (see LICENSE) · Not a production wallet.
@FEAT-01
Feature: Donation intake
  A DONATE APDU carrying an amount and a signature is verified, made durable
  in the donation log, and acknowledged with a recognition token made ready.

  @REQ-F01 @REQ-F03
  Scenario: A valid donation is logged and acknowledged
    Given a freshly reset device
    When a donation of 500 is sent with the demonstrator signature
    Then the response status is 9000
    And the donation counter is 1
    And a recognition token is ready
    And log slot 1 holds donation 1 of amount 500 with a valid checksum

  @REQ-F05
  Scenario Outline: A malformed DONATE is refused without changing state
    Given a freshly reset device
    When the frame "<frame>" is sent
    Then the response status is <status>
    And the donation counter is 0
    And no recognition token is ready

    Examples:
      | frame                     | status |
      | 8030                      | 6700   |
      | 803000000000              | 6700   |
      | 8130                      | 6E00   |
      | 8099                      | 6D00   |
      | 80                        | 6700   |

  @REQ-F05
  Scenario: A zero amount is refused
    Given a freshly reset device
    When a donation of 0 is sent with the demonstrator signature
    Then the response status is 6A80
    And the donation counter is 0

  @REQ-S04
  Scenario: The signature does not outlive its APDU
    Given a freshly reset device
    When a donation of 7 is sent with the demonstrator signature
    Then the receive buffer is all zeroes

  @REQ-S06 @wip @xfail
  Scenario: A forged signature is refused
    Given a freshly reset device
    When a donation of 500 is sent with the demonstrator signature
    Then the response status is 6982

  @REQ-S05 @wip @xfail
  Scenario: A replayed donation is refused
    Given a freshly reset device
    When a donation of 500 is sent with the demonstrator signature
    And the same donation frame is sent again
    Then the response status is 6982
    And the donation counter is 1

  @REQ-S03
  Scenario: Signature checking time does not depend on the signature
    Given a freshly reset device
    Then checking an all-zero and a random signature executes the same number of instructions
