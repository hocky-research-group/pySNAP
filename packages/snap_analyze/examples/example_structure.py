"""Structure and bond-network analysis with snap_analyze, on systems with known answers.

Three configurations are built in memory, so the example needs no simulation output:

* an ideal gas, for which g(r) = 1 and S(k) = 1;
* a simple cubic lattice of spacing a with Gaussian jitter sigma, whose g(r) has shells at
  a, a sqrt 2, ... and whose Bragg peak at k = 2 pi / a is N exp(-k^2 sigma^2);
* six dimers held by static bonds and linked by dynamic bonds, as DyBond writes them to a
  GSD file, from which molecules and clusters are recovered.

With a trajectory, the same calls take ``frame.particles.position``,
``frame.configuration.box[:3]``, ``frame.bonds.group`` and ``frame.bonds.typeid`` from
``gsd.hoomd.open(path)``.

Usage:
    python example_structure.py [output_dir]
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import find_peaks

from snap_analyze import RDF, Static_Structure_Factor, get_complexes, split_static_dyn_bonds

SEED = 2026
BOX_LENGTH = 20.0
GAS_PARTICLES = 4000
LATTICE_SPACING = 1.0
JITTER = 0.05
# Static_Structure_Factor bins particles onto a grid before the FFT; binning multiplies
# S(k) by about sinc^2(k h / 2) along each axis, 0.97 at the Bragg peak for h = 0.1.
GRID_SPACING = 0.1


def ideal_gas(rng):
    """Uniformly random positions in the periodic box.

    rng (numpy.random.Generator): random source.
    Returns:
        ndarray: positions, shape (GAS_PARTICLES, 3), in [-L/2, L/2).
    """
    return rng.uniform(-BOX_LENGTH / 2, BOX_LENGTH / 2, (GAS_PARTICLES, 3))


def jittered_lattice(rng):
    """Simple cubic lattice filling the box, each site displaced by Gaussian noise.

    rng (numpy.random.Generator): random source.
    Returns:
        ndarray: positions, shape (n^3, 3), wrapped into [-L/2, L/2).
    """
    n = int(round(BOX_LENGTH / LATTICE_SPACING))
    sites = np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing="ij"), -1).reshape(-1, 3)
    pos = (sites + 0.5) * LATTICE_SPACING - BOX_LENGTH / 2
    pos = pos + rng.normal(0.0, JITTER, pos.shape)
    return (pos + BOX_LENGTH / 2) % BOX_LENGTH - BOX_LENGTH / 2


def pair_correlation(pos, box, r_max):
    """g(r) of one configuration.

    pos (ndarray): positions, shape (N, 3).
    box (ndarray): box lengths, shape (3,).
    r_max (float): largest distance binned.
    Returns:
        tuple(ndarray, ndarray): bin midpoints and g(r).
    """
    rdf = RDF(box, np.linspace(0.0, r_max, int(r_max / 0.025) + 1))
    rdf.append_sample(pos)
    return rdf.compute()


def structure_factor(pos, box):
    """S(k) of one configuration on the FFT grid.

    pos (ndarray): positions, shape (N, 3).
    box (ndarray): box lengths, shape (3,).
    Returns:
        Static_Structure_Factor: accumulator holding this frame; call get_Sk or get_1D_Sk.
    """
    sk = Static_Structure_Factor(GRID_SPACING, box)
    sk.append(pos)
    return sk


def bond_network():
    """Molecules and clusters of six dimers linked by dynamic bonds.

    Particles 2i and 2i+1 form dimer i through a static bond (type 0). Dynamic bonds
    (type 1) link dimers 1-2 and dimers 3-4-5, leaving dimer 0 free.
    Returns:
        tuple(ndarray, ndarray): molecule id and cluster id of each particle.
    """
    num_particles = 12
    groups = np.array([[0, 1], [2, 3], [4, 5], [6, 7], [8, 9], [10, 11],
                       [3, 4], [7, 8], [9, 10]])
    typeids = np.array([0, 0, 0, 0, 0, 0, 1, 1, 1])
    particle_types = np.zeros(num_particles, dtype=int)
    static, dynamic = split_static_dyn_bonds(groups, typeids, [1])
    molecule = get_complexes(num_particles, particle_types, static)
    cluster = get_complexes(num_particles, particle_types, np.vstack([static, dynamic]))
    return molecule, cluster


def main(output_dir="."):
    """Run the three analyses, print the checks and save a figure.

    output_dir (str or Path): directory for structure_example.png.
    Returns:
        dict: measured and expected quantities, keyed by name.
    """
    rng = np.random.default_rng(SEED)
    box = np.full(3, BOX_LENGTH)
    gas, lattice = ideal_gas(rng), jittered_lattice(rng)

    r_gas, g_gas = pair_correlation(gas, box, 4.0)
    r_lat, g_lat = pair_correlation(lattice, box, 2.0)
    peaks, _ = find_peaks(g_lat, height=2.0)

    k_gas, S_gas = structure_factor(gas, box).get_1D_Sk()
    sk_lat = structure_factor(lattice, box)
    k_vec, S_vec = sk_lat.get_Sk()
    k_bragg = 2 * np.pi / LATTICE_SPACING
    at_bragg = np.argmin(np.linalg.norm(k_vec - [k_bragg, 0.0, 0.0], axis=-1))
    k_lat, S_lat = sk_lat.get_1D_Sk()

    molecule, cluster = bond_network()
    results = {
        "gas_g_mean": float(g_gas[r_gas > 1.0].mean()),
        "gas_S_mean": float(S_gas[(k_gas > 1.0) & (k_gas < 8.0)].mean()),
        "lattice_spacing": LATTICE_SPACING,
        "lattice_g_peaks": r_lat[peaks],
        "bragg_S": float(S_vec.flat[at_bragg]),
        "bragg_S_expected": len(lattice) * np.exp(-(k_bragg * JITTER) ** 2),
        "n_molecules": len(np.unique(molecule)),
        "cluster_sizes": np.bincount(cluster).tolist(),
    }

    print(f"ideal gas: mean g(r > 1) = {results['gas_g_mean']:.3f}, "
          f"mean S(1 < k < 8) = {results['gas_S_mean']:.3f}  (both 1)")
    print(f"lattice: g(r) peaks at {np.round(results['lattice_g_peaks'][:2], 3)}  "
          f"(a = {LATTICE_SPACING}, a sqrt 2 = {LATTICE_SPACING * np.sqrt(2):.3f})")
    print(f"lattice: S(2 pi / a) = {results['bragg_S']:.0f}  "
          f"(N exp(-k^2 sigma^2) = {results['bragg_S_expected']:.0f})")
    print(f"bonds: {results['n_molecules']} molecules, cluster sizes {results['cluster_sizes']}")

    fig, (ax_g, ax_s) = plt.subplots(1, 2, figsize=(9, 3.5))
    ax_g.plot(r_gas, g_gas, label="ideal gas")
    ax_g.plot(r_lat, g_lat, label="jittered lattice")
    ax_g.set(xlabel="r", ylabel="g(r)", ylim=(0, None))
    ax_s.loglog(k_gas, S_gas, label="ideal gas")
    ax_s.loglog(k_lat, S_lat, label="jittered lattice")
    ax_s.set(xlabel="k", ylabel="S(k)")
    ax_g.legend()
    fig.tight_layout()
    figure = Path(output_dir) / "structure_example.png"
    fig.savefig(figure, dpi=150)
    plt.close(fig)
    results["figure"] = str(figure)
    return results


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
