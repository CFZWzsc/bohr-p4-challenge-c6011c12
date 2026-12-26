# 矢量图标嵌入、防碰布局与位图 300 DPI 白底规范

本文档说明图标素材与主体面板的自动判别、SVG 几何重排、连线重锚以及位图白底展平与拼版细节。

## 一、素材、参考图与主体图稿判别

1. **可复用素材（不作为独立主体图输出）**：
   - 凡在 `assets_map.json`、`case.assets`、`asset_library` 中显式引用的 SVG 或栅格文件；
   - 任意无文字元素（`text_count == 0`）且最大边长不超过 `96 px` 的小型矢量 SVG 文件。
2. **视觉参考图（仅用于色板采样，不作为主体图输出）**：
   - 文件名匹配 `ref_*`、`ref-*`、`reference*`、`style_ref*` 或位于 `reference/` 目录下的图像。
3. **主体系列图稿**：其余所有 SVG 图稿、`original.png` 等栅格面板以及 `case.json` 中的结构化 `figures[]` / `figures_to_add[]` / `figures_to_replace[]`。

## 二、SVG `<defs><symbol>` 复用与防重叠排版

- **图标注入**：解析外部图标 SVG 后清除冗余命名空间与元数据，将其描边与填充重着色为对应角色的 `(accent_hex, fill_tint_hex)`，封装为 `<defs><symbol id="icon-<asset_id>" viewBox="...">`，在节点左侧内边距处通过 `<use href="#icon-<asset_id>">` 实例化；无外部矢量文件时自动绘制统一风格的六种几何徽标（`circle`、`square`、`triangle`、`diamond`、`hexagon`、`capsule`）。
- **多层与防碰撞处理**：若输入 SVG 含 `<g id="layer-*">` 容器层，引擎自动展开容器并定位真实节点分组；文字宽度按全角 CJK（约 `1.04 em`）与半角拉丁/数字区分估算，超宽标签自动折分为 `<tspan>` 多行并适度扩展节点框；同行节点自动等高对齐，横向重叠节点按最小间距 `38 px` 顺移。
- **连线重锚与矢量箭头**：无论输入连线为 `<line>` 还是两点 `<path d="M x1 y1 L x2 y2">`，均匹配原始节点四边端点并重新吸附至调整后的节点边界，统一以实线杆 + 显式 `<polygon>` 箭头输出，避免不同渲染器对 `marker-end` 支持不一致。
- **结构化图方向保持**：按边执行防环 BFS 分层，原样保留 `horizontal`、`vertical` 与 `grid` 三种排布方向，并在底部追加统一图例带，外边距不小于 `32 px`。

## 三、300 DPI 纯白底 RGB 渲染与位图面板统一

- **五级矢量栅格化管线**：依次尝试 `cairosvg` → `fitz`（PyMuPDF，`alpha=False`） → `matplotlib` 矢量回退 → `PIL` 2x 超采样几何渲染 → 纯标准库 `zlib` 白底 PNG；所有可选库均受 `try/except ImportError` 保护，导出 PNG 强制为纯白底 `RGB` 且写入 `300 DPI` 分辨率元数据。
- **位图面板规范化**：对 `original.png` 或其他输入位图执行 RGBA/LA/透明通道至 `#FFFFFF` 纯白底展平，保持纵横比统一缩放至标准印刷内宽（`1200 px @ 300 DPI`），加装统一边框、色标与无衬线标题栏。
- **多面板拼图与前后对比**：当 `output_contract` 请求单一汇总图（如 `figure.png`）且系列含多张面板时，自动纵向拼合并标注 `a`、`b`、`c` 面板序号；请求 `before_after.png` 时自动生成左右对照图。
