from __future__ import annotations
import os, sys, math, time, json, csv, random, shutil, zipfile, textwrap, subprocess, argparse
from pathlib import Path
from typing import Dict, Hashable, Optional, Callable, List, Tuple
import heapq
import statistics
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import imageio.v2 as imageio

# Portable project paths: they are resolved relative to this script, not /mnt/data.
PROJECT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT / 'data'
DATASETS = [
    ('eco-stmarks', DATA_DIR/'eco-stmarks.edges'),
    ('eco-mangwet', DATA_DIR/'eco-mangwet.edges'),
    ('eco-florida', DATA_DIR/'eco-florida.edges'),
    ('eco-foodweb-baywet', DATA_DIR/'eco-foodweb-baywet.edges'),
]

METHODS = [
    ('binary_heap_dijkstra', 'Binary-heap Dijkstra'),
    ('astar_hop', 'A* (hop lower bound)'),
    ('alt', 'ALT (A* + landmarks)'),
    ('bidirectional_dijkstra', 'Bidirectional Dijkstra'),
    ('full_hub_labeling', 'Full Hub Labeling'),
    ('landmark_oracle', 'Landmark Distance Oracle'),
]

# ---------------- Graph loading ----------------

def prepare_output_directories():
    # Keep source code, datasets, README, and slides. Only regenerate outputs.
    required_files = [path for _, path in DATASETS]
    missing = [str(path) for path in required_files if not path.exists()]
    if missing:
        raise FileNotFoundError(
            'Missing dataset file(s):\n' + '\n'.join(missing) +
            '\nKeep the four .edges files inside the project data folder.'
        )

    for relative_path in [
        Path('results/videos'),
        Path('results/images'),
        Path('results/summary'),
    ]:
        output_path = PROJECT / relative_path
        output_path.mkdir(parents=True, exist_ok=True)

    (PROJECT/'slides').mkdir(parents=True, exist_ok=True)

def load_graph(path: Path, directed=True, weight_mode='raw'):
    G = nx.DiGraph() if directed else nx.Graph()
    with open(path, encoding='utf-8', errors='replace') as f:
        for ln, line in enumerate(f, 1):
            line=line.strip()
            if not line or line[0] in '#%': continue
            parts=line.split()
            if len(parts) < 3: continue
            u, v = int(parts[0]), int(parts[1])
            w0 = float(parts[2])
            if w0 <= 0: continue
            w = w0 if weight_mode=='raw' else 1.0/w0
            if G.has_edge(u,v):
                if w < G[u][v]['weight']:
                    G[u][v]['weight']=w; G[u][v]['original_weight']=w0
            else:
                G.add_edge(u,v, weight=w, original_weight=w0)
    return G

def largest_component(G):
    if G.is_directed():
        comps = list(nx.strongly_connected_components(G))
    else:
        comps = list(nx.connected_components(G))
    c = max(comps, key=len)
    return G.subgraph(c).copy()

def undirected_lower_bound(G):
    U = nx.Graph()
    for u,v,d in G.edges(data=True):
        w = d['weight']
        if U.has_edge(u,v): U[u][v]['weight'] = min(U[u][v]['weight'], w)
        else: U.add_edge(u,v, weight=w)
    return U

# ---------------- Algorithms ----------------

def reconstruct(parent, source, target):
    if source == target: return [source]
    if target not in parent: return []
    path=[target]; cur=target
    while cur != source:
        cur = parent[cur]
        path.append(cur)
    path.reverse(); return path

def binary_heap_dijkstra(G, source, target=None):
    dist={source:0.0}; parent={}; pq=[(0.0,source)]; settled=set(); order=[]; parent_order=[]
    while pq:
        du,u = heapq.heappop(pq)
        if u in settled or du != dist.get(u): continue
        settled.add(u); order.append(u)
        if u in parent: parent_order.append((parent[u],u))
        if target is not None and u == target: break
        for v,d in G[u].items():
            nd=du+d['weight']
            if nd < dist.get(v, math.inf):
                dist[v]=nd; parent[v]=u; heapq.heappush(pq,(nd,v))
    path=[]
    if target is not None and target in dist: path=reconstruct(parent,source,target)
    return {'distance': dist.get(target, math.inf) if target is not None else None, 'distances':dist, 'parent':parent, 'path':path, 'expanded':order, 'tree_edges':parent_order}

