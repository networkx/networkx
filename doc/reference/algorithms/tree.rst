.. _tree:

Tree
====

.. toctree::
   :maxdepth: 2

Recognition
-----------
.. automodule:: networkx.algorithms.tree.recognition
.. autosummary::
   :toctree: generated/

   is_tree
   is_forest
   is_arborescence
   is_branching

Branchings and Spanning Arborescences
-------------------------------------
.. automodule:: networkx.algorithms.tree.branchings
.. autosummary::
   :toctree: generated/

   branching_weight
   greedy_branching
   maximum_branching
   minimum_branching
   minimal_branching
   maximum_spanning_arborescence
   minimum_spanning_arborescence
   ArborescenceIterator

Distance Measures
-----------------
.. automodule:: networkx.algorithms.tree.distance_measures
.. autosummary::
   :toctree: generated/

   center
   centroid

Encoding and decoding
---------------------
.. automodule:: networkx.algorithms.tree.coding
.. autosummary::
   :toctree: generated/

   from_nested_tuple
   to_nested_tuple
   from_prufer_sequence
   to_prufer_sequence

Operations
----------
.. automodule:: networkx.algorithms.tree.operations
.. autosummary::
   :toctree: generated/

   join_trees

Spanning Trees
--------------
.. automodule:: networkx.algorithms.tree.mst
.. autosummary::
   :toctree: generated/

   minimum_spanning_tree
   maximum_spanning_tree
   random_spanning_tree
   minimum_spanning_edges
   maximum_spanning_edges
   SpanningTreeIterator
   number_of_spanning_trees

Decomposition
-------------
.. automodule:: networkx.algorithms.tree.decomposition
.. autosummary::
   :toctree: generated/

   junction_tree

Partitioning
------------
.. automodule:: networkx.algorithms.tree.minmax_partitioning
.. autosummary::
   :toctree: generated/

   min_max_tree_partition
   max_min_tree_partition

Exceptions
----------
.. automodule:: networkx.algorithms.tree.coding
   :noindex:
.. autosummary::
   :toctree: generated/

   NotATree
