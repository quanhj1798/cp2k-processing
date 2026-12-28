#!/usr/bin/env -S nix develop ./data_processing --command python3
import sys

import ase.io
import pymatgen.core
import pymatgen.io.cif


FRAME_INDEX = -1
LATTICE = [
    [12.56058489,  0.00000000,  0.00000000],
    [ 0.00000000, 12.56058489,  0.00000000],
    [ 0.00000000,  0.00000000, 12.56058489],
]
OUTPUT_STRUCTURE_PATH = 'structure.cif'

# 加载数据
file_path_xyz = sys.argv[1]
atoms = ase.io.read(file_path_xyz, index=FRAME_INDEX)

# 构建结构
lattice = pymatgen.core.Lattice(LATTICE)
structure = pymatgen.core.Structure(
    lattice=lattice,
    species=atoms.get_chemical_symbols(),
    coords=atoms.get_positions(),
    coords_are_cartesian=True,
)

# 保存结构
pymatgen.io.cif.CifWriter(structure).write_file(OUTPUT_STRUCTURE_PATH)
