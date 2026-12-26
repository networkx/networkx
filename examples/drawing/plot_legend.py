"""
======
Legend
======

Use the `label` keyword of `draw_networkx_nodes` and `draw_networkx_edges` to
add nodes and edges to the plot legend.
"""

import numpy as np
import matplotlib.pyplot as plt
import networkx as nx

fig, ax = plt.subplots()

G = nx.path_graph(3, create_using=nx.DiGraph)
pos = {n: (n, n) for n in G}

nx.draw_networkx_nodes(
    G,
    pos,
    ax=ax,
    nodelist=[0, 2],
    node_size=30,
    node_shape="s",
    node_color="tab:orange",
    label="terminus",
)
nx.draw_networkx_nodes(
    G,
    pos,
    ax=ax,
    nodelist=[1],
    node_size=30,
    node_color="tab:purple",
    label="pass-through",
)

nx.draw_networkx_edges(G, pos, ax=ax, arrows=False, label="bidir", edge_color="r")
nx.draw_networkx_edges(
    G,
    pos,
    ax=ax,
    edgelist=[(0, 1), (1, 2)],
    arrowstyle="-|>",
    edge_color="b",
    connectionstyle="arc3,rad=0.2",
    label="fwd",
)
nx.draw_networkx_edges(
    G,
    pos,
    ax=ax,
    edgelist=[(2, 1), (1, 0)],
    style="--",
    arrowstyle="->",
    edge_color="g",
    connectionstyle="arc3,rad=0.2",
    label="rev",
)

ax.legend()
ax.set_axis_off()
fig.tight_layout()
plt.show()
