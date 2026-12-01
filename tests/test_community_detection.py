import pandas as pd

from community_detection import add_communities, load_graph

COMMUNITY_COLUMNS = ["label_prop", "louvain", "leiden"]


def write_edges(path, edges):
    path.write_text(
        "source,target\n" + "".join(f"{source},{target}\n" for source, target in edges),
        encoding="utf-8",
    )


def test_load_graph_does_not_read_the_header_as_an_edge(tmp_path):
    edges_csv = tmp_path / "edges.csv"
    write_edges(edges_csv, [("bob", "alice"), ("alice", "carol")])

    G = load_graph(edges_csv)

    assert set(G.nodes()) == {"alice", "bob", "carol"}
    assert set(G.edges()) == {("bob", "alice"), ("alice", "carol")}


def test_add_communities_separates_two_unconnected_groups(tmp_path):
    edges_csv = tmp_path / "edges.csv"
    nodes_csv = tmp_path / "nodes.csv"
    write_edges(edges_csv, [
        ("a1", "a2"), ("a2", "a3"), ("a3", "a1"),
        ("b1", "b2"), ("b2", "b3"), ("b3", "b1"),
    ])
    names = ["a1", "a2", "a3", "b1", "b2", "b3", "lonely"]
    pd.DataFrame({"name": names, "instance": "hostux.social"}).to_csv(nodes_csv, index=False)

    add_communities(edges_csv, nodes_csv)

    result = pd.read_csv(nodes_csv).set_index("name")
    assert list(result.columns) == ["instance"] + COMMUNITY_COLUMNS
    for column in COMMUNITY_COLUMNS:
        assert pd.api.types.is_integer_dtype(result[column]), column
        group_a = set(result.loc[["a1", "a2", "a3"], column])
        group_b = set(result.loc[["b1", "b2", "b3"], column])
        # Community numbers can change between runs, so only check the grouping.
        assert len(group_a) == 1 and len(group_b) == 1, column
        assert group_a != group_b, column
        # A node with no edges is not in the graph and gets -1.
        assert result.loc["lonely", column] == -1, column
