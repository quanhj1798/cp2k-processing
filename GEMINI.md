# CP2K 第一性原理计算数据处理与绘图项目工作流规范

本规范基于全局工作流与编码边界规范（全语义无缩写命名、PEP 8 79 字符行宽与大小写命名约定、Nix 声明式依赖与非沙箱终端执行），针对本项目已定型的三环境隔离架构、晶体与溶剂化建模、轨迹与日志后处理及出版级科研绘图范式作项目级锁定。

## 1. 三 Nix 环境隔离架构、输入模板与目录边界
- **子环境职责与依赖隔离**：本项目不依赖外层目录的名称与存放位置，但严格依赖根目录下的三个独立 Nix 环境子目录；项目根目录**严禁新建 `flake.nix`**，亦不得合并独立环境或擅自更改、统一各环境的 `nixpkgs` 频道与 `flake.lock`：
  - **`./cp2k/`（第一性原理计算环境与输入模板）**：封装 `cp2k`（含配套 OpenMPI 运行时）可执行程序，并在 `./cp2k/inp/` 下统一存放标准化原生输入模板（如 `inp_CELL_PBE`、`inp_CELL_r2SCAN`、`inp_NPT`、`inp_NVT`、`inp_SCF`、`inp_VIB`，统一锁定标准计算输入输出文件名如 `inp`、`out`、`structure.cif`、`MD-1.ener`、`MD-pos-1.xyz`）。
  - **`./data_processing/`（晶体建模与轨迹后处理环境）**：封装 `ase`、`numpy`、`pandas`、`scipy`、`pymatgen-core`（本地源码构建）、`pymatgen`（本地源码构建）及标准库高精度计算模块，专职晶体结构转换、固定原子筛选、显式溶剂化填充、轨迹与日志解析及统计计算。
  - **`./plotting/`（科研绘图与 LaTeX 排版环境）**：封装 `pandas`、`matplotlib` 与 `texliveFull`（LaTeX 渲染引擎），专职读取整洁 `.csv` 中间数据并静默生成出版级 `.pdf` 矢量图。
- **环境与模块同源内聚**：所有复用模块必须按依赖归属存放在对应的 Nix 环境子目录内（各环境 `flake.nix` 已通过 `shellHook` 将自身目录注入 `PYTHONPATH`）：
  - **`./data_processing/style.py`**：集中封装标准文件名常量、`PhysicalConstant` 物理常数、`AtomTemplate` / `MoleculeTemplate` 原子与刚性分子几何模板（以原点 `[0, 0, 0]` 为定位锚点）、`apply_style()` 十进制精度初始化、CP2K 通用日志与轨迹解析函数（`parse_md_out_file`、`parse_opt_out_file`、`parse_ener_file`、`parse_xyz_file`），以及跨脚本复用的几何建模与统计计算函数（`resolve_atom_indices`、`eliminate_target_periodicity`、`calculate_mean_squared_displacement`、`rotate_molecule_randomly`、`append_molecule_at_fractional_coordinates`、`hydrogenate_crystal_water`）。
  - **`./plotting/style.py`**：集中封装 `ColorPalette` 调色板与 `apply_style()` 全局出版级绘图样式。
  - **禁止跨环境共享**：**严禁**在项目根目录新建 `utils/`、`src/`、`common/` 等跨环境共享目录，**严禁**跨环境导入模块。
- **根目录执行前提**：所有顶层入口脚本统一存放在项目根目录；由于 Shebang 与 `PYTHONPATH` 均依赖相对于项目根目录的路径解析，**所有脚本运行与终端命令必须在项目根目录执行**，不得切换工作目录。
- **核心文件变更确认**：修改 `./cp2k/flake.*`、`./data_processing/flake.*`、`./plotting/flake.*` 或跨脚本公共复用模块 `./data_processing/style.py`、`./plotting/style.py`，以及删除任何现有文件前，必须先说明改动原因并等待确认。

