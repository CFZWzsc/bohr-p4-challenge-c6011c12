# 作品说明：FigSuite 科研系列图素材复用与风格统一技能包

## 好任务

科研论文、学位章节与项目汇报往往需要成组展示多幅关联流程图、实验装置框图或表征工作流示意面板。在真实协作中，这些子图通常由不同作者分阶段完成，常出现同名仪器图标各画各的、语义角色配色漂移、混用衬线与等宽字体、线宽和透明填充不规范等问题；一旦审稿或汇报前需要增补质控图或替换某张旧子图，手工对齐全部视觉细节既繁琐又容易造成文字溢出、数值与单位被拆断或连线错位。

本技能面向**多面板科研矢量图的素材复用、风格锁定与增补替换一致性**场景：
- **多样化输入兼容**：统一接管标准清单与目录结构（`case.json`、`input_manifest.json`、中英文 `task.md`/`task.txt`）、待统一系列 SVG 面板、独立矢量图标及其映射表（`assets_map.json`）、色彩与字体规范（`style.json`、`style_guide.json`、`font_rules.json`、`theme.json`）、术语规范表（`terms.csv` 与 `terms.tsv`），以及 `case.json` 内联结构化图稿（含新增与原地替换声明）。
- **完整可复用交付**：在严格保留原始节点数量、阅读方向、数值与物理单位、自由注释与附加矢量图形的前提下，产出共享唯一 `style_id` 的单面板可编辑 SVG、印刷级矢量 PDF、300 DPI 纯白底 RGB 预览 PNG、多页汇总册 `figure.pdf` 与均衡拼版 `figure.png`，同时经磁盘 DOM 回读生成含源文件 SHA-256 校验与角色映射的 `style_config.json`、`asset_map.json`、实测审计报告 `m2_audit.json` 以及顶部优先加载且体积受控的 `result.json`。
- **明确能力边界**：聚焦矢量插图与结构化面板指令；若输入仅包含无底层矢量文本层的扫描位图，系统仅在 `uncertainties` 中如实披露限制，绝不凭空编造科学参数或图元文字。

## 好作品

全包采用全量 UTF-8 纯文本、零外网依赖的六模块清晰解耦设计（单入口编排 + 五个内聚子模块 + 完整独立电催化演示样例）：

- **离线指令规约与防空转闭环（`SKILL.md`、`environment/resources.yaml`、`references/*.md`）**：制定明确的单次显式入参执行流，禁止多余目录探测、逐像素脚本窥探与手工篡改 SVG 坐标；文档内置完整输入别名表、契约字段类型映射表、SVG 语义属性契约与异常分诊表，确保调用方一次直达并准确闭环。
- **清单装载与双语指令解析（`scripts/figsuite/manifest_loader.py`）**：自动剥离 `/input/` 路径前缀并递归检索深层引用（屏蔽 `output_contract` 防止误扫）；结合声明表与画布尺寸启发式分离复用图标与主体面板；完整兼容内联集合别名（`figures`、`figure_series`、`figures_to_add`、`figures_to_replace` 等及嵌套 `figure` 对象）、节点副标题 `detail`/`note`、元组或 1-based 连线引用及原地替换语义；同时解析英文与中文 `task.md`（涵盖 `新增`/`替换`/`标题`/`布局方向`/`角色`/`素材`/`连线`/`标签` 及箭头链）。
- **几何排版、图标烘焙与视觉引擎（`scripts/figsuite/vector_engine.py`）**：
  - 图标按“显式资产 ID → 语义角色 → 原文/规范文最长别名 → 角色几何提示或语义矢量图元”四级顺序匹配，经 `Affine2D` 矩阵展平直接烘焙为无 `transform` 坐标且零 `<image>` 嵌入。
  - 单遍最长短语优先执行 `terms.csv`/`terms.tsv` 规范化，原文留存于 `data-source-label`；换行时自动锁定数值与物理单位（如 `532 nm`、`10 mA/cm2`、`50 uL/min`、`8.98 keV`、`300 kV`）防止断行。
  - 完整解析 `M/L/H/V/C/S/Q/T/A/Z` 路径指令，按 W3C F.6.5 将椭圆弧转为误差受控的三次贝塞尔曲线并追踪 `max_arc_error_pt`；为直连线段与曲线 `<path>` 连线统一装配四向边界锚定箭头（实测边界间隙 `<= 0.02 vu` 并标记 `data-start-side`/`data-end-side`）。
  - 按 Nature 双栏 `183.0 mm` / 单栏 `89.0 mm` 物理宽度与 `<= 170.0 mm` 高度约束，锁定正文 `5.0–7.0 pt`（支持节点副标题与保留自由注释避让）、面板标号 `8.0 pt` 加粗、线宽 `>= 0.5 pt`；全部透明色预乘至 `#FFFFFF` 纯白背景，标题采用深海军蓝 `#002855`（白底 WCAG 对比度 `14.64:1`，正文纯黑同样远高于 `4.5:1`）。针对密集多行网格（实测验证 5×8 共 40 节点）执行按行聚类、行内水平分离与跨行纵向避让，消除重叠与框内溢出。
