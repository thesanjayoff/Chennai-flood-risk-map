import numpy as np

from neer_nokku import terrain


def test_fill_depressions_single_pit():
    dem = np.array([
        [5.0, 5.0, 5.0],
        [5.0, 1.0, 5.0],
        [5.0, 5.0, 5.0],
    ])
    filled = terrain.fill_depressions(dem)
    assert filled[1, 1] == 5.0
    # border cells are untouched (already the outlet)
    assert np.allclose(filled[0, :], 5.0)
    mask = terrain.depression_mask(dem, filled)
    assert mask[1, 1] and mask.sum() == 1


def test_fill_depressions_no_pit_is_noop():
    dem = np.array([
        [3.0, 2.0, 1.0],
        [3.0, 2.0, 1.0],
        [3.0, 2.0, 1.0],
    ])
    filled = terrain.fill_depressions(dem)
    assert np.allclose(filled, dem)


def test_flow_direction_tilted_plane_flows_east():
    dem = np.array([
        [3.0, 2.0, 1.0],
        [3.0, 2.0, 1.0],
        [3.0, 2.0, 1.0],
    ])
    flowdir = terrain.flow_direction_d8(dem)
    assert flowdir[1, 0] == 0  # E
    assert flowdir[1, 1] == 0  # E
    # the lowest column has no lower neighbour inside the grid
    assert flowdir[1, 2] == terrain.NO_FLOW


def test_flow_accumulation_linear_chain():
    dem = np.array([[3.0, 2.0, 1.0]])
    flowdir = terrain.flow_direction_d8(dem)
    acc = terrain.flow_accumulation(flowdir, dem)
    assert list(acc[0]) == [1.0, 2.0, 3.0]


def test_slope_flat_is_zero():
    dem = np.full((4, 4), 7.0)
    slope = terrain.slope_degrees(dem, cell_size_m=100)
    assert np.allclose(slope, 0.0)


def test_slope_known_45_degrees():
    # drop of 100 m over a 100 m east-west run -> 45 degrees
    dem = np.array([[200.0, 100.0, 0.0]])
    slope = terrain.slope_degrees(dem, cell_size_m=100)
    assert abs(slope[0, 0] - 45.0) < 1e-6
    assert abs(slope[0, 1] - 45.0) < 1e-6


def test_twi_increases_with_flow_accumulation():
    slope = np.array([[10.0, 10.0]])
    low_acc = terrain.topographic_wetness_index(np.array([[1.0, 1.0]]), slope, 100)
    high_acc = terrain.topographic_wetness_index(np.array([[50.0, 50.0]]), slope, 100)
    assert high_acc[0, 0] > low_acc[0, 0]


def test_hand_zero_on_stream_and_positive_upstream():
    # simple ramp down to a stream at the east edge
    dem = np.array([[2.0, 1.0, 0.0]])
    filled = terrain.fill_depressions(dem)
    flowdir = terrain.flow_direction_d8(filled)
    stream_mask = np.array([[False, False, True]])
    hand = terrain.height_above_nearest_drainage(filled, flowdir, stream_mask)
    assert hand[0, 2] == 0.0
    assert hand[0, 1] == 1.0
    assert hand[0, 0] == 2.0


def test_distance_to_feature_known_grid():
    mask = np.zeros((3, 3), dtype=bool)
    mask[0, 0] = True
    dist = terrain.distance_to_feature(mask, cell_size_m=10)
    assert dist[0, 0] == 0.0
    assert abs(dist[0, 1] - 10.0) < 1e-6
    assert abs(dist[1, 1] - (10.0 * 2 ** 0.5)) < 1e-6


def test_local_relative_elevation_rank_bounds():
    dem = np.arange(25).reshape(5, 5).astype(float)
    rel = terrain.local_relative_elevation(dem, window=5)
    assert rel.min() >= 0.0 and rel.max() <= 1.0
    # the highest cell in the whole window should rank at the top
    assert rel[4, 4] == rel.max()
