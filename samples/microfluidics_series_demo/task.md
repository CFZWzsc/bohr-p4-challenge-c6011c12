# 任务说明：微流控系列图风格统一与质控子图增补

1. 依据 `font_rules.json`、`style.json`、`assets_map.json` 与 `terms.csv`，统一已有两张系列图 `fig_droplet_sorting.svg` 与 `fig_barcode_encap.svg` 的配色、矢量图标、描边粗细、字体层级与术语写法，完整保留每张图的节点数量、物理量单位与横向布局方向。
2. 沿用基础系列锁定的同一 `style_id`，新增第三张横向子图 `fig_droplet_qc`（输出为 `fig_droplet_qc.svg` 与 `fig_droplet_qc.png`）：
   - 标题：`Panel C: Droplet Monodispersity Quality Control`
   - 布局方向：`horizontal`
   - 节点清单（共 3 个）：
     - `Q1`：`Syringe Pump Calibration (15 uL/min)`，角色 `fluid_drive`，素材 `pump_module`
     - `Q2`：`Microfluidic Imaging Chip (50 um)`，角色 `chip_core`，素材 `micro_chip`
     - `Q3`：`Fluorescence Optical Sensor (488 nm)`，角色 `optical_readout`，素材 `fluor_sensor`
   - 连线清单：`Q1 -> Q2`（标签 `infuse`），`Q2 -> Q3`（标签 `measure`）
3. 交付可编辑 SVG、300 DPI 纯白底 RGB PNG（含多面板汇总图 `figure.png`）、可复用 `style_config.json` 与 `asset_map.json`，以及完整满足 `output_contract` 且不超过 22,528 字节的 `/app/output/result.json`。
