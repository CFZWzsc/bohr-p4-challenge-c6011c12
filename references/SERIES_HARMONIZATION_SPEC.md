# Series Harmonization, Icon Reuse, and Contract Specification

## 1. Input Discovery & Panel/Icon Separation
- `scripts/figsuite/manifest_loader.py` resolves `case.json`, `input_manifest.json`, `task.md`, `style*.json`, `font_rules.json`, `assets_map.json`, and `terms.csv`.
- Paths prefixed with `/input/` or relative to `inputs/series/` are normalized across candidate roots automatically.
- Reusable icons declared in `assets_map.json` or small textless symbol SVGs (`max(viewBox) <= 128`, `nodes <= 1`) are registered in `IconVault` rather than processed as multi-node panels.
- Structured added-panel instructions in `case.json` (`added_panels`/`figures`/`panels`), `task.md` arrow chains / fenced JSON specs, or missing `.svg` contract targets are synthesized using the identical series `style_id`.

## 2. Deterministic Icon Selection Order
1. Explicit node attribute (`data-asset`, `asset_id`, `asset`) matching a registered icon id.
2. Node semantic role (`data-role`, `role`, `data-kind`) matching an asset's `role`.
3. Longest case-insensitive phrase match from `aliases` / `match_labels` against the untouched original node label.
4. Built-in geometric vector glyph inferred from semantic domain cues (laser/source, disperser/monochromator, detector/sensor, specimen/grid, QC/analysis, workflow badge).

All icon primitives are coordinate-baked directly into the target slot with zero `transform` attributes and zero raster `<image>` elements.

## 3. Terminology Alignment (`terms.csv`)
- Rules are sorted longest-source-phrase-first to prevent partial substring collisions.
- Original pre-normalization wording is preserved verbatim inside `data-source-label`; normalized labels are stored in `data-full-label` and logged in `asset_map.json`.
- Line wrapping glues numeric values to physical units (`532 nm`, `300 kV`, `-180 C`, `2.3 A`, `15 mW`, `40 MHz`, `50 ps`) so units are never separated from their numbers across `<tspan>` lines.

## 4. Compact `output_contract` Packaging
- Every top-level contract field is emitted at the root of `/app/output/result.json`.
- `path` fields serialize as `{"type": "path", "value": "<rel>"}` and verify file existence under `/app/output`.
- Bounded compaction caps `result.json` at `<= 20,000` UTF-8 bytes without dropping any contract field.
