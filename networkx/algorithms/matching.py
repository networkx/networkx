"""Functions for computing and verifying matchings in a graph."""

from collections import deque
from itertools import repeat

import networkx as nx
from networkx.utils import not_implemented_for

__all__ = [
    "is_matching",
    "is_maximal_matching",
    "is_perfect_matching",
    "max_cardinality_matching_gabow",
    "max_weight_matching",
    "min_weight_matching",
    "maximal_matching",
]


@not_implemented_for("multigraph")
@not_implemented_for("directed")
@nx._dispatchable
def maximal_matching(G):
    r"""Find a maximal matching in the graph.

    A matching is a subset of edges in which no node occurs more than once.
    A maximal matching cannot add more edges and still be a matching.

    Parameters
    ----------
    G : NetworkX graph
        Undirected graph

    Returns
    -------
    matching : set
        A maximal matching of the graph.

    Examples
    --------
    >>> G = nx.Graph([(1, 2), (1, 3), (2, 3), (2, 4), (3, 5), (4, 5)])
    >>> sorted(nx.maximal_matching(G))
    [(1, 2), (3, 5)]

    Notes
    -----
    The algorithm greedily selects a maximal matching M of the graph G
    (i.e. no superset of M exists). It runs in $O(|E|)$ time.
    """
    matching = set()
    nodes = set()
    for edge in G.edges():
        # If the edge isn't covered, add it to the matching
        # then remove neighborhood of u and v from consideration.
        u, v = edge
        if u not in nodes and v not in nodes and u != v:
            matching.add(edge)
            nodes.update(edge)
    return matching


def matching_dict_to_set(matching):
    """Converts matching dict format to matching set format

    Converts a dictionary representing a matching (as returned by
    :func:`max_weight_matching`) to a set representing a matching (as
    returned by :func:`maximal_matching`).

    In the definition of maximal matching adopted by NetworkX,
    self-loops are not allowed, so the provided dictionary is expected
    to never have any mapping from a key to itself. However, the
    dictionary is expected to have mirrored key/value pairs, for
    example, key ``u`` with value ``v`` and key ``v`` with value ``u``.

    """
    edges = set()
    for edge in matching.items():
        u, v = edge
        if (v, u) in edges or edge in edges:
            continue
        if u == v:
            raise nx.NetworkXError(f"Selfloops cannot appear in matchings {edge}")
        edges.add(edge)
    return edges


@nx._dispatchable
def is_matching(G, matching):
    """Return True if ``matching`` is a valid matching of ``G``

    A *matching* in a graph is a set of edges in which no two distinct
    edges share a common endpoint. Each node is incident to at most one
    edge in the matching. The edges are said to be independent.

    Parameters
    ----------
    G : NetworkX graph

    matching : dict or set
        A dictionary or set representing a matching. If a dictionary, it
        must have ``matching[u] == v`` and ``matching[v] == u`` for each
        edge ``(u, v)`` in the matching. If a set, it must have elements
        of the form ``(u, v)``, where ``(u, v)`` is an edge in the
        matching.

    Returns
    -------
    bool
        Whether the given set or dictionary represents a valid matching
        in the graph.

    Raises
    ------
    NetworkXError
        If the proposed matching has an edge to a node not in G.
        Or if the matching is not a collection of 2-tuple edges.

    Examples
    --------
    >>> G = nx.Graph([(1, 2), (1, 3), (2, 3), (2, 4), (3, 5), (4, 5)])
    >>> nx.is_maximal_matching(G, {1: 3, 2: 4})  # using dict to represent matching
    True

    >>> nx.is_matching(G, {(1, 3), (2, 4)})  # using set to represent matching
    True

    """
    if isinstance(matching, dict):
        matching = matching_dict_to_set(matching)

    nodes = set()
    for edge in matching:
        if len(edge) != 2:
            raise nx.NetworkXError(f"matching has non-2-tuple edge {edge}")
        u, v = edge
        if u not in G or v not in G:
            raise nx.NetworkXError(f"matching contains edge {edge} with node not in G")
        if u == v:
            return False
        if not G.has_edge(u, v):
            return False
        if u in nodes or v in nodes:
            return False
        nodes.update(edge)
    return True


@nx._dispatchable
def is_maximal_matching(G, matching):
    """Return True if ``matching`` is a maximal matching of ``G``

    A *maximal matching* in a graph is a matching in which adding any
    edge would cause the set to no longer be a valid matching.

    Parameters
    ----------
    G : NetworkX graph

    matching : dict or set
        A dictionary or set representing a matching. If a dictionary, it
        must have ``matching[u] == v`` and ``matching[v] == u`` for each
        edge ``(u, v)`` in the matching. If a set, it must have elements
        of the form ``(u, v)``, where ``(u, v)`` is an edge in the
        matching.

    Returns
    -------
    bool
        Whether the given set or dictionary represents a valid maximal
        matching in the graph.

    Examples
    --------
    >>> G = nx.Graph([(1, 2), (1, 3), (2, 3), (3, 4), (3, 5)])
    >>> nx.is_maximal_matching(G, {(1, 2), (3, 4)})
    True

    """
    if isinstance(matching, dict):
        matching = matching_dict_to_set(matching)
    # If the given set is not a matching, then it is not a maximal matching.
    edges = set()
    nodes = set()
    for edge in matching:
        if len(edge) != 2:
            raise nx.NetworkXError(f"matching has non-2-tuple edge {edge}")
        u, v = edge
        if u not in G or v not in G:
            raise nx.NetworkXError(f"matching contains edge {edge} with node not in G")
        if u == v:
            return False
        if not G.has_edge(u, v):
            return False
        if u in nodes or v in nodes:
            return False
        nodes.update(edge)
        edges.add(edge)
        edges.add((v, u))
    # A matching is maximal if adding any new edge from G to it
    # causes the resulting set to match some node twice.
    # Be careful to check for adding selfloops
    for u, v in G.edges:
        if (u, v) not in edges:
            # could add edge (u, v) to edges and have a bigger matching
            if u not in nodes and v not in nodes and u != v:
                return False
    return True


@nx._dispatchable
def is_perfect_matching(G, matching):
    """Return True if ``matching`` is a perfect matching for ``G``

    A *perfect matching* in a graph is a matching in which exactly one edge
    is incident upon each vertex.

    Parameters
    ----------
    G : NetworkX graph

    matching : dict or set
        A dictionary or set representing a matching. If a dictionary, it
        must have ``matching[u] == v`` and ``matching[v] == u`` for each
        edge ``(u, v)`` in the matching. If a set, it must have elements
        of the form ``(u, v)``, where ``(u, v)`` is an edge in the
        matching.

    Returns
    -------
    bool
        Whether the given set or dictionary represents a valid perfect
        matching in the graph.

    Examples
    --------
    >>> G = nx.Graph([(1, 2), (1, 3), (2, 3), (2, 4), (3, 5), (4, 5), (4, 6)])
    >>> my_match = {1: 2, 3: 5, 4: 6}
    >>> nx.is_perfect_matching(G, my_match)
    True

    """
    if isinstance(matching, dict):
        matching = matching_dict_to_set(matching)

    nodes = set()
    for edge in matching:
        if len(edge) != 2:
            raise nx.NetworkXError(f"matching has non-2-tuple edge {edge}")
        u, v = edge
        if u not in G or v not in G:
            raise nx.NetworkXError(f"matching contains edge {edge} with node not in G")
        if u == v:
            return False
        if not G.has_edge(u, v):
            return False
        if u in nodes or v in nodes:
            return False
        nodes.update(edge)
    return len(nodes) == len(G)