- **双语字体矢量导出与回退（`scripts/figsuite/print_exporter.py`）**：所有第三方加速库（`matplotlib`、`pymupdf`/`fitz`、`Pillow`）置于 `ImportError` 保护下并提供纯标准库 PDF 1.4 与 300 DPI `pHYs` RGB PNG 回退。主路径锁定 `pdf.fonttype=42`、`ps.fonttype=42` 与 `svg.fonttype='none'`，内置 `FontResolver` 自动识别中文与拉丁字符并选择对应 TrueType 字体文件，杜绝中文面板导出 PDF 出现缺字方块；支持 3D 坐标面不透明白底展平、多页 `figure.pdf` 高度封顶 `170.0 mm` 以及 3 图以上双栏拼版 `figure.png`。
- **磁盘 DOM 溯源与实测契约打包（`scripts/figsuite/reuse_registry.py`、`scripts/figsuite/compliance_verifier.py`）**：真正从磁盘回读已写出的 SVG 统计烘焙图元数量、源文件 64 位 SHA-256、角色覆盖率与术语对照表，产出零宿主机路径泄漏的 `style_config.json` 与 `asset_map.json`；PDF 审计器解压间接对象与 `/ObjStm` 核查零 Type 3 / Type 1 / FontFile3 / `/SMask` / 半透明操作符，并沿 `q/Q/cm/Do` 堆栈递归深入嵌套 `/Form` XObject 累乘 `/Matrix` 计算栅格有效 DPI；PNG 审计器核验 RGB 模式、300 DPI 与四边白边防裁切；最终以顶部优先结构完成 `<= 7,100` 字符且 `<= 20,000` 字节的无损契约打包。
- **原创电催化清洁演示夹具（`examples/electrocatalysis_series_demo/`）**：提供一套独立的电催化 CO2 还原与原位 XAS 三图示例（含 2 张待统一面板、3 个带变换矢量图标、角色色板、术语表与新增稳定性 QC 面板指令），可直接离线端到端复现。

## 好效果

以下结论全部基于本地离线实测与磁盘文件回读结果，不引用或推测任何线上平台评分：

- **15 项离线确定性自测全部通过（`harmonize_cli.py --selftest` 15/15 PASS）**：覆盖白底预乘与 `#002855` 标题高对比度（`>= 14.0:1`）、多命令贝塞尔与椭圆弧采样精度（`< 0.05 pt`）、最长短语术语替换与单位锁定、四级图标优先级与无变换烘焙、含增补面板的端到端契约与零宿主机路径泄漏、嵌套 `/Form` XObject 复合 CTM 有效 DPI 精确核算（`300.0 DPI`）、缺失与损坏 JSON/SVG 输入三态容错退出（`rc=0`）、纯标准库 PDF/PNG 回退、英文列表与无扩展名面板解析、5×8 共 40 节点密集网格零重叠零溢出分离、曲线 `<path>` 连线一致箭头、中文 `task.md` 指令与 CJK 字体导出加 `.tsv` 术语表、内联原地替换与 `grid` 网格布局加节点副标题和元组连线、嵌套 `output_contract.fields` 与管道符状态枚举加 Markdown 路径交付及 `<= 7,100` 字符封顶压缩，以及 `examples/electrocatalysis_series_demo/` 完整三图端到端实测。
- **静态检查与规范校验零告警**：全部脚本通过 `pyflakes` 零未定义符号与语法检查；全包严格为 UTF-8 纯文本文件，不含二进制空字节、缓存产物或外部链接文件。
- **已知边界**：在完全缺少可选图形库的极简容器中，纯标准库回退仅输出基础矢量线框 PDF 与 300 DPI 预览位图，排版精细度低于完整依赖环境；缺乏矢量文本层的纯位图扫描件无法自动恢复可编辑节点，需要上游先矢量化或提供结构化节点清单。
