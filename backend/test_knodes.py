import importlib
from functools import lru_cache
from io import BytesIO
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
import scipy
from scipy.io import loadmat, savemat
from scipy.linalg import expm
from scipy.sparse import csc_matrix, issparse
from scipy.sparse.csgraph import connected_components

from knodes import centralities_nx, gauss, hybrid, io, lowrank, spectral_deflation


MAT_FILES = [
    "adjacency_22july06.mat",
    "adjacency_cond-mat-2005.mat",
    "adjacency_facebook.mat",
    "adjacency_karate.mat",
    "adjacency_power.mat",
    "adjacency_yeast.mat",
]


def load_karate_adjacency() -> csc_matrix:
    graph_path = Path(__file__).parent / "graphs" / "adjacency_karate.mat"
    mat_data = loadmat(graph_path)
    adjacency = next(value for key, value in mat_data.items() if not key.startswith("__"))
    return csc_matrix(adjacency)


def load_adjacency(file_name: str) -> csc_matrix:
    graph_path = Path(__file__).parent / "graphs" / file_name
    mat_data = scipy.io.loadmat(graph_path)
    adjacency = next(value for key, value in mat_data.items() if not key.startswith("__"))
    return adjacency.tocsc()


def test_all_mat_graphs_contain_sparse_adjacency_matrices():
    for file_name in MAT_FILES:
        assert issparse(load_adjacency(file_name))


def test_extract_complex_network_from_files_reads_mat_json_and_gexf():
    mat_file = BytesIO()
    savemat(mat_file, {"adjacency": np.array([[0, 2], [0, 0]])})
    mat_file.seek(0)
    mat_network = io.extract_complex_network_from_files(mat_file, ".mat")
    np.testing.assert_array_equal(mat_network.toarray(), [[0, 1], [1, 0]])

    json_file = BytesIO(
        b'{"nodes":[{"key":"a"},{"key":"c"}],'
        b'"edges":[{"source":"a","target":"c"}]}'
    )
    json_network = io.extract_complex_network_from_files(json_file, ".json")
    np.testing.assert_array_equal(json_network.toarray(), [[0, 1], [1, 0]])

    gexf_file = BytesIO(
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b'<gexf xmlns="http://www.gexf.net/1.2draft"><graph>'
        b'<nodes><node id="a"/><node id="b"/></nodes>'
        b'<edges><edge id="0" source="a" target="b"/></edges>'
        b'</graph></gexf>'
    )
    gexf_network = io.extract_complex_network_from_files(gexf_file, ".gexf")
    np.testing.assert_array_equal(gexf_network.toarray(), [[0, 1], [1, 0]])


K = 5
SMALL_NETS = ["adjacency_karate.mat", "adjacency_yeast.mat"]
MEASURES = ["sgcen", "comm", "stconv"]
FUNCS = ["exp", "res"]
LOWRANK = {"sgcen": lowrank.sgcenlr, "comm": lowrank.commlr, "stconv": lowrank.stconvlr}
GAUSS = {"sgcen": gauss.sgcengauss, "comm": gauss.commgauss, "stconv": gauss.stconvgauss}
HYBRID = {"sgcen": hybrid.sgcenhyb, "comm": hybrid.commhyb, "stconv": hybrid.stconvhyb}


def simple_graph(file_name: str) -> csc_matrix:
    adjacency = load_adjacency(file_name).astype(float)
    adjacency.setdiag(0)
    adjacency.eliminate_zeros()
    adjacency.data[:] = 1.0
    return adjacency.tocsc()


@lru_cache(maxsize=None)
def dense_reference(file_name: str, fun: str):
    adjacency = simple_graph(file_name)
    dense_adjacency = adjacency.toarray()
    largest_eigenvalue = np.linalg.eigvalsh(dense_adjacency)[-1]
    alpha = 0.85 / largest_eigenvalue
    matrix_function = (
        expm(dense_adjacency)
        if fun == "exp"
        else np.linalg.inv(np.eye(adjacency.shape[0]) - alpha * dense_adjacency)
    )
    target = int(np.argmax(np.asarray(adjacency.sum(axis=0)).ravel()))
    _, labels = connected_components(adjacency, directed=False)
    exact_scores = {
        "sgcen": np.diag(matrix_function).copy(),
        "stconv": matrix_function.sum(axis=1),
        "comm": np.where(labels == labels[target], matrix_function[target], -np.inf),
    }
    exact_scores["comm"][target] = -np.inf
    return adjacency, alpha, target, exact_scores


