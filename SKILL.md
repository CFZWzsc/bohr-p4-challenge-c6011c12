---
name: figsuite-series-harmonizer
description: Unifies multi-panel scientific figure series with reusable vector icons, locked typography and palette tokens, Nature-column PDF/PNG print exports, and read-back contract verification.
---

# FigSuite Series Harmonizer

Use this skill to harmonize related scientific vector diagrams across a multi-figure series, inject reusable vector iconography into matching workflow stages, synthesize requested replacement or newly added panels under the identical visual token lock, and emit verified SVG, PDF, PNG, configuration, and `result.json` deliverables.

## Execution Protocol

1. **Invoke the offline harmonizer directly from `/app/work`** (never `cd` into `/input/...`; pass absolute `--case` and its containing `--input` folder explicitly):

```bash
python3 /skills/weekly-skill/scripts/harmonize_cli.py --case /input/case.json --input /input --work /app/work --out /app/output/result.json
```

If `case.json` resides inside a nested subdirectory of `/input`, supply that exact file path to `--case` and its parent directory to `--input`. Leading `/input/` prefixes inside `input_files` or `input_manifest.json` are normalized automatically.

2. **Check the compact JSON response on stdout** (`<= 2 KB`):
   - Confirm `ok: true`, `status`, `svg_m2_pass == svg_total`, `pdf_ok: true`, `png_ok: true`, and `missing_contract_paths: []`.
   - Do not hand-edit generated SVG coordinates, font attributes, or path strings afterward.

3. **Targeted single retry (only on failure)**:
   - If `ok` is false or any contract path is missing, inspect `/app/output/m2_audit.json` and `/app/output/result.json` (first 5,000 characters).
   - Point `--input` directly at the subfolder holding the series SVG files and re-run Step 1 at most once.

4. **Finalize**:
   - Confirm `/app/output/result.json` parses as valid JSON and every declared contract path exists under `/app/output`.
   - Stop tool invocations and return a brief plain-text summary of harmonized panels and measured audit counts.

## Output Directory Layout (`/app/output`)

- `result.json`: compact UTF-8 JSON (`<= 20,000` bytes) containing `case_id`, `status`, `style_id`, `summary`, `consistency`, `m2_compliance`, `uncertainties`, and all top-level keys required by `case.json` `output_contract`.
- Per-panel artifacts for each harmonized or newly added panel `<stem>`: `<stem>.svg`, `<stem>.pdf`, `<stem>.png`.
- Combined series previews: multi-page vector `figure.pdf` and 300-DPI white-flattened RGB overview `figure.png`.
- Reusable registries and logs: `style_config.json`, `asset_map.json`, and read-back compliance report `m2_audit.json`.
- Keep intermediate scratch logs strictly under `/app/work`; do not place extraneous Markdown reports inside `/app/output`.

## Contract Typing & Status Rules

- Emit every `output_contract` key directly at the root of `result.json` with exact typing:
  - `path`: `{"type": "path", "value": "<relative-path>"}` verified on disk under `/app/output`.
  - `string` / `array` / `object`: native JSON values matching each declared field.
- Choose `status` strictly from `output_contract.status.enum` (or `allowed`) when declared; otherwise emit `success` when all required outputs and read-back audits pass, or `insufficient_input` when no valid vector series inputs exist.
- Report measured read-back counts inside `consistency` and `m2_compliance` rather than unchecked assertions.

## Deterministic Guarantees

- **Asset & Content Integrity**:
  - Separates small reusable icon SVGs from multi-node panels via `assets_map.json` and viewBox heuristics.
  - Matches icons in strict priority (`asset_id` -> `role` -> aliases/label phrases -> geometric vector fallback) and bakes transform-free vector geometry inside node groups with zero raster `<image>` embeds.
  - Preserves node counts, reading direction, scientific labels, numbers, and physical units; applies `terms.csv` longest-phrase-first normalization while archiving untouched wording in `data-source-label`.
- **Unified Style & Layout Lock**:
  - Merges `font_rules.json`, `style.json`, and case role palettes into one deterministic SHA-256 `style_id` stamped onto every panel and node.
  - Wraps labels cleanly via `<tspan>` keeping number-unit pairs intact, anchors connectors to node rectangle boundaries, eliminates text/icon/box collisions, and synthesizes added panels requested in `case.json` or `task.md`.
- **Print & Export Compliance (M2)**:
  - Locks physical canvas width to `183.0 mm` (landscape) or `89.0 mm` (portrait) with height `<= 170.0 mm`.
  - Enforces sans-serif body text in `5.0–7.0 pt`, `8.0 pt bold` panel tags (`data-panel-label`), strokes `>= 0.5 pt`, WCAG `>= 4.5:1` black/deep-blue ink over actual background fills, and opaque white premultiplication (zero `opacity < 1` or PDF `/SMask`).
  - Exports Type-42 TrueType PDFs (sampling cubic `C/S`, quadratic `Q/T`, and elliptical arc `A` curves) and 300-DPI RGB white-flattened PNGs, verified via read-back SVG, recursive Form XObject CTM PDF, and PNG margin audits.

## Boundaries & Fallbacks

- Supports vector SVG figure families, structured `case.json` diagram specs, and icon libraries; raster-only scans without vector labels are disclosed honestly in `uncertainties` without fabricating scientific values.
- Optional accelerators (`matplotlib`, `pymupdf`/`fitz`, `Pillow`) are guarded behind `ImportError` fallbacks to pure-stdlib PDF and PNG writers.
- Reference specifications: `references/SERIES_HARMONIZATION_SPEC.md` and `references/PRINT_AUDIT_INVARIANTS.md`.
