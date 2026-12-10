from collections import Counter
from operator import eq

import pytest

import networkx as nx
from networkx.algorithms import isomorphism as iso


def test_categorical_node_match():
    nm = iso.categorical_node_match(["x", "y", "z"], None)
    assert nm({"x": 1, "y": 2, "z": 3}, {"x": 1, "y": 2, "z": 3})
    assert not nm({"x": 1, "y": 2, "z": 2}, {"x": 1, "y": 2, "z": 1})


def test_categorical_multiedge_match():
    em = iso.categorical_multiedge_match("color", -1)

    e_01 = {0: {"color": 0}, 1: {"color": 1}}
    e_10 = {0: {"color": 1}, 1: {"color": 0}}
    e_00 = {0: {"color": 0}, 1: {"color": 0}}
    e_0 = {0: {"color": 0}}
    e_default = {0: {}}
    e_neg1 = {0: {"color": -1}}

    # Exact set equality (order of edge keys does not matter)
    assert em(e_01, e_10)
    assert em(e_default, e_neg1)

    # Strict superset / subset must not match (isomorphism requires ==, not >=)
    assert not em(e_01, e_0)
    assert not em(e_0, e_01)

    # Same edge count (2 edges) with distinct attribute sets must not match
    assert not em(e_01, e_00)
    assert not em(e_00, e_01)

    # Multiple attributes with list defaults and scalar default
    em_multi = iso.categorical_multiedge_match(["color", "weight"], [-1, 0])
    em_scalar_default = iso.categorical_multiedge_match(["color", "weight"], None)

    m1 = {0: {"color": 0, "weight": 1}, 1: {"color": 1, "weight": 2}}
    m2 = {0: {"color": 1, "weight": 2}, 1: {"color": 0, "weight": 1}}
    m_dup = {0: {"color": 0, "weight": 1}, 1: {"color": 0, "weight": 1}}
    m_sub = {0: {"color": 0, "weight": 1}}

    assert em_multi(m1, m2)
    assert not em_multi(m1, m_dup)
    assert not em_multi(m1, m_sub)
    assert em_scalar_default({0: {"color": "r"}}, {0: {"color": "r", "weight": None}})
    assert not em_scalar_default(m1, m_dup)


@pytest.mark.parametrize(
    ("graph_cls", "matcher_cls"),
    [
        (nx.MultiGraph, iso.MultiGraphMatcher),
        (nx.MultiDiGraph, iso.MultiDiGraphMatcher),
    ],
)
def test_categorical_multiedge_match_isomorphism_and_monomorphism(
    graph_cls, matcher_cls
):
    """Regression tests for gh-7758: isomorphism requires equality (==), while
    multigraph subgraph monomorphism requires a custom multiset matcher.
    """
    em = iso.categorical_multiedge_match("color", -1)

    G_01 = graph_cls([(0, 1, {"color": 0}), (0, 1, {"color": 1})])
    G_10 = graph_cls([(0, 1, {"color": 1}), (0, 1, {"color": 0})])
    G_00 = graph_cls([(0, 1, {"color": 0}), (0, 1, {"color": 0})])
    H_0 = graph_cls([(0, 1, {"color": 0})])
    G_001 = graph_cls(
        [(0, 1, {"color": 0}), (0, 1, {"color": 0}), (0, 1, {"color": 1})]
    )

    # Isomorphism: same number of parallel edges (2), matching vs non-matching sets.
    # Guard against changing categorical_multiedge_match from == to >=.
    assert matcher_cls(G_01, G_10, edge_match=em).is_isomorphic()
    assert not matcher_cls(G_01, G_00, edge_match=em).is_isomorphic()
    assert not matcher_cls(G_01, G_00, edge_match=em).subgraph_is_isomorphic()

    # Multi-attribute isomorphism regression guard
    em_multi = iso.categorical_multiedge_match(["color", "weight"], [-1, 0])
    Gm_01 = graph_cls(
        [(0, 1, {"color": 0, "weight": 1}), (0, 1, {"color": 1, "weight": 1})]
    )
    Gm_00 = graph_cls(
        [(0, 1, {"color": 0, "weight": 1}), (0, 1, {"color": 0, "weight": 1})]
    )
    assert not matcher_cls(Gm_01, Gm_00, edge_match=em_multi).is_isomorphic()

    # Subgraph monomorphism with categorical_multiedge_match uses == (gh-7758)
    assert not matcher_cls(G_01, H_0, edge_match=em).subgraph_is_monomorphic()

    # Custom Counter-based edge_match handles multiset containment (including repeats)
    def multiedge_mono_match(e1, e2):
        c1 = Counter(d.get("color", -1) for d in e1.values())
        c2 = Counter(d.get("color", -1) for d in e2.values())
        return c2 <= c1

    assert matcher_cls(
        G_01, H_0, edge_match=multiedge_mono_match
    ).subgraph_is_monomorphic()
    assert not matcher_cls(
        G_01, G_00, edge_match=multiedge_mono_match
    ).subgraph_is_monomorphic()
    assert matcher_cls(
        G_001, G_00, edge_match=multiedge_mono_match
    ).subgraph_is_monomorphic()


