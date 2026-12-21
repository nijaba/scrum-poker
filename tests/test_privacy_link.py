"""The privacy policy link in the footer, from PRIVACY_URL. Cases PV-01 and PV-02.

PV-03, the link in the footer of every page, is in tests/e2e/test_home_e2e.py.
"""

import dataclasses

import pytest
from fastapi.testclient import TestClient

from app.config import ConfigError, Settings
from app.main import create_app
from tests.identities import BASE

POLICY = "https://nijalabs.com/privacy/scrum-poker/"


def test_pv01_privacy_url_is_optional_and_must_be_a_web_address():
    assert Settings.from_env({}).privacy_url is None
    assert Settings.from_env({"PRIVACY_URL": "  "}).privacy_url is None
    assert Settings.from_env({"PRIVACY_URL": POLICY}).privacy_url == POLICY
    assert Settings.from_env({"PRIVACY_URL": f" {POLICY} "}).privacy_url == POLICY
    plain = "http://intranet.example.com/privacy"
    assert Settings.from_env({"PRIVACY_URL": plain}).privacy_url == plain
    for bad in (
        "javascript:alert(1)",
        "nijalabs.com/privacy",
        "/privacy",
        "ftp://example.com/privacy",
        "https://",
        "https://exa mple.com/privacy",
    ):
        with pytest.raises(ConfigError, match="PRIVACY_URL"):
            Settings.from_env({"PRIVACY_URL": bad})


def test_pv02_every_page_learns_the_privacy_url(client, settings, tmp_path):
    assert client.get("/api/me").json()["privacy_url"] is None
    linked = create_app(
        settings=dataclasses.replace(settings, privacy_url=POLICY), static_dir=tmp_path
    )
    with TestClient(linked, base_url=BASE) as other:
        assert other.get("/api/me").json()["privacy_url"] == POLICY
