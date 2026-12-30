# Electrocatalysis Figure Series Harmonization Task

Unify `ecat_synthesis.svg` and `ecat_operando.svg` under one locked `style_id`, baking reusable vector icons from `assets_map.json` into matching stages and applying `terms.csv` without altering numeric quantities or units.

1. **Add a new horizontal 3-node panel** `ecat_stability_qc` titled `Panel C: 100 h Chronopotentiometry Stability QC`:
   - `S1`: `Constant-Current Drive (10mA/cm2)` (role=`electrochemical_drive`, asset=`potentiostat_icon`)
   - `S2`: `Gas-Diffusion CO2RR Flow Cell (0.1 M KHCO3)` (role=`reactor_cell`, asset=`flow_cell_icon`)
   - `S3`: `Post-Run XAS det Oxidation Check` (role=`operando_spectroscopy`, asset=`xas_detector_icon`)
   - Edges: `S1 -> S2` (`bias`), `S2 -> S3` (`probe`).
