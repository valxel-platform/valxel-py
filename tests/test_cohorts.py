"""Requests per flag, on and off, for the SDLC tool's gradual releases."""

import json
import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from valxel import cohorts

KEY = "emr.emr-feat-3.referral-triage"
side = {"on": True}


def enabled(key: str) -> bool:
    """What flags.enabled does for cohorts: count the unit on the side it got."""
    cohorts.seen(key, side["on"])
    return side["on"]


@pytest.fixture
def app():
    side["on"] = True
    cohorts.reset()
    a = FastAPI()
    a.add_middleware(cohorts.CohortMiddleware)

    @a.get("/ok")
    def ok(user: str = "") -> dict:
        enabled(KEY)
        enabled(KEY)  # twice in one request: still one request
        return {}

    @a.get("/fail")
    def fail() -> dict:
        enabled(KEY)
        raise RuntimeError("boom")

    @a.get("/plain")
    def plain() -> dict:
        return {}

    return a


def test_each_request_counts_once_on_the_side_the_caller_got(app):
    client = TestClient(app, raise_server_exceptions=False)
    assert client.get("/ok?user=nurse-1").status_code == 200
    assert client.get("/fail").status_code == 500
    assert client.get("/plain").status_code == 200
    side["on"] = False
    client.get("/ok?user=nurse-2")
    [line] = cohorts.drain()
    assert line.startswith(cohorts.MARKER + " ")
    assert json.loads(line[len(cohorts.MARKER) :]) == {
        "flag": KEY,
        "on": {"requests": 2, "errors": 1, "slow": 0},
        "off": {"requests": 1, "errors": 0, "slow": 0},
    }
    assert cohorts.drain() == []  # counts start again


def test_outside_a_request_nothing_is_counted_and_reports_are_logged(caplog):
    cohorts.reset()
    side["on"] = True
    enabled(KEY)
    assert cohorts.drain() == []
    token = cohorts.begin()
    cohorts.seen(KEY, True)
    cohorts.seen("not a key!", True)
    cohorts.end(token, failed=False, elapsed_ms=cohorts.SLOW_MS + 1)
    with caplog.at_level(logging.INFO, logger="product.flag_cohorts"):
        cohorts.report()
    assert [r.getMessage() for r in caplog.records] == [
        cohorts.MARKER
        + ' {"flag":"'
        + KEY
        + '","on":{"requests":1,"errors":0,"slow":1},"off":{"requests":0,"errors":0,"slow":0}}'
    ]
    cohorts.start_reporting(period_s=3600)
    cohorts.start_reporting(period_s=3600)  # once only


def test_a_jobs_items_count_like_requests_with_their_own_slow_budget():
    cohorts.reset()
    cohorts.configure(slow_ms=0)
    try:
        side["on"] = False
        with cohorts.item():
            enabled(KEY)
        with pytest.raises(RuntimeError), cohorts.item():
            enabled(KEY)
            raise RuntimeError("boom")
        with cohorts.item():
            pass  # reads no flag: not counted
    finally:
        cohorts.configure(slow_ms=60000)
    [line] = cohorts.drain()
    assert json.loads(line[len(cohorts.MARKER) :])["off"] == {"requests": 2, "errors": 1, "slow": 2}
