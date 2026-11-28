@P1 @uitap @uitap_sample_app @shared_page
Feature: Sample App challenge
  As someone practising UI test automation
  I want to log in and out of the Sample App form
  So that I can check my test finds inputs whose IDs change on every page load

  # Expected page texts live in config.json -> uitap.sample_app.texts
  # Login rule on the page: any non-empty user name and the password "pwd"
  # @shared_page: all scenarios run in one browser page. The page is opened from Home once;
  # later scenarios reuse it and only log out first, without reloading.
  Background:
    Given the application is available
    And the Sample App page is open with the user logged out
    Then I should be on the "Sample App" page

  @uitap_smoke @C15
  Scenario: Sample App page shows the login form with the user logged out
    Then the Sample App page should show the expected texts
    And the login status should be "User logged out."
    And the login button should be "Log In"
    And the user name and password fields should be empty

  @uitap_smoke @C16
  Scenario: User logs in with a non-empty user name and the password "pwd"
    When I log in with user name "Kathmandu" and password "pwd"
    Then the login status should be "Welcome, Kathmandu!"
    And the login button should be "Log Out"

  @uitap_smoke @uitap_sample_app_logout @C17
  Scenario: User logs out after logging in
    When I log in with user name "Kathmandu" and password "pwd"
    And I click the login button
    Then the login status should be "User logged out."
    And the login button should be "Log In"
    And the user name and password fields should be empty

  @uitap_smoke @uitap_sample_app_invalid_login
  Scenario Outline: Login is rejected with invalid credentials
    When I log in with user name "<user name>" and password "<password>"
    Then the login status should be "Invalid username/password"
    And the login button should be "Log In"
    And the user name and password fields should be empty

    @C18
    Examples: wrong password
      | case             | user name | password |
      | wrong password   | Kathmandu | wrong    |

    @C19
    Examples: password with the wrong case
      | case             | user name | password |
      | password case    | Kathmandu | PWD      |

    @C20
    Examples: empty password
      | case             | user name | password |
      | empty password   | Kathmandu |          |

    @C21
    Examples: empty user name
      | case             | user name | password |
      | empty user name  |           | pwd      |

    @C22
    Examples: user name and password both empty
      | case             | user name | password |
      | both empty       |           |          |
