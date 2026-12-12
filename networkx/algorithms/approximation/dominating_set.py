"""Functions for finding node and edge dominating sets.

A `dominating set`_ for an undirected graph *G* with node set *V*
and edge set *E* is a subset *D* of *V* such that every node not in
*D* is adjacent to at least one member of *D*. An `edge dominating set`_
is a subset *F* of *E* such that every edge not in *F* is
incident to an endpoint of at least one edge in *F*.

.. _dominating set: https://en.wikipedia.org/wiki/Dominating_set
.. _edge dominating set: https://en.wikipedia.org/wiki/Edge_dominating_set

"""

import heapq

import networkx as nx

from ...utils import not_implemented_for
from ..matching import maximal_matching

__all__ = ["min_weighted_dominating_set", "min_edge_dominating_set"]


# TODO Why doesn't this algorithm work for directed graphs?
@not_implemented_for("directed")
@nx._dispatchable(node_attrs="weight")
def min_weighted_dominating_set(G, weight=None):
    r"""Returns a dominating set that approximates the minimum weight node
    dominating set.

    Parameters
    ----------
    G : NetworkX graph
        Undirected graph.

    weight : string
        The node attribute storing the weight of an node. If provided,
        the node attribute with this key must be a number for each
        node. If not provided, each node is assumed to have weight one.

    Returns
    -------
    min_weight_dominating_set : set
        A set of nodes, the sum of whose weights is no more than `(\log
        w(V)) w(V^*)`, where `w(V)` denotes the sum of the weights of
        each node in the graph and `w(V^*)` denotes the sum of the
        weights of each node in the minimum weight dominating set.

    Examples
    --------
    >>> G = nx.Graph([(0, 1), (0, 4), (1, 4), (1, 2), (2, 3), (3, 4), (2, 5)])
    >>> nx.approximation.min_weighted_dominating_set(G)
    {1, 2}

    Raises
    ------
    NetworkXNotImplemented
        If G is directed.

    Notes
    -----
    This algorithm computes an approximate minimum weighted dominating
    set for the graph `G`. The returned solution has weight `(\log
    w(V)) w(V^*)`, where `w(V)` denotes the sum of the weights of each
    node in the graph and `w(V^*)` denotes the sum of the weights of
    each node in the minimum weight dominating set for the graph.

    For finite weights the algorithm takes $O((n + m) \log n)$ time for $n$
    vertices and $m$ edges.

    References
    ----------
    .. [1] Vazirani, Vijay V.
           *Approximation Algorithms*.
           Springer Science & Business Media, 2001.

    """
    # The unique dominating set for the null graph is the empty set.
    if len(G) == 0:
        return set()

    # This is the dominating set that will eventually be returned.
    dom_set = set()

    # A newly covered vertex changes the score only of its closed neighbors.
    neighborhoods = {v: {v} | set(G[v]) for v in G}
    counts = {v: len(neighbors) for v, neighbors in neighborhoods.items()}
    order = {v: i for i, v in enumerate(G)}
    uncovered = set(G)

    def cost(v):
        return G.nodes[v].get(weight, 1) / counts[v] if counts[v] else float("inf")

    # NaNs are unordered and infinite weights can tie with exhausted nodes.
    # Use the original insertion-order minimum for those cases.
    queue = [(cost(v), order[v], counts[v], v) for v in G]
    use_heap = all(-float("inf") < item[0] < float("inf") for item in queue)
    if use_heap:
        heapq.heapify(queue)
    while uncovered:
        if use_heap:
            _, _, count, node = heapq.heappop(queue)
            if node in dom_set or count != counts[node]:
                continue
        else:
            node = min((v for v in G if v not in dom_set), key=cost)
        dom_set.add(node)
        newly_covered = neighborhoods[node] & uncovered
        uncovered -= newly_covered
        changed = set()
        for u in newly_covered:
            for v in neighborhoods[u]:
                counts[v] -= 1
                changed.add(v)
        for v in changed:
            if use_heap and counts[v] and v not in dom_set:
                heapq.heappush(queue, (cost(v), order[v], counts[v], v))

    return dom_set


@nx._dispatchable
def min_edge_dominating_set(G):
    r"""Returns minimum cardinality edge dominating set.

    Parameters
    ----------
    G : NetworkX graph
      Undirected graph

    Returns
    -------
    min_edge_dominating_set : set
      Returns a set of dominating edges whose size is no more than 2 * OPT.

    Examples
    --------
    >>> G = nx.petersen_graph()
    >>> nx.approximation.min_edge_dominating_set(G)
    {(0, 1), (4, 9), (6, 8), (5, 7), (2, 3)}

    Raises
    ------
    ValueError
        If the input graph `G` is empty.

    Notes
    -----
    The algorithm computes an approximate solution to the edge dominating set
    problem. The result is no more than 2 * OPT in terms of size of the set.
    Runtime of the algorithm is $O(|E|)$.
    """
    if not G:
        raise ValueError("Expected non-empty NetworkX graph!")
    return maximal_matching(G)
