---
name: figsuite-series-harmonizer
description: Harmonizes multi-panel scientific vector figure series with reusable icon geometry baking, locked typography and color tokens, bilingual directive synthesis, Nature-column Type-42 PDF/300-DPI PNG exports, and read-back contract auditing.
---

# FigSuite Series Harmonizer

Invoke this skill whenever a task requires unifying visual styling across a family of related scientific vector diagrams, injecting reusable icon artwork into matching workflow stages, introducing or replacing panels under an identical token lock, and delivering verified editable SVG, print-ready PDF, RGB PNG previews, reusable registries, and contract-checked `result.json`.

## 1. Anti-Spin Execution Protocol

Run the offline harmonizer directly from `/app/work` without exploratory shell loops (`NO ls`, `NO cat`, `NO grep`, `NO python3 -c` pixel snooping, and never `cd` into `/input/...`):

```bash
python3 /skills/weekly-skill/scripts/harmonize_cli.py --case /input/case.json --input /input --work /app/work --out /app/output/result.json
```

Operational sequence:
1. **Direct single invocation**: When `case.json` sits inside a subfolder of `/input`, supply that exact file path to `--case` and its parent directory to `--input`. Both `--out` and `--output` accept either `/app/output/result.json` or `/app/output`; leading `/input/` path prefixes inside manifests are normalized automatically.
2. **Read compact stdout JSON (`<= 2 KB`)**: Check `ok: true`, `status`, `svg_m2_pass == svg_total`, `pdf_ok: true`, `png_ok: true`, `missing_contract_paths: []`, and `result_bytes <= 20000`. Do not manually edit generated SVG coordinates, `<tspan>` rows, or PDF streams afterward.
3. **Single targeted retry (only on failure)**: If `ok` is false or any contracted file is missing, inspect only the first 5,000 characters of `/app/output/m2_audit.json` and `/app/output/result.json`. When vector sources reside inside a deeper subfolder, rerun Step 1 once with `--input` targeting that subfolder directly.
4. **Immediate closeout**: Confirm `/app/output/result.json` parses cleanly and all declared contract paths exist inside `/app/output`, then stop issuing tool calls and conclude with a concise plain-text delivery summary.

## 2. Supported Input Discovery & Schema Aliases

`scripts/figsuite/manifest_loader.py` resolves all standard and variant case layouts automatically:

| Category | Discovered Files / Schema Keys | Deterministic Normalization Behavior |
|---|---|---|
| Case & Manifest | `case.json`, `input_manifest.json`, `input_files`, `files`, `inputs`, `series_files`, nested `path`/`file`/`svg`/`source_file` | Strips `/input/` prefixes; preserves declared panel order; excludes `output_contract` while scanning input references |
| Directives | `task.md`, `task.txt`, `case.task_instruction`/`instructions`/`instruction`/`prompt`/`task` | Parses fenced JSON blocks, English bullets (`role=`, `asset=`, `- Edges:`), Chinese bullets (`新增`/`替换`/`标题`/`布局方向`/`角色`/`素材`/`连线`/`标签`), and inline arrow chains (`A --[lbl]--> B`) |
| Inline Series | `figures`, `figure_series`, `series`, `panels`, `figure_set`, `existing_figures`, `figures_to_add`, `added_panels`, `figures_to_replace`, `replace_figures` | Unwraps nested `{"figure": {...}}`; resolves `nodes`/`objects`/`elements`/`stages`/`steps` (`id`/`node_id`, `label`/`title`/`text`/`name`, `detail`/`note`, `role`/`kind`/`type`, `asset`/`asset_id`) and `edges`/`links`/`relations` (dicts, tuples, 1-based refs); `replace` swaps matching stems in place |
| Style & Fonts | `font_rules.json`, `fonts.json`, `typography.json`, `style.json`, `style_guide.json`, `theme.json`, `case.style`/`palette`/`theme` | Merges role color maps (`role_colors`/`roles`/`palette`/`colors`), `edge_color`, `corner_radius`/`border_radius`/`node.radius`, `stroke_width`/`stroke.node`, `width_mm`, and `case.assets[]` icon/color hints into one SHA-256 `style_id` |
| Icon Library | `assets_map.json`, `asset_map.json`, `case.assets`, tiny textless SVGs (`max(viewBox) <= 128`) | Separates reusable icon artwork into `IconVault` instead of treating icons as series panels |
| Terminology | `terms.csv`, `terms.tsv` (`source`/`from`/`raw` -> `canonical`/`target`/`standard`) | Sorts longest source phrase first; preserves numeric quantities and physical units verbatim |

