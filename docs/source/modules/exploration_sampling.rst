Exploration Sampling
====================

.. automodule:: littleballoffur.exploration_sampling.diffusionsampler
    :members:
    :undoc-members:


.. automodule:: littleballoffur.exploration_sampling.diffusiontreesampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.forestfiresampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.spikyballsampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.commonneighborawarerandomwalksampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.nonbacktrackingrandomwalksampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.looperasedrandomwalksampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.randomwalksampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.randomwalkwithrestartsampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.metropolishastingsrandomwalksampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.snowballsampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.circulatedneighborsrandomwalksampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.breadthfirstsearchsampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.depthfirstsearchsampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.randomwalkwithjumpsampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.communitystructureexpansionsampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.orgsampler
    :members:
    :undoc-members:

In two triangles connected by a single bridge, ORG-sub crosses the bridge
from node 2 to node 3 when it starts at edge (0, 2).

.. code-block:: python

    import networkx as nx
    from littleballoffur import ORGSampler

    graph = nx.barbell_graph(3, 0)
    sampler = ORGSampler(number_of_nodes=3, seed=42)
    sample = sampler.sample(graph, start_edge=(0, 2))
    assert set(sample) == {0, 2, 3}

.. automodule:: littleballoffur.exploration_sampling.frontiersampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.randomnodeneighborsampler
    :members:
    :undoc-members:

.. automodule:: littleballoffur.exploration_sampling.shortestpathsampler
    :members:
    :undoc-members:
