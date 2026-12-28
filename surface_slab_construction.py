#!/usr/bin/env -S nix develop ./data_processing --command python3
import pathlib
import sys

import numpy
import pymatgen.core
import pymatgen.core.surface
import pymatgen.io.cif

import style


MILLER_INDEX = (0, 1, 0)
MINIMUM_SLAB_SIZE = 15.0
MINIMUM_VACUUM_SIZE = 35.0
SLAB_TERMINATION_INDEX = 0
SUPERCELL_SCALING_MATRIX = [1, 3, 1]
BOTTOM_COORDINATE_Z = 1.0
OUTPUT_STRUCTURE_PATH = 'structure_slab.cif'

# 加载数据
input_path = pathlib.Path(sys.argv[1])
file_path_structure = (
    input_path / style.CIF_FILE_NAME if input_path.is_dir() else input_path
)
bulk_structure = pymatgen.core.Structure.from_file(file_path_structure)

# 切分晶面并构建表面超胞
slab_generator = pymatgen.core.surface.SlabGenerator(
    initial_structure=bulk_structure,
    miller_index=MILLER_INDEX,
    min_slab_size=MINIMUM_SLAB_SIZE,
    min_vacuum_size=MINIMUM_VACUUM_SIZE,
    center_slab=False,
    primitive=True,
)
slab_structure = slab_generator.get_slabs()[SLAB_TERMINATION_INDEX]

fractional_coordinates_c = slab_structure.frac_coords[:, 2] % 1.0
sorted_coordinates_c = numpy.sort(fractional_coordinates_c)
coordinate_gaps = numpy.diff(
    sorted_coordinates_c,
    append=sorted_coordinates_c[0] + 1.0,
)
maximum_gap_index = int(numpy.argmax(coordinate_gaps))
vacuum_midpoint_c = (
    sorted_coordinates_c[maximum_gap_index]
    + 0.5 * coordinate_gaps[maximum_gap_index]
)
slab_structure.translate_sites(
    indices=range(len(slab_structure)),
    vector=[0.0, 0.0, -vacuum_midpoint_c],
    frac_coords=True,
    to_unit_cell=True,
)

slab_structure = slab_structure.get_orthogonal_c_slab()
slab_structure.translate_sites(
    indices=range(len(slab_structure)),
    vector=[0.0, 0.0, 0.0],
    frac_coords=True,
    to_unit_cell=True,
)
slab_structure.make_supercell(SUPERCELL_SCALING_MATRIX)

minimum_coordinate_z = float(numpy.min(slab_structure.cart_coords[:, 2]))
alignment_shift_z = BOTTOM_COORDINATE_Z - minimum_coordinate_z
slab_structure.translate_sites(
    indices=range(len(slab_structure)),
    vector=[0.0, 0.0, alignment_shift_z],
    frac_coords=False,
    to_unit_cell=False,
)

# 保存结构
slab_structure.sort()
pymatgen.io.cif.CifWriter(slab_structure).write_file(OUTPUT_STRUCTURE_PATH)
