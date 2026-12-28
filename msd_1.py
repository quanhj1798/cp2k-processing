#!/usr/bin/env -S nix develop ./data_processing --command python3
import pathlib
import sys

import numpy
import pandas
import pymatgen.core

import style


FRAME_SLICE = '0:501'
FIRST_GROUP_SELECTION = 'H'
SECOND_GROUP_SELECTION = 'O'
OUTPUT_DATA_PATH = 'msd.csv'

# 加载数据
directory_path = pathlib.Path(sys.argv[1])
structure = pymatgen.core.Structure.from_file(
    directory_path / style.CIF_FILE_NAME
)
trajectory_frames = style.parse_xyz_file(directory_path, FRAME_SLICE)
if len(trajectory_frames) == 0:
    raise ValueError('未在指定帧切片范围内读取到轨迹帧。')

# 计算均方位移
first_group_indices = style.resolve_atom_indices(
    structure,
    FIRST_GROUP_SELECTION,
)
second_group_indices = style.resolve_atom_indices(
    structure,
    SECOND_GROUP_SELECTION,
)

displacement_1 = (
    style.calculate_mean_squared_displacement(
        trajectory_frames,
        first_group_indices,
    )
    * style.PhysicalConstant.square_angstrom_to_square_centimeter
)
displacement_2 = (
    style.calculate_mean_squared_displacement(
        trajectory_frames,
        second_group_indices,
    )
    * style.PhysicalConstant.square_angstrom_to_square_centimeter
)

initial_time = float(trajectory_frames[0].info['time'])
lag_times = numpy.array([
    float(trajectory_frame.info['time']) - initial_time
    for trajectory_frame in trajectory_frames[:len(displacement_1)]
])

# 保存数据
data_frame_msd = pandas.DataFrame({
    'time': lag_times,
    'displacement_1': displacement_1,
    'displacement_2': displacement_2,
})
data_frame_msd.to_csv(OUTPUT_DATA_PATH, index=False)
