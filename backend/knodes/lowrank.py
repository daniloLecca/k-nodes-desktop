import numpy as np
from scipy.sparse import csc_matrix
from scipy.sparse.csgraph import connected_components
from typing import Optional, Dict, Any, Literal, Tuple
import warnings
from tqdm import tqdm
from .spectral_deflation import eigsh_batch as _eigsh_batch, SOLVER_ERRORS

ConvergenceStatus = Literal["strong convergence", "weak convergence", "no convergence"]


def _convergence_status(
    candidates: np.ndarray, nnodes: int, stopped_by_tolerance: bool
) -> ConvergenceStatus:
    if len(candidates) <= nnodes:
        return "strong convergence"
    if stopped_by_tolerance:
        return "weak convergence"
    return "no convergence"


def sgcenlr(A: csc_matrix, 
            fun_name: Literal["exp", "res"] = "exp", 
            nnodes: int = 1, 
            opts: Optional[Dict[str, Any]] = None,
            verbose: bool = False) -> Tuple[np.ndarray, np.ndarray, int, list, ConvergenceStatus]:
    """
    Identifies the top K-nodes of a complex network based on subgraph centrality via low-rank approximation.
    Computes eigenpairs incrementally in batches using PRIMME (IRBLEIGS equivalent), maintaining lower and upper bounds
    for each candidate node. At each iteration, nodes whose upper bound falls below the k-th highest lower bound are pruned.

    Parameters:
    ----------
    A : csc_matrix
        Adjacency matrix of the network (column sparse, symmetric, and unweighted).
    fun_name : Literal["exp", "res"]
        Matrix function: 'exp' for exponential subgraph centrality [exp(A)]_{ii},
        'res' for resolvent subgraph centrality [(I - alpha*A)^(-1)]_{ii}. Defaults to 'exp'.
    nnodes : int
        Number of top K-nodes to identify (k).
    opts : dict, optional
        Dictionary of algorithm and PRIMME solver parameters:
        - 'lr_max_iterations' (int): Maximum iterations for the outer low-rank loop (default: 300).
        - 'lr_max_eigenvectors' (int): Maximum number of eigenvectors allowed in memory (default: 200).
        - 'lr_approximation_tol' (float): Tolerance for the low-rank stopping condition (default: 1e-1).
        - 'lr_shift' (bool): Whether to apply spectral shift mu = lambda_max for the exponential function (default: True).
        - 'alpha' (float): Resolvent attenuation factor (must be in (0, 1/lambda_max); default: 0.0).
        - 'lr_primme_batch_size' (int): Number of eigenpairs computed per PRIMME batch (default: 20).
        - 'lr_primme_tol' (float): Residual tolerance for PRIMME eigensolver (default: 1e-6).
        - 'lr_primme_max_iterations' (int): Maximum iterations for PRIMME solver (default: 1000).
        - 'lr_return_S' (bool): Whether to record and return candidate bounds history (default: True).
    verbose : bool
        Show a progress bar and elapsed time (default: False).

    Returns:
    -------
    k_nodes : np.ndarray
        Indices of all remaining candidates, ordered by descending score. The true top-nnodes vertices
        are included; under strong convergence, exactly nnodes candidates remain.
    ksgc : np.ndarray
        Array of approximated subgraph centrality scores corresponding to k_nodes.
    realN : int
        Total number of eigenpairs computed and used during the approximation.
    S_history : list
        History of candidate bounds recorded at each iteration. Each element is a tuple:
        (candidate_nodes, candidate_lower_bounds, candidate_upper_bounds, eigenvalue_used).
    status : str
        'strong convergence', 'weak convergence', or 'no convergence'.
    """
    if opts is None:
        opts = {}
        
    # unpack default options
    lr_max_iterations = opts.get('lr_max_iterations', 300) # max number of iterations
    lr_max_eigenvectors = opts.get('lr_max_eigenvectors', 200) # max size of eigenvectors database
    lr_approximation_tol = opts.get('lr_approximation_tol', 1e-1) # tolerance for exit condition (lower bound stagnation)
    lr_shift = opts.get('lr_shift', True) # spectrum shift, default: True
    alpha = opts.get('alpha', 0.0) # alpha for resolvent
    
    # PRIMME options
    k = opts.get('lr_primme_batch_size', 20) # batch size
    tol = opts.get('lr_primme_tol', 1e-6) # tolerance for PRIMME
    lr_primme_max_iterations = opts.get('lr_primme_max_iterations', 1000) # max number of iterations for PRIMME
    lr_return_S = opts.get('lr_return_S', True) # return the history of candidate nodes, default: True

    restype = 1  # restart type -> 1 = new eigenbatch, 2 = eigenvectors close to the smallest eigenvalue
    n = A.shape[0] # number of nodes of the network
    if nnodes < 1:
        raise ValueError(f"nnodes must be positive, got {nnodes}")
    nnodes = min(nnodes, n)
    
    # compute the first batch (default batch_size = k = 20)
    evals, evecs = _eigsh_batch(A, k=min(k, n), which='LA', tol=tol, maxiter=lr_primme_max_iterations)
    
    # descending ordering
    idx = np.argsort(evals)[::-1]
    lam = evals[idx]
    V = evecs[:, idx]
    
    musave = lam[0] # largest eigenvalue
    
    # definition of 'exp' or 'res', therefore f(A) = exp(A - mu) or (I - mu*x)^-1
    if fun_name == 'exp':
        mu = musave if lr_shift else 0.0
        def fun(x, mu_val): return np.exp(x - mu_val)
    elif fun_name == 'res':
        mu = alpha
        if not (0 < alpha < 1 / musave):
            raise ValueError(f"alpha must be in (0, {1/musave:.6f}), got {alpha}")
        def fun(x, mu_val): return 1.0 / (1.0 - mu_val * x)
    else:
        raise ValueError(f"unbound function {fun_name}, choose between 'exp' or 'res'")

    F = np.zeros(n) # initialize lower bound of the subgraph centrality of the nodes
    vsum = np.zeros(n) # sum of all eigenvectors
    S_history = [] # history of candidate nodes
    
    N = 0 # number of eigenpairs used in the current batch
    realN = 0 # total number of iterations of the while-loop 
    flag = True # exit condition (checks if the VIP nodes are determined or the lower bounds stagnate)
    VA = None # contains all the computed eigenvectors
    
    progress = tqdm(total=min(lr_max_iterations, n), desc="Low-rank subgraph centrality", disable=not verbose)
    while flag and (realN < min(lr_max_iterations, n)):
        # if all the eigenpairs of the current batch are used then a restart is needed
        if N >= len(lam):
            
            if restype == 1:
                # --- CASE 1: save the previous eigenvectors and compute new ones (new batch) ---
                if VA is None:
                    VA = V
                else:
                    VA = np.hstack((VA, V)) # the last batch is added
                
                if VA.shape[1] >= n:
                    break # max number of iterations is reached
                
                # compute new eigenbatch orthogonal to the previous one 
                k_new = min(k, n - VA.shape[1]) # minimum between standard dimension of eigenbatch (k in options)
                # and remaining space in memory (eigenvectors database)
                try:
                    evals, evecs = _eigsh_batch(A, k=k_new, which='LA', lock=VA, tol=tol, maxiter=lr_primme_max_iterations) # new batch
                
                except ValueError as e: 
                    warnings.warn(str(e))
                    break
                except SOLVER_ERRORS as e:
                    warnings.warn(f"PRIMME couldn't converge in case 1, switching to case 2: {e}")
                    break
                
                # descending ordering
                idx = np.argsort(evals)[::-1]
                lam = evals[idx]
                V = evecs[:, idx]
                
                N = 0 # reset of the count of eigenvectors used in the current eigenbatch
                
                # if VA is too large -> switch to the second type of restart for future restarts
                if VA.shape[1] >= lr_max_eigenvectors:
                    restype = 2

            elif restype == 2:
                # --- CASE 2: Shift and Invert near sigma ---
                # shift and invert of PRIMME computes the eigenvalues and eigenvectors near sigma
            
                sigma = lam[-1] # sigma is the smallest eigenvalue computed until now
                
                try:
                    evals, evecs = _eigsh_batch(A, k=k, sigma=sigma, which='LM', tol=tol, maxiter=lr_primme_max_iterations)
                except SOLVER_ERRORS as e:
                    warnings.warn(f"PRIMME couldn't converge to restart (case 2): {e}")
                    break
                
                # descending ordering
                idx = np.argsort(evals)[::-1]
                lam = evals[idx]
                V = evecs[:, idx]
                
                # index of the smallest eigenvalue we had, this avoids to count multiple times the same eigenvalue
                ill = np.argmin(np.abs(lam - sigma))
                
                # continue from the point where there is no overlap
                N = ill + 1
                
            else:
                raise ValueError("Wrong restart type")

        if N >= len(lam):
            warnings.warn("No new eigenpairs available after restart; stopping iteration.")
            break
            
        f_lam = fun(lam[N], mu) # f(\lambda_i - mu) 
        v_sq = V[:, N] ** 2 # eigenvector squared (to compute f(\lambda) - v_{i}^2)
        vsum += v_sq # update sum of all eigenvectors
        F += f_lam * v_sq # subgraph centrality of current node
        
        L = F.copy() # make a copy of the subraph centralities
        U = L + f_lam * np.maximum(0.0, 1.0 - vsum) # estimate of the upper bound with protection against small orthogonalization loss (in case deflation is applied)
        
        # descending order of the lower bounds 
        indx = np.argsort(L)[::-1]
        Ls = L[indx]
        
        # m-th largest lower bound
        Lmax = Ls[nnodes - 1] 
        
        # determine the nodes in which the upper bound is larger than the m-th largest lower bound
        lis = np.where(U >= Lmax)[0]
        
        if lr_return_S:
            S_history.append((lis, L[lis], U[lis], lam[N]))
            
        # exit condition check 
        flag = (len(lis) > nnodes) and ((f_lam / n) > (lr_approximation_tol * Lmax))
        N += 1
        realN += 1
        progress.update(1)
    progress.close()

    status = _convergence_status(lis, nnodes, stopped_by_tolerance=not flag)
    if status == "no convergence":
        warnings.warn("too few eigenpairs to separate the K-nodes; all remaining candidates are returned.")

    k_nodes = lis[np.argsort(L[lis])[::-1]]
    ksgc = L[k_nodes]

    # shift back 
    if fun_name == 'exp' and np.isfinite(np.exp(mu)):
        ksgc = np.exp(mu) * ksgc

    return k_nodes, ksgc, realN, S_history, status