def call_algorithm(function, measure, adjacency, target, fun, k, options):
    args = (adjacency, target) if measure == "comm" else (adjacency,)
    return function(*args, fun, k, options)


def top_scores(scores, k):
    return np.sort(scores)[::-1][:k]


@pytest.mark.parametrize("file_name", SMALL_NETS)
@pytest.mark.parametrize("fun", FUNCS)
@pytest.mark.parametrize("measure", MEASURES)
@pytest.mark.parametrize("tol", [1e-1, 1e-3])
def test_lowrank_candidates_contain_true_top_k(file_name, fun, measure, tol):
    adjacency, alpha, target, exact = dense_reference(file_name, fun)
    nodes, _, _, _, status = call_algorithm(
        LOWRANK[measure],
        measure,
        adjacency,
        target,
        fun,
        K,
        {"alpha": alpha, "lr_approximation_tol": tol},
    )

    assert status in ("strong convergence", "weak convergence", "no convergence")
    assert len(nodes) >= K
    np.testing.assert_allclose(
        top_scores(exact[measure][nodes], K),
        top_scores(exact[measure], K),
        rtol=1e-8,
    )
    if status == "strong convergence":
        assert len(nodes) == K


@pytest.mark.parametrize("file_name", SMALL_NETS)
@pytest.mark.parametrize("fun", FUNCS)
@pytest.mark.parametrize("measure", MEASURES)
@pytest.mark.parametrize("method", ["gauss", "hybrid"])
def test_gauss_and_hybrid_top_k_scores_match_dense_reference(file_name, fun, measure, method):
    adjacency, alpha, target, exact = dense_reference(file_name, fun)
    function = GAUSS[measure] if method == "gauss" else HYBRID[measure]
    nodes, scores = call_algorithm(
        function,
        measure,
        adjacency,
        target,
        fun,
        K,
        {"alpha": alpha, "gauss_tol": 1e-8},
    )[:2]

    assert len(nodes) == K
    np.testing.assert_allclose(exact[measure][nodes], top_scores(exact[measure], K), rtol=1e-6)
    np.testing.assert_allclose(scores, exact[measure][nodes], rtol=1e-6)


@pytest.mark.parametrize("measure", MEASURES)
def test_hybrid_full_vectors_are_aligned_with_vertex_indices(measure):
    adjacency, _, target, exact = dense_reference("adjacency_yeast.mat", "exp")
    result = call_algorithm(
        HYBRID[measure],
        measure,
        adjacency,
        target,
        "exp",
        K,
        {"gauss_tol": 1e-10, "gauss_max_iterations": adjacency.shape[0], "lr_approximation_tol": 1e-1},
    )
    all_scores, candidates = np.asarray(result[4]), np.asarray(result[5])

    assert all_scores.shape == (adjacency.shape[0],)
    np.testing.assert_allclose(
        all_scores[candidates], exact[measure][candidates], rtol=1e-6, atol=3e-8
    )


def test_hybrid_defaults_lr_nnodes_to_requested_count():
    adjacency, _, _, exact = dense_reference("adjacency_karate.mat", "exp")
    nodes = hybrid.sgcenhyb(adjacency, "exp", 3)[0]
    np.testing.assert_allclose(exact["sgcen"][nodes], top_scores(exact["sgcen"], 3), rtol=1e-3)


@pytest.mark.parametrize("measure", ["sgcen", "stconv"])
def test_lowrank_caps_requested_nodes_at_network_size(measure):
    adjacency, _, _, _ = dense_reference("adjacency_karate.mat", "exp")
    nodes = call_algorithm(
        LOWRANK[measure], measure, adjacency, None, "exp", 100, {}
    )[0]
    assert sorted(nodes.tolist()) == list(range(adjacency.shape[0]))


