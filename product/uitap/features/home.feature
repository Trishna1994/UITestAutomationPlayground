@P1 @uitap @uitap_home
Feature: Home page
  As someone practising UI test automation
  I want the home page to show the site details and the list of challenges
  So that I know I am on the UI Test Automation Playground and can pick a challenge

  Background:
    Given the application is available
    When I open the "Home" page

  @uitap_smoke @C12
  Scenario: Home page displays title, Aristotle quote and site purpose text
    Then I should be on the "Home" page
    And the browser tab title should be "UI Test Automation Playground"
    And the main heading should be "UI Test Automation Playground"
    And the quote should be "Quality is not an act, it is a habit."
    And the quote author should be "Aristotle"
    And the site purpose text should be "The purpose of this website is to provide a platform for sharpening UI test automation skills. Use it to practice with your test automation tool. Use it to learn test automation techniques."

  # Expected challenges live in config.json -> uitap.home.challenges
  @uitap_smoke @uitap_challenges @C13
  Scenario: Home page lists the expected challenges with their descriptions
    Then the "Dynamic ID" challenge should be listed
    And the challenge list should match the expected challenges

  # Expected path for each challenge lives in config.json -> uitap.home.challenges[].path
  @uitap_challenges @C13
  Scenario: Each challenge link opens the page that matches its title
    Then each challenge link should open the page for that challenge