@not_implemented_for("multigraph")
@not_implemented_for("directed")
@nx._dispatchable(edge_attrs="weight")
def min_weight_matching(G, weight="weight"):
    """Compute a minimum-weight maximum-cardinality matching of `G`.

    The minimum-weight maximum-cardinality matching is the matching
    that has the minimum weight among all maximum-cardinality matchings.

    Use the maximum-weight algorithm with edge weights subtracted
    from the maximum weight of all edges.

    A matching is a subset of edges in which no node occurs more than once.
    The weight of a matching is the sum of the weights of its edges.
    A maximal matching cannot add more edges and still be a matching.
    The cardinality of a matching is the number of matched edges.

    This method replaces the edge weights with 1 plus the maximum edge weight
    minus the original edge weight.

    new_weight = (max_weight + 1) - edge_weight

    then runs :func:`max_weight_matching` with the new weights.
    The max weight matching with these new weights corresponds
    to the min weight matching using the original weights.
    Adding 1 to the max edge weight keeps all edge weights positive
    and as integers if they started as integers.

    Read the documentation of `max_weight_matching` for more information.

    Parameters
    ----------
    G : NetworkX graph
      Undirected graph

    weight : string, optional (default='weight')
       Edge data key corresponding to the edge weight.
       If key not found, uses 1 as weight.

    Returns
    -------
    matching : set
        A minimal weight matching of the graph.

    See Also
    --------
    max_weight_matching
    """
    if len(G.edges) == 0:
        return max_weight_matching(G, maxcardinality=True, weight=weight)
    G_edges = G.edges(data=weight, default=1)
    max_weight = 1 + max(w for _, _, w in G_edges)
    InvG = nx.Graph()
    edges = ((u, v, max_weight - w) for u, v, w in G_edges)
    InvG.add_weighted_edges_from(edges, weight=weight)
    return max_weight_matching(InvG, maxcardinality=True, weight=weight)


