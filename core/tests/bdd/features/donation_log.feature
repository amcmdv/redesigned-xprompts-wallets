# Research Demonstrator : Anthony Maregesi Chamba Muganda · MIT licence (see LICENSE) · Not a production wallet.
@FEAT-03
Feature: Donation log
  Records are written only to erased slots, verified after writing, and the
  id survives a restart because it is recovered from the log.

  @REQ-F04
  Scenario: The id continues after a restart
    Given a freshly reset device
    And 3 donations have been accepted
    When the device restarts keeping its log
    Then the donation counter is 3
    And after one more donation the token text is "Thanks: #4"

  @REQ-R02
  Scenario: A slot that is not erased is never overwritten
    Given a freshly reset device
    And log slot 1 is not erased
    When a donation of 500 is sent with the demonstrator signature
    Then the response status is 6A84
    And the donation counter is 0

  @REQ-R02
  Scenario: A corrupt record is ignored on recovery
    Given a freshly reset device
    And 2 donations have been accepted
    And one bit of log slot 2 is flipped
    When the device restarts keeping its log
    Then the donation counter is 1

  @REQ-R02
  Scenario: The log refuses donations when full instead of wrapping
    Given a freshly reset device
    And the committed donation id is 1024
    And every log slot is occupied
    When a donation of 1 is sent with the demonstrator signature
    Then the response status is 6A84
