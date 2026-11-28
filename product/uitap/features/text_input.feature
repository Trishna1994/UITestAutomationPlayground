@P1 @uitap @uitap_text_input
Feature: Text Input challenge
  As someone practising UI test automation
  I want to type a new button name with the keyboard
  So that I can check the button's name changes to what I typed

  # Expected page texts and the place names to type live in config.json -> uitap.text_input
  @uitap_smoke @C14
  Scenario: Button name changes to the text typed into the input box
    Given the application is available
    When I open the "Home" page
    And I click on the "Text Input" challenge
    Then I should be on the "Text Input" page
    And the Text Input page should show the expected texts
    When I click on the button name input box
    And I type a random place name
    And I click the "Button That Should Change it's Name Based on Input Value" button
    Then the button name should change to the typed name