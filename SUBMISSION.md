## 好任务

This Skill package solves a recurring scientific-communication problem: a figure family (for example a sorting panel, a leakage/encapsulation panel, and a QC panel) is assembled by different people at different times and therefore drifts in iconography, typography, stroke weight, and page geometry. The kit accepts the existing panel SVGs plus the supplied icon artwork and produces a harmonized series that reads as one visual grammar, together with an added or replacement panel synthesized under the same style identity.

Applicable scenarios include: multi-panel droplet, microfluidics, and assay schematics; process-flow diagrams where a small icon must be placed on the node it depicts; journal submissions that require a fixed physical canvas width; and any case where the panels must be delivered as editable SVG, print-grade PDF, and a 300 DPI preview PNG at once.

Typical inputs are `case.json` (task brief, palette, `input_files`, `output_contract`, asset descriptors) and the material tree under `/input`, which holds the per-panel SVGs, the icon SVG library, `assets_map.json`, `style.json`, `font_rules.json`, and `terms.csv`. The `output_contract` declares which files and keys are mandatory.

Expected deliverables in `/app/output` are `result.json` (compact JSON carrying every `output_contract` key, with `path` entries shaped `{"type": "path", "value": "<relative-file>"}`), `<stem>.svg` / `<stem>.png` / `<stem>.pdf` per harmonized or newly built panel, the series overview `figure.png` and `figure.pdf`, the reusable registries `style_config.json` and `asset_map.json`, and the measured audit digest `m2_audit.json`.

Explicit non-goals: the kit does not invent scientific content, does not reinterpret quantitative results, does not redraw icons that were never supplied as vector artwork, and does not recover a full vector label layout from scanned raster inputs. Such limitations are recorded candidly in `uncertainties` rather than papered over. This matters because silently "fixed" figures are worse than honest, traceable ones, and because the harmonized series must survive downstream print checks without manual vector surgery.

## 好作品

`SKILL.md` owns the workflow contract: the four-step closed loop, the `result.json` root schema, the `status` selection rule, and the routing of each concern to one script. The scripts under `/skills/weekly-skill/scripts/` carry the actual work and are invoked only through the documented entry point:

```bash
python3 /skills/weekly-skill/scripts/series_ent_mf5bcf4.py --case /input/case.json --input /input --work /app/work --out /app/output/result.json
```

`series_ent_mf5bcf4.py` is the orchestrator: it reads `case.json` and `output_contract`, separates small icon SVGs from multi-node panel SVGs, and sequences the remaining stage modules. `symbol_lib_m06ab49.py` pairs icons to nodes by asset id, role, alias, and label phrase, then injects the source icon vector geometry directly into the node group. `text_fit_g_mfe04d6.py` wraps labels without dropping characters, keeps numbers glued to units, and nudges text boxes inside node rectangles clear of icons. `palette_re_ma68061.py` folds `font_rules.json`, `style.json`, and the role color maps into a single token set and stamps the resulting `style_id`. `panel_comp_ma053f5.py` performs layout composition and connector anchoring on node boundaries, while `curve_geom_m158928.py` samples cubic, quadratic, and elliptical path commands into true vector curves. `color_metr_m4cfd2e.py` measures WCAG contrast and text-fill restrictions, `vector_ren_mdb9369.py` renders SVG and writes vector PDF with Type 42 embedding, `quality_au_m25abf8.py` produces `m2_audit.json`, and `reuse_mani_m0c7175.py` maintains `asset_map.json` and `style_config.json`.

Judgment and validation rules live in the pipeline, not in prose: node counts, reading direction, labels, and units are preserved; only canonical terminology from `terms.csv` is applied, with the original wording kept in `data-source-label`; physical canvas width is fixed at 183.0 mm landscape or 89.0 mm portrait; body text stays within the 5.0–7.0 pt band; strokes stay at or above 0.5 pt; alpha is premultiplied onto white so no element carries opacity below 1.

Runtime failure handling is deliberately distinct across three cases. Missing materials (no series input at all) yields `insufficient_input`. Insufficient evidence (scanned raster panels without vector labels) still produces deliverables but records the limitation in `uncertainties` and may set `partial`. Execution failure surfaces as a false flag or a populated `missing_contract_paths` in the compact stdout JSON, which is diagnosed from `m2_audit.json` and `result.json` before at most one retry with a corrected `--input` directory. Vector geometry is never patched by hand.

## 好效果

Verifiable quality control begins at the contract layer: `result.json` is checked for every root key required by `output_contract` sitting directly at the root, each declared entry validated against its declared type, and every `path` value confirmed to exist on disk inside `/app/output`. The `status` literal is rejected unless it belongs to the enum or allowed list declared in `output_contract`, falling back to `success`, `partial`, or `insufficient_input` per the documented rule.

Content traceability is checkable rather than asserted: terminology replacements store the original source wording in `data-source-label` and are enumerated in the audit output, so any quote or locator can be verified verbatim against the source files. Style harmony is checkable through the single `style_id` stamped on every panel and node group, which is derived from the merged token set in `style_config.json` and recorded in `asset_map.json`.

Byte-budget control keeps `result.json` compact: the pipeline targets well under 20,500 UTF-8 bytes with a hard ceiling of 21,800 and never above 22,528, so the compliance record cannot bloat or crowd out declared keys. Numeric fields in `consistency` and `m2_compliance` are read back from the files actually written, never emitted as asserted booleans.

Execution is deterministic and offline: no network access, fixed inputs from `/input`, scratch output confined to `/app/work`, and guarded optional imports (matplotlib, PyMuPDF, Pillow) backed by pure-stdlib vector PDF and PNG writers so the pipeline degrades gracefully in minimal containers. Local harness replay on the provided sample inputs confirms that `result.json` parses, that the stdout summary stays under 2 KB, and that the declared file set matches `output_contract` after a single pass.

