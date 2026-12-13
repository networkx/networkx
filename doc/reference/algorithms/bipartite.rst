*********
Bipartite
*********

.. automodule:: networkx.algorithms.bipartite


Basic functions
---------------
.. automodule:: networkx.algorithms.bipartite.basic
.. autosummary::
   :toctree: generated/

   is_bipartite
   is_bipartite_node_set
   sets
   color
   density
   degrees

Edge Coloring
-------------
.. automodule:: networkx.algorithms.bipartite.edge_coloring
.. autosummary::
   :toctree: generated/

   edge_coloring

Edgelist
--------
.. automodule:: networkx.algorithms.bipartite.edgelist
.. autosummary::
   :toctree: generated/

   generate_edgelist
   write_edgelist
   parse_edgelist
   read_edgelist


Matching
--------
.. automodule:: networkx.algorithms.bipartite.matching
.. autosummary::
   :toctree: generated/

   eppstein_matching
   hopcroft_karp_matching
   to_vertex_cover
   maximum_matching
   minimum_weight_full_matching


Matrix
------
.. automodule:: networkx.algorithms.bipartite.matrix
.. autosummary::
   :toctree: generated/

   biadjacency_matrix
   from_biadjacency_matrix


Projections
-----------
.. automodule:: networkx.algorithms.bipartite.projection
.. autosummary::
   :toctree: generated/

   projected_graph
   weighted_projected_graph
   collaboration_weighted_projected_graph
   overlap_weighted_projected_graph
   generic_weighted_projected_graph


Spectral
--------
.. automodule:: networkx.algorithms.bipartite.spectral
.. autosummary::
   :toctree: generated/

   spectral_bipartivity


Clustering
----------
.. automodule:: networkx.algorithms.bipartite.cluster
.. autosummary::
   :toctree: generated/

   clustering
   average_clustering
   butterflies
   latapy_clustering
   robins_alexander_clustering


Redundancy
----------
.. automodule:: networkx.algorithms.bipartite.redundancy
.. autosummary::
   :toctree: generated/

   node_redundancy


Centrality
----------
.. automodule:: networkx.algorithms.bipartite.centrality
.. autosummary::
   :toctree: generated/

   closeness_centrality
   degree_centrality
   betweenness_centrality


Generators
----------
.. automodule:: networkx.algorithms.bipartite.generators
.. autosummary::
   :toctree: generated/

   complete_bipartite_graph
   configuration_model
   havel_hakimi_graph
   reverse_havel_hakimi_graph
   alternating_havel_hakimi_graph
   preferential_attachment_graph
   random_graph
   gnmk_random_graph


Covering
--------
.. automodule:: networkx.algorithms.bipartite.covering
.. autosummary::
   :toctree: generated/

   min_edge_cover


Extendability
-------------
.. automodule:: networkx.algorithms.bipartite.extendability
.. autosummary::
   :toctree: generated/

   maximal_extendability


Link Analysis
-------------
.. automodule:: networkx.algorithms.bipartite.link_analysis
.. autosummary::
   :toctree: generated/

   birank

Communities
-----------
.. automodule:: networkx.algorithms.bipartite.community
.. autosummary::
   :toctree: generated/

   modularity
   lpawb_plus_communities
