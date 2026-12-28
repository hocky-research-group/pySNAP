"""Tests for remove_bond_intermediates and MultiNeighborList."""

import numpy as np

from snap_analyze import MultiNeighborList, NeighborList, remove_bond_intermediates


def _canonical_bonds(bonds):
    """Sorted list of sorted (i, j) integer pairs for order-independent comparison."""
    return sorted((min(int(a), int(b)), max(int(a), int(b))) for a, b in bonds)


def test_remove_bond_intermediates_single_and_chained_types():
    """Removing linker types reconnects endpoints directly while preserving direct bonds."""
    # Chain 0(A)-1(B)-2(A) plus direct bond 2(A)-3(A)
    bonds = np.array([[0, 1], [1, 2], [2, 3]])
    types = np.array([0, 1, 0, 0])

    reduced, removed = remove_bond_intermediates(bonds, types, 1, return_removed_bonds=True)
    assert _canonical_bonds(reduced) == [(0, 2), (2, 3)]
    assert set(removed[1][1].tolist()) == {0, 2}

    # Multi-type intermediate chain: 0(A)-1(B)-2(C)-3(A) -> 0(A)-3(A)
    bonds_chain = np.array([[0, 1], [1, 2], [2, 3]])
    types_chain = np.array([0, 1, 2, 0])
    reduced_chain = remove_bond_intermediates(bonds_chain, types_chain, [1, 2])
    assert _canonical_bonds(reduced_chain) == [(0, 3)]


def test_neighbor_and_multi_neighbor_list_across_periodic_boundary():
    """NeighborList and MultiNeighborList find candidate pairs across periodic box boundaries."""
    box = np.array([12.0, 12.0, 12.0])
    pos1 = np.array([[-5.8, 0.0, 0.0], [3.0, 3.0, 3.0]])
    pos2 = np.array([[5.8, 0.0, 0.0], [-3.0, -3.0, -3.0]])

    mnl = MultiNeighborList(neighbor_cutoff=2.0, box_length=box)
    i1, i2 = mnl(pos1, pos2)
    pairs = set(zip(i1.tolist(), i2.tolist()))
    assert (0, 0) in pairs
    assert (0, 1) not in pairs
    assert (1, 1) not in pairs

    nl = NeighborList(neighbor_cutoff=2.0, box_length=box, half=True)
    p1, p2 = nl(np.vstack([pos1[0], pos2[0], pos1[1]]))
    undirected = {(min(int(a), int(b)), max(int(a), int(b))) for a, b in zip(p1, p2)}
    assert (0, 1) in undirected
    assert (0, 2) not in undirected
