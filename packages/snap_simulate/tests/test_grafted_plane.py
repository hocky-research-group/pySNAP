"""A flat substrate grafted with binders at a chosen areal density.

Each strand is a base bead under the plane, an anchor in the plane and a binder above
it. Base and anchor are meant to be left out of the integration filter, so they never
move; the base-anchor-binder angle then holds the binder normal to the plane, as the
centre-anchor-binder angle does on a grafted sphere. Anchors are placed at random with a
minimum separation, periodic over the patch so a patch that spans the box tiles it.
"""

import numpy as np
import pytest

from snap_simulate.system.molecules import MOLECULE_TEMPLATES
from snap_simulate.system.system import create_molecules_from_template

BASE, ANCHOR, BINDER = 0, 1, 2
DIAMETERS = {"diameters": {BASE: 1.0, ANCHOR: 1.0, BINDER: 1.2}}


def plane(**changes):
    """Return a grafted_plane spec, with any field replaced from changes.

    changes (dict): fields to replace or add in the default spec.
    """
    spec = {
        "molecule_type": "grafted_plane",
        "base_type": BASE,
        "anchor_type": ANCHOR,
        "binder_type": BINDER,
        "bond_type": 3,
        "angle_type": 4,
        "patch_size": [40.0, 25.0],
        "areal_density": 0.05,
        "seed": 11,
    }
    spec.update(changes)
    return spec


def build(**changes):
    """Return the resolved molecule of plane(**changes) and its strand count.

    changes (dict): fields to replace or add in the default spec.
    """
    mol = create_molecules_from_template({"s": plane(**changes)}, DIAMETERS)["s"]
    return mol, len(mol["particle_typeid"]) // 3


def blocks(mol, n):
    """Return the base, anchor and binder positions, each (n, 3).

    mol (dict): resolved grafted_plane molecule.
    n (int): number of strands.
    """
    pos = np.array(mol["particle_positions"])
    return pos[:n], pos[n:2 * n], pos[2 * n:]


def test_registered_as_a_template():
    assert "grafted_plane" in MOLECULE_TEMPLATES


def test_strand_count_follows_the_areal_density():
    _, n = build()
    assert n == round(0.05 * 40.0 * 25.0)


def test_particles_come_in_base_anchor_binder_blocks():
    mol, n = build()
    assert mol["particle_typeid"] == [BASE] * n + [ANCHOR] * n + [BINDER] * n


def test_anchors_lie_in_the_patch_on_the_plane():
    mol, n = build()
    _, anchor, _ = blocks(mol, n)
    assert np.allclose(anchor[:, 2], 0.0)
    assert np.all(np.abs(anchor[:, 0]) <= 20.0)
    assert np.all(np.abs(anchor[:, 1]) <= 12.5)


def test_base_and_binder_sit_on_the_normal_through_their_anchor_at_contact():
    mol, n = build()
    base, anchor, binder = blocks(mol, n)
    assert np.allclose(base[:, :2], anchor[:, :2])
    assert np.allclose(binder[:, :2], anchor[:, :2])
    assert np.allclose(base[:, 2], -1.0)    # radii 0.5 + 0.5
    assert np.allclose(binder[:, 2], 1.1)   # radii 0.5 + 0.6


def test_ligand_length_sets_the_anchor_binder_distance():
    mol, n = build(ligand_length=8.0)
    _, anchor, binder = blocks(mol, n)
    assert np.allclose(binder[:, 2] - anchor[:, 2], 8.0)
    assert np.allclose(binder[:, :2], anchor[:, :2])


def test_each_binder_bonds_to_its_anchor_and_nothing_else():
    mol, n = build()
    assert mol["bond_groups"] == [[n + i, 2 * n + i] for i in range(n)]
    assert mol["bond_typeid"] == [3] * n


def test_each_strand_has_a_base_anchor_binder_angle():
    mol, n = build()
    assert mol["angle_groups"] == [[i, n + i, 2 * n + i] for i in range(n)]
    assert mol["angle_typeid"] == [4] * n


def periodic_min_distance(xy, size):
    """Return the smallest pair distance of points under periodic wrapping of the patch.

    xy (ndarray): (n, 2) in-plane positions.
    size (ndarray): (2,) patch side lengths.
    """
    d = xy[:, None, :] - xy[None, :, :]
    d -= size * np.round(d / size)
    r = np.hypot(d[..., 0], d[..., 1])
    np.fill_diagonal(r, np.inf)
    return r.min()


