#!/usr/bin/env -S nix develop ./data_processing --command python3
import sys

import numpy
import pymatgen.core
import pymatgen.io.cif


WATER_SUPERCELL_SCALING = [2, 2, 2]
SOLVENT_BOX_LENGTH_A = 15.6
SOLVENT_BOX_LENGTH_B = 15.6
SOLVENT_BOX_LENGTH_C = 15.6
SOLVENT_BOX_ANGLE_ALPHA = 90.0
SOLVENT_BOX_ANGLE_BETA = 90.0
SOLVENT_BOX_ANGLE_GAMMA = 90.0
TARGET_ORIGIN = [0.0, 0.0, 0.0]
COLLISION_THRESHOLD = 1.4
INTRAMOLECULAR_BOND_CUTOFF = 1.3
OUTPUT_STRUCTURE_PATH = 'structure_solvated.cif'

# 加载数据
file_path_substrate = sys.argv[1]
file_path_water_box = sys.argv[2]
structure = pymatgen.core.Structure.from_file(file_path_substrate)
water_box = pymatgen.core.Structure.from_file(file_path_water_box)
water_box.make_supercell(WATER_SUPERCELL_SCALING)

# 裁剪溶剂盒并执行碰撞填充
solvent_lattice = pymatgen.core.Lattice.from_parameters(
    a=SOLVENT_BOX_LENGTH_A,
    b=SOLVENT_BOX_LENGTH_B,
    c=SOLVENT_BOX_LENGTH_C,
    alpha=SOLVENT_BOX_ANGLE_ALPHA,
    beta=SOLVENT_BOX_ANGLE_BETA,
    gamma=SOLVENT_BOX_ANGLE_GAMMA,
)
solvent_box_center = 0.5 * numpy.sum(solvent_lattice.matrix, axis=0)
water_box_center = numpy.mean(water_box.cart_coords, axis=0)
alignment_shift = solvent_box_center - water_box_center
total_shift = alignment_shift + numpy.asarray(TARGET_ORIGIN, dtype=float)

added_water_count = 0
skipped_collision_count = 0
for site in water_box:
    if site.specie.symbol != 'O':
        continue
    shifted_oxygen_position = site.coords + alignment_shift
    fractional_oxygen = solvent_lattice.get_fractional_coords(
        shifted_oxygen_position
    )
    if not numpy.all((fractional_oxygen >= 0.0) & (fractional_oxygen < 1.0)):
        continue

    neighbor_sites = water_box.get_neighbors(
        site=site,
        r=INTRAMOLECULAR_BOND_CUTOFF,
    )
    hydrogen_neighbors = sorted(
        [
            neighbor_site
            for neighbor_site in neighbor_sites
            if neighbor_site.specie.symbol == 'H'
        ],
        key=lambda neighbor_site: neighbor_site.nn_distance,
    )
    if len(hydrogen_neighbors) < 2:
        continue

    water_positions = [
        site.coords + total_shift,
        hydrogen_neighbors[0].coords + total_shift,
        hydrogen_neighbors[1].coords + total_shift,
    ]
    has_collision = any(
        structure.get_sites_in_sphere(
            pt=atom_position,
            r=COLLISION_THRESHOLD,
        )
        for atom_position in water_positions
    )
    if has_collision:
        skipped_collision_count += 1
        continue

    for atom_symbol, atom_position in zip(('O', 'H', 'H'), water_positions):
        structure.append(
            species=atom_symbol,
            coords=atom_position,
            coords_are_cartesian=True,
        )
    added_water_count += 1

print(
    f'成功填充水分子数: {added_water_count}，'
    f'碰撞剔除数: {skipped_collision_count}'
)

# 保存结构
structure.sort()
pymatgen.io.cif.CifWriter(structure).write_file(OUTPUT_STRUCTURE_PATH)
