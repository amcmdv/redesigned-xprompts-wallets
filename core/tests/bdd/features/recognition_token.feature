# Research Demonstrator : Anthony Maregesi Chamba Muganda · MIT licence (see LICENSE) · Not a production wallet.
@FEAT-02
Feature: Recognition token
  GET_RECOG returns an NDEF Text record "Thanks: #<id>" for the last
  donation, once.

  @REQ-F02
  Scenario: The token names the donation
    Given a freshly reset device
    And 12 donations have been accepted
    When GET_RECOG is sent
    Then the response status is 9000
    And the token text is "Thanks: #12"

  @REQ-F02
  Scenario: The token is issued once
    Given a freshly reset device
    And 1 donations have been accepted
    When GET_RECOG is sent
    And GET_RECOG is sent
    Then the response status is 6985

  @REQ-F02 @REQ-F05
  Scenario: No donation, no token
    Given a freshly reset device
    When GET_RECOG is sent
    Then the response status is 6985

  @REQ-F02
  Scenario Outline: Ids print most significant digit first with an exact NDEF length
    Given a freshly reset device
    And the committed donation id is <id>
    And a recognition token is marked ready
    When GET_RECOG is sent
    Then the token text is "Thanks: #<id>"

    Examples:
      | id         |
      | 9          |
      | 10         |
      | 4294967295 |
