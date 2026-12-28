# Print Geometry, Typography, and Vector Export Reference

## Physical page geometry
- Landscape double-column width is fixed at 183.0 mm (`width="183.0mm"`).
- Portrait single-column width is fixed at 89.0 mm (`width="89.0mm"`).
- Height never exceeds 170 mm, derived from the `viewBox` aspect ratio and physical width.

## Type sizes and stroke floors
- Body labels, titles, and annotations print between 5.0 and 7.0 points.
- Panel tag letters (`a`, `b`, ...) print at 8.0 pt bold with `data-panel-label` set.
- Strokes print at 0.5 pt or thicker.
- Only sans-serif stacks are used; serif and monospace family names are removed.

## Palette and alpha flattening
- Text fill is restricted to black or deep blue, each checked for WCAG relative-luminance contrast >= 4.5:1
  over its own background rectangle fill.
- Role stroke colors come from case style files when specified; fills are light opaque white-mixed tints.
- Colors are premultiplied over white before SVG serialization, so `fill-opacity`, `stroke-opacity`, and
  `opacity` below 1 never appear in written SVG files.

## PDF font and DPI verification
- Export pins `pdf.fonttype=42`, `ps.fonttype=42`, and `svg.fonttype='none'`.
- Font inspection parses decompressed PDF objects (including `ObjStm`) and requires 0 Type 3, 0 Type 1, and
  0 FontFile3 entries alongside TrueType/CIDFontType2 subtypes and FontFile2 streams.
- Path flattening evaluates cubic C/S, quadratic Q/T, and elliptical A commands into smooth polyline samples
  so PDF vector outlines and Pillow fallback drawings retain true curve geometry.
- DPI verification recursively walks `q`/`Q`/`cm`/`Do` stacks into `/Form` XObjects, multiplying `/Matrix`
  by the active CTM; an image `W x H` under CTM `[a b c d e f]` has effective DPI `W / (hypot(a, b) / 72)`
  by `H / (hypot(c, d) / 72)`.

<!-- workflow notes 20261228085720 -->
