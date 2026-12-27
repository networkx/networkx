"""Partition a tree into connected parts of balanced weight."""

import itertools
import math
import numbers

import networkx as nx

__all__ = [
    "max_min_tree_partition",
    "min_max_tree_partition",
]


def _weight(w):
    """Validate a single weight; integers become exact Python ints."""
    if isinstance(w, numbers.Integral):
        w = int(w)  # fixed-width (e.g. numpy) integers could overflow
    if not (isinstance(w, numbers.Real) and 0 <= w < math.inf):
        raise nx.NetworkXError(
            f"weights must be finite and nonnegative real numbers, got {w!r}"
        )
    return w


def _rooted_weights(T, node_weight, edge_weight):
    """Root `T` at an arbitrary node and read its weights.

    Returns ``(root, parent, node_w, edge_w)``.  `parent` maps every non-root
    node to its parent, in BFS order, so iterating it in reverse visits
    children before parents.  `node_w` maps every node to its weight and
    `edge_w` maps every non-root node to the weight of the edge to its parent.
    """
    if node_weight is not None and edge_weight is not None:
        raise nx.NetworkXError("Specify at most one of node_weight and edge_weight")
    if not nx.is_tree(T):
        raise nx.NotATree("input graph is not a tree")
    root = nx.utils.arbitrary_element(T)
    parent = {v: u for u, v in nx.bfs_edges(T, root)}
    if edge_weight is not None:
        weights = {v: _weight(T[v][u].get(edge_weight, 1)) for v, u in parent.items()}
    elif node_weight is not None:
        weights = {v: _weight(d.get(node_weight, 1)) for v, d in T.nodes(data=True)}
    else:
        return root, parent, dict.fromkeys(T, 1), dict.fromkeys(parent, 0)

    if not all(isinstance(w, int) for w in weights.values()):
        try:
            weights = {v: float(w) for v, w in weights.items()}
            math.fsum(weights.values())
        except OverflowError as err:
            raise nx.NetworkXError("total tree weight overflowed") from err

    if edge_weight is not None:
        return root, parent, dict.fromkeys(T, 0), weights
    return root, parent, weights, dict.fromkeys(parent, 0)


def _part_weight(part, parent, node_w, edge_w):
    """Weight of a part under the selected weighting.

    `parent`, `node_w` and `edge_w` are as returned by `_rooted_weights`.
    """
    return sum(node_w[v] for v in part) + sum(
        edge_w[v] for v in part if parent.get(v) in part
    )


