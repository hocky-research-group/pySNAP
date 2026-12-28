"""Analytic tests for bond-orientational order parameter Psi_k."""

import numpy as np
import pytest

from snap_analyze import Psi_k


def test_square_lattice_has_unit_psi4_and_zero_psi6():
    """Every site on a periodic 2D square lattice has |Psi_4| = 1 and |Psi_6| = 0."""
    n = 4
    box = np.array([float(n), float(n)])
    xs, ys = np.meshgrid(np.arange(n, dtype=float), np.arange(n, dtype=float), indexing="ij")
    pos = np.column_stack([xs.ravel(), ys.ravel()]) - n / 2

    psi4 = Psi_k(k=4, box_length=box, r_nn=1.0, r_tol=0.2).compute(pos)
    psi6 = Psi_k(k=6, box_length=box, r_nn=1.0, r_tol=0.2).compute(pos)

    np.testing.assert_allclose(psi4, 1.0, atol=1e-12)
    np.testing.assert_allclose(psi6, 0.0, atol=1e-12)


def test_hexagonal_ring_center_and_isolated_particle():
    """A central particle with 6 symmetric neighbors has |Psi_6| = 1; an isolated one has 0."""
    box = np.array([10.0, 10.0, 0.0])
    angles = np.arange(6) * (np.pi / 3.0)
    ring = np.column_stack([np.cos(angles), np.sin(angles), np.zeros(6)])
    center = np.array([[0.0, 0.0, 0.0]])
    isolated = np.array([[4.0, 4.0, 0.0]])
    pos = np.vstack([center, ring, isolated])

    calc = Psi_k(k=6, box_length=box, r_nn=1.0, r_tol=0.2)
    psi = calc.compute(pos)

    assert psi[0] == pytest.approx(1.0, abs=1e-12)
    assert psi[-1] == pytest.approx(0.0, abs=1e-12)

    # Pre-computed neighbor pairs between center (0) and its 6 ring neighbors (1..6)
    p1 = np.zeros(6, dtype=int)
    p2 = np.arange(1, 7, dtype=int)
    psi_explicit = calc.compute(pos[:, :2], P1=p1, P2=p2)
    assert psi_explicit[0] == pytest.approx(1.0, abs=1e-12)
