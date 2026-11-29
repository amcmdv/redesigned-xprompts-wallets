# Research Demonstrator : Anthony Maregesi Chamba Muganda · MIT licence (see LICENSE) · Not a production wallet.
@FEAT-06
Feature: Entropy source health

  @REQ-R03
  Scenario: A stuck entropy source is latched faulty and disabled
    Given a freshly reset device
    When the entropy source delivers the same word 5 times
    Then the entropy fault is latched
    And the entropy source is disabled

  @REQ-R03
  Scenario: A varying source is not flagged
    Given a freshly reset device
    When the entropy source delivers 50 different words
    Then the entropy fault is not latched
