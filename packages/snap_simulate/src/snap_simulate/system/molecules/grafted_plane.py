import numpy as np

#: Area fraction of discs at which random sequential addition jams (Hinrichsen, Feder
#: and Jossang, J. Stat. Phys., 1986); placement slows sharply as it nears this.
RSA_JAMMING_COVERAGE = 0.547


def make_grafted_plane(mol_specs, particle_specs):
    """Build a flat rectangular substrate grafted with binders at random positions.

    Each strand is three beads on the normal through its anchor: a base bead below the
    plane z = 0 touching an anchor in it, and a binder above the anchor at the ligand
    length (by default touching it). The
    binder is bonded to its anchor; a base-anchor-binder angle holds it upright. Base and
    anchor beads are meant to stay fixed: leave their types out of the integration
    method's filter (for example SetDifference of All and those types). Particles come in
    blocks: all bases, then all anchors, then all binders.

    The patch is centred on the origin. Anchors are placed by random sequential addition
    at least min_separation apart, with distances taken periodically over the patch, so a
    patch whose size equals the box's x and y lengths tiles the periodic box.

    mol_specs (dict): molecule spec with keys
        molecule_type (str): "grafted_plane".
        base_type, anchor_type, binder_type (int): particle type ids of the three beads.
        bond_type (int): bond type id of the anchor-binder bond.
        angle_type (int): angle type id of the base-anchor-binder angle.
        patch_size (list of float): patch side lengths [Lx, Ly].
        areal_density (float): strands per unit area; the patch holds
            round(areal_density * Lx * Ly) strands.
        seed (int): seed of the random anchor placement.
        min_separation (float, optional): smallest anchor-anchor distance; defaults
            to the anchor diameter.
        ligand_length (float, optional): anchor-binder centre distance; defaults to
            contact (the sum of their radii).
    particle_specs (dict): particle spec; its "diameters" maps type id to diameter.
    Returns a dict of particle_typeid, particle_positions, bond_groups, bond_typeid,
    angle_groups and angle_typeid.
    """
    mol_type = mol_specs.pop("molecule_type")
    if mol_type != "grafted_plane":
        raise Exception(f"Cannot turn molecule of type {mol_type} into a grafted plane")

    if "seed" not in mol_specs:
        raise KeyError("grafted_plane needs a seed for its random anchor placement")
    base_type = mol_specs["base_type"]
    anchor_type = mol_specs["anchor_type"]
    binder_type = mol_specs["binder_type"]
    size = np.array(mol_specs["patch_size"], dtype=float)

    diameters = particle_specs["diameters"]
    r_base = diameters[base_type] / 2.0
    r_anchor = diameters[anchor_type] / 2.0
    r_binder = diameters[binder_type] / 2.0
    min_sep = mol_specs.get("min_separation", diameters[anchor_type])

    N = int(round(mol_specs["areal_density"] * size[0] * size[1]))
    coverage = mol_specs["areal_density"] * np.pi * min_sep ** 2 / 4.0
    if coverage >= RSA_JAMMING_COVERAGE:
        raise ValueError(f"areal_density {mol_specs['areal_density']} with min_separation "
                         f"{min_sep} covers {coverage:.3f} of the plane, beyond the "
                         f"{RSA_JAMMING_COVERAGE} that random sequential addition reaches")
    xy = random_sequential_xy(N, size, min_sep, np.random.default_rng(mol_specs["seed"]))
    if xy is None:
        raise ValueError(f"Could not place {N} anchors at areal_density "
                         f"{mol_specs['areal_density']} with min_separation {min_sep} "
                         f"in a {size[0]} x {size[1]} patch")

    particle_positions = np.zeros((3 * N, 3), dtype=float)
    particle_positions[:, :2] = np.tile(xy, (3, 1))
    particle_positions[:N, 2] = -(r_base + r_anchor)
    particle_positions[2 * N:, 2] = mol_specs.get("ligand_length", r_anchor + r_binder)
    particle_typeid = [base_type] * N + [anchor_type] * N + [binder_type] * N

    strand = np.arange(N)
    bond_groups = np.column_stack([N + strand, 2 * N + strand])
    angle_groups = np.column_stack([strand, N + strand, 2 * N + strand])

    new_mol_specs = dict(
        bond_typeid=[mol_specs["bond_type"]] * N,
        bond_groups=bond_groups.tolist(),
        angle_typeid=[mol_specs["angle_type"]] * N,
        angle_groups=angle_groups.tolist(),
        particle_typeid=particle_typeid,
        particle_positions=particle_positions.tolist()
    )
    return new_mol_specs


def random_sequential_xy(N, size, min_sep, rng, tries_per_point=1000):
    """Place N points uniformly in a periodic rectangle, none closer than min_sep.

    Candidates are drawn one at a time and kept if no kept point lies within min_sep
    (minimum image over the rectangle); a cell list of side >= min_sep limits each check
    to the surrounding cells.

    N (int): number of points.
    size (ndarray): (2,) rectangle side lengths, centred on the origin.
    min_sep (float): smallest allowed distance between points.
    rng (numpy.random.Generator): source of the candidate positions.
    tries_per_point (int): candidates drawn per point on average before giving up.
    Returns an (N, 2) array, or None if the points do not fit.
    """
    ncell = np.maximum((size // min_sep).astype(int), 1)
    cell_size = size / ncell
    neighbours = {(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    cells = {}
    xy = np.empty((N, 2))
    placed, tries = 0, 0
    while placed < N:
        if tries >= tries_per_point * N:
            return None
        tries += 1
        p = (rng.random(2) - 0.5) * size
        c = ((p + size / 2) // cell_size).astype(int) % ncell
        near = [k for di, dj in neighbours
                for k in cells.get(((c[0] + di) % ncell[0], (c[1] + dj) % ncell[1]), ())]
        if near:
            d = xy[near] - p
            d -= size * np.round(d / size)
            if np.min(np.hypot(d[:, 0], d[:, 1])) < min_sep:
                continue
        cells.setdefault((c[0], c[1]), []).append(placed)
        xy[placed] = p
        placed += 1
    return xy
