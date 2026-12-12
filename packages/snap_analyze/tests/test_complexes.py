"""get_complexes labels each complex with the type of molecule it is, so that complexes of
the same composition share one type id and that id indexes their composition."""

import numpy as np

from snap_analyze import get_complexes


def test_complex_type_ids_index_their_own_composition():
    """Dimers of types (0,0), (1,1), (0,0), (1,1): ids 0, 1, 0, 1 and two unique types."""
    types = np.array([0, 0, 1, 1, 0, 0, 1, 1])
    bonds = np.array([[0, 1], [2, 3], [4, 5], [6, 7]])
    comp_ids, (comp_type_ids, comp_types) = get_complexes(8, types, bonds, True)
    assert comp_types == [(0, 0), (1, 1)]
    assert comp_type_ids.tolist() == [0, 1, 0, 1]
    for comp, type_id in enumerate(comp_type_ids):
        assert comp_types[type_id] == tuple(types[comp_ids == comp])