## 3. Deliverable Layout in `/app/output`

- `result.json`: top-loaded compact UTF-8 JSON (`<= 7,100` chars and `<= 20,000` bytes) exposing every `output_contract` key at root.
- Per-panel triplets for each harmonized, replaced, or synthesized panel `<stem>`: `<stem>.svg`, `<stem>.pdf`, and `<stem>.png`.
- Series overviews: multi-page vector `figure.pdf` (every page height `<= 170.0 mm`) and 300-DPI white-flattened RGB overview `figure.png` (balanced 2-column grid for `>= 3` panels).
- Reusable provenance registries:
  - `style_config.json`: locked `style_id`, sans-serif stack, `palette`, `palette_source`, `role_colors`, `role_icons`, `role_to_asset_id`, `role_builtin_shape_fallback`, `nature_m2`, `typography_print_pt_measured`, `panel_sizes_mm`, and `layout_and_export_rules`.
  - `asset_map.json`: DOM read-back `registered_assets` (with 64-char `source_sha256`, `reuse_count`, `used_in`), `role_to_asset`, `role_to_icon`, `baked_primitive_elements`, `asset_coverage`, `terminology_map`, `reuse_protocol`, and per-panel `panel_node_bindings`.
- Measured audit dossier: `m2_audit.json` (read-back SVG, PDF, and PNG metrics).
- Additional contract-declared relative paths (`.svg`, `.pdf`, `.png`, `.json`, `.md`, `.txt`). Scratch logs stay strictly inside `/app/work`.

## 4. Inline `result.json` Contract & Status Semantics

Every declared key from `output_contract` (including nested `output_contract.fields`) is placed directly at the root of `result.json`:

```json
{
  "case_id": "<case-id>",
  "status": "success",
  "style_id": "sty-<12-hex>",
  "summary": "Harmonized N panel(s) under sty-...; SVG M2 N/N, PDF M/M, PNG K/K.",
  "m2_compliance": {"svg_m2_pass": 3, "svg_total": 3, "pdf_ok": true, "png_ok": true, "min_wcag_contrast": 14.64, "pdf_fonttype": 42, "recursive_form_ctm_dpi_audited": true, "four_way_edge_boundary_lock": true},
  "asset_reuse": [{"asset_id": "potentiostat_icon", "file": "potentiostat_icon.svg", "role": "electrochemical_drive", "reuse_count": 2}],
  "content_preservation": {"nodes_and_orientation_preserved": true, "units_and_values_untouched": true, "original_labels_stored_in_data_source_label": true, "terms_normalized_count": 5},
  "consistency": {"style_id": "sty-...", "uniform_style_id": true, "node_counts_preserved": true, "four_way_endpoint_lock": true},
  "uncertainties": [],
  "panel_a_svg": {"type": "path", "value": "panel_a.svg"},
  "style_config": "style_config.json",
  "asset_map": "asset_map.json",
  "figures": [{"panel": "panel_a", "svg": "panel_a.svg", "pdf": "panel_a.pdf", "png": "panel_a.png", "style_id": "sty-...", "orientation": "landscape", "node_count_input": 3, "nodes": 3, "action": "provided"}]
}
```

Contract type dispatch and status rules:

| Declared Type | Root JSON Serialization | Disk Materialization Guarantee |
|---|---|---|
| `path` (or `string` with file-extension `value`) | `{"type": "path", "value": "<rel>"}` | Verified non-empty file under `/app/output/<rel>` (`.svg`, `.pdf`, `.png`, `.json`, `.md`, `.txt`) |
| `string` (no file `value`) | Native JSON string (`"style_config.json"`, `"asset_map.json"`, `"m2_audit.json"`, or `style_id`) | Referenced config JSON already written under `/app/output` |
| `array` / `list` | Figures summary, compliance checks (`check`/`audit`), exported file list (`export`/`deliver`), terms, assets, or `uncertainties` | Bounded lossless compaction never drops any declared contract key |
| `object` / `dict` | Compact style summary, asset coverage map, consistency block, metrics summary (`metric`/`count`), or `nature_m2` | Kept compact within `<= 7,100` chars and `<= 20,000` bytes UTF-8 |

