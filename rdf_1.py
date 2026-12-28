#!/usr/bin/env -S nix develop ./data_processing --command python3
import pathlib
import sys

import numpy
import pandas
import pymatgen.core
import scipy.signal
import scipy.spatial.distance

import style


FRAME_SLICE = '400:501'
MAXIMUM_DISTANCE = 6.0
DISTANCE_STEP = 0.05
BIN_COUNT = int(round(MAXIMUM_DISTANCE / DISTANCE_STEP))
SELF_DISTANCE_THRESHOLD = 1.0e-8
CENTER_ATOM_SELECTION = 'O'
TARGET_ATOM_SELECTION = 'H'
MINIMUM_PEAK_HEIGHT = 1.0
OUTPUT_DATA_PATH = 'rdf.csv'

# 加载数据
directory_path = pathlib.Path(sys.argv[1])
structure = pymatgen.core.Structure.from_file(
    directory_path / style.CIF_FILE_NAME
)
trajectory_frames = style.parse_xyz_file(directory_path, FRAME_SLICE)

# 计算径向分布函数与配位数
center_atom_indices = style.resolve_atom_indices(
    structure,
    CENTER_ATOM_SELECTION,
)
target_atom_indices = style.resolve_atom_indices(
    structure,
    TARGET_ATOM_SELECTION,
)
if not center_atom_indices or not target_atom_indices:
    raise ValueError('未在结构中匹配到指定的中心原子或目标原子。')

lattice_matrix = structure.lattice.matrix
effective_maximum_distance = BIN_COUNT * DISTANCE_STEP
distance_counts = numpy.zeros(BIN_COUNT, dtype=numpy.int64)
for trajectory_frame in trajectory_frames:
    center_positions, expanded_target_positions = (
        style.eliminate_target_periodicity(
            cartesian_positions=trajectory_frame.get_positions(),
            lattice_matrix=lattice_matrix,
            center_atom_indices=center_atom_indices,
            target_atom_indices=target_atom_indices,
        )
    )
    pair_distance_matrix = scipy.spatial.distance.cdist(
        center_positions,
        expanded_target_positions,
    )
    valid_distances = pair_distance_matrix[
        (pair_distance_matrix > SELF_DISTANCE_THRESHOLD)
        & (pair_distance_matrix < effective_maximum_distance)
    ]
    distance_counts += numpy.histogram(
        valid_distances,
        bins=BIN_COUNT,
        range=(0.0, effective_maximum_distance),
    )[0]

mean_shell_counts = distance_counts / (
    len(trajectory_frames) * len(center_atom_indices)
)
distances = (numpy.arange(BIN_COUNT) + 0.5) * DISTANCE_STEP
shell_volumes = (
    4.0
    * numpy.pi
    * DISTANCE_STEP
    * (distances**2 + (DISTANCE_STEP**2) / 12.0)
)
target_number_density = len(target_atom_indices) / structure.volume
radial_distribution = mean_shell_counts / (
    target_number_density * shell_volumes
)
coordination_number = numpy.cumsum(mean_shell_counts)

# 计算溶剂化壳层键长与配位数
peak_indices = scipy.signal.find_peaks(
    radial_distribution,
    height=MINIMUM_PEAK_HEIGHT,
)[0]
if len(peak_indices) >= 1:
    first_peak_index = peak_indices[0]
    first_search_end = peak_indices[1] if len(peak_indices) >= 2 else None
    first_valley_index = (
        numpy.argmin(radial_distribution[first_peak_index:first_search_end])
        + first_peak_index
    )
    print(f'第一壳层键长: {distances[first_peak_index]:.2f} Angstrom')
    print(f'第一壳层配位数: {coordination_number[first_valley_index]:.2f}')
if len(peak_indices) >= 2:
    second_peak_index = peak_indices[1]
    second_search_end = peak_indices[2] if len(peak_indices) >= 3 else None
    second_valley_index = (
        numpy.argmin(radial_distribution[second_peak_index:second_search_end])
        + second_peak_index
    )
    second_coordination_number = (
        coordination_number[second_valley_index]
        - coordination_number[first_valley_index]
    )
    print(f'第二壳层键长: {distances[second_peak_index]:.2f} Angstrom')
    print(f'第二壳层配位数: {second_coordination_number:.2f}')

# 保存数据
data_frame_rdf = pandas.DataFrame({
    'distance': distances,
    'radial_distribution': radial_distribution,
    'coordination_number': coordination_number,
})
data_frame_rdf.to_csv(OUTPUT_DATA_PATH, index=False)