def astar(G, source, target, h):
    g={source:0.0}; parent={}; pq=[(h(source),0.0,source)]; closed=set(); order=[]
    while pq:
        _,gu,u = heapq.heappop(pq)
        if u in closed or gu != g.get(u): continue
        closed.add(u); order.append(u)
        if u == target: break
        for v,d in G[u].items():
            ng=gu+d['weight']
            if ng < g.get(v,math.inf):
                g[v]=ng; parent[v]=u; heapq.heappush(pq,(ng+h(v),ng,v))
    return {'distance':g.get(target, math.inf), 'path':reconstruct(parent,source,target) if target in g else [], 'expanded':order, 'parent':parent}

def preprocess_hop(U):
    minw=min(d['weight'] for _,_,d in U.edges(data=True))
    hop={t:nx.single_source_shortest_path_length(U,t) for t in U.nodes()}
    return minw,hop

def make_hop(target,minw,hop):
    ht=hop[target]
    return lambda n: ht.get(n,0)*minw

def choose_landmarks(U, k=6):
    nodes=list(U.nodes())
    if not nodes: return [],{}
    first=max(nodes,key=lambda n:U.degree(n))
    landmarks=[first]
    dists={first:nx.single_source_dijkstra_path_length(U,first,weight='weight')}
    while len(landmarks) < min(k,len(nodes)):
        best=None; score=-1
        for n in nodes:
            if n in landmarks: continue
            s=min(dists[l].get(n,math.inf) for l in landmarks)
            if math.isfinite(s) and s > score:
                score=s; best=n
        if best is None: break
        landmarks.append(best)
        dists[best]=nx.single_source_dijkstra_path_length(U,best,weight='weight')
    return landmarks,dists

def make_alt(target, landmarks, ldist):
    def h(n):
        vals=[]
        for l in landmarks:
            d=ldist[l]
            if n in d and target in d: vals.append(abs(d[target]-d[n]))
        return max(vals) if vals else 0.0
    return h

def bidir(G, source, target):
    if source==target: return {'distance':0.0,'path':[source],'expanded_forward':[source],'expanded_backward':[target]}
    R=G.reverse(copy=False) if G.is_directed() else G
    df={source:0.0}; db={target:0.0}; pf={}; nb={}; qf=[(0,source)]; qb=[(0,target)]
    sf=set(); sb=set(); of=[]; ob=[]; best=math.inf; meet=None
    def clean(q,d,s):
        while q:
            x,n=q[0]
            if n in s or x != d.get(n): heapq.heappop(q)
            else: return x
        return math.inf
    while qf and qb:
        mf=clean(qf,df,sf); mb=clean(qb,db,sb)
        if mf+mb >= best: break
        if mf <= mb:
            du,u=heapq.heappop(qf)
            if u in sf or du != df.get(u): continue
            sf.add(u); of.append(u)
            if u in db and du+db[u] < best: best=du+db[u]; meet=u
            for v,d in G[u].items():
                nd=du+d['weight']
                if nd < df.get(v,math.inf): df[v]=nd; pf[v]=u; heapq.heappush(qf,(nd,v))
                if v in db and nd+db[v] < best: best=nd+db[v]; meet=v
        else:
            du,u=heapq.heappop(qb)
            if u in sb or du != db.get(u): continue
            sb.add(u); ob.append(u)
            if u in df and du+df[u] < best: best=du+df[u]; meet=u
            for p,d in R[u].items():
                nd=du+d['weight']
                if nd < db.get(p,math.inf): db[p]=nd; nb[p]=u; heapq.heappush(qb,(nd,p))
                if p in df and nd+df[p] < best: best=nd+df[p]; meet=p
    if meet is None: return {'distance':math.inf,'path':[],'expanded_forward':of,'expanded_backward':ob}
    left=[meet]; cur=meet
    while cur!=source:
        cur=pf[cur]; left.append(cur)
    left.reverse(); right=[]; cur=meet
    while cur!=target:
        cur=nb[cur]; right.append(cur)
    return {'distance':best,'path':left+right,'expanded_forward':of,'expanded_backward':ob}

