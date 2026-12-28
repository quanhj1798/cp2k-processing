#!/usr/bin/env -S nix develop ./data_processing --command python3
import decimal
import pathlib
import statistics
import sys

import style


style.apply_style()

BASELINE_START_INDEX = 8000
BASELINE_END_INDEX = 10001
ROLLING_WINDOW_SIZE = 10
OUTLIER_THRESHOLD = decimal.Decimal('0.001')
EXPORTED_COLUMNS = [
    'step',
    'time',
    'temperature',
    'energy_drift',
]
OUTPUT_DATA_PATH = 'nvt.csv'

# 加载数据
directory_path = pathlib.Path(sys.argv[1])
data_frame_nvt = style.parse_ener_file(directory_path)

# 计算能量漂移并滤除异常点
baseline_slice = data_frame_nvt['conserved_quantity'].iloc[
    BASELINE_START_INDEX:BASELINE_END_INDEX
]
reference_energy = baseline_slice.sum() / len(baseline_slice)
data_frame_nvt['energy_drift'] = (
    data_frame_nvt['conserved_quantity'] - reference_energy
)

energy_drift_values = data_frame_nvt['energy_drift'].tolist()
total_point_count = len(energy_drift_values)
half_window_size = ROLLING_WINDOW_SIZE // 2
maximum_window_start = max(0, total_point_count - ROLLING_WINDOW_SIZE)

valid_points_mask = []
for point_index, energy_drift_value in enumerate(energy_drift_values):
    window_start = min(
        max(0, point_index - half_window_size),
        maximum_window_start,
    )
    window_end = window_start + ROLLING_WINDOW_SIZE
    rolling_median_value = statistics.median(
        energy_drift_values[window_start:window_end]
    )
    valid_points_mask.append(
        abs(energy_drift_value - rolling_median_value) <= OUTLIER_THRESHOLD
    )

data_frame_filtered = data_frame_nvt[valid_points_mask]
removed_point_count = total_point_count - len(data_frame_filtered)
print(f'滤除异常跳变点数: {removed_point_count}')

# 保存数据
data_frame_filtered[EXPORTED_COLUMNS].to_csv(OUTPUT_DATA_PATH, index=False)
