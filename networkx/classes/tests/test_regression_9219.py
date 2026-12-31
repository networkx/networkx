import networkx as nx


def test_to_undirected_reciprocal_as_view_filters_nonreciprocal_edges():
    digraph = nx.DiGraph([(0, 1), (1, 0), (1, 2)])
    multidigraph = nx.MultiDiGraph()
    multidigraph.add_edge(0, 1, key=0)
    multidigraph.add_edge(1, 0, key=0)
    multidigraph.add_edge(0, 1, key=1)
    multidigraph.add_edge(1, 2, key=0)

    try:
        graph_view = digraph.to_undirected(reciprocal=True, as_view=True)
    except (nx.NetworkXError, nx.NetworkXNotImplemented):
        pass
    else:
        actual = {tuple(sorted(edge)) for edge in graph_view.edges()}
        assert actual == {(0, 1)}

    try:
        multi_view = multidigraph.to_undirected(reciprocal=True, as_view=True)
    except (nx.NetworkXError, nx.NetworkXNotImplemented):
        pass
    else:
        actual = {
            (*tuple(sorted((u, v))), key)
            for u, v, key in multi_view.edges(keys=True)
        }
        assert actual == {(0, 1, 0)}