## 2. 脚本分类、命名与两阶段解耦范式
- **文件命名与无缩写边界**：“严禁使用缩写”的硬约束**仅适用于代码内部标识符（变量名、函数名、类名与 LaTeX 自定义宏）及 `.csv` 数据表列名**；顶层脚本文件名、中间 `.csv` 数据文件名与导出 `.pdf` 图像文件名统一采用英文小写 `snake_case`，允许直接使用模拟方法或物理量的领域通用简写（如 `opt_1.py`、`npt_1.py`、`nvt_1.py`、`rdf_1.py`、`msd_1.py`、`opt.csv`、`figure_opt.pdf`、`figure_npt_density.pdf`）或全称命名。
- **入口脚本与复用模块分离**：
  - **入口脚本**（位于项目根目录、直接运行以执行建模、计算或绘图的顶层脚本）：首行必须添加 `#!/usr/bin/env -S nix develop <对应环境子目录> --command python3`（路径为 `./data_processing` 或 `./plotting`），并赋予可执行权限（`chmod +x`）。
  - **复用模块**（位于环境子目录内、封装类/函数/常量/样式或数据模板仅供 `import` 的文件，如 `style.py`）：**严禁**添加 Shebang 与可执行权限（保持 `0644`）；保持纯粹的声明式定义，无 `print` 等终端输出或文件读写、图像导出、耗时计算等顶层副作用。
- **两阶段解耦（后处理计算与绘图）**：同时包含轨迹/日志后处理计算与科研出图的任务（如 `opt`、`nvt`、`npt`、`rdf`、`msd`），严格拆分为两个独立阶段，仅通过标准 `.csv` 中间文件（`index=False`）衔接：
  - **阶段一（`<任务名>_1.py`，数据提取与统计计算）**：Shebang 固定指向 `./data_processing`。统一通过 `sys.argv[1]` 接收单个计算目录路径（如 `./opt_1.py cp2k`、`./npt_1.py cp2k`），结合 `style` 中的标准文件名常量与公共解析函数读取数据（对续算重复步统一按 `step` 保留最后一次记录去重），完成统计后导出全语义列名的 `<任务名>.csv`，**绝不混入绘图逻辑**。
  - **阶段二（`<任务名>_2.py`，科研出图）**：Shebang 固定指向 `./plotting`。**仅**通过 `pandas.read_csv()` 读取阶段一生成的 `.csv` 进行绘图与标注，直接静默导出矢量 `.pdf`（命名为 `figure_<任务或物理量>.pdf`），不调用 `matplotlib.pyplot.show()` 等交互式弹窗预览。
- **单阶段独立脚本**：仅涉及结构格式转换、固定原子筛选或显式溶剂化填充等不产学科研统计图的单阶段建模任务（如 `xyz_to_structure.py`、`fixed_atoms_selection.py`、`solvent_environment_construction.py`），直接使用 `./data_processing` 的 Shebang 独立成文，按各自输入需求通过命令行参数接收结构/轨迹文件或计算目录路径，**无需强行拆分为 `_1` 与 `_2`**；同理，直接读取现成标准 `.csv` 的纯绘图任务可直接使用 `./plotting` 的 Shebang 独立成文。

