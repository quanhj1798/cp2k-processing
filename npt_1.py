#!/usr/bin/env -S nix develop ./data_processing --command python3
import decimal
import pathlib
import sys

import pymatgen.core

import style


style.apply_style()

BASELINE_START_INDEX = 8000
BASELINE_END_INDEX = 10001
SAMPLING_TIME_START = decimal.Decimal('4000.0')
SAMPLING_TIME_END = decimal.Decimal('5000.0')
TRAJECTORY_STRIDE = 20
DENSITY_TOLERANCE = decimal.Decimal('0.01')
TARGET_PRESSURE = decimal.Decimal('1.0')
CIF_FILE_NAME = 'structure.cif'
EXPORTED_COLUMNS = [
    'step',
    'time',
    'temperature',
    'energy_drift',
    'pressure',
    'density',
    'cell_length_a',
    'cell_length_b',
    'cell_length_c',
]
OUTPUT_DATA_PATH = 'npt.csv'

# 加载数据
directory_path = pathlib.Path(sys.argv[1])
structure = pymatgen.core.Structure.from_file(directory_path / CIF_FILE_NAME)
data_frame_ener = style.parse_ener_file(directory_path)
data_frame_out = style.parse_md_out_file(directory_path)

# 计算能量漂移与晶胞密度
baseline_slice = data_frame_ener['conserved_quantity'].iloc[
    BASELINE_START_INDEX:BASELINE_END_INDEX
]
reference_energy = baseline_slice.sum() / len(baseline_slice)
data_frame_ener['energy_drift'] = (
    data_frame_ener['conserved_quantity'] - reference_energy
)

data_frame_npt = data_frame_ener.merge(data_frame_out, on='step')

total_molecular_mass = decimal.Decimal(
    str(float(structure.composition.weight))
)
mass_conversion_constant = (
    style.PhysicalConstant.atomic_mass_to_density * total_molecular_mass
)
data_frame_npt['density'] = (
    mass_conversion_constant / data_frame_npt['cell_volume']
)

# 计算平衡代表性结构帧
window_data = data_frame_npt[
    data_frame_npt['time'].between(SAMPLING_TIME_START, SAMPLING_TIME_END)
]
if not window_data.empty:
    mean_window_density = window_data['density'].sum() / len(window_data)
    candidate_data = window_data[
        (window_data['step'] % TRAJECTORY_STRIDE == 0)
        & (
            (window_data['density'] - mean_window_density).abs()
            <= DENSITY_TOLERANCE
        )
    ]
    if not candidate_data.empty:
        selected_index = (
            (candidate_data['pressure'] - TARGET_PRESSURE).abs().idxmin()
        )
        selected_row = candidate_data.loc[selected_index]
        print(f"代表帧步数: {selected_row['step']}")
        print(f"对应压强:   {selected_row['pressure']} bar")
        print(f"对应密度:   {selected_row['density']} g/cm^3")
        print(
            f"晶胞边长:   {selected_row['cell_length_a']}, "
            f"{selected_row['cell_length_b']}, "
            f"{selected_row['cell_length_c']} Angstrom"
        )

# 保存数据
data_frame_npt[EXPORTED_COLUMNS].to_csv(OUTPUT_DATA_PATH, index=False)
