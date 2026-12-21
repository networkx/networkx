"""Hubs and authorities analysis of graph structure."""

import networkx as nx

__all__ = ["hits"]


@nx._dispatchable(preserve_edge_attrs={"G": {"weight": 1}})
def hits(
    G,
    max_iter=100,
    tol=1.0e-8,
    nstart=None,
    normalized=True,
    *,
    method="power_iteration",
):
    """Returns HITS hubs and authorities values for nodes.

    The HITS algorithm computes two numbers for a node.
    Authorities estimates the node value based on the incoming links.
    Hubs estimates the node value based on outgoing links.

    Parameters
    ----------
    G : graph
      A NetworkX graph

    max_iter : integer, optional
      Maximum number of iterations in power method.

    tol : float, optional
      Error tolerance used to check convergence in power method iteration.

    nstart : dictionary, optional
      Starting value of each node for power method iteration.

    normalized : bool (default=True)
       Normalize results by the sum of all of the values.

    method : string (default="power_iteration")
       The implementation to use, one of "power_iteration" or "svd".
       The "svd" method computes the values from the largest singular
       value/vectors of the adjacency matrix using
       ``scipy.sparse.linalg.svds``.

    Returns
    -------
    (hubs,authorities) : two-tuple of dictionaries
       Two dictionaries keyed by node containing the hub and authority
       values.

    Raises
    ------
    PowerIterationFailedConvergence
        If the algorithm fails to converge to the specified tolerance
        within the specified number of iterations of the power iteration
        method.

    ValueError
        If `method` is not one of "power_iteration" or "svd".

    Examples
    --------
    >>> G = nx.path_graph(4)
    >>> h, a = nx.hits(G)

    Notes
    -----
    With ``method="power_iteration"``, the eigenvector calculation is done
    by the power iteration method and has no guarantee of convergence. The
    iteration will stop after `max_iter` iterations or when the change in
    the hub values between two successive iterations is smaller than `tol`.
    With ``method="svd"``, `max_iter` and `tol` are passed to
    ``scipy.sparse.linalg.svds``.

    The HITS algorithm was designed for directed graphs but this
    algorithm does not check if the input graph is directed and will
    execute on undirected graphs.

    References
    ----------
    .. [1] A. Langville and C. Meyer,
       "A survey of eigenvector methods of web information retrieval."
       https://epubs.siam.org/doi/epdf/10.1137/S0036144503424786
    .. [2] Jon Kleinberg,
       Authoritative sources in a hyperlinked environment
       Journal of the ACM 46 (5): 604-32, 1999.
       https://www.cs.cornell.edu/home/kleinber/auth.pdf
       doi:10.1145/324133.324140.
    """
    if method == "power_iteration":
        return _hits_power_iteration(G, max_iter, tol, nstart, normalized)
    if method == "svd":
        return _hits_svd(G, max_iter, tol, nstart, normalized)
    raise ValueError(f"method not supported: {method}")


def _hits_power_iteration(G, max_iter=100, tol=1.0e-8, nstart=None, normalized=True):
    import numpy as np

    N = len(G)
    if N == 0:
        return {}, {}
    nodelist = list(G)
    A = nx.adjacency_matrix(G, nodelist=nodelist, dtype=float)

    if nstart is None:
        h = np.full(N, 1.0 / N)
    else:
        missing = G.nodes - nstart.keys()
        if missing:
            raise nx.NetworkXError(
                f"nstart must have a value for every node; missing: {missing}"
            )
        h = np.array([nstart[node] for node in nodelist], dtype=float)
        s = h.sum()
        if s == 0:
            raise nx.NetworkXError("nstart values must not sum to zero")
        h = h / s

    if max_iter <= 0:
        raise nx.PowerIterationFailedConvergence(max_iter)

    for _ in range(max_iter):
        hlast = h
        a = h @ A
        h = A @ a
        h /= h.max()
        if np.abs(h - hlast).sum() < tol:
            break
    else:
        raise nx.PowerIterationFailedConvergence(max_iter)

    if normalized:
        h /= h.sum()
        a /= a.sum()
    else:
        a /= a.max()
    hubs = dict(zip(nodelist, map(float, h)))
    authorities = dict(zip(nodelist, map(float, a)))
    return hubs, authorities


def _hits_svd(G, max_iter=100, tol=1.0e-8, nstart=None, normalized=True):
    import numpy as np
    import scipy as sp

    if len(G) == 0:
        return {}, {}
    A = nx.adjacency_matrix(G, nodelist=list(G), dtype=float)

    if nstart is not None:
        nstart = np.array(list(nstart.values()))
    if max_iter <= 0:
        raise nx.PowerIterationFailedConvergence(max_iter)
    try:
        # Pass an explicit rng so a globally-seeded NumPy RNG (e.g. set during
        # test collection or by another library) cannot leak into svds. Newer
        # SciPy emits a FutureWarning when the global RNG was seeded and no
        # rng is given; with v0 supplied the decomposition is deterministic,
        # so the rng value does not affect the result.
        _, _, vt = sp.sparse.linalg.svds(
            A, k=1, v0=nstart, maxiter=max_iter, tol=tol, rng=0
        )
    except sp.sparse.linalg.ArpackNoConvergence as exc:
        raise nx.PowerIterationFailedConvergence(max_iter) from exc

    a = vt.flatten().real
    h = A @ a
    if normalized:
        h /= h.sum()
        a /= a.sum()
    hubs = dict(zip(G, map(float, h)))
    authorities = dict(zip(G, map(float, a)))
    return hubs, authorities


