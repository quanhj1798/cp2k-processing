#!/usr/bin/env -S nix develop ./plotting --command python3
import matplotlib.pyplot
import matplotlib.ticker
import pandas

import style


style.apply_style()

INPUT_DATA_PATH = 'npt.csv'
OUTPUT_THERMODYNAMICS_FIGURE_PATH = 'figure_npt_thermodynamics.pdf'
OUTPUT_DENSITY_FIGURE_PATH = 'figure_npt_density.pdf'
TARGET_TEMPERATURE = 330.0
TEMPERATURE_LOWER_LIMIT = 230.0
TEMPERATURE_UPPER_LIMIT = 430.0
ENERGY_DRIFT_MARGIN_FACTOR = 1.1
TARGET_PRESSURE = 1.0
PRESSURE_LOWER_LIMIT = -20000.0
PRESSURE_UPPER_LIMIT = 20000.0
DENSITY_LOWER_LIMIT = 0.5
DENSITY_UPPER_LIMIT = 1.5

# 加载数据
data_frame_npt = pandas.read_csv(INPUT_DATA_PATH)
last_time = data_frame_npt['time'].iloc[-1]
energy_drift_limit = (
    data_frame_npt['energy_drift'].abs().max() * ENERGY_DRIFT_MARGIN_FACTOR
)

# 绘制温度与能量漂移图
figure_thermodynamics, (temperature_panel, energy_panel) = (
    matplotlib.pyplot.subplots(
        nrows=2,
        gridspec_kw={'height_ratios': [1, 1], 'hspace': 0},
        sharex=True,
    )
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
    data_frame_npt['time'],
    data_frame_npt['temperature'],
    linestyle='solid',
    linewidth=0.6,
    color=style.ColorPalette.black,
)
energy_panel.plot(
    data_frame_npt['time'],
    data_frame_npt['energy_drift'],
    linestyle='solid',
    linewidth=0.6,
    color=style.ColorPalette.black,
)

# 标注温度与能量漂移图
energy_panel.yaxis.set_label_position('right')
temperature_panel.set_ylabel(r'Temperature (\unit{\kelvin})')
energy_panel.set_xlabel(r'Time (\unit{\femto\second})')
energy_panel.set_ylabel(r'$\Delta E$ (\unit{\hartree})')

# 绘制压强与密度演化图
figure_density, (pressure_panel, density_panel) = (
    matplotlib.pyplot.subplots(
        nrows=2,
        gridspec_kw={'height_ratios': [1, 1], 'hspace': 0},
        sharex=True,
    )
)
pressure_panel.set_xlim(left=0.0, right=last_time)
pressure_panel.set_ylim(
    bottom=PRESSURE_LOWER_LIMIT,
    top=PRESSURE_UPPER_LIMIT,
)
density_panel.set_ylim(bottom=DENSITY_LOWER_LIMIT, top=DENSITY_UPPER_LIMIT)
density_panel.set_xticks([0.0, last_time])
pressure_panel.set_yticks([PRESSURE_LOWER_LIMIT, PRESSURE_UPPER_LIMIT])
density_panel.set_yticks([DENSITY_LOWER_LIMIT, DENSITY_UPPER_LIMIT])
pressure_panel.yaxis.set_major_formatter(
    matplotlib.ticker.StrMethodFormatter(r'${x:+.0f}$')
)

pressure_panel.tick_params(bottom=False, labelbottom=False)
density_panel.tick_params(
    left=False,
    labelleft=False,
    right=True,
    labelright=True,
)

pressure_panel.axhline(
    y=TARGET_PRESSURE,
    linestyle='dashed',
    linewidth=1.2,
    color=style.ColorPalette.gray,
)
pressure_panel.plot(
    data_frame_npt['time'],
    data_frame_npt['pressure'],
    linestyle='solid',
    linewidth=0.6,
    color=style.ColorPalette.black,
)
density_panel.plot(
    data_frame_npt['time'],
    data_frame_npt['density'],
    linestyle='solid',
    linewidth=1.5,
    color=style.ColorPalette.black,
)

# 标注压强与密度演化图
density_panel.yaxis.set_label_position('right')
pressure_panel.set_ylabel(r'Pressure (\unit{\bar})')
density_panel.set_xlabel(r'Time (\unit{\femto\second})')
density_panel.set_ylabel(r'Density (\unit{\gram\per\centi\meter\cubed})')

# 保存图像
figure_thermodynamics.savefig(OUTPUT_THERMODYNAMICS_FIGURE_PATH)
figure_density.savefig(OUTPUT_DENSITY_FIGURE_PATH)
