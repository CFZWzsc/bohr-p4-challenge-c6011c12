# Publication Print Geometry, CJK Typography, and Read-Back Audit Invariants

## 1. Nature Physical Canvas Geometry
- Landscape double-column panels lock directly to `183.0 mm` (`width="183.0mm"`).
- Portrait single-column panels lock directly to `89.0 mm` (`width="89.0mm"`).
- Panel height never exceeds `170.0 mm`, preserving 1:1 `viewBox` aspect ratio while guaranteeing outer safety margins so 300-DPI PNG previews exhibit zero border clipping.
- Multi-panel `figure.pdf` clamps every page to `<= 170.0 mm` height; overview `figure.png` arranges `>= 3` panels into a balanced 2-column RGB white-canvas grid.

## 2. Typography, CJK Embedding, Stroke Floors, Ink Contrast & Alpha Flattening
- Body labels, node `detail` subtitles, panel titles, and preserved non-node annotations print strictly within `5.0–7.0 pt` using clean sans-serif stacks (`Arial, Helvetica, DejaVu Sans, sans-serif`); serif and monospace tokens are removed.
- Panel tag identifiers (`a`, `b`, `c`, ...) print at `8.0 pt bold` with `data-panel-label` set.
- `scripts/figsuite/print_exporter.py` (`FontResolver`) automatically selects Latin and CJK TrueType font files (`Arial`, `Liberation Sans`, `DejaVu Sans`, `Microsoft YaHei`, `SimHei`, `Noto Sans CJK`, `WQY`) via `FontProperties` whenever CJK codepoints appear, preventing missing-glyph boxes.
- Every visible stroke prints at `>= 0.5 pt`.
- All RGBA and opacity attributes are premultiplied over opaque `#FFFFFF` before serialization; written SVGs contain zero `opacity < 1` and PDFs contain zero `/SMask` or `/ca`/`/CA < 1` operators.
- Text ink is restricted to `#000000` (body) or publication navy `#002855` (titles, WCAG `14.64:1` on white), verified for WCAG 2.1 contrast `>= 4.5:1` over the innermost enclosing `<rect>` fill.

## 3. Curve Geometry, 4-Way Edge Lock & Multi-Row Grid Separation
- `scripts/figsuite/vector_engine.py` (`PathGeometry`) evaluates cubic (`C`/`S`), quadratic (`Q`/`T`), and elliptical arc (`A`) commands via W3C F.6.5 endpoint-to-center cubic Bezier conversion (sub-arcs `<= 30 deg`) and tracks `max_arc_error_pt`.
- Both straight `<line>` and curved `<path>` inter-node connectors lock onto facing rectangle boundaries (`left`/`right`/`top`/`bottom`), log `data-start-side`/`data-end-side`, verify boundary gap `<= 0.02 vu`, and attach solid `<polygon data-arrowhead="true">` tips.
- Dense multi-row node grids (validated on 5x8 = 40 nodes) cluster into horizontal rows before iteratively separating intra-row horizontal gaps and cross-row vertical gaps.

## 4. Disk Read-Back Compliance Auditing (`m2_audit.json`)
- **SVG audit**: reads written SVG XML from disk to verify Nature width/height, uniform `style_id`, node count preservation, font pt range, stroke floor, alpha count (`0`), zero `<image>` tags, zero text overlaps (`> 1.0 sq vu`), zero node-box overflows (`±0.5 vu` across both `node_label` and `node_detail`), zero icon-text overlaps, and WCAG `>= 4.5:1`.
- **PDF audit**: unpacks indirect objects and Flate-compressed `/ObjStm` streams to verify `0` Type 3, `0` Type 1, `0` FontFile3, `0` `/SMask`, and `0` `/ca`/`/CA < 1` alongside TrueType/CIDFontType2 + FontFile2 streams; recursively walks `q`/`Q`/`cm`/`Do` CTM stacks into `/Subtype /Form` XObjects (multiplying `/Matrix`) to compute `min(W / (hypot(a,b)/72), H / (hypot(c,d)/72))` effective raster DPI.
- **PNG audit**: verifies `RGB` mode, `>= 300 DPI` (`pHYs` chunk), non-blank content, and unclipped white outer borders across all 4 edges.
- **Offline fallbacks**: `matplotlib`, `pymupdf`/`fitz`, and `Pillow` sit behind `ImportError` guards with pure-stdlib PDF 1.4 and 300-DPI RGB PNG fallback writers.
