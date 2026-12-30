# Series Harmonization, Bilingual Directives, Icon Reuse, and Contract Specification

## 1. Input Discovery & Panel/Icon Classification
- `scripts/figsuite/manifest_loader.py` discovers `case.json`, `input_manifest.json`, `task.md`/`task.txt`, `font_rules.json`/`fonts.json`/`typography.json`, `style.json`/`style_guide.json`/`theme.json`, `assets_map.json`/`asset_map.json`, and `terms.csv`/`terms.tsv`.
- Nested path references inside `case.json` (excluding `output_contract`) and `/input/` or `inputs/series/` prefixes are resolved deterministically across candidate roots.
- Reusable icons registered in `assets_map.json`/`case.assets` or tiny textless symbol SVGs (`max(viewBox) <= 128`, `nodes <= 1`) are placed into `IconVault` rather than treated as multi-node panels.
- Inline structured figures (`figures`, `figure_series`, `series`, `panels`, `figure_set`, `existing_figures`, `figures_to_add`, `added_panels`, `figures_to_replace`, `replace_figures`) support wrapped `{"figure": {...}}` objects, node aliases (`nodes`/`objects`/`elements`/`components`/`items`/`steps`/`stages`), node `detail`/`note` subtitles, edge aliases (`edges`/`links`/`relations`, dicts/tuples/1-based indices), and `landscape`/`portrait`/`grid` layouts.
- Inline or task `replace` directives replace matching input SVG stems in place, retaining their panel slot and letter.
- Bilingual `task.md` directives parse fenced JSON specs, English bullets (`role=`, `asset=`, `- Edges:`), Chinese bullets (`新增`/`替换`/`标题`/`布局方向`/`角色`/`素材`/`连线`/`标签`), and arrow chains (`Node A --[edge]--> Node B`).

## 2. Four-Tier Deterministic Icon Selection & Vector Baking
1. Explicit node attribute (`data-asset`, `data-asset-id`, `asset_id`, `asset`) matching a registered icon id or filename stem.
2. Node semantic role (`data-role`, `role`, `data-kind`, `kind`) matching an asset descriptor's `role`.
3. Longest case-insensitive phrase match from `aliases` / `match_labels` against the untouched original label first, then normalized label.
4. Case-specified role shape hint (`circle`, `square`, `triangle`, `diamond`, `hexagon`, `pill`) or built-in semantic vector glyph.

All icon vector primitives are flattened through nested `Affine2D` transforms into direct slot coordinates (`zero transform`, `zero <image>`). Node `<g>` groups carry dual metadata attributes (`data-role`, `data-kind`, `data-asset`, `data-asset-id`, `data-style-id`, `data-source-label`, `data-full-label`).

## 3. Terminology Alignment (`terms.csv` / `terms.tsv`) & Unit Protection
- Rules are applied in a single pass sorted longest-source-phrase-first so multi-word phrases never collide with shorter prefixes.
- Original pre-normalization wording is archived inside `data-source-label`; normalized labels are emitted in `data-full-label` and logged in `asset_map.json` (`terminology_map` + `terminology_mappings`).
- Line wrapping binds numeric values to physical units (`532 nm`, `300 kV`, `-180 C`, `10 mA/cm2`, `50 uL/min`, `8.98 keV`, `0.1 M`) so numbers and units never separate across `<tspan>` lines.

## 4. DOM-Audited Reusable Registries & Bounded `output_contract` Packaging
- `scripts/figsuite/reuse_registry.py` reads back written harmonized SVGs from disk to emit `style_config.json` (`nature_m2`, `typography_print_pt_measured`, `panel_sizes_mm`, `role_to_asset_id`, `layout_and_export_rules`) and `asset_map.json` (`registered_assets` with 64-char `source_sha256`, `role_to_asset`, `role_to_icon`, `baked_primitive_elements`, `asset_coverage`, `terminology_map`, `reuse_protocol`) with zero host paths.
- `scripts/figsuite/compliance_verifier.py` emits every `output_contract` key (including nested `output_contract.fields`) at the root of `result.json`, handles pipe-delimited and list `status` enums, materializes `.svg`/`.pdf`/`.png`/`.json`/`.md`/`.txt` path targets on disk, and compacts `result.json` losslessly within `<= 7,100` chars and `<= 20,000` UTF-8 bytes.
