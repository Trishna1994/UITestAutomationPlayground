@P1 @uitap @uitap_file_upload
Feature: File Upload challenge
  As someone practising UI test automation
  I want to attach a file with the "Browse files" button
  So that I can check my test handles an upload widget inside an iframe

  # Expected page texts and the sample file path live in config.json -> uitap.file_upload
  # The file chooser is handled by Playwright, so no OS file dialog opens.
  @uitap_smoke
  Scenario: User uploads a PDF file using the Browse files button
    Given the application is available
    When I open the "Home" page
    And I click on the "File Upload" challenge
    Then I should be on the "File Upload" page
    And the File Upload page should show the expected texts
    And the upload box should be shown in the Playground
    When I click the upload box and select the sample PDF file
    Then the sample PDF file should be uploaded
