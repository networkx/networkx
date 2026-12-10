"""Functions which help end users define customize node_match and
edge_match functions to use during isomorphism checks.
"""

import math
import types
from itertools import permutations

__all__ = [
    "categorical_node_match",
    "categorical_edge_match",
    "categorical_multiedge_match",
    "numerical_node_match",
    "numerical_edge_match",
    "numerical_multiedge_match",
    "generic_node_match",
    "generic_edge_match",
    "generic_multiedge_match",
]


def copyfunc(f, name=None):
    """Returns a deepcopy of a function."""
    return types.FunctionType(
        f.__code__, f.__globals__, name or f.__name__, f.__defaults__, f.__closure__
    )


def allclose(x, y, rtol=1.0000000000000001e-05, atol=1e-08):
    """Returns True if x and y are sufficiently close, elementwise.

    Parameters
    ----------
    rtol : float
        The relative error tolerance.
    atol : float
        The absolute error tolerance.

    """
    # assume finite weights, see numpy.allclose() for reference
    return all(math.isclose(xi, yi, rel_tol=rtol, abs_tol=atol) for xi, yi in zip(x, y))


categorical_doc = """
Returns a comparison function for a categorical node attribute.

The value(s) of the attr(s) must be hashable and comparable via the ==
operator since they are placed into a set([]) object.  If the sets from
G1 and G2 are the same, then the constructed function returns True.

Parameters
----------
attr : string | list
    The name of the categorical node attribute to compare, or a list of categorical
    node attributes to compare.
default : value | list
    When `attr` is a string, the default value for that categorical node attribute.
    Otherwise, a list of default values for each node attributes.

Returns
-------
match : function
    The customized, categorical `node_match` function.

Examples
--------
>>> import networkx.algorithms.isomorphism as iso
>>> nm = iso.categorical_node_match("size", 1)
>>> nm = iso.categorical_node_match(["color", "size"], ["red", 2])

"""


def categorical_node_match(attr, default):
    if isinstance(attr, str):

        def match(data1, data2):
            return data1.get(attr, default) == data2.get(attr, default)

    else:
        if isinstance(default, list):
            attrs = list(zip(attr, default, strict=True))
        else:
            attrs = [(a, default) for a in attr]

        def match(data1, data2):
            return all(data1.get(attr, d) == data2.get(attr, d) for attr, d in attrs)

    return match


categorical_edge_match = copyfunc(categorical_node_match, "categorical_edge_match")


def categorical_multiedge_match(attr, default):
    """Returns a comparison function for a categorical edge attribute of multigraphs.

    The value(s) of the attr(s) must be hashable and comparable via the ``==``
    operator since they are placed into a ``set`` object. If the sets of edge
    attribute values between a pair of nodes in ``G1`` and ``G2`` are equal,
    then the constructed function returns ``True``.

    Parameters
    ----------
    attr : string | list
        The name of the categorical edge attribute to compare, or a list of
        categorical edge attributes to compare.
    default : value | list
        When `attr` is a string, the default value for that categorical edge
        attribute. Otherwise, a list of default values for each edge attribute.

    Returns
    -------
    match : function
        The customized, categorical `edge_match` function.

    Notes
    -----
    This helper tests set equality (``==``) of edge attributes between parallel
    edges, which is intended for isomorphism checks (such as
    :meth:`~networkx.algorithms.isomorphism.MultiGraphMatcher.is_isomorphic`).
    For subgraph monomorphism checks on multigraphs
    (:meth:`~networkx.algorithms.isomorphism.MultiGraphMatcher.subgraph_is_monomorphic`),
    ``G1`` may have additional parallel edges between matched nodes that are
    not present in ``G2``. In that case, supply a custom `edge_match` function
    that checks multiset containment (for example, with
    :class:`collections.Counter`) so both extra edges and repeated attribute
    values are handled appropriately.

    Examples
    --------
    >>> import networkx.algorithms.isomorphism as iso
    >>> em = iso.categorical_multiedge_match("size", 1)
    >>> em = iso.categorical_multiedge_match(["color", "size"], ["red", 2])

    For subgraph monomorphism on a `MultiGraph`, `categorical_multiedge_match`
    enforces exact attribute set equality rather than containment:

    >>> from collections import Counter
    >>> import networkx as nx
    >>> G = nx.MultiGraph([(0, 1, {"color": 0}), (0, 1, {"color": 1})])
    >>> H = nx.MultiGraph([(0, 1, {"color": 0})])
    >>> em = iso.categorical_multiedge_match("color", -1)
    >>> iso.MultiGraphMatcher(G, H, edge_match=em).subgraph_is_monomorphic()
    False

    Using :class:`collections.Counter` checks multiset containment and accounts
    for repeated attribute values:

    >>> def multiedge_mono_match(e1, e2):
    ...     c1 = Counter(d.get("color", -1) for d in e1.values())
    ...     c2 = Counter(d.get("color", -1) for d in e2.values())
    ...     return c2 <= c1
    >>> iso.MultiGraphMatcher(
    ...     G, H, edge_match=multiedge_mono_match
    ... ).subgraph_is_monomorphic()
    True
    >>> H_dup = nx.MultiGraph([(0, 1, {"color": 0}), (0, 1, {"color": 0})])
    >>> iso.MultiGraphMatcher(
    ...     G, H_dup, edge_match=multiedge_mono_match
    ... ).subgraph_is_monomorphic()
    False
    """
    if isinstance(attr, str):

        def match(datasets1, datasets2):
            values1 = {data.get(attr, default) for data in datasets1.values()}
            values2 = {data.get(attr, default) for data in datasets2.values()}
            return values1 == values2

    else:
        if isinstance(default, list):
            attrs = list(zip(attr, default, strict=True))
        else:
            attrs = [(a, default) for a in attr]

        def match(datasets1, datasets2):
            values1 = set()
            for data1 in datasets1.values():
                x = tuple(data1.get(attr, d) for attr, d in attrs)
                values1.add(x)
            values2 = set()
            for data2 in datasets2.values():
                x = tuple(data2.get(attr, d) for attr, d in attrs)
                values2.add(x)
            return values1 == values2

    return match


# Docstrings for categorical functions.
categorical_node_match.__doc__ = categorical_doc
categorical_edge_match.__doc__ = categorical_doc.replace("node", "edge")


numerical_doc = """
Returns a comparison function for a numerical node attribute.

The value(s) of the attr(s) must be numerical and sortable.  If the
sorted list of values from G1 and G2 are the same within some
tolerance, then the constructed function returns True.

Parameters
----------
attr : string | list
    The name of the numerical node attribute to compare, or a list of numerical
    node attributes to compare.
default : value | list
    If `attr` is a string, the default numerical value for that attribute.
    Otherwise, a list of same length as `attr` with default values for each attribute.
rtol : float
    The relative error tolerance.
atol : float
    The absolute error tolerance.

Returns
-------
match : function
    The customized, numerical `node_match` function.

Examples
--------
>>> import networkx.algorithms.isomorphism as iso
>>> nm = iso.numerical_node_match("weight", 1.0)
>>> nm = iso.numerical_node_match(["weight", "linewidth"], [0.25, 0.5])

"""


def numerical_node_match(attr, default, rtol=1.0000000000000001e-05, atol=1e-08):
    if isinstance(attr, str):

        def match(data1, data2):
            return math.isclose(
                data1.get(attr, default),
                data2.get(attr, default),
                rel_tol=rtol,
                abs_tol=atol,
            )

    else:
        if isinstance(default, list):
            attrs = list(zip(attr, default, strict=True))
        else:
            attrs = [(a, default) for a in attr]

        def match(data1, data2):
            values1 = [data1.get(attr, d) for attr, d in attrs]
            values2 = [data2.get(attr, d) for attr, d in attrs]
            return allclose(values1, values2, rtol=rtol, atol=atol)

    return match


numerical_edge_match = copyfunc(numerical_node_match, "numerical_edge_match")


def numerical_multiedge_match(attr, default, rtol=1.0000000000000001e-05, atol=1e-08):
    if isinstance(attr, str):

        def match(datasets1, datasets2):
            values1 = sorted(data.get(attr, default) for data in datasets1.values())
            values2 = sorted(data.get(attr, default) for data in datasets2.values())
            return allclose(values1, values2, rtol=rtol, atol=atol)

    else:
        if isinstance(default, list):
            attrs = list(zip(attr, default, strict=True))
        else:
            attrs = [(a, default) for a in attr]

        def match(datasets1, datasets2):
            values1 = []
            for data1 in datasets1.values():
                x = tuple(data1.get(attr, d) for attr, d in attrs)
                values1.append(x)
            values2 = []
            for data2 in datasets2.values():
                x = tuple(data2.get(attr, d) for attr, d in attrs)
                values2.append(x)
            values1.sort()
            values2.sort()
            for xi, yi in zip(values1, values2):
                if not allclose(xi, yi, rtol=rtol, atol=atol):
                    return False
            else:
                return True

    return match


# Docstrings for numerical functions.
numerical_node_match.__doc__ = numerical_doc
numerical_edge_match.__doc__ = numerical_doc.replace("node", "edge")
tmpdoc = numerical_doc.replace("node", "edge")
tmpdoc = tmpdoc.replace("numerical_edge_match", "numerical_multiedge_match")
numerical_multiedge_match.__doc__ = tmpdoc


