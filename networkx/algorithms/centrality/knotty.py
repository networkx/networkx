"""Knotty-centrality measures for finding the connective core of a network."""

import networkx as nx
from networkx.utils import not_implemented_for

__all__ = ["knotty_center", "knotty_centrality"]


@not_implemented_for("multigraph")
@nx._dispatchable(edge_attrs="weight")
def knotty_centrality(G, nodes, weight=None):
    r"""Compute the knotty-centrality of a node subset in a graph.

    The knotty-centrality of a subgraph $S$ of $G$ measures how densely
    connected the nodes in $S$ are, weighted by the proportion of the
    graph's total betweenness centrality contained within $S$ [1]_:

    .. math::

        KC(S) = \text{density}(G[S]) \sum_{i \in S} bc(i)

    where $bc(i) = BC(i) / \sum_{j \in G} BC(j)$ is the normalized
    betweenness centrality of node $i$, and $\text{density}(G[S])$ is
    the simple-graph density of the induced subgraph on $S$ (excluding
    self-loops).

    Parameters
    ----------
    G : graph
        A NetworkX Graph or DiGraph.

    nodes : iterable
        Container of nodes defining the subset $S$. Must contain at least
        two distinct nodes present in `G`.

    weight : None or string, optional (default=None)
        If None, all edge weights are considered equal. Otherwise holds
        the name of the edge attribute used as weight when computing
        betweenness centrality.

    Returns
    -------
    kc : float
        The knotty-centrality score of `nodes` in `G`, in the range
        ``[0.0, 1.0]``. Returns ``0.0`` if all nodes in `G` have zero
        betweenness centrality.

    Raises
    ------
    NetworkXError
        If `nodes` contains fewer than 2 distinct nodes.
    NodeNotFound
        If any node in `nodes` is not in `G`.
    NetworkXNotImplemented
        If `G` is a multigraph.

    See Also
    --------
    knotty_center
    betweenness_centrality

    References
    ----------
    .. [1] Shanahan M, Wildie M (2012) Knotty-Centrality: Finding the
       Connective Core of a Complex Network. PLoS ONE 7(5): e36579.
       https://doi.org/10.1371/journal.pone.0036579

    Examples
    --------
    >>> G = nx.barbell_graph(4, 2)
    >>> round(nx.knotty_centrality(G, [4, 5]), 4)
    0.5263
    """
    subset = set(nodes)
    n = len(subset)
    if n < 2:
        raise nx.NetworkXError("Knotty centrality requires at least 2 distinct nodes.")
    if not subset.issubset(G):
        missing = subset - set(G)
        raise nx.NodeNotFound(f"Nodes {missing} are not in G.")

    bc = nx.betweenness_centrality(G, weight=weight, normalized=False)
    bc_sum = sum(bc.values())
    if bc_sum == 0:
        return 0.0

    bc_subset = sum(bc[u] for u in subset) / bc_sum
    edges = sum(1 for u, v in G.subgraph(subset).edges() if u != v)
    factor = 1 if G.is_directed() else 2
    density = (factor * edges) / (n * (n - 1))
    return density * bc_subset


def _count_incident_edges(node, current_nodes, directed, succ, pred):
    """Count simple edges between `node` and `current_nodes` in O(|current_nodes|)."""
    if directed:
        node_succ = succ[node]
        node_pred = pred[node]
        return sum((u in node_succ) + (u in node_pred) for u in current_nodes)
    node_adj = succ[node]
    return sum(u in node_adj for u in current_nodes)


def _best_seed_edge(G, bc, directed, factor, succ):
    """Find the 2-node edge with maximum knotty centrality in O(|E|)."""
    best_nodes = []
    best_edges = 0
    best_bc = 0.0
    best_kc = 0.0

    for u, v in G.edges():
        if u == v:
            continue
        edges = 1 + (1 if directed and u in succ[v] else 0)
        cand_bc = bc[u] + bc[v]
        cand_kc = (factor * edges * cand_bc) / 2.0
        if cand_kc > best_kc:
            best_kc = cand_kc
            best_nodes = [u, v]
            best_edges = edges
            best_bc = cand_bc

    return best_nodes, best_edges, best_bc, best_kc


def _best_batch_subset(
    choices,
    current_nodes,
    current_edges,
    current_bc,
    current_kc,
    bc,
    directed,
    factor,
    succ,
    pred,
):
    """Exhaustively search subsets of `choices` combined with `current_nodes`."""
    best_nodes = list(current_nodes)
    best_edges = current_edges
    best_bc = current_bc
    best_kc = current_kc
    working = list(current_nodes)

    def _dfs(idx, edges, bc_tot):
        nonlocal best_nodes, best_edges, best_bc, best_kc
        if idx == len(choices):
            return

        # Skip choices[idx]
        _dfs(idx + 1, edges, bc_tot)

        # Include choices[idx]
        node = choices[idx]
        added = _count_incident_edges(node, working, directed, succ, pred)
        next_edges = edges + added
        next_bc = bc_tot + bc[node]
        working.append(node)
        next_n = len(working)

        if next_n >= 2:
            kc = (factor * next_edges * next_bc) / (next_n * (next_n - 1))
            if kc > best_kc:
                best_kc = kc
                best_nodes = working.copy()
                best_edges = next_edges
                best_bc = next_bc

        _dfs(idx + 1, next_edges, next_bc)
        working.pop()

    _dfs(0, current_edges, current_bc)
    return best_nodes, best_edges, best_bc, best_kc


