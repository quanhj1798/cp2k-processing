#!/usr/bin/env -S nix develop ./data_processing --command python3
import pathlib
import sys

import pymatgen.core
import pymatgen.io.cif

import style


MINIMUM_COORDINATE_Z = 0.0
MAXIMUM_COORDINATE_Z = 4.5
SELECTED_ELEMENTS = ['V']
PREVIEW_SPECIES_SYMBOL = 'Au'
OUTPUT_STRUCTURE_PATH = 'structure_fixed_preview.cif'

# 加载数据
input_path = pathlib.Path(sys.argv[1])
file_path_structure = (
    input_path / style.CIF_FILE_NAME if input_path.is_dir() else input_path
)
structure = pymatgen.core.Structure.from_file(file_path_structure)

# 筛选固定原子
selected_element_set = (
    {SELECTED_ELEMENTS}
    if isinstance(SELECTED_ELEMENTS, str)
    else set(SELECTED_ELEMENTS or [])
)
fixed_site_indices = [
    site_index
    for site_index, site in enumerate(structure)
    if MINIMUM_COORDINATE_Z <= site.coords[2] <= MAXIMUM_COORDINATE_Z
    and (
        not selected_element_set
        or site.specie.symbol in selected_element_set
    )
]
fixed_atom_numbers = [site_index + 1 for site_index in fixed_site_indices]

index_ranges = []
if fixed_atom_numbers:
    range_start = fixed_atom_numbers[0]
    range_end = fixed_atom_numbers[0]
    for atom_number in fixed_atom_numbers[1:]:
        if atom_number == range_end + 1:
            range_end = atom_number
        else:
            index_ranges.append(
                f'{range_start}'
                if range_start == range_end
                else f'{range_start}..{range_end}'
            )
            range_start = atom_number
            range_end = atom_number
    index_ranges.append(
        f'{range_start}'
        if range_start == range_end
        else f'{range_start}..{range_end}'
    )

if index_ranges:
    print(f"LIST {' '.join(index_ranges)}")

# 保存结构
preview_structure = structure.copy()
for site_index in fixed_site_indices:
    preview_structure.replace(site_index, PREVIEW_SPECIES_SYMBOL)
pymatgen.io.cif.CifWriter(preview_structure).write_file(OUTPUT_STRUCTURE_PATH)