def preprocess_hub(G):
    R=G.reverse(copy=False) if G.is_directed() else G
    froms={s:nx.single_source_dijkstra_path_length(G,s,weight='weight') for s in G.nodes()}
    tos={t:nx.single_source_dijkstra_path_length(R,t,weight='weight') for t in G.nodes()}
    return froms,tos

def hub_query(froms,tos,s,t):
    hubs = froms[s].keys() & tos[t].keys()
    best=math.inf; hub=None
    for h in hubs:
        cand=froms[s][h]+tos[t][h]
        if cand < best:
            best=cand; hub=h
    return best,hub

def preprocess_oracle(G, landmarks):
    R=G.reverse(copy=False) if G.is_directed() else G
    fl={l:nx.single_source_dijkstra_path_length(G,l,weight='weight') for l in landmarks}
    tl={l:nx.single_source_dijkstra_path_length(R,l,weight='weight') for l in landmarks}
    return fl,tl

def oracle_query(fl,tl,s,t):
    best=math.inf; lm=None
    for l in fl:
        cand=tl[l].get(s,math.inf)+fl[l].get(t,math.inf)
        if cand < best: best=cand; lm=l
    return best,lm

def route_via(G,s,mid,t):
    if mid is None: return []
    try:
        a=nx.shortest_path(G,s,mid,weight='weight')
        b=nx.shortest_path(G,mid,t,weight='weight')
        return a+b[1:]
    except Exception:
        return []

# ---------------- Benchmarking ----------------

def choose_source_target(G):
    # source highest degree; target farthest by shortest path among reachable nodes
    source=max(G.nodes(), key=lambda n: G.degree(n))
    lengths=nx.single_source_dijkstra_path_length(G,source,weight='weight')
    target=max((n for n in lengths if n!=source), key=lambda n:lengths[n])
    return source,target

def pair_sample(G, n=60, seed=42):
    rng=random.Random(seed); nodes=list(G.nodes()); pairs=[]
    for _ in range(n):
        s,t=rng.sample(nodes,2)
        pairs.append((s,t))
    return pairs

