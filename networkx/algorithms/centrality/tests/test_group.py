"""
Tests for Group Centrality Measures
"""

import itertools
from functools import partial

import pytest

import networkx as nx


class TestGroupBetweennessCentrality:
    def test_group_betweenness_single_node(self):
        """
        Group betweenness centrality for single node group
        """
        G = nx.path_graph(5)
        C = [1]
        b = nx.group_betweenness_centrality(
            G, C, weight=None, normalized=False, endpoints=False
        )
        b_answer = 3.0
        assert b == b_answer

    def test_group_betweenness_guard_against_keyerror(self):
        """
        Check for KeyErrors in D[u][v] inside group_betweenness_centrality
        """
        G = nx.path_graph(6, create_using=nx.DiGraph)
        # y_in_Dx is enforced by the loop bounds. (KeyError if not enforced)
        # Also checks v_in_Dy, y_in_Dv, x_in_Dv and v_in_Dx. Note: do not need x_in_Dy
        assert 2 == nx.group_betweenness_centrality(G, [2, 3, 4], normalized=False)

    def test_small_graph_and_group(self):
        # NScale == 0 or 1 gives trouble with denominator
        G = nx.path_graph(4)
        gbc_normed = nx.group_betweenness_centrality(G, [0, 1, 3], normalized=True)
        gbc_raw = nx.group_betweenness_centrality(G, [0, 1, 3], normalized=False)
        assert gbc_normed == gbc_raw  # both gbcs zero (Nscale = 1)

    @pytest.mark.parametrize("create_using", [nx.Graph, nx.DiGraph])
    def test_group_betweenness_with_endpoints(self, create_using):
        """
        Impact of endpoints on group betweenness centrality
        """
        G = nx.path_graph(5, create_using=create_using)
        nx.add_path(G, [3, 2, 1])  # only affects DiGraph
        C = [1]
        gbc = nx.group_betweenness_centrality(G, C, normalized=False, endpoints=False)
        assert gbc == 3
        egbc = nx.group_betweenness_centrality(G, C, normalized=False, endpoints=True)
        assert egbc == (9 if G.is_directed() else 7)

        C = [2]
        gbc = nx.group_betweenness_centrality(G, C, normalized=False, endpoints=False)
        assert gbc == (5 if G.is_directed() else 4)
        egbc = nx.group_betweenness_centrality(G, C, normalized=False, endpoints=True)
        assert egbc == (11 if G.is_directed() else 8)

    @pytest.mark.parametrize("create_using", [nx.Graph, nx.DiGraph])
    def test_group_betweenness_endpoints_normalized(self, create_using):
        G = nx.path_graph(7, create_using=create_using)
        C = [1, 3, 5]  # check group of length >2
        ans = 0.5 if G.is_directed() else 1  # for DiGraph, only one way (half) cross C
        gbc = nx.group_betweenness_centrality(G, C, normalized=True, endpoints=False)
        assert gbc == ans
        ngbc = nx.group_betweenness_centrality(G, C, normalized=True, endpoints=True)
        assert ngbc == ans

    def test_group_betweenness_normalized(self):
        """
        Group betweenness centrality for group with more than
        1 node and normalized
        """
        G = nx.path_graph(5)
        C = [1, 3]
        assert nx.group_betweenness_centrality(G, C, normalized=True) == 1

    @pytest.mark.parametrize(
        "create_using, gbc, ngbc",
        [(nx.Graph, 6, 1), (nx.DiGraph, 7, 7 / 12)],
    )
    def test_group_betweenness_normalized_connected(self, create_using, gbc, ngbc):
        """
        Normalization for group with 3 nodes
        """
        G = nx.path_graph(7, create_using=create_using)
        nx.add_path(G, [6, 5, 4])  # only affects DiGraph
        C = [1, 3, 5]
        assert nx.group_betweenness_centrality(G, C, normalized=False) == gbc
        ngbc = pytest.approx(ngbc)
        assert nx.group_betweenness_centrality(G, C, normalized=True) == ngbc
        # undirected: 4*3/2=6 nongroup node-pairs, 6 reachable through C. 6/6=1
        # directed: 4*2=12 nongroup node-pairs, 7 of them through C. 7/12=0.58333

    @pytest.mark.parametrize(
        "create_using, gbc, ngbc",
        [(nx.Graph, 6, 6 / 15), (nx.DiGraph, 6, 6 / 30)],
    )
    def test_group_betweenness_normalized_disconnected(self, create_using, gbc, ngbc):
        # disconnected
        G = nx.path_graph(5, create_using=create_using)
        nx.add_path(G, range(6, 11))
        nx.add_path(G, [3, 2, 1])  # only affects DiGraph
        C = [1, 3, 7, 9]
        assert nx.group_betweenness_centrality(G, C, normalized=False) == gbc
        assert nx.group_betweenness_centrality(G, C, normalized=True) == ngbc
        # undirected: 6*5/2=15 nongroup node-pairs, 6 reachable through C. 6/15=0.4
        # directed: 6*5=30 nongroup node-pairs. 6 reachable through C. 6/30=0.2

    def test_two_group_betweenness_value_zero(self):
        """
        Group betweenness centrality value of 0
        """
        G = nx.cycle_graph(7)
        C = [[0, 1, 6], [0, 1, 5]]
        b = nx.group_betweenness_centrality(G, C, weight=None, normalized=False)
        b_answer = [0.0, 3.0]
        assert b == b_answer

    def test_group_betweenness_value_zero(self):
        """
        Group betweenness centrality value of 0
        """
        G = nx.cycle_graph(6)
        C = [0, 1, 5]
        b = nx.group_betweenness_centrality(G, C, weight=None, normalized=False)
        b_answer = 0.0
        assert b == b_answer

    def test_group_betweenness_many_groups(self):
        """
        Group betweenness centrality with single graph over many groups.
        Also checks that singleton groups equal regular betweenness values.
        """
        G = nx.path_graph(5)
        G.remove_edge(0, 1)

        bc = nx.betweenness_centrality(G, normalized=False)
        gbc_singletons = [0, 0, 2, 2, 0]
        assert list(bc.values()) == gbc_singletons

        many_groups = [[node] for node in G]
        results = nx.group_betweenness_centrality(G, many_groups, normalized=False)
        assert results == gbc_singletons

    def test_group_betweenness_disconnected_graph(self):
        """
        Group betweenness centrality in a disconnected graph
        """
        G = nx.path_graph(5)
        G.remove_edge(0, 1)
        C = [1]
        b = nx.group_betweenness_centrality(G, C, weight=None, normalized=False)
        b_answer = 0.0
        assert b == b_answer

    def test_group_betweenness_many_groups_directed_graph(self):
        """
        Group betweenness centrality with directed graph over many groups.
        Also checks that singleton groups equal regular betweenness values.
        """
        G = nx.path_graph(5, create_using=nx.DiGraph)
        G.remove_edge(0, 1)

        bc = nx.betweenness_centrality(G, normalized=False)
        gbc_singletons = [0, 0, 2, 2, 0]
        assert list(bc.values()) == gbc_singletons

        many_groups = [[node] for node in G]
        results = nx.group_betweenness_centrality(G, many_groups, normalized=False)
        assert results == gbc_singletons

    def test_group_betweenness_order_dependent(self):
        # see gh-8931
        G = nx.path_graph(5, create_using=nx.DiGraph)
        nx.add_path(G, range(6, 11))
        nx.add_path(G, [3, 2, 1])  # only affects DiGraph
        C = [1, 3, 7, 9]
        b_order1 = nx.group_betweenness_centrality(G, C, normalized=False)
        C = [9, 7, 3, 1]
        b_order2 = nx.group_betweenness_centrality(G, C, normalized=False)
        assert b_order1 == b_order2

    def test_group_betweenness_all_group_orders_agree(self):
        G = nx.path_graph(5, create_using=nx.DiGraph)
        nx.add_path(G, range(6, 11))
        nx.add_path(G, [3, 2, 1])  # only affects DiGraph
        C = [1, 3, 7, 9]
        b_order1 = nx.group_betweenness_centrality(G, C, normalized=False)
        assert all(
            nx.group_betweenness_centrality(G, group, normalized=False) == b_order1
            for group in itertools.permutations(C, 4)
        )

    def test_group_betweenness_order_dependent_smaller(self):
        G = nx.DiGraph([(1, 0), (1, 5), (2, 0), (2, 3), (3, 2), (5, 3)])
        C = [2, 3]
        b_order1 = nx.group_betweenness_centrality(G, C, normalized=False)
        C = [3, 2]
        b_order2 = nx.group_betweenness_centrality(G, C, normalized=False)
        assert b_order1 == b_order2

    def test_group_betweenness_node_not_in_graph(self):
        """
        Node(s) in C not in graph, raises NodeNotFound exception
        """
        with pytest.raises(nx.NodeNotFound):
            nx.group_betweenness_centrality(nx.path_graph(5), [4, 7, 8])

    def test_group_betweenness_directed_weighted(self):
        """
        Group betweenness centrality in a directed and weighted graph
        """
        G = nx.DiGraph()
        G.add_edge(1, 0, weight=1)
        G.add_edge(0, 2, weight=2)
        G.add_edge(1, 2, weight=3)
        G.add_edge(3, 1, weight=4)
        G.add_edge(2, 3, weight=1)
        G.add_edge(4, 3, weight=6)
        G.add_edge(2, 4, weight=7)
        C = [1, 2]
        b = nx.group_betweenness_centrality(G, C, weight="weight", normalized=False)
        b_answer = 5.0
        assert b == b_answer

    def test_group_betweenness_disconnected_directed_graph(self):
        """
        GBC check of disconnected directed graph (from gh-8666 comment)
        """
        # unweighted version
        G = nx.DiGraph([(1, 0), (1, 5), (2, 0), (2, 3), (3, 2), (5, 3)])
        G.add_node(4)
        C = [3, 4, 2]
        assert 1 == nx.group_betweenness_centrality(G, C, normalized=False)

        # weighted version
        G = nx.DiGraph()
        G.add_node(4)
        G.add_weighted_edges_from(
            [(1, 0, 2), (1, 5, 4), (2, 0, 1), (2, 3, 5), (3, 2, 2), (5, 3, 3)]
        )
        ans = nx.group_betweenness_centrality(G, C, weight="weight", normalized=False)
        assert ans == 1

    def test_group_betweenness_no_paths_through_group(self):
        """
        GBC sanity check when no paths pass through group (regression test for gh-8827)
        """
        # The non-group nodes 3, 4 and 5 have no shortest path between them that also
        # has an interior node in C, so the group betweenness is 0.
        G = nx.Graph([(0, 1), (0, 2), (0, 3), (0, 4), (1, 3), (2, 3), (3, 4), (4, 5)])
        assert 0 == nx.group_betweenness_centrality(G, [0, 1, 2], normalized=False)

    def test_group_betweenness_directed_ground_truth(self):
        """
        GBC check against exhaustive counting for directed graph (see gh-8827)
        """
        G = nx.DiGraph(
            [
                (0, 6),
                (1, 3),
                (1, 6),
                (2, 5),
                (2, 6),
                (2, 7),
                (3, 1),
                (3, 4),
                (4, 0),
                (4, 2),
                (4, 5),
                (4, 7),
                (5, 1),
                (5, 7),
                (6, 0),
                (6, 1),
                (6, 7),
                (7, 2),
                (7, 4),
                (7, 6),
            ]
        )

        b = nx.group_betweenness_centrality(G, [1, 2, 3], normalized=False)
        assert b == pytest.approx(8 / 3)


