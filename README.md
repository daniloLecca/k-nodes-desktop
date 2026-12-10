
# K-NODES

![GitHub Release](https://img.shields.io/github/v/release/daniloLecca/k-nodes-desktop) ![GitHub Release Date](https://img.shields.io/github/release-date/daniloLecca/k-nodes-desktop?display_date=published_at)

K-NODES: Network-Oriented Detection and Selection of Key Nodes

Caterina FENU, Danilo LECCA, and Fabio PILI

ETNA Volume XX, Pages yy-zz, year

[link](https://etna.math.kent.edu/url_available_after_acceptance)

DESCRIPTION
-----------

An online and desktop tool for complex network analysis via centrality measures computation.

Some of the key functionalities offered by K-NODES:

* Visualization of the complex network with interactive features, especially useful for topological analysis.
* Upload a network or generate a synthetic one with several models and parameters.
* Compute centrality measures with different algorithms and options.
* Explore, interact and download the results with specific functionalities.

Release: 1.0, November 2026

Programming language: Python

DISCLAIMER
----------
ETNA editors have test run the code, but the responsibility of the correctness
of the code is with the authors. ETNA is not responsible for any problems the
code may cause; see the file License.md for details.

---

## Table of contents

- [K-NODES](#k-nodes)
  - [DESCRIPTION](#description)
  - [DISCLAIMER](#disclaimer)
  - [Table of contents](#table-of-contents)
  - [Getting started](#getting-started)
    - [Web version](#web-version)
    - [Desktop version](#desktop-version)
      - [Windows](#windows)
        - [Step 1](#step-1)
        - [Step 2](#step-2)
      - [MacOS](#macos)
        - [Method 1: Remove the Quarantine Flag](#method-1-remove-the-quarantine-flag)
        - [Method 2: System Settings Override](#method-2-system-settings-override)
      - [Linux](#linux)
        - [Step 1: Make the AppImage executable](#step-1-make-the-appimage-executable)
        - [Step 2: Ensure Fuse2 is installed](#step-2-ensure-fuse2-is-installed)
        - [Step 3: Run the application](#step-3-run-the-application)
    - [Python library (`pip`)](#python-library-pip)
    - [Standalone package ZIP](#standalone-package-zip)
    - [Build from source](#build-from-source)
      - [1. Install the prerequisites](#1-install-the-prerequisites)
      - [2. Get the source code](#2-get-the-source-code)
      - [3. Install project dependencies](#3-install-project-dependencies)
      - [4. Test and build the desktop application](#4-test-and-build-the-desktop-application)
  - [Description](#description-1)
  - [Usage](#usage)
    - [Network input and synthetic graph generation](#network-input-and-synthetic-graph-generation)
    - [Visualization and interaction](#visualization-and-interaction)
    - [Centrality computation](#centrality-computation)
    - [Results diagnostics and exportation](#results-diagnostics-and-exportation)
  - [Library demos](#library-demos)
  - [Tutorial and verification](#tutorial-and-verification)
  - [Reproducing the numerical experiments](#reproducing-the-numerical-experiments)
    - [A. Arctic network: hybrid method versus Gauss quadrature](#a-arctic-network-hybrid-method-versus-gauss-quadrature)
    - [B. Performance comparison with SoftNet](#b-performance-comparison-with-softnet)

## Getting started

### Web version

K-NODES is available online with the same functionalities of the desktop version.
You can visit K-NODES at [knodes.unica.it](https://knodes.unica.it).

---

### Desktop version

Click on [Releases](https://github.com/daniloLecca/k-nodes-desktop/releases) and download the latest version suited for your device.

#### Windows

##### Step 1

> [!IMPORTANT]
> Make sure to have installed Microsoft Visual C++ Redistributable.

In order to do this, run the following command in PowerShell:

```powershell
Get-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\* | Where-Object { $_.DisplayName -like "*Visual C++*" } | Select-Object DisplayName, DisplayVersion
```

if nothing gets displayed, you can install it at [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170). Once you installed it, restart your device.

##### Step 2

Open *K-NODES.Setup.1.0.0.exe*. If a Microsoft security window opens, click *More info > Run anyway*.

---

#### MacOS

The currently published macOS installer targets Apple Silicon (`arm64`); an
Intel (`x64`) installer is not available in the current release.

1. Open *K-NODES-1.0.0-arm64.dmg*
2. Move *K-NODES* to the Applications folder.
3. Eject the mounted disk image.

>[!IMPORTANT]
> Because K-NODES is an open-source project and not notarized through a paid Apple Developer certificate, macOS will
> flag it with a security warning on first launch (e.g., "K-NODES is damaged and can’t be opened" or "Apple cannot
> check it for malicious software").
> You can bypass this warning using either of the methods below.

##### Method 1: Remove the Quarantine Flag

1. Open Terminal (Cmd + Space, type Terminal, and press Enter).
2. Run the following command:

```bash
sudo xattr -cr /Applications/K-NODES.app
```

3. Type your macOS administrator password when prompted (characters will not show while typing) and press Enter.
4. Launch K-NODES normally from your Applications folder or Spotlight.

> [!NOTE]
> Note: If you moved the app to a custom folder instead of /Applications, replace the path above with the actual path
> to the app.

##### Method 2: System Settings Override

1. Try to open K-NODES once from /Applications so macOS logs the launch attempt, then close the warning dialog.
2. Open System Settings (or System Preferences on macOS Monterey and older).
3. Navigate to Privacy & Security.
4. Scroll down to the Security section.
5. You will see a notice: "K-NODES was blocked from use because it is not from an identified developer."
6. Click Open Anyway next to the notice and confirm with your admin password or Touch ID.

---

#### Linux

##### Step 1: Make the AppImage executable

Before running the application, grant execute permissions to the downloaded `.AppImage` file:

```bash

chmod +x K-NODES-1.0.0.AppImage

```

##### Step 2: Ensure Fuse2 is installed

> [!IMPORTANT]
> AppImage files require libfuse2 to mount and run. Many recent Linux distributions
> (such as Ubuntu 22.04 and newer, Debian 12, Fedora) do not include libfuse2 by
> default as they have transitioned to fuse3.

If running the AppImage produces an error related to FUSE (e.g., `dlopen(): error loading libfuse.so.2` or `AppImages require FUSE to run`), install the compatibility package:

* **Ubuntu / Debian / Mint**
  
```bash
sudo apt update
sudo apt install libfuse2
```

* **Fedora**

```bash
sudo dnf install fuse-libs
```

* **Arch Linux / Manjaro**
  
```bash
sudo pacman -S fuse2
```

##### Step 3: Run the application

Double-click K-NODES-1.0.0.AppImage or launch it from the terminal:

```bash
./K-NODES-1.0.0.AppImage
```

> [!TIP]
> If you cannot or do not wish to install `libfuse2`, you can launch the app directly
> by passing the `--appimage-extract-and-run` flag:

```bash
./K-NODES-1.0.0.AppImage --appimage-extract-and-run
```

> [!NOTE]
If the application fails to start due to Chromium/Electron sandbox issues (e.g. running in Docker, over SSH, or under strict user namespaces), you may need to pass the --no-sandbox flag:

```bash
./K-NODES-1.0.0.AppImage --no-sandbox
```

---

### Python library (`pip`)

Install the calculation package from PyPI:

```bash
pip install knodes
```

The package provides the calculation modules independently of the FastAPI
application, for example:

```python
from knodes import gauss, lowrank, hybrid, centralities_nx, io
```

Further information is provided on [PyPI](https://pypi.org/project/knodes/), the Python Software Package Index.

---

### Standalone package ZIP

To create the ZIP, open a terminal at the repository root (the folder
containing this README and the Makefile). If this is your first build and
`backend/.venv` does not exist, run `make setup` first. Then run:

```bash
make build-zip
```

The archive is written to `dist/knodes-package.zip`. To use it, extract it
into a separate folder, then create a virtual environment and install
dependencies from inside the extracted folder.

**macOS and Linux**

```bash
mkdir -p ../knodes-project
unzip dist/knodes-package.zip -d ../knodes-project
cd ../knodes-project
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**Windows — PowerShell**

```powershell
Expand-Archive -Path .\dist\knodes-package.zip -DestinationPath ..\knodes-project
Set-Location ..\knodes-project
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run
`.\.venv\Scripts\python.exe -m pip install -r requirements.txt` instead. If
the ZIP is saved elsewhere, replace `.\dist\knodes-package.zip` with its path.

Create your Python script in the extracted `knodes-project` folder, alongside
the `knodes/` folder, and run it with the virtual environment active. For
example:

```python
from knodes import gauss, lowrank, hybrid, centralities_nx
```

>[!NOTE]
The commands above use Python 3.10. If another supported Python version is
installed, use its interpreter when creating the virtual environment.

---

### Build from source

This procedure builds the desktop application for the operating system on
which you run it. The Python backend performs the network calculations; Node.js
and npm build the Vue/Electron desktop interface; `make` runs the project
setup, test, and build commands.

#### 1. Install the prerequisites

- **Git** downloads the source code.
- **Python 3.10** is recommended (the package declares Python 3.9 or newer;
  Python 3.10–3.12 are the recommended versions). It runs the backend and
  creates the isolated Python environment used by the build.
- **Node.js 20** is recommended. Its installer includes **npm**, which
  installs the frontend packages and runs the Electron build.
- **GNU Make** runs the commands shown below.

Install [Git](https://git-scm.com/downloads), [Python
3.10](https://www.python.org/downloads/), and [Node.js
20](https://nodejs.org/en/download) using the official installers or package
manager for your operating system. Python 3.10 is the version used by the
project's cross-platform build workflow. On Windows, enable the option to
add Python to `PATH` when installing it. Open a new terminal after
installation, then check that the commands are available:

```bash
git --version
node --version
npm --version
make --version
```

Check the Python 3.10 interpreter that you will use for setup:

```bash
# macOS or Linux
python3.10 --version

# Windows PowerShell or Git Bash
py -3.10 --version
```

On macOS, install Apple's command-line developer tools to get `make` and the
compiler tools used by native Python dependencies:

```bash
xcode-select --install
```

On macOS, you can install the recommended Python and Node.js with Homebrew:

```bash
brew install python@3.10 node
```

On Debian or Ubuntu, install Python's virtual-environment support, Make, and
the native libraries/compiler required to build scientific dependencies such
as PRIMME. `libfuse2` is needed for the Linux AppImage:

```bash
sudo apt update
sudo apt install -y git make python3 python3-venv python3-dev \
  build-essential gfortran libblas-dev liblapack-dev libfuse2
```

If Python's `venv` module is missing on Debian/Ubuntu, the Makefile also
provides `make install-linux-venv` to install `python3-venv`. Run it before
`make setup`; it uses `sudo` and `apt-get`.

On Windows, install Git for Windows (which provides Git Bash) and GNU Make.
For example, from PowerShell:

```powershell
winget install --id Git.Git -e
winget install --id GnuWin32.Make -e
```

Close and reopen the terminal after installation. Run the build commands from
Git Bash or another terminal where `git`, `python`, `node`, `npm`, and `make`
are available. If Windows cannot find `make`, add the GnuWin32 Make `bin`
directory to `PATH` or use a package manager that installs Make on `PATH`.

#### 2. Get the source code

Clone the repository and change into its root directory (the directory
containing this README and the Makefile):

```bash
git clone https://github.com/danilolecca/k-nodes-desktop.git
cd k-nodes-desktop
```

If you already have the source code, open a terminal in the repository root
instead. The commands below must be run from this directory.

#### 3. Install project dependencies

Use the Python 3.10 executable explicitly when running setup so the virtual
environment uses the same version as the cross-platform build workflow. For
another Python version, use a supported interpreter (Python 3.9 or newer;
3.10–3.12 recommended) and replace `python3.10` or `py -3.10` with its
command.

```bash
# macOS or Linux
make setup PYTHON=python3.10

# Windows, from Git Bash with the Python launcher installed
make setup PYTHON="py -3.10"
```

This creates `backend/.venv`, installs the Python backend and build/test
dependencies into that environment, and runs `npm install` in `frontend/`.
The first setup requires an internet connection and can take several minutes.
You do not need to activate the virtual environment manually; the Makefile
uses its Python executable directly.

#### 4. Test and build the desktop application

Run the backend tests, then build the application:

```bash
make test
make build-desktop
```

`make build-desktop` first packages the Python backend with PyInstaller, then
builds the frontend and bundles both parts into a desktop installer. The
installer is written to `frontend/release/`: Windows produces an NSIS `.exe`,
macOS a `.dmg`, and Linux an `.AppImage`. Build one platform at a time on that
platform; GitHub Actions is used to build for all three operating systems.

To change calculation code before building, edit the modules in
`backend/knodes/`, then rerun `make test` and `make build-desktop`.

## Description

K-NODES proposes itself as a fast, reliable and accurate alternative for network analysis providing a wide range of options for graph visualization, centrality measures computation and data interpretation.

What differentiates K-NODES from the other tools is its unique architecture. An entirely *Python-driven* stack, with the aid of NumPy, SciPy, Networkx and FastAPI, establishes an excellent solution for performing accurate scientific calculations.

The entire GUI is built on top of Vue.js and employs specific tools and libraries in order to provide great performance and high usability. For example, leveraging [Sigma.js v3](https://www.sigmajs.org/) for network visualization ensures a smooth user experience, capable of handling the visualization of hundreds of thousands of nodes.

The neat separation between *frontend* and *backend* yields the possibility to scale and maintain them independently.

```mermaid
graph LR;
    subgraph Frontend [Frontend]
        Vue.js --> D3.js;
        Vue.js --> Sigma.js-V2;
        Vue.js <--> Electron.js;
    end

    Frontend <-- "Rest API" --> Backend;

    subgraph Backend [Backend]
        FastAPI --> SciPy;
        FastAPI --> NetworkX;
        FastAPI --> PRIMME;
    end

```

## Usage

### Network input and synthetic graph generation

Different file extensions are supported. Precisely, MATLAB `.mat` files, Graphology-compatible `.json` and [GEXF](https://gexf.net) `.gexf` format.

> [!NOTE]
> MATLAB `.mat` file must contain exactly one variable representing the sparse binary adjacency matrix of the network. Non-zero diagonal entries will be mapped to zero as well as the nonpositive entries.

Alternatively, one can generate a synthetic complex network using either the Barabási–Albert, Watts-Strogatz or binomial Erdős–Rényi model, with the possibility to precisely adjust the parameters.

![generation-and-upload](/frontend/public/imgs/random-generation-popup.png)

---

### Visualization and interaction

Topological network analysis is achievable with a dedicated dashboard:

![network visualization](/frontend/public/imgs/network-visualization.png)

Different interactions are supported, i.e. node dragging and degree displaying. The controls on the right support zooming, *fullscreen* mode and vertex search.

---

### Centrality computation

Different centrality measures are supported along with a wide range of options and parameters.

![computation form](/frontend/public/imgs/computation-form.png)

---

### Results diagnostics and exportation

Complete analytics are shown ranging from computation time to algorithm-specific outcomes. The prompted computation parameters are reported for a rapid evaluation of the performed experiment.

![results and exportation](/frontend/public/imgs/results-and-exportation.png)

Exporting the results can be done in three different ways:

* **PDF** format: a complete document which reports computation results and parameters alongside with calculation diagnostics.
* **CSV** format: *tabular-like* file where each row reports a K-node with its  corresponding score, with descending order.
* **JSON** format: a *key-value* representation of the results, particularly useful when using data analysis tools.

> [!TIP]
> Try not including the diagnostic images from the PDF file if the download is taking too long. This often happens if many iterations of the low rank approximation algorithm were needed.

Results diagnostics comprehend a *snapshot* of the adjacency matrix sparsity pattern, evaluated eigenvalues visualization and the *low rank* bounds evaluation overview.

![diagnostics](/frontend/public/imgs/diagnostics-evaluation.png)

> [!TIP]
> Try hovering over the plots to observe additional information.

## Library demos

Download `demos.zip` from the [latest GitHub Release](https://github.com/danilolecca/k-nodes-desktop/releases/latest) and extract it. From the extracted folder, create a virtual environment and install its dependencies:

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**Windows — PowerShell**

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

For running the demos and their descriptions, follow the `README.md` included
in the extracted ZIP.

## Tutorial and verification

The following smoke test checks that K-NODES can import a network and
compute a standard centrality index. It is not one of the timed experiments
in the paper. The numerical values below were independently checked from
`arctic.json` after representing the data as a simple, undirected graph.

1. Launch K-NODES using the web application or a desktop installation.
2. Import the supplied Graphology JSON file `arctic.json` using the network
   upload control.
3. Check that the resulting graph has **1,715 vertices and 6,228 distinct
   edges**. The JSON contains 6,676 edge records; 448 are repeated unordered
   vertex pairs and must not be counted twice in a simple graph. No
   self-loops occur. The graph has seven connected components.
4. Select **Degree centrality (normalized)** and request the five highest
   ranked vertices. For the usual normalization by `n - 1 = 1714`, the
   expected results on the simple graph are:

   | Vertex key | Label | Degree | Normalized degree |
   | --- | --- | ---: | ---: |
   | `53` | Changement Climatique | 212 | 0.123687 |
   | `79` | Climatic Change | 170 | 0.099183 |
   | `65` | Effet De Serre | 143 | 0.083431 |
   | `1` | New York | 142 | 0.082847 |
   | `50` | Rechauffement Climatique | 120 | 0.070012 |

   The unaccented text in the last label is for ASCII compatibility; the
   corresponding label in the JSON includes an accent. Vertex keys and
   numeric values, rather than label spelling, are the primary checks.
5. Export the result in CSV or JSON format
   and check the ranking and scores against the table above.

These values are a reference for the **simple undirected** graph. The
original JSON also contains stored node attributes, including a field
named `nansi-degree`; these attributes need not agree with degrees after
parallel edges have been merged.

## Reproducing the numerical experiments

This section corresponds to the Arctic comparison in the graphical user
interface section, the performance comparison with SoftNet in Section
"Numerical Experiments", and the usability study of the accompanying
manuscript. To reproduce a computation, keep the input network,
centrality definition, parameters, program versions, and vertex indexing
identical. Timings are machine-dependent and are intended for comparison,
not as exact pass/fail outputs.

### A. Arctic network: hybrid method versus Gauss quadrature

**Input.** Use the provided `arctic.json` file (Graphology JSON). The
undirected, unweighted simple graph has 1,715 vertices and 6,228 distinct
edges.

**Procedure.**

1. Open K-NODES and import `arctic.json`.
2. In the centrality-analysis form, select the index and numerical
   parameters used in the paper's Arctic comparison figure (Fig. 4.4 in the paper).
3. Run the **Hybrid** algorithm and record the ranked vertex keys and
   scores; export the results to CSV or JSON.
4. Without changing the input graph or centrality parameters, switch to
   **Gauss quadrature**, run the computation, and export the results.
5. Compare the rankings and displayed scores, accounting for numerical
   rounding and the selected stopping tolerances. The manuscript reports
   matching rankings and reported scores for these two runs.

| Setting | Value used in Arctic comparison |
| --- | --- |
| Centrality measure | Subgraph Centrality |
| Matrix function (exponential/resolvent) | Exponential |
| Number of highest-ranked vertices | 10 |
| Gauss quadrature tolerance | 1e-9 |
| Spectral/low-rank tolerance and stopping mode | 1e-9 |
| Maximum spectral subspace size / candidate count, if used | 1715 |
| Spectral shift and any remaining nondefault controls | true |

### B. Performance comparison with SoftNet

**Experimental environment used in the manuscript.** The timings were
obtained locally on a MacBook Pro with an Apple M1 processor and 8 GB
RAM. SoftNet was executed in MATLAB R2024b in double precision. The
K-NODES release/build and SoftNet revision must be recorded to permit
precise re-execution.

**Benchmark networks.**

| Network | Vertices | Edges | Source or generation details |
| --- | ---: | ---: | --- |
| `power` | 4,941 | 6,594 | Western United States power grid |
| `collaborations` | 40,421 | 175,692 | Scientific collaboration network |
| `random` | 81,724 | 326,896 | Watts-Strogatz, rewiring probability `0.5` |

**Settings common to all nine method/index combinations.**

- Request the **five highest-ranked vertices** (`m = 5`).
- Use the **matrix exponential**, with **spectral shifting enabled**.
- Use the **default stopping tolerances** of the tested release.
- For **communicability**, use **vertex 1** as the reference vertex.
  Verify that K-NODES and SoftNet refer to the same vertex despite any
  differences in internal indexing.
- Run every method/index/network combination **three times** with each
  application. Report the **median elapsed execution time** in seconds.
- Test three methods: **partial spectral factorization with strong
  convergence**, **hybrid**, and **Gauss quadrature**.
- Test three measures: **subgraph centrality** (`sgcen`),
  **communicability** (`comm`), and **starting convenience** (`stconv`).

**Procedure.** For each benchmark graph, import the same
preprocessed adjacency matrix into K-NODES and SoftNet. Apply the shared
settings above. Run each of the nine method/measure combinations three
times in each program, record individual execution times, and calculate
the median. Compare with Table "Median execution times" in the paper.
Do not include graph creation, UI interaction, or file loading in the
timed interval unless that was also included in the original tests;

The following table reproduces the **reported medians** from the paper;
each entry is `K-NODES / SoftNet` in seconds. These are reference
measurements on the stated machine, not platform-independent numerical
outputs.

| Method | Measure | Power | Collaborations | Random |
| --- | --- | ---: | ---: | ---: |
| Strong convergence | `sgcen` | 0.276 / 12.32 | 1.972 / 6.388 | 6.508 / 1541 |
| Strong convergence | `comm` | 0.277 / 20.52 | 2.043 / 6.942 | 6.038 / 1513 |
| Strong convergence | `stconv` | 0.315 / 14.67 | 2.121 / 7.223 | 6.018 / 1509 |
| Hybrid | `sgcen` | 0.338 / 0.463 | 2.507 / 7.084 | 6.841 / 113.1 |
| Hybrid | `comm` | 0.358 / 0.149 | 2.437 / 7.464 | 8.312 / 85.52 |
| Hybrid | `stconv` | 0.342 / 0.383 | 2.676 / 7.129 | 7.373 / 82.41 |
| Gauss | `sgcen` | 4.019 / 2.493 | 842.3 / 467.5 | 2406 / 729.1 |
| Gauss | `comm` | 8.798 / 3.815 | 1254 / 773.9 | 3952 / 1241 |
| Gauss | `stconv` | 9.079 / 4.111 | 1535 / 691.1 | 4445 / 988.3 |