## 3. 脚本内部结构与编码特化约定
- **导入分段与初始化空行**：严格按“标准库（如 `decimal`、`pathlib`、`statistics`、`sys`）→ 第三方库（`ase.*`、`matplotlib.*`、`numpy`、`pandas`、`pymatgen.*`、`scipy.*`）→ 本地环境模块（`style`）”分段排列，段间按字母序组织并空 1 行；导入块结束后空 **2 行**（需十进制高精度运算的后处理脚本与所有绘图脚本均在此处紧接调用 `style.apply_style()`；若含局部辅助函数，按 PEP 8 置于主逻辑前并以双空行分隔）。
- **扁平化中文语义区块**：入口脚本主体采用线性扁平结构（无需冗余的 `if __name__ == '__main__':` 包装），统一使用顶层中文注释按序划分逻辑区块：
  - **阶段一与单阶段建模区块**：`# 加载数据` → `# 计算<具体对象>`（建模脚本按具体几何操作写为 `# 构建结构`、`# 筛选固定原子`、`# 裁剪溶剂盒并执行碰撞填充` 等）→ `# 保存数据` / `# 保存结构`。
  - **阶段二区块**：`# 加载数据` → `# 绘图`（多独立图写为 `# 绘制<具体对象>`）→ `# 标注`（多独立图写为 `# 标注<具体对象>`，无标注可省）→ `# 保存图像`。
- **全语义标识符、CP2K 专有名词与 PEP 8 大小写分工**：
  - 严禁使用 `fig`、`ax`、`df`、`arr`、`idx` 等随意编程简写；**CP2K 领域专有名词与标准任务/文件类型词**（如 `ener`、`cif`、`xyz`、`wfn`、`inp`、`out`、`scf`、`md`、`opt`、`nvt`、`npt`、`rdf`、`msd`）属于本项目标准术语，允许直接在函数名、变量名与常量名中使用（如 `parse_opt_out_file`、`parse_md_out_file`、`data_frame_opt`、`CIF_FILE_NAME`）。
  - 运行期普通变量与函数统一采用全小写 `snake_case`（如 `structure`、`water_box`、`data_frame_npt`、`trajectory_frames`），顶层物理常数与固定配置参数严格采用全大写 `UPPER_SNAKE_CASE`（如 `TARGET_TEMPERATURE`、`COLLISION_THRESHOLD`、`MAXIMUM_GRADIENT`），类名采用首字母大写驼峰 `PascalCase`；多组平行数据列统一采用 `<物理量>_<序号>`（从 `1` 起始，如 `displacement_1`、`displacement_2`）。
  - 画布与子图坐标轴统一解包为 `figure` 与 `<业务语义>_panel`（如单轴图 `figure, displacement_panel = matplotlib.pyplot.subplots()`；上下紧贴联图 `figure, (energy_panel, gradient_panel)`、`figure, (temperature_panel, energy_panel)`；双纵轴联图 `figure, distribution_panel` 配合 `coordination_panel = distribution_panel.twinx()`）。
- **高精度计算与 CP2K 物理常数同源**：
  - **CP2K 内置常数对齐**：物理常数与单位转换因子统一收归 `./data_processing/style.py` 的 `PhysicalConstant` 类集中维护（与 `./cp2k` 环境中 `cp2k.psmp` 内置的 `PHYSCON` 精确字面量及精确量纲阶对齐），严禁在各脚本中散落硬编码近似浮点值。
  - **`decimal` 十进制精确运算**：在热力学与结构优化日志解析、相对能量差与能量漂移（大数相减）、晶胞密度换算等标量/序列后处理计算中，统一通过 `style.apply_style()` 初始化 28 位精度上下文（`DECIMAL_PRECISION = 28`），直接从原始文本字符串构造 `decimal.Decimal` 以彻底消除二进制浮点舍入噪声（大规模三维原子坐标、距离矩阵与直方图统计仍采用 `numpy` / `scipy` 向量化运算）。
- **静态出图与终端验证**：所有绘图脚本均采用非交互式静态导出模式，在项目根目录直接运行 `./<脚本名>`（或 `nix develop ./plotting --command python3 <脚本名>`）即可静默导出 `.pdf` 并退出，**严禁在脚本中添加 `matplotlib.pyplot.show()`、`ion()` 或 `pause()` 等交互弹窗阻塞调用**。