def commlr(A: csc_matrix, 
            i: int,
            fun_name: Literal["exp", "res"] = "exp", 
            nnodes: int = 1, 
            opts: Optional[Dict[str, Any]] = None,
            verbose: bool = False) -> Tuple[np.ndarray, np.ndarray, int, list, ConvergenceStatus]:
    """
    Identifies candidate nodes most communicable with target node i via low-rank approximation.
    The target node is excluded from the ranking.
    Extracts the connected component containing node i, computes eigenpairs incrementally using PRIMME,
    maintains Cauchy-Schwarz based lower and upper bounds for communicability F(j) = [f(A)]_{ij}, prunes non-candidate
    nodes, and maps the resulting indices back to the original network.

    Parameters:
    ----------
    A : csc_matrix
        Adjacency matrix of the network (column sparse, symmetric, and unweighted).
    i : int
        Index of the target node (0-based) to which communicability is evaluated.
    fun_name : Literal["exp", "res"]
        Matrix function: 'exp' for exponential communicability [exp(A)]_{ij},
        'res' for resolvent communicability [(I - alpha*A)^(-1)]_{ij}. Defaults to 'exp'.
    nnodes : int
        Number of top K-nodes to identify with highest communicability to node i.
    opts : dict, optional
        Dictionary of algorithm and PRIMME solver parameters:
        - 'lr_max_iterations' (int): Maximum iterations for the outer low-rank loop (default: 300).
        - 'lr_max_eigenvectors' (int): Maximum number of eigenvectors allowed in memory (default: 200).
        - 'lr_approximation_tol' (float): Tolerance for the low-rank stopping condition (default: 0.0).
        - 'lr_shift' (bool): Whether to apply spectral shift mu = lambda_max for the exponential function (default: True).
        - 'alpha' (float): Resolvent attenuation factor (must be in (0, 1/lambda_max); default: 0.0).
        - 'lr_primme_batch_size' (int): Number of eigenpairs computed per PRIMME batch (default: 20).
        - 'lr_primme_tol' (float): Residual tolerance for PRIMME eigensolver (default: 1e-6).
        - 'lr_primme_max_iterations' (int): Maximum iterations for PRIMME solver (default: 1000).
        - 'lr_return_S' (bool): Whether to record and return candidate bounds history (default: True).
    verbose : bool
        Show a progress bar and elapsed time (default: False).

    Returns:
    -------
    k_nodes : np.ndarray
        Indices of all remaining candidates in the ORIGINAL network, ordered by descending communicability.
    kcomm : np.ndarray
        Array of approximated communicability scores corresponding to k_nodes.
    realN : int
        Total number of eigenpairs computed and used during the approximation.
    S_history : list
        History of candidate bounds recorded at each iteration. Each element is a tuple:
        (candidate_nodes_original, candidate_lower_bounds, candidate_upper_bounds, eigenvalue_used).
    status : str
        'strong convergence', 'weak convergence', or 'no convergence'.
    """

    if i < 0 or i >= A.shape[0]:
        raise ValueError(f"node {i} not found, must be in the range [0, {A.shape[0]})") 
    
    if np.sum(A[:, i]) == 0:
        raise ValueError(f"node {i + 1} is not connected to any other node (degree 0).")

    # extracting connected component
    n_components, labels = connected_components(csgraph=A, directed=False, return_labels=True)
    target_label = labels[i]
    component_mask = (labels == target_label)
    original_indices = np.where(component_mask)[0]
    
    A_sub = A[component_mask, :][:, component_mask]
    local_i = np.where(original_indices == i)[0][0]
    n_sub = A_sub.shape[0]
    if nnodes < 1:
        raise ValueError(f"nnodes must be positive, got {nnodes}")
    nnodes = min(nnodes, n_sub - 1)
    
    if n_sub == 1:
        return np.array([], dtype=int), np.array([]), 0, [], "strong convergence"

    if opts is None:
        opts = {}
        
    # unpack default options
    lr_max_iterations = opts.get('lr_max_iterations', 300) 
    lr_max_eigenvectors = opts.get('lr_max_eigenvectors', 200) 
    lr_approximation_tol = opts.get('lr_approximation_tol', 0.0) 
    lr_shift = opts.get('lr_shift', True) 
    alpha = opts.get('alpha', 0.0) 
    
    # PRIMME options
    k = opts.get('lr_primme_batch_size', 20) 
    tol = opts.get('lr_primme_tol', 1e-6) 
    lr_primme_max_iterations = opts.get('lr_primme_max_iterations', 1000) 
    lr_return_S = opts.get('lr_return_S', True) 

    restype = 1 
    
    # compute the first batch using A_sub
    evals, evecs = _eigsh_batch(A_sub, k=min(k, n_sub), which='LA', tol=tol, maxiter=lr_primme_max_iterations)
    
    # descending ordering
    idx = np.argsort(evals)[::-1]
    lam = evals[idx]
    V = evecs[:, idx]
    
    musave = lam[0] 
    
    if fun_name == 'exp':
        mu = musave if lr_shift else 0.0
        def fun(x, mu_val): return np.exp(x - mu_val)
    elif fun_name == 'res':
        mu = alpha
        if not (0 < alpha < 1 / musave):
            raise ValueError(f"alpha must be in (0, {1/musave:.6f}), got {alpha}")
        def fun(x, mu_val): return 1.0 / (1.0 - mu_val * x)
    else:
        raise ValueError(f"unbound function {fun_name}, choose between 'exp' or 'res'")

    F = np.zeros(n_sub) 
    vsum = np.zeros(n_sub) 
    S_history_local = [] 

    u_tilde_k = 0
    w_tilde_k = np.zeros(n_sub)
    
    N = 0 
    realN = 0 
    flag = True 
    VA = None 
    lis_local = np.delete(np.arange(n_sub), local_i)
    
    progress = tqdm(total=min(lr_max_iterations, n_sub), desc="Low-rank communicability", disable=not verbose)
    while flag and (realN < min(lr_max_iterations, n_sub)):
        if N >= len(lam):
            if restype == 1:
                if VA is None:
                    VA = V
                else:
                    VA = np.hstack((VA, V)) 
                
                if VA.shape[1] >= n_sub:
                    break 
                
                k_new = min(k, n_sub - VA.shape[1]) 
                try:
                    evals, evecs = _eigsh_batch(A_sub, k=k_new, which='LA', lock=VA, tol=tol, maxiter=lr_primme_max_iterations) 
                except ValueError as e: 
                    warnings.warn(str(e))
                    break
                except SOLVER_ERRORS as e:
                    warnings.warn(f"PRIMME couldn't converge in case 1, switching to case 2: {e}")
                    break
                
                idx = np.argsort(evals)[::-1]
                lam = evals[idx]
                V = evecs[:, idx]
                
                N = 0 
                
                if VA.shape[1] >= lr_max_eigenvectors:
                    restype = 2

            elif restype == 2:
                sigma = lam[-1] 
                try:
                    evals, evecs = _eigsh_batch(A_sub, k=k, sigma=sigma, which='LM', tol=tol, maxiter=lr_primme_max_iterations)
                except SOLVER_ERRORS as e:
                    warnings.warn(f"PRIMME couldn't converge to restart in case 2: {e}")
                    break
                
                idx = np.argsort(evals)[::-1]
                lam = evals[idx]
                V = evecs[:, idx]
                
                ill = np.argmin(np.abs(lam - sigma))
                N = ill + 1 # BUG FIX: skip the overlapping eigenvalue
                
            else:
                raise ValueError("Wrong restart type")

        if N >= len(lam):
            warnings.warn("No new eigenpairs available after restart; stopping iteration.")
            break
            
        f_lam = fun(lam[N], mu) 
        v_sq = V[:, N] ** 2 
        u_tilde_k += v_sq[local_i] # local_i for submatrix (matrix of the connected component)
        w_tilde_k += v_sq
        contr = f_lam * V[:, N][local_i] * V[:, N]
        F += contr 
        
        G = f_lam * np.sqrt(np.maximum(0.0, 1 - u_tilde_k)) * np.sqrt(np.maximum(0.0, 1 - w_tilde_k)) # estimate of the upper bound with protection against small orthogonalization loss (in case deflation is applied)
        L = F - G
        U = F + G
        F[local_i] = -np.inf
        L[local_i] = -np.inf
        U[local_i] = -np.inf
        
        indx = np.argsort(F)[::-1]
        Fs = F[indx]
        
        Fmax = Fs[nnodes - 1] 
        
        lis_local = np.where(U >= Fmax)[0]
        
        if lr_return_S:
            S_history_local.append((lis_local, L[lis_local], U[lis_local], lam[N]))
            
        flag = (len(lis_local) > nnodes) and ((np.abs(np.mean(contr))) > (lr_approximation_tol * Fmax))
        N += 1
        realN += 1
        progress.update(1)
    progress.close()

    status = _convergence_status(lis_local, nnodes, stopped_by_tolerance=not flag)
    if status == "no convergence":
        warnings.warn("too few eigenpairs to separate the K-nodes; all remaining candidates are returned.")

    k_local = lis_local[np.argsort(F[lis_local])[::-1]]
    kcomm = F[k_local]

    if fun_name == 'exp' and np.isfinite(np.exp(mu)):
        kcomm = np.exp(mu) * kcomm

    # mapping to original matrix
    k_original = original_indices[k_local]
    S_history_original = [
        (original_indices[candidate_nodes], candidate_lower_bounds, candidate_upper_bounds, eigenvalue_used)
        for candidate_nodes, candidate_lower_bounds, candidate_upper_bounds, eigenvalue_used in S_history_local
    ] if lr_return_S else []
    # ------------------------------------------------------

    return k_original, kcomm, realN, S_history_original, status


