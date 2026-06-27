# Ecological Networks — Shortest-Path Construction and Visualization

<p align="center">
  <img src="assets/hero_network_profile.png" width="100%" alt="Ecological network profile dashboard">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/Networks-4-20E8D9">
  <img src="https://img.shields.io/badge/Methods-6-B26CFF">
  <img src="https://img.shields.io/badge/Videos-24-FFB237">
  <img src="https://img.shields.io/badge/Status-Submission%20Ready-4ADF95">
</p>

A reproducible mini-project that models ecological food webs as directed weighted graphs, constructs shortest paths, visualizes each algorithm incrementally, measures execution time, and studies empirical cost growth as the number of nodes and edges increases.

## Project objective

The project answers four questions:

1. How can ecological interaction data be represented as a graph?
2. How do six shortest-path methods behave on that graph?
3. How does each method construct its tree, search frontier, hub route, or landmark route?
4. Which method gives the best trade-off between exactness, preprocessing cost, query time, and explored nodes?

## Assignment checklist

| Required component | Evidence in this repository |
|---|---|
| Describe the selected network category | [Ecological networks](#ecological-networks) |
| Explain category applications | [Applications](#applications) |
| Brief overview of selected SSSP methods | [Algorithms](#algorithms) |
| Video for every network and method | [24 incremental videos](#incremental-video-gallery) |
| Show construction until completion | Each MP4 presents progress, active nodes, route/tree edges, and final result |
| Compute execution time | Video side panels and [`runtime_results_all_networks.csv`](results/summary/runtime_results_all_networks.csv) |
| Empirical growth versus nodes | [`growth_curves_vs_nodes.png`](results/summary/growth_curves_vs_nodes.png) |
| Empirical growth versus edges | [`growth_curves_vs_edges.png`](results/summary/growth_curves_vs_edges.png) |
| All growth curves on common plots with legends | Yes |
| Runnable code | [`src/ecological_project.py`](src/ecological_project.py) and [`src/submission_visualizations.py`](src/submission_visualizations.py) |
| Presentation slides | [`slides/ecological_networks_shortest_paths.pptx`](slides/ecological_networks_shortest_paths.pptx) |

---

## Ecological networks

An **ecological network** is a graph-based representation of relationships among species, organisms, habitats, resources, or ecological compartments.

- A **node** represents an ecological entity.
- A **directed edge** represents an interaction such as feeding, predation, dependency, competition, or transfer.
- An **edge weight** is the numerical value associated with the interaction.

This project treats the third column of every `.edges` file as a positive path cost. The cost of a path is the sum of its edge weights, and the shortest path is the valid directed path with the smallest total cost.

### Applications

Ecological-network analysis can support:

- food-web and trophic-chain analysis;
- energy and nutrient-flow investigation;
- detection of structurally important connector species;
- disturbance, pollution, or disease-propagation studies;
- habitat-connectivity and conservation-corridor analysis;
- robustness experiments after removing species or interactions.

> The shortest-path interpretation is a computational model. If a dataset's weight means interaction strength rather than cost, a transformation such as `1 / weight` may be more biologically appropriate.

---

## Datasets and graph model

Each input line has the form:

```text
source_node target_node weight
```

and is interpreted as:

```text
source_node ----weight----> target_node
```

| Dataset            |   Nodes |   Edges |   Largest SCC nodes |   Largest SCC edges |   Video source |   Video target |
|:-------------------|--------:|--------:|--------------------:|--------------------:|---------------:|---------------:|
| eco-stmarks        |      54 |     356 |                  33 |                 165 |             26 |             50 |
| eco-mangwet        |      97 |    1492 |                  86 |                1251 |             31 |             41 |
| eco-florida        |     128 |    2106 |                 103 |                1579 |             59 |             26 |
| eco-foodweb-baywet |     128 |    2106 |                 103 |                1579 |             92 |             67 |

Point-to-point experiments use the **largest strongly connected component** so that every selected source can reach its target while preserving edge direction.

### Network profile dashboards

<table>
<tr>
<td width="50%"><img src="results/images/eco-stmarks_overview.png" width="100%"><br><b>eco-stmarks</b></td>
<td width="50%"><img src="results/images/eco-mangwet_overview.png" width="100%"><br><b>eco-mangwet</b></td>
</tr>
<tr>
<td width="50%"><img src="results/images/eco-florida_overview.png" width="100%"><br><b>eco-florida</b></td>
<td width="50%"><img src="results/images/eco-foodweb-baywet_overview.png" width="100%"><br><b>eco-foodweb-baywet</b></td>
</tr>
</table>

The dashboard images use fixed force-directed layouts. Teal nodes belong to the largest strongly connected component; node size reflects degree; source and target are explicitly highlighted. The right panel reports graph statistics and the source-target pair used in the demonstrations.

---

## Algorithms

| Method | Core idea | Exact? | Main trade-off |
|---|---|---:|---|
| **Binary-heap Dijkstra** | Repeatedly settles the unfinished node with the smallest tentative distance and constructs a full SSSP tree. | Yes | Strong baseline; no preprocessing |
| **A*** | Uses `f(n)=g(n)+h(n)` and an admissible hop-based lower bound to guide the search. | Yes | Benefit depends on heuristic quality |
| **ALT** | Strengthens A* using preprocessed landmarks and triangle-inequality lower bounds. | Yes | Fewer expansions can be offset by heuristic overhead |
| **Bidirectional Dijkstra** | Searches forward from the source and backward from the target until the optimal frontiers meet. | Yes | Excellent point-to-point method; not full SSSP |
| **Full Hub Labeling** | Precomputes distances and answers through a shared hub. | Yes | Expensive preprocessing, very fast queries |
| **Landmark Distance Oracle** | Estimates a route through a selected landmark. | No | Fastest query, but approximation error may be high |

### Structured-graph category

Thorup-, planar-, and grid-specific methods were not forced onto the data because the ecological graphs are not grid graphs, no coordinates are supplied, and the planarity checks are false. The project requirement says to implement methods **if applicable**.

---

## Experimental workflow

```text
Weighted ecological edge lists
          ↓
Directed NetworkX graphs
          ↓
Largest strongly connected component
          ↓
Common source-target query sets
          ↓
Six shortest-path methods
          ↓
Runtime, preprocessing, expanded nodes, exactness, stretch
          ↓
CSV tables + growth plots + 24 incremental MP4 videos
```

Binary-heap Dijkstra supplies the exact reference distances. Exact methods are checked against it. Approximation quality is measured using:

```text
stretch = estimated distance / exact distance
```

A stretch of `1.0` means an exact result.

---

## Execution-time results

### Mean point-to-point query time in milliseconds

| Dataset            |   Dijkstra |     A* |    ALT |   Bidirectional |   Hub Labeling |   Distance Oracle |
|:-------------------|-----------:|-------:|-------:|----------------:|---------------:|------------------:|
| eco-florida        |     0.2308 | 0.2395 | 0.3742 |          0.2379 |         0.0212 |            0.0017 |
| eco-foodweb-baywet |     0.2427 | 0.2476 | 0.3785 |          0.2355 |         0.0206 |            0.0017 |
| eco-mangwet        |     0.1948 | 0.2012 | 0.3464 |          0.2163 |         0.0175 |            0.0023 |
| eco-stmarks        |     0.0426 | 0.0456 | 0.0787 |          0.0452 |         0.0065 |            0.0014 |

### Average preprocessing time

| Method          | Exact   |   Average preprocessing (ms) |
|:----------------|:--------|-----------------------------:|
| Dijkstra        | Yes     |                       0      |
| Bidirectional   | Yes     |                       0      |
| Distance Oracle | No      |                       4.1841 |
| ALT             | Yes     |                       4.2575 |
| A*              | Yes     |                       5.3561 |
| Hub Labeling    | Yes     |                      63.3623 |

### Average behavior across all four networks

| Method          | Exact   |   Average query (ms) | Average expanded nodes   |   Mean stretch |
|:----------------|:--------|---------------------:|:-------------------------|---------------:|
| A*              | Yes     |               0.1835 | 42.39                    |          1     |
| ALT             | Yes     |               0.2944 | 41.58                    |          1     |
| Bidirectional   | Yes     |               0.1837 | 33.78                    |          1     |
| Dijkstra        | Yes     |               0.1777 | 42.39                    |          1     |
| Hub Labeling    | Yes     |               0.0164 | —                        |          1     |
| Distance Oracle | No      |               0.0018 | —                        |        140.988 |

The exact values depend on the computer and Python environment. The experiment focuses on the measured trend and the trade-off among preprocessing, query speed, search effort, and exactness.

### Main conclusions

1. **Best method for the assignment's full SSSP-tree objective: Binary-heap Dijkstra.** It is exact, requires no preprocessing, and its animation directly shows the complete tree growing from the source.
2. **Best exact point-to-point method: Bidirectional Dijkstra.** It generally explores fewer nodes and was slightly faster than ordinary Dijkstra.
3. **Fastest repeated exact queries: Full Hub Labeling.** Its query stage is extremely fast after expensive preprocessing.
4. **Fastest query overall: Landmark Distance Oracle.** It is approximate, so speed does not make it the best choice when exact paths are mandatory.
5. **A* and ALT did not dominate Dijkstra.** The datasets have no geographic coordinates, so the available admissible heuristics are conservative.

### Practical ranking for this project

1. Binary-heap Dijkstra — best match for full SSSP construction.
2. Bidirectional Dijkstra — best exact source-target search with no preprocessing.
3. Full Hub Labeling — excellent when many exact queries justify preprocessing.
4. ALT — exact and more informed than basic A*, but overhead matters on small graphs.
5. A* — exact, but the hop heuristic is weak on these data.
6. Landmark Distance Oracle — fastest, but ranked last when exactness is required.

---

## Empirical growth curves

All six methods are shown together on each plot with a common legend. A logarithmic vertical scale is used because their measured times differ by orders of magnitude.

### Query-time growth versus nodes

![Growth versus nodes](results/summary/growth_curves_vs_nodes.png)

### Query-time growth versus edges

![Growth versus edges](results/summary/growth_curves_vs_edges.png)

### Total cost including preprocessing

![Total cost](results/summary/total_cost_growth_vs_nodes.png)

### Additional comparisons

<table>
<tr>
<td width="50%"><img src="results/summary/runtime_ranking.png" width="100%"><br><b>Average query-speed ranking</b></td>
<td width="50%"><img src="results/summary/preprocessing_query_tradeoff.png" width="100%"><br><b>Preprocessing versus query time</b></td>
</tr>
</table>

These curves are empirical observations from four datasets; they are not mathematical proofs of asymptotic complexity.

---

## Incremental video gallery

The repository contains:

```text
4 ecological networks × 6 methods = 24 MP4 videos
```

- Dijkstra shows the full SSSP tree growing until all reachable nodes are settled.
- A* and ALT show search-tree expansion and the exact final path.
- Bidirectional Dijkstra shows forward and backward frontiers before the final route.
- Hub Labeling introduces the selected hub and constructs the exact route through it.
- The Distance Oracle introduces the selected landmark and constructs the approximate route.
- Every video includes progress, execution time, explored nodes when applicable, and path cost.

### Visual preview — click a card to open its video

<table>
<tr><td align="center" width="33%">
<a href="results/videos/eco-stmarks/binary_heap_dijkstra.mp4">
<img src="results/images/algorithms/eco-stmarks/binary_heap_dijkstra.png" width="100%"><br>
<b>Dijkstra</b> — open video
</a>
</td><td align="center" width="33%">
<a href="results/videos/eco-stmarks/astar_hop.mp4">
<img src="results/images/algorithms/eco-stmarks/astar_hop.png" width="100%"><br>
<b>A*</b> — open video
</a>
</td><td align="center" width="33%">
<a href="results/videos/eco-stmarks/alt.mp4">
<img src="results/images/algorithms/eco-stmarks/alt.png" width="100%"><br>
<b>ALT</b> — open video
</a>
</td></tr><tr><td align="center" width="33%">
<a href="results/videos/eco-stmarks/bidirectional_dijkstra.mp4">
<img src="results/images/algorithms/eco-stmarks/bidirectional_dijkstra.png" width="100%"><br>
<b>Bidirectional</b> — open video
</a>
</td><td align="center" width="33%">
<a href="results/videos/eco-stmarks/full_hub_labeling.mp4">
<img src="results/images/algorithms/eco-stmarks/full_hub_labeling.png" width="100%"><br>
<b>Hub Labeling</b> — open video
</a>
</td><td align="center" width="33%">
<a href="results/videos/eco-stmarks/landmark_oracle.mp4">
<img src="results/images/algorithms/eco-stmarks/landmark_oracle.png" width="100%"><br>
<b>Distance Oracle</b> — open video
</a>
</td></tr>
</table>

### All 24 videos

| Network | Dijkstra | A* | ALT | Bidirectional | Hub Labeling | Distance Oracle |
|---|---|---|---|---|---|---|
| `eco-stmarks` | [MP4](results/videos/eco-stmarks/binary_heap_dijkstra.mp4) | [MP4](results/videos/eco-stmarks/astar_hop.mp4) | [MP4](results/videos/eco-stmarks/alt.mp4) | [MP4](results/videos/eco-stmarks/bidirectional_dijkstra.mp4) | [MP4](results/videos/eco-stmarks/full_hub_labeling.mp4) | [MP4](results/videos/eco-stmarks/landmark_oracle.mp4) |
| `eco-mangwet` | [MP4](results/videos/eco-mangwet/binary_heap_dijkstra.mp4) | [MP4](results/videos/eco-mangwet/astar_hop.mp4) | [MP4](results/videos/eco-mangwet/alt.mp4) | [MP4](results/videos/eco-mangwet/bidirectional_dijkstra.mp4) | [MP4](results/videos/eco-mangwet/full_hub_labeling.mp4) | [MP4](results/videos/eco-mangwet/landmark_oracle.mp4) |
| `eco-florida` | [MP4](results/videos/eco-florida/binary_heap_dijkstra.mp4) | [MP4](results/videos/eco-florida/astar_hop.mp4) | [MP4](results/videos/eco-florida/alt.mp4) | [MP4](results/videos/eco-florida/bidirectional_dijkstra.mp4) | [MP4](results/videos/eco-florida/full_hub_labeling.mp4) | [MP4](results/videos/eco-florida/landmark_oracle.mp4) |
| `eco-foodweb-baywet` | [MP4](results/videos/eco-foodweb-baywet/binary_heap_dijkstra.mp4) | [MP4](results/videos/eco-foodweb-baywet/astar_hop.mp4) | [MP4](results/videos/eco-foodweb-baywet/alt.mp4) | [MP4](results/videos/eco-foodweb-baywet/bidirectional_dijkstra.mp4) | [MP4](results/videos/eco-foodweb-baywet/full_hub_labeling.mp4) | [MP4](results/videos/eco-foodweb-baywet/landmark_oracle.mp4) |

---

## How the visualizations are created

[`src/submission_visualizations.py`](src/submission_visualizations.py) creates the dashboards, algorithm frames, videos, and comparison plots.

- A fixed layout keeps nodes in the same positions throughout every animation.
- Background edges remain visible but subdued.
- Active tree/search edges use method-specific accent colors.
- The final route is highlighted in white.
- Source, target, hub, and landmark have distinct visual markers.
- Frames are encoded as browser-friendly H.264 MP4 files.

Generate only the dashboards:

```bash
python src/submission_visualizations.py --overview-only
```

Generate one method for one dataset:

```bash
python src/submission_visualizations.py --dataset eco-florida --method alt
```

Regenerate the comparison figures:

```bash
python src/submission_visualizations.py --plots-only
```

---

## Installation and execution

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### Quick validation

This rebuilds the runtime tables, dashboards, and plots without recreating all videos:

```bash
python src/ecological_project.py --skip-videos --skip-readme
python src/submission_visualizations.py --overview-only
python src/submission_visualizations.py --plots-only
python src/build_readme.py
```

On Windows, run:

```text
run_quick_test.bat
```

### Complete rebuild

On Windows:

```text
run_project.bat
```

On macOS/Linux:

```bash
bash run_project.sh
```

The complete build regenerates benchmark CSV files, four dashboard images, twenty-four videos, final algorithm PNG files, growth plots, and this README.

Validate all required submission files and video properties:

```bash
python src/validate_submission.py
```

---

## Project structure

```text
Ecological-Networks-SSSP/
├── README.md
├── requirements.txt
├── assets/
│   └── hero_network_profile.png
├── data/
│   ├── eco-stmarks.edges
│   ├── eco-mangwet.edges
│   ├── eco-florida.edges
│   └── eco-foodweb-baywet.edges
├── src/
│   ├── ecological_project.py
│   ├── submission_visualizations.py
│   ├── build_readme.py
│   ├── build_slides.py
│   └── validate_submission.py
├── results/
│   ├── images/
│   │   ├── *_overview.png
│   │   └── algorithms/
│   ├── summary/
│   │   ├── graph_statistics.csv
│   │   ├── visualization_metadata.csv
│   │   ├── runtime_results_all_networks.csv
│   │   └── *.png
│   └── videos/
│       ├── eco-stmarks/
│       ├── eco-mangwet/
│       ├── eco-florida/
│       └── eco-foodweb-baywet/
└── slides/
    └── ecological_networks_shortest_paths.pptx
```

---

## Limitations

- Four datasets provide a course-level empirical comparison, not a universal scalability proof.
- Two datasets have the same node and edge counts.
- Runtime values depend on hardware and background system load.
- The raw third-column value is treated as cost.
- A* cannot use a strong geographic heuristic because coordinates are absent.
- Full Hub Labeling is an educational full-label implementation rather than a compressed industrial implementation.
- Except for Dijkstra, the selected accelerated methods are mainly point-to-point rather than complete SSSP algorithms.

## Presentation

[Download the presentation slides](slides/ecological_networks_shortest_paths.pptx)

## Originality statement

This documentation and its interpretation were written specifically for this mini-project. The tables, conclusions, plots, dashboards, and videos are derived from the included datasets and Python implementation.
