# FigSuite Series Harmonizer

Offline deterministic toolkit for scientific figure-series asset reuse, visual style unification, bilingual directive panel synthesis, and M2 publication compliance auditing.

## Quick Invocation

```bash
python3 scripts/harmonize_cli.py \
  --case examples/electrocatalysis_series_demo/case.json \
  --input examples/electrocatalysis_series_demo \
  --work /tmp/figsuite_work \
  --out /tmp/figsuite_out/result.json
```

Run the built-in 15-check deterministic verification suite:

```bash
python3 scripts/harmonize_cli.py --selftest
```

## Module Layout

- `scripts/harmonize_cli.py` — Offline CLI orchestrator (`--case`, `--input`, `--work`, `--out`/`--output`, `--selftest`).
- `scripts/figsuite/manifest_loader.py` — Case/manifest discovery, style token lock, icon registry, CSV/TSV terminology loader, inline series & bilingual task directive parser.
- `scripts/figsuite/vector_engine.py` — Alpha white premultiplication, WCAG 2.1 contrast engine, W3C F.6.5 Bezier/arc geometry, transform-free icon baking, multi-row grid separation, 4-way boundary-locked connectors, and SVG emitter.
- `scripts/figsuite/print_exporter.py` — Nature-width Type-42 TrueType PDF (Latin + CJK font resolution), 300-DPI white-flattened RGB PNG exporter, and pure-stdlib fallbacks.
- `scripts/figsuite/reuse_registry.py` — DOM read-back builder for reusable `style_config.json` and `asset_map.json` with SHA-256 icon provenance.
- `scripts/figsuite/compliance_verifier.py` — Disk read-back SVG, recursive `/Form` CTM PDF, and PNG border-clipping auditor plus bounded `result.json` contract packager.
- `examples/electrocatalysis_series_demo/` — Clean-room 3-panel electrocatalysis demo fixture.
- `references/SERIES_HARMONIZATION_SPEC.md` & `references/PRINT_AUDIT_INVARIANTS.md` — Technical specifications.