def check_prominent(
    b_exp, g_exp, b, g, G, k, weight=None, normalized=True, endpoints=False
):
    assert len(g) == k
    kwargs = {"weight": weight, "normalized": normalized, "endpoints": endpoints}

    # check that b_exp is GBC of g_exp (input validation)
    b_exp_calc = nx.group_betweenness_centrality(G, g_exp, **kwargs)
    assert b_exp_calc == pytest.approx(b_exp)

    # check that b is GBC of g (check that prominent_group gbc matches GBC)
    b_calc = nx.group_betweenness_centrality(G, g, **kwargs)
    assert b == pytest.approx(b_calc)

    assert b == pytest.approx(b_exp)
    # we don't test g = g_exp because ties can occur (tie by b_calc check above)


def brute_force_prominent(G, k, wt=None, norm=True, ep=False):
    # cnt used to avoid comparing nodes in max
    cnt = itertools.count()

    GBC = partial(
        nx.group_betweenness_centrality, G, weight=wt, normalized=norm, endpoints=ep
    )
    m = max((GBC(nodes), next(cnt), nodes) for nodes in itertools.combinations(G, k))
    max_GBC, _, max_group = m
    return max_GBC, max_group


class TestProminentGroup:
    np = pytest.importorskip("numpy")
    pd = pytest.importorskip("pandas")

    @pytest.mark.parametrize("create_using", [nx.Graph, nx.DiGraph])
    def test_prominent_group_single_node(self, create_using):
        G = nx.path_graph(5, create_using=create_using)
        k = 1
        b, g = nx.prominent_group(G, k, normalized=False, endpoints=False)
        assert b == 4
        assert nx.group_betweenness_centrality(G, g, normalized=False) == b
        GBC = partial(nx.group_betweenness_centrality, G, normalized=False)
        assert GBC(g) == b
        max_gbc, max_group = max((GBC([n]), [n]) for n in G)
        assert g == max_group
        assert b == max_gbc
        check_prominent(4, [2], b, g, G, k, normalized=False)

    def test_prominent_group_check_for_keyerror(self):
        # Check for KeyErrors in D[u][v] inside prominent_group
        G = nx.path_graph(6, create_using=nx.DiGraph)
        k = 3
        # y_in_Dx is enforced by the loop bounds. (KeyError if not enforced)
        # This checks v_in_Dy, y_in_Dv, x_in_Dv and v_in_Dx. Note: do not need x_in_Dy
        b, g = nx.prominent_group(G, k, normalized=False)
        check_prominent(2, [3, 1, 0], b, g, G, k, normalized=False)

    def test_small_graph_and_group(self):
        # NScale == 0 or 1 gives trouble with denominator
        G = nx.path_graph(4)
        gbc_normed = nx.prominent_group(G, k=3, normalized=True)
        gbc_raw = nx.prominent_group(G, k=3, normalized=False)
        assert gbc_normed == gbc_raw  # both gbcs zero (Nscale = 1)

    def test_prominent_group_with_excluded_nodes(self):
        G = nx.path_graph(5)
        k = 1
        b, g = nx.prominent_group(G, k, normalized=False, C=[2])
        check_prominent(3, [1], b, g, G, k, normalized=False)

        b, g = nx.prominent_group(G, k, normalized=False, C=[1])
        check_prominent(4, [2], b, g, G, k, normalized=False)

    @pytest.mark.parametrize(
        "cls, k, norm, ep, b_exp, g_exp",
        [
            (nx.Graph, 3, True, True, 0.952381, [1, 3, 6]),
            (nx.Graph, 3, True, False, 0.833333, [1, 3, 6]),
            (nx.Graph, 3, False, True, 20, [1, 3, 6]),
            (nx.Graph, 3, False, False, 5, [1, 3, 6]),
            (nx.Graph, 2, True, True, 0.8095238, [2, 5]),
            (nx.Graph, 2, True, False, 0.6, [2, 5]),
            (nx.Graph, 2, False, True, 17, [2, 5]),
            (nx.Graph, 2, False, False, 6, [2, 5]),
            (nx.DiGraph, 3, True, True, 0.9761904, [2, 4, 6]),
            (nx.DiGraph, 3, True, False, 0.9166666, [2, 4, 6]),
            (nx.DiGraph, 3, False, True, 41, [2, 4, 6]),
            (nx.DiGraph, 3, False, False, 11, [2, 4, 6]),
            (nx.DiGraph, 2, True, True, 0.904762, [2, 5]),
            (nx.DiGraph, 2, True, False, 0.8, [2, 5]),
            (nx.DiGraph, 2, False, True, 38, [2, 5]),
            (nx.DiGraph, 2, False, False, 16, [2, 5]),
        ],
    )
    def test_prom_group_normalized_endpoints(self, cls, k, norm, ep, b_exp, g_exp):
        G = nx.cycle_graph(7, create_using=cls)

        b, g = nx.prominent_group(G, k, normalized=norm, endpoints=ep)
        check_prominent(b_exp, g_exp, b, g, G, k, normalized=norm, endpoints=ep)

        true_gbc, true_grp = brute_force_prominent(G, k, norm=norm, ep=ep)
        assert b == pytest.approx(true_gbc)

    @pytest.mark.parametrize(
        "create_using, gbc, ngbc",
        [(nx.Graph, 5, 0.833333), (nx.DiGraph, 5, 0.833333)],
    )
    def test_prominent_group_connected_graph(self, create_using, gbc, ngbc):
        G = nx.cycle_graph(7)
        nx.add_path(G, [6, 5, 4])  # only affects DiGraph
        k = 3
        b, g = nx.prominent_group(G, k, normalized=False)
        check_prominent(gbc, [1, 3, 5], b, g, G, k, normalized=False)

        b, g = nx.prominent_group(G, k, normalized=True)
        check_prominent(ngbc, [1, 3, 5], b, g, G, k, normalized=True)

    @pytest.mark.parametrize(
        "create_using, gbc, ngbc",
        [(nx.Graph, 6, 1), (nx.DiGraph, 7, 7 / 12)],
    )
    def test_prominent_group_disconnected_graph(self, create_using, gbc, ngbc):
        G = nx.path_graph(6)
        G.remove_edge(0, 1)
        k = 1
        b, g = nx.prominent_group(G, k, normalized=False)
        check_prominent(4, [3], b, g, G, k, normalized=False)

        b, g = nx.prominent_group(G, k, normalized=True)
        check_prominent(0.4, [3], b, g, G, k, normalized=True)

    def test_prominent_group_excluded_node_not_in_graph(self):
        with pytest.raises(nx.NodeNotFound):
            nx.prominent_group(nx.path_graph(5), 1, C=[10])

    def test_prominent_group_weighted(self):
        G = nx.Graph()
        G.add_edge(1, 0, weight=1)  # 0-2-4
        G.add_edge(0, 2, weight=2)  # | |/
        G.add_edge(1, 2, weight=3)  # 1-3
        G.add_edge(3, 1, weight=4)
        G.add_edge(2, 3, weight=1)
        G.add_edge(4, 3, weight=6)
        G.add_edge(2, 4, weight=7)
        k = 2
        b, g = nx.prominent_group(G, k, weight="weight", normalized=False)
        check_prominent(2, [1, 2], b, g, G, k, weight="weight", normalized=False)

        b, g = nx.prominent_group(G, k, weight="weight", normalized=True)
        check_prominent(0.6666666, [1, 2], b, g, G, k, weight="weight", normalized=True)

    def test_prominent_group_directed_weighted(self):
        G = nx.DiGraph()
        G.add_edge(1, 0, weight=1)  # 0->2->4
        G.add_edge(0, 2, weight=2)  # ^  |  |
        G.add_edge(1, 2, weight=3)  # |  v  v
        G.add_edge(3, 1, weight=4)  # 1<-3-/
        G.add_edge(2, 3, weight=1)
        G.add_edge(4, 3, weight=6)
        G.add_edge(2, 4, weight=7)
        k = 2
        b, g = nx.prominent_group(G, k, weight="weight", normalized=False)
        check_prominent(5, [1, 2], b, g, G, k, weight="weight", normalized=False)

        b, g = nx.prominent_group(G, k, weight="weight", normalized=True)
        check_prominent(0.8333333, [1, 2], b, g, G, k, weight="weight", normalized=True)

    def test_prominent_group_greedy_algorithm(self):
        G = nx.cycle_graph(7)
        k = 2
        b, g = nx.prominent_group(G, k, normalized=False, endpoints=False, greedy=True)
        check_prominent(6, [6, 3], b, g, G, k, normalized=False)

        b, g = nx.prominent_group(G, k, normalized=False, endpoints=True, greedy=True)
        check_prominent(17, [6, 3], b, g, G, k, normalized=False, endpoints=True)

        b, g = nx.prominent_group(G, k, normalized=True, endpoints=False, greedy=True)
        check_prominent(0.6, [6, 3], b, g, G, k, normalized=True)

        b, g = nx.prominent_group(G, k, normalized=True, endpoints=True, greedy=True)
        check_prominent(0.8095238, [6, 3], b, g, G, k, normalized=True, endpoints=True)

    def test_prominent_group_directed_greedy_algorithm(self):
        G = nx.cycle_graph(7, create_using=nx.DiGraph)
        k = 2
        b, g = nx.prominent_group(G, k, normalized=False, endpoints=False, greedy=True)
        check_prominent(16, [6, 3], b, g, G, k, normalized=False)

        b, g = nx.prominent_group(G, k, normalized=False, endpoints=True, greedy=True)
        check_prominent(38, [6, 3], b, g, G, k, normalized=False, endpoints=True)

        b, g = nx.prominent_group(G, k, normalized=True, endpoints=False, greedy=True)
        check_prominent(0.8, [6, 3], b, g, G, k, normalized=True)

        b, g = nx.prominent_group(G, k, normalized=True, endpoints=True, greedy=True)
        check_prominent(0.904762, [6, 3], b, g, G, k, normalized=True, endpoints=True)