def bench_dataset(name,path):
    G_full=load_graph(path, directed=True)
    G=largest_component(G_full)
    U=undirected_lower_bound(G)
    is_planar,_=nx.check_planarity(undirected_lower_bound(G_full))
    source,target=choose_source_target(G)
    pairs=pair_sample(G, n=min(80, max(20, G.number_of_nodes())), seed=2026+G.number_of_nodes())
    # precompute structures and timings
    t0=time.perf_counter_ns(); minw,hop=preprocess_hop(U); t_hop=(time.perf_counter_ns()-t0)/1e6
    t0=time.perf_counter_ns(); landmarks,ldist=choose_landmarks(U,6); t_alt=(time.perf_counter_ns()-t0)/1e6
    t0=time.perf_counter_ns(); hfrom,hto=preprocess_hub(G); t_hub=(time.perf_counter_ns()-t0)/1e6
    t0=time.perf_counter_ns(); ofrom,oto=preprocess_oracle(G,landmarks); t_oracle=(time.perf_counter_ns()-t0)/1e6
    exact={}
    for s,t in pairs: exact[(s,t)]=binary_heap_dijkstra(G,s,t)['distance']
    rows=[]
    def add_row(label, pre_ms, exact_bool, func, expanded_func=None):
        qtimes=[]; exps=[]; stretches=[]; abs_errs=[]
        for s,t in pairs:
            t0=time.perf_counter_ns(); res=func(s,t); q=(time.perf_counter_ns()-t0)/1e6
            qtimes.append(q)
            dist=res['distance'] if isinstance(res,dict) else res[0]
            true=exact[(s,t)]
            stretches.append(dist/true if true>0 and math.isfinite(dist) else math.inf)
            abs_errs.append(dist-true if math.isfinite(dist) else math.inf)
            if expanded_func: exps.append(expanded_func(res))
        rows.append({
            'Dataset':name, 'Nodes':G_full.number_of_nodes(), 'Edges':G_full.number_of_edges(),
            'Search nodes':G.number_of_nodes(), 'Search edges':G.number_of_edges(),
            'Algorithm':label, 'Exact':exact_bool, 'Preprocessing time (ms)':pre_ms,
            'Mean query time (ms)':statistics.mean(qtimes), 'Median query time (ms)':statistics.median(qtimes),
            'Mean total cost (ms)':pre_ms+statistics.mean(qtimes),
            'Mean expanded nodes':statistics.mean(exps) if exps else math.nan,
            'Mean stretch':statistics.mean(stretches), 'Max stretch':max(stretches),
            'Mean absolute error':statistics.mean(abs_errs),
            'Source':source, 'Target':target, 'Planar':is_planar,
        })
    add_row('Binary-heap Dijkstra',0,True,lambda s,t: binary_heap_dijkstra(G,s,t),lambda r:len(r['expanded']))
    add_row('A* (hop lower bound)',t_hop,True,lambda s,t: astar(G,s,t,make_hop(t,minw,hop)),lambda r:len(r['expanded']))
    add_row('ALT (A* + landmarks)',t_alt,True,lambda s,t: astar(G,s,t,make_alt(t,landmarks,ldist)),lambda r:len(r['expanded']))
    add_row('Bidirectional Dijkstra',0,True,lambda s,t: bidir(G,s,t),lambda r:len(r['expanded_forward'])+len(r['expanded_backward']))
    add_row('Full Hub Labeling',t_hub,True,lambda s,t: hub_query(hfrom,hto,s,t),None)
    add_row('Landmark Distance Oracle',t_oracle,False,lambda s,t: oracle_query(ofrom,oto,s,t),None)
    return G_full,G,U,source,target,landmarks,ldist,minw,hop,hfrom,hto,ofrom,oto,is_planar,pd.DataFrame(rows)

# ---------------- Visualization / videos ----------------

def sample_indices(n, max_frames=50):
    if n <= max_frames: return list(range(1,n+1))
    vals=sorted(set(max(1, round(1 + i*(n-1)/(max_frames-1))) for i in range(max_frames)))
    return vals

def setup_plot(G,pos,title):
    fig,ax=plt.subplots(figsize=(6.4,4.8), dpi=100)
    ax.set_title(title, fontsize=12)
    ax.axis('off')
    nx.draw_networkx_edges(G,pos,ax=ax,arrows=False,alpha=0.10,width=0.45)
    nx.draw_networkx_nodes(G,pos,ax=ax,node_size=28,alpha=0.42)
    return fig,ax

def write_video_from_frames(frames, output, fps=4):
    imageio.mimsave(output, frames, fps=fps, macro_block_size=16)

def fig_to_image(fig):
    fig.canvas.draw()
    w,h=fig.canvas.get_width_height()
    img = np.asarray(fig.canvas.buffer_rgba())[:, :, :3]
    return img.copy()

import numpy as np

def video_dijkstra_sssp(G,pos,source,target,runtime_ms,out):
    res=binary_heap_dijkstra(G,source)
    order=res['expanded']; parent=res['parent']
    frames=[]; indices=sample_indices(len(order),25)
    for k in indices:
        current=set(order[:k])
        tree_edges=[(p,u) for u,p in parent.items() if u in current and p in current]
        fig,ax=setup_plot(G,pos,f"Binary-heap Dijkstra SSSP tree | {runtime_ms:.3f} ms | step {k}/{len(order)}")
        nx.draw_networkx_nodes(G,pos,nodelist=list(current),node_size=72,alpha=0.9,ax=ax)
        if tree_edges: nx.draw_networkx_edges(G,pos,edgelist=tree_edges,width=2.2,alpha=0.95,arrows=G.is_directed(),ax=ax)
        nx.draw_networkx_nodes(G,pos,nodelist=[source],node_size=190,node_shape='^',ax=ax)
        nx.draw_networkx_labels(G,pos,labels={source:f'S={source}'},font_size=8,ax=ax)
        frames.append(fig_to_image(fig)); plt.close(fig)
    write_video_from_frames(frames,out,fps=6)

