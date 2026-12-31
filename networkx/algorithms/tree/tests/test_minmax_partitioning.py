"""Tests for min-max and max-min tree partitioning."""

import itertools
import math
import random
from decimal import Decimal
from fractions import Fraction

import pytest

import networkx as nx

# (function, the part weight it optimizes, the direction it optimizes it in)
min_max = (nx.min_max_tree_partition, max, min)
max_min = (nx.max_min_tree_partition, min, max)
both = pytest.mark.parametrize("func, worst, best", [min_max, max_min])


def part_weights(T, parts, node_weight=None, edge_weight=None):
    """Part weights, computed independently of the code under test."""
    weights = []
    for part in parts:
        if node_weight is not None:
            w = sum(T.nodes[v].get(node_weight, 1) for v in part)
        elif edge_weight is not None:
            w = T.subgraph(part).size(weight=edge_weight)
        else:
            w = len(part)
        weights.append(w)
    return weights


def check_partition(T, parts, q):
    """`parts` are `q` connected frozensets that partition the nodes of `T`."""
    assert len(parts) == q
    assert all(isinstance(part, frozenset) for part in parts)
    assert sum(map(len, parts)) == len(T)
    assert set().union(*parts) == set(T)
    assert all(nx.is_connected(T.subgraph(part)) for part in parts)


def brute_force(T, q, worst, best, **kwargs):
    """Optimal objective value, by trying every set of ``q - 1`` cuts."""
    return best(
        worst(
            part_weights(
                T,
                nx.connected_components(nx.restricted_view(T, [], cuts)),
                **kwargs,
            )
        )
        for cuts in itertools.combinations(T.edges, q - 1)
    )


def weighted(G, weights):
    nx.set_node_attributes(G, dict(enumerate(weights)), "weight")
    return G


def caterpillar(spine, leaves):
    """A path of `spine` nodes, each with `leaves` pendant leaves."""
    G = nx.path_graph(spine)
    G.add_edges_from((v, (spine, v, i)) for v in range(spine) for i in range(leaves))
    return G


@both
class TestValidation:
    @pytest.mark.parametrize("create_using", [nx.DiGraph, nx.MultiGraph])
    def test_graph_type(self, func, worst, best, create_using):
        with pytest.raises(nx.NetworkXNotImplemented):
            func(nx.path_graph(3, create_using=create_using), 2)

    @pytest.mark.parametrize(
        "G",
        [
            nx.cycle_graph(4),
            nx.empty_graph(3),
            nx.disjoint_union_all([nx.path_graph(2)] * 2),
        ],
    )
    def test_not_a_tree(self, func, worst, best, G):
        with pytest.raises(nx.NotATree):
            func(G, 2)

    def test_null_graph(self, func, worst, best):
        with pytest.raises(nx.NetworkXPointlessConcept):
            func(nx.null_graph(), 1)

    @pytest.mark.parametrize("q", [-1, 0, 5])
    def test_q_out_of_range(self, func, worst, best, q):
        with pytest.raises(nx.NetworkXError, match="1 <= q <= 4"):
            func(nx.path_graph(4), q)

    @pytest.mark.parametrize("q", [True, 2.0, 2.5, "2"])
    def test_noninteger_q(self, func, worst, best, q):
        with pytest.raises(nx.NetworkXError, match="q must be an integer"):
            func(nx.path_graph(4), q)

    @pytest.mark.parametrize("weights", [[5e307] * 5, [1.0, 10**400, 1]])
    def test_overflow(self, func, worst, best, weights):
        G = weighted(nx.path_graph(len(weights)), weights)
        with pytest.raises(nx.NetworkXError, match="overflow"):
            func(G, 2, node_weight="weight")

    def test_intermediate_overflow(self, func, worst, best):
        # The total fits, but adding the smaller weights one at a time
        # to the largest rounds up twice and overflows.
        large = math.nextafter(math.nextafter(math.inf, 0), 0)
        small = 0.5625 * math.ulp(large)
        G = weighted(nx.path_graph(3), [small, small, large])
        with pytest.raises(nx.NetworkXError, match="overflow"):
            func(G, 2, node_weight="weight")

    def test_mutually_exclusive_weights(self, func, worst, best):
        with pytest.raises(nx.NetworkXError, match="at most one"):
            func(nx.path_graph(4), 2, node_weight="size", edge_weight="length")

    def test_numpy_complex_weight(self, func, worst, best):
        np = pytest.importorskip("numpy")
        G = weighted(nx.path_graph(3), [1, np.complex128(2 + 3j), 1])
        with pytest.raises(nx.NetworkXError, match="finite and nonnegative"):
            func(G, 2, node_weight="weight")

    @pytest.mark.parametrize(
        "bad", [-1, -0.5, math.inf, math.nan, Decimal("2.5"), None, "2", 1j, []]
    )
    def test_bad_weight(self, func, worst, best, bad):
        G = nx.path_graph(4)
        G.nodes[1]["weight"] = bad
        with pytest.raises(nx.NetworkXError, match="finite and nonnegative"):
            func(G, 2, node_weight="weight")
        G = nx.path_graph(4)
        G.edges[1, 2]["weight"] = bad
        with pytest.raises(nx.NetworkXError, match="finite and nonnegative"):
            func(G, 2, edge_weight="weight")
        # Unselected attributes are ignored.
        check_partition(G, func(G, 2), 2)
        check_partition(G, func(G, 2, node_weight="weight"), 2)


