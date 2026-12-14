"""
==============
Rotated Labels
==============
"""

import matplotlib.pyplot as plt
import networkx as nx

fig, ax = plt.subplots(figsize=(4, 4))

G = nx.cycle_graph(24)
pos = nx.circular_layout(G)

rotation = {n: n * 15 for n in G.nodes()}

nx.draw(G, pos, ax=ax, with_labels=True, rotation=rotation)
fig.tight_layout()
