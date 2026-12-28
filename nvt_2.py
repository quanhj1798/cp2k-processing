#!/usr/bin/env -S nix develop ./plotting --command python3
import matplotlib.pyplot
import matplotlib.ticker
import pandas

import style


style.apply_style()

INPUT_DATA_PATH = 'nvt.csv'
OUTPUT_FIGURE_PATH = 'figure_nvt.pdf'
TARGET_TEMPERATURE = 330.0
TEMPERATURE_LOWER_LIMIT = 230.0
TEMPERATURE_UPPER_LIMIT = 430.0
ENERGY_DRIFT_MARGIN_FACTOR = 1.1

# 加载数据
data_frame_nvt = pandas.read_csv(INPUT_DATA_PATH)
last_time = data_frame_nvt['time'].iloc[-1]
energy_drift_limit = (
    data_frame_nvt['energy_drift'].abs().max() * ENERGY_DRIFT_MARGIN_FACTOR
)

# 绘图
figure, (temperature_panel, energy_panel) = matplotlib.pyplot.subplots(
    nrows=2,
    gridspec_kw={'height_ratios': [1, 1], 'hspace': 0},
    sharex=True,
)
temperature_panel.set_xlim(left=0.0, right=last_time)
temperature_panel.set_ylim(
    bottom=TEMPERATURE_LOWER_LIMIT,
    top=TEMPERATURE_UPPER_LIMIT,
)
energy_panel.set_ylim(bottom=-energy_drift_limit, top=energy_drift_limit)
energy_panel.set_xticks([0.0, last_time])
temperature_panel.set_yticks(
    [TEMPERATURE_LOWER_LIMIT, TEMPERATURE_UPPER_LIMIT]
)
energy_panel.set_yticks([-energy_drift_limit, energy_drift_limit])
energy_panel.yaxis.set_major_formatter(
    matplotlib.ticker.StrMethodFormatter(r'${x:+.3f}$')
)

temperature_panel.tick_params(bottom=False, labelbottom=False)
energy_panel.tick_params(
    left=False,
    labelleft=False,
    right=True,
    labelright=True,
)

temperature_panel.axhline(
    y=TARGET_TEMPERATURE,
    linestyle='dashed',
    linewidth=1.2,
    color=style.ColorPalette.gray,
)
energy_panel.axhline(
    y=0.0,
    linestyle='dashed',
    linewidth=1.2,
    color=style.ColorPalette.gray,
)
temperature_panel.plot(
    data_frame_nvt['time'],
    data_frame_nvt['temperature'],
    linestyle='solid',
    linewidth=0.6,
    color=style.ColorPalette.black,
)
energy_panel.plot(
    data_frame_nvt['time'],
    data_frame_nvt['energy_drift'],
    linestyle='solid',
    linewidth=0.6,
    color=style.ColorPalette.black,
)

# 标注
energy_panel.yaxis.set_label_position('right')
temperature_panel.set_ylabel(r'Temperature (\unit{\kelvin})')
energy_panel.set_xlabel(r'Time (\unit{\femto\second})')
energy_panel.set_ylabel(r'$\Delta E$ (\unit{\hartree})')

# 保存图像
figure.savefig(OUTPUT_FIGURE_PATH)