def video_search(G,pos,source,target,result,title,runtime_ms,out):
    expanded=result['expanded']; path=result['path']; frames=[]; indices=sample_indices(len(expanded),22)
    path_edges=list(zip(path,path[1:]))
    for k in indices:
        current=list(dict.fromkeys(expanded[:k]))
        fig,ax=setup_plot(G,pos,f"{title} | {runtime_ms:.3f} ms | expanded {k}/{len(expanded)}")
        if current: nx.draw_networkx_nodes(G,pos,nodelist=current,node_size=70,node_shape='s',alpha=0.85,ax=ax)
        if k == indices[-1] and path_edges:
            nx.draw_networkx_edges(G,pos,edgelist=path_edges,width=2.8,alpha=0.98,arrows=G.is_directed(),ax=ax)
            nx.draw_networkx_nodes(G,pos,nodelist=path,node_size=90,ax=ax)
        nx.draw_networkx_nodes(G,pos,nodelist=[source],node_size=190,node_shape='^',ax=ax)
        nx.draw_networkx_nodes(G,pos,nodelist=[target],node_size=190,node_shape='X',ax=ax)
        nx.draw_networkx_labels(G,pos,labels={source:f'S={source}',target:f'T={target}'},font_size=8,ax=ax)
        frames.append(fig_to_image(fig)); plt.close(fig)
    write_video_from_frames(frames,out,fps=6)

def video_bidirectional(G,pos,source,target,result,runtime_ms,out):
    of=result['expanded_forward']; ob=result['expanded_backward']; path=result['path']; path_edges=list(zip(path,path[1:]))
    m=max(len(of),len(ob),1); frames=[]; indices=sample_indices(m,22)
    for k in indices:
        ff=of[:min(k,len(of))]; bb=ob[:min(k,len(ob))]
        fig,ax=setup_plot(G,pos,f"Bidirectional Dijkstra | {runtime_ms:.3f} ms | step {k}/{m}")
        if ff: nx.draw_networkx_nodes(G,pos,nodelist=ff,node_size=70,node_shape='s',alpha=0.85,ax=ax)
        if bb: nx.draw_networkx_nodes(G,pos,nodelist=bb,node_size=70,node_shape='D',alpha=0.85,ax=ax)
        if k == indices[-1] and path_edges:
            nx.draw_networkx_edges(G,pos,edgelist=path_edges,width=2.8,alpha=0.98,arrows=G.is_directed(),ax=ax)
            nx.draw_networkx_nodes(G,pos,nodelist=path,node_size=90,ax=ax)
        nx.draw_networkx_nodes(G,pos,nodelist=[source],node_size=190,node_shape='^',ax=ax)
        nx.draw_networkx_nodes(G,pos,nodelist=[target],node_size=190,node_shape='X',ax=ax)
        nx.draw_networkx_labels(G,pos,labels={source:f'S={source}',target:f'T={target}'},font_size=8,ax=ax)
        frames.append(fig_to_image(fig)); plt.close(fig)
    write_video_from_frames(frames,out,fps=6)

def video_via_node(G,pos,source,target,mid,path,title,mid_label,runtime_ms,out):
    frames=[]; path_edges=list(zip(path,path[1:]))
    for k in range(18):
        fig,ax=setup_plot(G,pos,f"{title} | {runtime_ms:.3f} ms")
        nx.draw_networkx_nodes(G,pos,nodelist=[source],node_size=190,node_shape='^',ax=ax)
        nx.draw_networkx_nodes(G,pos,nodelist=[target],node_size=190,node_shape='X',ax=ax)
        labels={source:f'S={source}',target:f'T={target}'}
        if mid is not None and k>=8:
            nx.draw_networkx_nodes(G,pos,nodelist=[mid],node_size=240,node_shape='*',ax=ax)
            labels[mid]=f'{mid_label}={mid}'
        if path_edges and k>=10:
            n_edges=max(1, round((k-9)/(17-9)*len(path_edges)))
            nx.draw_networkx_edges(G,pos,edgelist=path_edges[:n_edges],width=2.8,alpha=0.98,arrows=G.is_directed(),ax=ax)
            show_nodes=list(dict.fromkeys(path[:n_edges+1]))
            nx.draw_networkx_nodes(G,pos,nodelist=show_nodes,node_size=90,ax=ax)
        nx.draw_networkx_labels(G,pos,labels=labels,font_size=8,ax=ax)
        frames.append(fig_to_image(fig)); plt.close(fig)
    write_video_from_frames(frames,out,fps=6)