def test_generic_multiedge_match():
    G = nx.MultiDiGraph()

    ad1 = {"id": "edge1", "minFlow": 0, "maxFlow": 10, "pos": (0, 10)}
    ad2 = {"id": "edge2", "minFlow": -3, "maxFlow": 7, "pos": (3, 10)}
    ad3 = {"id": "edge3", "minFlow": 13, "maxFlow": 117, "pos": (13, 17)}
    ad4 = {"id": "edge4", "minFlow": 13, "maxFlow": 117, "pos": (13, 17)}
    ad5 = {"id": "edge5", "minFlow": 8, "maxFlow": 12, "pos": (8, 12)}
    ad6 = {"id": "edge6", "minFlow": 8, "maxFlow": 12, "pos": (8, 12)}

    for attr_dict in [ad1, ad2, ad3, ad4, ad5, ad6]:
        G.add_edge(1, 2, **attr_dict)
    for attr_dict in [ad5, ad3, ad6, ad1, ad4, ad2]:
        G.add_edge(2, 3, **attr_dict)
    for attr_dict in [ad3, ad5]:
        G.add_edge(3, 4, **attr_dict)
    for attr_dict in [ad6, ad4]:
        G.add_edge(4, 5, **attr_dict)

    gmatch = iso.generic_multiedge_match
    id_match = gmatch("id", None, eq)
    full_match = gmatch(["id", "flowMin", "flowMax"], None, eq)
    flow_match = gmatch(["flowMin", "flowMax"], None, eq)
    flow_matcx = gmatch(["flowMin", "flowMax"], [None] * 2, [eq] * 2)
    minf_match = gmatch("flowMin", None, eq)

    def all_eq(x, y):
        return all(a == b for a, b in zip(x, y))

    diffops_id = gmatch(["id", "pos"], None, [eq, all_eq])
    diffops_fl = gmatch(["pos", "flowMin"], None, [all_eq, eq])

    assert id_match(G[1][2], G[2][3])
    assert flow_match(G[1][2], G[2][3])
    assert minf_match(G[1][2], G[2][3])
    assert full_match(G[1][2], G[2][3])
    assert diffops_id(G[1][2], G[2][3])
    assert diffops_fl(G[1][2], G[2][3])

    assert flow_match(G[3][4], G[4][5])
    assert flow_matcx(G[3][4], G[4][5])
    assert minf_match(G[3][4], G[4][5])
    assert diffops_fl(G[3][4], G[4][5])

    assert not id_match(G[3][4], G[4][5])
    assert not full_match(G[3][4], G[4][5])
    assert not diffops_id(G[3][4], G[4][5])


def test_input_length_exceptions():
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.categorical_node_match([0, 1, 2], [None])
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.categorical_node_match([0, 1, 2], [None] * 4)
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.categorical_multiedge_match([0, 1, 2], [None])
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.categorical_multiedge_match([0, 1, 2], [None] * 4)

    with pytest.raises(ValueError, match="zip.. argument "):
        iso.numerical_node_match([0, 1, 2], [None])
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.numerical_node_match([0, 1, 2], [None] * 4)
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.numerical_multiedge_match([0, 1, 2], [None])
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.numerical_multiedge_match([0, 1, 2], [None] * 4)

    # non-lists pass with value spread across attributes
    iso.generic_node_match([0, 1, 2], None, lambda x: x)
    iso.generic_node_match("color", None, lambda x: x)
    iso.generic_node_match("color", [None], [lambda x: x])

    with pytest.raises(ValueError, match="zip.. argument "):
        iso.generic_node_match([0, 1, 2], [None], [lambda x: x] * 3)
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.generic_node_match([0, 1, 2], [None] * 3, [lambda x: x])
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.generic_node_match([0, 1, 2], [None] * 4, [lambda x: x] * 3)
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.generic_node_match([0, 1, 2], [None] * 3, [lambda x: x] * 4)

    # non-lists pass with value spread across attributes
    iso.generic_multiedge_match([0, 1, 2], None, lambda x: x)
    iso.generic_multiedge_match("color", None, lambda x: x)
    iso.generic_multiedge_match("color", [None], [lambda x: x])

    with pytest.raises(ValueError, match="zip.. argument "):
        iso.generic_multiedge_match([0, 1, 2], [None], [lambda x: x] * 3)
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.generic_multiedge_match([0, 1, 2], [None] * 3, [lambda x: x])
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.generic_multiedge_match([0, 1, 2], [None] * 4, [lambda x: x] * 3)
    with pytest.raises(ValueError, match="zip.. argument "):
        iso.generic_multiedge_match([0, 1, 2], [None] * 3, [lambda x: x] * 4)
