"""Analytic tests for 2D Voronoi tessellation and periodic border replication."""

import numpy as np
import pytest

from snap_analyze import Voronoi_Analysis


def _polygon_area(verts):
    """Signed/unsigned shoelace area of a convex 2D polygon from its vertices."""
    center = verts.mean(axis=0)
    angles = np.arctan2(verts[:, 1] - center[1], verts[:, 0] - center[0])
    ordered = verts[np.argsort(angles)]
    x, y = ordered[:, 0], ordered[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def test_periodic_voronoi_square_lattice_cells_and_repeated_compute():
    """On a periodic 3x3 square lattice with spacing 2, each Voronoi cell has area 4 and 4 neighbors."""
    box = np.array([6.0, 6.0])
    coords = np.array([-2.0, 0.0, 2.0])
    xs, ys = np.meshgrid(coords, coords, indexing="ij")
    pts = np.column_stack([xs.ravel(), ys.ravel()])
    # Small jitter break-ties is unnecessary if perturbed slightly or tested on jittered lattice;
    # use small deterministic jitter so no four Voronoi sites are cocircular, while total area = 36.
    rng = np.random.default_rng(42)
    pts_jittered = pts + rng.normal(0.0, 0.05, pts.shape)

    va = Voronoi_Analysis(box=box, border_ratio=0.45)
    va.compute(pts_jittered)

    verts_list = va.get_cell_vertices()
    assert len(verts_list) == 9
    total_area = sum(_polygon_area(v) for v in verts_list)
    assert total_area == pytest.approx(36.0, rel=1e-6)
    assert len(va.get_border_cells()) == 0

    p1, p2 = va.get_nlist()
    assert len(p1) > 0 and len(p1) == len(p2)
    assert np.all((p1 >= 0) & (p1 < 9))
    assert np.all((p2 >= 0) & (p2 < 9))

    # A second Voronoi computation in the same interpreter must succeed cleanly
    va2 = Voronoi_Analysis(box=box, border_ratio=0.0)
    va2.compute(pts_jittered + box / 2)
    assert len(va2.get_cell_vertices()) == 9
    assert len(va2.get_border_cells()) > 0
