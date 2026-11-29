import copy
import json

import pytest

import networkx as nx
from networkx.readwrite.json_graph import cytoscape_data, cytoscape_graph


def test_graph():
    G = nx.path_graph(4)
    H = cytoscape_graph(cytoscape_data(G))
    assert nx.is_isomorphic(G, H)


def test_input_data_is_not_modified_when_building_graph():
    G = nx.path_graph(4)
    input_data = cytoscape_data(G)
    orig_data = copy.deepcopy(input_data)
    # Ensure input is unmodified by cytoscape_graph (gh-4173)
    cytoscape_graph(input_data)
    assert input_data == orig_data


def test_graph_attributes():
    G = nx.path_graph(4)
    G.add_node(1, color="red")
    G.add_edge(1, 2, width=7)
    G.graph["foo"] = "bar"
    G.graph[1] = "one"
    G.add_node(3, name="node", id="123")

    H = cytoscape_graph(cytoscape_data(G))
    assert H.graph["foo"] == "bar"
    assert H.nodes[1]["color"] == "red"
    assert H[1][2]["width"] == 7
    assert H.nodes[3]["name"] == "node"
    assert H.nodes[3]["id"] == "123"

    d = json.dumps(cytoscape_data(G))
    H = cytoscape_graph(json.loads(d))
    assert H.graph["foo"] == "bar"
    assert H.graph[1] == "one"
    assert H.nodes[1]["color"] == "red"
    assert H[1][2]["width"] == 7
    assert H.nodes[3]["name"] == "node"
    assert H.nodes[3]["id"] == "123"


def test_digraph():
    G = nx.DiGraph()
    nx.add_path(G, [1, 2, 3])
    H = cytoscape_graph(cytoscape_data(G))
    assert H.is_directed()
    assert nx.is_isomorphic(G, H)


def test_multidigraph():
    G = nx.MultiDiGraph()
    nx.add_path(G, [1, 2, 3])
    H = cytoscape_graph(cytoscape_data(G))
    assert H.is_directed()
    assert H.is_multigraph()


def test_multigraph():
    G = nx.MultiGraph()
    G.add_edge(1, 2, key="first")
    G.add_edge(1, 2, key="second", color="blue")
    H = cytoscape_graph(cytoscape_data(G))
    assert nx.is_isomorphic(G, H)
    assert H[1][2]["second"]["color"] == "blue"


def test_exception():
    with pytest.raises(nx.NetworkXError):
        G = nx.MultiDiGraph()
        cytoscape_data(G, name="foo", ident="foo")


def test_tuple_nodes():    
    # Edge endpoints must match the node ids Cytoscape uses, even when
    # node labels are tuples (e.g. from cartesian_product); gh-7962.
    G = nx.DiGraph()
    G.add_edge("a", "b")
    C = nx.cartesian_product(G, G)
    data = cytoscape_data(C)
    node_ids = {n["data"]["id"] for n in data["elements"]["nodes"]}
    assert node_ids == {"('a', 'a')", "('a', 'b')", "('b', 'a')", "('b', 'b')"}
    for edge in data["elements"]["edges"]:
        assert edge["data"]["source"] in node_ids
        assert edge["data"]["target"] in node_ids
    # The exported data must be valid Cytoscape input after JSON
    # serialization: endpoints stay strings matching node ids.
    dumped = json.loads(json.dumps(data))
    node_ids = {n["data"]["id"] for n in dumped["elements"]["nodes"]}
    for edge in dumped["elements"]["edges"]:
        assert edge["data"]["source"] in node_ids
        assert edge["data"]["target"] in node_ids
    # In-memory round trip preserves the graph.
    H = cytoscape_graph(data)
    assert nx.is_isomorphic(C, H)


def test_node_with_id_attribute():
    # A node carrying an "id" attribute exports that id; edge endpoints
    # must use it too, not the raw node label.
    G = nx.Graph()
    G.add_edge(1, 2)
    G.add_node(2, id="two")
    data = cytoscape_data(G)
    assert data["elements"]["edges"][0]["data"] == {
    "source": "1",
    "target": "two",
    }
    H = cytoscape_graph(data)
    assert H.has_edge(1, 2)
