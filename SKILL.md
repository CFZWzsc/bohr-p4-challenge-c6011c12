---
name: graphics-evidence-workflow
description: Deterministic scientific figure-series harmonization with icon asset reuse, unified style tokens, Nature-width vector output, and measured output_contract compliance
---

# Scientific Figure-Series Harmonization Kit

Use this kit whenever a case asks for a family of scientific diagrams that must read as one coherent visual series: icons supplied as artwork get reused on the nodes they depict, an extra or replacement panel joins the family in the same visual grammar, and the deliverables span editable SVG, print-grade PDF, preview PNG, reusable configuration files, and a measured compliance record in `result.json`.

## Stage 0 — What lands in `/app/output`

- `result.json`: compact UTF-8 JSON, sized to stay well under 20,500 bytes (hard ceiling 21800 UTF-8 bytes, never above 22528 bytes), carrying every key named by `output_contract`.
- Per harmonized or freshly built panel `<stem>`: `<stem>.svg`, `<stem>.png`, and `<stem>.pdf`.
- Series overview: `figure.png` (300 DPI, RGB, flattened onto white) and `figure.pdf` (vector pages).
- Reusable registries: `style_config.json` and `asset_map.json`.
- Measured compliance digest: `m2_audit.json` (compact per-panel plus per-PDF audit figures).
- Each relative file named as a `value` in `case.json` `output_contract` entries of kind `path`, plus canonical stem filenames spelled out in the task text (for example an added QC panel).
- Scratch artifacts and intermediate logs belong under `/app/work` only; never drop stray `.md` files into `/app/output`.

## Stage 1 — Schema contract for `result.json`

Root keys that are always required: `case_id`, `status`, `style_id`, `summary`, `consistency`, `uncertainties`. In addition, every top-level key that `case.json` `output_contract` declares must sit directly at the root — never nested under a wrapper object.

Type handling follows the declared contract type:

- `path` entries take the shape `{"type": "path", "value": "<relative-file>"}`; the referenced file must actually exist on disk.
- `string` entries are plain JSON strings (a configuration filename such as `style_config.json` is one example).
- `array` entries are JSON arrays of objects or strings; `object` entries are JSON objects.

How `status` gets chosen:

- If `output_contract.status` declares `enum` or `allowed`, pick strictly from that list.
- Otherwise emit `success` when every required file exists and the SVG/PDF checks pass, `partial` when some deliverables or checks are limited, and `insufficient_input` only when no series inputs are supplied at all.

Both `consistency` and `m2_compliance` must hold numbers read back from the files that were written — never bare asserted flags.

Skeleton of the root object:

```json
{
  "case_id": "…",
  "status": "success",
  "style_id": "…",
  "summary": "…",
  "consistency": {},
  "m2_compliance": {},
  "uncertainties": [],
  "composite_figure": {"type": "path", "value": "figure.png"},
  "sorting_svg": {"type": "path", "value": "fig_droplet_sorting.svg"},
  "encap_svg": {"type": "path", "value": "fig_barcode_encap.svg"},
  "qc_svg": {"type": "path", "value": "fig_droplet_qc.svg"},
  "style_config": {"type": "path", "value": "style_config.json"},
  "asset_map": {"type": "path", "value": "asset_map.json"},
  "figures": []
}
```

## Stage 2 — The four-step deterministic closed loop

Step 1 — Execute the pipeline once, offline, with no network access, from `/app/work`:

```bash
python3 /skills/weekly-skill/scripts/series_ent_mf5bcf4.py --case /input/case.json --input /input --work /app/work --out /app/output/result.json
```

If `case.json` resides in a subfolder beneath `/input`, hand that exact file path to `--case` and its containing directory to `--input`; entries in `input_files` that start with `/input/` resolve on their own.

Step 2 — Read the compact stdout JSON (under 2 KB). Check `ok`, `status`, `missing_contract_paths`, the ratio of `svg_m2_pass` to `svg_total`, and `pdf_ok`. Never hand-edit SVG paths or coordinates.

Step 3 — Only when a flag is false or a declared path is absent, open the brief audit summaries (`/app/output/m2_audit.json` and `/app/output/result.json`, reading no more than 6000 characters from each). If the inputs sit in nested folders, rerun Step 1 once with `--input` aimed at the directory holding the series SVG assets directly. One retry is the maximum.

Step 4 — Confirm `/app/output/result.json` parses as JSON and that every declared `path` target exists inside `/app/output`. Then stop making tool calls and close with a brief plain-text summary.

## Stage 3 — What the pipeline enforces on its own

Asset and content fidelity:

- Separates small icon SVG files from multi-node series panels, consults `assets_map.json` alongside the case asset descriptors, and pairs icons through explicit node asset ids, roles, aliases, and label phrases.
- Injects the matched source icon vector geometry straight into each node group — no wrapper transforms, no raster images.
- Leaves original node counts, reading direction, labels, numbers, and physical units untouched.
- Applies longest-match canonical terminology from `terms.csv`, stores the original wording in `data-source-label`, and reports every mapping in the audit output.

Shared style lock and layout:

- Folds `font_rules.json`, `style.json`, and the case palette or role-color maps into a single token set, then stamps the resulting `style_id` on every panel and node group.
- Uses a clean sans-serif stack, case role strokes when provided (otherwise a colorblind-safe qualitative palette), light opaque tint fills, and uniform corner radii.
- Wraps labels without dropping characters, keeps numbers glued to their units, anchors connector endpoints where they meet node boundaries on the left/right/top/bottom sides, and nudges node labels so text boxes remain strictly inside node rectangles and never collide with icons.
- Parses structured added-panel instructions from `task.md` and synthesizes the requested panels under the same `style_id`, roles, assets, and link labels.

Print and export invariants (M2):

- Sets physical canvas width directly to 183.0 mm (landscape) or 89.0 mm (single-column portrait), with height <= 170 mm.
- Holds body text between 5.0 and 7.0 pt (panel tag letters at 8 pt bold) and keeps strokes at >= 0.5 pt.
- Restricts text fills to black or deep blue, achieving WCAG contrast >= 4.5:1 against the actual background fill.
- Premultiplies every alpha channel onto white, so no element carries opacity below 1 and no SMask is emitted.
- Writes PDFs at physical size with Type 42 TrueType embedding (`pdf.fonttype=42`, `ps.fonttype=42`, `svg.fonttype='none'`), audits DPI through recursive Form XObject CTM, and samples cubic S, quadratic T, and elliptical A path commands into true vector curves instead of straight chords.
- Rasterizes PNGs at 300 DPI from the vector PDF, composites over opaque white, and saves in RGB mode.

## Stage 4 — Failure handling and scope boundaries

- If the run returns a false flag or lists `missing_contract_paths`, diagnose from the audit digests before considering a single retry; never patch vector geometry by hand.
- Scanned raster inputs without vector labels limit layout recovery. Record that limitation candidly in `uncertainties` rather than fabricating scientific content.
- Optional dependencies (matplotlib, PyMuPDF, Pillow) sit behind guarded import fallbacks; pure-stdlib vector PDF and PNG writers keep the pipeline alive in minimal containers.
- `output_contract` and `case.json` remain the authority for filenames and status literals; the measured audit values, not assertions, populate the compliance fields of `result.json`.