@not_implemented_for("multigraph")
@not_implemented_for("directed")
@nx._dispatchable(edge_attrs="weight")
def max_weight_matching(G, maxcardinality=False, weight="weight"):
    """Compute a maximum-weighted matching of G.

    A matching is a subset of edges in which no node occurs more than once.
    The weight of a matching is the sum of the weights of its edges.
    A maximal matching cannot add more edges and still be a matching.
    The cardinality of a matching is the number of matched edges.

    Parameters
    ----------
    G : NetworkX graph
      Undirected graph

    maxcardinality : bool, optional (default=False)
       If maxcardinality is True, compute the maximum-cardinality matching
       with maximum weight among all maximum-cardinality matchings.

    weight : string, optional (default='weight')
       Edge data key corresponding to the edge weight.
       If key not found, uses 1 as weight.


    Returns
    -------
    matching : set
        A maximal matching of the graph.

     Examples
    --------
    >>> G = nx.Graph()
    >>> edges = [(1, 2, 6), (1, 3, 2), (2, 3, 1), (2, 4, 7), (3, 5, 9), (4, 5, 3)]
    >>> G.add_weighted_edges_from(edges)
    >>> sorted(nx.max_weight_matching(G))
    [(2, 4), (5, 3)]

    Notes
    -----
    If G has edges with weight attributes the edge data are used as
    weight values else the weights are assumed to be 1.

    This function takes time O(number_of_nodes ** 3).

    If all edge weights are integers, the algorithm uses only integer
    computations.  If floating point weights are used, the algorithm
    could return a slightly suboptimal matching due to numeric
    precision errors.

    This method is based on the "blossom" method for finding augmenting
    paths and the "primal-dual" method for finding a matching of maximum
    weight, both methods invented by Jack Edmonds [1]_.

    Bipartite graphs can also be matched using the functions present in
    :mod:`networkx.algorithms.bipartite.matching`.

    References
    ----------
    .. [1] "Efficient Algorithms for Finding Maximum Matching in Graphs",
       Zvi Galil, ACM Computing Surveys, 1986.
    """
    #
    # The algorithm is taken from "Efficient Algorithms for Finding Maximum
    # Matching in Graphs" by Zvi Galil, ACM Computing Surveys, 1986.
    # It is based on the "blossom" method for finding augmenting paths and
    # the "primal-dual" method for finding a matching of maximum weight, both
    # methods invented by Jack Edmonds.
    #
    # A C program for maximum weight matching by Ed Rothberg was used
    # extensively to validate this new code.
    #
    # Many terms used in the code comments are explained in the paper
    # by Galil. You will probably need the paper to make sense of this code.
    #

    class NoNode:
        """Dummy value which is different from any node."""

    class Blossom:
        """Representation of a non-trivial blossom or sub-blossom."""

        __slots__ = ["childs", "edges", "mybestedges"]

        # b.childs is an ordered list of b's sub-blossoms, starting with
        # the base and going round the blossom.

        # b.edges is the list of b's connecting edges, such that
        # b.edges[i] = (v, w) where v is a vertex in b.childs[i]
        # and w is a vertex in b.childs[wrap(i+1)].

        # If b is a top-level S-blossom,
        # b.mybestedges is a list of least-slack edges to neighboring
        # S-blossoms, or None if no such list has been computed yet.
        # This is used for efficient computation of delta3.

        # Generate the blossom's leaf vertices.
        def leaves(self):
            stack = [*self.childs]
            while stack:
                t = stack.pop()
                if isinstance(t, Blossom):
                    stack.extend(t.childs)
                else:
                    yield t

    # Get a list of vertices.
    gnodes = list(G)
    if not gnodes:
        return set()  # don't bother with empty graphs

    # Find the maximum edge weight.
    maxweight = 0
    allinteger = True
    for i, j, d in G.edges(data=True):
        wt = d.get(weight, 1)
        if i != j and wt > maxweight:
            maxweight = wt
        allinteger = allinteger and (str(type(wt)).split("'")[1] in ("int", "long"))

    # If v is a matched vertex, mate[v] is its partner vertex.
    # If v is a single vertex, v does not occur as a key in mate.
    # Initially all vertices are single; updated during augmentation.
    mate = {}

    # If b is a top-level blossom,
    # label.get(b) is None if b is unlabeled (free),
    #                 1 if b is an S-blossom,
    #                 2 if b is a T-blossom.
    # The label of a vertex is found by looking at the label of its top-level
    # containing blossom.
    # If v is a vertex inside a T-blossom, label[v] is 2 iff v is reachable
    # from an S-vertex outside the blossom.
    # Labels are assigned during a stage and reset after each augmentation.
    label = {}

    # If b is a labeled top-level blossom,
    # labeledge[b] = (v, w) is the edge through which b obtained its label
    # such that w is a vertex in b, or None if b's base vertex is single.
    # If w is a vertex inside a T-blossom and label[w] == 2,
    # labeledge[w] = (v, w) is an edge through which w is reachable from
    # outside the blossom.
    labeledge = {}

    # If v is a vertex, inblossom[v] is the top-level blossom to which v
    # belongs.
    # If v is a top-level vertex, inblossom[v] == v since v is itself
    # a (trivial) top-level blossom.
    # Initially all vertices are top-level trivial blossoms.
    inblossom = dict(zip(gnodes, gnodes))

    # If b is a sub-blossom,
    # blossomparent[b] is its immediate parent (sub-)blossom.
    # If b is a top-level blossom, blossomparent[b] is None.
    blossomparent = dict(zip(gnodes, repeat(None)))

    # If b is a (sub-)blossom,
    # blossombase[b] is its base VERTEX (i.e. recursive sub-blossom).
    blossombase = dict(zip(gnodes, gnodes))

    # If w is a free vertex (or an unreached vertex inside a T-blossom),
    # bestedge[w] = (v, w) is the least-slack edge from an S-vertex,
    # or None if there is no such edge.
    # If b is a (possibly trivial) top-level S-blossom,
    # bestedge[b] = (v, w) is the least-slack edge to a different S-blossom
    # (v inside b), or None if there is no such edge.
    # This is used for efficient computation of delta2 and delta3.
    bestedge = {}

    # If v is a vertex,
    # dualvar[v] = 2 * u(v) where u(v) is the v's variable in the dual
    # optimization problem (if all edge weights are integers, multiplication
    # by two ensures that all values remain integers throughout the algorithm).
    # Initially, u(v) = maxweight / 2.
    dualvar = dict(zip(gnodes, repeat(maxweight)))

    # If b is a non-trivial blossom,
    # blossomdual[b] = z(b) where z(b) is b's variable in the dual
    # optimization problem.
    blossomdual = {}

    # If (v, w) in allowedge or (w, v) in allowedg, then the edge
    # (v, w) is known to have zero slack in the optimization problem;
    # otherwise the edge may or may not have zero slack.
    allowedge = {}

    # Queue of newly discovered S-vertices.
    queue = []

    # Return 2 * slack of edge (v, w) (does not work inside blossoms).
    def slack(v, w):
        return dualvar[v] + dualvar[w] - 2 * G[v][w].get(weight, 1)

    # Assign label t to the top-level blossom containing vertex w,
    # coming through an edge from vertex v.
    def assignLabel(w, t, v):
        b = inblossom[w]
        assert label.get(w) is None and label.get(b) is None
        label[w] = label[b] = t
        if v is not None:
            labeledge[w] = labeledge[b] = (v, w)
        else:
            labeledge[w] = labeledge[b] = None
        bestedge[w] = bestedge[b] = None
        if t == 1:
            # b became an S-vertex/blossom; add it(s vertices) to the queue.
            if isinstance(b, Blossom):
                queue.extend(b.leaves())
            else:
                queue.append(b)
        elif t == 2:
            # b became a T-vertex/blossom; assign label S to its mate.
            # (If b is a non-trivial blossom, its base is the only vertex
            # with an external mate.)
            base = blossombase[b]
            assignLabel(mate[base], 1, base)

    # Trace back from vertices v and w to discover either a new blossom
    # or an augmenting path. Return the base vertex of the new blossom,
    # or NoNode if an augmenting path was found.
    def scanBlossom(v, w):
        # Trace back from v and w, placing breadcrumbs as we go.
        path = []
        base = NoNode
        while v is not NoNode:
            # Look for a breadcrumb in v's blossom or put a new breadcrumb.
            b = inblossom[v]
            if label[b] & 4:
                base = blossombase[b]
                break
            assert label[b] == 1
            path.append(b)
            label[b] = 5
            # Trace one step back.
            if labeledge[b] is None:
                # The base of blossom b is single; stop tracing this path.
                assert blossombase[b] not in mate
                v = NoNode
            else:
                assert labeledge[b][0] == mate[blossombase[b]]
                v = labeledge[b][0]
                b = inblossom[v]
                assert label[b] == 2
                # b is a T-blossom; trace one more step back.
                v = labeledge[b][0]
            # Swap v and w so that we alternate between both paths.
            if w is not NoNode:
                v, w = w, v
        # Remove breadcrumbs.
        for b in path:
            label[b] = 1
        # Return base vertex, if we found one.
        return base

    # Construct a new blossom with given base, through S-vertices v and w.
    # Label the new blossom as S; set its dual variable to zero;
    # relabel its T-vertices to S and add them to the queue.
    def addBlossom(base, v, w):
        bb = inblossom[base]
        bv = inblossom[v]
        bw = inblossom[w]
        # Create blossom.
        b = Blossom()
        blossombase[b] = base
        blossomparent[b] = None
        blossomparent[bb] = b
        # Make list of sub-blossoms and their interconnecting edge endpoints.
        b.childs = path = []
        b.edges = edgs = [(v, w)]
        # Trace back from v to base.
        while bv != bb:
            # Add bv to the new blossom.
            blossomparent[bv] = b
            path.append(bv)
            edgs.append(labeledge[bv])
            assert label[bv] == 2 or (
                label[bv] == 1 and labeledge[bv][0] == mate[blossombase[bv]]
            )
            # Trace one step back.
            v = labeledge[bv][0]
            bv = inblossom[v]
        # Add base sub-blossom; reverse lists.
        path.append(bb)
        path.reverse()
        edgs.reverse()
        # Trace back from w to base.
        while bw != bb:
            # Add bw to the new blossom.
            blossomparent[bw] = b
            path.append(bw)
            edgs.append((labeledge[bw][1], labeledge[bw][0]))
            assert label[bw] == 2 or (
                label[bw] == 1 and labeledge[bw][0] == mate[blossombase[bw]]
            )
            # Trace one step back.
            w = labeledge[bw][0]
            bw = inblossom[w]
        # Set label to S.
        assert label[bb] == 1
        label[b] = 1
        labeledge[b] = labeledge[bb]
        # Set dual variable to zero.
        blossomdual[b] = 0
        # Relabel vertices.
        for v in b.leaves():
            if label[inblossom[v]] == 2:
                # This T-vertex now turns into an S-vertex because it becomes
                # part of an S-blossom; add it to the queue.
                queue.append(v)
            inblossom[v] = b
        # Compute b.mybestedges.
        bestedgeto = {}
        for bv in path:
            if isinstance(bv, Blossom):
                if bv.mybestedges is not None:
                    # Walk this subblossom's least-slack edges.
                    nblist = bv.mybestedges
                    # The sub-blossom won't need this data again.
                    bv.mybestedges = None
                else:
                    # This subblossom does not have a list of least-slack
                    # edges; get the information from the vertices.
                    nblist = [
                        (v, w) for v in bv.leaves() for w in G.neighbors(v) if v != w
                    ]
            else:
                nblist = [(bv, w) for w in G.neighbors(bv) if bv != w]
            for k in nblist:
                (i, j) = k
                if inblossom[j] == b:
                    i, j = j, i
                bj = inblossom[j]
                if (
                    bj != b
                    and label.get(bj) == 1
                    and ((bj not in bestedgeto) or slack(i, j) < slack(*bestedgeto[bj]))
                ):
                    bestedgeto[bj] = k
            # Forget about least-slack edge of the subblossom.
            bestedge[bv] = None
        b.mybestedges = list(bestedgeto.values())
        # Select bestedge[b].
        mybestedge = None
        bestedge[b] = None
        for k in b.mybestedges:
            kslack = slack(*k)
            if mybestedge is None or kslack < mybestslack:
                mybestedge = k
                mybestslack = kslack
        bestedge[b] = mybestedge

    # Expand the given top-level blossom.
    def expandBlossom(b, endstage):
        # This is an obnoxiously complicated recursive function for the sake of
        # a stack-transformation.  So, we hack around the complexity by using
        # a trampoline pattern.  By yielding the arguments to each recursive
        # call, we keep the actual callstack flat.

        def _recurse(b, endstage):
            # Convert sub-blossoms into top-level blossoms.
            for s in b.childs:
                blossomparent[s] = None
                if isinstance(s, Blossom):
                    if endstage and blossomdual[s] == 0:
                        # Recursively expand this sub-blossom.
                        yield s
                    else:
                        for v in s.leaves():
                            inblossom[v] = s
                else:
                    inblossom[s] = s
            # If we expand a T-blossom during a stage, its sub-blossoms must be
            # relabeled.
            if (not endstage) and label.get(b) == 2:
                # Start at the sub-blossom through which the expanding
                # blossom obtained its label, and relabel sub-blossoms untili
                # we reach the base.
                # Figure out through which sub-blossom the expanding blossom
                # obtained its label initially.
                entrychild = inblossom[labeledge[b][1]]
                # Decide in which direction we will go round the blossom.
                j = b.childs.index(entrychild)
                if j & 1:
                    # Start index is odd; go forward and wrap.
                    j -= len(b.childs)
                    jstep = 1
                else:
                    # Start index is even; go backward.
                    jstep = -1
                # Move along the blossom until we get to the base.
                v, w = labeledge[b]
                while j != 0:
                    # Relabel the T-sub-blossom.
                    if jstep == 1:
                        p, q = b.edges[j]
                    else:
                        q, p = b.edges[j - 1]
                    label[w] = None
                    label[q] = None
                    assignLabel(w, 2, v)
                    # Step to the next S-sub-blossom and note its forward edge.
                    allowedge[(p, q)] = allowedge[(q, p)] = True
                    j += jstep
                    if jstep == 1:
                        v, w = b.edges[j]
                    else:
                        w, v = b.edges[j - 1]
                    # Step to the next T-sub-blossom.
                    allowedge[(v, w)] = allowedge[(w, v)] = True
                    j += jstep
                # Relabel the base T-sub-blossom WITHOUT stepping through to
                # its mate (so don't call assignLabel).
                bw = b.childs[j]
                label[w] = label[bw] = 2
                labeledge[w] = labeledge[bw] = (v, w)
                bestedge[bw] = None
                # Continue along the blossom until we get back to entrychild.
                j += jstep
                while b.childs[j] != entrychild:
                    # Examine the vertices of the sub-blossom to see whether
                    # it is reachable from a neighboring S-vertex outside the
                    # expanding blossom.
                    bv = b.childs[j]
                    if label.get(bv) == 1:
                        # This sub-blossom just got label S through one of its
                        # neighbors; leave it be.
                        j += jstep
                        continue
                    if isinstance(bv, Blossom):
                        for v in bv.leaves():
                            if label.get(v):
                                break
                    else:
                        v = bv
                    # If the sub-blossom contains a reachable vertex, assign
                    # label T to the sub-blossom.
                    if label.get(v):
                        assert label[v] == 2
                        assert inblossom[v] == bv
                        label[v] = None
                        label[mate[blossombase[bv]]] = None
                        assignLabel(v, 2, labeledge[v][0])
                    j += jstep
            # Remove the expanded blossom entirely.
            label.pop(b, None)
            labeledge.pop(b, None)
            bestedge.pop(b, None)
            del blossomparent[b]
            del blossombase[b]
            del blossomdual[b]

        # Now, we apply the trampoline pattern.  We simulate a recursive
        # callstack by maintaining a stack of generators, each yielding a
        # sequence of function arguments.  We grow the stack by appending a call
        # to _recurse on each argument tuple, and shrink the stack whenever a
        # generator is exhausted.
        stack = [_recurse(b, endstage)]
        while stack:
            top = stack[-1]
            for s in top:
                stack.append(_recurse(s, endstage))
                break
            else:
                stack.pop()

    # Swap matched/unmatched edges over an alternating path through blossom b
    # between vertex v and the base vertex. Keep blossom bookkeeping
    # consistent.
    def augmentBlossom(b, v):
        # This is an obnoxiously complicated recursive function for the sake of
        # a stack-transformation.  So, we hack around the complexity by using
        # a trampoline pattern.  By yielding the arguments to each recursive
        # call, we keep the actual callstack flat.

        def _recurse(b, v):
            # Bubble up through the blossom tree from vertex v to an immediate
            # sub-blossom of b.
            t = v
            while blossomparent[t] != b:
                t = blossomparent[t]
            # Recursively deal with the first sub-blossom.
            if isinstance(t, Blossom):
                yield (t, v)
            # Decide in which direction we will go round the blossom.
            i = j = b.childs.index(t)
            if i & 1:
                # Start index is odd; go forward and wrap.
                j -= len(b.childs)
                jstep = 1
            else:
                # Start index is even; go backward.
                jstep = -1
            # Move along the blossom until we get to the base.
            while j != 0:
                # Step to the next sub-blossom and augment it recursively.
                j += jstep
                t = b.childs[j]
                if jstep == 1:
                    w, x = b.edges[j]
                else:
                    x, w = b.edges[j - 1]
                if isinstance(t, Blossom):
                    yield (t, w)
                # Step to the next sub-blossom and augment it recursively.
                j += jstep
                t = b.childs[j]
                if isinstance(t, Blossom):
                    yield (t, x)
                # Match the edge connecting those sub-blossoms.
                mate[w] = x
                mate[x] = w
            # Rotate the list of sub-blossoms to put the new base at the front.
            b.childs = b.childs[i:] + b.childs[:i]
            b.edges = b.edges[i:] + b.edges[:i]
            blossombase[b] = blossombase[b.childs[0]]
            assert blossombase[b] == v

        # Now, we apply the trampoline pattern.  We simulate a recursive
        # callstack by maintaining a stack of generators, each yielding a
        # sequence of function arguments.  We grow the stack by appending a call
        # to _recurse on each argument tuple, and shrink the stack whenever a
        # generator is exhausted.
        stack = [_recurse(b, v)]
        while stack:
            top = stack[-1]
            for args in top:
                stack.append(_recurse(*args))
                break
            else:
                stack.pop()

    # Swap matched/unmatched edges over an alternating path between two
    # single vertices. The augmenting path runs through S-vertices v and w.
    def augmentMatching(v, w):
        for s, j in ((v, w), (w, v)):
            # Match vertex s to vertex j. Then trace back from s
            # until we find a single vertex, swapping matched and unmatched
            # edges as we go.
            while 1:
                bs = inblossom[s]
                assert label[bs] == 1
                assert (labeledge[bs] is None and blossombase[bs] not in mate) or (
                    labeledge[bs][0] == mate[blossombase[bs]]
                )
                # Augment through the S-blossom from s to base.
                if isinstance(bs, Blossom):
                    augmentBlossom(bs, s)
                # Update mate[s]
                mate[s] = j
                # Trace one step back.
                if labeledge[bs] is None:
                    # Reached single vertex; stop.
                    break
                t = labeledge[bs][0]
                bt = inblossom[t]
                assert label[bt] == 2
                # Trace one more step back.
                s, j = labeledge[bt]
                # Augment through the T-blossom from j to base.
                assert blossombase[bt] == t
                if isinstance(bt, Blossom):
                    augmentBlossom(bt, j)
                # Update mate[j]
                mate[j] = s

    # Verify that the optimum solution has been reached.
    def verifyOptimum():
        if maxcardinality:
            # Vertices may have negative dual;
            # find a constant non-negative number to add to all vertex duals.
            vdualoffset = max(0, -min(dualvar.values()))
        else:
            vdualoffset = 0
        # 0. all dual variables are non-negative
        assert min(dualvar.values()) + vdualoffset >= 0
        assert len(blossomdual) == 0 or min(blossomdual.values()) >= 0
        # 0. all edges have non-negative slack and
        # 1. all matched edges have zero slack;
        for i, j, d in G.edges(data=True):
            wt = d.get(weight, 1)
            if i == j:
                continue  # ignore self-loops
            s = dualvar[i] + dualvar[j] - 2 * wt
            iblossoms = [i]
            jblossoms = [j]
            while blossomparent[iblossoms[-1]] is not None:
                iblossoms.append(blossomparent[iblossoms[-1]])
            while blossomparent[jblossoms[-1]] is not None:
                jblossoms.append(blossomparent[jblossoms[-1]])
            iblossoms.reverse()
            jblossoms.reverse()
            for bi, bj in zip(iblossoms, jblossoms):
                if bi != bj:
                    break
                s += 2 * blossomdual[bi]
            assert s >= 0
            if mate.get(i) == j or mate.get(j) == i:
                assert mate[i] == j and mate[j] == i
                assert s == 0
        # 2. all single vertices have zero dual value;
        for v in gnodes:
            assert (v in mate) or dualvar[v] + vdualoffset == 0
        # 3. all blossoms with positive dual value are full.
        for b in blossomdual:
            if blossomdual[b] > 0:
                assert len(b.edges) % 2 == 1
                for i, j in b.edges[1::2]:
                    assert mate[i] == j and mate[j] == i
        # Ok.

    # Main loop: continue until no further improvement is possible.
    while 1:
        # Each iteration of this loop is a "stage".
        # A stage finds an augmenting path and uses that to improve
        # the matching.

        # Remove labels from top-level blossoms/vertices.
        label.clear()
        labeledge.clear()

        # Forget all about least-slack edges.
        bestedge.clear()
        for b in blossomdual:
            b.mybestedges = None

        # Loss of labeling means that we can not be sure that currently
        # allowable edges remain allowable throughout this stage.
        allowedge.clear()

        # Make queue empty.
        queue[:] = []

        # Label single blossoms/vertices with S and put them in the queue.
        for v in gnodes:
            if (v not in mate) and label.get(inblossom[v]) is None:
                assignLabel(v, 1, None)

        # Loop until we succeed in augmenting the matching.
        augmented = 0
        while 1:
            # Each iteration of this loop is a "substage".
            # A substage tries to find an augmenting path;
            # if found, the path is used to improve the matching and
            # the stage ends. If there is no augmenting path, the
            # primal-dual method is used to pump some slack out of
            # the dual variables.

            # Continue labeling until all vertices which are reachable
            # through an alternating path have got a label.
            while queue and not augmented:
                # Take an S vertex from the queue.
                v = queue.pop()
                assert label[inblossom[v]] == 1

                # Scan its neighbors:
                for w in G.neighbors(v):
                    if w == v:
                        continue  # ignore self-loops
                    # w is a neighbor to v
                    bv = inblossom[v]
                    bw = inblossom[w]
                    if bv == bw:
                        # this edge is internal to a blossom; ignore it
                        continue
                    if (v, w) not in allowedge:
                        kslack = slack(v, w)
                        if kslack <= 0:
                            # edge k has zero slack => it is allowable
                            allowedge[(v, w)] = allowedge[(w, v)] = True
                    if (v, w) in allowedge:
                        if label.get(bw) is None:
                            # (C1) w is a free vertex;
                            # label w with T and label its mate with S (R12).
                            assignLabel(w, 2, v)
                        elif label.get(bw) == 1:
                            # (C2) w is an S-vertex (not in the same blossom);
                            # follow back-links to discover either an
                            # augmenting path or a new blossom.
                            base = scanBlossom(v, w)
                            if base is not NoNode:
                                # Found a new blossom; add it to the blossom
                                # bookkeeping and turn it into an S-blossom.
                                addBlossom(base, v, w)
                            else:
                                # Found an augmenting path; augment the
                                # matching and end this stage.
                                augmentMatching(v, w)
                                augmented = 1
                                break
                        elif label.get(w) is None:
                            # w is inside a T-blossom, but w itself has not
                            # yet been reached from outside the blossom;
                            # mark it as reached (we need this to relabel
                            # during T-blossom expansion).
                            assert label[bw] == 2
                            label[w] = 2
                            labeledge[w] = (v, w)
                    elif label.get(bw) == 1:
                        # keep track of the least-slack non-allowable edge to
                        # a different S-blossom.
                        if bestedge.get(bv) is None or kslack < slack(*bestedge[bv]):
                            bestedge[bv] = (v, w)
                    elif label.get(w) is None:
                        # w is a free vertex (or an unreached vertex inside
                        # a T-blossom) but we can not reach it yet;
                        # keep track of the least-slack edge that reaches w.
                        if bestedge.get(w) is None or kslack < slack(*bestedge[w]):
                            bestedge[w] = (v, w)

            if augmented:
                break

            # There is no augmenting path under these constraints;
            # compute delta and reduce slack in the optimization problem.
            # (Note that our vertex dual variables, edge slacks and delta's
            # are pre-multiplied by two.)
            deltatype = -1
            delta = deltaedge = deltablossom = None

            # Compute delta1: the minimum value of any vertex dual.
            if not maxcardinality:
                deltatype = 1
                delta = min(dualvar.values())

            # Compute delta2: the minimum slack on any edge between
            # an S-vertex and a free vertex.
            for v in G.nodes():
                if label.get(inblossom[v]) is None and bestedge.get(v) is not None:
                    d = slack(*bestedge[v])
                    if deltatype == -1 or d < delta:
                        delta = d
                        deltatype = 2
                        deltaedge = bestedge[v]

            # Compute delta3: half the minimum slack on any edge between
            # a pair of S-blossoms.
            for b in blossomparent:
                if (
                    blossomparent[b] is None
                    and label.get(b) == 1
                    and bestedge.get(b) is not None
                ):
                    kslack = slack(*bestedge[b])
                    if allinteger:
                        assert (kslack % 2) == 0
                        d = kslack // 2
                    else:
                        d = kslack / 2.0
                    if deltatype == -1 or d < delta:
                        delta = d
                        deltatype = 3
                        deltaedge = bestedge[b]

            # Compute delta4: minimum z variable of any T-blossom.
            for b in blossomdual:
                if (
                    blossomparent[b] is None
                    and label.get(b) == 2
                    and (deltatype == -1 or blossomdual[b] < delta)
                ):
                    delta = blossomdual[b]
                    deltatype = 4
                    deltablossom = b

            if deltatype == -1:
                # No further improvement possible; max-cardinality optimum
                # reached. Do a final delta update to make the optimum
                # verifiable.
                assert maxcardinality
                deltatype = 1
                delta = max(0, min(dualvar.values()))

            # Update dual variables according to delta.
            for v in gnodes:
                if label.get(inblossom[v]) == 1:
                    # S-vertex: 2*u = 2*u - 2*delta
                    dualvar[v] -= delta
                elif label.get(inblossom[v]) == 2:
                    # T-vertex: 2*u = 2*u + 2*delta
                    dualvar[v] += delta
            for b in blossomdual:
                if blossomparent[b] is None:
                    if label.get(b) == 1:
                        # top-level S-blossom: z = z + 2*delta
                        blossomdual[b] += delta
                    elif label.get(b) == 2:
                        # top-level T-blossom: z = z - 2*delta
                        blossomdual[b] -= delta

            # Take action at the point where minimum delta occurred.
            if deltatype == 1:
                # No further improvement possible; optimum reached.
                break
            elif deltatype == 2:
                # Use the least-slack edge to continue the search.
                (v, w) = deltaedge
                assert label[inblossom[v]] == 1
                allowedge[(v, w)] = allowedge[(w, v)] = True
                queue.append(v)
            elif deltatype == 3:
                # Use the least-slack edge to continue the search.
                (v, w) = deltaedge
                allowedge[(v, w)] = allowedge[(w, v)] = True
                assert label[inblossom[v]] == 1
                queue.append(v)
            elif deltatype == 4:
                # Expand the least-z blossom.
                expandBlossom(deltablossom, False)

            # End of a this substage.

        # Paranoia check that the matching is symmetric.
        for v in mate:
            assert mate[mate[v]] == v

        # Stop when no more augmenting path can be found.
        if not augmented:
            break

        # End of a stage; expand all S-blossoms which have zero dual.
        for b in list(blossomdual.keys()):
            if b not in blossomdual:
                continue  # already expanded
            if blossomparent[b] is None and label.get(b) == 1 and blossomdual[b] == 0:
                expandBlossom(b, True)

    # Verify that we reached the optimum solution (only for integer weights).
    if allinteger:
        verifyOptimum()

    return matching_dict_to_set(mate)


