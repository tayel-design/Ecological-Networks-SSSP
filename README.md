# Ecological Networks — Shortest-Path Algorithms
This mini-project applies and compares six shortest-path methods on four weighted ecological networks. It includes runnable Python code, execution-time measurements, empirical growth curves, network visualizations, 24 incremental MP4 videos, and presentation slides.
## Project requirements Checklist
 Describe the selected network category | Yes — [Ecological Networks](#ecological-networks) |
 Explain its applications | Yes — [Applications](#applications) |
 Briefly explain the selected algorithms | Yes — [Selected methods](#selected-methods) |
 Video for each network and method | Yes — [24 videos](#incremental-videos) |
 Show construction incrementally | Yes — search/tree growth is shown frame by frame |
 Compute execution time | Yes — [runtime tables](#execution-time-results) and CSV |
 Growth versus nodes and edges | Yes — [growth curves](#empirical-growth-curves) |
 All methods on common plots with legends | Yes |
 Runnable implementation | Yes — `src/ecological_project.py` |
 Presentation slides | Yes — `slides/ecological_networks_shortest_paths.pptx` |

## Ecological Networks
An ecological network is a graph-based representation of relationships among organisms, species, habitats, or ecological resources.

- Nodes represent ecological entities such as species.
- Edges represent interactions such as feeding, predation, competition, dependency, or energy transfer.
- Edge direction describes the direction of the interaction.
- Edge weight gives the numerical cost associated with that interaction.
In this project, every dataset is represented as a **directed weighted graph**. The third column of each edge-list file is used directly as the path cost.

### Applications

Ecological networks are useful for:
- studying food webs and trophic relationships;
- tracing possible energy or nutrient-flow routes;
- identifying species that connect different parts of an ecosystem;
- studying habitat connectivity and conservation corridors;
- testing ecosystem robustness after removing species or interactions.
Shortest paths provide a computational model for finding minimum-cost interaction chains under the selected weight interpretation.

## Datasets and graph modelling

Each input line has the format:
```text
source target weight
```
It is interpreted as:
```text
source ──weight──▶ target
```

| Dataset            |   Nodes |   Edges |   Search nodes |   Search edges |   Video source |   Video target |
|:-------------------|--------:|--------:|---------------:|---------------:|---------------:|---------------:|
| eco-stmarks        |      54 |     356 |             33 |            165 |             51 |             14 |
| eco-mangwet        |      97 |    1492 |             86 |           1251 |             93 |              8 |
| eco-florida        |     128 |    2106 |            103 |           1579 |            123 |             16 |
| eco-foodweb-baywet |     128 |    2106 |            103 |           1579 |             18 |             58 |

The directed datasets are not fully mutually reachable. Therefore, source-target experiments use the **largest strongly connected component**, ensuring that every selected source can reach its target.

Network overview images:

| Network | Image |
|---|---|
| `eco-stmarks` | ![eco-stmarks](results/images/eco-stmarks_overview.png) |
| `eco-mangwet` | ![eco-mangwet](results/images/eco-mangwet_overview.png) |
| `eco-florida` | ![eco-florida](results/images/eco-florida_overview.png) |
| `eco-foodweb-baywet` | ![eco-foodweb-baywet](results/images/eco-foodweb-baywet_overview.png) |

---

## Selected methods

| Method | Brief overview | Result type | Main cost |
|---|---|---|---|
| **Binary-heap Dijkstra** | Expands the unsettled node with the smallest known distance and constructs exact shortest paths from one source. | Exact SSSP | `O((V+E) log V)` |
| **A*** | Uses `f(n)=g(n)+h(n)` to guide the search. The implemented hop-based heuristic is admissible, so the answer remains exact. | Exact point-to-point | Dijkstra-like worst case |
| **ALT** | Improves A* using precomputed landmarks and triangle-inequality lower bounds. | Exact point-to-point | Landmark preprocessing + A* query |
| **Bidirectional Dijkstra** | Searches forward from the source and backward from the target until the optimal frontiers meet. | Exact point-to-point | Dijkstra-like worst case |
| **Full Hub Labeling** | Precomputes distances and answers a query through a shared hub. The implementation uses full educational labels. | Exact point-to-point | High preprocessing, fast queries |
| **Landmark Distance Oracle** | Estimates a route through a selected landmark. It is extremely fast but may return an approximate distance. | Approximate point-to-point | `O(k)` query for `k` landmarks |

## Experimental method

For every network, the program:

1. reads and validates the weighted graph;
2. selects the largest strongly connected component;
3. chooses source-target nodes for the simulation;
4. runs the six methods;
5. measures preprocessing and query time using Python's high-resolution timer;
6. compares exact methods with Dijkstra;
7. calculates stretch for the approximate distance oracle;
8. saves plots, CSV tables, and incremental videos.

### Video interpretation

- Dijkstra shows the **complete SSSP tree** growing until all reachable nodes are settled.
- A*, ALT, and Bidirectional Dijkstra show their search expansion incrementally and then highlight the exact path.
- Hub Labeling shows the chosen hub and builds the exact route through it.
- The Distance Oracle shows the chosen landmark and builds the approximate route through it.
- The measured execution time appears in each video title.

## Execution-time results

Mean point-to-point query time in milliseconds:

| Dataset            |   Dijkstra |     A* |    ALT |   Bidirectional |   Hub Labeling |   Distance Oracle |
|:-------------------|-----------:|-------:|-------:|----------------:|---------------:|------------------:|
| eco-florida        |     0.1478 | 0.154  | 0.2351 |          0.142  |         0.0183 |            0.0017 |
| eco-foodweb-baywet |     0.1555 | 0.1582 | 0.2415 |          0.1407 |         0.0165 |            0.0017 |
| eco-mangwet        |     0.1246 | 0.1326 | 0.222  |          0.1328 |         0.0141 |            0.0014 |
| eco-stmarks        |     0.0272 | 0.0294 | 0.0513 |          0.0268 |         0.0049 |            0.0014 |

Average preprocessing time:

| Method                   | Exact   |   Average preprocessing (ms) |
|:-------------------------|:--------|-----------------------------:|
| A* (hop lower bound)     | Yes     |                       3.4022 |
| ALT (A* + landmarks)     | Yes     |                       2.9629 |
| Bidirectional Dijkstra   | Yes     |                       0      |
| Binary-heap Dijkstra     | Yes     |                       0      |
| Full Hub Labeling        | Yes     |                      42.6267 |
| Landmark Distance Oracle | No      |                       2.7023 |

The complete results, including median time, total cost, expanded nodes, stretch, and error, are stored in:

- [`runtime_results_all_networks.csv`](results/summary/runtime_results_all_networks.csv)
- [`graph_statistics.csv`](results/summary/graph_statistics.csv)

### Main runtime observations

- Dijkstra is a strong exact baseline with no preprocessing.
- A* remained close to Dijkstra because no geographic coordinates were available for a stronger heuristic.
- ALT reduced some search expansions but introduced landmark-computation overhead.
- Bidirectional Dijkstra generally expanded fewer nodes than ordinary Dijkstra.
- Hub Labeling required the largest preprocessing time but answered exact queries quickly.
- The Distance Oracle had the smallest query time, but its results are approximate and sometimes have high stretch.

## Empirical growth curves

The following plots measure computational-cost growth against the sizes of the employed datasets. Every plot contains all six methods with an appropriate legend.

### Query time versus number of nodes

![Growth versus nodes](results/summary/growth_curves_vs_nodes.png)

### Query time versus number of edges

![Growth versus edges](results/summary/growth_curves_vs_edges.png)

### Total cost including preprocessing

![Total cost](results/summary/total_cost_growth_vs_nodes.png)

These are **empirical measurements** from the selected datasets, not mathematical proofs of asymptotic complexity. A logarithmic vertical scale is used because the methods have very different runtime magnitudes.

---

## Incremental videos

There are:

```text
4 networks × 6 methods = 24 MP4 videos
```

| Network | Dijkstra | A* | ALT | Bidirectional | Hub Labeling | Distance Oracle |
|---|---|---|---|---|---|---|
| `eco-stmarks` | [Video](results/videos/eco-stmarks/binary_heap_dijkstra.mp4) | [Video](results/videos/eco-stmarks/astar_hop.mp4) | [Video](results/videos/eco-stmarks/alt.mp4) | [Video](results/videos/eco-stmarks/bidirectional_dijkstra.mp4) | [Video](results/videos/eco-stmarks/full_hub_labeling.mp4) | [Video](results/videos/eco-stmarks/landmark_oracle.mp4) |
| `eco-mangwet` | [Video](results/videos/eco-mangwet/binary_heap_dijkstra.mp4) | [Video](results/videos/eco-mangwet/astar_hop.mp4) | [Video](results/videos/eco-mangwet/alt.mp4) | [Video](results/videos/eco-mangwet/bidirectional_dijkstra.mp4) | [Video](results/videos/eco-mangwet/full_hub_labeling.mp4) | [Video](results/videos/eco-mangwet/landmark_oracle.mp4) |
| `eco-florida` | [Video](results/videos/eco-florida/binary_heap_dijkstra.mp4) | [Video](results/videos/eco-florida/astar_hop.mp4) | [Video](results/videos/eco-florida/alt.mp4) | [Video](results/videos/eco-florida/bidirectional_dijkstra.mp4) | [Video](results/videos/eco-florida/full_hub_labeling.mp4) | [Video](results/videos/eco-florida/landmark_oracle.mp4) |
| `eco-foodweb-baywet` | [Video](results/videos/eco-foodweb-baywet/binary_heap_dijkstra.mp4) | [Video](results/videos/eco-foodweb-baywet/astar_hop.mp4) | [Video](results/videos/eco-foodweb-baywet/alt.mp4) | [Video](results/videos/eco-foodweb-baywet/bidirectional_dijkstra.mp4) | [Video](results/videos/eco-foodweb-baywet/full_hub_labeling.mp4) | [Video](results/videos/eco-foodweb-baywet/landmark_oracle.mp4) |


## How to run

Install the required libraries:

```bash
python -m pip install -r requirements.txt
```

Quick run without recreating the videos:

```bash
python src/ecological_project.py --skip-videos
```

Complete run including all videos:

```bash
python src/ecological_project.py
```

Expected final terminal message:

```text
Processing eco-stmarks
Processing eco-mangwet
Processing eco-florida
Processing eco-foodweb-baywet
Done project at: ...
```

---

## Conclusion

The experiment demonstrates the trade-off between search time, preprocessing cost, and exactness.

- Dijkstra is the simplest exact SSSP baseline.
- A* and ALT use admissible guidance but depend on heuristic quality.
- Bidirectional Dijkstra can reduce point-to-point search effort.
- Hub Labeling moves significant work into preprocessing to provide fast exact queries.
- The Landmark Distance Oracle provides the fastest queries but sacrifices guaranteed accuracy.

The repository satisfies the requested documentation, visualization, runtime, empirical-growth, code, and presentation components.

