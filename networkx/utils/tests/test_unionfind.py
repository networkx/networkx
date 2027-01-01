import networkx as nx


def test_unionfind():
    # Fixed by: 2cddd5958689bdecdcd89b91ac9aaf6ce0e4f6b8
    # Previously (in 2.x), the UnionFind class could handle mixed types.
    # But in Python 3.x, this causes a TypeError such as:
    #   TypeError: unorderable types: str() > int()
    #
    # Now we just make sure that no exception is raised.
    x = nx.utils.UnionFind()
    x.union(0, "a")


def test_subtree_union():
    # See https://github.com/networkx/networkx/pull/3224
    # (35db1b551ee65780794a357794f521d8768d5049).
    # Test if subtree unions hare handled correctly by to_sets().
    uf = nx.utils.UnionFind()
    uf.union(1, 2)
    uf.union(3, 4)
    uf.union(4, 5)
    uf.union(1, 5)
    assert list(uf.to_sets()) == [{1, 2, 3, 4, 5}]


def test_unionfind_weights():
    # Tests if weights are computed correctly with unions of many elements
    uf = nx.utils.UnionFind()
    uf.union(1, 4, 7)
    uf.union(2, 5, 8)
    uf.union(3, 6, 9)
    uf.union(1, 2, 3, 4, 5, 6, 7, 8, 9)
    assert uf.weights[uf[1]] == 9


def test_unbalanced_merge_weights():
    # Tests if the largest set's root is used as the new root when merging
    uf = nx.utils.UnionFind()
    uf.union(1, 2, 3)
    uf.union(4, 5, 6, 7, 8, 9)
    assert uf.weights[uf[1]] == 3
    assert uf.weights[uf[4]] == 6
    largest_root = uf[4]
    uf.union(1, 4)
    assert uf[1] == largest_root
    assert uf.weights[largest_root] == 9


def test_empty_union():
    # Tests if a null-union does nothing.
    uf = nx.utils.UnionFind((0, 1))
    uf.union()
    assert uf[0] == 0
    assert uf[1] == 1


def test_unionfind_iter_and_empty_to_sets():
    uf = nx.utils.UnionFind()
    assert list(uf) == []
    assert list(uf.to_sets()) == []

    uf = nx.utils.UnionFind([10, 20, 30])
    assert set(uf) == {10, 20, 30}
    assert sorted(map(sorted, uf.to_sets())) == [[10], [20], [30]]


def test_unionfind_single_and_duplicate_union():
    uf = nx.utils.UnionFind([1, 2])
    uf.union(3)
    assert uf[3] == 3
    assert uf.weights[3] == 1

    uf.union(1, 1, 2, 2)
    assert uf[1] == uf[2]
    assert uf.weights[uf[1]] == 2
    assert sorted(map(sorted, uf.to_sets())) == [[1, 2], [3]]


def test_unionfind_path_compression():
    uf = nx.utils.UnionFind(range(6))
    # Force a chain of parent pointers to verify path compression on lookup
    for i in range(1, 6):
        uf.parents[i] = i - 1
    assert uf[5] == 0
    for i in range(6):
        assert uf.parents[i] == 0