@not_implemented_for("multigraph")
@not_implemented_for("directed")
@nx._dispatchable
def max_cardinality_matching_gabow(G):
    r"""Compute a maximum cardinality matching using Gabow's algorithm.

    A matching is a subset of edges in which no node occurs more than once.
    A maximum cardinality matching is a matching with the largest possible
    number of edges. This function finds one with the algorithm of Gabow
    [1]_, which treats each search for augmenting paths as a maximum weight
    matching problem: matched edges get weight 2 and unmatched edges weight
    0, so that a maximum weight augmenting path is a shortest augmenting
    path. Each iteration finds a maximal set of vertex-disjoint shortest
    augmenting paths and augments along all of them, so
    :math:`O(\sqrt{n})` iterations suffice, each taking
    :math:`O((n + m) \alpha(n))` time.

    Parameters
    ----------
    G : NetworkX graph
        Undirected graph. Self-loops are ignored.

    Returns
    -------
    matching : set
        A maximum cardinality matching of the graph, as a set of edges
        ``(u, v)``. Each matched edge appears in only one orientation.

    Raises
    ------
    NetworkXNotImplemented
        If `G` is directed or a multigraph.

    NetworkXAlgorithmError
        If an internal consistency check fails. This indicates a bug in the
        implementation, not a problem with the input graph.

    See Also
    --------
    max_weight_matching
    maximal_matching
    networkx.algorithms.bipartite.matching.hopcroft_karp_matching

    Notes
    -----
    Each iteration has two parts [1]_, [2]_:

    1. One search of Edmonds' weighted matching algorithm, with the weights
       above, finds the length of the shortest augmenting paths. Dual
       adjustments are tracked by a single global counter :math:`\Delta`,
       and edges wait in a FIFO bucket queue indexed by the value of
       :math:`\Delta` at which they become tight; :math:`\Delta` never
       exceeds :math:`n/2`. The blossoms formed before the last dual
       adjustment are then contracted, giving a graph :math:`H` whose
       augmenting paths correspond one-to-one to the shortest augmenting
       paths of `G`.
    2. A path-preserving depth-first search on :math:`H` finds a maximal set
       of vertex-disjoint augmenting paths. Each one is lifted back to `G`
       and the matching is augmented along it.

    The loop stops when part 1 finds no augmenting path. The total running
    time is :math:`O(\sqrt{n} (n + m) \alpha(n))`, where :math:`\alpha` is
    the inverse Ackermann function from the union-find structure (union by
    size and path compression) used for blossoms; this is
    :math:`O(\sqrt{n} m \alpha(n))` when `G` has no isolated nodes.

    This function is a port of the authors' C++ implementation
    ``GabowBeautified.h``, published on Kurt Mehlhorn's companion page for
    [2]_ (https://people.mpi-inf.mpg.de/~mehlhorn/CompanionPageGenMatchingImplementation.html)
    and described in detail in [3]_. Its recursive procedures are written
    with explicit stacks, so that long paths and cycles do not exceed
    Python's recursion limit. It differs from that implementation in three
    ways:

    - The search starts from a greedy matching built by scanning the nodes:
      each unmatched node is matched to its first unmatched neighbor. The
      C++ implementation scans edges instead. Both are valid starting
      matchings, but they can differ on the same graph and so lead to
      different numbers of iterations.
    - An edge taken from the bucket queue as a candidate for a blossom or an
      augmenting path is first checked to be still tight, as in the authors'
      later implementation ``GabowRevised.h`` from the same page.
    - In part 1, a tight edge between two even nodes in different search
      trees is recognized in constant time by comparing the roots of the
      trees. The C++ implementation walks up both trees to decide this,
      which can take :math:`\Theta(m \Delta)` time in one iteration; the
      walk is done here only when the edge closes a blossom, where its cost
      is bounded by the size of the blossom.

    References
    ----------
    .. [1] Harold N. Gabow, "The Weighted Matching Approach to Maximum
       Cardinality Matching", Fundamenta Informaticae 154 (2017), 109-130.
       https://doi.org/10.3233/FI-2017-1555
    .. [2] Kurt Mehlhorn and Romina Nobahari, "Gabow's O(sqrt(n) m) Maximum
       Cardinality Matching Algorithm, Revisited", arXiv:2603.22909 (2026).
       https://arxiv.org/abs/2603.22909
    .. [3] Matin Ansaripour, Alireza Danaei and Kurt Mehlhorn, "Gabow's
       Cardinality Matching Algorithm in General Graphs: Implementation and
       Experiments", arXiv:2409.14849 (2024).
       https://arxiv.org/abs/2409.14849

    Examples
    --------
    >>> G = nx.Graph([(1, 2), (1, 3), (2, 3), (2, 4), (3, 5), (4, 5)])
    >>> len(nx.max_cardinality_matching_gabow(G))
    2

    The Petersen graph has a perfect matching:

    >>> G = nx.petersen_graph()
    >>> M = nx.max_cardinality_matching_gabow(G)
    >>> len(M), nx.is_perfect_matching(G, M)
    (5, True)
    """
    return _max_cardinality_matching_gabow(G)