@both
@pytest.mark.parametrize(
    "G, q, expected",
    [
        # (min-max optimum, max-min optimum)
        (nx.empty_graph(1), 1, (1, 1)),
        (nx.path_graph(5), 1, (5, 5)),
        (nx.path_graph(5), 5, (1, 1)),
        # Paths split as evenly as possible.
        (nx.path_graph(7), 3, (3, 2)),
        (nx.path_graph(12), 4, (3, 3)),
        (nx.path_graph(5000), 7, (715, 714)),
        # Every cut of a star removes a single leaf.
        (nx.star_graph(6), 2, (6, 1)),
        (nx.star_graph(6), 6, (2, 1)),
        (nx.star_graph(2000), 5, (1997, 1)),
        # The best single cut of a balanced tree removes a child of the root.
        (nx.balanced_tree(2, 3), 2, (8, 7)),
        (nx.balanced_tree(3, 4), 2, (81, 40)),
        # Binomial trees split into equal binomial trees.
        (nx.binomial_tree(6), 4, (16, 16)),
        (nx.binomial_tree(7), 2, (64, 64)),
        # Caterpillars split along the spine.
        (caterpillar(8, 4), 8, (5, 5)),
        (caterpillar(8, 4), 7, (10, 5)),
        (caterpillar(100, 5), 100, (6, 6)),
        # Node weights.
        (weighted(nx.path_graph(2), [3, 7]), 2, (7, 3)),
        (weighted(nx.path_graph(4), [3, 1, 1, 3]), 2, (4, 4)),
        (weighted(nx.path_graph(5), [1, 1, 10, 1, 1]), 2, (12, 2)),
        (weighted(nx.path_graph(6), [2, 3] * 3), 3, (5, 5)),
        (weighted(nx.star_graph(3), [10, 1, 1, 1]), 2, (12, 1)),
        (weighted(nx.star_graph(3), [1, 2, 3, 6]), 3, (6, 3)),
        (weighted(nx.path_graph(4), [10**400] * 4), 2, (2 * 10**400, 2 * 10**400)),
        # A weight ratio no fixed tolerance would resolve, in ints and floats.
        (
            weighted(nx.path_graph(4), [10**100, 3, 2, 10**100]),
            2,
            (10**100 + 3, 10**100 + 2),
        ),
        (weighted(nx.path_graph(3), [1e10, 1.0, 1.0]), 2, (1e10, 2.0)),
        (weighted(nx.path_graph(6), [1e-15] * 6), 3, (2e-15, 2e-15)),
        # Zero weights.
        (weighted(nx.path_graph(4), [0, 0, 0, 0]), 3, (0, 0)),
        (weighted(nx.path_graph(5), [0, 4, 0, 4, 0]), 2, (4, 4)),
    ],
)
def test_known_optimum(func, worst, best, G, q, expected):
    parts = func(G, q, node_weight="weight")
    check_partition(G, parts, q)
    weights = part_weights(G, parts, node_weight="weight")
    assert worst(weights) == expected[func is nx.max_min_tree_partition]
    # The part that determines the objective comes first.
    assert weights == sorted(weights, reverse=worst is max)


