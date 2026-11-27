from itertools import chain, combinations

import pytest

import networkx as nx


def _knotty_center_naive(G, weight=None):
    """Exact brute-force reference implementation for small graphs."""
    bc = nx.betweenness_centrality(G, weight=weight, normalized=False)
    bc_sum = sum(bc.values())
    if bc_sum == 0:
        return set(), 0.0
    bc = {u: val / bc_sum for u, val in bc.items()}

    factor = 1 if G.is_directed() else 2
    best_kc = 0.0
    best_set = set()
    node_list = list(G)

    for subset in chain.from_iterable(
        combinations(node_list, r) for r in range(2, len(node_list) + 1)
    ):
        edges = sum(1 for u, v in G.subgraph(subset).edges() if u != v)
        n = len(subset)
        kc = (factor * edges * sum(bc[u] for u in subset)) / (n * (n - 1))
        if kc > best_kc:
            best_kc = kc
            best_set = set(subset)

    return best_set, best_kc


def test_barbell_graph():
    G = nx.barbell_graph(4, 2)
    core = nx.knotty_center(G)
    assert core == {4, 5}
    assert nx.knotty_centrality(G, core) == pytest.approx(10 / 19, rel=1e-6)


def test_string_node_labels():
    G = nx.relabel_nodes(nx.barbell_graph(3, 2), lambda i: f"n{i}")
    core = nx.knotty_center(G)
    assert core == {"n3", "n4"}
    assert nx.knotty_centrality(G, core) == pytest.approx(6 / 11, rel=1e-6)


@pytest.mark.parametrize(
    "G",
    [
        nx.erdos_renyi_graph(10, 0.35, seed=42),
        nx.gnp_random_graph(10, 0.35, seed=42, directed=True),
        nx.florentine_families_graph(),
    ],
)
def test_matches_naive_implementation(G):
    _, expected_kc = _knotty_center_naive(G)
    core = nx.knotty_center(G)
    assert len(core) >= 2
    assert nx.knotty_centrality(G, core) == pytest.approx(expected_kc, rel=1e-9)


def test_directed_vs_undirected_density():
    # Directed path 0 -> 1 -> 2: only node 1 has non-zero betweenness (bc[1] = 1.0)
    # Subset {0, 1} has 1 directed edge out of 2 possible -> density = 0.5 -> KC = 0.5
    D = nx.DiGraph([(0, 1), (1, 2)])
    assert nx.knotty_centrality(D, [0, 1]) == pytest.approx(0.5)

    # Undirected path 0 - 1 - 2: subset {0, 1} has 1 edge out of 1 possible -> density = 1.0
    U = nx.Graph([(0, 1), (1, 2)])
    assert nx.knotty_centrality(U, [0, 1]) == pytest.approx(1.0)


def test_weighted_graph():
    G = nx.Graph()
    G.add_weighted_edges_from(
        [
            (0, 1, 1.0),
            (1, 2, 1.0),
            (2, 3, 1.0),
            (0, 4, 10.0),
            (4, 3, 10.0),
        ]
    )
    _, expected_kc = _knotty_center_naive(G, weight="weight")
    core = nx.knotty_center(G, weight="weight")
    assert nx.knotty_centrality(G, core, weight="weight") == pytest.approx(
        expected_kc, rel=1e-9
    )


def test_self_loops_ignored():
    G = nx.barbell_graph(3, 2)
    base_kc = nx.knotty_centrality(G, [3, 4])
    G.add_edge(3, 3)
    G.add_edge(4, 4)
    assert nx.knotty_centrality(G, [3, 4]) == pytest.approx(base_kc)
    assert nx.knotty_center(G) == {3, 4}


def test_small_exhaustive_limit_triggers_multiple_batches_and_hill_climbing():
    G = nx.karate_club_graph()
    core = nx.knotty_center(G, exhaustive_limit=3)
    assert len(core) >= 2
    kc = nx.knotty_centrality(G, core)
    assert 0.0 < kc <= 1.0


@pytest.mark.parametrize(
    "G",
    [
        nx.Graph(),
        nx.DiGraph(),
        nx.empty_graph(1),
        nx.empty_graph(5),
        nx.complete_graph(5),
        nx.complete_graph(5, create_using=nx.DiGraph),
    ],
)
def test_zero_betweenness_and_trivial_graphs(G):
    assert nx.knotty_center(G) == set()
    if len(G) >= 2:
        assert nx.knotty_centrality(G, list(G)[:2]) == 0.0


def test_disconnected_graph():
    G = nx.disjoint_union(nx.path_graph(4), nx.complete_graph(3))
    core = nx.knotty_center(G)
    assert core == {1, 2}
    assert nx.knotty_centrality(G, core) == pytest.approx(1.0)


def test_invalid_inputs():
    G = nx.path_graph(4)
    with pytest.raises(nx.NetworkXError):
        nx.knotty_centrality(G, [])
    with pytest.raises(nx.NetworkXError):
        nx.knotty_centrality(G, [1])
    with pytest.raises(nx.NetworkXError):
        nx.knotty_centrality(G, [1, 1])
    with pytest.raises(nx.NodeNotFound):
        nx.knotty_centrality(G, [1, 99])
    with pytest.raises(nx.NetworkXError):
        nx.knotty_center(G, exhaustive_limit=0)


@pytest.mark.parametrize("graph_cls", [nx.MultiGraph, nx.MultiDiGraph])
def test_multigraph_not_implemented(graph_cls):
    G = graph_cls([(0, 1), (1, 2)])
    with pytest.raises(nx.NetworkXNotImplemented):
        nx.knotty_centrality(G, [0, 1])
    with pytest.raises(nx.NetworkXNotImplemented):
        nx.knotty_center(G)


def test_independent_top_batch_and_limit_one():
    # In K_{2, 12}, the 12 bridge nodes have higher indirect BC than the 2 hubs
    # and form an independent set larger than default exhaustive_limit=10.
    G = nx.complete_bipartite_graph(2, 12)
    core = nx.knotty_center(G)
    assert len(core) >= 2
    assert nx.knotty_centrality(G, core) > 0.0

    # exhaustive_limit=1 should still seed cleanly and find a valid core
    K = nx.karate_club_graph()
    core_lim1 = nx.knotty_center(K, exhaustive_limit=1)
    assert len(core_lim1) >= 2
    assert nx.knotty_centrality(K, core_lim1) > 0.0
