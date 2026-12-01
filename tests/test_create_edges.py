import csv
import json

from create_edges import JSON_to_graph_edges


def make_edges(tmp_path, account_data):
    """Run JSON_to_graph_edges on account_data and return the CSV rows."""
    input_json = tmp_path / "network_data.json"
    output_csv = tmp_path / "edges.csv"
    input_json.write_text(json.dumps(account_data), encoding="utf-8")

    JSON_to_graph_edges(input_json, output_csv)

    with open(output_csv, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def test_edges_point_from_the_follower_to_the_followed_account(tmp_path):
    rows = make_edges(tmp_path, {
        "alice": {"followers": [{"acct": "bob"}], "following": [{"acct": "carol"}]},
    })

    # bob follows alice, and alice follows carol.
    assert rows == [["source", "target"], ["bob", "alice"], ["alice", "carol"]]


def test_each_edge_is_written_once(tmp_path):
    # "alice follows bob" appears twice in alice's following list and
    # once more in bob's followers list.
    rows = make_edges(tmp_path, {
        "alice": {"followers": [], "following": [{"acct": "bob"}, {"acct": "bob"}]},
        "bob": {"followers": [{"acct": "alice"}], "following": []},
    })

    assert rows == [["source", "target"], ["alice", "bob"]]


def test_lists_that_were_never_fetched_are_skipped(tmp_path):
    # The gatherer stores None for a list it could not fetch.
    rows = make_edges(tmp_path, {
        "alice": {"followers": None, "following": [{"acct": "bob"}]},
        "carol": {"followers": [{"acct": "dave"}], "following": None},
        "erin": {"followers": None, "following": None},
    })

    assert rows == [["source", "target"], ["alice", "bob"], ["dave", "carol"]]
