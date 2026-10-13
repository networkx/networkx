import math
import random
from itertools import permutations
from typing import ClassVar

import pytest

import networkx as nx
from networkx.algorithms.matching import _max_cardinality_matching_gabow
from networkx.utils import edges_equal


@pytest.mark.parametrize(
    "fn", (nx.is_matching, nx.is_maximal_matching, nx.is_perfect_matching)
)
@pytest.mark.parametrize(
    "edgeset",
    (
        {(0, 5)},  # Single edge, node not in G
        {(5, 0)},  # for both edge orders
        {(0, 5), (2, 3)},  # node not in G, but other edge is valid matching
        {(5, 5), (2, 3)},  # Self-loop hits node not in G validation first
    ),
)
def test_is_matching_node_not_in_G(fn, edgeset):
    """All is_*matching functions have consistent exception message for node
    not in G."""
    G = nx.path_graph(4)
    with pytest.raises(nx.NetworkXError, match="matching.*with node not in G"):
        fn(G, edgeset)


@pytest.mark.parametrize(
    "fn", (nx.is_matching, nx.is_maximal_matching, nx.is_perfect_matching)
)
@pytest.mark.parametrize(
    "edgeset",
    (
        {(0, 1, 2), (2, 3)},  # 3-tuple
        {(0,), (2, 3)},  # 1-tuple
    ),
)
def test_is_matching_invalid_edge(fn, edgeset):
    """All is_*matching functions have consistent exception message for invalid
    edges in matching."""
    G = nx.path_graph(4)
    with pytest.raises(nx.NetworkXError, match=".*non-2-tuple edge.*"):
        fn(G, edgeset)


@pytest.mark.parametrize("graph_type", (nx.MultiGraph, nx.DiGraph, nx.MultiDiGraph))
@pytest.mark.parametrize(
    "fn",
    (
        nx.max_weight_matching,
        nx.min_weight_matching,
        nx.maximal_matching,
        nx.max_cardinality_matching_gabow,
    ),
)
def test_wrong_graph_type(fn, graph_type):
    G = graph_type()
    with pytest.raises(nx.NetworkXNotImplemented):
        fn(G)


def _brute_force_max_matching_size(G):
    """Independent oracle for small graphs: exhaustively search for the
    largest matching by recursive backtracking (pick an unmatched vertex,
    either leave it unmatched or pair it with each available neighbor).
    Only intended for graphs with few nodes -- this is exponential time.
    """
    nodes = list(G.nodes())
    adj = {v: {u for u in G[v] if u != v} for v in nodes}
    best = 0

    def backtrack(remaining, size):
        nonlocal best
        best = max(best, size)
        if not remaining:
            return
        v = next(iter(remaining))
        rest = remaining - {v}
        # Leave v unmatched.
        backtrack(rest, size)
        # Try matching v to each still-available neighbor.
        for u in adj[v] & remaining:
            backtrack(rest - {u}, size + 1)

    backtrack(frozenset(nodes), 0)
    return best


def _tree_max_matching_size(G):
    """Independent oracle for forests (graphs with no cycles at all): the
    greedy leaf-matching algorithm, which is provably optimal on trees
    (unlike greedy matching on general graphs, which only guarantees a 1/2
    approximation -- see the "greedy init" discussion for
    max_cardinality_matching_gabow). Repeatedly take any current leaf v,
    match it to its unique remaining neighbor u, and remove both from the
    graph; ties/choice of which leaf never matter. This is O(n) and shares
    no code or algorithmic approach with max_cardinality_matching_gabow.

    Correctness sketch (standard exchange argument): if some maximum
    matching M leaves a leaf v unmatched, its unique neighbor u must be
    matched (to some w), since otherwise {v, u} could be added to M,
    contradicting maximality. Swapping to match {u, v} instead of {u, w}
    yields an equally-large matching that does saturate v -- so there is
    always a maximum matching agreeing with the greedy choice at v.
    """
    from collections import deque

    degree = dict(G.degree())
    removed = set()
    queue = deque(v for v in G if degree[v] <= 1)
    size = 0
    while queue:
        v = queue.popleft()
        if v in removed:
            continue
        neighbors = [u for u in G[v] if u not in removed]
        if not neighbors:
            removed.add(v)
            continue
        u = neighbors[0]
        removed.add(v)
        removed.add(u)
        size += 1
        for w in G[u]:
            if w not in removed:
                degree[w] -= 1
                if degree[w] <= 1:
                    queue.append(w)
    return size


def _tutte_berge_bound(G, S):
    """Evaluate the Tutte-Berge expression for one specific candidate set S:
    (n - (odd_components(G - S) - |S|)) // 2. For an arbitrary S this is
    only an upper bound on the true maximum matching size -- the
    Tutte-Berge formula states the true maximum equals the *minimum* of
    this expression over all S subseteq V, i.e. it becomes exact only when
    S maximizes the "deficiency" odd_components(G - S) - |S|. This helper
    is therefore only used, in the tests below, on graphs specifically
    constructed so the chosen S is provably the deficiency-maximizer
    (argued in each test's docstring) -- it is not a general Tutte-Berge
    solver (finding the maximizing S in general is itself nontrivial).
    """
    n = G.number_of_nodes()
    H = G.copy()
    H.remove_nodes_from(S)
    odd_components = sum(1 for comp in nx.connected_components(H) if len(comp) % 2 == 1)
    return (n - (odd_components - len(S))) // 2


