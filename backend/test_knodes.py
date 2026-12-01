import importlib
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy.io import loadmat
from scipy.linalg import expm
from scipy.sparse import csc_matrix

from knodes import centralities_nx, gauss, hybrid, lowrank, spectral_deflation


def load_karate_adjacency() -> csc_matrix:
    graph_path = Path(__file__).parent / "graphs" / "adjacency_karate.mat"
    mat_data = loadmat(graph_path)
    adjacency = next(value for key, value in mat_data.items() if not key.startswith("__"))
    return csc_matrix(adjacency)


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
    lowrank_nodes, lowrank_scores, _, _ = lowrank.sgcenlr(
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