def stconvlr(A: csc_matrix, 
            fun_name: Literal["exp", "res"] = "exp", 
            nnodes: int = 1, 
            opts: Optional[Dict[str, Any]] = None,
            verbose: bool = False) -> Tuple[np.ndarray, np.ndarray, int, list, ConvergenceStatus]:
    """
    Identifies the top K-nodes of a complex network based on starting convenience via low-rank approximation.
    Starting convenience measures the overall communicability of a node to all other nodes in the network:
    F(i) = sum_j [f(A)]_{ij} = e_i' * f(A) * 1.
    Computes eigenpairs incrementally in batches using PRIMME, maintains lower and upper bounds for each node,
    and prunes non-candidate nodes until convergence.

    Parameters:
    ----------
    A : csc_matrix
        Adjacency matrix of the network (column sparse, symmetric, and unweighted).
    fun_name : Literal["exp", "res"]
        Matrix function: 'exp' for exponential starting convenience [exp(A)]_{ij},
        'res' for resolvent starting convenience [(I - alpha*A)^(-1)]_{ij}. Defaults to 'exp'.
    nnodes : int
        Number of top K-nodes to identify (k).
    opts : dict, optional
        Dictionary of algorithm and PRIMME solver parameters:
        - 'lr_max_iterations' (int): Maximum iterations for the outer low-rank loop (default: 300).
        - 'lr_max_eigenvectors' (int): Maximum number of eigenvectors allowed in memory (default: 200).
        - 'lr_approximation_tol' (float): Tolerance for the low-rank stopping condition (default: 0.0).
        - 'lr_shift' (bool): Whether to apply spectral shift mu = lambda_max for the exponential function (default: True).
        - 'alpha' (float): Resolvent attenuation factor (must be in (0, 1/lambda_max); default: 0.0).
        - 'lr_primme_batch_size' (int): Number of eigenpairs computed per PRIMME batch (default: 20).
        - 'lr_primme_tol' (float): Residual tolerance for PRIMME eigensolver (default: 1e-6).
        - 'lr_primme_max_iterations' (int): Maximum iterations for PRIMME solver (default: 1000).
        - 'lr_return_S' (bool): Whether to record and return candidate bounds history (default: True).
    verbose : bool
        Show a progress bar and elapsed time (default: False).

    Returns:
    -------
    k_nodes : np.ndarray
        Indices of all remaining candidates, ordered by descending starting convenience score.
    kstconv : np.ndarray
        Array of approximated starting convenience scores corresponding to k_nodes.
    realN : int
        Total number of eigenpairs computed and used during the approximation.
    S_history : list
        History of candidate bounds recorded at each iteration. Each element is a tuple:
        (candidate_nodes, candidate_lower_bounds, candidate_upper_bounds, eigenvalue_used).
    status : str
        'strong convergence', 'weak convergence', or 'no convergence'.
    """
    

    if opts is None:
        opts = {}
        
    # unpack default options
    lr_max_iterations = opts.get('lr_max_iterations', 300) # max number of iterations
    lr_max_eigenvectors = opts.get('lr_max_eigenvectors', 200) # max size of eigenvectors database
    lr_approximation_tol = opts.get('lr_approximation_tol', 0.0) # tolerance for exit condition (lower bound stagnation)
    lr_shift = opts.get('lr_shift', True) # spectrum shift, default: True
    alpha = opts.get('alpha', 0.0) # alpha for resolvent
    
    # PRIMME options
    k = opts.get('lr_primme_batch_size', 20) # batch size
    tol = opts.get('lr_primme_tol', 1e-6) # tolerance for PRIMME
    lr_primme_max_iterations = opts.get('lr_primme_max_iterations', 1000) # max number of iterations for PRIMME
    lr_return_S = opts.get('lr_return_S', True) # return the history of candidate nodes, default: True

    restype = 1  # restart type -> 1 = new eigenbatch, 2 = eigenvectors close to the smallest eigenvalue
    n = A.shape[0] # number of nodes of the network
    if nnodes < 1:
        raise ValueError(f"nnodes must be positive, got {nnodes}")
    nnodes = min(nnodes, n)
    
    # compute the first batch (default batch_size = k = 20)
    evals, evecs = _eigsh_batch(A, k=min(k, n), which='LA', tol=tol, maxiter=lr_primme_max_iterations)
    
    # descending ordering
    idx = np.argsort(evals)[::-1]
    lam = evals[idx]
    V = evecs[:, idx]
    
    musave = lam[0] # largest eigenvalue
    
    # definition of 'exp' or 'res', therefore f(A) = exp(A - mu) or (I - mu*x)^-1
    if fun_name == 'exp':
        mu = musave if lr_shift else 0.0
        def fun(x, mu_val): return np.exp(x - mu_val)
    elif fun_name == 'res':
        mu = alpha
        if not (0 < alpha < 1 / musave):
            raise ValueError(f"alpha must be in (0, {1/musave:.6f}), got {alpha}")
        def fun(x, mu_val): return 1.0 / (1.0 - mu_val * x)
    else:
        raise ValueError(f"unbound function {fun_name}, choose between 'exp' or 'res'")

    F = np.zeros(n) # initialize lower bound of the subgraph centrality of the nodes
    u_tilde_k = np.zeros(n)
    w_tilde_k = 0
    S_history = [] # history of candidate nodes
    
    N = 0 # number of eigenpairs used in the current batch
    realN = 0 # total number of iterations of the while-loop 
    flag = True # exit condition (checks if the VIP nodes are determined or the lower bounds stagnate)
    VA = None # contains all the computed eigenvectors
    
    progress = tqdm(total=min(lr_max_iterations, n), desc="Low-rank starting convenience", disable=not verbose)
    while flag and (realN < min(lr_max_iterations, n)):
        # if all the eigenpairs of the current batch are used then a restart is needed
        if N >= len(lam):
            
            if restype == 1:
                # --- CASE 1: save the previous eigenvectors and compute new ones (new batch) ---
                if VA is None:
                    VA = V
                else:
                    VA = np.hstack((VA, V)) # the last batch is added
                
                if VA.shape[1] >= n:
                    break # max number of iterations is reached
                
                # compute new eigenbatch orthogonal to the previous one 
                k_new = min(k, n - VA.shape[1]) # minimum between standard dimension of eigenbatch (k in options)
                # and remaining space in memory (eigenvectors database)
                try:
                    evals, evecs = _eigsh_batch(A, k=k_new, which='LA', lock=VA, tol=tol, maxiter=lr_primme_max_iterations) # new batch
                    
                except ValueError as e: 
                    warnings.warn(str(e))
                    break
                except SOLVER_ERRORS as e:
                    warnings.warn(f"PRIMME couldn't converge in case 1, switching to case 2: {e}")
                    break
                
                # descending ordering
                idx = np.argsort(evals)[::-1]
                lam = evals[idx]
                V = evecs[:, idx]
                
                N = 0 # reset of the count of eigenvectors used in the current eigenbatch
                
                # if VA is too large -> switch to the second type of restart for future restarts
                if VA.shape[1] >= lr_max_eigenvectors:
                    restype = 2

            elif restype == 2:
                # --- CASE 2: Shift and Invert near sigma ---
                # shift and invert of PRIMME computes the eigenvalues and eigenvectors near sigma
            
                sigma = lam[-1] # sigma is the smallest eigenvalue computed until now
                
                try:
                    evals, evecs = _eigsh_batch(A, k=k, sigma=sigma, which='LM', tol=tol, maxiter=lr_primme_max_iterations)
                except SOLVER_ERRORS as e:
                    warnings.warn(f"PRIMME couldn't converge to restart (case 2): {e}")
                    break
                
                # descending ordering
                idx = np.argsort(evals)[::-1]
                lam = evals[idx]
                V = evecs[:, idx]
                
                # index of the smallest eigenvalue we had, this avoids to count multiple times the same eigenvalue
                ill = np.argmin(np.abs(lam - sigma))
                
                # continue from the point where there is no overlap
                N = ill + 1
                
            else:
                raise ValueError("Wrong restart type")

        if N >= len(lam):
            warnings.warn("No new eigenpairs available after restart; stopping iteration.")
            break
            
        f_lam = fun(lam[N], mu) # f(\lambda_i - mu) 
        v = V[:, N]
        sv = np.sum(v)
        u_tilde_k += (v ** 2)
        w_tilde_k += (sv ** 2)
        contr = f_lam * v * sv
        F += contr
        G = f_lam * np.sqrt(np.maximum(0.0, 1 - u_tilde_k)) * np.sqrt(np.maximum(0.0, n - w_tilde_k)) # estimate of the upper bound with protection against small orthogonalization loss (in case deflation is applied)
        
        L = F - G
        U = F + G
        
        # descending order of the lower bounds 
        indx = np.argsort(F)[::-1]
        Fs = F[indx]
        
        # m-th largest lower bound
        Fmax = Fs[nnodes - 1] 
        
        # determine the nodes in which the upper bound is larger than the m-th largest lower bound
        lis = np.where(U >= Fmax)[0]
        
        if lr_return_S:
            S_history.append((lis, L[lis], U[lis], lam[N]))
            
        # exit condition check 
        flag = (len(lis) > nnodes) and ((np.abs(np.mean(contr))) > (lr_approximation_tol * Fmax))
        N += 1
        realN += 1
        progress.update(1)
    progress.close()

    status = _convergence_status(lis, nnodes, stopped_by_tolerance=not flag)
    if status == "no convergence":
        warnings.warn("too few eigenpairs to separate the K-nodes; all remaining candidates are returned.")

    k_nodes = lis[np.argsort(L[lis])[::-1]]
    kstconv = L[k_nodes]

    # shift back 
    if fun_name == 'exp' and np.isfinite(np.exp(mu)):
        kstconv = np.exp(mu) * kstconv

    return k_nodes, kstconv, realN, S_history, status


