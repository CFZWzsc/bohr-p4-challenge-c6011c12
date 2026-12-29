# Publication Print Geometry and Read-Back Audit Invariants

## 1. Nature Physical Canvas Geometry
- Landscape series panels lock directly to double-column width `183.0 mm` (`width="183.0mm"`).
- Portrait panels lock directly to single-column width `89.0 mm` (`width="89.0mm"`).
- Panel height never exceeds `170.0 mm`, preserving 1:1 `viewBox` aspect ratio while guaranteeing outer safety margins so 300-DPI PNG previews exhibit zero edge clipping.

## 2. Typography, Stroke Floors, Ink Contrast & Alpha Flattening
- Non-tag typography (node labels, panel titles, edge annotations) prints strictly within `5.0–7.0 pt` using clean sans-serif stacks (`Arial, Helvetica, DejaVu Sans, sans-serif`); serif and monospace families are stripped.
- Panel tag identifiers (`a`, `b`, `c`, ...) print at `8.0 pt bold` with `data-panel-label` set.
- Every visible stroke prints at `>= 0.5 pt`.
- All RGBA and opacity values are premultiplied onto opaque white `#FFFFFF` before serialization; written SVGs contain zero `opacity < 1`, zero `fill-opacity < 1`, and zero PDF `/SMask` entries.
- Text inks are restricted to `#000000` or deep publication navy `#002855` (WCAG `14.6:1` on white), verified for WCAG 2.1 relative-luminance contrast `>= 4.5:1` over the innermost enclosing `<rect>` fill.

## 3. Curve Sampling & TrueType PDF Export
- `scripts/figsuite/vector_engine.py` (`PathGeometry`) evaluates cubic (`C`/`S`), quadratic (`Q`/`T`), and elliptical arc (`A`) commands via W3C F.6.5 endpoint-to-center cubic Bezier conversion (sub-arcs `<= 30 deg`) and logs `max_arc_error_pt`.
- `scripts/figsuite/print_exporter.py` pins `pdf.fonttype = 42`, `ps.fonttype = 42`, and `svg.fonttype = "none"` when Matplotlib is available, with pure-stdlib vector PDF and RGB PNG fallbacks when optional packages are absent.

## 4. Read-Back Compliance Verification (`m2_audit.json`)
- **SVG audit**: verifies physical dimensions, `style_id`, node counts, font bounds, stroke floor, alpha count, zero raster embeds, zero text overlaps (`> 1.0 sq vu`), zero node-box overflows (`±0.5 vu`), zero icon-text overlaps, and WCAG `>= 4.5:1`.
- **PDF audit**: unpacks indirect objects and Flate-compressed `/ObjStm` streams to verify `0` Type 3, `0` Type 1, `0` FontFile3, and `0` `/SMask` objects alongside TrueType/CIDFontType2 + FontFile2 streams; recursively walks `q`/`Q`/`cm`/`Do` CTM stacks into `/Subtype /Form` XObjects (multiplying `/Matrix`) to check `W / (hypot(a,b)/72)` effective raster DPI.
- **PNG audit**: verifies `RGB` mode, `>= 300 DPI` (`pHYs` metadata), non-blank content, and unclipped white outer borders.
