# K-NODES

K-NODES is a Python library for ranking vertices in complex networks. It
provides algorithms for subgraph centrality, communicability, and starting
convenience, as well as common NetworkX centrality measures.

The package contains the calculation library only; it does not install or run
the K-NODES desktop application or its API server.

## Installation

K-NODES requires Python 3.9 or newer. Python 3.10–3.12 is recommended.

```bash
python -m pip install knodes
```

### Create and activate a virtual environment

Run these commands from the folder where you want to keep your Python project.
The first command creates a local `.venv` directory; activate it using the
instructions for your operating system and shell.

**Windows — PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows — Command Prompt**

```bat
py -m venv .venv
.\.venv\Scripts\activate.bat
```

**Windows — Git Bash**

```bash
python -m venv .venv
source .venv/Scripts/activate
```

**macOS and Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Debian/Ubuntu, if creating the environment fails because the `venv` module
is missing, install it with `sudo apt-get install python3-venv`. If you use a
versioned interpreter, install the matching package (for example,
`python3.10-venv`).

When activation succeeds, your shell prompt usually shows `(.venv)`. Upgrade
pip and install K-NODES while the environment is active:

```bash
python -m pip install --upgrade pip
python -m pip install knodes
```

If PowerShell blocks the activation script, use the Command Prompt activation
command above or run the environment's Python directly from
`.venv\Scripts\python.exe`.

To leave the environment later, run:

```bash
deactivate
```

The package installs NumPy, SciPy, and NetworkX. PRIMME is installed on
platforms other than Windows; when PRIMME is unavailable, the low-rank
algorithms use the SciPy ARPACK-based fallback.

On Linux, if pip needs to build PRIMME from source, install BLAS/LAPACK and a
Fortran compiler first. On Debian or Ubuntu:

```bash
sudo apt-get install libblas-dev liblapack-dev gfortran
```

## Quick start

The main algorithms accept a symmetric, square adjacency matrix in SciPy CSC
format. This example generates an undirected scale-free network and finds the
five vertices with the highest exponential subgraph centrality:

```python
from knodes import gauss, generate

adjacency = generate.generate_scale_free_complex_network(nnodes=100, k=5)

top_nodes, top_scores, reached_iteration_limit, iterations, _ = (
    gauss.sgcengauss(adjacency, fun_name="exp", nnodes=5)
)

for node, score in zip(top_nodes, top_scores):
    print(f"Vertex {node}: {score:.6f}")

if reached_iteration_limit:
    print("At least one calculation reached the Gauss iteration limit.")
```

Vertex indices returned by K-NODES are zero-based. The first two returned
arrays contain the top vertex indices and their scores, ordered from highest
to lowest score. A low-rank method may return additional near-tie candidates
when its convergence criteria request them; the first `nnodes` entries are
the requested top vertices.

## Input graphs

The built-in generators return SciPy CSC adjacency matrices. To use a
NetworkX graph, choose and keep an explicit ordering of its vertices when
building the matrix. This lets you map K-NODES' zero-based indices back to
your original vertex labels:

```python
import networkx as nx
from scipy.sparse import csc_matrix
from knodes import gauss

graph = nx.karate_club_graph()
vertex_labels = list(graph.nodes())
adjacency = csc_matrix(
    nx.to_scipy_sparse_array(
        graph,
        nodelist=vertex_labels,
        format="csc",
        dtype=float,
    )
)

top_indices, top_scores, *_ = gauss.sgcengauss(
    adjacency, fun_name="exp", nnodes=5
)
top_labels = [vertex_labels[int(index)] for index in top_indices]
print(list(zip(top_labels, top_scores)))
```

You can also load a network from a MATLAB `.mat`, GEXF `.gexf`, or
Graphology-compatible `.json` file. Pass an open binary file and its extension
to `knodes.io.extract_complex_network_from_files`:

```python
from knodes import gauss, io

with open("network.json", "rb") as graph_file:
    adjacency = io.extract_complex_network_from_files(graph_file, ".json")

top_nodes, scores, *_ = gauss.sgcengauss(
    adjacency, fun_name="exp", nnodes=5
)
print(list(zip(top_nodes, scores)))
```

MATLAB files must contain exactly one non-metadata variable representing the
adjacency matrix. Graphology JSON files need a `nodes` array of objects with
`key` values and an `edges` array with `source` and `target` keys. GEXF files
are read as XML. All formats produce an unweighted, undirected CSC matrix;
the JSON `nodes` order determines its vertex indices. The returned matrix
does not include a mapping back to external vertex labels or keys.

The matrix must be square and symmetric for the matrix-function algorithms.
The low-rank methods are designed for unweighted adjacency matrices. For
communicability methods, the source vertex `i` is a zero-based matrix index;
an isolated source vertex has no other vertices to rank.

All nine matrix-function algorithms accept `verbose=True` to display a
progress bar with elapsed time; progress output is disabled by default. This
option is available on `sgcengauss`, `commgauss`, `stconvgauss`, `sgcenlr`,
`commlr`, `stconvlr`, `sgcenhyb`, `commhyb`, and `stconvhyb`.

## Measures and functions

The matrix-function algorithms support two functions of the adjacency matrix
`A`:

- `"exp"`: the matrix exponential `exp(A)`; this is the default.
- `"res"`: the resolvent `(I - alpha*A)^-1`.

The resolvent requires an `alpha` value satisfying
`0 < alpha < 1 / lambda_max(A)`, where `lambda_max(A)` is the largest
eigenvalue. Pass it in the `opts` dictionary. For example:

