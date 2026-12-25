import pytest

import networkx as nx
from networkx.algorithms.approximation.steinertree import (
    _build_strict_steiner_tree,
    _remove_nonterminal_leaves,
    directed_steiner_tree,
    metric_closure,
    steiner_tree,
)
from networkx.utils import edges_equal


@pytest.mark.parametrize("meth", ["mehlhorn", "kou"])
@pytest.mark.parametrize("term", ([], [0]))
def test_single_terminal_raises(meth, term):
    G = nx.path_graph(3)
    with pytest.raises(ValueError, match=".*not well defined"):
        nx.approximation.steiner_tree(G, terminal_nodes=term, method=meth)


@pytest.fixture(params=["kou", "mehlhorn"])
def method(request):
    return request.param


class TestSteinerTree:
    @classmethod
    def setup_class(cls):
        G1 = nx.Graph()
        G1.add_edge(1, 2, weight=10)
        G1.add_edge(2, 3, weight=10)
        G1.add_edge(3, 4, weight=10)
        G1.add_edge(4, 5, weight=10)
        G1.add_edge(5, 6, weight=10)
        G1.add_edge(2, 7, weight=1)
        G1.add_edge(7, 5, weight=1)

        G2 = nx.Graph()
        G2.add_edge(0, 5, weight=6)
        G2.add_edge(1, 2, weight=2)
        G2.add_edge(1, 5, weight=3)
        G2.add_edge(2, 4, weight=4)
        G2.add_edge(3, 5, weight=5)
        G2.add_edge(4, 5, weight=1)

        G3 = nx.Graph()
        G3.add_edge(1, 2, weight=8)
        G3.add_edge(1, 9, weight=3)
        G3.add_edge(1, 8, weight=6)
        G3.add_edge(1, 10, weight=2)
        G3.add_edge(1, 14, weight=3)
        G3.add_edge(2, 3, weight=6)
        G3.add_edge(3, 4, weight=3)
        G3.add_edge(3, 10, weight=2)
        G3.add_edge(3, 11, weight=1)
        G3.add_edge(4, 5, weight=1)
        G3.add_edge(4, 11, weight=1)
        G3.add_edge(5, 6, weight=4)
        G3.add_edge(5, 11, weight=2)
        G3.add_edge(5, 12, weight=1)
        G3.add_edge(5, 13, weight=3)
        G3.add_edge(6, 7, weight=2)
        G3.add_edge(6, 12, weight=3)
        G3.add_edge(6, 13, weight=1)
        G3.add_edge(7, 8, weight=3)
        G3.add_edge(7, 9, weight=3)
        G3.add_edge(7, 11, weight=5)
        G3.add_edge(7, 13, weight=2)
        G3.add_edge(7, 14, weight=4)
        G3.add_edge(8, 9, weight=2)
        G3.add_edge(9, 14, weight=1)
        G3.add_edge(10, 11, weight=2)
        G3.add_edge(10, 14, weight=1)
        G3.add_edge(11, 12, weight=1)
        G3.add_edge(11, 14, weight=7)
        G3.add_edge(12, 14, weight=3)
        G3.add_edge(12, 15, weight=1)
        G3.add_edge(13, 14, weight=4)
        G3.add_edge(13, 15, weight=1)
        G3.add_edge(14, 15, weight=2)

        G4 = nx.Graph()
        G4.add_edge(0, 2, my_weight=2)
        G4.add_edge(0, 1, my_weight=0.1)
        G4.add_edge(1, 2, my_weight=0.1)
        G4.add_edge(2, 3, my_weight=1)
        G4.add_edge(2, 4)

        cls.G1 = G1
        cls.G2 = G2
        cls.G3 = G3
        cls.G4 = G4

        cls.G1_term_nodes = [1, 2, 3, 4, 5]
        cls.G2_term_nodes = [0, 2, 3]
        cls.G3_term_nodes = [1, 3, 5, 6, 8, 10, 11, 12, 13]
        cls.G4_term_nodes = [0, 3, 4]

    def test_connected_metric_closure(self):
        G = self.G1.copy()
        G.add_node(100)
        with pytest.raises(nx.NetworkXError):
            with pytest.deprecated_call():
                metric_closure(G)

    def test_metric_closure(self):
        with pytest.deprecated_call():
            M = metric_closure(self.G1)
        mc = [
            (1, 2, {"distance": 10, "path": [1, 2]}),
            (1, 3, {"distance": 20, "path": [1, 2, 3]}),
            (1, 4, {"distance": 22, "path": [1, 2, 7, 5, 4]}),
            (1, 5, {"distance": 12, "path": [1, 2, 7, 5]}),
            (1, 6, {"distance": 22, "path": [1, 2, 7, 5, 6]}),
            (1, 7, {"distance": 11, "path": [1, 2, 7]}),
            (2, 3, {"distance": 10, "path": [2, 3]}),
            (2, 4, {"distance": 12, "path": [2, 7, 5, 4]}),
            (2, 5, {"distance": 2, "path": [2, 7, 5]}),
            (2, 6, {"distance": 12, "path": [2, 7, 5, 6]}),
            (2, 7, {"distance": 1, "path": [2, 7]}),
            (3, 4, {"distance": 10, "path": [3, 4]}),
            (3, 5, {"distance": 12, "path": [3, 2, 7, 5]}),
            (3, 6, {"distance": 22, "path": [3, 2, 7, 5, 6]}),
            (3, 7, {"distance": 11, "path": [3, 2, 7]}),
            (4, 5, {"distance": 10, "path": [4, 5]}),
            (4, 6, {"distance": 20, "path": [4, 5, 6]}),
            (4, 7, {"distance": 11, "path": [4, 5, 7]}),
            (5, 6, {"distance": 10, "path": [5, 6]}),
            (5, 7, {"distance": 1, "path": [5, 7]}),
            (6, 7, {"distance": 11, "path": [6, 5, 7]}),
        ]
        assert edges_equal(list(M.edges(data=True)), mc)

    def test_steiner_tree(self, method):
        valid_steiner_trees = [
            [
                [
                    (1, 2, {"weight": 10}),
                    (2, 3, {"weight": 10}),
                    (2, 7, {"weight": 1}),
                    (3, 4, {"weight": 10}),
                    (5, 7, {"weight": 1}),
                ],
                [
                    (1, 2, {"weight": 10}),
                    (2, 7, {"weight": 1}),
                    (3, 4, {"weight": 10}),
                    (4, 5, {"weight": 10}),
                    (5, 7, {"weight": 1}),
                ],
                [
                    (1, 2, {"weight": 10}),
                    (2, 3, {"weight": 10}),
                    (2, 7, {"weight": 1}),
                    (4, 5, {"weight": 10}),
                    (5, 7, {"weight": 1}),
                ],
            ],
            [
                [
                    (0, 5, {"weight": 6}),
                    (1, 2, {"weight": 2}),
                    (1, 5, {"weight": 3}),
                    (3, 5, {"weight": 5}),
                ],
                [
                    (0, 5, {"weight": 6}),
                    (4, 2, {"weight": 4}),
                    (4, 5, {"weight": 1}),
                    (3, 5, {"weight": 5}),
                ],
            ],
            [
                [
                    (1, 10, {"weight": 2}),
                    (3, 10, {"weight": 2}),
                    (3, 11, {"weight": 1}),
                    (5, 12, {"weight": 1}),
                    (6, 13, {"weight": 1}),
                    (8, 9, {"weight": 2}),
                    (9, 14, {"weight": 1}),
                    (10, 14, {"weight": 1}),
                    (11, 12, {"weight": 1}),
                    (12, 15, {"weight": 1}),
                    (13, 15, {"weight": 1}),
                ]
            ],
        ]
        for G, term_nodes, valid_trees in zip(
            [self.G1, self.G2, self.G3],
            [self.G1_term_nodes, self.G2_term_nodes, self.G3_term_nodes],
            valid_steiner_trees,
        ):
            S = steiner_tree(G, term_nodes, method=method)
            assert any(
                edges_equal(list(S.edges(data=True)), valid_tree)
                for valid_tree in valid_trees
            )

    def test_multigraph_steiner_tree(self, method):
        G = nx.MultiGraph()
        G.add_edges_from(
            [
                (1, 2, 0, {"weight": 1}),
                (2, 3, 0, {"weight": 999}),
                (2, 3, 1, {"weight": 1}),
                (3, 4, 0, {"weight": 1}),
                (3, 5, 0, {"weight": 1}),
            ]
        )
        terminal_nodes = [2, 4, 5]
        expected_edges = [
            (2, 3, 1, {"weight": 1}),  # edge with key 1 has lower weight
            (3, 4, 0, {"weight": 1}),
            (3, 5, 0, {"weight": 1}),
        ]
        S = steiner_tree(G, terminal_nodes, method=method)
        assert edges_equal(S.edges(data=True, keys=True), expected_edges)

    def test_remove_nonterminal_leaves(self):
        G = nx.path_graph(10)
        _remove_nonterminal_leaves(G, [4, 5, 6])

        assert list(G) == [4, 5, 6]  # only the terminal nodes are left

    @pytest.mark.parametrize(
        ("weight", "expected_edges"),
        [
            (
                None,
                [
                    (0, 2, {"my_weight": 2}),
                    (2, 3, {"my_weight": 1}),
                    (2, 4, {}),
                ],
            ),
            (
                "my_weight",
                [
                    (0, 1, {"my_weight": 0.1}),
                    (1, 2, {"my_weight": 0.1}),
                    (2, 3, {"my_weight": 1}),
                    (2, 4, {}),
                ],
            ),
        ],
    )
    def test_weighted(self, method, weight, expected_edges):
        G = self.G4
        terminal_nodes = self.G4_term_nodes

        S = steiner_tree(G, terminal_nodes, method=method, weight=weight)
        assert edges_equal(list(S.edges(data=True)), expected_edges)


