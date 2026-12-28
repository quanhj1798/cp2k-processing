#!/usr/bin/env -S nix develop ./plotting --command python3
import matplotlib.pyplot
import pandas

import style


style.apply_style()

INPUT_DATA_PATH = 'opt.csv'
OUTPUT_FIGURE_PATH = 'figure_opt.pdf'
MAXIMUM_ENERGY_DIFFERENCE = 0.002
MAXIMUM_GRADIENT = 0.001

# 加载数据
data_frame_opt = pandas.read_csv(INPUT_DATA_PATH)
first_step = data_frame_opt['step'].iloc[0]
last_step = data_frame_opt['step'].iloc[-1]

# 绘图
figure, (energy_panel, gradient_panel) = matplotlib.pyplot.subplots(
    nrows=2,
    gridspec_kw={'height_ratios': [1, 1], 'hspace': 0},
    sharex=True,
)
energy_panel.set_xlim(left=first_step, right=last_step)
energy_panel.set_ylim(bottom=0.0, top=MAXIMUM_ENERGY_DIFFERENCE)
gradient_panel.set_ylim(bottom=0.0, top=MAXIMUM_GRADIENT)
gradient_panel.set_xticks([first_step, last_step])
energy_panel.set_yticks([0.0, MAXIMUM_ENERGY_DIFFERENCE])
gradient_panel.set_yticks([0.0, MAXIMUM_GRADIENT])

energy_panel.tick_params(bottom=False, labelbottom=False)
gradient_panel.tick_params(
    left=False,
    labelleft=False,
    right=True,
    labelright=True,
)

energy_panel.plot(
    data_frame_opt['step'],
    data_frame_opt['energy_difference'],
    linestyle='solid',
    linewidth=1.5,
    color=style.ColorPalette.black,
)
gradient_panel.plot(
    data_frame_opt['step'],
    data_frame_opt['root_mean_square_gradient'],
    linestyle='solid',
    linewidth=1.5,
    color=style.ColorPalette.black,
)

# 标注
gradient_panel.yaxis.set_label_position('right')
energy_panel.set_ylabel(r'$\Delta E$ (\unit{\hartree})')
gradient_panel.set_xlabel(r'Optimization step')
gradient_panel.set_ylabel(r'RMS gradient (\unit{\hartree\per\bohr})')

# 保存图像
figure.savefig(OUTPUT_FIGURE_PATH)
