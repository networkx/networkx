"""
==============
Rotated Labels
==============
"""

import numpy as np
import matplotlib.pyplot as plt
import networkx as nx

fig, ax = plt.subplots(figsize=(4, 4))

G = nx.cycle_graph(24)
pos = nx.circular_layout(G)

# Rotate node labels to align with radius:
# Rotation amount must be specified in degrees and is applied counter-clockwise
# by default
rotation = {n: -np.rad2deg(np.arctan2(x, y)) for n, (x, y) in pos.items()}

nx.draw(G, pos, ax=ax, with_labels=True, rotation=rotation)
fig.tight_layout()