def test_steiner_tree_weight_attribute(method):
    G = nx.star_graph(4)
    # Add an edge attribute that is named something other than "weight"
    nx.set_edge_attributes(G, {e: 10 for e in G.edges}, name="distance")
    H = nx.approximation.steiner_tree(G, [1, 3], method=method, weight="distance")
    assert nx.utils.edges_equal(H.edges, [(0, 1), (0, 3)])


def test_steiner_tree_multigraph_weight_attribute(method):
    G = nx.cycle_graph(3, create_using=nx.MultiGraph)
    nx.set_edge_attributes(G, {e: 10 for e in G.edges}, name="distance")
    G.add_edge(2, 0, distance=5)
    H = nx.approximation.steiner_tree(G, list(G), method=method, weight="distance")
    assert len(H.edges) == 2 and H.has_edge(2, 0, key=1)
    assert sum(dist for *_, dist in H.edges(data="distance")) == 15


@pytest.mark.parametrize("method", (None, "mehlhorn", "kou"))
def test_steiner_tree_methods(method):
    G = nx.star_graph(4)
    expected = nx.Graph([(0, 1), (0, 3)])
    st = nx.approximation.steiner_tree(G, [1, 3], method=method)
    assert nx.utils.edges_equal(st.edges, expected.edges)