class TestGroupClosenessCentrality:
    def test_group_closeness_single_node(self):
        """
        Group closeness centrality for a single node group
        """
        G = nx.path_graph(5)
        c = nx.group_closeness_centrality(G, [1])
        c_answer = nx.closeness_centrality(G, 1)
        assert c == c_answer

    def test_group_closeness_disconnected(self):
        """
        Group closeness centrality for a disconnected graph
        """
        G = nx.Graph()
        G.add_nodes_from([1, 2, 3, 4])
        c = nx.group_closeness_centrality(G, [1, 2])
        c_answer = 0
        assert c == c_answer

    def test_group_closeness_multiple_node(self):
        """
        Group closeness centrality for a group with more than
        1 node
        """
        G = nx.path_graph(4)
        c = nx.group_closeness_centrality(G, [1, 2])
        c_answer = 1
        assert c == c_answer

    def test_group_closeness_node_not_in_graph(self):
        """
        Node(s) in S not in graph, raises NodeNotFound exception
        """
        with pytest.raises(nx.NodeNotFound):
            nx.group_closeness_centrality(nx.path_graph(5), [6, 7, 8])

    def test_group_closeness_unreachable_nodes_do_not_inflate(self):
        """
        Adding unreachable nodes must not increase group closeness.

        On a 5-node path, group [0] can reach 4 nodes at total
        distance 1 + 2 + 3 + 4 = 10, so the reachable-only value is
        4 / 10 = 0.4. With wf_improved=True each isolated node shrinks
        the reachable fraction (4 / |V-S|); with wf_improved=False
        the value stays 0.4. Before the fix the values were
        0.4 -> 0.5 -> 1.4 as isolated nodes were added.
        """
        G = nx.path_graph(5)
        assert nx.group_closeness_centrality(G, [0]) == pytest.approx(0.4)
        no_wf = nx.group_closeness_centrality(G, [0], wf_improved=False)
        assert no_wf == pytest.approx(0.4)

        G.add_node(100)
        assert nx.group_closeness_centrality(G, [0]) == pytest.approx(0.32)
        no_wf = nx.group_closeness_centrality(G, [0], wf_improved=False)
        assert no_wf == pytest.approx(0.4)

        G.add_nodes_from(range(101, 110))
        assert nx.group_closeness_centrality(G, [0]) == pytest.approx(4 / 14 * 0.4)
        no_wf = nx.group_closeness_centrality(G, [0], wf_improved=False)
        assert no_wf == pytest.approx(0.4)

    @pytest.mark.parametrize("wf_improved", [True, False])
    def test_group_closeness_single_node_matches_closeness_centrality(
        self, wf_improved
    ):
        """
        A singleton group [u] matches closeness_centrality(G, u)
        with the same wf_improved value, on connected, disconnected,
        directed and weighted graphs.
        """
        # (graph, keyword arguments for the weighted case)
        weighted = nx.Graph()
        weighted.add_edge(0, 1, weight=2.0)
        weighted.add_edge(1, 2, weight=3.0)
        weighted.add_node(3)
        disconnected = nx.Graph([(0, 1), (2, 3)])
        disconnected.add_node(4)  # isolated node
        graphs = [
            # Connected graph
            (nx.path_graph(5), {}),
            # Disconnected graph: two components plus an isolated node
            (disconnected, {}),
            # Directed path graph (incoming distance is used)
            (nx.path_graph(5, create_using=nx.DiGraph), {}),
            # Weighted disconnected graph
            (weighted, {"weight": "weight"}),
        ]
        for G, kwargs in graphs:
            for u in G:
                group_value = nx.group_closeness_centrality(
                    G, [u], wf_improved=wf_improved, **kwargs
                )
                if "weight" in kwargs:
                    single_value = nx.closeness_centrality(
                        G, u, distance="weight", wf_improved=wf_improved
                    )
                else:
                    single_value = nx.closeness_centrality(
                        G, u, wf_improved=wf_improved
                    )
                assert group_value == pytest.approx(single_value)

    def test_group_closeness_directed_path_ordering(self):
        """
        On a directed path, a node reachable from many nodes scores
        higher than one reachable from few. Before the fix node 1
        (reachable only from node 0) scored 9.0 and node 9 (reachable
        from all 9 others) scored 0.2.
        """
        D = nx.path_graph(10, create_using=nx.DiGraph)
        c1 = nx.group_closeness_centrality(D, [1])
        c9 = nx.group_closeness_centrality(D, [9])
        assert c1 == pytest.approx(1 / 9)
        assert c9 == pytest.approx(0.2)
        assert c1 < c9
        # The ordering needs the wf_improved scaling: without it the
        # reachable-only values are 1.0 for node 1 and 0.2 for node 9.
        c1_no_wf = nx.group_closeness_centrality(D, [1], wf_improved=False)
        c9_no_wf = nx.group_closeness_centrality(D, [9], wf_improved=False)
        assert c1_no_wf == pytest.approx(1.0)
        assert c9_no_wf == pytest.approx(0.2)

    def test_group_closeness_all_nodes_in_group(self):
        """
        A group containing every node has closeness 0: there are no
        nodes outside the group to be close to.
        """
        G = nx.path_graph(4)
        assert nx.group_closeness_centrality(G, list(G)) == 0.0


