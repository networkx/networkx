"""Functions related to the Wiener Index of a graph.

The Wiener Index is a topological measure of a graph
related to the distance between nodes and their degree.
The Schultz Index and Gutman Index are similar measures.
They are used categorize molecules via the network of
atoms connected by chemical bonds. The indices are
correlated with functional aspects of the molecules.

References
----------
.. [1] `Wikipedia: Wiener Index <https://en.wikipedia.org/wiki/Wiener_index>`_
.. [2] M.V. Diudeaa and I. Gutman, Wiener-Type Topological Indices,
       Croatica Chemica Acta, 71 (1998), 21-51.
       https://hrcak.srce.hr/132323
"""

import itertools as it

import networkx as nx

__all__ = ["wiener_index", "schultz_index", "gutman_index", "hyper_wiener_index"]


@nx._dispatchable(edge_attrs="weight")
def wiener_index(G, weight=None):
    """Returns the Wiener index of the given graph.

    The *Wiener index* of a graph is the sum of the shortest-path
    (weighted) distances between each pair of reachable nodes.
    For pairs of nodes in undirected graphs, only one orientation
    of the pair is counted.

    Parameters
    ----------
    G : NetworkX graph

    weight : string or None, optional (default: None)
        If None, every edge has weight 1.
        If a string, use this edge attribute as the edge weight.
        Any edge attribute not present defaults to 1.
        The edge weights are used to computing shortest-path distances.

    Returns
    -------
    number
        The Wiener index of the graph `G`.

    Raises
    ------
    NetworkXError
        If the graph `G` is not connected.

    Notes
    -----
    If a pair of nodes is not reachable, the distance is assumed to be
    infinity. This means that for graphs that are not
    strongly-connected, this function returns ``inf``.

    The Wiener index is not usually defined for directed graphs, however
    this function uses the natural generalization of the Wiener index to
    directed graphs.

    Examples
    --------
    The Wiener index of the (unweighted) complete graph on *n* nodes
    equals the number of pairs of the *n* nodes, since each pair of
    nodes is at distance one::

        >>> n = 10
        >>> G = nx.complete_graph(n)
        >>> nx.wiener_index(G) == n * (n - 1) / 2
        True

    Graphs that are not strongly-connected have infinite Wiener index::

        >>> G = nx.empty_graph(2)
        >>> nx.wiener_index(G)
        inf

    References
    ----------
    .. [1] `Wikipedia: Wiener Index <https://en.wikipedia.org/wiki/Wiener_index>`_
    """
    connected = nx.is_strongly_connected(G) if G.is_directed() else nx.is_connected(G)
    if not connected:
        return float("inf")

    if (
        not G.is_directed()
        and not G.is_multigraph()
        and (weight is None or isinstance(weight, str))
    ):
        n = G.number_of_nodes()
        if n <= 1:
            return 0.0
        m = G.number_of_edges()
        if m == n - 1:
            res = _wiener_index_tree(G, n, weight)
            if res is not None:
                return res
        elif n >= 4 and m <= 4 * n:
            blocks = list(nx.biconnected_components(G))
            if len(blocks) > 1:
                res = _wiener_index_block_cut(G, blocks, n, weight)
                if res is not None:
                    return res

    spl = nx.shortest_path_length(G, weight=weight)
    total = sum(it.chain.from_iterable(nbrs.values() for node, nbrs in spl))
    # Need to account for double counting pairs of nodes in undirected graphs.
    return total if G.is_directed() else total / 2


def _wiener_index_tree(G, n, weight):
    """Exact O(V) Wiener index for a connected simple undirected tree.

    Uses Wiener's edge-cut identity: W(T) = sum_{e=(u,v)} w(e) * s_e * (n - s_e),
    where s_e is the size of one component of T \\ {e}. Returns None to fall back
    to the general path if a None edge weight is encountered.
    """
    root = next(iter(G))
    parent = {root: None}
    order = [root]
    adj = G._adj
    for u in order:
        pu = parent[u]
        for v in adj[u]:
            if v != pu:
                parent[v] = u
                order.append(v)

    sub = dict.fromkeys(order, 1)
    total = 0
    if weight is None:
        for u in reversed(order[1:]):
            s = sub[u]
            total += s * (n - s)
            sub[parent[u]] += s
    else:
        for u in reversed(order[1:]):
            p = parent[u]
            w = adj[u][p].get(weight, 1)
            if w is None:
                return None
            if w < 0:
                raise ValueError("Contradictory paths found:", "negative weights?")
            s = sub[u]
            total += w * s * (n - s)
            sub[p] += s
    return float(total)


