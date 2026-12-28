#!/usr/bin/env -S nix develop ./data_processing --command python3
import pathlib
import sys

import style


style.apply_style()

EXPORTED_COLUMNS = [
    'step',
    'energy_difference',
    'root_mean_square_gradient',
]
OUTPUT_DATA_PATH = 'opt.csv'

# 加载数据
directory_path = pathlib.Path(sys.argv[1])
data_frame_opt = style.parse_opt_out_file(directory_path)
if data_frame_opt.empty:
    raise ValueError('未在输出文件中提取到优化能量或均方根梯度记录。')

# 计算相对能量
minimum_energy = data_frame_opt['total_energy'].min()
data_frame_opt['energy_difference'] = (
    data_frame_opt['total_energy'] - minimum_energy
)

# 保存数据
data_frame_opt[EXPORTED_COLUMNS].to_csv(OUTPUT_DATA_PATH, index=False)