def draw_static_overview(G,pos,name,out):
    fig,ax=setup_plot(G,pos,f"{name}: ecological network ({G.number_of_nodes()} nodes, {G.number_of_edges()} edges)")
    fig.tight_layout(); fig.savefig(out,dpi=170); plt.close(fig)

def draw_plots(all_results):
    df=all_results.copy()
    summary=PROJECT/'results'/'summary'
    # query time vs nodes
    plt.figure(figsize=(11,7))
    for alg in df['Algorithm'].unique():
        part=df[df['Algorithm']==alg].sort_values('Nodes')
        plt.plot(part['Nodes'], part['Mean query time (ms)'], marker='o', label=alg)
    plt.yscale('log'); plt.xlabel('Number of nodes'); plt.ylabel('Mean query time (ms, log scale)')
    plt.title('Empirical computational cost growth vs number of nodes')
    plt.legend(fontsize=8); plt.tight_layout(); plt.savefig(summary/'growth_curves_vs_nodes.png',dpi=180); plt.close()
    # query time vs edges
    plt.figure(figsize=(11,7))
    for alg in df['Algorithm'].unique():
        part=df[df['Algorithm']==alg].sort_values('Edges')
        plt.plot(part['Edges'], part['Mean query time (ms)'], marker='o', label=alg)
    plt.yscale('log'); plt.xlabel('Number of edges'); plt.ylabel('Mean query time (ms, log scale)')
    plt.title('Empirical computational cost growth vs number of edges')
    plt.legend(fontsize=8); plt.tight_layout(); plt.savefig(summary/'growth_curves_vs_edges.png',dpi=180); plt.close()
    # total including preprocessing vs nodes
    plt.figure(figsize=(11,7))
    for alg in df['Algorithm'].unique():
        part=df[df['Algorithm']==alg].sort_values('Nodes')
        plt.plot(part['Nodes'], part['Mean total cost (ms)'], marker='o', label=alg)
    plt.yscale('log'); plt.xlabel('Number of nodes'); plt.ylabel('Preprocessing + mean query time (ms, log scale)')
    plt.title('Total empirical cost growth including preprocessing')
    plt.legend(fontsize=8); plt.tight_layout(); plt.savefig(summary/'total_cost_growth_vs_nodes.png',dpi=180); plt.close()
    # heatmap-ish table as image not needed

# ---------------- Documentation ----------------

