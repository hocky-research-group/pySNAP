"""Static_Structure_Factor called with positions accumulates a frame; called without, it
returns the frame-averaged S(k), the same as get_Sk."""

import numpy as np

from snap_analyze import Static_Structure_Factor


def test_call_accumulates_positions_then_returns_the_average():
    """Two frames through __call__ give the same S(k) as two appends and get_Sk."""
    rng = np.random.default_rng(0)
    box = np.array([8.0, 8.0, 8.0])
    frames = [rng.uniform(-4.0, 4.0, (200, 3)) for _ in range(2)]

    called = Static_Structure_Factor(0.5, box)
    for frame in frames:
        called(frame)
    k_called, S_called = called()

    appended = Static_Structure_Factor(0.5, box)
    for frame in frames:
        appended.append(frame)
    k_appended, S_appended = appended.get_Sk()

    assert called.num_frames == 2
    np.testing.assert_array_equal(k_called, k_appended)
    np.testing.assert_allclose(S_called, S_appended)