def _wiener_index_block_cut(G, blocks, n, weight):
    """Exact block-cut tree decomposition of the Wiener index.

    Splits W(G) additively across biconnected components (blocks) B:
    W(G) = sum_B W_{c_B}(B), where c_B(v) is the number of vertices in G whose
    shortest paths to B enter at v. Bridges (|B| == 2) are evaluated in O(1)
    via w(u, v) * s * (n - s); larger blocks run APSP only on G[B].
    """
    v_to_blocks = {v: [] for v in G}
    for bi, b in enumerate(blocks):
        for v in b:
            v_to_blocks[v].append(bi)

    # Iterative BFS on the bipartite vertex-block tree rooted at block 0.
    block_parent = {0: None}
    v_parent = {}
    order = [(True, 0)]
    for is_block, x in order:
        if is_block:
            pv = block_parent[x]
            for v in blocks[x]:
                if v != pv:
                    v_parent[v] = x
                    order.append((False, v))
        else:
            pb = v_parent[x]
            for bi in v_to_blocks[x]:
                if bi != pb:
                    block_parent[bi] = x
                    order.append((True, bi))

    sub_v = dict.fromkeys(G, 1)
    sub_b = [0] * len(blocks)
    for is_block, x in reversed(order):
        if is_block:
            pv = block_parent[x]
            if pv is not None:
                sub_v[pv] += sub_b[x]
        else:
            sub_b[v_parent[x]] += sub_v[x]

    bridge_total = 0
    block_total = 0
    adj = G._adj
    for bi, b in enumerate(blocks):
        pv = block_parent[bi]
        if len(b) == 2:
            u, v = b
            s = sub_v[v] if u == pv else sub_v[u]
            if weight is None:
                bridge_total += s * (n - s)
            else:
                w = adj[u][v].get(weight, 1)
                if w is None:
                    return None
                if w < 0:
                    raise ValueError(
                        "Contradictory paths found:", "negative weights?"
                    )
                bridge_total += w * s * (n - s)
        else:
            subG = G.subgraph(b).copy()
            mult_map = {}
            mult_extra = []
            for v in b:
                mv = n - sub_b[bi] if v == pv else sub_v[v]
                mult_map[v] = mv
                if mv > 1:
                    mult_extra.append((v, mv - 1))
            spl = nx.shortest_path_length(subG, weight=weight)
            for u, dists in spl:
                if len(dists) != len(b):
                    # An edge inside B had weight=None, disconnecting subG.
                    return None
                s_dist = sum(dists.values())
                for v, extra in mult_extra:
                    s_dist += extra * dists[v]
                block_total += mult_map[u] * s_dist

    return bridge_total + block_total / 2


@nx.utils.not_implemented_for("directed")
@nx.utils.not_implemented_for("multigraph")
@nx._dispatchable(edge_attrs="weight")
def schultz_index(G, weight=None):
    r"""Returns the Schultz Index (of the first kind) of `G`

    The *Schultz Index* [3]_ of a graph is the sum over all node pairs of
    distances times the sum of degrees. Consider an undirected graph `G`.
    For each node pair ``(u, v)`` compute ``dist(u, v) * (deg(u) + deg(v)``
    where ``dist`` is the shortest path length between two nodes and ``deg``
    is the degree of a node.

    The Schultz Index is the sum of these quantities over all (unordered)
    pairs of nodes.

    Parameters
    ----------
    G : NetworkX graph
        The undirected graph of interest.
    weight : string or None, optional (default: None)
        If None, every edge has weight 1.
        If a string, use this edge attribute as the edge weight.
        Any edge attribute not present defaults to 1.
        The edge weights are used to computing shortest-path distances.

    Returns
    -------
    number
        The first kind of Schultz Index of the graph `G`.

    Examples
    --------
    The Schultz Index of the (unweighted) complete graph on *n* nodes
    equals the number of pairs of the *n* nodes times ``2 * (n - 1)``,
    since each pair of nodes is at distance one and the sum of degree
    of two nodes is ``2 * (n - 1)``.

    >>> n = 10
    >>> G = nx.complete_graph(n)
    >>> nx.schultz_index(G) == (n * (n - 1) / 2) * (2 * (n - 1))
    True

    Graph that is disconnected

    >>> nx.schultz_index(nx.empty_graph(2))
    inf

    References
    ----------
    .. [1] I. Gutman, Selected properties of the Schultz molecular topological index,
           J. Chem. Inf. Comput. Sci. 34 (1994), 1087–1089.
           https://doi.org/10.1021/ci00021a009
    .. [2] M.V. Diudeaa and I. Gutman, Wiener-Type Topological Indices,
           Croatica Chemica Acta, 71 (1998), 21-51.
           https://hrcak.srce.hr/132323
    .. [3] H. P. Schultz, Topological organic chemistry. 1.
           Graph theory and topological indices of alkanes,i
           J. Chem. Inf. Comput. Sci. 29 (1989), 239–257.

    """
    if not nx.is_connected(G):
        return float("inf")

    spl = nx.shortest_path_length(G, weight=weight)
    d = dict(G.degree, weight=weight)
    return sum(dist * (d[u] + d[v]) for u, info in spl for v, dist in info.items()) / 2