def test_lowrank_communicability_candidates_stay_in_target_component():
    adjacency = simple_graph("adjacency_yeast.mat")
    _, labels = connected_components(adjacency, directed=False)
    sizes = np.bincount(labels)
    component = int(np.flatnonzero((sizes >= 3) & (sizes <= 10))[0])
    target = int(np.flatnonzero(labels == component)[0])
    candidates = lowrank.commlr(adjacency, target, "exp", 2, {})[0]
    assert set(candidates.tolist()) <= set(np.flatnonzero(labels == component).tolist())


def test_power_grid_hybrid_reference_values():
    adjacency = simple_graph("adjacency_power.mat")
    nodes, scores = hybrid.sgcenhyb(adjacency, "exp", 1)[:2]
    assert nodes[0] == 4345
    assert scores[0] == pytest.approx(186.683597, rel=1e-3)

    nodes, scores = hybrid.stconvhyb(adjacency, "exp", 1)[:2]
    assert nodes[0] == 4345
    assert scores[0] == pytest.approx(3392.603231, rel=1e-3)


@pytest.mark.parametrize("method", ["lowrank", "gauss", "hybrid"])
@pytest.mark.parametrize("fun", FUNCS)
def test_communicability_excludes_target(method, fun):
    adjacency, alpha, target, _ = dense_reference("adjacency_karate.mat", fun)
    function = {
        "lowrank": lowrank.commlr,
        "gauss": gauss.commgauss,
        "hybrid": hybrid.commhyb,
    }[method]
    nodes = np.asarray(
        call_algorithm(function, "comm", adjacency, target, fun, 10, {"alpha": alpha})[0]
    )
    assert target not in nodes.tolist()


def test_communicability_over_request_returns_component_without_target():
    adjacency, _, target, _ = dense_reference("adjacency_karate.mat", "exp")
    node_count = adjacency.shape[0]
    for function in (lowrank.commlr, gauss.commgauss, hybrid.commhyb):
        nodes = np.asarray(
            call_algorithm(function, "comm", adjacency, target, "exp", node_count + 5, {})[0]
        )
        assert sorted(nodes.tolist()) == sorted(set(range(node_count)) - {target})


def test_approximate_subgraph_centralities_match_exact_karate_top_k():
    adjacency = load_karate_adjacency()
    node_count = adjacency.shape[0]
    top_k = 3
    exact_scores = np.diag(expm(adjacency.toarray()))
    exact_top_nodes = np.argsort(exact_scores)[::-1][:top_k]
    largest_eigenvalue = float(np.linalg.eigvalsh(adjacency.toarray())[-1])

    gauss_options = {
        "gauss_tol": 1e-10,
        "gauss_max_iterations": node_count,
        "gauss_largest_eigenvalue": largest_eigenvalue,
    }
    gauss_nodes, gauss_scores, _, gauss_iterations, all_gauss_scores = gauss.sgcengauss(
        adjacency, "exp", top_k, opts=gauss_options
    )
    assert gauss_nodes.shape == gauss_scores.shape == (top_k,)
    assert gauss_iterations.shape == all_gauss_scores.shape == (node_count,)
    assert np.isfinite(gauss_scores).all() and np.isfinite(all_gauss_scores).all()
    np.testing.assert_array_equal(gauss_nodes, exact_top_nodes)

    lowrank_options = {
        "lr_max_iterations": node_count,
        "lr_max_eigenvectors": node_count,
        "lr_approximation_tol": 1e-10,
        "lr_weak_convergence_tol": 0.0,
        "lr_min_additional_nodes": 0,
        "lr_max_additional_nodes": 0,
        "lr_primme_batch_size": 5,
        "lr_primme_tol": 1e-10,
        "lr_primme_max_iterations": 5000,
    }
    lowrank_nodes, lowrank_scores, _, _, _ = lowrank.sgcenlr(
        adjacency, "exp", top_k, opts=lowrank_options
    )
    assert lowrank_nodes.size >= top_k
    assert lowrank_scores.size == lowrank_nodes.size
    assert np.isfinite(lowrank_scores).all()
    np.testing.assert_array_equal(lowrank_nodes[:top_k], exact_top_nodes)

    hybrid_options = {
        **gauss_options,
        **lowrank_options,
        "lr_nnodes": node_count,
    }
    hybrid_nodes, hybrid_scores, _, _, _, _, _, _, _, _ = hybrid.sgcenhyb(
        adjacency, "exp", top_k, opts=hybrid_options
    )
    assert hybrid_nodes.shape == hybrid_scores.shape == (top_k,)
    assert np.isfinite(hybrid_scores).all()
    np.testing.assert_array_equal(hybrid_nodes, exact_top_nodes)


