---
name: tupu-series-harmonizer
description: 科研多图系列插图的素材复用与视觉语法统一技能：解析 case.json、input_files、font_rules.json、style.json、assets_map.json 与 terms.csv，基于色盲友好色板与 WCAG 对比度规则统一全套图稿配色、图标、描边与字号，锁定跨图不变的 style_id 以支持增补与替换子图，交付可编辑 SVG、300 DPI 纯白底 RGB PNG、可复用配置与不超过 22 KB 的 result.json。
---

# 图谱系列视觉统一指南（Tupu Series Harmonizer）

本技能将论文或汇报中的一组关联插图（含新增或替换面板）纳入同一套视觉标准，严格忠实于原始科学内容：保持每张图的节点数量、中英文术语、物理量单位、连线拓扑与阅读方向（`horizontal` / `vertical` / `grid`）完全不变，绝不虚构数据。最终回复与 `result.json` 的 `summary` 须采用准确凝练的中文撰写。

- 主执行入口：`/skills/weekly-skill/scripts/tupu_cli.py`（子命令：`probe` / `build` / `finalize`）
- 容错兜底入口：`/skills/weekly-skill/scripts/run_skill_safe.py`（任何异常或空输入均退出码 `0`）

执行纪律：禁止在终端执行 `ls`、`cat`、`wc` 或多行 `python3 -c` 探测目录，严禁耗费轮次阅读 `scripts/*.py` 或 `tupu_kit/*.py` 源码；各子命令直接输出结构化 JSON 摘要与下一步指引。仅遇专项边界问题时按需查阅参考文档：
- `references/visual_grammar_palette.md`：样式与字体优先级、色觉安全色板、WCAG 2.1 浅底对比度及术语安全替换。
- `references/svg_icon_raster_layout.md`：`<defs><symbol>` 图标复用、防碰撞折行与重锚、位图白底 300 DPI 展平及多面板拼图。
- `references/contract_autofix_honesty.md`：`output_contract` 路径契约解析、`--autofix` 非阻塞验收、`<= 22,528 B` 瘦身与诚实降级。

## 阶段一：只读勘测输入与输出契约（严禁提前写入 result.json）

首轮并行执行勘测命令并阅读 `/input/task.md`（仅向 `/app/work/probe_summary.json` 写临时清单，绝不预先创建空白 `/app/output/result.json`）：

```bash
python3 -B /skills/weekly-skill/scripts/tupu_cli.py probe --case /input/case.json --work /app/work
```

根据 JSON 摘要与 `/input/task.md` 核对四项要点：
1. **输入形态与面板**：区分主体图稿（SVG、结构化 `figures[]`/`figures_to_add[]`、`original.png` 位图）、可复用图标素材（`assets_map.json` 及无文字小图标）与视觉参考图（`ref*`/`reference*`）。
2. **规则解析层级**：已锁定 `style_config.json` > `font_rules.json` 与内联规则 > `style.json` > 参考图主色采样 > 色觉安全默认色板。
3. **交付契约清单**：核实 `output_contract` 全部顶层字段及 `{"type": "path", "value": "..."}` 路径文件（如 `figure.png` 及各子图）。
4. **增补或替换需求**：判断 `task.md` 是否要求新增或替换尚未以文件存在的子图。

## 阶段二：编写增补面板规格（仅当任务要求新增/替换图稿时执行）

若 `task.md` 要求生成新面板或替换面板且尚未出现在 `case.json` 中，直接写入 `/app/work/added_panels.json`，严格保留指定标题、标签、单位、角色、素材编号、连线与方向：

```json
{
  "figures": [{
    "id": "fig_panel_new", "title": "Panel C: 质量控制流程", "orientation": "horizontal", "action": "add",
    "nodes": [
      {"id": "N1", "label": "Syringe Pump (20 uL/min)", "role": "fluid_drive", "asset": "pump_module"},
      {"id": "N2", "label": "Microfluidic Sorting Chip", "role": "chip_core", "asset": "micro_chip"}
    ],
    "edges": [["N1", "N2", "inject"]]
  }]
}
```

## 阶段三：执行批量视觉统一与 `style_id` 锁定

先运行基础构建以生成并锁定 `/app/output/style_config.json` 中的 `style_id`：

```bash
python3 -B /skills/weekly-skill/scripts/tupu_cli.py build --case /input/case.json --out /app/output
```

若已编写 `/app/work/added_panels.json`（或返回提示存在待生成的增补面板路径），立即携带 `--lock-style` 追加增量渲染，锁定同一 `style_id`、角色配色、矢量图标与字号层级：

```bash
python3 -B /skills/weekly-skill/scripts/tupu_cli.py build --case /input/case.json --out /app/output --supplement /app/work/added_panels.json --lock-style /app/output/style_config.json
```

若 `probe` 检测到原生生图模型工具（`runtime_capabilities.native_imggen_detected == true`）且任务要求对位图执行生成式重绘，请先 `build` 锁定样式与素材映射，再在生图提示词中固定十六进制色值、纯白背景、素材复用与原始节点数，完成后仍执行阶段四验收。

## 阶段四：非阻塞机检、契约自动补齐与终稿落盘

```bash
python3 -B /skills/weekly-skill/scripts/tupu_cli.py finalize --case /input/case.json --out /app/output --autofix
```

该命令全量机检所有 SVG（XML、可编辑 `<text>`、零 `<image>`、字号 `>= 10 px`、描边 `>= 0.75 px`、零重叠/溢出、同 `style_id`）与 PNG（纯白底 `RGB`、`dpi >= 300`、无裁边），自动补齐路径契约产物（`figure.png`、`before_after.png`、配置副本），写出 `<= 22,528 B` 的 `/app/output/result.json`（正常完成时 `status="answered"`，绝不误降为 `partial`）并恒返回退出码 `0`。确认 `all_checks_passed == true`、`missing_contract_keys == []`、`missing_path_files == []` 与 `within_22kb_budget == true` 后，**立即结束工具调用**并输出精炼中文总结。

## 诚实性与缺损输入保障
- 严禁篡改或编造科学内容；悬空边丢弃并写入 `uncertainties`，无法映射的契约键保留 `null` 并记录于 `contract_notes.unmapped_fields`。
- 缺失、损坏或空 `{}` 的 `case.json` 下，`finalize --autofix` 与 `scripts/run_skill_safe.py` 仍写出结构化 `result.json`（`failed` 或 `insufficient_input`）并以退出码 `0` 退出。