@not_implemented_for("multigraph")
@nx._dispatchable(edge_attrs="weight")
def knotty_center(G, weight=None, exhaustive_limit=10):
    """Find the connective core (knotty center) of a graph.

    Uses the heuristic search from Shanahan and Wildie (2012) [1]_ to find
    a subset of nodes with maximum knotty-centrality:

    1. Rank nodes by indirect betweenness centrality (a node's normalized
       betweenness plus the sum of its neighbors' normalized betweenness).
    2. Iteratively run exhaustive subset search over the top
       `exhaustive_limit` remaining nodes while the score improves.
    3. Refine the result with a greedy hill-climbing phase adding single
       nodes that further improve the score.

    Parameters
    ----------
    G : graph
        A NetworkX Graph or DiGraph.

    weight : None or string, optional (default=None)
        If None, all edge weights are considered equal. Otherwise holds
        the name of the edge attribute used as weight when computing
        betweenness centrality.

    exhaustive_limit : int, optional (default=10)
        Maximum number of candidate nodes evaluated in each exhaustive
        search batch (evaluates up to ``2**exhaustive_limit`` subsets per
        batch). Must be at least 1.

    Returns
    -------
    core : set
        The set of nodes forming the knotty center of `G`. Returns an
        empty set if `G` has fewer than 2 nodes or all nodes have zero
        betweenness centrality.

    Raises
    ------
    NetworkXError
        If `exhaustive_limit` is less than 1.
    NetworkXNotImplemented
        If `G` is a multigraph.

    See Also
    --------
    knotty_centrality
    betweenness_centrality

    References
    ----------
    .. [1] Shanahan M, Wildie M (2012) Knotty-Centrality: Finding the
       Connective Core of a Complex Network. PLoS ONE 7(5): e36579.
       https://doi.org/10.1371/journal.pone.0036579

    Examples
    --------
    >>> G = nx.barbell_graph(4, 2)
    >>> sorted(nx.knotty_center(G))
    [4, 5]
    """
    if exhaustive_limit < 1:
        raise nx.NetworkXError("exhaustive_limit must be at least 1.")
    if len(G) < 2:
        return set()

    bc = nx.betweenness_centrality(G, weight=weight, normalized=False)
    bc_sum = sum(bc.values())
    if bc_sum == 0:
        return set()
    bc = {u: val / bc_sum for u, val in bc.items()}

    directed = G.is_directed()
    factor = 1 if directed else 2
    succ = G.adj
    pred = G.pred if directed else None

    # Phase 1: Rank nodes by indirect betweenness centrality
    bc2 = {}
    for u in G:
        if directed:
            nbrs = (set(succ[u]) | set(pred[u])) - {u}
        else:
            nbrs = set(succ[u]) - {u}
        bc2[u] = bc[u] + sum(bc[v] for v in nbrs)

    nodes_left = sorted(G.nodes(), key=lambda u: bc2[u], reverse=True)

    current_nodes = []
    current_edges = 0
    current_bc = 0.0
    current_kc = 0.0

    # Phase 2: Batched exhaustive search with incremental edge/BC updates
    improving = True
    while improving and nodes_left:
        choices = nodes_left[:exhaustive_limit]
        best_nodes, best_edges, best_bc, best_kc = _best_batch_subset(
            choices,
            current_nodes,
            current_edges,
            current_bc,
            current_kc,
            bc,
            directed,
            factor,
            succ,
            pred,
        )

        if best_kc > current_kc:
            current_nodes = best_nodes
            current_edges = best_edges
            current_bc = best_bc
            current_kc = best_kc
            chosen_set = set(current_nodes)
            nodes_left = [u for u in nodes_left if u not in chosen_set]
        elif not current_nodes:
            # Top batch formed an independent set (or exhaustive_limit == 1);
            # seed from the highest-scoring 2-node edge and continue searching.
            current_nodes, current_edges, current_bc, current_kc = _best_seed_edge(
                G, bc, directed, factor, succ
            )
            if current_nodes:
                chosen_set = set(current_nodes)
                nodes_left = [u for u in nodes_left if u not in chosen_set]
            else:
                improving = False
        else:
            improving = False

    # Phase 3: Greedy hill-climbing refinement
    improving = True
    while improving and nodes_left:
        best_node = None
        best_kc = current_kc
        best_edges = current_edges
        best_bc = current_bc

        for node in nodes_left:
            added = _count_incident_edges(node, current_nodes, directed, succ, pred)
            cand_edges = current_edges + added
            cand_bc = current_bc + bc[node]
            cand_n = len(current_nodes) + 1
            if cand_n >= 2:
                cand_kc = (factor * cand_edges * cand_bc) / (cand_n * (cand_n - 1))
                if cand_kc > best_kc:
                    best_kc = cand_kc
                    best_node = node
                    best_edges = cand_edges
                    best_bc = cand_bc

        if best_node is not None:
            current_nodes.append(best_node)
            current_edges = best_edges
            current_bc = best_bc
            current_kc = best_kc
            nodes_left.remove(best_node)
        else:
            improving = False

    return set(current_nodes)
