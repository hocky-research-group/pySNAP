"""The structure example must reproduce the analytic answers it is built around, so a
reader who runs it sees what correct output from snap_analyze looks like."""

import os
import runpy

import numpy as np
import pytest

EXAMPLE = os.path.join(os.path.dirname(__file__), "..", "examples", "example_structure.py")


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    """Run the example once and return what its main() reports.

    tmp_path_factory (pytest.TempPathFactory): source of the output directory.
    Returns:
        dict: the example's measured quantities, keyed by name.
    """
    module = runpy.run_path(EXAMPLE, run_name="example")
    return module["main"](tmp_path_factory.mktemp("structure"))


def test_ideal_gas_is_uncorrelated(results):
    """An ideal gas has g(r) = 1 and S(k) = 1 at every r and k > 0."""
    assert results["gas_g_mean"] == pytest.approx(1.0, abs=0.03)
    assert results["gas_S_mean"] == pytest.approx(1.0, abs=0.05)


def test_lattice_pair_peaks_sit_at_nearest_neighbour_distances(results):
    """A simple cubic lattice of spacing a has its first two g(r) shells at a and a sqrt 2."""
    a = results["lattice_spacing"]
    first, second = results["lattice_g_peaks"][:2]
    assert first == pytest.approx(a, abs=0.03)
    assert second == pytest.approx(a * np.sqrt(2), abs=0.03)


def test_lattice_bragg_peak_matches_debye_waller(results):
    """At k = 2 pi / a the Bragg peak is N exp(-k^2 sigma^2) for Gaussian jitter sigma."""
    assert results["bragg_S"] == pytest.approx(results["bragg_S_expected"], rel=0.05)


def test_dynamic_bonds_join_static_molecules_into_clusters(results):
    """Static bonds define dimers; the dynamic bonds link dimers into the stated clusters."""
    assert results["n_molecules"] == 6
    assert sorted(results["cluster_sizes"]) == [2, 4, 6]


def test_example_writes_its_figure(results):
    """The example saves the figure a reader looks at."""
    assert os.path.getsize(results["figure"]) > 0
