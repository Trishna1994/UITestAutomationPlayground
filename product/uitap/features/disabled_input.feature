@P1 @uitap @uitap_disabled_input
Feature: Disabled Input challenge
  As someone practising UI test automation
  I want to enter text into an edit field as soon as it becomes enabled
  So that I can check my test waits for an element instead of using a fixed delay

  # Expected page texts and the place names to type live in config.json -> uitap.disabled_input
  # The button disables the edit field and enables it again after 5 seconds.
  @uitap_smoke @C32
  Scenario: User enters text as soon as the edit field becomes enabled
    Given the application is available
    When I open the "Home" page
    And I click on the "Disabled Input" challenge
    Then I should be on the "Disabled Input" page
    And the Disabled Input page should show the expected texts
    And the edit field should be enabled
    When I click the enable edit field button
    Then the edit field should be disabled
    And the status should be "Input Disabled..."
    When I wait for the edit field to become enabled
    Then the status should be "Input Enabled..."
    When I enter a random place name into the edit field
    Then the edit field and status should show the entered text