class TestMaxWeightMatching:
    """Unit tests for the
    :func:`~networkx.algorithms.matching.max_weight_matching` function.

    """

    def test_trivial1(self):
        """Empty graph"""
        G = nx.Graph()
        assert nx.max_weight_matching(G) == set()
        assert nx.min_weight_matching(G) == set()

    def test_selfloop(self):
        G = nx.Graph()
        G.add_edge(0, 0, weight=100)
        assert nx.max_weight_matching(G) == set()
        assert nx.min_weight_matching(G) == set()

    def test_single_edge(self):
        G = nx.Graph()
        G.add_edge(0, 1)
        assert edges_equal(nx.max_weight_matching(G), {(0, 1)})
        assert edges_equal(nx.min_weight_matching(G), {(0, 1)})

    def test_two_path(self):
        G = nx.Graph()
        G.add_edge("one", "two", weight=10)
        G.add_edge("two", "three", weight=11)
        assert edges_equal(nx.max_weight_matching(G), {("two", "three")})
        assert edges_equal(nx.min_weight_matching(G), {("one", "two")})

    def test_path(self):
        G = nx.Graph()
        G.add_edge(1, 2, weight=5)
        G.add_edge(2, 3, weight=11)
        G.add_edge(3, 4, weight=5)
        assert edges_equal(nx.max_weight_matching(G), {(2, 3)})
        assert edges_equal(nx.max_weight_matching(G, weight=None), {(1, 2), (3, 4)})
        assert edges_equal(nx.min_weight_matching(G), {(1, 2), (3, 4)})
        assert edges_equal(nx.min_weight_matching(G, weight=None), {(1, 2), (3, 4)})

    def test_square(self):
        G = nx.Graph()
        G.add_edge(1, 4, weight=2)
        G.add_edge(2, 3, weight=2)
        G.add_edge(1, 2, weight=1)
        G.add_edge(3, 4, weight=4)
        assert edges_equal(nx.max_weight_matching(G), {(1, 2), (3, 4)})
        assert edges_equal(nx.min_weight_matching(G), {(1, 4), (2, 3)})

    def test_edge_attribute_name(self):
        G = nx.Graph()
        G.add_edge("one", "two", weight=10, abcd=11)
        G.add_edge("two", "three", weight=11, abcd=10)
        assert edges_equal(nx.max_weight_matching(G, weight="abcd"), {("one", "two")})
        assert edges_equal(nx.min_weight_matching(G, weight="abcd"), {("two", "three")})

    def test_floating_point_weights(self):
        G = nx.Graph()
        G.add_edge(1, 2, weight=math.pi)
        G.add_edge(2, 3, weight=math.exp(1))
        G.add_edge(1, 3, weight=3.0)
        G.add_edge(1, 4, weight=math.sqrt(2.0))
        assert edges_equal(nx.max_weight_matching(G), {(1, 4), (2, 3)})
        assert edges_equal(nx.min_weight_matching(G), {(1, 4), (2, 3)})

    def test_negative_weights(self):
        G = nx.Graph()
        G.add_edge(1, 2, weight=2)
        G.add_edge(1, 3, weight=-2)
        G.add_edge(2, 3, weight=1)
        G.add_edge(2, 4, weight=-1)
        G.add_edge(3, 4, weight=-6)
        assert edges_equal(nx.max_weight_matching(G), {(1, 2)})
        assert edges_equal(
            nx.max_weight_matching(G, maxcardinality=True), {(1, 3), (2, 4)}
        )
        assert edges_equal(nx.min_weight_matching(G), {(1, 2), (3, 4)})

    def test_s_blossom(self):
        """Create S-blossom and use it for augmentation:"""
        G = nx.Graph()
        G.add_weighted_edges_from([(1, 2, 8), (1, 3, 9), (2, 3, 10), (3, 4, 7)])
        answer = {(1, 2), (3, 4)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

        G.add_weighted_edges_from([(1, 6, 5), (4, 5, 6)])
        answer = {(1, 6), (2, 3), (4, 5)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_s_t_blossom(self):
        """Create S-blossom, relabel as T-blossom, use for augmentation:"""
        G = nx.Graph()
        G.add_weighted_edges_from(
            [(1, 2, 9), (1, 3, 8), (2, 3, 10), (1, 4, 5), (4, 5, 4), (1, 6, 3)]
        )
        answer = {(1, 6), (2, 3), (4, 5)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

        G.add_edge(4, 5, weight=3)
        G.add_edge(1, 6, weight=4)
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

        G.remove_edge(1, 6)
        G.add_edge(3, 6, weight=4)
        answer = {(1, 2), (3, 6), (4, 5)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_nested_s_blossom(self):
        """Create nested S-blossom, use for augmentation:"""

        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 9),
                (1, 3, 9),
                (2, 3, 10),
                (2, 4, 8),
                (3, 5, 8),
                (4, 5, 10),
                (5, 6, 6),
            ]
        )
        expected_edgeset = {(1, 3), (2, 4), (5, 6)}
        expected = {frozenset(e) for e in expected_edgeset}
        answer = {frozenset(e) for e in nx.max_weight_matching(G)}
        assert answer == expected
        answer = {frozenset(e) for e in nx.min_weight_matching(G)}
        assert answer == expected

    def test_nested_s_blossom_relabel(self):
        """Create S-blossom, relabel as S, include in nested S-blossom:"""
        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 10),
                (1, 7, 10),
                (2, 3, 12),
                (3, 4, 20),
                (3, 5, 20),
                (4, 5, 25),
                (5, 6, 10),
                (6, 7, 10),
                (7, 8, 8),
            ]
        )
        answer = {(1, 2), (3, 4), (5, 6), (7, 8)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_nested_s_blossom_expand(self):
        """Create nested S-blossom, augment, expand recursively:"""
        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 8),
                (1, 3, 8),
                (2, 3, 10),
                (2, 4, 12),
                (3, 5, 12),
                (4, 5, 14),
                (4, 6, 12),
                (5, 7, 12),
                (6, 7, 14),
                (7, 8, 12),
            ]
        )
        answer = {(1, 2), (3, 5), (4, 6), (7, 8)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_s_blossom_relabel_expand(self):
        """Create S-blossom, relabel as T, expand:"""
        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 23),
                (1, 5, 22),
                (1, 6, 15),
                (2, 3, 25),
                (3, 4, 22),
                (4, 5, 25),
                (4, 8, 14),
                (5, 7, 13),
            ]
        )
        answer = {(1, 6), (2, 3), (4, 8), (5, 7)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_nested_s_blossom_relabel_expand(self):
        """Create nested S-blossom, relabel as T, expand:"""
        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 19),
                (1, 3, 20),
                (1, 8, 8),
                (2, 3, 25),
                (2, 4, 18),
                (3, 5, 18),
                (4, 5, 13),
                (4, 7, 7),
                (5, 6, 7),
            ]
        )
        answer = {(1, 8), (2, 3), (4, 7), (5, 6)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_nasty_blossom1(self):
        """Create blossom, relabel as T in more than one way, expand,
        augment:
        """
        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 45),
                (1, 5, 45),
                (2, 3, 50),
                (3, 4, 45),
                (4, 5, 50),
                (1, 6, 30),
                (3, 9, 35),
                (4, 8, 35),
                (5, 7, 26),
                (9, 10, 5),
            ]
        )
        answer = {(1, 6), (2, 3), (4, 8), (5, 7), (9, 10)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_nasty_blossom2(self):
        """Again but slightly different:"""
        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 45),
                (1, 5, 45),
                (2, 3, 50),
                (3, 4, 45),
                (4, 5, 50),
                (1, 6, 30),
                (3, 9, 35),
                (4, 8, 26),
                (5, 7, 40),
                (9, 10, 5),
            ]
        )
        answer = {(1, 6), (2, 3), (4, 8), (5, 7), (9, 10)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_nasty_blossom_least_slack(self):
        """Create blossom, relabel as T, expand such that a new
        least-slack S-to-free dge is produced, augment:
        """
        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 45),
                (1, 5, 45),
                (2, 3, 50),
                (3, 4, 45),
                (4, 5, 50),
                (1, 6, 30),
                (3, 9, 35),
                (4, 8, 28),
                (5, 7, 26),
                (9, 10, 5),
            ]
        )
        answer = {(1, 6), (2, 3), (4, 8), (5, 7), (9, 10)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_nasty_blossom_augmenting(self):
        """Create nested blossom, relabel as T in more than one way"""
        # expand outer blossom such that inner blossom ends up on an
        # augmenting path:
        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 45),
                (1, 7, 45),
                (2, 3, 50),
                (3, 4, 45),
                (4, 5, 95),
                (4, 6, 94),
                (5, 6, 94),
                (6, 7, 50),
                (1, 8, 30),
                (3, 11, 35),
                (5, 9, 36),
                (7, 10, 26),
                (11, 12, 5),
            ]
        )
        answer = {(1, 8), (2, 3), (4, 6), (5, 9), (7, 10), (11, 12)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_nasty_blossom_expand_recursively(self):
        """Create nested S-blossom, relabel as S, expand recursively:"""
        G = nx.Graph()
        G.add_weighted_edges_from(
            [
                (1, 2, 40),
                (1, 3, 40),
                (2, 3, 60),
                (2, 4, 55),
                (3, 5, 55),
                (4, 5, 50),
                (1, 8, 15),
                (5, 7, 30),
                (7, 6, 10),
                (8, 10, 10),
                (4, 9, 30),
            ]
        )
        answer = {(1, 2), (3, 5), (4, 9), (6, 7), (8, 10)}
        assert edges_equal(nx.max_weight_matching(G), answer)
        assert edges_equal(nx.min_weight_matching(G), answer)

    def test_min_weight_matching_max_cardinality(self):
        G = nx.Graph()
        G.add_weighted_edges_from([(1, 2, 1000), (2, 3, 2), (3, 4, 3000)])
        # The minimum-weight maximal matching is {(2, 3)}; the minimum-weight
        # maximum-cardinality matching is {(1, 2), (3, 4)}. See gh-8062.
        answer = {(1, 2), (3, 4)}
        assert edges_equal(nx.min_weight_matching(G), answer)


class TestIsMatching:
    """Unit tests for the
    :func:`~networkx.algorithms.matching.is_matching` function.

    """

    def test_dict(self):
        G = nx.path_graph(4)
        assert nx.is_matching(G, {0: 1, 1: 0, 2: 3, 3: 2})

    def test_empty_matching(self):
        G = nx.path_graph(4)
        assert nx.is_matching(G, set())

    def test_single_edge(self):
        G = nx.path_graph(4)
        assert nx.is_matching(G, {(1, 2)})

    def test_edge_order(self):
        G = nx.path_graph(4)
        assert nx.is_matching(G, {(0, 1), (2, 3)})
        assert nx.is_matching(G, {(1, 0), (2, 3)})
        assert nx.is_matching(G, {(0, 1), (3, 2)})
        assert nx.is_matching(G, {(1, 0), (3, 2)})

    def test_valid_matching(self):
        G = nx.path_graph(4)
        assert nx.is_matching(G, {(0, 1), (2, 3)})

    def test_selfloops(self):
        G = nx.path_graph(4)
        # selfloop edge not in G
        assert not nx.is_matching(G, {(0, 0), (1, 2), (2, 3)})
        # selfloop edge in G
        G.add_edge(0, 0)
        assert not nx.is_matching(G, {(0, 0), (1, 2)})

    def test_invalid_matching(self):
        G = nx.path_graph(4)
        assert not nx.is_matching(G, {(0, 1), (1, 2), (2, 3)})

    def test_invalid_edge(self):
        G = nx.path_graph(4)
        assert not nx.is_matching(G, {(0, 3), (1, 2)})

        G = nx.DiGraph(G.edges)
        assert nx.is_matching(G, {(0, 1)})
        assert not nx.is_matching(G, {(1, 0)})


class TestIsMaximalMatching:
    """Unit tests for the
    :func:`~networkx.algorithms.matching.is_maximal_matching` function.

    """

    def test_dict(self):
        G = nx.path_graph(4)
        assert nx.is_maximal_matching(G, {0: 1, 1: 0, 2: 3, 3: 2})

    def test_valid(self):
        G = nx.path_graph(4)
        assert nx.is_maximal_matching(G, {(0, 1), (2, 3)})

    def test_not_matching(self):
        G = nx.path_graph(4)
        assert not nx.is_maximal_matching(G, {(0, 1), (1, 2), (2, 3)})
        assert not nx.is_maximal_matching(G, {(0, 3)})
        G.add_edge(0, 0)
        assert not nx.is_maximal_matching(G, {(0, 0)})

    def test_not_maximal(self):
        G = nx.path_graph(4)
        assert not nx.is_maximal_matching(G, {(0, 1)})


class TestIsPerfectMatching:
    """Unit tests for the
    :func:`~networkx.algorithms.matching.is_perfect_matching` function.

    """

    def test_dict(self):
        G = nx.path_graph(4)
        assert nx.is_perfect_matching(G, {0: 1, 1: 0, 2: 3, 3: 2})

    def test_valid(self):
        G = nx.path_graph(4)
        assert nx.is_perfect_matching(G, {(0, 1), (2, 3)})

    def test_valid_not_path(self):
        G = nx.cycle_graph(4)
        G.add_edge(0, 4)
        G.add_edge(1, 4)
        G.add_edge(5, 2)

        assert nx.is_perfect_matching(G, {(1, 4), (0, 3), (5, 2)})

    def test_selfloops(self):
        G = nx.path_graph(4)
        # selfloop edge not in G
        assert not nx.is_perfect_matching(G, {(0, 0), (1, 2), (2, 3)})
        # selfloop edge in G
        G.add_edge(0, 0)
        assert not nx.is_perfect_matching(G, {(0, 0), (1, 2)})

    def test_not_matching(self):
        G = nx.path_graph(4)
        assert not nx.is_perfect_matching(G, {(0, 3)})
        assert not nx.is_perfect_matching(G, {(0, 1), (1, 2), (2, 3)})

    def test_maximal_but_not_perfect(self):
        G = nx.cycle_graph(4)
        G.add_edge(0, 4)
        G.add_edge(1, 4)

        assert not nx.is_perfect_matching(G, {(1, 4), (0, 3)})


class TestMaximalMatching:
    """Unit tests for the
    :func:`~networkx.algorithms.matching.maximal_matching`.

    """

    def test_valid_matching(self):
        edges = [(1, 2), (1, 5), (2, 3), (2, 5), (3, 4), (3, 6), (5, 6)]
        G = nx.Graph(edges)
        matching = nx.maximal_matching(G)
        assert nx.is_maximal_matching(G, matching)

    def test_single_edge_matching(self):
        # In the star graph, any maximal matching has just one edge.
        G = nx.star_graph(5)
        matching = nx.maximal_matching(G)
        assert 1 == len(matching)
        assert nx.is_maximal_matching(G, matching)

    def test_self_loops(self):
        # Create the path graph with two self-loops.
        G = nx.path_graph(3)
        G.add_edges_from([(0, 0), (1, 1)])
        matching = nx.maximal_matching(G)
        assert len(matching) == 1
        # The matching should never include self-loops.
        assert not any(u == v for u, v in matching)
        assert nx.is_maximal_matching(G, matching)

    def test_ordering(self):
        """Tests that a maximal matching is computed correctly
        regardless of the order in which nodes are added to the graph.

        """
        for nodes in permutations(range(3)):
            G = nx.Graph()
            G.add_nodes_from(nodes)
            G.add_edges_from([(0, 1), (0, 2)])
            matching = nx.maximal_matching(G)
            assert len(matching) == 1
            assert nx.is_maximal_matching(G, matching)


class TestMaxCardinalityMatchingGabow:
    """Unit tests for
    :func:`~networkx.algorithms.matching.max_cardinality_matching_gabow`.
    """

    def _check(self, G, expected_size=None):
        """Check against the size found by max_weight_matching
        (maxcardinality=True), and (for small graphs) against a
        brute-force oracle -- and confirm the result is always a valid
        matching of G.
        """
        got = nx.max_cardinality_matching_gabow(G)
        assert nx.is_matching(G, got)
        ref = nx.max_weight_matching(G, maxcardinality=True)
        assert len(got) == len(ref)
        if G.number_of_nodes() <= 10:
            assert len(got) == _brute_force_max_matching_size(G)
        if expected_size is not None:
            assert len(got) == expected_size
        return got

    # -- trivial / edge cases --------------------------------------------

    def test_no_nodes(self):
        G = nx.Graph()
        assert nx.max_cardinality_matching_gabow(G) == set()

    def test_single_node_no_edges(self):
        G = nx.Graph()
        G.add_node(0)
        self._check(G, expected_size=0)

    def test_no_edges(self):
        G = nx.Graph()
        G.add_nodes_from(range(5))
        self._check(G, expected_size=0)

    def test_single_edge(self):
        G = nx.Graph([(0, 1)])
        assert edges_equal(self._check(G, expected_size=1), {(0, 1)})

    def test_self_loops_are_ignored(self):
        G = nx.Graph()
        G.add_edges_from([(0, 0), (0, 1), (1, 1), (2, 2)])
        got = self._check(G, expected_size=1)
        assert not any(u == v for u, v in got)

    def test_disconnected_components(self):
        G = nx.disjoint_union_all(
            [
                nx.cycle_graph(5),
                nx.complete_graph(4),
                nx.path_graph(3),
                nx.Graph([(0, 0)]),
            ]
        )
        # C5 contributes 2, K4 contributes 2, P3 contributes 1, the
        # self-loop-only component contributes 0.
        self._check(G, expected_size=5)

    def test_isolated_vertices_mixed_in(self):
        G = nx.path_graph(4)
        G.add_nodes_from(["isolated_a", "isolated_b"])
        self._check(G, expected_size=2)

    # -- hand-verified small graphs ---------------------------------------

    def test_hand_verified_square(self):
        # A 4-cycle has a perfect matching of size 2.
        G = nx.cycle_graph(4)
        assert edges_equal(self._check(G, expected_size=2), {(0, 1), (2, 3)})

    def test_hand_verified_star(self):
        # In a star, only one edge can ever be matched.
        G = nx.star_graph(5)
        self._check(G, expected_size=1)

    def test_hand_verified_path(self):
        # P_6 (6 nodes, 5 edges) has a perfect matching of size 3.
        G = nx.path_graph(6)
        self._check(G, expected_size=3)

    def test_hand_verified_two_triangles_sharing_a_bridge(self):
        # Two odd triangles {0,1,2} and {3,4,5} joined by bridge 2-3.
        # A perfect matching of size 3 exists by using the bridge itself:
        # (0,1), (2,3), (4,5).
        G = nx.Graph([(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3), (2, 3)])
        self._check(G, expected_size=3)

    # -- blossom contraction (odd cycles) ----------------------------------

    @pytest.mark.parametrize("k", [3, 5, 7, 9, 11])
    def test_odd_cycle(self, k):
        G = nx.cycle_graph(k)
        self._check(G, expected_size=(k - 1) // 2)

    def test_odd_cycle_with_pendant(self):
        # A blossom (C5) with an extra pendant vertex attached to it: the
        # augmenting path must pass straight through the blossom to reach
        # the pendant, forcing the blossom to actually be contracted and
        # then correctly "un-contracted" during path reconstruction.
        G = nx.cycle_graph(5)
        G.add_edge(0, "pendant")
        self._check(G, expected_size=3)

    def test_chained_blossoms(self):
        # A chain of k triangles, each sharing a vertex with the next,
        # forcing repeated blossom shrinks along a single search.
        G = nx.Graph()
        for i in range(6):
            base = i * 2
            G.add_edges_from([(base, base + 1), (base + 1, base + 2), (base + 2, base)])
        self._check(G)

    def test_nested_style_blossom(self):
        # The classic "blossom in a blossom" stress graph: an outer 5-cycle
        # where one edge is replaced by a path that itself closes into a
        # smaller odd cycle, forcing a blossom step to fire while already
        # inside another blossom's search.
        G = nx.Graph(
            [
                (0, 1),
                (1, 2),
                (2, 3),
                (3, 4),
                (4, 0),
                (2, 5),
                (5, 6),
                (6, 3),
            ]
        )
        self._check(G)

    # -- cross-validation on random graphs ----------------------------------

    @pytest.mark.parametrize("seed", range(25))
    def test_random_small_graphs(self, seed):
        n = (seed % 9) + 1
        p = [0.1, 0.3, 0.5, 0.7, 0.9][seed % 5]
        G = nx.gnp_random_graph(n, p, seed=seed)
        self._check(G)

    @pytest.mark.parametrize("seed", range(15))
    def test_random_larger_graphs(self, seed):
        n = 20 + 5 * (seed % 6)
        p = [0.05, 0.15, 0.4][seed % 3]
        G = nx.gnp_random_graph(n, p, seed=100 + seed)
        self._check(G)

    def test_random_graphs_with_self_loops(self):
        rng_seeds = range(10)
        for seed in rng_seeds:
            G = nx.gnp_random_graph(12, 0.3, seed=seed)
            nodes = list(G.nodes())
            if nodes:
                G.add_edge(nodes[seed % len(nodes)], nodes[seed % len(nodes)])
            self._check(G)

    @pytest.mark.parametrize(
        "G",
        [
            nx.Graph(),
            nx.path_graph(1),
            nx.cycle_graph(7),
            nx.complete_graph(9),
            nx.star_graph(6),
            nx.disjoint_union_all([nx.cycle_graph(5), nx.cycle_graph(5)]),
        ],
    )
    def test_special_graphs(self, G):
        self._check(G)

    @pytest.mark.parametrize("seed", range(20))
    def test_random_graphs_vs_max_weight_matching(self, seed):
        n = 15 + seed
        p = 0.1 + 0.03 * (seed % 10)
        G = nx.gnp_random_graph(n, p, seed=seed)
        got = nx.max_cardinality_matching_gabow(G)
        assert nx.is_matching(G, got)
        assert len(got) == len(nx.max_weight_matching(G, maxcardinality=True))

    # -- large / adversarial structural stress tests -----------------------

    @staticmethod
    def _nested_blossoms(depth):
        """A chain of `depth` triangles, each attached to the previous by
        sharing a single "tip" vertex, so a search that reaches the tip
        must contract one blossom, then discover the next blossom sitting
        right on top of it -- `depth` levels of nesting in one search.
        """
        G = nx.Graph()
        G.add_edges_from([(0, 1), (1, 2), (2, 0)])
        tip = 0
        next_id = 3
        for _ in range(depth - 1):
            a, b = next_id, next_id + 1
            G.add_edges_from([(tip, a), (a, b), (b, tip)])
            tip = a
            next_id += 2
        return G

    @pytest.mark.parametrize("depth", [2, 3, 5, 8, 15, 30])
    def test_deeply_nested_blossoms(self, depth):
        G = self._nested_blossoms(depth)
        self._check(G)

    @pytest.mark.parametrize("k", [2, 3, 5, 10, 25])
    def test_odd_cycles_sharing_a_common_vertex(self, k):
        # windmill_graph(k, 3) is k triangles glued at one shared vertex --
        # the "friendship graph" -- i.e. many odd cycles overlapping at a
        # single vertex rather than being vertex-disjoint.
        G = nx.windmill_graph(k, 3)
        self._check(G)

    @pytest.mark.parametrize(
        "cycle_lengths", [(3,), (3, 5), (3, 5, 7, 9, 11), (5,) * 8]
    )
    def test_many_disjoint_odd_cycles(self, cycle_lengths):
        G = nx.disjoint_union_all([nx.cycle_graph(k) for k in cycle_lengths])
        expected = sum((k - 1) // 2 for k in cycle_lengths)
        self._check(G, expected_size=expected)

    def test_odd_cycles_sharing_single_edges(self):
        # A chain of triangles each sharing one full edge (not just a
        # vertex) with the next -- a different overlap pattern than either
        # the disjoint or single-shared-vertex cases above.
        G = nx.Graph()
        for i in range(10):
            G.add_edges_from([(i, i + 1), (i + 1, i + 2), (i + 2, i)])
        self._check(G)

    def test_isolated_vertices_mixed_with_dense_components(self):
        G = nx.disjoint_union_all(
            [nx.complete_graph(11), nx.complete_graph(8), nx.empty_graph(15)]
        )
        self._check(G, expected_size=(11 - 1) // 2 + 8 // 2)

    def test_disconnected_many_components_varying_size_and_parity(self):
        components = [
            nx.complete_graph(1),
            nx.complete_graph(2),
            nx.complete_graph(3),
            nx.cycle_graph(5),
            nx.cycle_graph(7),
            nx.complete_graph(10),
            nx.path_graph(4),
            nx.star_graph(9),
            nx.empty_graph(6),
            nx.windmill_graph(3, 3),
        ]
        G = nx.disjoint_union_all(components)
        self._check(G)

    def test_large_complete_graph_even(self):
        G = nx.complete_graph(200)
        self._check(G, expected_size=100)

    def test_large_complete_graph_odd(self):
        G = nx.complete_graph(201)
        self._check(G, expected_size=100)

    def test_large_complete_bipartite_graph(self):
        G = nx.complete_bipartite_graph(50, 73)
        self._check(G, expected_size=50)

    def test_large_complete_bipartite_graph_balanced(self):
        G = nx.complete_bipartite_graph(60, 60)
        self._check(G, expected_size=60)

    def test_star_graph_many_leaves(self):
        G = nx.star_graph(500)
        self._check(G, expected_size=1)

    @pytest.mark.parametrize("seed", range(8))
    def test_very_sparse_large_random_graphs(self, seed):
        # p chosen so the expected average degree is well under 1: many
        # isolated vertices and small components, few edges overall.
        n = 400
        G = nx.gnp_random_graph(n, 0.5 / n, seed=seed)
        self._check(G)

    @pytest.mark.parametrize("seed", range(8))
    def test_very_dense_random_graphs(self, seed):
        n = 70
        G = nx.gnp_random_graph(n, 0.97, seed=seed + 500)
        self._check(G, expected_size=n // 2)

    @pytest.mark.parametrize("seed", range(6))
    def test_large_sparse_random_graphs(self, seed):
        n = 600
        G = nx.gnm_random_graph(n, 3 * n, seed=seed + 2000)
        self._check(G)

    def test_large_random_regular_graph(self):
        # A random 3-regular graph on an even number of vertices: sparse,
        # highly symmetric, typically has a perfect matching, and exercises
        # a very different degree distribution than gnp/gnm graphs.
        G = nx.random_regular_graph(3, 300, seed=1)
        self._check(G, expected_size=150)

    def test_barbell_graph(self):
        # Two dense complete-graph "bells" joined by a long thin path --
        # mixes a dense blossom-heavy region with a long sparse stretch in
        # a single connected graph.
        G = nx.barbell_graph(9, 20)
        ref = nx.max_weight_matching(G, maxcardinality=True)
        got = self._check(G)
        assert len(got) == len(ref)

    # -- graphs reused from TestMaxWeightMatching's historically tricky ----
    # -- weighted-blossom stress cases, stripped of weights ----------------
    #
    # These specific edge sets were distilled (in TestMaxWeightMatching,
    # above) from bugs found while implementing Edmonds' *weighted*
    # blossom algorithm -- S/T-blossom relabeling, nested-blossom expansion,
    # etc. Those particular scenarios are specific to the weighted
    # primal-dual method and have no direct analogue in Gabow's unweighted
    # phase-based search, so reusing the exact expected weighted answers
    # would not make sense here. But the underlying *graphs* still have
    # unusually deep/nested blossom structure that historically stressed
    # blossom-handling code, which makes them worth reusing as additional
    # unweighted structural stress inputs, cross-validated the same way as
    # every other test in this class.

    @pytest.mark.parametrize(
        "edges",
        [
            # test_nested_s_blossom
            [(1, 2), (1, 3), (2, 3), (2, 4), (3, 5), (4, 5), (5, 6)],
            # test_nested_s_blossom_relabel
            [(1, 2), (1, 7), (2, 3), (3, 4), (3, 5), (4, 5), (5, 6), (6, 7), (7, 8)],
            # test_nested_s_blossom_expand
            [
                (1, 2),
                (1, 3),
                (2, 3),
                (2, 4),
                (3, 5),
                (4, 5),
                (4, 6),
                (5, 7),
                (6, 7),
                (7, 8),
            ],
            # test_s_blossom_relabel_expand
            [(1, 2), (1, 5), (1, 6), (2, 3), (3, 4), (4, 5), (4, 8), (5, 7)],
            # test_nested_s_blossom_relabel_expand
            [(1, 2), (1, 3), (1, 8), (2, 3), (2, 4), (3, 5), (4, 5), (4, 7), (5, 6)],
            # test_nasty_blossom1 and test_nasty_blossom2: those two differ
            # only in edge *weights*, so with weights stripped they are the
            # same unweighted graph -- included once here.
            [
                (1, 2),
                (1, 5),
                (2, 3),
                (3, 4),
                (4, 5),
                (1, 6),
                (3, 9),
                (4, 8),
                (5, 7),
                (9, 10),
            ],
            # test_nasty_blossom_augmenting
            [
                (1, 2),
                (1, 7),
                (2, 3),
                (3, 4),
                (4, 5),
                (4, 6),
                (5, 6),
                (6, 7),
                (1, 8),
                (3, 11),
                (5, 9),
                (7, 10),
                (11, 12),
            ],
            # test_nasty_blossom_expand_recursively
            [
                (1, 2),
                (1, 3),
                (2, 3),
                (2, 4),
                (3, 5),
                (4, 5),
                (1, 8),
                (5, 7),
                (7, 6),
                (8, 10),
                (4, 9),
            ],
        ],
    )
    def test_historically_tricky_weighted_blossom_graphs_unweighted(self, edges):
        G = nx.Graph(edges)
        self._check(G)

    # -- determinism ---------------------------------------------------------

    def test_deterministic_repeated_calls(self):
        """Calling the function twice on the same graph must return the
        exact same matching (not merely one of the same size) -- there is
        no randomness anywhere in the algorithm, so this should always hold
        for a fixed graph with a fixed node/edge iteration order.
        """
        G = nx.gnm_random_graph(60, 180, seed=3)
        first = nx.max_cardinality_matching_gabow(G)
        for _ in range(5):
            again = nx.max_cardinality_matching_gabow(G)
            assert again == first

    def test_deterministic_across_fresh_reconstruction(self):
        """Rebuilding an identical graph from scratch (same nodes and edges
        added in the same order) must reproduce the exact same matching."""

        def build():
            G = nx.Graph()
            G.add_nodes_from(range(10))
            G.add_edges_from(
                [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3), (6, 7), (8, 9)]
            )
            return G

        first = nx.max_cardinality_matching_gabow(build())
        second = nx.max_cardinality_matching_gabow(build())
        assert first == second

    def test_node_insertion_order_does_not_affect_matching_size(self):
        """Mirrors TestMaximalMatching.test_ordering: the *size* of the
        matching found must not depend on the order in which nodes were
        added to the graph, even though the specific matching chosen (when
        several maximum matchings exist) is free to vary with iteration
        order.
        """
        edges = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4)]
        sizes = set()
        for nodes in permutations(range(5)):
            G = nx.Graph()
            G.add_nodes_from(nodes)
            G.add_edges_from(edges)
            matching = nx.max_cardinality_matching_gabow(G)
            assert nx.is_matching(G, matching)
            sizes.add(len(matching))
        assert sizes == {2}

    # -- arbitrary hashable node labels ---------------------------------------

    def test_tuple_node_labels(self):
        G = nx.Graph()
        G.add_edges_from(
            [
                ((0, 0), (0, 1)),
                ((0, 1), (1, 1)),
                ((1, 1), (1, 0)),
                ((1, 0), (0, 0)),
                ((1, 1), (2, 2)),
            ]
        )
        self._check(G, expected_size=2)

    def test_mixed_hashable_node_labels(self):
        # Ints, strings, tuples, and frozensets mixed as node labels in one
        # graph, including an odd cycle so a blossom actually contracts.
        a, b, c = frozenset({1}), frozenset({2}), frozenset({3})
        G = nx.Graph(
            [
                (0, "x"),
                ("x", (1, 2)),
                ((1, 2), 0),  # odd triangle: 0, "x", (1, 2)
                ((1, 2), a),
                (a, b),
                (b, c),
            ]
        )
        got = self._check(G)
        assert all(isinstance(u, (int, str, tuple, frozenset)) for e in got for u in e)

    # -- memory behavior on large graphs ---------------------------------------

    def test_memory_scales_subquadratically(self):
        """Coarse regression guard, not a strict bound: peak additional
        memory while matching a sparse graph should grow roughly linearly
        with graph size, not quadratically. Uses a generous tolerance since
        tracemalloc's absolute numbers vary across Python versions/platforms
        -- this is only meant to catch a gross regression such as an
        accidentally-introduced O(n**2) data structure, not to pin down an
        exact byte count.
        """
        import tracemalloc

        def peak_bytes_for(n, seed):
            G = nx.gnm_random_graph(n, 3 * n, seed=seed)
            tracemalloc.start()
            baseline, _ = tracemalloc.get_traced_memory()
            nx.max_cardinality_matching_gabow(G)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            return peak - baseline

        small = peak_bytes_for(500, seed=1)
        large = peak_bytes_for(4000, seed=2)  # 8x the nodes (and edges)

        # Linear scaling predicts ~8x; quadratic would predict ~64x. Allow
        # a generous margin above linear before treating it as a regression.
        assert large < small * 8 * 4

    # -- test-only stats of the private helper ----------------------------

    _STATS_KEYS: ClassVar[set] = {"iterations", "stale_bucket_entries", "climb_steps"}

    @pytest.mark.parametrize(
        "G",
        [
            nx.windmill_graph(6, 3),
            nx.cycle_graph(9),
            nx.gnm_random_graph(40, 120, seed=3),
            nx.Graph([(2, 3), (1, 2), (3, 4)]),  # defeats this greedy order
        ],
    )
    def test_stats_do_not_change_result(self, G):
        """Passing `stats` to the private helper must not change which
        matching is returned, and the stats must be consistent: one
        (odd path length, positive augmentation count) pair per successful
        iteration, and one climb count per Phase 1 search (the successful
        ones plus the final one that finds no augmenting path).
        """
        without = nx.max_cardinality_matching_gabow(G)
        stats = {}
        with_stats = _max_cardinality_matching_gabow(G, stats=stats)
        assert without == with_stats

        assert set(stats) == self._STATS_KEYS
        assert stats["stale_bucket_entries"] >= 0
        assert len(stats["climb_steps"]) == len(stats["iterations"]) + 1
        for length, gained in stats["iterations"]:
            assert length >= 1
            assert length % 2 == 1
            assert gained > 0

    def test_stats_on_windmill_graph(self):
        G = nx.windmill_graph(10, 3)
        stats = {}
        matching = _max_cardinality_matching_gabow(G, stats=stats)
        assert nx.is_matching(G, matching)
        assert len(matching) == len(nx.max_weight_matching(G, maxcardinality=True))
        assert set(stats) == self._STATS_KEYS

    # -- independent-oracle cross-validation ---------------------------------
    #
    # Every test above validates max_cardinality_matching_gabow against
    # max_weight_matching(maxcardinality=True) and, for small graphs, against
    # brute force. max_weight_matching is itself a blossom-based algorithm
    # living in this same module, so agreement with it alone cannot rule out
    # a bug shared by both implementations, and brute force only scales to
    # ~10 nodes. The tests in this section instead validate against sources
    # of ground truth that share no code, and often no algorithmic approach,
    # with max_cardinality_matching_gabow.

    @pytest.mark.parametrize("seed", range(15))
    def test_bipartite_cross_validation(self, seed):
        """Cross-validate against networkx.algorithms.bipartite's
        Hopcroft-Karp matching on random bipartite graphs.

        Hopcroft-Karp matching for bipartite graphs is implemented
        completely independently of max_cardinality_matching_gabow: it is a
        different algorithm (repeated shortest-augmenting-path search via
        BFS layering + DFS, with no blossom/odd-cycle handling of any kind,
        since bipartite graphs have no odd cycles) implemented in a
        different module. Agreement between the two is therefore a genuine
        independent correctness signal, unlike agreement with
        max_weight_matching (also blossom-based, same module) or brute
        force (only feasible for tiny graphs).
        """
        n1 = 3 + (seed % 8)
        n2 = 3 + ((seed * 2) % 8)
        p = [0.1, 0.3, 0.5, 0.7][seed % 4]
        G = nx.bipartite.random_graph(n1, n2, p, seed=seed)

        got = self._check(G)

        top_nodes = {n for n, d in G.nodes(data=True) if d["bipartite"] == 0}
        bipartite_ref = nx.bipartite.hopcroft_karp_matching(G, top_nodes=top_nodes)
        # hopcroft_karp_matching returns a dict with both (u -> v) and
        # (v -> u) entries for every matched pair, so its matching size is
        # half the dict length.
        assert len(got) == len(bipartite_ref) // 2

    @pytest.mark.parametrize("seed", range(8))
    def test_multiple_disjoint_components_each_containing_a_blossom(self, seed):
        """Several vertex-disjoint components, each of which individually
        contains at least one odd cycle (blossom), combined into a single
        graph via disjoint union.

        This is different in intent from test_many_disjoint_odd_cycles
        (see the "blossom contraction" section above): that test uses only
        plain odd cycles and checks the total against a closed-form sum of
        per-cycle contributions. This test instead mixes several
        *qualitatively different* blossom-bearing structures as separate
        components -- a plain odd cycle, a windmill graph (several odd
        cycles sharing one vertex), and a nested "blossom inside a blossom"
        construction (reusing the existing _nested_blossoms helper from the
        "large / adversarial structural stress tests" section) -- and is
        validated purely against max_weight_matching / brute force, with no
        closed-form formula involved. The point is to exercise Phase 1 and
        Phase 2 forming and resolving blossoms in several independent
        search trees within a single phase, with no interference between
        the separate components' blossom-handling.
        """
        components = [
            nx.cycle_graph(3 + 2 * (seed % 3)),  # a plain odd cycle
            nx.windmill_graph(2 + (seed % 3), 3),  # triangles sharing one vertex
            self._nested_blossoms(2 + (seed % 3)),  # nested blossom construction
            nx.cycle_graph(5),  # another plain odd cycle
        ]
        G = nx.disjoint_union_all(components)
        self._check(G)

    # -- API-contract tests ---------------------------------------------------

    def test_input_graph_is_not_mutated(self):
        """max_cardinality_matching_gabow must not mutate the input graph in
        any way: no nodes/edges added or removed, and no node, edge, or
        graph attributes changed. This is checked structurally (before/after
        equality of nodes-with-data and edges-with-data), not merely by
        re-running is_matching, since a mutation that happens not to break
        matching-validity would otherwise go unnoticed.
        """
        G = nx.Graph([(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3)])
        G.nodes[0]["label"] = "free-to-start"
        G.graph["name"] = "mutation-guard-graph"

        nodes_before = sorted(G.nodes(data=True))
        edges_before = sorted(
            (min(u, v), max(u, v), tuple(sorted(d.items())))
            for u, v, d in G.edges(data=True)
        )
        graph_attrs_before = dict(G.graph)

        nx.max_cardinality_matching_gabow(G)

        nodes_after = sorted(G.nodes(data=True))
        edges_after = sorted(
            (min(u, v), max(u, v), tuple(sorted(d.items())))
            for u, v, d in G.edges(data=True)
        )
        graph_attrs_after = dict(G.graph)

        assert nodes_before == nodes_after
        assert edges_before == edges_after
        assert graph_attrs_before == graph_attrs_after

    def test_return_type_and_shape(self):
        """The return value must be a `set` of 2-tuples (u, v), each tuple
        an actual edge of G, with every matched vertex appearing in exactly
        one tuple -- and in particular no edge duplicated in both
        orientations (u, v) and (v, u), which `is_matching` alone would not
        catch since {(u, v), (v, u)} would still validate as a (degenerate,
        wrong) matching only if u and v were each other's sole match, but
        would silently double-count edges in general.
        """
        G = nx.Graph([(0, 1), (1, 2), (2, 3), (3, 0), (4, 5)])
        got = nx.max_cardinality_matching_gabow(G)

        assert isinstance(got, set)
        seen_vertices = set()
        for edge in got:
            assert isinstance(edge, tuple)
            assert len(edge) == 2
            u, v = edge
            assert G.has_edge(u, v)
            assert (v, u) not in got  # no reverse-duplicate of the same edge
            assert u not in seen_vertices  # each vertex matched at most once
            assert v not in seen_vertices
            seen_vertices.add(u)
            seen_vertices.add(v)

    def test_cross_call_state_isolation(self):
        """Interleaved calls on different graphs must not leak state between
        them: every internal data structure (mate, label, the union-find
        instances, the bucket queue, Phase 2's labelHG/mateHG/etc.) is
        declared fresh inside the function body or inside phase1()/phase2(),
        so this should hold trivially -- but it is exactly the kind of
        thing an accidental module-level or otherwise wrongly-scoped mutable
        default would break silently. Calls on A, then B, then A again (and
        the same for B) must each match what a fresh, isolated call on that
        same graph alone produces.
        """
        A = nx.cycle_graph(7)
        B = nx.Graph([(0, 1), (1, 2), (2, 3), (3, 4), (2, 5), (5, 6), (6, 3)])

        a_alone = nx.max_cardinality_matching_gabow(nx.Graph(A))
        b_alone = nx.max_cardinality_matching_gabow(nx.Graph(B))

        a1 = nx.max_cardinality_matching_gabow(A)
        b1 = nx.max_cardinality_matching_gabow(B)
        a2 = nx.max_cardinality_matching_gabow(A)
        b2 = nx.max_cardinality_matching_gabow(B)

        assert a1 == a2 == a_alone
        assert b1 == b2 == b_alone

    def test_greedy_init_extremes(self):
        """Correctness at the two extremes of initial-matching quality,
        rather than only on "typical" graphs:

        * A graph where the greedy warm-start is *already* the true
          maximum (nothing for the real search to do).
        * A graph engineered so the greedy warm-start hits the worst-case
          1/2 approximation ratio that maximal matchings are guaranteed to
          be no worse than (Section: greedy init, "any maximal matching is
          at least half the optimum"): disjoint copies of a 4-path
          a-b-c-d added in node order b, c, a, d, so the greedy scan
          (which visits nodes in insertion order) greedily matches the
          *middle* edge (b, c) of each copy first, stranding a and d --
          giving the greedy matching exactly half of the true maximum
          size(a,b)+(c,d) per copy, so the real search has the most
          possible work left to do relative to the warm start.
        """
        # Extreme 1: greedy already optimal (a perfect matching via disjoint
        # single edges -- there is nothing for greedy to get wrong).
        G_already_optimal = nx.disjoint_union_all(
            [nx.Graph([(0, 1)]) for _ in range(20)]
        )
        self._check(G_already_optimal, expected_size=20)

        # Extreme 2: greedy hits the worst-case 1/2 ratio, via the
        # bad-order P4 construction verified above.
        G_worst_case_greedy = nx.Graph()
        for i in range(15):
            a, b, c, d = f"a{i}", f"b{i}", f"c{i}", f"d{i}"
            G_worst_case_greedy.add_edges_from([(b, c), (a, b), (c, d)])
        self._check(G_worst_case_greedy, expected_size=30)

    # -- even cycles ------------------------------------------------------
    #
    # Complements test_odd_cycle (see the "blossom contraction" section
    # above), which only covers odd k. Even cycles never trigger blossom
    # formation at all (there is no odd-length alternating cycle to close),
    # so together the two parametrizations exercise both the
    # blossom-forming and the blossom-free branches of a search over the
    # same family of graphs.

    @pytest.mark.parametrize("k", [4, 6, 8, 10, 12])
    def test_even_cycle(self, k):
        G = nx.cycle_graph(k)
        self._check(G, expected_size=k // 2)

    # -- trees and forests --------------------------------------------------
    #
    # A forest has no cycles at all, so Phase 1 never needs to contract a
    # blossom for any of these -- a structurally distinct regime from every
    # test above that specifically targets blossom handling. Validated
    # against _tree_max_matching_size, an independent O(n) oracle that
    # shares no code or algorithmic approach with either
    # max_cardinality_matching_gabow or max_weight_matching.

    @pytest.mark.parametrize("seed", range(10))
    def test_random_trees(self, seed):
        n = 2 + seed * 3  # sweeps through both even and odd n
        G = nx.random_labeled_tree(n, seed=seed)
        got = self._check(G)
        assert len(got) == _tree_max_matching_size(G)

    @pytest.mark.parametrize("seed", range(6))
    def test_random_forests(self, seed):
        # Several disjoint trees of varying, independently-seeded shapes.
        trees = [
            nx.random_labeled_tree(2 + i + seed, seed=100 * seed + i) for i in range(4)
        ]
        G = nx.disjoint_union_all(trees)
        got = self._check(G)
        assert len(got) == _tree_max_matching_size(G)

    def test_single_tree_edge_case_star(self):
        # A star is itself a tree (every leaf attached to one center) --
        # sanity-checks _tree_max_matching_size itself against the
        # already-known answer (1) for this shape before trusting it on
        # random trees above.
        G = nx.star_graph(9)
        assert _tree_max_matching_size(G) == 1
        self._check(G, expected_size=1)

    def test_single_tree_edge_case_path(self):
        # A path is also a tree; matching number is a simple closed form
        # (floor(n/2)), giving another sanity check on the oracle itself.
        G = nx.path_graph(11)
        assert _tree_max_matching_size(G) == 5
        self._check(G, expected_size=5)

    # -- recursion-depth stress ---------------------------------------------
    #
    # The function's docstring explains that every helper the C++ reference
    # implements recursively (Phase 2's search and the two
    # path-reconstruction routines) is implemented here with an explicit
    # stack instead, "so that long paths and cycles do not exceed Python's
    # recursion limit." This test exercises that claim
    # directly, at a size well beyond Python's default recursion limit,
    # rather than relying on it never being contradicted by coincidence in
    # the denser/more-balanced large-graph tests above.
    #
    # max_weight_matching / brute force are *not* used as oracles here --
    # max_weight_matching is O(n**3) and infeasible at this size. Instead,
    # the matching number of a path or cycle is a simple textbook closed
    # form (floor(n / 2) in both cases), independent of any algorithm.

    def test_long_path_does_not_exceed_recursion_depth(self):
        n = 15001  # odd length, well beyond any default recursion limit
        G = nx.path_graph(n)
        got = nx.max_cardinality_matching_gabow(G)
        assert nx.is_matching(G, got)
        assert len(got) == n // 2

    def test_long_odd_cycle_does_not_exceed_recursion_depth(self):
        # Odd length forces the entire cycle to close into a single large
        # blossom, specifically stressing the blossom-traversal code paths
        # (trace_G/trace_HG and their bridge pointers) at large depth,
        # rather than just the plain grow-step chain a path exercises.
        n = 14999
        G = nx.cycle_graph(n)
        got = nx.max_cardinality_matching_gabow(G)
        assert nx.is_matching(G, got)
        assert len(got) == n // 2

    # -- Tutte-Berge deficiency formula --------------------------------------
    #
    # The Tutte-Berge formula states that the maximum matching size of any
    # graph G equals the minimum, over all S subseteq V, of
    # (n - (odd_components(G - S) - |S|)) / 2 -- a purely graph-theoretic
    # statement, independent of any matching algorithm, that gives an exact
    # answer at sizes far beyond brute force's reach, without depending on
    # any other matching implementation (unlike max_weight_matching or the
    # bipartite oracle above). Rather than search for the minimizing S in
    # general (itself a nontrivial algorithm), this test uses a graph
    # family where a specific S is provably optimal by construction.

    @staticmethod
    def _bridged_triangles(k):
        """A hub vertex joined by a single bridge edge to one designated
        vertex of each of k otherwise fully separate triangles (the hub is
        *not* itself part of any triangle -- unlike windmill_graph, where
        the hub is a shared triangle vertex, which turns out to make every
        hub-minus-triangle remnant a 2-vertex *even* piece instead of an
        odd one, and was the source of an earlier miscalculation caught
        while writing this test; see the git history of this test for that
        first, incorrect attempt).
        """
        G = nx.Graph()
        for i in range(k):
            a, b, c = f"a{i}", f"b{i}", f"c{i}"
            G.add_edges_from([(a, b), (b, c), (c, a), ("hub", a)])
        return G

    @pytest.mark.parametrize("k", [2, 3, 5, 10, 25])
    def test_tutte_berge_bridged_triangles(self, k):
        """Removing S = {hub} from _bridged_triangles(k) leaves k fully
        separate triangles (the hub was not part of any of them, only
        bridged to one vertex of each), each its own odd (size-3)
        component: n = 3k + 1, odd_components(G - {hub}) = k, giving
        deficiency k - 1 and matching size (n - (k - 1)) / 2 = k + 1.

        S = {hub} is optimal (or tied for optimal): additionally removing
        any single triangle vertex v from S turns that triangle's other two
        vertices into one *even* (size-2) component instead of odd, so the
        odd-component count drops by 1 while |S| grows by 1 -- deficiency
        drops by 2 for every such enlargement. Not removing the hub at all
        leaves every triangle connected to it (directly or, for the
        triangle whose bridge vertex was removed, not at all, but then that
        triangle's own two remaining vertices are only connected to each
        other) -- in every case checked here (and confirmed by an
        exhaustive search over all S for k = 2, 3, 4 during development)
        no alternative S exceeds deficiency k - 1.

        This construction was verified independently (by exhaustive search
        over every S, not just the claimed one, for small k) before use
        here, precisely because a first attempt at this test (using
        windmill_graph) turned out to rest on a miscounted node total and
        was caught by this very cross-validation failing.
        """
        G = self._bridged_triangles(k)
        expected = _tutte_berge_bound(G, {"hub"})
        assert expected == k + 1  # closed form, as derived in the docstring
        self._check(G, expected_size=expected)

    # -- named graphs with published matching numbers ------------------------
    #
    # Fast, low-maintenance sanity anchors: well-known graphs whose matching
    # number is a documented fact of graph theory, independent of and
    # predating any implementation in this library.

    @pytest.mark.parametrize(
        "G, expected_size, source",
        [
            (
                nx.petersen_graph(),
                5,
                # 10 vertices; a classical corollary of Petersen's theorem
                # (every bridgeless cubic graph has a perfect matching) is
                # that the Petersen graph itself has a perfect matching.
                "Petersen graph has a perfect matching (Petersen's theorem)",
            ),
            (
                nx.hypercube_graph(4),
                8,
                # 16 vertices; hypercube graphs Q_d are bipartite and
                # well known to always have a perfect matching (e.g. pair
                # each vertex with the one differing in bit 0).
                "4-dimensional hypercube graph has a perfect matching",
            ),
            (
                nx.desargues_graph(),
                10,
                # 20 vertices; a vertex-transitive (bipartite) cubic graph,
                # hence -- like every vertex-transitive graph of positive
                # degree -- has a perfect matching.
                "Desargues graph has a perfect matching (vertex-transitive)",
            ),
        ],
        ids=["petersen", "hypercube_4d", "desargues"],
    )
    def test_named_graphs_with_documented_matching_number(
        self, G, expected_size, source
    ):
        assert G.number_of_nodes() == 2 * expected_size  # sanity: perfect matching
        got = self._check(G)
        assert len(got) == expected_size, source

    # -- stale Delta-bucket-entry regression ---------------------------------

    def test_stale_bucket_entry_minimal_example(self):
        """Regression test for a correctness bug: a stale Delta-bucket
        entry could be popped and treated as currently tight without
        rechecking its tightness, causing a spurious augmenting-path
        detection that stopped the search one augmentation early (via the
        `gained == 0` guard).

        Minimal example: a 7-cycle 0-2-7-12-4-1-13-0 plus a path 1-5-8-16
        attached at node 1 (10 nodes, 10 edges). With a LIFO bucket order
        and no tightness recheck, max_cardinality_matching_gabow returned
        4 edges here (with nodes inserted in ascending order specifically)
        while the true maximum is 5, found by max_weight_matching.
        """
        G = nx.Graph()
        G.add_nodes_from(sorted({0, 2, 7, 12, 4, 1, 13, 5, 8, 16}))  # ascending order
        G.add_edges_from(
            [
                (0, 2),
                (2, 7),
                (7, 12),
                (12, 4),
                (4, 1),
                (1, 13),
                (13, 0),  # 7-cycle
                (1, 5),
                (5, 8),
                (8, 16),  # path attached at node 1
            ]
        )
        self._check(G, expected_size=5)

    @pytest.mark.parametrize("seed", range(12))
    @pytest.mark.parametrize("order", ["ascending", "descending", "random"])
    @pytest.mark.parametrize("greedy", [True, False])
    def test_stale_bucket_entry_randomized(self, seed, order, greedy):
        """Broader regression coverage for the same bug: random graphs,
        several node insertion orders (the bug was order-sensitive -- it
        depends on which vertex a stale entry's prediction was computed
        against), and both greedy_init settings, checked against
        max_weight_matching directly (not just via self._check, so the
        specific (order, greedy) combination under test is unambiguous).
        """
        rng = random.Random(seed)
        n = rng.randint(6, 40)
        max_m = n * (n - 1) // 2
        m = max(n - 1, min(max_m, int(rng.choice([0.15, 0.3, 0.5, 0.7, 0.9]) * max_m)))
        base = nx.gnm_random_graph(n, m, seed=seed)
        nodes = list(base.nodes())
        if order == "ascending":
            ordered_nodes = sorted(nodes)
        elif order == "descending":
            ordered_nodes = sorted(nodes, reverse=True)
        else:
            ordered_nodes = nodes[:]
            rng.shuffle(ordered_nodes)

        G = nx.Graph()
        G.add_nodes_from(ordered_nodes)
        G.add_edges_from(base.edges())

        got = _max_cardinality_matching_gabow(G, greedy_init=greedy)
        assert nx.is_matching(G, got)
        ref = nx.max_weight_matching(G, maxcardinality=True)
        assert len(got) == len(ref)

    # -- FIFO order of the Delta-bucket queue ---------------------------------
    #
    # The 52 cases on which the old port (LIFO bucket queue, no tightness
    # recheck) returned a matching one edge too small, found by a 120,000-run
    # random search (20,000 graphs x 3 node orders x greedy on/off). Each is
    # (n, m, seed, greedy, order): the graph is gnm_random_graph(n, m, seed)
    # with its nodes inserted in `order` -- "ascending", "descending", or an
    # explicit node list for the random-order cases.
    _STALE_BUCKET_KNOWN_CASES: ClassVar[list] = [
        (
            24,
            41,
            1610170999,
            True,
            [
                10,
                17,
                14,
                6,
                8,
                5,
                1,
                4,
                15,
                18,
                0,
                12,
                22,
                19,
                7,
                20,
                2,
                9,
                21,
                11,
                3,
                13,
                16,
                23,
            ],
        ),
        (
            24,
            41,
            1610170999,
            False,
            [
                10,
                17,
                14,
                6,
                8,
                5,
                1,
                4,
                15,
                18,
                0,
                12,
                22,
                19,
                7,
                20,
                2,
                9,
                21,
                11,
                3,
                13,
                16,
                23,
            ],
        ),
        (22, 34, 1222386959, True, "descending"),
        (22, 34, 1222386959, False, "descending"),
        (21, 31, 698249708, True, "ascending"),
        (21, 31, 698249708, False, "ascending"),
        (
            23,
            37,
            257640267,
            True,
            [
                17,
                20,
                6,
                1,
                19,
                5,
                18,
                22,
                14,
                8,
                15,
                0,
                3,
                9,
                12,
                4,
                21,
                13,
                7,
                10,
                2,
                16,
                11,
            ],
        ),
        (
            23,
            37,
            257640267,
            False,
            [
                17,
                20,
                6,
                1,
                19,
                5,
                18,
                22,
                14,
                8,
                15,
                0,
                3,
                9,
                12,
                4,
                21,
                13,
                7,
                10,
                2,
                16,
                11,
            ],
        ),
        (16, 36, 4708868, True, "descending"),
        (16, 36, 4708868, False, "descending"),
        (20, 28, 735854822, True, "descending"),
        (20, 28, 735854822, False, "descending"),
        (
            18,
            22,
            1236971115,
            True,
            [6, 15, 5, 11, 14, 0, 10, 16, 3, 8, 12, 4, 9, 13, 1, 17, 7, 2],
        ),
        (
            18,
            22,
            1236971115,
            False,
            [6, 15, 5, 11, 14, 0, 10, 16, 3, 8, 12, 4, 9, 13, 1, 17, 7, 2],
        ),
        (22, 34, 1287953577, True, "ascending"),
        (22, 34, 1287953577, False, "ascending"),
        (22, 34, 1287953577, True, "descending"),
        (22, 34, 1287953577, False, "descending"),
        (37, 99, 2111011528, True, "descending"),
        (37, 99, 2111011528, False, "descending"),
        (24, 41, 474297608, True, "descending"),
        (24, 41, 474297608, False, "descending"),
        (19, 25, 1931844623, True, "descending"),
        (19, 25, 1931844623, False, "descending"),
        (26, 48, 1834636960, True, "ascending"),
        (26, 48, 1834636960, False, "ascending"),
        (
            26,
            48,
            859079145,
            True,
            [
                20,
                15,
                22,
                24,
                3,
                12,
                2,
                17,
                10,
                6,
                8,
                7,
                16,
                19,
                0,
                9,
                18,
                5,
                25,
                13,
                14,
                1,
                21,
                4,
                23,
                11,
            ],
        ),
        (
            26,
            48,
            859079145,
            False,
            [
                20,
                15,
                22,
                24,
                3,
                12,
                2,
                17,
                10,
                6,
                8,
                7,
                16,
                19,
                0,
                9,
                18,
                5,
                25,
                13,
                14,
                1,
                21,
                4,
                23,
                11,
            ],
        ),
        (14, 27, 345540354, True, "descending"),
        (14, 27, 345540354, False, "descending"),
        (
            34,
            84,
            1282650395,
            True,
            [
                28,
                23,
                7,
                22,
                15,
                14,
                21,
                19,
                13,
                32,
                10,
                3,
                25,
                33,
                8,
                6,
                1,
                30,
                4,
                11,
                24,
                20,
                16,
                27,
                2,
                9,
                5,
                31,
                17,
                29,
                26,
                12,
                0,
                18,
            ],
        ),
        (
            34,
            84,
            1282650395,
            False,
            [
                28,
                23,
                7,
                22,
                15,
                14,
                21,
                19,
                13,
                32,
                10,
                3,
                25,
                33,
                8,
                6,
                1,
                30,
                4,
                11,
                24,
                20,
                16,
                27,
                2,
                9,
                5,
                31,
                17,
                29,
                26,
                12,
                0,
                18,
            ],
        ),
        (
            26,
            48,
            1596983146,
            True,
            [
                9,
                22,
                21,
                6,
                12,
                17,
                13,
                4,
                20,
                25,
                19,
                0,
                5,
                18,
                15,
                2,
                16,
                1,
                3,
                23,
                10,
                14,
                24,
                11,
                8,
                7,
            ],
        ),
        (
            26,
            48,
            1596983146,
            False,
            [
                9,
                22,
                21,
                6,
                12,
                17,
                13,
                4,
                20,
                25,
                19,
                0,
                5,
                18,
                15,
                2,
                16,
                1,
                3,
                23,
                10,
                14,
                24,
                11,
                8,
                7,
            ],
        ),
        (30, 65, 473375409, True, "ascending"),
        (30, 65, 473375409, False, "ascending"),
        (16, 18, 1960764622, True, "descending"),
        (16, 18, 1960764622, False, "descending"),
        (34, 84, 2050894416, True, "ascending"),
        (34, 84, 2050894416, False, "ascending"),
        (34, 84, 1366933897, True, "descending"),
        (34, 84, 1366933897, False, "descending"),
        (22, 34, 800688726, True, "ascending"),
        (22, 34, 800688726, False, "ascending"),
        (24, 41, 1945769490, True, "descending"),
        (24, 41, 1945769490, False, "descending"),
        (28, 56, 1281764385, True, "descending"),
        (28, 56, 1281764385, False, "descending"),
        (16, 18, 1960246407, True, "ascending"),
        (16, 18, 1960246407, False, "ascending"),
        (27, 52, 598918282, True, "ascending"),
        (27, 52, 598918282, False, "ascending"),
    ]

    @staticmethod
    def _ordered_gnm(n, m, seed, order):
        base = nx.gnm_random_graph(n, m, seed=seed)
        if order == "ascending":
            nodes = sorted(base)
        elif order == "descending":
            nodes = sorted(base, reverse=True)
        else:
            nodes = order
        G = nx.Graph()
        G.add_nodes_from(nodes)
        G.add_edges_from(base.edges())
        return G

    def _assert_no_stale_entries(self, G, greedy):
        stats = {}
        got = _max_cardinality_matching_gabow(G, greedy_init=greedy, stats=stats)
        assert nx.is_matching(G, got)
        assert len(got) == len(nx.max_weight_matching(G, maxcardinality=True))
        assert stats["stale_bucket_entries"] == 0

    @pytest.mark.parametrize(
        ("n", "m", "seed", "greedy", "order"), _STALE_BUCKET_KNOWN_CASES
    )
    def test_fifo_bucket_order_no_stale_entries_known_cases(
        self, n, m, seed, greedy, order
    ):
        """Pins the FIFO order of the Delta-bucket queue (as in the C++
        reference, GabowBeautified.h, whose LEDA list::pop removes the first
        element). With FIFO, no popped entry fails the EVEN-branch tightness
        recheck on these 52 cases; with a LIFO order the recheck is what
        keeps the result correct, and it skips stale entries. The
        stale-bucket tests above pass with either change alone, so without this
        test a return to LIFO order would go unnoticed.
        """
        G = self._ordered_gnm(n, m, seed, order)
        assert G.number_of_edges() == m
        self._assert_no_stale_entries(G, greedy)

    @pytest.mark.parametrize("seed", range(8))
    @pytest.mark.parametrize("order", ["ascending", "descending"])
    @pytest.mark.parametrize("greedy", [True, False])
    def test_fifo_bucket_order_no_stale_entries_random(self, seed, order, greedy):
        """Same check as above on a few random graphs of mixed density."""
        rng = random.Random(seed)
        n = rng.randint(10, 60)
        max_m = n * (n - 1) // 2
        m = max(n - 1, int(rng.choice([0.1, 0.3, 0.6]) * max_m))
        G = self._ordered_gnm(n, m, seed, order)
        self._assert_no_stale_entries(G, greedy)

    # -- Phase 1 climb: O(1) different-tree test ------------------------------

    @staticmethod
    def _broom(L, k):
        """Two "brooms": from each free root a matched path of length 2L ends
        in an even vertex with k pendant matched edges; K_{k,k} joins the
        leaves of the two brooms. Returns (G, intended starting matching).

        The matched edges are added first, so that the greedy start (each
        unmatched node, in insertion order, takes its first unmatched
        neighbor) reproduces exactly that matching.
        """
        M = {}
        matched, other = [], []

        def tree(tag):
            prev = (tag, "r")
            for j in range(L):
                o, e = (tag, "o", j), (tag, "e", j)
                other.append((prev, o))
                matched.append((o, e))
                prev = e
            leaves = []
            for j in range(k):
                a, b = (tag, "a", j), (tag, "b", j)
                other.append((prev, a))
                matched.append((a, b))
                leaves.append(b)
            return leaves

        A, B = tree("A"), tree("B")
        other.extend((x, y) for x in A for y in B)
        for u, v in matched:
            M[u], M[v] = v, u
        G = nx.Graph()
        G.add_edges_from(matched)
        G.add_edges_from(other)
        return G, M

    @staticmethod
    def _greedy_start(G):
        """The greedy start used by max_cardinality_matching_gabow."""
        mate = {}
        for v in G:
            if v in mate:
                continue
            for u in G[v]:
                if u != v and u not in mate:
                    mate[v], mate[u] = u, v
                    break
        return mate

    @pytest.mark.parametrize("L", [10, 20, 40])
    def test_broom_no_cross_tree_climb(self, L):
        """After the first augmenting path, Phase 1 keeps draining the
        bucket; on this family that pops Theta(k^2) tight edges between the
        two search trees, each Theta(L) deep. Walking up both trees for
        each of them (as GabowBeautified.h does) costs Theta(m * L) steps in
        one iteration. Different trees are recognized in O(1) by their
        roots, so the walk only happens for blossoms: at most n steps per
        iteration (and none here)."""
        G, M = self._broom(L, L)
        assert self._greedy_start(G) == M
        stats = {}
        got = _max_cardinality_matching_gabow(G, stats=stats)
        assert nx.is_matching(G, got)
        assert len(got) == len(nx.max_weight_matching(G, maxcardinality=True))
        assert max(stats["climb_steps"]) <= G.number_of_nodes()
        assert sum(stats["climb_steps"]) <= G.number_of_edges()

    @pytest.mark.parametrize("seed", range(10))
    def test_blossom_climb_at_most_n_per_iteration(self, seed):
        """Each climb takes at most as many steps as blossoms it merges, and
        a search merges at most n - 1 times, so the climb costs at most n
        steps per iteration."""
        G = nx.gnm_random_graph(60, 150, seed=seed)
        stats = {}
        _max_cardinality_matching_gabow(G, greedy_init=False, stats=stats)
        for steps in stats["climb_steps"]:
            assert steps <= G.number_of_nodes()

    def test_part1_augmenting_path_length_strictly_increases(self):
        """Hopcroft-Karp lemma: across the successful iterations of one
        run (each of which finds a maximal set of vertex-disjoint SHORTEST
        augmenting paths and augments along all of them), the shortest
        augmenting path length must strictly increase from iteration to
        iteration. The length found in an iteration is 2*Delta - 1, where
        Delta is the dual-adjustment level at which Phase 1 stopped.
        """
        for seed in range(15):
            G = nx.gnm_random_graph(40, 70, seed=seed)
            stats = {}
            _max_cardinality_matching_gabow(G, greedy_init=False, stats=stats)
            lengths = [length for length, gained in stats["iterations"] if gained > 0]
            assert len(lengths) >= 1, f"seed={seed}: no successful iteration found"
            assert all(length % 2 == 1 for length in lengths), (
                f"seed={seed}: augmenting path length must be odd, got {lengths}"
            )
            assert all(lengths[i] < lengths[i + 1] for i in range(len(lengths) - 1)), (
                f"seed={seed}: augmenting path lengths not strictly increasing: {lengths}"
            )