class TestGroupDegreeCentrality:
    def test_group_degree_centrality_single_node(self):
        """
        Group degree centrality for a single node group
        """
        G = nx.path_graph(4)
        d = nx.group_degree_centrality(G, [1])
        d_answer = nx.degree_centrality(G)[1]
        assert d == d_answer

    def test_group_degree_centrality_multiple_node(self):
        """
        Group degree centrality for group with more than
        1 node
        """
        G = nx.Graph()
        G.add_nodes_from([1, 2, 3, 4, 5, 6, 7, 8])
        G.add_edges_from(
            [(1, 2), (1, 3), (1, 6), (1, 7), (1, 8), (2, 3), (2, 4), (2, 5)]
        )
        d = nx.group_degree_centrality(G, [1, 2])
        d_answer = 1
        assert d == d_answer

    def test_group_in_degree_centrality(self):
        """
        Group in-degree centrality in a DiGraph
        """
        G = nx.DiGraph()
        G.add_nodes_from([1, 2, 3, 4, 5, 6, 7, 8])
        G.add_edges_from(
            [(1, 2), (1, 3), (1, 6), (1, 7), (1, 8), (2, 3), (2, 4), (2, 5)]
        )
        d = nx.group_in_degree_centrality(G, [1, 2])
        d_answer = 0
        assert d == d_answer

    def test_group_out_degree_centrality(self):
        """
        Group out-degree centrality in a DiGraph
        """
        G = nx.DiGraph()
        G.add_nodes_from([1, 2, 3, 4, 5, 6, 7, 8])
        G.add_edges_from(
            [(1, 2), (1, 3), (1, 6), (1, 7), (1, 8), (2, 3), (2, 4), (2, 5)]
        )
        d = nx.group_out_degree_centrality(G, [1, 2])
        d_answer = 1
        assert d == d_answer

    def test_group_degree_centrality_node_not_in_graph(self):
        """
        Node(s) in S not in graph, raises NetworkXError
        """
        with pytest.raises(nx.NetworkXError):
            nx.group_degree_centrality(nx.path_graph(5), [6, 7, 8])
