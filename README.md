# Figure Series Style Keeper

Offline deterministic toolkit for harmonizing G01-style scientific figure series.

## Run from command line

```bash
python3 scripts/series_entry.py --case /path/to/case.json --input /path/to/input_dir --work /tmp/work --out /tmp/out/result.json
```

`--output` works as an alias of `--out`. Omitted options fall back to `/input/case.json`, `/app/work`, and `/app/output/result.json`.

## Package modules

- `scripts/series_entry.py` — CLI orchestration, input discovery, and contract fulfillment.
- `scripts/panel_composer.py` — SVG harmonization, label wrapping, edge boundary locking, and new-panel synthesis.
- `scripts/symbol_library.py` — Icon asset registry and vector geometry baking.
- `scripts/palette_registry.py` — Shared style token book and `style_id` hashing.
- `scripts/color_metrics.py` — Color parsing, white premultiplication, and WCAG contrast computation.
- `scripts/vector_renderer.py` — Vector PDF and 300-DPI RGB PNG export plus recursive Form CTM DPI audit.
- `scripts/curve_geometry.py` — Cubic/quadratic Bezier and W3C elliptical arc flattening for faithful path export.
- `scripts/text_fit_guard.py` — Pre-export node label containment and icon-clearance refinement.
- `scripts/quality_auditor.py` — SVG M2 audit, contract value shaping, and bounded result compaction.

## Runtime notes

Optional third-party packages are imported only behind `try/except` guards with pure-Python fallbacks. Scripts never access the network.

<!-- workflow notes 20261228085720 -->
