"""Tests for functions in mastodon_data_gatherer.py.

The script itself is never run, and every Mastodon API call is replaced by a fake.
"""

import pytest

import mastodon_data_gatherer as gatherer
from consts_and_methods import token_env_var

INSTANCE = "https://example.test"


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


def account(acct):
    """An account as the Mastodon API returns it (only the fields the gatherer reads)."""
    return {
        "id": f"{acct}-id",
        "username": acct,
        "acct": acct,
        "display_name": acct.title(),
        "bot": False,
        "created_at": "2024-01-01T00:00:00.000Z",
        "followers_count": 1,
        "following_count": 1,
    }


def use_fake_api(monkeypatch, responses):
    """Answer API requests from responses, a dict {url_suffix: (status_code, payload)}.

    Returns the list of URLs that were requested.
    """
    requested = []

    def answer(url):
        for suffix, response in responses.items():
            if url.endswith(suffix):
                return response
        raise AssertionError(f"Unexpected request: {url}")

    def fake_get(url, headers=None, **kwargs):
        requested.append(url)
        return FakeResponse(*answer(url))

    def fake_fetch_paginated_data(url, instance_url, maxAccounts=1000):
        status_code, payload = answer(url)
        return payload if status_code == 200 else []

    monkeypatch.setattr(gatherer.requests, "get", fake_get)
    monkeypatch.setattr(gatherer, "fetch_paginated_data", fake_fetch_paginated_data)
    return requested


def collected(account_name, list_name):
    """The accts stored in gathered_data for one account and list."""
    return [profile["acct"] for profile in gatherer.gathered_data[account_name][list_name]]


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    # The gatherer keeps its progress in module-level globals.
    for state in (gatherer.seen_accounts, gatherer.to_process_accounts, gatherer.gathered_data):
        state.clear()
    monkeypatch.setenv(token_env_var(INSTANCE), "test-token")
    yield
    for state in (gatherer.seen_accounts, gatherer.to_process_accounts, gatherer.gathered_data):
        state.clear()


def test_followers_are_collected_when_the_following_request_fails(monkeypatch):
    # This used to raise KeyError: alice was marked as seen, but no entry
    # was stored for her after the failed following request.
    use_fake_api(monkeypatch, {
        "/accounts/1/following": (404, None),
        "/accounts/1/followers": (200, [account("bob")]),
    })

    gatherer.get_following_of_account(INSTANCE, "1", "alice", 1)
    gatherer.get_followers_of_account(INSTANCE, "1", "alice", 1)

    assert gatherer.gathered_data["alice"]["following"] is None
    assert collected("alice", "followers") == ["bob"]
    assert gatherer.to_process_accounts == {("bob-id", "bob", 2)}


def test_fetching_following_again_keeps_the_stored_followers(monkeypatch):
    gatherer.seen_accounts.add("1")
    gatherer.gathered_data["alice"] = {"followers": [account("bob")], "following": None}
    use_fake_api(monkeypatch, {"/accounts/1/following": (200, [account("carol")])})

    gatherer.get_following_of_account(INSTANCE, "1", "alice", 1)

    assert collected("alice", "followers") == ["bob"]
    assert collected("alice", "following") == ["carol"]


def test_accounts_that_were_already_processed_are_skipped(monkeypatch):
    gatherer.seen_accounts.add("1")
    gatherer.gathered_data["alice"] = {"followers": [], "following": []}
    requested = use_fake_api(monkeypatch, {})

    gatherer.get_following_of_account(INSTANCE, "1", "alice", 2)
    gatherer.get_followers_of_account(INSTANCE, "1", "alice", 2)

    assert requested == []


def test_empty_acct_falls_back_to_the_username(monkeypatch):
    use_fake_api(monkeypatch, {
        "/accounts/verify_credentials": (200, {"id": "1", "acct": "", "username": "alice"}),
        "/accounts/1/following": (200, []),
        "/accounts/1/followers": (200, []),
    })

    gatherer.process_instance(INSTANCE)

    assert gatherer.gathered_data == {"alice": {"followers": [], "following": []}}