def _max_cardinality_matching_gabow(G, *, greedy_init=True, stats=None):
    """Implementation of :func:`max_cardinality_matching_gabow`.

    The keyword arguments exist for the test suite only.

    greedy_init : bool (default=True)
        If False, start from the empty matching (as in Gabow's Fig. 1)
        instead of the greedy matching.

    stats : dict or None (default=None)
        If a dict is given, it is filled with ``"iterations"``, a list with
        one ``(path_length, augmentations)`` pair per iteration that found
        an augmenting path; ``"stale_bucket_entries"``, the number of
        bucket-queue entries that failed the tightness recheck; and
        ``"climb_steps"``, a list with the number of Phase 1 climb steps
        (walking up the search trees from a tight even-even edge) in each
        iteration.
    """
    n = G.number_of_nodes()
    if n == 0:
        return set()

    if stats is not None:
        stats["iterations"] = []
        stats["stale_bucket_entries"] = 0
        stats["climb_steps"] = []

    # Adjacency with self-loops removed once, up front (O(m)); self-loops
    # can never appear in a matching, so they are silently dropped rather
    # than rejected.
    adj = {v: [u for u in G[v] if u != v] for v in G}

    # `mate` follows the convention used by max_weight_matching: an
    # unmatched vertex is simply absent as a key (never mapped to None).
    mate = {}

    if greedy_init:
        for v in G:
            if v in mate:
                continue
            for u in adj[v]:
                if u not in mate:
                    mate[v] = u
                    mate[u] = v
                    break
    number_of_iterations = 0

    class _UnionFind:
        """Union-find with path compression and union by size, supporting a
        forced logical representative after a union (``make_rep``) --
        needed because a blossom's base vertex must remain the partition's
        representative, which plain union-by-size does not by itself
        guarantee.

        Union by size on its own picks an essentially *arbitrary* winner
        between the two roots being merged (whichever tree happens to be
        bigger), which is almost never the specific vertex (the blossom
        base) the algorithm needs `find` to report. So the physical tree
        shape (``parent``/``size``, balanced by size and path-compressed
        for O(alpha(n)) amortized find) is kept separate from the
        logical identity each physical root
        currently stands for (``rep``, forced explicitly by ``make_rep``
        after the unions that form a blossom); `find` always resolves to
        the physical root first, then looks up its current logical rep.

        A fresh instance is created for every Phase 1 call, scoped
        implicitly to whichever vertices are touched; this costs O(n) to
        allocate, which summed over the O(sqrt(n)) phases contributes
        O(n**1.5) additional overhead -- within the O(sqrt(n) * m) bound
        whenever m = Omega(n), i.e. for any graph whose matching structure
        actually requires multiple phases.
        """

        __slots__ = ("parent", "rep", "size")

        def __init__(self, elements):
            elements = list(elements)
            self.parent = dict.fromkeys(elements, None)
            for v in elements:
                self.parent[v] = v
            self.rep = dict(self.parent)
            self.size = dict.fromkeys(elements, 1)

        def _find_root(self, x):
            parent = self.parent
            root = x
            while parent[root] != root:
                root = parent[root]
            while parent[x] != root:
                parent[x], x = root, parent[x]
            return root

        def find(self, x):
            return self.rep[self._find_root(x)]

        def union(self, x, y):
            rx, ry = self._find_root(x), self._find_root(y)
            if rx == ry:
                return
            if self.size[rx] < self.size[ry]:
                rx, ry = ry, rx
            self.parent[ry] = rx
            self.size[rx] += self.size[ry]

        def make_rep(self, x):
            root = self._find_root(x)
            if self.rep[root] != x:
                self.rep[root] = x

    class _BucketQueue:
        """Bucket priority queue indexed by dual-adjustment level Delta
        (Sec. 5, "Dual adjustment steps"). Since Delta never exceeds n/2,
        a fixed-size array of buckets gives O(1) insert/pop.
        """

        __slots__ = ("buckets", "size")

        def __init__(self, size):
            self.size = size
            self.buckets = [deque() for _ in range(size)]

        def insert(self, edge, d):
            if d < self.size:
                self.buckets[d].append(edge)

        def pop(self, d):
            if d >= self.size or not self.buckets[d]:
                return None
            return self.buckets[d].popleft()

    def phase1():
        """One search of Edmonds' algorithm (paper Sec. 3, Fig. 2)
        specialized to weight-2/weight-0 cardinality matching. Returns a
        dict describing the minor graph H if a maximum weight (= shortest)
        augmenting path is found, else None.
        """
        # `label[v]` is "EVEN"/"ODD" for v's *current* blossom base once
        # known, "UNLABELED" otherwise; free vertices start EVEN, every
        # other vertex starts UNLABELED (matched vertices are only ever
        # discovered by a grow step, never reset back to UNLABELED).
        label = {v: ("EVEN" if v not in mate else "UNLABELED") for v in G}
        parent = {}
        # bd[v]/bDelta[v] let the current dual value of v be recovered
        # lazily as bd[v] +/- (Delta - bDelta[v]) (sign per label), instead
        # of updating every vertex's dual on every dual adjustment step.
        bd = {v: 1 for v in G}
        bDelta = {v: 0 for v in G}
        # Bridges recorded while shrinking a blossom: for v inside a
        # blossom with base b, (source_bridge[v], target_bridge[v]) is the
        # non-matching edge that closes the blossom on v's side of it.
        source_bridge = {}
        target_bridge = {}
        # `base` is Edmonds' S-bar blossom partition, live during this
        # search; `dbase` accumulates the *maximal positive* blossoms
        # (Construction of H -- ADM24, arXiv:2409.14849, Sec. 2.3.4) and
        # is committed to only once per Delta level.
        base = _UnionFind(G)
        dbase = _UnionFind(G)
        path1 = {}
        path2 = {}
        strue = 0
        T = [v for v in G if v not in mate]
        # The root (free vertex) of each vertex's search tree. Blossoms only
        # merge vertices of one tree, so two even vertices are in different
        # trees exactly when their roots differ.
        tree_root = {v: v for v in T}
        queue = _BucketQueue(n // 2 + 1)
        Delta = 0

        def d(v):
            lbl = label[base.find(v)]
            if lbl == "UNLABELED":
                return 1
            if lbl == "EVEN":
                return bd[v] - (Delta - bDelta[v])
            return bd[v] + (Delta - bDelta[v])

        def scan_edge(u, z):
            # Scan non-matching edge zu from z, which just became EVEN (or
            # was just absorbed into a blossom with base EVEN).
            if mate.get(u) == z or label[base.find(u)] == "ODD":
                return
            p = d(z) + d(u)
            if label[u] == "UNLABELED":
                queue.insert((z, u), Delta + p)
            else:
                queue.insert((z, u), Delta + p // 2)

        def shrink_path(b, x, y, dunions):
            v = base.find(x)
            while v != b:
                base.union(v, b)
                dunions.append(v)
                dunions.append(b)
                v = mate[v]
                base.union(v, b)
                dunions.append(v)
                dunions.append(b)
                base.make_rep(b)
                source_bridge[v] = x
                target_bridge[v] = y
                bd[v] = bd[v] + (Delta - bDelta[v])
                bDelta[v] = Delta
                for u in adj[v]:
                    scan_edge(u, v)
                v = base.find(parent[v])
            dunions.append(b)
            dunions.append(b)

        for v in T:
            for u in adj[v]:
                scan_edge(u, v)

        if stats is not None:
            stats["climb_steps"].append(0)
        found_sap = False
        dunions = []
        while 2 * Delta <= n:
            while True:
                e = queue.pop(Delta)
                if e is None:
                    break
                x, y = e
                if label[base.find(x)] != "EVEN":
                    x, y = y, x
                bx, by = base.find(x), base.find(y)
                if y == mate.get(x) or bx == by or label[by] == "ODD":
                    continue
                if label[by] == "UNLABELED":
                    # Grow step.
                    z = mate[y]
                    bd[y] = bd[z] = 1
                    bDelta[y] = bDelta[z] = Delta
                    parent[z] = y
                    parent[y] = x
                    tree_root[y] = tree_root[z] = tree_root[x]
                    label[y] = "ODD"
                    label[z] = "EVEN"
                    T.append(y)
                    T.append(z)
                    for u in adj[z]:
                        scan_edge(u, z)
                elif (
                    label[bx] == "EVEN"
                    and (bd[x] - (Delta - bDelta[x])) + (bd[y] - (Delta - bDelta[y]))
                    == 0
                ):
                    # label[by] == "EVEN" and the edge is currently tight:
                    # blossom step or augmenting path. The tightness recheck
                    # is necessary here (and only here -- see below) because
                    # a bucket entry is inserted with a PREDICTED future pop
                    # Delta computed from x/y's label at scan time; if y was
                    # UNLABELED when scanned but later becomes ODD and then
                    # EVEN (absorbed into a different blossom) before this
                    # entry is popped, that prediction is stale -- d(y) now
                    # follows the EVEN formula instead of the UNLABELED
                    # constant the entry assumed, so the two sides no longer
                    # sum to zero even though label[by] == "EVEN". Reference:
                    # GabowRevised.h's Delta-loop has the equivalent check
                    # `(label[base(y)] == EVEN) && (lcp[x] + lcp[y] == 2 *
                    # Delta - 2)` guarding this exact branch and nothing else.
                    # Written as the EVEN-branch of d(v) inlined directly
                    # (bd[v] - (Delta - bDelta[v])) rather than as a call to
                    # d(x) + d(y): the equivalent d(x) + d(y) == 0 is slower,
                    # because d()'s own `label[base.find(v)]` dispatch
                    # repeats the base.find() calls already done for bx/by
                    # just above, on every popped entry -- this version
                    # reuses bx (already computed) for the one label check
                    # still needed and never calls base.find() again.
                    # The sibling grow-step branch above (label[by] ==
                    # "UNLABELED") needs no such recheck: EVEN is permanent
                    # for the rest of this search once assigned, and d(v) ==
                    # 1 unconditionally while v stays UNLABELED, so neither
                    # side of a still-UNLABELED entry can have drifted since
                    # it was scanned.
                    if tree_root[x] != tree_root[y]:
                        # Different search trees: xy completes an augmenting
                        # path. Decided in O(1) instead of walking up both
                        # trees to their roots: after the first augmenting
                        # path the bucket is still drained (H must be
                        # complete), and walking up for every such edge
                        # would cost O(depth) each, Theta(m * Delta) in one
                        # iteration in the worst case. GabowBeautified.h
                        # walks up here (same cost); the walk below is now
                        # done only for blossoms, where it is O(size of the
                        # blossom) (Gabow Sec. 5).
                        found_sap = True
                        continue
                    strue += 1
                    hx, hy = bx, by
                    path1[hx] = strue
                    path2[hy] = strue
                    climb = 0
                    while (path1.get(hy) != strue and path2.get(hx) != strue) and (
                        mate.get(hx) is not None or mate.get(hy) is not None
                    ):
                        climb += 1
                        if mate.get(hx) is not None:
                            hx = base.find(parent[mate[hx]])
                            path1[hx] = strue
                        if mate.get(hy) is not None:
                            hy = base.find(parent[mate[hy]])
                            path2[hy] = strue
                    if stats is not None:
                        stats["climb_steps"][-1] += climb
                    if path1.get(hy) == strue or path2.get(hx) == strue:
                        b = hy if path1.get(hy) == strue else hx
                        shrink_path(b, x, y, dunions)
                        shrink_path(b, y, x, dunions)
                    else:
                        found_sap = True
                elif stats is not None:
                    # label[by] == "EVEN" but the tightness recheck above
                    # failed: a stale bucket entry, silently dropped.
                    stats["stale_bucket_entries"] += 1
                # Note: processing continues even after found_sap becomes
                # True, draining every tight edge at this Delta level --
                # H is defined by the *maximal* positive blossoms as of
                # immediately before the last dual adjustment (Sec. 5,
                # "Constructing graph H"), so every blossom step at the
                # final Delta must be completed before H is built below.
            if found_sap:
                break
            i = 0
            while i < len(dunions):
                u, v = dunions[i], dunions[i + 1]
                if u == v:
                    dbase.make_rep(u)
                else:
                    dbase.union(u, v)
                i += 2
            dunions.clear()
            Delta += 1

        if not found_sap:
            return None

        # Build H: contract every maximal positive blossom, keep the tight
        # edges joining distinct blossoms (Sec. 3.3 / Sec. 5).
        rep = {v: dbase.find(v) for v in T}
        contracted_into = {}
        mateHG = {}
        is_edge_of_H = set()
        for v in T:
            contracted_into.setdefault(rep[v], []).append(v)
            mateHG.setdefault(rep[v], None)
        for u in T:
            uh = rep[u]
            for v in adj[u]:
                vh = rep.get(v)
                if vh is None or uh == vh:
                    continue
                w_e = 2 if mate.get(u) == v else 0
                if d(u) + d(v) == w_e:
                    is_edge_of_H.add((u, v))
                    if w_e == 2:
                        mateHG[uh] = vh
                        mateHG[vh] = uh
        return {
            "rep": rep,
            "contracted_into": contracted_into,
            "mateHG": mateHG,
            "is_edge_of_H": is_edge_of_H,
            "dbase": dbase,
            "label": label,
            "parent": parent,
            "source_bridge": source_bridge,
            "target_bridge": target_bridge,
            "Delta": Delta,
        }

    def phase2(H):
        """Path-preserving depth-first search on H (paper Sec. 4, Fig. 4,
        Gabow-Tarjan's ``find_ap_set``/``find_ap``) to find a maximal set
        of vertex-disjoint augmenting paths, lift each one back to G and
        augment along it. Returns the number of augmentations performed.

        H's own blossom partition continues to use Phase 1's `dbase`
        object: an H-node is exactly a `dbase` representative from Phase 1,
        and a Phase 2 blossom step only ever merges such representatives
        further, so no separate union-find is needed (mirrors the
        reference implementation reusing the same partition).
        """
        rep = H["rep"]
        contracted_into = H["contracted_into"]
        mateHG = H["mateHG"]
        is_edge_of_H = H["is_edge_of_H"]
        dbase = H["dbase"]
        label = H["label"]
        parent = H["parent"]
        source_bridge = H["source_bridge"]
        target_bridge = H["target_bridge"]

        labelHG = {}
        parentHG = {}
        even_timeHG = {}
        bridgeHG = {}
        tG = 0

        def edge_iter_for(vh):
            for v in contracted_into[vh]:
                for u in adj[v]:
                    if (v, u) in is_edge_of_H:
                        yield (v, u)

        def trace_HG(start_vh, start_uh):
            """Recover the H-edges of the alternating path from start_vh to
            start_uh (order does not matter -- augmenting only needs the
            *set* of edges to flip, see augment()). Iterative version of
            the paper's ``find_path_in_HG``.
            """
            edges = []
            stack = [(start_vh, start_uh)]
            while stack:
                vh, uh = stack.pop()
                if vh == uh:
                    continue
                if labelHG.get(vh) == "EVEN":
                    mvh = mateHG[vh]
                    pv, pu = parentHG[mvh]
                    edges.append((pv, pu))
                    other = pu if rep[pv] == mvh else pv
                    stack.append((rep[other], uh))
                else:
                    bridge_v, bridge_u = bridgeHG[vh]
                    edges.append((bridge_v, bridge_u))
                    stack.append((rep[bridge_u], rep[mateHG[vh]]))
                    stack.append((rep[bridge_v], uh))
            return edges

        def trace_G(start_v, start_u, mate_pairs):
            """Recover the pairs to (re)match along the even-length
            alternating path from start_v to start_u inside a single
            Phase 1 blossom, via its recorded bridges. Iterative version
            of the paper's ``find_path_in_G``.
            """
            stack = [(start_v, start_u)]
            while stack:
                v, u = stack.pop()
                if v == u:
                    continue
                if label[v] == "EVEN":
                    mv = mate[v]
                    pv = parent[mv]
                    mate_pairs.append((mv, pv))
                    stack.append((pv, u))
                else:
                    sb = source_bridge[v]
                    tb = target_bridge[v]
                    mate_pairs.append((sb, tb))
                    stack.append((sb, mate[v]))
                    stack.append((tb, u))

        def augment(h_edges):
            mate_pairs = []
            for u, v in h_edges:
                mate_pairs.append((u, v))
                trace_G(u, rep[u], mate_pairs)
                trace_G(v, rep[v], mate_pairs)
            for a, b in mate_pairs:
                mate[a] = b
                mate[b] = a

        augmentations = 0
        for root in list(contracted_into):
            if mateHG.get(root) is not None or labelHG.get(root) is not None:
                continue
            labelHG[root] = "EVEN"
            even_timeHG[root] = tG
            tG += 1

            stack = [[root, edge_iter_for(root)]]
            found_h_edges = None
            while stack:
                vh, it = stack[-1]
                nxt = next(it, None)
                if nxt is None:
                    stack.pop()
                    continue
                v, u = nxt
                uh = rep[u]
                if mateHG.get(vh) == uh:
                    continue
                if labelHG.get(uh) is None:
                    parentHG[uh] = (v, u)
                    mateHG_uh = mateHG.get(uh)
                    if mateHG_uh is None:
                        # y is free: xy plus the tree paths to the root
                        # form an augmenting path (Fig. 4, line 2).
                        labelHG[uh] = "ODD"
                        found_h_edges = [(v, u)] + trace_HG(rep[v], root)
                        break
                    labelHG[uh] = "ODD"
                    labelHG[mateHG_uh] = "EVEN"
                    even_timeHG[mateHG_uh] = tG
                    tG += 1
                    stack.append([mateHG_uh, edge_iter_for(mateHG_uh)])
                else:
                    bh = dbase.find(vh)
                    zh = dbase.find(uh)
                    if bh != zh and even_timeHG.get(bh, -1) < even_timeHG.get(zh, -1):
                        # Blossom step (Fig. 4, line 3 "equivalent test":
                        # bh's blossom became outer strictly before zh's).
                        tmp = []
                        endpoints_of_M = []
                        cur = zh
                        while cur != bh:
                            endpoints_of_M.append(cur)
                            cur = mateHG[cur]
                            endpoints_of_M.append(cur)
                            # This walk visits the blossom's odd vertices
                            # u_k, u_{k-1}, ..., u_1 in that order (using
                            # Mehlhorn & Nobahari's notation [2]_, Sec.
                            # 3.1: u_1 is closest to bh). Appending here and
                            # pushing `tmp` onto `stack` below in the same
                            # (u_k ... u_1) order puts u_1 on top, so it is
                            # explored first -- matching the paper's
                            # prescribed order and the reference C++'s
                            # recursive exploration order (which visits u_1
                            # first directly, via tmp.push_front + a plain
                            # forall; the push/pop-order reversal here is
                            # the standard transform for replacing that
                            # recursion with an explicit stack). This order
                            # is required by the proof that each iteration
                            # finds a maximal set of augmenting paths
                            # (Gabow's property (P1), Fig. 4 line 6; M&N Sec.
                            # 3.2, "in this order!!!"). The reverse order
                            # still returns a maximum matching but can need
                            # more iterations (one extra in 2 of 8,010 test
                            # runs).
                            tmp.append(cur)
                            pv, pu = parentHG[cur]
                            other = pu if rep[pv] == cur else pv
                            cur = dbase.find(rep[other])
                        for node in endpoints_of_M:
                            dbase.union(node, bh)
                        dbase.make_rep(bh)
                        for node in tmp:
                            bridgeHG[node] = (v, u)
                        for node in tmp:
                            stack.append([node, edge_iter_for(node)])
            if found_h_edges is not None:
                augment(found_h_edges)
                augmentations += 1

        return augmentations

    while True:
        number_of_iterations += 1
        H = phase1()
        if H is None:
            break
        gained = phase2(H)
        if stats is not None:
            # A shortest augmenting path found at Delta has length 2*Delta - 1.
            stats["iterations"].append((2 * H["Delta"] - 1, gained))
        if gained == 0:
            # Phase 1 found an sap, so Phase 2 must find at least one
            # augmenting path in H (Corollary 3.3); this should be
            # unreachable. Raising (rather than silently breaking) matters
            # because a silent break would return a matching that is not
            # maximum, with no indication that anything went wrong.
            raise nx.NetworkXAlgorithmError(
                "max_cardinality_matching_gabow: phase 1 found an "
                "augmenting path but phase 2 found none in H, which "
                "should be impossible (Corollary 3.3). This indicates a "
                "bug in the algorithm, not a problem with the input "
                "graph; the matching computed so far would not be "
                "maximum."
            )

    return matching_dict_to_set(mate)
