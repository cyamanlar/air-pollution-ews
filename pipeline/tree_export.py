# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Run the fitted gradient boosting models without scikit-learn.

Some computers block the compiled parts of scikit-learn. The daily live
forecast therefore stores each fitted HistGradientBoostingRegressor as plain
arrays (one .npz file) and evaluates the trees with numpy. The result is the
same as model.predict, which `check` confirms.

    export(model, path)    write the trees of a fitted model to path (.npz)
    predict(path, X)       predict from the stored trees, X as a 2D array

Only numerical features are supported, which is all the forecast model uses.
"""
import numpy as np


def export(model, path) -> None:
    nodes = []
    offsets = [0]
    for it in model._predictors:
        n = it[0].nodes
        nodes.append(np.column_stack([n["feature_idx"].astype(float), n["num_threshold"].astype(float),
                                      n["missing_go_to_left"].astype(float), n["left"].astype(float),
                                      n["right"].astype(float), n["is_leaf"].astype(float),
                                      n["value"].astype(float)]))
        offsets.append(offsets[-1] + len(n))
    np.savez_compressed(path, nodes=np.vstack(nodes), offsets=np.array(offsets),
                        baseline=np.asarray(model._baseline_prediction, dtype=float).ravel())


def predict(path, X) -> np.ndarray:
    d = np.load(path)
    nodes, offsets, base = d["nodes"], d["offsets"], float(d["baseline"][0])
    X = np.asarray(X, dtype=float)
    rows = np.arange(len(X))
    out = np.full(len(X), base)
    for k in range(len(offsets) - 1):
        tree = nodes[offsets[k]:offsets[k + 1]]
        j = np.zeros(len(X), dtype=int)
        active = tree[j, 5] == 0
        while active.any():
            jj = j[active]
            v = X[rows[active], tree[jj, 0].astype(int)]
            go_left = np.where(np.isnan(v), tree[jj, 2] == 1, v <= tree[jj, 1])
            j[active] = np.where(go_left, tree[jj, 3], tree[jj, 4]).astype(int)
            active = tree[j, 5] == 0
        out += tree[j, 6]
    return out


def check(model, X, path) -> float:
    """Largest absolute difference between model.predict and predict."""
    export(model, path)
    return float(np.max(np.abs(model.predict(X) - predict(path, X))))
