import numpy as np

from neer_nokku import mci


def test_normalize_features_bounds():
    raw = {"a": np.array([1.0, 5.0, 10.0]), "b": np.array([-3.0, 0.0, 3.0])}
    norm = mci.normalize_features(raw)
    for arr in norm.values():
        assert arr.min() >= 0.0
        assert arr.max() <= 1.0 + 1e-9


def test_normalize_features_constant_array_is_zero():
    norm = mci.normalize_features({"a": np.array([4.0, 4.0, 4.0])})
    assert np.allclose(norm["a"], 0.0)


def test_compute_mci_weighted_average_matches_hand_calc():
    normalized = {"a": np.array([1.0, 0.0]), "b": np.array([0.0, 1.0])}
    weights = {"a": 3.0, "b": 1.0}  # un-normalized on purpose
    score = mci.compute_mci(normalized, weights)
    # weights renormalize to a=0.75, b=0.25
    assert np.allclose(score, [0.75, 0.25])


def test_compute_mci_raises_on_zero_weight():
    normalized = {"a": np.array([1.0])}
    try:
        mci.compute_mci(normalized, {"a": 0.0})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rank_bands_monotonic_and_bounded():
    score = np.linspace(0, 1, 100)
    bands = mci.rank_bands(score, n_bands=5)
    assert bands.min() == 0
    assert bands.max() == 4
    # monotonic: band never decreases as score increases
    assert np.all(np.diff(bands) >= 0)


def test_expert_and_published_weights_sum_to_one():
    assert abs(sum(mci.EXPERT_AHP_WEIGHTS.values()) - 1.0) < 1e-6
    assert abs(sum(mci.PUBLISHED_BASELINE_WEIGHTS.values()) - 1.0) < 1e-6
