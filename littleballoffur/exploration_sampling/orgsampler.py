import math
import random
from collections import Counter
from functools import lru_cache
from numbers import Integral, Real
from typing import Mapping, Optional, Tuple, Union

import networkx as nx

from littleballoffur.sampler import NKGraph, NXGraph, Sampler


class ORGSampler(Sampler):
    r"""Ollivier–Ricci curvature gradient sampling (ORG-sub).

    From a uniformly sampled edge, follow an unused incident edge with the
    largest absolute change in curvature. See Section 4.1, Eq. (9) of
    `Wu et al., ICLR 2023 <https://openreview.net/forum?id=w9WUQkBvpI>`_.

    Args:
        number_of_nodes (int): Number of nodes to sample. Default is 100.
        seed (int): Seed for the starting edge, ties and restarts.
        alpha (float): Probability mass retained at a node. Default is 0.5.
    """

    def __init__(self, number_of_nodes: int = 100, seed: int = 42, alpha: float = 0.5):
        if (
            isinstance(number_of_nodes, bool)
            or not isinstance(number_of_nodes, Integral)
            or number_of_nodes < 1
        ):
            raise ValueError("number_of_nodes must be a positive integer.")
        if not isinstance(alpha, Real) or not 0 <= alpha <= 1:
            raise ValueError("alpha must be between 0 and 1.")
        self.number_of_nodes = int(number_of_nodes)
        self.seed = seed
        self.alpha = float(alpha)

    def _curvature(self, neighbors, edge):
        """Compute 1 - W1 for the two lazy one-step walks on a unit edge."""
        u, v = edge
        du, dv = len(neighbors[u]), len(neighbors[v])
        a, b = self.alpha.as_integer_ratio()
        # Scale both measures to integer mass for network simplex. Subtracting
        # them first leaves common mass in place at zero cost.
        scale = b * du * dv
        demand = Counter({u: -a * du * dv, v: a * du * dv})
        for x in neighbors[u]:
            demand[x] -= (b - a) * dv
        for y in neighbors[v]:
            demand[y] += (b - a) * du

        transport = nx.DiGraph()
        transport.add_nodes_from((x, {"demand": d}) for x, d in demand.items() if d)
        if not transport:
            return 1.0
        sinks = [y for y, d in demand.items() if d > 0]
        for x, d in demand.items():
            if d < 0:
                for y in sinks:
                    # The path x-u-v-y bounds the distance by three.
                    if y in neighbors[x]:
                        distance = 1
                    elif not neighbors[x].isdisjoint(neighbors[y]):
                        distance = 2
                    else:
                        distance = 3
                    transport.add_edge(x, y, weight=distance)
        cost, _ = nx.network_simplex(transport)
        return 1 - cost / scale

    def sample(
        self,
        graph: Union[NXGraph, NKGraph],
        start_edge: Optional[Tuple[int, int]] = None,
        *,
        curvatures: Optional[Mapping[Tuple[int, int], float]] = None,
    ) -> Union[NXGraph, NKGraph]:
        """Return the node-induced sample of a simple undirected graph.

        Ties are broken with the local random generator. At a dead end,
        restart on the sample boundary, then in another component if needed.
        Once all edges are exhausted, fill the remaining budget with isolates.

        Args:
            graph: NetworkX or NetworKit graph with node IDs 0 through n - 1.
                Distances use hops, ignoring edge weights.
            start_edge: Optional initial pair of adjacent nodes.
            curvatures: Optional precomputed edge curvatures for this graph.
                Supply one orientation per edge. By default, solve a local
                transport problem once per queried edge per sample. Reusing
                scores avoids this cost on repeated runs or high-degree graphs.
        """
        self._deploy_backend(graph)
        self._check_number_of_nodes(graph)
        n = self.backend.get_number_of_nodes(graph)
        neighbors = [set(self.backend.get_neighbors(graph, u)) for u in range(n)]
        if any(
            u in adj or len(adj) != self.backend.get_degree(graph, u)
            for u, adj in enumerate(neighbors)
        ):
            raise ValueError("ORG-sub requires a simple graph without self-loops.")

        rng = random.Random(self.seed)
        current = None
        if start_edge is not None:
            if (
                not isinstance(start_edge, (tuple, list))
                or len(start_edge) != 2
                or not all(isinstance(x, Integral) for x in start_edge)
            ):
                raise ValueError("start_edge must be a pair of node IDs.")
            u, v = sorted(map(int, start_edge))
            if not 0 <= u < n or v not in neighbors[u] or self.number_of_nodes < 2:
                raise ValueError("start_edge must be a graph edge and fit the budget.")
            current = (u, v)
        if self.number_of_nodes == 1:
            return self.backend.get_subgraph(graph, [rng.randrange(n)])

        @lru_cache(maxsize=None)
        def curvature(edge):
            if curvatures is None:
                return self._curvature(neighbors, edge)
            value = curvatures.get(edge, curvatures.get(edge[::-1]))
            if not isinstance(value, Real) or not math.isfinite(value):
                raise ValueError(f"Missing or invalid curvature for edge {edge}.")
            return float(value)

        edges = [
            (u, v) for u, adj in enumerate(neighbors) for v in sorted(adj) if u < v
        ]
        rng.shuffle(edges)
        sampled, used = set(), set()
        while len(sampled) < self.number_of_nodes:
            if current is None:
                # With no boundary left, each component is either fully sampled
                # or untouched. Pick a uniform edge in the untouched components.
                while edges and edges[-1][0] in sampled:
                    edges.pop()
                if not edges:
                    remaining = sorted(set(range(n)) - sampled)
                    sampled.update(
                        rng.sample(remaining, self.number_of_nodes - len(sampled))
                    )
                    break
                current = edges.pop()
                if len(sampled) + 1 == self.number_of_nodes:
                    sampled.add(rng.choice(current))
                    break
            used.add(current)
            sampled.update(current)
            if len(sampled) == self.number_of_nodes:
                break

            candidates = {
                (min(u, v), max(u, v)) for u in current for v in neighbors[u]
            } - used
            if candidates:
                previous = curvature(current)
                options = sorted(candidates)
                rng.shuffle(options)
                current = max(options, key=lambda e: abs(curvature(e) - previous))
            else:
                boundary = [
                    (min(u, v), max(u, v))
                    for u in sorted(sampled)
                    for v in sorted(neighbors[u] - sampled)
                ]
                current = rng.choice(boundary) if boundary else None

        return self.backend.get_subgraph(graph, sorted(sampled))
