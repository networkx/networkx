"""Callable `capacity` and `weight` in the minimum cost flow functions.

Every case is solved twice, once with the edge attribute names and once
with callables that read the same attributes, and both runs must agree,
including the exception raised, if any.
"""

import pytest

import networkx as nx

inf = float("inf")


def cap_func(u, v, d):
    return d.get("cap", inf)


def cost_func(u, v, d):
    return d.get("cost", 0)


def _outcome(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except nx.NetworkXException as err:
        return type(err)


def _with_demands(G, demands):
    for u, d in demands.items():
        G.nodes[u]["demand"] = d
    return G


def _two_paths():
    # A cheap path of capacity 1 and an expensive direct edge of capacity 5.
    G = nx.DiGraph()
    G.add_edge("s", "a", cap=1, cost=1)
    G.add_edge("a", "t", cap=1, cost=1)
    G.add_edge("s", "t", cap=5, cost=10)
    return G


def _cases():
    yield "two_paths", _with_demands(_two_paths(), {"s": -3, "t": 3})

    G = nx.DiGraph()
    G.add_edge("s", "a", cost=2)  # no capacity: infinite
    G.add_edge("a", "t", cap=4, cost=1)
    G.add_edge("s", "t", cap=0, cost=-5)  # zero capacity: never used
    yield "missing_and_zero_capacity", _with_demands(G, {"s": -4, "t": 4})

    G = _with_demands(_two_paths(), {"s": -1, "t": 1})
    G.add_edge("a", "a", cap=3, cost=-2)  # saturated negative self-loop
    G.add_edge("t", "t", cap=2, cost=4)  # positive self-loop, unused
    yield "selfloops", G

    G = _with_demands(_two_paths(), {"s": -1, "t": 1})
    G.add_edge("a", "a", cost=-1)
    yield "negative_selfloop_infinite_capacity", G

    G = _with_demands(_two_paths(), {"s": -1, "t": 1})
    G.add_edge("t", "s", cost=-20)
    yield "negative_cycle_infinite_capacity", G

    G = _with_demands(_two_paths(), {"s": -1, "t": 1})
    G["s"]["a"]["cap"] = -1
    yield "negative_capacity", G

    yield "infeasible_demand", _with_demands(_two_paths(), {"s": -7, "t": 7})

    G = nx.MultiDiGraph()
    G.add_edge("s", "t", cap=2, cost=1)
    G.add_edge("s", "t", cap=2, cost=3)
    G.add_edge("s", "t", cost=10)
    G.add_edge("t", "t", cap=1, cost=-1)
    yield "multidigraph", _with_demands(G, {"s": -5, "t": 5})


CASES = dict(_cases())
SOLVERS = [
    nx.network_simplex,
    nx.capacity_scaling,
    nx.min_cost_flow_cost,
    nx.min_cost_flow,
]


@pytest.mark.parametrize("solver", SOLVERS)
@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize(
    ("capacity", "weight"),
    [(cap_func, "cost"), ("cap", cost_func), (cap_func, cost_func)],
)
def test_callable_matches_attribute_name(solver, case, capacity, weight):
    G = CASES[case]
    expected = _outcome(solver, G, capacity="cap", weight="cost")
    assert _outcome(solver, G, capacity=capacity, weight=weight) == expected


@pytest.mark.parametrize(
    ("capacity", "weight"),
    [(cap_func, "cost"), ("cap", cost_func), (cap_func, cost_func)],
)
def test_max_flow_min_cost_callable(capacity, weight):
    # The maximum flow of 6 is limited at t; cost decides how b is fed.
    G = nx.DiGraph()
    G.add_edge("s", "a", cap=5, cost=1)
    G.add_edge("s", "b", cap=5, cost=10)
    G.add_edge("a", "b", cap=5, cost=1)
    G.add_edge("a", "t", cap=3, cost=1)
    G.add_edge("b", "t", cap=3, cost=1)
    expected = nx.max_flow_min_cost(G, "s", "t", capacity="cap", weight="cost")
    assert expected == {
        "s": {"a": 5, "b": 1},
        "a": {"b": 2, "t": 3},
        "b": {"t": 3},
        "t": {},
    }
    flow = nx.max_flow_min_cost(G, "s", "t", capacity=capacity, weight=weight)
    assert flow == expected


def test_cost_of_flow_callable():
    G = CASES["selfloops"]
    flow = nx.min_cost_flow(G, capacity="cap", weight="cost")
    expected = nx.cost_of_flow(G, flow, weight="cost")
    assert expected == 2 - 6
    assert nx.cost_of_flow(G, flow, weight=cost_func) == expected

    def weight(u, v, d):
        return None if u == v else cost_func(u, v, d)

    assert nx.cost_of_flow(G, flow, weight=weight) == 2


# Behaviour that only a callable can express.

MIN_COST_SOLVERS = [nx.network_simplex, nx.capacity_scaling]


def _detour_graph():
    # The direct edge is expensive; the detour through "hidden" is cheap.
    G = nx.DiGraph()
    G.add_edge("s", "t", cap=10, cost=100)
    G.add_edge("s", "hidden", cap=10, cost=1)
    G.add_edge("hidden", "t", cap=10, cost=1)
    return _with_demands(G, {"s": -1, "t": 1})


@pytest.mark.parametrize("solver", MIN_COST_SOLVERS)
@pytest.mark.parametrize("hide", ["capacity", "weight"])
def test_none_hides_edge(solver, hide):
    def hidden_or(attr_func):
        def func(u, v, d):
            return None if "hidden" in (u, v) else attr_func(u, v, d)

        return func

    kwargs = {"capacity": cap_func, "weight": cost_func}
    kwargs[hide] = hidden_or(kwargs[hide])
    cost, flow = solver(_detour_graph(), **kwargs)
    assert cost == 100
    # Hidden edges carry no flow but stay in the flow dict, as in maximum_flow.
    assert flow == {"s": {"t": 1, "hidden": 0}, "hidden": {"t": 0}, "t": {}}


@pytest.mark.parametrize("hide", ["capacity", "weight"])
def test_max_flow_min_cost_none_hides_edge(hide):
    # Without the hidden detour the maximum flow is 10, not 20.
    def func(u, v, d):
        if "hidden" in (u, v):
            return None
        return d["cap"] if hide == "capacity" else d["cost"]

    kwargs = {"capacity": "cap", "weight": "cost"}
    kwargs[hide] = func
    flow = nx.max_flow_min_cost(_detour_graph(), "s", "t", **kwargs)
    assert flow == {"s": {"t": 10, "hidden": 0}, "hidden": {"t": 0}, "t": {}}


def _solve_max_flow_min_cost(G, capacity, weight):
    return nx.max_flow_min_cost(G, "s", "t", capacity=capacity, weight=weight)


@pytest.mark.parametrize("solver", MIN_COST_SOLVERS + [_solve_max_flow_min_cost])
def test_weight_not_called_on_edges_hidden_by_capacity(solver):
    G = _detour_graph()
    del G["s"]["hidden"]["cost"]

    def capacity(u, v, d):
        return None if "hidden" in (u, v) else d["cap"]

    def weight(u, v, d):
        return d["cost"]  # KeyError on the edge without cost

    solver(G, capacity=capacity, weight=weight)


@pytest.mark.parametrize("solver", MIN_COST_SOLVERS)
def test_none_hides_negative_selfloop(solver):
    G = _detour_graph()
    G.add_edge("t", "t", cost=-5)  # infinite capacity: unbounded unless hidden

    def capacity(u, v, d):
        return None if u == v else cap_func(u, v, d)

    cost, flow = solver(G, capacity=capacity, weight="cost")
    assert cost == 2
    assert flow["t"]["t"] == 0


@pytest.mark.parametrize("solver", MIN_COST_SOLVERS)
def test_multigraph_callable_gets_edge_attributes(solver):
    # The callable gets the attribute dict of a single parallel edge, so
    # `d["cap"]` works and each parallel edge is weighed on its own.
    # Hiding the uncapacitated edge leaves 2 + 2 units of capacity.
    G = _with_demands(CASES["multidigraph"].copy(), {"s": -4, "t": 4})
    seen = []

    def capacity(u, v, d):
        seen.append(d)
        return d["cap"] if "cap" in d else None

    def weight(u, v, d):
        seen.append(d)
        return d["cost"]

    cost, flow = solver(G, capacity=capacity, weight=weight)
    edge_dicts = [d for *_, d in G.edges(data=True)]
    assert seen
    assert all(d in edge_dicts for d in seen)
    assert flow["s"]["t"] == {0: 2, 1: 2, 2: 0}
    assert flow["t"]["t"] == {0: 1}
    assert cost == 2 * 1 + 2 * 3 - 1
