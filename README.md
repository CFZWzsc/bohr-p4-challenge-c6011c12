# 图谱系列视觉统一套件（Tupu Series Harmonizer）

本工具包面向多图科研插图与实验流程图的**素材复用、风格锁定与批量交付**，基于声明式场景图引擎支持 SVG 矢量系列图、JSON 结构化流程图、位图面板（如 `original.png`）及混合输入形态，确保新增或替换子图持续继承同一套 `style_id`、角色配色、矢量图标与排版层级。

## 目录结构

- `SKILL.md`：供智能体直接执行的精简中文操作手册。
- `SUBMISSION.md`：作品说明文档（好任务 / 好作品 / 好效果）。
- `environment/resources.yaml`：运行环境能力、渲染后端优先级与资源体积约束清单。
- `references/`：三份按需加载的专项中文规范（配色排版、图标与位图展平、契约验收）。
- `scripts/tupu_cli.py`：主命令行入口，提供 `probe`、`build`、`finalize`、`selftest` 四个子命令。
- `scripts/run_skill_safe.py`：容错封装入口，异常或空输入下仍以退出码 `0` 写出合规 `result.json`。
- `tupu_kit/`：六个解耦的场景图核心模块：
  - `scene_nodes.py`：多态声明式场景图图元（卡片、图标符号、矢量箭头、文本、图例），统一支持 SVG XML 序列化与 Pillow/Matplotlib 绘制。
  - `ingest.py`：输入材料扫描、`input_files` / `font_rules.json` / `style.json` / `assets_map.json` / `terms.csv` 与 `output_contract` 解析。
  - `palette.py`：色觉安全色板解析、WCAG 2.1 浅底混色、字号/描边夹取、术语安全替换与 `style_id` 锁定。
  - `layout_engine.py`：既有 SVG 节点重排与四边连线重锚、结构化图 BFS 分层布局以及位图面板编排。
  - `render_io.py`：`cairosvg -> fitz -> matplotlib -> SceneDocument PIL 2x -> stdlib` 五级 300 DPI 纯白底 RGB 输出、位图白底展平与多面板拼版。
  - `verifier.py`：SVG/PNG 质量机检、双向 `asset_map.json` 生成、`--autofix` 路径契约补齐、路径脱敏与 `<= 22,528 B` 体积控制。
- `samples/microfluidics_series_demo/`：微流控液滴分选与单细胞编码纯文本合成演示样例。

## 本地快速自检

```bash
python -B scripts/tupu_cli.py selftest
python -B scripts/run_skill_safe.py --case samples/microfluidics_series_demo/case.json --output /tmp/tupu_demo/result.json
```
