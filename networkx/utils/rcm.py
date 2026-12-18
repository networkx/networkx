"""
Cuthill-McKee ordering of graph nodes to produce sparse matrices
"""

import networkx as nx

from ..utils import arbitrary_element

__all__ = ["cuthill_mckee_ordering", "reverse_cuthill_mckee_ordering"]


def cuthill_mckee_ordering(G, heuristic=None):
    """Generate an ordering (permutation) of the graph nodes to make
    a sparse matrix.

    Uses the Cuthill-McKee heuristic (based on breadth-first search) [1]_.

    Parameters
    ----------
    G : graph
      A NetworkX graph

    heuristic : function, optional
      Function to choose starting node for RCM algorithm.  If None
      a node from a pseudo-peripheral pair is used.  A user-defined function
      can be supplied that takes a graph object and returns a single node.

    Returns
    -------
    nodes : generator
       Generator of nodes in Cuthill-McKee ordering.

    Examples
    --------
    >>> from networkx.utils import cuthill_mckee_ordering
    >>> G = nx.path_graph(4)
    >>> rcm = list(cuthill_mckee_ordering(G))
    >>> A = nx.adjacency_matrix(G, nodelist=rcm)

    Smallest degree node as heuristic function:

    >>> def smallest_degree(G):
    ...     return min(G, key=G.degree)
    >>> rcm = list(cuthill_mckee_ordering(G, heuristic=smallest_degree))


    See Also
    --------
    reverse_cuthill_mckee_ordering

    Notes
    -----
    The bandwidth minimization problem is NP-complete [2]_, so finding an
    ordering of minimum bandwidth is intractable in general.

    When `heuristic` is None (the default), a node from a pseudo-peripheral
    pair is used as the starting node of each connected component. It is
    found by the George-Liu algorithm [3]_, so the default ordering is the
    CM-GL variant rather than the original Cuthill-McKee algorithm [1]_,
    which does not prescribe a pseudo-peripheral starting node.


    References
    ----------
    .. [1] E. Cuthill and J. McKee.
       Reducing the bandwidth of sparse symmetric matrices,
       In Proc. 24th Nat. Conf. ACM, pages 157-172, 1969.
       https://doi.org/10.1145/800195.805928
    .. [2] C. H. Papadimitriou.
       The NP-completeness of the bandwidth minimization problem,
       Computing, 16(3), pages 263-270, 1976.
       https://doi.org/10.1007/BF02280884
    .. [3] A. George and J. W.-H. Liu.
       An Implementation of a Pseudoperipheral Node Finder,
       ACM Transactions on Mathematical Software, 5(3), pages 284-295, 1979.
       https://doi.org/10.1145/355841.355845
    """
    degree = dict(G.degree())
    for c in nx.connected_components(G):
        if heuristic is None:
            # Only used to select the starting node; the traversal below runs
            # on G directly because a component has no edges leaving it.
            start = arbitrary_element(G.subgraph(c))
            start = _pseudo_peripheral_node(G, start, degree)
        else:
            start = heuristic(G.subgraph(c))
        yield from _cuthill_mckee_bfs(G, start, degree)


