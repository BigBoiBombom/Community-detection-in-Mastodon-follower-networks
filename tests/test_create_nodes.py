import csv
import json

import pytest

from create_nodes import extract_nodes, load_json, parse_username, save_nodes_to_csv


@pytest.mark.parametrize(
    "username, instance_name, expected",
    [
        ("alice", "hostux_social", ("alice", "hostux.social")),
        ("carol", "ioc_exchange", ("carol", "ioc.exchange")),
        ("bob@mastodon.social", "hostux_social", ("bob@mastodon.social", "mastodon.social")),
        ("dave@social.example.org", "hostux_social", ("dave@social.example.org", "social.example.org")),
    ],
)
def test_parse_username(username, instance_name, expected):
    assert parse_username(username, instance_name) == expected


def test_extract_nodes_lists_each_account_once():
    account_data = {
        "alice": {
            "followers": [{"acct": "bob@mastodon.social"}, {"acct": "carol"}],
            "following": [{"acct": "carol"}, {"acct": "bob@mastodon.social"}],
        },
        "carol": {
            "followers": [{"acct": "alice"}],
            "following": [],
        },
    }

    assert extract_nodes(account_data, "hostux_social") == [
        {"name": "alice", "instance": "hostux.social"},
        {"name": "bob@mastodon.social", "instance": "mastodon.social"},
        {"name": "carol", "instance": "hostux.social"},
    ]


def test_extract_nodes_skips_lists_that_were_never_fetched():
    # The gatherer stores None for a list it could not fetch.
    account_data = {
        "alice": {"followers": None, "following": [{"acct": "bob@mastodon.social"}]},
        "dave": {"followers": [{"acct": "erin"}], "following": None},
        "frank": {"followers": None, "following": None},
    }

    names = [node["name"] for node in extract_nodes(account_data, "hostux_social")]

    assert names == ["alice", "bob@mastodon.social", "dave", "erin", "frank"]


def test_nodes_csv_from_json_file(tmp_path):
    json_file = tmp_path / "network_data-hostux_social.json"
    json_file.write_text(
        json.dumps({"alice": {"followers": [{"acct": "bob@mastodon.social"}], "following": []}}),
        encoding="utf-8",
    )
    csv_file = tmp_path / "hostux_social-nodes.csv"

    save_nodes_to_csv(extract_nodes(load_json(json_file), "hostux_social"), csv_file)

    with open(csv_file, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows == [
        ["name", "instance"],
        ["alice", "hostux.social"],
        ["bob@mastodon.social", "mastodon.social"],
    ]
