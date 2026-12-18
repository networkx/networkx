"""Benchmarks networkx/utils/rcm.py"""

import networkx as nx
from networkx.utils import cuthill_mckee_ordering, reverse_cuthill_mckee_ordering


class ReverseCuthillMcKeeBenchmark:
    timeout = 120
    params = [
        "path",
        "star",
        "grid_2d",
        "hypercube",
        "barabasi_albert",
        "erdos_renyi",
        "disconnected",
    ]
    param_names = ["graph"]

    def setup(self, graph):
        if graph == "path":
            G = nx.path_graph(20_000)
        elif graph == "star":
            G = nx.star_graph(20_000)
        elif graph == "grid_2d":
            G = nx.convert_node_labels_to_integers(nx.grid_2d_graph(100, 100))
        elif graph == "hypercube":
            G = nx.convert_node_labels_to_integers(nx.hypercube_graph(12))
        elif graph == "barabasi_albert":
            G = nx.barabasi_albert_graph(20_000, 5, seed=42)
        elif graph == "erdos_renyi":
            G = nx.fast_gnp_random_graph(20_000, 6 / 20_000, seed=42)
        elif graph == "disconnected":
            G = nx.barabasi_albert_graph(5_000, 2, seed=42)
            for k in range(500):
                base = 10_000 + 5 * k
                G.add_edges_from([(base, base + 1), (base + 1, base + 2)])
        else:
            raise NotImplementedError(f"Unknown graph: {graph}")
        self.G = G

    def time_reverse_cuthill_mckee_ordering(self, graph):
        list(reverse_cuthill_mckee_ordering(self.G))

    def time_cuthill_mckee_ordering(self, graph):
        list(cuthill_mckee_ordering(self.G))