generic_doc = """
Returns a comparison function for a generic attribute.

The value(s) of the attr(s) are compared using the specified
operators. If all the attributes are equal, then the constructed
function returns True.

Parameters
----------
attr : string | list
    The node attribute to compare, or a list of node attributes
    to compare.
default : value | list
    When `attr` is a string, the default value for that attribute.
    Otherwise, a list the same length as `attr` with default values for each attribute.
op : callable | list
    When `attr` is a string, the operator to use when comparing attribute values.
    Otherwise, a list the same length as `attr` with operators to for each attribute.

Returns
-------
match : function
    The customized, generic `node_match` function.

Examples
--------
>>> from operator import eq
>>> from math import isclose
>>> from networkx.algorithms.isomorphism import generic_node_match
>>> nm = generic_node_match("weight", 1.0, isclose)
>>> nm = generic_node_match("color", "red", eq)
>>> nm = generic_node_match(["weight", "color"], [1.0, "red"], [isclose, eq])

"""


def generic_node_match(attr, default, op):
    if isinstance(attr, str):

        def match(data1, data2):
            return op(data1.get(attr, default), data2.get(attr, default))

    else:
        if isinstance(default, list):
            if isinstance(op, list):
                attrs = list(zip(attr, default, op, strict=True))
            else:
                attrs = [(a, d, op) for a, d in zip(attr, default, strict=True)]
        else:
            if isinstance(op, list):
                attrs = [(a, default, o) for a, o in zip(attr, op, strict=True)]
            else:
                attrs = [(a, default, op) for a in attr]

        def match(data1, data2):
            for attr, d, operator in attrs:
                if not operator(data1.get(attr, d), data2.get(attr, d)):
                    return False
            else:
                return True

    return match


generic_edge_match = copyfunc(generic_node_match, "generic_edge_match")


def generic_multiedge_match(attr, default, op):
    """Returns a comparison function for a generic attribute.

    The value(s) of the attr(s) are compared using the specified
    operators. If all the attributes are equal, then the constructed
    function returns True. Potentially, the constructed edge_match
    function can be slow since it must verify that no isomorphism
    exists between the multiedges before it returns False.

    Parameters
    ----------
    attr : string | list
        The edge attribute to compare, or a list of node attributes
        to compare.
    default : value | list
        When `attr` is a string, `default` is the default value for that
        edge attribute.
        When `attr` is a list, `default` is a default value for all edge
        attributes or a list of length same as `attr` holding default
        values for each edge attributes.
    op : callable | list
        When `attr` is a string, `op` is the operator to use when comparing
        that attribute.
        When `attr` is a list, `op` is an operator to use when comparing
        each edge attribute or a list of length same as `attr` holding
        operators to use when comparing values for each attribute.

    Returns
    -------
    match : function
        The customized, generic `edge_match` function.

    Examples
    --------
    >>> from operator import eq
    >>> from math import isclose
    >>> from networkx.algorithms.isomorphism import generic_node_match
    >>> nm = generic_node_match("weight", 1.0, isclose)
    >>> nm = generic_node_match("color", "red", eq)
    >>> nm = generic_node_match(["weight", "color"], [1.0, "red"], [isclose, eq])

    """

    # This is slow, but generic.
    # We must test every possible isomorphism between the multiedges.
    if isinstance(attr, str):
        attr = [attr]
        default = [default]

    if isinstance(default, list):
        attrs = list(zip(attr, default, strict=True))
    else:
        attrs = [(a, default) for a in attr]

    # ops is a list of functions to check for a match of each attr in order
    if isinstance(op, list):
        if len(op) != len(attr):
            msg = f"zip() argument length not right. Got {len(op)=}. Need {len(attr)=}"
            raise ValueError(msg)
        ops = op
    else:
        ops = [op] * len(attr)

    def match(datasets1, datasets2):
        # multiedges is a list across multiedges of lists across attrs of attr values
        multiedges1 = [[dd.get(a, d) for a, d in attrs] for dd in datasets1.values()]
        multiedges2 = [[dd.get(a, d) for a, d in attrs] for dd in datasets2.values()]
        # order of multiedges is not relevant so have to check all permutations
        for me2_perm in permutations(multiedges2):
            for eattrs1, eattrs2 in zip(multiedges1, me2_perm):
                if not all(m(ea1, ea2) for ea1, ea2, m in zip(eattrs1, eattrs2, ops)):
                    # This is not an isomorphism, break to next permutation.
                    break
            else:
                # No break! We found an isomorphism.
                return True
        # No isomorphisms exist between the multiedges.
        return False

    return match


# Docstrings for numerical functions.
generic_node_match.__doc__ = generic_doc
generic_edge_match.__doc__ = generic_doc.replace("node", "edge")
