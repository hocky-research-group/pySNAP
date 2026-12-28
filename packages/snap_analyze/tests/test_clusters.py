"""Analytic tests for spatial clustering, gyration tensors, and shape anisotropy."""

import numpy as np
import pytest

from snap_analyze import Clusters


def test_clusters_identification_periodic_wrapping_and_anisotropy():
    """Recovers monomer, periodic dimer, collinear trimer (kappa^2 = 1), and octahedron (kappa^2 = 0)."""
    box = np.array([20.0, 20.0, 20.0])
    # 1. Collinear trimer centered at (0, 0, 0) -> rod with kappa^2 = 1
    rod = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
    # 2. Regular octahedron centered at (6, 6, 6) -> isotropic with kappa^2 = 0
    octa = np.array([
        [1.0, 0.0, 0.0], [-1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0], [0.0, -1.0, 0.0],
        [0.0, 0.0, 1.0], [0.0, 0.0, -1.0],
    ]) + 6.0
    # 3. Dimer split across the x periodic boundary (wrapped distance 0.6 <= 1.5)
    dimer = np.array([[-9.7, -6.0, -6.0], [9.7, -6.0, -6.0]])
    # 4. Isolated monomer
    monomer = np.array([[-6.0, 6.0, -6.0]])

    pos = np.vstack([rod, octa, dimer, monomer])

    cl = Clusters(r_max=1.5, box_length=box)
    cl.append(pos)

    last = cl.get_last_clusters()
    sizes = sorted(len(c) for c in last)
    assert sizes == [1, 2, 3, 6]
    assert len(cl.get_all_clusters()) == 1
    assert len(cl.get_all_distribution()) == 1

    # Size distribution is 1-indexed: sizes 1, 2, 3, 6 each have count 1
    np.testing.assert_allclose(cl.get_average_distribution(), [1.0, 1.0, 1.0, 0.0, 0.0, 1.0])

    # Center of mass and gyration tensor for the rod and octahedron
    cms = cl.calc_center_mass(pos, [[0, 1, 2], [3, 4, 5, 6, 7, 8]])
    np.testing.assert_allclose(cms[0], [0.0, 0.0, 0.0], atol=1e-12)
    np.testing.assert_allclose(cms[1], [6.0, 6.0, 6.0], atol=1e-12)

    gyr = cl.calc_gyration_tensor(pos, [[0, 1, 2], [3, 4, 5, 6, 7, 8]])
    np.testing.assert_allclose(gyr[0], np.diag([2.0 / 3.0, 0.0, 0.0]), atol=1e-12)
    np.testing.assert_allclose(gyr[1], np.eye(3) / 3.0, atol=1e-12)

    ks = cl.calc_anisotropy()
    assert ks[3] == pytest.approx(1.0, abs=1e-12)
    assert ks[6] == pytest.approx(0.0, abs=1e-12)
