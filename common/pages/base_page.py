"""Shared page-object behaviour. Product page objects extend BasePage."""

from __future__ import annotations

from playwright.sync_api import Page


class BasePage:
    #: Path relative to the product's base_url; set by subclasses.
    path: str = "/"

    def __init__(self, page: Page) -> None:
        self.page = page

    def open(self) -> None:
        self.page.goto(self.path)
        self.wait_for_ready()

    def wait_for_ready(self) -> None:
        self.page.wait_for_load_state("domcontentloaded")