def _hits_python(G, max_iter=100, tol=1.0e-8, nstart=None, normalized=True):
    if isinstance(G, nx.MultiGraph | nx.MultiDiGraph):
        raise Exception("hits() not defined for graphs with multiedges.")
    if len(G) == 0:
        return {}, {}
    # choose fixed starting vector if not given
    if nstart is None:
        h = dict.fromkeys(G, 1.0 / G.number_of_nodes())
    else:
        h = nstart
        # normalize starting vector
        s = 1.0 / sum(h.values())
        for k in h:
            h[k] *= s
    for _ in range(max_iter):  # power iteration: make up to max_iter iterations
        hlast = h
        h = dict.fromkeys(hlast.keys(), 0)
        a = dict.fromkeys(hlast.keys(), 0)
        # this "matrix multiply" looks odd because it is
        # doing a left multiply a^T=hlast^T*G
        for n in h:
            for nbr in G[n]:
                a[nbr] += hlast[n] * G[n][nbr].get("weight", 1)
        # now multiply h=Ga
        for n in h:
            for nbr in G[n]:
                h[n] += a[nbr] * G[n][nbr].get("weight", 1)
        # normalize vector
        s = 1.0 / max(h.values())
        for n in h:
            h[n] *= s
        # normalize vector
        s = 1.0 / max(a.values())
        for n in a:
            a[n] *= s
        # check convergence, l1 norm
        err = sum(abs(h[n] - hlast[n]) for n in h)
        if err < tol:
            break
    else:
        raise nx.PowerIterationFailedConvergence(max_iter)
    if normalized:
        s = 1.0 / sum(a.values())
        for n in a:
            a[n] *= s
        s = 1.0 / sum(h.values())
        for n in h:
            h[n] *= s
    return h, a


def _hits_numpy(G, normalized=True):
    """Returns HITS hubs and authorities values for nodes.

    The HITS algorithm computes two numbers for a node.
    Authorities estimates the node value based on the incoming links.
    Hubs estimates the node value based on outgoing links.

    Parameters
    ----------
    G : graph
      A NetworkX graph

    normalized : bool (default=True)
       Normalize results by the sum of all of the values.

    Returns
    -------
    (hubs,authorities) : two-tuple of dictionaries
       Two dictionaries keyed by node containing the hub and authority
       values.

    Examples
    --------
    >>> G = nx.path_graph(4)

    The `hubs` and `authorities` are given by the eigenvectors corresponding to the
    maximum eigenvalues of the hubs_matrix and the authority_matrix, respectively.

    The ``hubs`` and ``authority`` matrices are computed from the adjacency
    matrix:

    >>> adj_ary = nx.to_numpy_array(G)
    >>> hubs_matrix = adj_ary @ adj_ary.T
    >>> authority_matrix = adj_ary.T @ adj_ary

    `_hits_numpy` maps the eigenvector corresponding to the maximum eigenvalue
    of the respective matrices to the nodes in `G`:

    >>> from networkx.algorithms.link_analysis.hits_alg import _hits_numpy
    >>> hubs, authority = _hits_numpy(G)

    Notes
    -----
    The eigenvector calculation uses NumPy's interface to LAPACK.

    The HITS algorithm was designed for directed graphs but this
    algorithm does not check if the input graph is directed and will
    execute on undirected graphs.

    References
    ----------
    .. [1] A. Langville and C. Meyer,
       "A survey of eigenvector methods of web information retrieval."
       http://citeseer.ist.psu.edu/713792.html
    .. [2] Jon Kleinberg,
       Authoritative sources in a hyperlinked environment
       Journal of the ACM 46 (5): 604-32, 1999.
       doi:10.1145/324133.324140.
       http://www.cs.cornell.edu/home/kleinber/auth.pdf.
    """
    import numpy as np

    if len(G) == 0:
        return {}, {}
    adj_ary = nx.to_numpy_array(G)
    # Hub matrix
    H = adj_ary @ adj_ary.T
    e, ev = np.linalg.eigh(H)
    # eigenvector for the maximum eigenvalue. All same sign by Perron-Frob. Make sign +.
    h = np.abs(ev[:, np.argmax(e)])
    # Authority matrix
    A = adj_ary.T @ adj_ary
    e, ev = np.linalg.eigh(A)
    # eigenvector for the maximum eigenvalue. All same sign by Perron-Frob. Make sign +.
    a = np.abs(ev[:, np.argmax(e)])
    if normalized:
        h /= h.sum()
        a /= a.sum()
    else:
        h /= h.max()
        a /= a.max()
    hubs = dict(zip(G, map(float, h)))
    authorities = dict(zip(G, map(float, a)))
    return hubs, authorities