```python
from knodes import gauss
from scipy.sparse.linalg import eigsh

lambda_max = eigsh(adjacency, k=1, which="LA", return_eigenvectors=False)[0]
alpha = 0.9 / lambda_max
opts = {"alpha": alpha}

top_nodes, scores, *_ = gauss.sgcengauss(
    adjacency, fun_name="res", nnodes=5, opts=opts
)
```

The three measures are:

| Measure | Meaning | Matrix-function result |
| --- | --- | --- |
| Subgraph centrality | Closed-walk contribution at each vertex | `[f(A)]_ii` |
| Communicability | Connection strength from a source vertex `i` to other vertices | `[f(A)]_ij` |
| Starting convenience | Total communicability from each vertex to the network | `[f(A) 1]_i` |

Here, `f(A)` is either `exp(A)` or the resolvent specified above.

## Algorithms

The `gauss`, `lowrank`, and `hybrid` modules implement the same three
measures:

| Measure | Gauss quadrature | Low-rank approximation | Hybrid |
| --- | --- | --- | --- |
| Subgraph centrality | `gauss.sgcengauss` | `lowrank.sgcenlr` | `hybrid.sgcenhyb` |
| Communicability | `gauss.commgauss` | `lowrank.commlr` | `hybrid.commhyb` |
| Starting convenience | `gauss.stconvgauss` | `lowrank.stconvlr` | `hybrid.stconvhyb` |

Gauss methods evaluate the measure using Lanczos quadrature. Low-rank methods
use computed eigenpairs to estimate scores and identify candidates. Hybrid
methods first select candidates using a low-rank approximation, then refine
their scores with Gauss quadrature.

All methods accept `A`, `fun_name`, `nnodes`, and an optional `opts`
dictionary. Communicability methods also require `i`, the source vertex
index. For example:

```python
from knodes import gauss, hybrid, lowrank

top_nodes, scores, *_ = gauss.commgauss(
    adjacency, i=0, fun_name="exp", nnodes=5
)

approx_nodes, approx_scores, eigenpairs_used, history, status = lowrank.sgcenlr(
    adjacency, fun_name="exp", nnodes=5
)

hybrid_nodes, hybrid_scores, *diagnostics = hybrid.sgcenhyb(
    adjacency,
    fun_name="exp",
    nnodes=5,
    opts={"lr_nnodes": 20},
)
```

For hybrid methods, `opts["lr_nnodes"]` is optional and defaults to `nnodes`;
values below `nnodes` are raised to `nnodes`. The low-rank stage returns every
remaining candidate, along with a convergence status (`"strong convergence"`,
`"weak convergence"`, or `"no convergence"`). Hybrid methods refine those
candidates with Gauss quadrature and return full-length score vectors indexed
by vertex, plus convergence and diagnostic information. All nine matrix-function
algorithms continue to accept `verbose=True` for progress bars.

### Options

Options are passed as a dictionary using the names below:

```python
opts = {
    "gauss_tol": 1e-6,
    "gauss_max_iterations": 200,
}
top_nodes, scores, *_ = gauss.sgcengauss(
    adjacency, nnodes=5, opts=opts
)
```

Common Gauss options:

- `gauss_tol`: quadrature convergence tolerance.
- `gauss_max_iterations`: maximum number of Lanczos iterations.
- `gauss_largest_eigenvalue`: provide an upper bound for the largest
  eigenvalue; otherwise it is computed automatically.
- `alpha`: resolvent parameter when `fun_name="res"`.

Low-rank options use the `lr_` prefix. The most useful include
`lr_max_iterations`, `lr_max_eigenvectors`, `lr_approximation_tol`,
`lr_primme_batch_size`, `lr_primme_tol`, and
`lr_primme_max_iterations`. Hybrid methods accept options for both stages.
Defaults can differ by measure and algorithm; consult the function's
docstring for the full option list.

## Network generators

The `generate` module provides three undirected graph generators. Each
returns a SciPy CSC adjacency matrix:

```python
from knodes import generate

scale_free = generate.generate_scale_free_complex_network(
    nnodes=100, k=5
)
small_world = generate.generate_small_world_complex_network(
    nnodes=100, k=6, probability=0.1
)
random_graph = generate.generate_random_model_complex_network(
    nnodes=100, probability=0.05
)
```

- `generate_scale_free_complex_network(nnodes, k=5)` uses the
  Barabási–Albert model.
- `generate_small_world_complex_network(nnodes, k=5, probability=0.01)`
  uses the Watts–Strogatz model.
- `generate_random_model_complex_network(nnodes, probability)` uses the
  Erdős–Rényi model.

## Standard centrality measures

The `centralities_nx` module wraps NetworkX centrality functions. Each
function takes the CSC adjacency matrix and the number of top vertices to
return. It returns `(vertex_indices, scores)`, ordered by descending score:

```python
from knodes import centralities_nx

nodes, scores = centralities_nx.compute_degree_centrality(
    adjacency, nnodes=5
)
```

Available functions are:

- `compute_degree_centrality`
- `compute_eigenvector_centrality`
- `compute_katz_centrality`
- `compute_pagerank`
- `compute_betweenness_centrality`
- `compute_closeness_centrality`

The eigenvector, Katz, and PageRank functions also accept iteration and
tolerance parameters. Katz centrality accepts `alpha` and `beta`; PageRank
accepts its damping parameter `alpha`.

## API reference

All public functions and their detailed parameter descriptions are available
in the module docstrings:

- `knodes.generate`
- `knodes.io`
- `knodes.gauss`
- `knodes.lowrank`
- `knodes.hybrid`
- `knodes.centralities_nx`

## License

K-NODES is distributed under the MIT License.