## 4. 绘图视觉规范与 LaTeX 排版红线
- **全局样式与极简双端点刻度基准**：
  - 所有绘图入口脚本必须在绘图前 `import style` 并调用 `style.apply_style()`（预设 `4 × 3` 英寸画布、`figure.autolayout: True`、`600 dpi`、灰色 `1 pt` 轴框与刻度、黑色 `10 pt` 刻度值、`12 pt` Helvetica 与 `newtxsf` 无衬线数学字体）；不得擅自覆盖全局字体配置或开启网格线。
  - 统一通过 `set_xlim` / `set_ylim` 显式锁定坐标范围（优先由顶层配置常量或对称漂移包络控制），并通过 `set_xticks` / `set_yticks` **仅保留首尾双端点主刻度**（如 `[0.0, last_time]`、`[first_step, last_step]`、`[0.0, MAXIMUM_...]`）；正负对称波动量（如能量漂移、压强波动）采用 `StrMethodFormatter(r'${x:+.3f}$')` 或 `r'${x:+.0f}$'` 显式带正负号，非负物理量直接采用默认无正号刻度。
- **统一调色板与视觉惯例**：所有线条与标注元素**必须**显式从 `style.ColorPalette` 选取（可用属性：`black`、`white`、`gray`、`green`、`green_dark`、`blue`、`blue_dark`、`orange`、`orange_dark`、`purple`、`purple_bright`），严禁硬编码色值或依赖 Matplotlib 默认配色循环：
  - **单序列演化、多曲线对比与双纵轴搭配**：常规单序列曲线统一采用 `black`（高频分子动力学振荡轨迹 `linewidth=0.6`，平滑演化曲线如密度、优化能量与梯度 `linewidth=1.5`）；多组平行对比曲线优先依次使用 `blue`、`orange`、`purple`（`linestyle='solid', linewidth=1.5`），图例统一关闭外框（`legend(frameon=False)`）；同图双纵轴（如 $g(r)$ 与 $n(r)$）主曲线采用彩色实线（`orange`, `linewidth=1.5`）、右轴累积曲线采用黑色虚线（`black`, `linestyle='dashed', linewidth=1.5`）。
  - **上下共享横轴联图**（如温度/能量漂移、压强/密度、优化能量/梯度）：采用 `nrows=2, gridspec_kw={'height_ratios': [1, 1], 'hspace': 0}, sharex=True` 紧贴排布，上子图关闭底轴刻度与底标签，下子图将纵轴刻度与轴标签移至右侧（`yaxis.set_label_position('right')`，保持默认纵向旋转朝向，不额外设置 `rotation=270`）；目标温度、目标压强、零线及 $g(r)=1$ 等辅助基准线统一采用灰色虚线（`linestyle='dashed', linewidth=1.2, color=style.ColorPalette.gray`）。
- **LaTeX 语法与宏白名单（严格对齐 `plotting/style.py`）**：
  - 全局已启用 `text.usetex: True` 并预载 `amsmath`、`newtxsf`、`bm`、`mhchem`（v4）与 `siunitx`，所有坐标轴标签、图例与标注文本必须使用原始字符串（`r'...'` 或 `rf'...'`）。
  - **轴标签句式**：统一采用 `Physical quantity (\unit{...})`（仅句首字母大写，括号前空一格；无量纲或步数轴如 `Optimization step`、`$g(r)$`、`$n(r)$` 直接书写名称）。
  - **物理量、单位与化学式**：数值带单位统一使用 `\qty{...}{...}`，纯单位使用 `\unit{...}`，化学式、化学键与离子团簇统一使用 `\ce{...}`（如 `\ce{H}`、`\ce{O}`、`\ce{V-O}`）。
  - **预定义扩展宏边界**：除 `siunitx` 标准内置单位宏外，`plotting/style.py` 当前**仅**额外声明了 `\angstrom`（Å）、`\hartree`（$E_{\mathrm{h}}$）、`\bohr`（$a_0$）、`\gforce`（$g$）四个单位宏；严禁在脚本中调用未在 `style.py` 声明的自定义宏。