def reverse_cuthill_mckee_ordering(G, heuristic=None):
    """Generate an ordering (permutation) of the graph nodes to make
    a sparse matrix.

    Uses the reverse Cuthill-McKee heuristic (based on breadth-first search)
    [1]_.

    Parameters
    ----------
    G : graph
      A NetworkX graph

    heuristic : function, optional
      Function to choose starting node for RCM algorithm.  If None
      a node from a pseudo-peripheral pair is used.  A user-defined function
      can be supplied that takes a graph object and returns a single node.

    Returns
    -------
    nodes : generator
       Generator of nodes in reverse Cuthill-McKee ordering.

    Examples
    --------
    >>> from networkx.utils import reverse_cuthill_mckee_ordering
    >>> G = nx.path_graph(4)
    >>> rcm = list(reverse_cuthill_mckee_ordering(G))
    >>> A = nx.adjacency_matrix(G, nodelist=rcm)

    Smallest degree node as heuristic function:

    >>> def smallest_degree(G):
    ...     return min(G, key=G.degree)
    >>> rcm = list(reverse_cuthill_mckee_ordering(G, heuristic=smallest_degree))


    See Also
    --------
    cuthill_mckee_ordering

    Notes
    -----
    The bandwidth minimization problem is NP-complete [2]_, so finding an
    ordering of minimum bandwidth is intractable in general.

    When `heuristic` is None (the default), a node from a pseudo-peripheral
    pair is used as the starting node of each connected component. It is
    found by the George-Liu algorithm [3]_, so the default ordering is the
    CM-GL variant rather than the original Cuthill-McKee algorithm [1]_,
    which does not prescribe a pseudo-peripheral starting node.


    References
    ----------
    .. [1] E. Cuthill and J. McKee.
       Reducing the bandwidth of sparse symmetric matrices,
       In Proc. 24th Nat. Conf. ACM, pages 157-172, 1969.
       https://doi.org/10.1145/800195.805928
    .. [2] C. H. Papadimitriou.
       The NP-completeness of the bandwidth minimization problem,
       Computing, 16(3), pages 263-270, 1976.
       https://doi.org/10.1007/BF02280884
    .. [3] A. George and J. W.-H. Liu.
       An Implementation of a Pseudoperipheral Node Finder,
       ACM Transactions on Mathematical Software, 5(3), pages 284-295, 1979.
       https://doi.org/10.1145/355841.355845
    """
    return reversed(list(cuthill_mckee_ordering(G, heuristic=heuristic)))


def connected_cuthill_mckee_ordering(G, heuristic=None):
    # the cuthill mckee algorithm for connected graphs
    degree = dict(G.degree())
    if heuristic is None:
        start = _pseudo_peripheral_node(G, arbitrary_element(G), degree)
    else:
        start = heuristic(G)
    yield from _cuthill_mckee_bfs(G, start, degree)


def _cuthill_mckee_bfs(G, start, degree):
    # Breadth-first traversal from `start`. The unvisited neighbors of each
    # node are queued in nondecreasing degree order. `degree` maps every node
    # of G to its degree; working with plain dicts and sets avoids going
    # through the DegreeView machinery for every node of the traversal.
    adj = G._adj
    visited = {start}
    order = [start]
    i = 0
    while i < len(order):
        parent = order[i]
        i += 1
        yield parent
        # The generator keeps the set from being pre-sized (as set(dict) is),
        # which preserves the order in which equal-degree neighbors are queued
        # compared to the previous implementation.
        neighbors = set(n for n in adj[parent])  # noqa: C401
        children = sorted(neighbors - visited, key=degree.__getitem__)
        visited.update(children)
        order.extend(children)


def pseudo_peripheral_node(G):
    # helper for cuthill-mckee to find a node in a "pseudo peripheral pair"
    # to use as good starting node
    return _pseudo_peripheral_node(G, arbitrary_element(G), dict(G.degree()))


def _pseudo_peripheral_node(G, u, degree):
    # George-Liu pseudoperipheral node finder starting from `u`.
    # Equivalent to iterating nx.shortest_path_length(G, v) and picking the
    # minimum-degree node of the last BFS level, without materializing the
    # distance dict for every visited node.
    adj = G._adj
    v = u
    lp = 0
    while True:
        visited = {v}
        mark = visited.add
        level = [v]
        l = 0
        while True:
            nextlevel = []
            append = nextlevel.append
            for node in level:
                for nbr in adj[node]:
                    if nbr not in visited:
                        mark(nbr)
                        append(nbr)
            if not nextlevel:
                break
            level = nextlevel
            l += 1
        if l <= lp:
            return v
        lp = l
        # `level` lists the farthest nodes in BFS discovery order, which is
        # the same tie-breaking order as the distance dict of nx.shortest_path_length.
        v = min(level, key=degree.__getitem__)
