"""UITAP (UI Test Automation Playground) fixtures.

Step modules in product/uitap/steps/ are loaded automatically by the root conftest.py.
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Page

from product.uitap.pages.disabled_input_page import DisabledInputPage
from product.uitap.pages.file_upload_page import FileUploadPage
from product.uitap.pages.home_page import HomePage
from product.uitap.pages.sample_app_page import SampleAppPage
from product.uitap.pages.text_input_page import TextInputPage
from utilities.config_loader import get_base_url, get_config

PRODUCT = "uitap"


@pytest.fixture
def product_name() -> str:
    return PRODUCT


@pytest.fixture(scope="session")
def base_url() -> str:
    return get_base_url(PRODUCT)


@pytest.fixture
def uitap_config() -> dict:
    return get_config(PRODUCT)


@pytest.fixture
def home_page(page: Page) -> HomePage:
    return HomePage(page)


@pytest.fixture
def text_input_page(page: Page) -> TextInputPage:
    return TextInputPage(page)


@pytest.fixture
def sample_app_page(page: Page) -> SampleAppPage:
    return SampleAppPage(page)


@pytest.fixture
def file_upload_page(page: Page) -> FileUploadPage:
    return FileUploadPage(page)


@pytest.fixture
def disabled_input_page(page: Page) -> DisabledInputPage:
    return DisabledInputPage(page)