def _search(probe, cuts, good, limit):
    """Return the cuts of an optimal partition.

    `cuts` is a list of ``(child, parent)`` edges whose removal gives a
    partition with objective value `good`, and `limit` bounds the optimum
    from the other side.  ``probe(threshold)`` returns either
    ``(cuts, achieved)`` if `threshold` is feasible, where `achieved` is at
    least as good as `threshold`, or ``(None, bound)`` otherwise, where `bound`
    is a tighter limit on the optimum.  A feasible probe can achieve the
    threshold exactly. An infeasible probe moves `limit` strictly past it.
    """
    while good != limit:
        gap = limit - good
        mid = good + (gap // 2 if isinstance(gap, int) else gap / 2)
        if mid == good:
            mid = limit
        new_cuts, value = probe(mid)
        if new_cuts is None:
            limit = value
        else:
            cuts, good = new_cuts, value
    return cuts


def _sorted_parts(T, cuts, parent, node_w, edge_w, reverse):
    """Remove the edges `cuts` from `T` and return the parts sorted by weight.

    The parts are frozensets of nodes, heaviest first if `reverse` is true.
    `parent`, `node_w` and `edge_w` are as returned by `_rooted_weights`.
    """
    parts = map(frozenset, nx.connected_components(nx.restricted_view(T, [], cuts)))
    return sorted(
        parts,
        key=lambda part: _part_weight(part, parent, node_w, edge_w),
        reverse=reverse,
    )


def _validate_q(T, q):
    """Raise unless `q` is an integer between 1 and the number of nodes."""
    if isinstance(q, bool) or not isinstance(q, numbers.Integral):
        raise nx.NetworkXError("q must be an integer")
    if not 1 <= q <= len(T):
        raise nx.NetworkXError(f"q must satisfy 1 <= q <= {len(T)}, got {q}")


# The dict forms tell backends that a missing weight attribute defaults to 1.
@nx.utils.not_implemented_for("directed")
@nx.utils.not_implemented_for("multigraph")
@nx._dispatchable(
    graphs="T", node_attrs={"node_weight": 1}, edge_attrs={"edge_weight": 1}
)
def min_max_tree_partition(T, q, node_weight=None, edge_weight=None):
    r"""Partition a tree into `q` parts minimizing the weight of the heaviest.

    Removes ``q - 1`` edges from the tree `T` so that the heaviest of the
    resulting `q` connected parts is as light as possible.

    By default, a part's weight is its number of nodes. Specify one or the
    other of `node_weight` and `edge_weight` to sum node or edge weights
    instead. If edges are used as weights, only uncut edges (those within a part)
    count.

    Parameters
    ----------
    T : NetworkX Graph
        An undirected tree.

    q : int
        Number of parts. Must satisfy ``1 <= q <= len(T)``.

    node_weight : string or None, optional (default None)
        Node attribute to sum. A missing attribute defaults to 1.

    edge_weight : string or None, optional (default None)
        Edge attribute to sum within each part. A missing attribute defaults to 1.

    Returns
    -------
    partition : list of frozensets
        The node sets of the `q` parts, heaviest first.

    Raises
    ------
    NetworkXNotImplemented
        If `T` is directed or a multigraph.

    NetworkXPointlessConcept
        If `T` has no nodes.

    NotATree
        If `T` is not a tree.

    NetworkXError
        If `q` is not an integer between 1 and ``len(T)``,
        more than one weight attribute is specified,
        a selected weight is not a finite nonnegative real number,
        or a floating-point weight sum overflows.

    See Also
    --------
    max_min_tree_partition

    Notes
    -----
    The optimal weight is found by bisection, using the greedy algorithm of
    Kundu and Misra [1]_ to test each candidate weight.  The running time is
    $O(B n \log n)$, where $n$ is the number of nodes and $B$ is the number
    of candidates tested.
    For integer weights with total $W$, $B = O(\log W)$ for $W \geq 2$.

    The search uses no tolerance.  If every weight is an integer, the
    arithmetic is exact at any magnitude and the result is optimal.
    If any weight has a non-integer type, all weights are converted to floats.
    Integers larger than $2^{53}$ may lose precision in this conversion.
    Rounding can affect the partition, and the total weight must be finite.

    References
    ----------
    .. [1] S. Kundu and J. Misra, "A linear tree partitioning algorithm",
       *SIAM Journal on Computing*, vol. 6, no. 1, pp. 151–154, 1977.
       https://doi.org/10.1137/0206011

    Examples
    --------
    With no weights, parts are measured by their number of nodes:

    >>> G = nx.path_graph(6)
    >>> nx.min_max_tree_partition(G, 3)
    [frozenset({0, 1}), frozenset({2, 3}), frozenset({4, 5})]

    With node weights:

    >>> G = nx.path_graph(4)
    >>> nx.set_node_attributes(G, {0: 3, 1: 1, 2: 1, 3: 4}, "weight")
    >>> nx.min_max_tree_partition(G, 2, node_weight="weight")
    [frozenset({2, 3}), frozenset({0, 1})]
    """
    root, parent, node_w, edge_w = _rooted_weights(T, node_weight, edge_weight)
    _validate_q(T, q)

    order = [*reversed(parent), root]  # children before parents
    children = {v: [] for v in T}
    for v, u in parent.items():
        children[u].append(v)

    def probe(threshold):
        part = {}  # weight of the part hanging from each node
        load = {}  # what merging that part would add to the parent's part
        cuts = []
        rejected = math.inf  # smallest merged weight that did not fit
        for v in order:
            w = node_w[v]
            for c in sorted(children[v], key=load.__getitem__):
                if w + load[c] <= threshold:
                    w += load[c]
                else:
                    cuts.append((c, v))
                    rejected = min(rejected, w + load[c])
            part[v] = w
            load[v] = w + edge_w.get(v, 0)
        if len(cuts) < q:
            return cuts, max([part[root], *(part[c] for c, _ in cuts)])
        # Raising the threshold to any value in [threshold, rejected)
        # leaves every merge and cut unchanged.
        return None, rejected

    # The whole tree is one feasible part; no part is lighter than a node.
    cuts, whole = probe(math.inf)
    if whole == math.inf:
        raise nx.NetworkXError("total tree weight overflowed")
    cuts = _search(probe, cuts, whole, max(node_w.values()))
    # Splitting parts further cannot make the heaviest part heavier.
    cut = set(cuts)
    uncut = (e for e in parent.items() if e not in cut)
    cuts.extend(itertools.islice(uncut, q - 1 - len(cuts)))
    return _sorted_parts(T, cuts, parent, node_w, edge_w, reverse=True)


@nx.utils.not_implemented_for("directed")
@nx.utils.not_implemented_for("multigraph")
@nx._dispatchable(
    graphs="T", node_attrs={"node_weight": 1}, edge_attrs={"edge_weight": 1}
)
def max_min_tree_partition(T, q, node_weight=None, edge_weight=None):
    r"""Partition a tree into `q` parts maximizing the weight of the lightest.

    Removes ``q - 1`` edges from the tree `T` so that the lightest of the
    resulting `q` connected parts is as heavy as possible.

    By default, a part's weight is its number of nodes. Specify one or the
    other of `node_weight` and `edge_weight` to sum node or edge weights
    instead. If edges are used as weights, only uncut edges (those within a part)
    count.

    Parameters
    ----------
    T : NetworkX Graph
        An undirected tree.

    q : int
        Number of parts. Must satisfy ``1 <= q <= len(T)``.

    node_weight : string or None, optional (default None)
        Node attribute to sum. A missing attribute defaults to 1.

    edge_weight : string or None, optional (default None)
        Edge attribute to sum within each part. A missing attribute defaults to 1.

    Returns
    -------
    partition : list of frozensets
        The node sets of the `q` parts, lightest first.

    Raises
    ------
    NetworkXNotImplemented
        If `T` is directed or a multigraph.

    NetworkXPointlessConcept
        If `T` has no nodes.

    NotATree
        If `T` is not a tree.

    NetworkXError
        If `q` is not an integer between 1 and ``len(T)``,
        more than one weight attribute is specified,
        a selected weight is not a finite nonnegative real number,
        or a floating-point weight sum overflows.

    See Also
    --------
    min_max_tree_partition

    Notes
    -----
    The optimal weight is found by bisection, using the greedy algorithm of
    Perl and Schach [1]_ to test each candidate weight.  The running time is
    $O(B n + q \log q)$, where $n$ is the number of nodes and $B$ is the
    number of candidates tested. Sorting the $q$ parts takes $O(q \log q)$.
    For integer weights with total $W$, $B = O(\log W)$ for $W \geq 2$.

    The search uses no tolerance.  If every weight is an integer, the
    arithmetic is exact at any magnitude and the result is optimal.
    If any weight has a non-integer type, all weights are converted to floats.
    Integers larger than $2^{53}$ may lose precision in this conversion.
    Rounding can affect the partition, and the total weight must be finite.

    References
    ----------
    .. [1] Y. Perl and S. R. Schach, "Max-Min Tree Partitioning",
       *Journal of the ACM*, vol. 28, no. 1, pp. 5–15, 1981.
       https://doi.org/10.1145/322234.322236

    Examples
    --------
    With no weights, parts are measured by their number of nodes:

    >>> G = nx.path_graph(7)
    >>> [len(part) for part in nx.max_min_tree_partition(G, 2)]
    [3, 4]

    With node weights:

    >>> G = nx.path_graph(4)
    >>> nx.set_node_attributes(G, {0: 1, 1: 5, 2: 5, 3: 2}, "weight")
    >>> nx.max_min_tree_partition(G, 2, node_weight="weight")
    [frozenset({0, 1}), frozenset({2, 3})]
    """
    _, parent, node_w, edge_w = _rooted_weights(T, node_weight, edge_weight)
    _validate_q(T, q)

    def probe(threshold):
        part = dict(node_w)  # weight of the part hanging from each node
        cuts = []
        for v, u in reversed(parent.items()):
            if part[v] >= threshold:
                cuts.append((v, u))
            else:
                part[u] += part[v] + edge_w[v]
                if part[u] == math.inf:
                    raise nx.NetworkXError("total tree weight overflowed")
        # Exactly the cut-off subtrees, and the root's part if heavy enough.
        heavy = [w for w in part.values() if w >= threshold]
        if len(heavy) >= q:
            return cuts, min(heavy)
        # Lowering the threshold preserves every cut and merge as long
        # as it stays strictly above the heaviest light subtree.
        return None, max(w for w in part.values() if w < threshold)

    # Cutting every edge is feasible; no part is heavier than the whole tree.
    cuts, lightest = probe(0)
    cuts = _search(probe, cuts, lightest, probe(math.inf)[1])
    # Merging parts cannot make the lightest part lighter, as long as the
    # root's part, the only one that may be light, is merged with another.
    # The last cut always borders the root's part, so undo the last cuts.
    return _sorted_parts(T, cuts[: q - 1], parent, node_w, edge_w, reverse=False)
