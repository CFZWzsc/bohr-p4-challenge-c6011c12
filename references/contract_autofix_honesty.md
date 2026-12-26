# 契约自动补齐、质量机检与诚实降级规范

本文档说明 `finalize --autofix` 阶段的自动化验收标准、路径契约补齐逻辑、体积压缩策略与异常兜底机制。

## 一、`output_contract` 契约解析与 `--autofix` 补齐

系统在 `finalize --autofix` 执行时逐键对照 `/input/case.json` 的 `output_contract`：
- **路径型契约（`{"type": "path", "value": "<rel_path>"}`）**：
  - `.png`：优先匹配同名子图；若为 `before_after*.png` 则拼合原图与统一图；若为汇总图（如 `figure.png`）则自动执行多面板 300 DPI 白底拼版。
  - `.svg`：精确匹配对应子图 ID；对通用名（`figure.svg` / `unified.svg`）或单图案例自动映射，但绝不将未提交的具名增补子图张冠李戴为其他子图。
  - `.json`：样式类路径复制 `style_config.json`，素材类路径复制 `asset_map.json`，其余校验类路径写出结构化机检报告。
  - `.md` / `.txt`：基于本次真实渲染与机检数据生成可核验的中文摘要报告。
- **标量与结构型契约**：按声明类型自动回填（例如 `style_config` 声明为 `object` 时填入字典、声明为 `string` 时填入 `"style_config.json"`）；确实无法从输入推导的键保留为 `null` 并写入 `contract_notes.unmapped_fields`。

## 二、SVG 与 PNG 双重机检指标

| 检查维度 | 达标判定条件 |
|---|---|
| SVG 结构与可编辑性 | XML 合法解析、存在 `<text>`、零 `<image>` 栅格文字 |
| 字体与描边一致性 | 全部字号 `>= 10.0 px`、全部描边 `>= 0.75 px`、单一字体栈、跨图 `data-style-id` 完全一致 |
| 几何排版与留白 | AABB 文本重叠对 `== 0`、节点框文字溢出 `== 0`、四边留白无越界 |
| PNG 印刷级质量 | 色彩模式 `RGB`（无透明通道）、四角背景 `#FFFFFF`（RGB 均 `>= 250`）、`dpi >= 300`、无裁边 |
| 契约与体积约束 | `missing_contract_keys == []`、`missing_path_files == []`、`result.json <= 22,528 B` |

## 三、非阻塞退出、状态语义与路径脱敏

- **非阻塞退出**：`finalize --autofix` 与 `scripts/run_skill_safe.py` 始终返回退出码 `0`，绝不因个别提醒中断交付。
- **状态语义准确**：
  - 正常完成所有已提供与已增补图稿的统一时，默认输出 `status="answered"`、`case_status="complete"`（若契约显式声明了不含 `answered` 的枚举如 `success|partial|failed`，则自动对齐为 `success`），绝不因使用默认色板或备用光栅后端等轻量告警而降级为 `partial`。
  - 仅当 `case.json` 缺失或损坏时输出 `status="failed"`；当合法输入包含零张图稿（如 `{}`）时输出 `status="insufficient_input"`。
- **无损体积控制与路径脱敏**：写入 `result.json` 前自动清洗全部路径字段，屏蔽 Windows 盘符或宿主机目录；若序列化字节超过 `22,528 B`，按「紧凑 JSON → 截断非契约冗长日志 → 摘要化大型子表」三级无损压缩，始终完整保留 `case_id`、`status` 及全部 `output_contract` 顶层键。