@nx.utils.not_implemented_for("directed")
@nx.utils.not_implemented_for("multigraph")
@nx._dispatchable(edge_attrs="weight")
def gutman_index(G, weight=None):
    r"""Returns the Gutman Index for the graph `G`.

    The *Gutman Index* measures the topology of networks, especially for molecule
    networks of atoms connected by bonds [1]_. It is also called the Schultz Index
    of the second kind [2]_.

    Consider an undirected graph `G` with node set ``V``.
    The Gutman Index of a graph is the sum over all (unordered) pairs of nodes
    of nodes ``(u, v)``, with distance ``dist(u, v)`` and degrees ``deg(u)``
    and ``deg(v)``, of ``dist(u, v) * deg(u) * deg(v)``

    Parameters
    ----------
    G : NetworkX graph

    weight : string or None, optional (default: None)
        If None, every edge has weight 1.
        If a string, use this edge attribute as the edge weight.
        Any edge attribute not present defaults to 1.
        The edge weights are used to computing shortest-path distances.

    Returns
    -------
    number
        The Gutman Index of the graph `G`.

    Examples
    --------
    The Gutman Index of the (unweighted) complete graph on *n* nodes
    equals the number of pairs of the *n* nodes times ``(n - 1) * (n - 1)``,
    since each pair of nodes is at distance one and the product of degree of two
    vertices is ``(n - 1) * (n - 1)``.

    >>> n = 10
    >>> G = nx.complete_graph(n)
    >>> nx.gutman_index(G) == (n * (n - 1) / 2) * ((n - 1) * (n - 1))
    True

    Graphs that are disconnected

    >>> G = nx.empty_graph(2)
    >>> nx.gutman_index(G)
    inf

    References
    ----------
    .. [1] M.V. Diudeaa and I. Gutman, Wiener-Type Topological Indices,
           Croatica Chemica Acta, 71 (1998), 21-51.
           https://hrcak.srce.hr/132323
    .. [2] I. Gutman, Selected properties of the Schultz molecular topological index,
           J. Chem. Inf. Comput. Sci. 34 (1994), 1087–1089.
           https://doi.org/10.1021/ci00021a009

    """
    if not nx.is_connected(G):
        return float("inf")

    spl = nx.shortest_path_length(G, weight=weight)
    d = dict(G.degree, weight=weight)
    return sum(dist * d[u] * d[v] for u, vinfo in spl for v, dist in vinfo.items()) / 2


@nx.utils.not_implemented_for("directed")
@nx.utils.not_implemented_for("multigraph")
@nx._dispatchable(edge_attrs="weight")
def hyper_wiener_index(G, weight=None):
    r"""Returns the Hyper-Wiener index of the graph `G`.

    The Hyper-Wiener index of a connected graph `G` is defined as

    .. math::
        WW(G) = \frac{1}{2} \sum_{u,v \in V(G)} (d(u,v) + d(u,v)^2)

    where ``d(u, v)`` is the shortest-path distance between nodes ``u`` and ``v``.

    Parameters
    ----------
    G : NetworkX graph
        An undirected, connected graph.

    weight : string or None, optional (default: None)
        The edge attribute to use for calculating shortest-path distances.
        If None, all edges are considered to have a weight of 1.

    Returns
    -------
    float
        The Hyper-Wiener index of the graph G.
        Returns float("inf") if the graph is not connected.

    References
    ----------
    .. [1] M. Randić, "Novel molecular descriptor for structure-property studies,"
           Chemical Physics Letters, vol. 211, pp. 478-483, 1993.
    .. [2] `Wikipedia: Hyper-Wiener Index <https://en.wikipedia.org/wiki/Hyper-Wiener_index>`_

    Examples
    --------
    >>> G = nx.path_graph(4)
    >>> nx.hyper_wiener_index(G)
    30.0

    >>> G = nx.cycle_graph(4)
    >>> nx.hyper_wiener_index(G)
    20.0
    """
    if not nx.is_connected(G):
        return float("inf")

    spl = nx.shortest_path_length(G, weight=weight)
    total = sum(dist + dist**2 for _, lengths in spl for dist in lengths.values())
    return total / 2
