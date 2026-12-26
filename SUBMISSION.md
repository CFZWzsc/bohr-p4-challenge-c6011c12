# SUBMISSION — 图谱系列视觉统一套件（Tupu Series Harmonizer）

## 好任务

学术论文与阶段汇报中的多张关联配图（如微流控工艺流程、实验光路、电化学或分子机理分图）常在不同阶段由多人绘制，极易出现同类对象画法与色彩漂移、字号过小或发丝细线影响印刷可读性、专业术语缩写不统一、增补新图时无法锁定既有视觉参数等痛点。

- **适用场景与输入形态**：覆盖四类多图科研整理需求：（一）多份矢量 SVG 图稿配套 `font_rules.json`、`style.json`、`assets_map.json`、`terms.csv` 与独立矢量图标库；（二）在 `case.json` 中以 `figures[]`、`figures_to_add[]`、`figures_to_replace[]` 给出的结构化节点—连线图谱；（三）包含 `original.png` 或多张位图面板与参考图（`ref*.png`）的栅格系列；（四）矢量与位图混合工程。
- **核心交付目标**：在 100% 保持原图科学语义、节点计数、物理单位与阅读方向的前提下，输出风格统一的可编辑 SVG、300 DPI 纯白底 RGB PNG 预览、按契约生成的多面板总览图 `figure.png`（或前后对照图）、可直接复用的 `style_config.json` 与双向 `asset_map.json`，以及体积不超过 22,528 字节的 `/app/output/result.json`。
- **能力边界**：绝不凭空编造未提供的实验步骤、数值或科学机理；不对纯位图强行反推底层数值或篡改既有图像内的科学主体；不擅自改变原图的横向、纵向或网格阅读顺序。

## 好作品

本作品以声明式场景图引擎 `tupu_kit` 为核心，配套不足 70 行的精简中文手册 `SKILL.md`、三份按需加载的专项中文规范与两级命令行入口：

1. **四阶段闭环与容错入口**：
   - `SKILL.md` 明确划分「只读勘测 `probe` → 按需编写增补规格 → 批量统一与锁定 `build` → 非阻塞验收补齐 `finalize --autofix`」四步，首轮仅在 `/app/work/` 输出勘测清单，严禁提前写入空白 `result.json`。
   - `scripts/tupu_cli.py` 提供统一子命令并对输出路径执行宿主机脱敏；`scripts/run_skill_safe.py` 作为容错封装，确保输入缺损或为空时依然退出码 `0` 并留下结构化 `result.json`。
2. **六模块场景图架构（`tupu_kit/`）**：
   - `scene_nodes.py`：定义多态图元对象（画布底板、圆角卡片、图标引用、几何徽标、带箭连线、折行文本、底部图例），同一套场景图直接驱动可编辑 SVG XML 序列化与 Pillow/Matplotlib 矢量光栅化。
   - `ingest.py`：通过 `ChainMap` 层叠读取 `case.json`、`input_files`、`environment/` 规则与配套配置文件；自动区分主体面板、无文字矢量图标素材与 `ref*` 视觉参考图；完整解析标量、枚举及 `{"type": "path", "value": "..."}` 路径型契约。
   - `palette.py`：按「锁定配置 `--lock-style` > `font_rules.json` 与内联规则 > `style.json` > 素材自带色 > 参考图主色采样 > Tol/Okabe-Ito 色觉安全色板」求解视觉主题，使用 WCAG 2.1 相对亮度混白保证正文对比度不低于 `7.0:1`，强制字号 `>= 10 px`、描边 `>= 0.75 px`，并生成跨图恒定的 16 位 SHA-256 `style_id`。
   - `layout_engine.py`：兼容平铺与嵌套图层 SVG，完成图标 `<defs><symbol>` + `<use>` 嵌入、中英文字符宽折行、同行等高避碰与四边连线端点重锚；对结构化图按原方向执行防环 BFS 分层排布。
   - `render_io.py`：全部可选依赖（`cairosvg`、`fitz`、`matplotlib`、`PIL`、`cv2`、`lxml`）均包裹在 `try/except ImportError` 中，经五级降级链路输出 300 DPI 纯白底 RGB PNG，支持 `original.png` 透明通道白底展平、多面板拼版与前后对照图合成。
   - `verifier.py`：利用 XML 几何遍历与 Pillow `ImageStat` 统计执行 SVG/PNG 双重机检，生成双向 `asset_map.json` 与 `audit_report.json`，自动补齐路径契约产物并无损压缩 `result.json` 至 `<= 22,528 B`。
3. **跨案例与增补图复用**：新案例直接运行相同入口即可自适应契约；向已有系列增补或替换面板时，携带 `--supplement <规格.json> --lock-style /app/output/style_config.json` 即可确保 `style_id` 与既有角色视觉规则完全不漂移。

## 好效果

我们在本地离线环境下，基于完全独立设计的微流控液滴分选与单细胞编码纯文本演示集（`samples/microfluidics_series_demo/`，零二进制图片文件）完成了以下实际核验：

1. **六项离线自动化自检（`scripts/tupu_cli.py selftest`）**：逐项验证了微流控 SVG 系列统一与缺失增补图诚实告警、携带 `--lock-style` 增补 `fig_droplet_qc` 保持 `style_id` 零漂移、动态生成含透明通道的 `original.png` 检验白底 RGB 展平与前后对照图、横向/纵向/网格三向结构化系列及悬空边丢弃，以及缺失与空 `{}` 输入的退出码 `0` 结构化降级。
2. **单包静态规范校验与三态冒烟**：通过 `validate_monorepo.py --single-package`（零错误、零警告、零非法扩展名、零字节码或路径泄漏）及 `normal / missing / empty` 三态离线冒烟校验。
3. **本地 DeepSeek 沙箱多轮回放验证**：在 16,384 token 响应上限与模拟 Harbor 路径下完成端到端代理回放，确认模型按四步指令完成原图统一与新增面板锁定构建，全部路径契约文件真实落盘，`result.json` 远低于 22,528 B 且 `status="answered"`、全项机检通过。

**已知限制与诚实声明**：
- 以上所有测试均基于本地自建微流控合成样例及边界用例，未触及平台隐藏评测数据，不编造任何外部基准分。
- 当运行环境缺失 `cairosvg`、`fitz` 与 `matplotlib` 时，PNG 预览自动回退至场景图 Pillow 2x 光栅化或标准库纯白兜底，极端复杂贝塞尔图标的像素保真度会低于原生矢量引擎，但输出 `.svg` 仍保持 100% 完整矢量与可编辑文字。
- 面对无矢量结构的纯位图且无原生生图模型工具的容器，工具仅统一其纯白背景、300 DPI 分辨率、物理宽度与标题框，不改写位图内部原始科学内容。