def test_verbose_progress_is_enabled_for_all_matrix_function_algorithms(monkeypatch):
    adjacency = csc_matrix([[0, 1], [1, 0]])
    options = {
        "gauss_largest_eigenvalue": 1.0,
        "gauss_max_iterations": 4,
        "gauss_tol": 1e-8,
        "lr_max_iterations": 2,
        "lr_max_eigenvectors": 2,
        "lr_approximation_tol": 1e6,
        "lr_weak_convergence_tol": 0.0,
        "lr_min_additional_nodes": 0,
        "lr_max_additional_nodes": 0,
        "lr_primme_batch_size": 1,
        "lr_primme_tol": 1e-8,
        "lr_primme_max_iterations": 5000,
        "lr_nnodes": 2,
        "lr_return_S": False,
    }
    progress_calls = []

    def iterable_progress(iterable, **kwargs):
        progress_calls.append(kwargs)
        return iterable

    class ManualProgress:
        def update(self, amount):
            pass

        def close(self):
            pass

    def manual_progress(**kwargs):
        progress_calls.append(kwargs)
        return ManualProgress()

    monkeypatch.setattr(gauss, "tqdm", iterable_progress)
    monkeypatch.setattr(lowrank, "tqdm", manual_progress)
    monkeypatch.setattr(hybrid, "tqdm", iterable_progress)

    algorithms = (
        (gauss.sgcengauss, (adjacency,)),
        (gauss.commgauss, (adjacency, 0)),
        (gauss.stconvgauss, (adjacency,)),
        (lowrank.sgcenlr, (adjacency,)),
        (lowrank.commlr, (adjacency, 0)),
        (lowrank.stconvlr, (adjacency,)),
        (hybrid.sgcenhyb, (adjacency,)),
        (hybrid.commhyb, (adjacency, 0)),
        (hybrid.stconvhyb, (adjacency,)),
    )
    for algorithm, args in algorithms:
        algorithm(*args, opts=options, verbose=True)

    assert len(progress_calls) == 12
    assert all(call["disable"] is False for call in progress_calls)

    progress_calls.clear()
    gauss.sgcengauss(adjacency, opts=options)
    assert len(progress_calls) == 1
    assert progress_calls[0]["disable"] is True


def test_networkx_centrality_returns_finite_karate_top_k():
    adjacency = load_karate_adjacency()
    node_count = adjacency.shape[0]
    top_k = 3
    nodes, scores = centralities_nx.compute_degree_centrality(adjacency, top_k)

    assert nodes.shape == scores.shape == (top_k,)
    assert np.all((nodes >= 0) & (nodes < node_count))
    assert np.isfinite(scores).all()
    np.testing.assert_array_equal(nodes, np.argsort(np.asarray(adjacency.sum(axis=0)).ravel())[::-1][:top_k])


def test_spectral_deflation_uses_arpack_without_primme():
    adjacency = load_karate_adjacency()

    with patch.dict(sys.modules, {"primme": None}):
        importlib.reload(spectral_deflation)
        assert spectral_deflation._USE_PRIMME is False
        eigenvalues, eigenvectors = spectral_deflation.eigsh_batch(
            adjacency, k=3, which="LA", tol=1e-10
        )
        residuals = adjacency @ eigenvectors - eigenvectors * eigenvalues[np.newaxis, :]
        assert eigenvalues.shape == (3,)
        assert eigenvectors.shape == (adjacency.shape[0], 3)
        assert np.isfinite(eigenvalues).all() and np.isfinite(eigenvectors).all()
        assert np.linalg.norm(residuals, axis=0).max() < 1e-8

    importlib.reload(spectral_deflation)
