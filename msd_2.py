#!/usr/bin/env -S nix develop ./plotting --command python3
import matplotlib.pyplot
import pandas

import style


style.apply_style()

INPUT_DATA_PATH = 'msd.csv'
OUTPUT_FIGURE_PATH = 'figure_msd.pdf'
MAXIMUM_DISPLACEMENT = 1.0e-16
CURVE_LABELS = [
    r'\ce{H}',
    r'\ce{O}',
]

# 加载数据
data_frame_msd = pandas.read_csv(INPUT_DATA_PATH)
last_time = data_frame_msd['time'].iloc[-1]

# 绘图
figure, displacement_panel = matplotlib.pyplot.subplots()
displacement_panel.set_xlim(left=0.0, right=last_time)
displacement_panel.set_ylim(bottom=0.0, top=MAXIMUM_DISPLACEMENT)
displacement_panel.set_xticks([0.0, last_time])
displacement_panel.set_yticks([0.0, MAXIMUM_DISPLACEMENT])

displacement_panel.plot(
    data_frame_msd['time'],
    data_frame_msd['displacement_1'],
    linestyle='solid',
    linewidth=1.5,
    color=style.ColorPalette.blue,
    label=CURVE_LABELS[0],
)
displacement_panel.plot(
    data_frame_msd['time'],
    data_frame_msd['displacement_2'],
    linestyle='solid',
    linewidth=1.5,
    color=style.ColorPalette.orange,
    label=CURVE_LABELS[1],
)

# 标注
displacement_panel.set_xlabel(r'Time (\unit{\femto\second})')
displacement_panel.set_ylabel(
    r'Mean squared displacement (\unit{\centi\meter\squared})'
)
if any(CURVE_LABELS):
    displacement_panel.legend(frameon=False)

# 保存图像
figure.savefig(OUTPUT_FIGURE_PATH)