def test_anchors_keep_the_default_separation_of_one_anchor_diameter_across_patch_edges():
    # Dense enough that random points would almost surely come closer than 1.
    mol, n = build(areal_density=0.4)
    _, anchor, _ = blocks(mol, n)
    assert periodic_min_distance(anchor[:, :2], np.array([40.0, 25.0])) >= 1.0


def test_min_separation_can_be_set():
    mol, n = build(areal_density=0.1, min_separation=2.0)
    _, anchor, _ = blocks(mol, n)
    assert periodic_min_distance(anchor[:, :2], np.array([40.0, 25.0])) >= 2.0


def test_placement_is_random_but_fixed_by_the_seed():
    a, n = build(seed=5)
    b, _ = build(seed=5)
    c, _ = build(seed=6)
    assert a["particle_positions"] == b["particle_positions"]
    assert not np.allclose(blocks(a, n)[1], blocks(c, n)[1])


def test_anchors_fill_the_whole_patch():
    # Uniform placement: each quarter of the patch holds about a quarter of the anchors.
    mol, n = build(patch_size=[100.0, 100.0], areal_density=0.1)
    _, anchor, _ = blocks(mol, n)
    quarter = np.histogram2d(anchor[:, 0], anchor[:, 1], bins=2,
                             range=[[-50, 50], [-50, 50]])[0]
    assert np.all(np.abs(quarter - n / 4) < 4 * np.sqrt(n / 4))


def test_a_density_that_cannot_be_packed_fails_loudly():
    # Random sequential packing of unit discs jams near 0.55 area coverage, 0.70 per area.
    with pytest.raises(ValueError, match="areal_density"):
        build(areal_density=1.0)


def test_seed_is_required():
    spec = plane()
    del spec["seed"]
    with pytest.raises(KeyError, match="seed"):
        create_molecules_from_template({"s": spec}, DIAMETERS)


def test_left_out_of_the_filter_base_and_anchor_stay_put_and_binders_stay_upright():
    hoomd = pytest.importorskip("hoomd")
    if not hasattr(hoomd, "md"):
        pytest.skip("needs a real HOOMD")
    import gsd.hoomd

    mol, n = build(patch_size=[10.0, 10.0], areal_density=0.2, bond_type=0, angle_type=0)
    frame = gsd.hoomd.Frame()
    frame.particles.N = 3 * n
    frame.particles.types = ["base", "anchor", "binder"]
    frame.particles.typeid = mol["particle_typeid"]
    frame.particles.position = mol["particle_positions"]
    frame.configuration.box = [20, 20, 20, 0, 0, 0]
    frame.bonds.N = n
    frame.bonds.types = ["ligand"]
    frame.bonds.typeid = mol["bond_typeid"]
    frame.bonds.group = mol["bond_groups"]
    frame.angles.N = n
    frame.angles.types = ["upright"]
    frame.angles.typeid = mol["angle_typeid"]
    frame.angles.group = mol["angle_groups"]

    sim = hoomd.Simulation(device=hoomd.device.CPU(), seed=3)
    sim.create_state_from_snapshot(frame)
    bond = hoomd.md.bond.Harmonic()
    bond.params["ligand"] = dict(k=200.0, r0=1.1)
    angle = hoomd.md.angle.Harmonic()
    angle.params["upright"] = dict(k=50.0, t0=np.pi)
    mobile = hoomd.filter.SetDifference(hoomd.filter.All(),
                                        hoomd.filter.Type(["base", "anchor"]))
    sim.operations.integrator = hoomd.md.Integrator(
        dt=0.005, methods=[hoomd.md.methods.Langevin(filter=mobile, kT=1.0)],
        forces=[bond, angle])
    sim.run(2000)

    pos = sim.state.get_snapshot().particles.position
    start = np.array(mol["particle_positions"])
    assert np.array_equal(pos[:2 * n], start[:2 * n])
    assert not np.allclose(pos[2 * n:], start[2 * n:])
    # Harmonic angle k = 50 at kT = 1: tilt^2 ~ 2 kT / k, so cos(tilt) ~ 0.98.
    up = pos[2 * n:] - pos[n:2 * n]
    assert np.mean(up[:, 2] / np.linalg.norm(up, axis=1)) > 0.9