def make_readme(all_df, graph_stats):
    # Build markdown tables
    runtime_table = all_df[['Dataset','Nodes','Edges','Algorithm','Exact','Preprocessing time (ms)','Mean query time (ms)','Mean expanded nodes','Mean stretch']].copy()
    for c in ['Preprocessing time (ms)','Mean query time (ms)','Mean expanded nodes','Mean stretch']:
        runtime_table[c] = runtime_table[c].map(lambda x: '' if pd.isna(x) else f"{x:.4f}")
    dataset_table = pd.DataFrame(graph_stats)
    ds_md = dataset_table.to_markdown(index=False)
    rt_md = runtime_table.to_markdown(index=False)
    video_lines=[]
    for dataset in dataset_table['Dataset']:
        video_lines.append(f"### {dataset}")
        for key,label in METHODS:
            video_lines.append(f"- [{label}](results/videos/{dataset}/{key}.mp4)")
        video_lines.append("")
    readme=f"""
# Ecological Networks — Shortest Path Construction and Visualization

This mini-project studies **ecological networks** as weighted graphs and compares shortest-path methods on multiple real food-web style datasets. In an ecological graph, nodes represent species or ecological entities, and edges represent interactions such as feeding relationships, energy transfer, dependency, or influence between entities.

## 1. Problem definition

The goal is to model each ecological dataset as a graph and study how shortest paths are constructed from a source node. A shortest path is the minimum-cost route between nodes based on edge weights. For the project experiments, the third column in each `.edges` file is treated as the path cost.

The main task is to visualize how the search grows and to compare empirical running time as the number of nodes and edges changes.

## 2. Selected network category: Ecological Networks

Ecological networks are useful because they can represent food webs, species interactions, habitat corridors, predator-prey links, and energy movement inside an ecosystem. Shortest-path analysis can help identify efficient interaction chains, influential species, and possible routes through which ecological effects can propagate.

## 3. Datasets used

{ds_md}

The graphs were loaded as **directed weighted graphs**. Because some directed ecological graphs are not fully strongly connected, each algorithm was evaluated inside the largest strongly connected component for fair source-target comparisons.

## 4. Graph modeling

Each input file contains rows like:

```text
source_node target_node weight
```

The project represents this as:

- **node** = ecological entity/species;
- **directed edge** = ecological interaction;
- **weight** = path cost;
- **shortest path** = minimum total interaction cost.

## 5. Algorithms overview

### Binary-heap Dijkstra

This is the main exact SSSP method. It starts from one source node and repeatedly expands the unsettled node with the smallest current distance. Its video shows the true SSSP tree growing step by step.

### A* with hop-count lower bound

A* is an exact heuristic search method when the heuristic never overestimates the real remaining cost. Since this dataset does not include geographic coordinates, the heuristic used here is based on undirected hop distance multiplied by the minimum edge cost.

### ALT: A* with landmarks

ALT improves A* by choosing landmark nodes and using triangle-inequality lower bounds to guide the search. It is exact when the heuristic is admissible. The video shows how ALT usually expands fewer nodes than ordinary Dijkstra.

### Bidirectional Dijkstra

Bidirectional Dijkstra is mainly a point-to-point shortest-path method. It searches forward from the source and backward from the target until the two searches meet.

### Full Hub Labeling

Hub Labeling is a preprocessing-based exact method. It first computes labels using hub nodes, then answers shortest-path queries very quickly by finding a common hub. In this implementation, every node is allowed as a hub, which is exact but not space-optimized.

### Landmark Distance Oracle

This is an approximate accelerated method. It preprocesses distances to and from landmark nodes, then estimates a route from the source to a landmark and from that landmark to the target. It is very fast, but it can be inaccurate on some pairs.

### Structured-graph category note

The uploaded ecological graphs are not grid graphs and do not include geometric coordinates. The Florida graph is also not planar. Therefore Thorup/planar/grid-specific algorithms are reported as **not applicable** rather than forced incorrectly.

## 6. Runtime results

{rt_md}

## 7. Growth curves

- [Growth curves versus number of nodes](results/summary/growth_curves_vs_nodes.png)
- [Growth curves versus number of edges](results/summary/growth_curves_vs_edges.png)
- [Total cost growth including preprocessing](results/summary/total_cost_growth_vs_nodes.png)

## 8. Incremental visualizations / videos

The Dijkstra videos show a true SSSP tree growing from one source node. A*, ALT, and Bidirectional Dijkstra are point-to-point methods, so their videos show search expansion and the final shortest path. Hub Labeling and Landmark Oracle show the selected hub/landmark and the resulting path.

{chr(10).join(video_lines)}

## 9. How to run

Install the dependencies:

```bash
pip install -r requirements.txt
```

Run the experiment:

```bash
python src/ecological_project.py
```

## 10. Conclusion

Binary-heap Dijkstra is the clearest baseline for SSSP construction. A* and ALT are exact when their heuristics are admissible, but their advantage depends on heuristic quality. Bidirectional Dijkstra reduces search effort for point-to-point queries. Hub Labeling has higher preprocessing cost but gives very fast exact queries. Landmark Distance Oracle is the fastest query method, but it is approximate and may produce high error on difficult source-target pairs.
"""
    (PROJECT/'README.md').write_text(textwrap.dedent(readme).strip()+"\n",encoding='utf-8')
    req='''networkx\npandas\nmatplotlib\nimageio\nimageio-ffmpeg\npython-pptx\n'''
    (PROJECT/'requirements.txt').write_text(req,encoding='utf-8')
    # include simplified runnable script as source