def test_steiner_tree_method_invalid():
    G = nx.star_graph(4)
    with pytest.raises(
        ValueError, match="invalid_method is not a valid choice for an algorithm."
    ):
        nx.approximation.steiner_tree(G, terminal_nodes=[1, 3], method="invalid_method")


def test_steiner_tree_remove_non_terminal_leaves_self_loop_edges():
    # To verify that the last step of the steiner tree approximation
    # behaves in the case where a non-terminal leaf has a self loop edge
    G = nx.path_graph(10)

    # Add self loops to the terminal nodes
    G.add_edges_from([(2, 2), (3, 3), (4, 4), (7, 7), (8, 8)])

    # Remove non-terminal leaves
    _remove_nonterminal_leaves(G, [4, 5, 6, 7])

    # The terminal nodes should be left
    assert list(G) == [4, 5, 6, 7]  # only the terminal nodes are left


def test_steiner_tree_non_terminal_leaves_multigraph_self_loop_edges():
    # To verify that the last step of the steiner tree approximation
    # behaves in the case where a non-terminal leaf has a self loop edge
    G = nx.MultiGraph()
    G.add_edges_from([(i, i + 1) for i in range(10)])
    G.add_edges_from([(2, 2), (3, 3), (4, 4), (4, 4), (7, 7)])

    # Remove non-terminal leaves
    _remove_nonterminal_leaves(G, [4, 5, 6, 7])

    # Only the terminal nodes should be left
    assert list(G) == [4, 5, 6, 7]


