# 提交说明（FigSuite 系列科研图素材复用与风格统一）

## 好任务

本作品聚焦科研论文与学术汇报中常见的**多图联动系列插图一致性治理**需求：当同一课题包含多张实验装置图、流程框图或阶段示意图时，不同草稿往往在节点边框粗细、配色语义、字体族、字号尺度及复用组件画法上彼此割裂；后期若需新增一张质控（QC）或替换既有子图，又很难无损沿用原有规范。

- **适用场景与输入**：接收 `case.json`、`input_manifest.json`、一组或多组待统一矢量面板（`.svg`）、可复用元件图标库与 `assets_map.json`、配色与字号规则（`style.json`/`font_rules.json`）、术语映射表（`terms.csv`）以及 `task.md` 中的增补面板说明。
- **期望交付**：在完整保留原有科学节点数量、阅读流向、数值与物理单位的前提下，输出风格编号（`style_id`）一致的各子图可编辑 `.svg`、印刷级矢量 `.pdf`、300 DPI 白底 `.png`、组合总览图 `figure.pdf` / `figure.png`、可继续复用的 `style_config.json` 与 `asset_map.json`，以及实测回读报告 `m2_audit.json` 与严格契约对齐的 `result.json`。
- **明确边界**：面向矢量结构图与结构化流程描述；对于无矢量文字层的纯扫描位图，仅在 `uncertainties` 中如实披露恢复受限情况，不捏造科学数值或节点内容。

## 好作品

整套技能包采用清晰的分层模块化设计，全部纯文本 UTF-8 交付且零外部网络依赖：

1. **入口规范（`SKILL.md` 与 `environment/resources.yaml`）**：约束离线四步闭环，直接从 `/app/work` 调用唯一入口脚本 `scripts/harmonize_cli.py`，按 stdout 精简摘要判断是否一次重试，避免人工手改坐标导致回读失真。
2. **输入解析层（`scripts/figsuite/manifest_loader.py`）**：统一解析多形态路径前缀、分离元件图标与多节点主图、合并角色色板与无衬线字体栈并生成确定性 SHA-256 `style_id`，同时抽取 `task.md` 或契约中要求新增的子图指令。
3. **矢量布局与几何引擎（`scripts/figsuite/vector_engine.py`）**：实现四级优先级图标匹配（显式 ID → 语义角色 → 别名短语 → 几何回退）与无 `transform` 矢量烘焙；按最长短语优先执行 `terms.csv` 规范化并锁定数字与单位不断行；支持 `C/S/Q/T/A` 全路径曲线与椭圆弧三次贝塞尔逼近（记录 `max_arc_error_pt`）；按 Nature 双栏 `183.0 mm` / 单栏 `89.0 mm` 物理宽度反算精确字号（正文 `5.0–7.0 pt`、面板标号 `8.0 pt` 加粗、线宽 `>= 0.5 pt`），全部透明度预乘至纯白背景并强制 WCAG `>= 4.5:1` 文本对比度。
4. **印刷导出与回读审计层（`scripts/figsuite/print_exporter.py` 与 `scripts/figsuite/compliance_verifier.py`）**：可选加速库（`matplotlib`、`pymupdf`、`Pillow`）均置于 `ImportError` 安全回退保护下，启用 `pdf.fonttype=42` 嵌入 TrueType 字体并生成 300 DPI RGB 预览；回读器真实解析落盘 SVG、解压 PDF 对象及 `/ObjStm`、递归遍历 `/Form` XObject 复合变换矩阵计算有效 DPI，并检查 PNG 边界裁切，最后按契约封装紧凑 `result.json`（`<= 20,000` 字节）。

## 好效果

我们在本地离线环境使用多组样例与内置自测对本包进行了实际验证（以下均为实测结果）：

- **内置 11 项确定性自测（`harmonize_cli.py --selftest`）**：全部 11/11 通过，覆盖色彩白底预乘与 WCAG 对比度、贝塞尔曲线与椭圆弧误差界、最长短语术语替换与单位保留、四级图标匹配与无变换烘焙、含新增 `series_c` 面板的端到端全链路、嵌套 `/Form` XObject 复合 CTM 有效 DPI 计算、缺失/损坏输入三态安全退出（`rc=0`）、纯标准库 PDF/PNG 回退写出、Markdown 列表式增补面板与无扩展名 stem 解析、5×8 密集 40 节点多行网格布局分离，以及曲线 `<path>` 节点连线一致箭头绘制。
- **多面板科研样例实测（光学光谱系列与冷冻电镜系列复制夹具，以及空输入/畸形输入三态测试）**：正常样例均以 `status="success"` 退出且所有契约路径落盘完整，实测回读显示所有子图共享唯一 `style_id`、节点数量 100% 保持、文本重叠 0、文本框溢出 0、图标碰撞 0、PNG 边缘裁切 0、PDF Type 3 字体 0 且 `/SMask` 为 0，`result.json` 与标准输出体积均远低于预算上限；缺失与畸形样例均返回 `rc=0` 并如实标注 `insufficient_input`。
- **已知局限**：在完全缺少 `matplotlib`/`pymupdf`/`Pillow` 的极简容器中，纯标准库回退模式可保证流程不崩溃并产出基础矢量 PDF 与 300 DPI RGB 框图，但精细字形栅格化效果弱于安装可选依赖时的完整印刷级渲染；高度自由手绘或非结构化扫描位图仍需先提供矢量图层或结构化节点定义。
