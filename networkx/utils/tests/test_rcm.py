import networkx as nx
from networkx.utils import (
    cuthill_mckee_ordering,
    reverse_cuthill_mckee_ordering,
)
from networkx.utils.rcm import pseudo_peripheral_node


def _bandwidth(G, ordering):
    position = {node: i for i, node in enumerate(ordering)}
    return max((abs(position[e[0]] - position[e[1]]) for e in G.edges), default=0)


def test_reverse_cuthill_mckee():
    # example graph from
    # http://www.boost.org/doc/libs/1_37_0/libs/graph/example/cuthill_mckee_ordering.cpp
    G = nx.Graph(
        [
            (0, 3),
            (0, 5),
            (1, 2),
            (1, 4),
            (1, 6),
            (1, 9),
            (2, 3),
            (2, 4),
            (3, 5),
            (3, 8),
            (4, 6),
            (5, 6),
            (5, 7),
            (6, 7),
        ]
    )
    rcm = list(reverse_cuthill_mckee_ordering(G))
    assert rcm in [[0, 8, 5, 7, 3, 6, 2, 4, 1, 9], [0, 8, 5, 7, 3, 6, 4, 2, 1, 9]]


def test_rcm_alternate_heuristic():
    # example from
    G = nx.Graph(
        [
            (0, 0),
            (0, 4),
            (1, 1),
            (1, 2),
            (1, 5),
            (1, 7),
            (2, 2),
            (2, 4),
            (3, 3),
            (3, 6),
            (4, 4),
            (5, 5),
            (5, 7),
            (6, 6),
            (7, 7),
        ]
    )

    answers = [
        [6, 3, 5, 7, 1, 2, 4, 0],
        [6, 3, 7, 5, 1, 2, 4, 0],
        [7, 5, 1, 2, 4, 0, 6, 3],
    ]

    def smallest_degree(G):
        deg, node = min((d, n) for n, d in G.degree())
        return node

    rcm = list(reverse_cuthill_mckee_ordering(G, heuristic=smallest_degree))
    assert rcm in answers


def test_cuthill_mckee_ordering_path():
    G = nx.path_graph(20)
    cm = list(cuthill_mckee_ordering(G))
    assert cm == list(range(19, -1, -1))
    assert _bandwidth(G, cm) == 1
    assert list(reverse_cuthill_mckee_ordering(G)) == list(range(20))


def test_rcm_disconnected_components_are_contiguous():
    G = nx.Graph([(0, 1), (1, 2), (2, 3)])
    G.add_edges_from(nx.cycle_graph(range(10, 13)).edges)
    G.add_edges_from([(20, 21), (20, 22), (20, 23)])
    G.add_node(100)

    rcm = list(reverse_cuthill_mckee_ordering(G))
    assert sorted(rcm) == sorted(G)

    position = {node: i for i, node in enumerate(rcm)}
    for component in nx.connected_components(G):
        indices = sorted(position[node] for node in component)
        assert indices == list(range(indices[0], indices[0] + len(component)))

    cm = list(cuthill_mckee_ordering(G))
    assert sorted(cm) == sorted(G)
    position = {node: i for i, node in enumerate(cm)}
    for component in nx.connected_components(G):
        indices = sorted(position[node] for node in component)
        assert indices == list(range(indices[0], indices[0] + len(component)))


def test_heuristic_is_called_once_per_component():
    calls = []

    def smallest_label(component):
        calls.append(set(component))
        return min(component)

    G = nx.Graph(nx.path_graph(4))
    G.add_edges_from(nx.cycle_graph(range(10, 15)).edges)

    cm = list(cuthill_mckee_ordering(G, heuristic=smallest_label))
    assert calls == [{0, 1, 2, 3}, {10, 11, 12, 13, 14}]

    # Each component forms a block that starts at the node returned by the
    # heuristic.
    position = {node: i for i, node in enumerate(cm)}
    for component in calls:
        indices = sorted(position[node] for node in component)
        assert indices == list(range(indices[0], indices[0] + len(component)))
        assert cm[indices[0]] == min(component)


def test_rcm_multigraph_with_self_loops():
    M = nx.MultiGraph(nx.path_graph(6))
    M.add_edges_from([(1, 2), (1, 2), (0, 0), (3, 3)])
    rcm = list(reverse_cuthill_mckee_ordering(M))
    assert rcm == [0, 1, 2, 3, 4, 5]
    assert _bandwidth(M, rcm) == 1


def test_pseudo_peripheral_node():
    assert pseudo_peripheral_node(nx.path_graph(10)) == 9
    grid = nx.convert_node_labels_to_integers(nx.grid_2d_graph(4, 4))
    assert pseudo_peripheral_node(grid) == 15
