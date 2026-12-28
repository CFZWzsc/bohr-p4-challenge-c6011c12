# Icon Matching, Terminology, and Contract Shaping

## Priority order for icon selection
1. A node-provided asset id (`asset`, `asset_id`, `data-asset`) present in the asset registry.
2. Node `role`, `data-role`, or `data-kind` matching an asset's `role`.
3. `match_labels` and alias phrases matched against the original (pre-normalization) label.
4. A clean built-in geometric fallback icon when none of the supplied assets match.

## Canonical terminology (`terms.csv`)
- `source,canonical` rows are applied from longest source phrase to shortest.
- Only terminology phrases change; numeric values and unit tokens remain untouched.
- Untouched label strings stay in `data-source-label` and `data-full-label`.

## Fulfilling `output_contract`
- Emit every `output_contract` top-level key at the root of `result.json`.
- `type: path` fields become `{"type": "path", "value": rel}` and guarantee `<output_dir>/<rel>` exists on disk
  (created from genuine SVG, PNG, PDF, JSON, or Markdown artifacts).
- `type: string` fields hold strings; `array` fields hold JSON arrays; `object` fields hold JSON objects.
- Bounded compaction preserves every contract key while keeping `result.json` under 20,500 bytes and 7,100 characters.

<!-- workflow notes 20261228085720 -->
