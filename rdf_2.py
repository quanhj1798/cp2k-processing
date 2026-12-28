#!/usr/bin/env -S nix develop ./plotting --command python3
import matplotlib.pyplot
import pandas

import style


style.apply_style()

INPUT_DATA_PATH = 'rdf.csv'
OUTPUT_FIGURE_PATH = 'figure_rdf.pdf'
MAXIMUM_DISTANCE = 6.0
MAXIMUM_RADIAL_DISTRIBUTION = 40.0
MAXIMUM_COORDINATION_NUMBER = 20.0

# 加载数据
data_frame_rdf = pandas.read_csv(INPUT_DATA_PATH)

# 绘图
figure, distribution_panel = matplotlib.pyplot.subplots()
coordination_panel = distribution_panel.twinx()
distribution_panel.set_xlim(left=0.0, right=MAXIMUM_DISTANCE)
distribution_panel.set_ylim(bottom=0.0, top=MAXIMUM_RADIAL_DISTRIBUTION)
coordination_panel.set_ylim(bottom=0.0, top=MAXIMUM_COORDINATION_NUMBER)
distribution_panel.set_yticks([0.0, MAXIMUM_RADIAL_DISTRIBUTION])
coordination_panel.set_yticks([0.0, MAXIMUM_COORDINATION_NUMBER])

distribution_panel.axhline(
    y=1.0,
    linestyle='dashed',
    linewidth=1.2,
    color=style.ColorPalette.gray,
)
distribution_panel.plot(
    data_frame_rdf['distance'],
    data_frame_rdf['radial_distribution'],
    linestyle='solid',
    linewidth=1.5,
    color=style.ColorPalette.orange,
)
coordination_panel.plot(
    data_frame_rdf['distance'],
    data_frame_rdf['coordination_number'],
    linestyle='dashed',
    linewidth=1.5,
    color=style.ColorPalette.black,
)

# 标注
distribution_panel.set_xlabel(r'Distance $r$ (\unit{\angstrom})')
distribution_panel.set_ylabel(r'$g(r)$')
coordination_panel.set_ylabel(r'$n(r)$')

# 保存图像
figure.savefig(OUTPUT_FIGURE_PATH)