class TestDirectedSteinerTree:
    @classmethod
    def setup_class(cls):
        G1 = nx.DiGraph()
        G1.add_edge(0, 1, weight=1)
        G1.add_edge(0, 2, weight=2)
        G1.add_edge(2, 1, weight=0.5)
        G1.add_node(3)

        G2 = nx.DiGraph()
        G2.add_edge(0, 2, weight=1)
        G2.add_edge(2, 1, weight=1)

        G3 = nx.MultiDiGraph()
        G3.add_edge(1, 2, w=1)
        G3.add_edge(2, 3, w=3)
        G3.add_edge(1, 2, w=7)
        G3.add_edge(1, 2, w=2)

        cls.G1 = G1
        cls.G2 = G2
        cls.G3 = G3

    def test_undirected_graph_raises(self):
        G = nx.Graph()
        G.add_edge(0, 1, weight=1)
        with pytest.raises(nx.NetworkXNotImplemented):
            directed_steiner_tree(G, 0, {1})

    def test_invaild_root(self):
        with pytest.raises(nx.NetworkXError):
            directed_steiner_tree(self.G1, 5, {1})

    def test_invaild_terminals(self):
        with pytest.raises(nx.NetworkXUnfeasible):
            directed_steiner_tree(self.G1, 0, {})

    @pytest.mark.parametrize(
        "levels, expected_exception",
        [
            (None, None),
            (float("inf"), TypeError),
            (999999, nx.NetworkXError),
            (0, nx.NetworkXError),
            (-5, nx.NetworkXError),
        ],
    )
    def test_levels_values(self, levels, expected_exception):
        if expected_exception is not None:
            with pytest.raises(expected_exception):
                directed_steiner_tree(self.G2, 0, {1}, levels=levels)
        else:
            H = directed_steiner_tree(self.G2, 0, {1}, levels=levels)
            assert set(H.nodes) == {0, 2, 1}
            assert nx.utils.edges_equal(H.edges, [(0, 2), (2, 1)])
            assert len(H.edges) == 2
            assert nx.is_arborescence(H)

    @pytest.mark.parametrize(
        "min_terminals, should_raise", [(-1, True), (0, True), (2, True), (1, False)]
    )
    def test_min_terminals_values(self, min_terminals, should_raise):
        if should_raise:
            with pytest.raises(nx.NetworkXError):
                directed_steiner_tree(self.G2, 0, {1}, min_terminals=min_terminals)
        else:
            H = directed_steiner_tree(self.G2, 0, {1}, min_terminals=min_terminals)
            assert set(H.nodes) == {0, 2, 1}
            assert nx.utils.edges_equal(H.edges, [(0, 2), (2, 1)])
            assert len(H.edges) == 2
            assert nx.is_arborescence(H)

    def test_no_reachable_nodes(self):
        with pytest.raises(nx.NetworkXUnfeasible):
            directed_steiner_tree(self.G1, 0, {3})

    def test_basic_single_terminal(self):
        H = directed_steiner_tree(self.G1, 0, {1})
        assert set(H.nodes) == {0, 1}
        assert nx.utils.edges_equal(H.edges, [(0, 1)])
        assert len(H.edges) == 1
        assert nx.is_arborescence(H)

    def test_multiple_terminals(self):
        H = directed_steiner_tree(self.G1, 0, {1, 2})
        assert set(H.nodes) == {0, 1, 2}
        assert nx.utils.edges_equal(H.edges, [(0, 1), (0, 2)])
        assert len(H.edges) == 2
        assert nx.is_arborescence(H)

    def test_cannot_cover_min_terminals_raises(self):
        with pytest.raises(nx.NetworkXError):
            directed_steiner_tree(self.G2, 0, {1, 2, 3, 4}, min_terminals=4)

    def test_multidigraph_missing_weight(self):
        H = directed_steiner_tree(
            self.G3, 1, {2, 3}, min_terminals=2, levels=2, weight="weight"
        )
        assert set(H.nodes) == {1, 2, 3}
        assert nx.utils.edges_equal(H.edges, [(1, 2), (2, 3)])
        assert len(H.edges) == 2
        assert nx.is_arborescence(H)

    def test_multidigraph_custom_weight_key(self):
        H = directed_steiner_tree(
            self.G3, 1, {2, 3}, min_terminals=2, levels=2, weight="w"
        )
        assert set(H.nodes) == {1, 2, 3}
        assert nx.utils.edges_equal(H.edges, [(1, 2), (2, 3)])
        assert len(H.edges) == 2
        assert nx.is_arborescence(H)

    def test_predecessor_tie_mixed_types(self):
        G_expanded = nx.DiGraph()
        G_expanded.add_edge(0, "a", weight=1)
        G_expanded.add_edge(0, 1, weight=1)
        G_expanded.add_edge("a", 3, weight=1)
        G_expanded.add_edge(1, 3, weight=1)

        pred = {
            "a": [0],
            1: [0],
            3: ["a", 1],
        }

        H = _build_strict_steiner_tree(
            G_expanded=G_expanded,
            root=0,
            covered={3},
            pred=pred,
            terminals={3},
        )

        assert set(H.nodes) == {0, "a", 3}
        assert nx.utils.edges_equal(H.edges, [(0, "a"), ("a", 3)])
        assert len(H.edges) == 2
        assert nx.is_arborescence(H)

    def test_root_in_terminals_raises(self):
        G = nx.DiGraph()
        G.add_weighted_edges_from(
            [
                (0, 1, 1),
                (0, 2, 1),
                (1, 3, 1),
                (2, 4, 1),
            ]
        )

        msg = "root must not be included in terminals"
        with pytest.raises(nx.NetworkXError, match=msg):
            directed_steiner_tree(G, root=0, terminals={0, 3, 4})
