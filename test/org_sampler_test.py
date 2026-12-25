import random

import networkit as nk
import networkx as nx
import pytest

import littleballoffur as lbf


def test_org_chooses_largest_absolute_curvature_change():
    # In a 3+3 barbell, the bridge (2, 3) has curvature -1/3. From
    # (0, 2), of curvature 5/12, it beats both (0, 1) and (1, 2).
    graph = nx.barbell_graph(3, 0)
    sampler = lbf.ORGSampler(number_of_nodes=3, seed=42)
    sample = sampler.sample(graph, start_edge=(0, 2))
    assert set(sample) == {0, 2, 3}
    assert set(sample.edges) == {(0, 2), (2, 3)}


@pytest.mark.parametrize("as_networkit", [False, True])
def test_org_returns_induced_subgraph_and_preserves_input(as_networkit):
    graph = nx.complete_graph(6)
    if as_networkit:
        graph = nk.nxadapter.nx2nk(graph)
    sampler = lbf.ORGSampler(number_of_nodes=4, seed=2)
    result = sampler.sample(graph, start_edge=(5, 0))
    assert type(result) is type(graph)
    if as_networkit:
        assert graph.numberOfEdges() == 15
        assert result.numberOfEdges() == 6
        nodes = set(result.iterNodes())
    else:
        assert graph.number_of_edges() == 15
        assert result.number_of_edges() == 6
        nodes = set(result)
    assert len(nodes) == 4
    assert {0, 5} <= nodes


def test_org_reproducible_across_calls_and_backends():
    graph = nx.cycle_graph(12)
    state = random.getstate()
    sampler = lbf.ORGSampler(6, seed=42)
    nodes = set(sampler.sample(graph))
    assert set(sampler.sample(graph)) == nodes
    assert set(sampler.sample(nk.nxadapter.nx2nk(graph)).iterNodes()) == nodes
    assert random.getstate() == state


def test_org_restarts_and_handles_isolates_without_overshooting():
    graph = nx.Graph([(0, 1), (2, 3)])
    graph.add_node(4)
    assert len(lbf.ORGSampler(3).sample(graph, start_edge=(0, 1))) == 3
    assert set(lbf.ORGSampler(5).sample(graph)) == set(graph)
    assert len(lbf.ORGSampler(2).sample(nx.empty_graph(4))) == 2
    assert set(lbf.ORGSampler(1).sample(nx.empty_graph(1))) == {0}


def test_org_restarts_at_the_boundary_of_a_connected_sample():
    graph = nx.path_graph(9)
    result = lbf.ORGSampler(7).sample(graph, start_edge=(3, 4))
    assert len(result) == 7
    assert nx.is_connected(result)


@pytest.mark.parametrize("size", [0, -1, 1.5, 4])
def test_org_invalid_size(size):
    with pytest.raises(ValueError):
        lbf.ORGSampler(size).sample(nx.path_graph(3))


@pytest.mark.parametrize("alpha", [-0.1, 1.1, float("nan")])
def test_org_invalid_alpha(alpha):
    with pytest.raises(ValueError):
        lbf.ORGSampler(3, alpha=alpha).sample(nx.path_graph(4))


def test_org_invalid_graph_or_edge():
    graph = nx.path_graph(4)
    with pytest.raises(ValueError):
        lbf.ORGSampler(3).sample(graph, start_edge=(0, 2))
    graph.add_edge(0, 0)
    with pytest.raises(ValueError):
        lbf.ORGSampler(3).sample(graph)
    with pytest.raises(ValueError):
        lbf.ORGSampler(3).sample(nx.MultiGraph([(0, 1), (0, 1), (1, 2)]))


@pytest.mark.parametrize(
    "graph, edge, alpha, expected",
    [
        (nx.complete_graph(2), (0, 1), 0.5, 1.0),
        (nx.complete_graph(3), (0, 1), 0.5, 0.75),
        (nx.barbell_graph(3, 0), (2, 3), 0.5, -1.0 / 3),
        (nx.cycle_graph(5), (0, 1), 0.5, 0.25),
        (nx.path_graph(4), (0, 1), 0.0, 0.0),
        (nx.path_graph(4), (0, 1), 1.0, 0.0),
        (nx.complete_graph(2), (0, 1), 0.2, 0.4),
    ],
)
def test_org_curvature(graph, edge, alpha, expected):
    sampler = lbf.ORGSampler(2, alpha=alpha)
    neighbors = [set(graph[node]) for node in graph]
    assert sampler._curvature(neighbors, edge) == pytest.approx(expected)


def test_org_accepts_precomputed_curvatures_in_either_orientation():
    graph = nx.path_graph(4)
    values = {(1, 0): 0.3, (1, 2): 0.4, (2, 3): -0.5}
    sampler = lbf.ORGSampler(3)
    result = sampler.sample(graph, start_edge=(2, 1), curvatures=values)
    assert set(result) == {1, 2, 3}
    del values[(1, 0)]
    values[(0, 1)] = -0.8
    assert set(sampler.sample(graph, (1, 2), curvatures=values)) == {0, 1, 2}


@pytest.mark.parametrize("values", [{}, {(0, 1): float("nan"), (1, 2): 0.1}])
def test_org_rejects_missing_or_nonfinite_curvatures(values):
    with pytest.raises(ValueError, match="curvature"):
        lbf.ORGSampler(3).sample(nx.path_graph(3), (0, 1), curvatures=values)


@pytest.mark.parametrize("edge", [(0.5, 1), (1.0, 0.0), (0, None), (1,), 0])
def test_org_rejects_malformed_start_edges(edge):
    with pytest.raises(ValueError, match="start_edge"):
        lbf.ORGSampler(3).sample(nx.path_graph(4), start_edge=edge)


def test_org_rejects_boolean_size():
    with pytest.raises(ValueError, match="number_of_nodes"):
        lbf.ORGSampler(True)


def test_org_uses_hop_distances_and_preserves_graph_attributes():
    graph = nx.barbell_graph(3, 0)
    graph[2][3]["weight"] = 200
    graph.nodes[2]["label"] = "left"
    sample = lbf.ORGSampler(3).sample(graph, (0, 2))
    assert set(sample) == {0, 2, 3}
    assert sample[2][3]["weight"] == 200
    assert sample.nodes[2]["label"] == "left"
