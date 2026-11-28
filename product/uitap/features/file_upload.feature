@P1 @uitap @uitap_file_upload
Feature: File Upload challenge
  As someone practising UI test automation
  I want to attach files with the "Browse files" button
  So that I can check my test handles an upload widget inside an iframe

  # Expected page texts and the sample file paths live in config.json -> uitap.file_upload
  # The file chooser is handled by Playwright, so no OS file dialog opens.
  Background:
    Given the application is available
    When I open the "Home" page
    And I click on the "File Upload" challenge
    Then I should be on the "File Upload" page

  @uitap_smoke @C23
  Scenario: User uploads a PDF file using the Browse files button
    Then the File Upload page should show the expected texts
    And the upload box should be shown in the Playground
    When I click the upload box and select the sample PDF file
    Then the sample PDF file should be uploaded

  # The other supported types listed in the upload box: .DOCX, .PPTX, .TXT, .XLSX
  @uitap_file_upload_other_types
  Scenario Outline: User uploads a <file type> file using the Browse files button
    Then the upload box should be shown in the Playground
    When I click the upload box and select the sample <file type> file
    Then the sample <file type> file should be uploaded

    @C24
    Examples: DOCX
      | file type |
      | DOCX      |

    @C25
    Examples: PPTX
      | file type |
      | PPTX      |

    @C26
    Examples: TXT
      | file type |
      | TXT       |

    @C27
    Examples: XLSX
      | file type |
      | XLSX      |

  # Expected to FAIL today: the site lists any file it is given, whatever its type.
  # The test is marked xfail (strict) in tests/test_file_upload.py; remove it once the site rejects these.
  @uitap_file_upload_unsupported
  Scenario Outline: Upload of an unsupported <file type> file is rejected
    Then the upload box should be shown in the Playground
    When I click the upload box and select the unsupported <file type> file
    Then the <file type> file should be rejected

    @C28
    Examples: PNG
      | file type |
      | PNG       |

    @C29
    Examples: JPG
      | file type |
      | JPG       |

    @C30
    Examples: CSV
      | file type |
      | CSV       |
