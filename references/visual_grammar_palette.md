# 视觉语法、配色体系与字体规范

本文档约定图谱系列统一引擎在配色、字号层级、描边粗细、术语替换及样式指纹锁定上的确定性判定规则。

## 一、字体与排版优先级

解析字体族与各层级字号时，按以下从高到低的优先级合并，且不覆盖高优先级已明确声明的字段：
1. `--lock-style` 传入的既有 `style_config.json`（增量新增或替换图稿时严格冻结）。
2. 输入中的 `font_rules.json` 及 `case.json` 内联 `font_rules` / `typography` 字段。
3. 配套 `style.json` / `style_guide.json` 中的排版声明。
4. 默认出版级无衬线字体栈：`Arial, Helvetica, DejaVu Sans, Noto Sans CJK SC, Source Han Sans SC, sans-serif`。

所有 `pt` 单位按 `px = pt * 96 / 72` 换算后夹取至安全区间，避免出版缩印时出现无法阅读的极小文字：

| 文本层级 | 默认字号 | 允许安全区间 | 用途说明 |
|---|---:|---:|---|
| 标题 `title_px` | 22 px | 20–38 px | 单图或流程主标题（字重 700） |
| 副标题 `subtitle_px` | 13.5 px | 11.5–18 px | 子标题与条件说明 |
| 节点正文 `label_px` | 13 px | 12–18 px | 核心科学对象名称（字重 600） |
| 注释与图例 `meta_px` | 11 px | 10–14 px | 图例角色名、连线动词、附加细节 |
| 最低字号红线 | 10 px | `>= 10 px` | 任何 `<text>` 均不得低于此下限 |

## 二、色觉安全色板与 WCAG 2.1 浅底填充

角色主色按以下优先级分配：
1. 已锁定 `style_config.json` 中登记的 `roles[role]`。
2. 案例或样式表给出的字典映射或有序色表（`palette` / `colors` / `series_colors`）。
3. `assets_map.json` 或 `assets[]` 声明的素材主色。
4. 从参考图（`ref*.png` / `reference*.png`）提取的非黑白灰高饱和主色。
5. 默认 **Tol / Okabe-Ito 色觉安全色板**：`#0072B2`、`#D55E00`、`#009E73`、`#CC79A7`、`#E69F00`、`#56B4E9`、`#332288`、`#44AA99`。

浅色节点底色通过主色与纯白 `#FFFFFF` 线性混合生成：初始混白比例 `0.86`，按 WCAG 2.1 相对亮度公式计算与正文墨色 `#182230` 的对比度；若低于 `7.0:1`（WCAG AAA），以步长 `0.025` 递增混白比例直至达标。边框与连线描边统一夹取至 `>= 0.75 px`（约 `>= 0.56 pt`），杜绝打印断线。

## 三、跨图 `style_id` 锁定与术语边界替换

- `style_id` 取规范化 JSON（`background`、`base_palette`、`typography`、`geometry`）的 `SHA-256` 前 16 位十六进制字符。
- 当新增或替换面板携带 `--lock-style /app/output/style_config.json` 运行时，已确认角色的配色、填充与几何图标保持不变，全套图稿输出完全一致的 `style_id`；若新图引入此前未出现的新角色，则顺延占用色板下一个空槽位，绝不覆写既有角色。
- `terms.csv` 中的术语映射按源字符串长度降序执行，对 ASCII 词首词尾自动附加字母数字边界断言，确保 `37 C`、`532 nm`、`20 uL/min` 等数值和物理单位不被误改。