@both
@pytest.mark.parametrize(
    "kwargs", [{}, {"node_weight": "weight"}, {"edge_weight": "weight"}]
)
@pytest.mark.parametrize("seed", range(25))
def test_random_trees_against_brute_force(func, worst, best, kwargs, seed):
    rng = random.Random(seed)
    n = rng.randint(2, 10)
    T = nx.random_labeled_tree(n, seed=seed)
    # Integer or floating-point values; some are missing and default to 1.
    choices = [[2.5, 0.1, 1.75], [0, 1, 2, 5], [1, 3, 0.5]][seed % 3]
    for data in itertools.chain(
        T.nodes.values(), (d for _, _, d in T.edges(data=True))
    ):
        if rng.random() < 0.8:
            data["weight"] = rng.choice(choices)
    q = rng.randint(1, n)

    parts = func(T, q, **kwargs)
    check_partition(T, parts, q)
    weights = part_weights(T, parts, **kwargs)
    assert worst(weights) == pytest.approx(brute_force(T, q, worst, best, **kwargs))


@both
@pytest.mark.parametrize("seed", range(3))
def test_large_random_tree(func, worst, best, seed):
    """The optimum respects bounds that hold for every partition."""
    rng = random.Random(seed)
    T = nx.random_labeled_tree(3000, seed=seed)
    nx.set_node_attributes(T, {v: rng.randint(1, 20) for v in T}, "weight")
    q = 2 + 20 * seed
    parts = func(T, q, node_weight="weight")
    check_partition(T, parts, q)
    weights = part_weights(T, parts, node_weight="weight")
    average = sum(weights) / q
    if worst is max:
        assert max(weights) >= max(average, 20)
    else:
        assert min(weights) <= average


@both
@pytest.mark.parametrize(
    "kwargs, expected",
    [
        ({}, [[0, 1, 2], [3, 4, 5]]),
        ({"node_weight": "size"}, [[0, 1, 2, 3, 4], [5]]),
        ({"edge_weight": "length"}, [[0, 1], [2, 3, 4, 5]]),
    ],
)
def test_weight_attributes(func, worst, best, kwargs, expected):
    """Only explicitly selected attributes contribute."""
    G = nx.path_graph(6)
    nx.set_node_attributes(G, dict(enumerate([1, 1, 1, 1, 1, 20])), "size")
    nx.set_edge_attributes(G, dict(zip(G.edges, [9, 3, 3, 3, 3])), "length")
    # Ignore both conventional and literal None keys unless selected.
    G.nodes[5]["weight"] = -1
    G.edges[0, 1]["weight"] = -1
    G.nodes[5][None] = -1
    G.edges[0, 1][None] = -1
    parts = func(G, 2, **kwargs)
    assert sorted(map(sorted, parts)) == expected


@both
def test_trivial_partitions(func, worst, best):
    G = weighted(nx.path_graph(3), [2.5, 1, 3])
    assert func(G, 1, node_weight="weight") == [frozenset(G)]
    parts = func(G, 3, node_weight="weight")
    order = [2, 0, 1] if worst is max else [1, 0, 2]
    assert parts == [frozenset([v]) for v in order]


@both
def test_zero_edge_weights(func, worst, best):
    """Every partition is optimal, but there must still be `q` parts."""
    G = nx.path_graph(6)
    nx.set_edge_attributes(G, 0, "weight")
    check_partition(G, func(G, 4, edge_weight="weight"), 4)


@both
@pytest.mark.parametrize("seed", range(5))
def test_numpy_integer_weights(func, worst, best, seed):
    """Fixed-width integers neither overflow nor round to floats."""
    np = pytest.importorskip("numpy")
    rng = random.Random(seed)
    T = nx.random_labeled_tree(9, seed=seed)
    exact = {v: 2**61 + rng.randint(0, 1000) for v in T}
    nx.set_node_attributes(T, {v: np.int64(w) for v, w in exact.items()}, "weight")
    parts = func(T, np.uint64(3), node_weight="weight")
    nx.set_node_attributes(T, exact, "weight")
    weights = part_weights(T, parts, node_weight="weight")
    assert worst(weights) == brute_force(T, 3, worst, best, node_weight="weight")


@both
def test_mixed_real_number_types(func, worst, best):
    """Weights of different real types are compared as floats."""
    weights = [2.5, 1, 3, Fraction(1, 2), 2]
    G = weighted(nx.path_graph(5), weights)
    parts = func(G, 2, node_weight="weight")
    assert set(parts) == {frozenset({0, 1}), frozenset({2, 3, 4})}


@both
def test_node_labels_and_keyword_graph(func, worst, best):
    """Nodes need not be sortable; the graph argument is named `T`."""
    G = nx.Graph([("a", 1), (1, (2, 3)), ((2, 3), frozenset())])
    assert set(func(T=G, q=2)) == {
        frozenset({"a", 1}),
        frozenset({(2, 3), frozenset()}),
    }