Status selection:
- When `output_contract.status` declares `enum`/`allowed`/`values`/`options` or a pipe string (`"answered | partial | insufficient_input"`), choose strictly from that set.
- Normal completed runs emit `success` (or matching positive enum such as `answered`/`completed`), never `partial`.
- Missing, empty, or malformed vector inputs exit with `rc=0`, `status: "insufficient_input"`, truthful `uncertainties`, and zero host path leaks.

## 5. Deterministic Harmonization, SVG Metadata & M2 Print Invariants

- **Four-tier icon reuse & coordinate baking**: Selects icons in priority order (`explicit asset_id` -> `role match` -> `longest alias/label phrase` -> `role shape hint / semantic geometric glyph`), baking nested SVG `transform` matrices directly into slot coordinates with zero `transform` attributes and zero raster `<image>` embeds.
- **Content, annotation & terminology fidelity**: Preserves original node counts, orientation (`landscape`, `portrait`, or `grid`), labels, `detail` subtitles, non-node annotations, and standalone shapes. Applies `terms.csv`/`terms.tsv` longest-phrase-first, archives untouched wording in `data-source-label`, and binds numeric values to units (`532 nm`, `300 kV`, `10 mA/cm2`, `-180 C`, `50 uL/min`, `8.98 keV`) during `<tspan>` wrapping.
- **Emitted SVG DOM provenance**: Every harmonized node `<g>` carries `data-style-id`, `data-role`, `data-kind`, `data-asset`, `data-asset-id`, `data-source-label`, `data-full-label`, and an icon slot `<g data-icon-slot="true" data-icon-role="..." data-icon-bbox="...">`. Connectors carry `data-source-node`, `data-target-node`, `data-start-side`, `data-end-side`, and `<polygon data-arrowhead="true">`.
- **Dense multi-row & curve geometry**: Clusters multi-row grids (validated up to 5x8 = 40 nodes) for zero-overlap intra-row and inter-row spacing; locks straight `<line>` and curved `<path>` connectors to facing rectangle edges (`gap <= 0.02 vu`); converts `C`/`S`/`Q`/`T`/`A` commands via W3C F.6.5 Bezier fitting with logged `max_arc_error_pt`.
- **Nature print geometry, CJK embedding & disk read-back audit**:
  - Locks physical width to `183.0 mm` (double-column) or `89.0 mm` (single-column) and height `<= 170.0 mm`.
  - Enforces sans-serif body text in `5.0–7.0 pt`, panel tags at `8.0 pt bold`, strokes `>= 0.5 pt`, opaque white premultiplication (zero `opacity < 1`, zero `/SMask`, zero `/ca`/`/CA < 1`), and WCAG `>= 4.5:1` ink (`#000000` body, `#002855` navy titles at `14.64:1`).
  - Exports Type-42 TrueType PDFs (`pdf.fonttype=42`, `ps.fonttype=42`, `svg.fonttype='none'`) with automatic Latin + CJK TrueType discovery (`FontResolver`) and 300-DPI RGB white-flattened PNGs.
  - Reads written files back from disk to audit SVG containment (`±0.5 vu` across labels and subtitles), unpacked `/ObjStm` fonts (`0` Type 3 / Type 1 / FontFile3), recursive `/Form` XObject CTM effective raster DPI, and 4-edge PNG border clipping.

## 6. Triage Table, Boundaries & Reference Assets

| Condition | Recorded Signal | Deterministic Behavior |
|---|---|---|
| Nested input folder | `missing_contract_paths` or `panels == 0` | Re-run Step 1 once pointing `--input` at the direct asset directory |
| Raster-only input images | `uncertainties: ["raster_only_inputs:..."]` | Never fabricates vector labels; exits cleanly (`rc=0`) with honest disclosure |
| Missing optional libraries | `pdf_exported_with_stdlib_fallback` | Pure-stdlib PDF 1.4 and 300-DPI `pHYs` RGB PNG writers keep delivery operational |
| Corrupt JSON / SVG input | `malformed_json:...` / `corrupt_svg:...` | Skips unreadable inputs gracefully (`rc=0`), preserving valid panels or emitting `insufficient_input` |

- Optional accelerators (`matplotlib`, `pymupdf`/`fitz`, `Pillow`) sit behind `ImportError` guards; no network access is ever required.
- Reference specs: `references/SERIES_HARMONIZATION_SPEC.md` and `references/PRINT_AUDIT_INVARIANTS.md`.
- Clean-room packaged demo: `examples/electrocatalysis_series_demo/` (verified end-to-end by `python3 scripts/harmonize_cli.py --selftest`).