# ---------------- Main ----------------

def main():
    parser = argparse.ArgumentParser(
        description='Run ecological shortest-path experiments and generate project outputs.'
    )
    parser.add_argument(
        '--skip-videos',
        action='store_true',
        help='Generate tables and plots without recreating the 24 MP4 videos.',
    )
    args = parser.parse_args()

    prepare_output_directories()
    all_rows=[]; graph_stats=[]
    overview_paths=[]
    for name,path in DATASETS:
        print('Processing', name)
        G_full,G,U,source,target,landmarks,ldist,minw,hop,hfrom,hto,ofrom,oto,is_planar,df=bench_dataset(name,path)
        all_rows.append(df)
        graph_stats.append({
            'Dataset':name, 'Nodes':G_full.number_of_nodes(), 'Edges':G_full.number_of_edges(),
            'Search component nodes':G.number_of_nodes(), 'Search component edges':G.number_of_edges(),
            'Source':source, 'Target':target, 'Planar':is_planar,
        })
        # layout based on full graph projected undirected but use component positions as sub mapping
        pos=nx.spring_layout(G_full.to_undirected(), seed=42, iterations=100)
        img_path=PROJECT/'results'/'images'/f'{name}_overview.png'
        draw_static_overview(G_full,pos,name,img_path)
        overview_paths.append(img_path)
        if not args.skip_videos:
            # Query runtime for source-target for video titles
            video_dir=PROJECT/'results'/'videos'/name
            video_dir.mkdir(parents=True,exist_ok=True)
            # Dijkstra SSSP
            t0=time.perf_counter_ns(); dres=binary_heap_dijkstra(G,source); rt=(time.perf_counter_ns()-t0)/1e6
            video_dijkstra_sssp(G,pos,source,target,rt,video_dir/'binary_heap_dijkstra.mp4')
            # A*
            t0=time.perf_counter_ns(); ares=astar(G,source,target,make_hop(target,minw,hop)); rt=(time.perf_counter_ns()-t0)/1e6
            video_search(G,pos,source,target,ares,'A* hop heuristic search',rt,video_dir/'astar_hop.mp4')
            # ALT
            t0=time.perf_counter_ns();altres=astar(G,source,target,make_alt(target,landmarks,ldist)); rt=(time.perf_counter_ns()-t0)/1e6
            video_search(G,pos,source,target,altres,'ALT search',rt,video_dir/'alt.mp4')
            # Bidir
            t0=time.perf_counter_ns(); bres=bidir(G,source,target); rt=(time.perf_counter_ns()-t0)/1e6
            video_bidirectional(G,pos,source,target,bres,rt,video_dir/'bidirectional_dijkstra.mp4')
            # Hub
            t0=time.perf_counter_ns(); hd,hub=hub_query(hfrom,hto,source,target); rt=(time.perf_counter_ns()-t0)/1e6
            hpath=route_via(G,source,hub,target)
            video_via_node(G,pos,source,target,hub,hpath,'Full Hub Labeling query','Hub',rt,video_dir/'full_hub_labeling.mp4')
            # Oracle
            t0=time.perf_counter_ns(); od,lm=oracle_query(ofrom,oto,source,target); rt=(time.perf_counter_ns()-t0)/1e6
            opath=route_via(G,source,lm,target)
            video_via_node(G,pos,source,target,lm,opath,'Landmark Distance Oracle query','Landmark',rt,video_dir/'landmark_oracle.mp4')
    all_df=pd.concat(all_rows,ignore_index=True)
    all_df.to_csv(PROJECT/'results'/'summary'/'runtime_results_all_networks.csv',index=False)
    pd.DataFrame(graph_stats).to_csv(PROJECT/'results'/'summary'/'graph_statistics.csv',index=False)
    draw_plots(all_df)
    make_readme(all_df, graph_stats)
    print('Done project at', PROJECT)

if __name__=='__main__':
    main()
