import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from neer_nokku.ml import evaluate_predictions, spatial_block_ids


def test_spatial_block_ids_groups_neighbouring_cells():
    blocks = spatial_block_ids(rows=10, cols=10, block_size_cells=5)
    assert blocks.shape == (10, 10)
    # a 5x5 block should be a single id
    assert len(np.unique(blocks[0:5, 0:5])) == 1
    # four distinct blocks in a 10x10 grid with block size 5
    assert len(np.unique(blocks)) == 4


def test_group_kfold_never_splits_a_block_between_train_and_test():
    rng = np.random.default_rng(0)
    rows, cols = 20, 20
    blocks = spatial_block_ids(rows, cols, block_size_cells=4).ravel()
    X = rng.normal(size=(rows * cols, 3))
    y = rng.integers(0, 2, size=rows * cols)

    gkf = GroupKFold(n_splits=5)
    for train_idx, test_idx in gkf.split(X, y, blocks):
        train_blocks = set(blocks[train_idx])
        test_blocks = set(blocks[test_idx])
        assert train_blocks.isdisjoint(test_blocks), "a spatial block leaked across the train/test split"


def test_evaluate_predictions_top_k_capture_is_monotonic():
    y_true = np.array([1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
    y_score = np.array([10, 9, 8, 7, 6, 5, 4, 3, 2, 1])  # perfectly ranked
    metrics = evaluate_predictions(y_true, y_score)
    assert metrics["top10_capture"] <= metrics["top20_capture"] <= metrics["top30_capture"]
    assert metrics["top30_capture"] == 1.0  # all 3 positives captured in top 30%


def test_evaluate_predictions_handles_degenerate_all_same_label():
    y_true = np.zeros(10)
    y_score = np.arange(10)
    metrics = evaluate_predictions(y_true, y_score)
    assert np.isnan(metrics["auc"])
