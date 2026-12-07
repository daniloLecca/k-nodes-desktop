import json
from typing import BinaryIO, Literal
from xml.etree.ElementTree import parse

import numpy as np
from networkx import Graph, read_gexf, to_scipy_sparse_array
from scipy.io import loadmat
from scipy.sparse import csc_matrix


def extract_complex_network_from_files(
    contents: BinaryIO,
    format: Literal[".mat", ".gexf", ".json"],
) -> csc_matrix:
    """Read a supported graph file and return its undirected binary adjacency matrix.

    Args:
        contents: An open binary file containing the graph data.
        format: The file format, specified as ``".mat"``, ``".gexf"``, or
            ``".json"``.

    Returns:
        A SciPy CSC adjacency matrix. MATLAB files must contain exactly one
        non-metadata variable. JSON files must use the Graphology structure
        with ``nodes`` (each having a ``key``) and ``edges`` (each having
        ``source`` and ``target``). GEXF files are parsed as XML. In all
        formats, edges are treated as undirected and unweighted; JSON node
        order determines matrix row and column order.

    Raises:
        ValueError: If a MATLAB file has multiple data variables, a GEXF
            cannot be parsed or is empty, or the resulting matrix is invalid.
        KeyError: If the JSON graph is missing required Graphology fields.
    """
    if format == ".mat":
        mat_data = loadmat(contents)
        mat_data = {key: value for key, value in mat_data.items() if not key.startswith("__")}

        if len(mat_data) != 1:
            raise ValueError("the file must contain exactly one variable. ")

        _, network = next(iter(mat_data.items()))
        network = csc_matrix(network)
        network = csc_matrix((network + network.T > 0).astype(int))

        if network.shape[0] != network.shape[1] or (network != network.T).nnz != 0:
            raise ValueError("the adjacency matrix must represent an undirected graph")

        return network

    if format == ".json":
        graph_data = json.load(contents)
        node_keys = [node["key"] for node in graph_data["nodes"]]
        key_to_index = {key: index for index, key in enumerate(node_keys)}
        edge_indices = [
            (
                int(float(key_to_index[edge["source"]])),
                int(float(key_to_index[edge["target"]])),
            )
            for edge in graph_data["edges"]
        ]

        if edge_indices:
            rows, cols = zip(*edge_indices)
            network = csc_matrix(
                (np.ones(len(edge_indices), dtype=int), (rows, cols)),
                shape=(len(node_keys), len(node_keys)),
            )
        else:
            network = csc_matrix((len(node_keys), len(node_keys)), dtype=int)
        network = csc_matrix((network + network.T > 0).astype(int))

        if network.shape[0] != network.shape[1] or (network != network.T).nnz != 0:
            raise ValueError("the adjacency matrix must represent an undirected graph")

        return network

    try:
        graph = read_gexf(contents)
    except Exception as read_error:
        try:
            if hasattr(contents, "seek"):
                contents.seek(0)

            root = parse(contents).getroot()
            graph = Graph()

            for element in root.iter():
                tag = element.tag.split("}", 1)[-1]
                if tag == "node":
                    node_id = element.get("id")
                    if node_id is not None:
                        graph.add_node(node_id)
                elif tag == "edge":
                    source = element.get("source")
                    target = element.get("target")
                    if source is not None and target is not None:
                        graph.add_edge(source, target)
        except Exception as parse_error:
            raise ValueError(
                f"unable to read the gexf file. networkx parser error: {read_error}. "
                f"xml fallback parser error: {parse_error}"
            ) from parse_error

    if graph.number_of_nodes() == 0 and graph.number_of_edges() == 0:
        raise ValueError(
            "the uploaded gexf graph is empty or could not be parsed: Graph has no nodes or edges"
        )

    adjacency = to_scipy_sparse_array(Graph(graph), weight=None, format="csc")
    if adjacency.shape[0] != adjacency.shape[1]:
        raise ValueError("the adjacency matrix must be a square matrix")

    network = csc_matrix((adjacency + adjacency.T > 0).astype(int))

    if network.shape[0] != network.shape[1] or (network != network.T).nnz != 0:
        raise ValueError("the adjacency matrix must represent an undirected graph")

    return network


extract_complex_network_from_file = extract_complex_network_from_files
