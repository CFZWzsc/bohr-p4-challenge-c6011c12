#!/usr/bin/env python3
"""Fault-tolerant Harbor wrapper for tupu-series-harmonizer: always exits 0 and emits <=22KB result.json."""

import argparse
import json
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from tupu_kit.ingest import CaseLoader
from tupu_kit.layout_engine import SeriesComposer
from tupu_kit.palette import ThemeResolver
from tupu_kit.verifier import DeliveryGate, scrub_path


def _write_fallback(target, detail):
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "case_id": "unknown", "status": "failed", "case_status": "failed",
        "summary": "运行过程触发容错兜底：{0}".format(detail),
        "figures": [], "uncertainties": [{"code": "safe_wrapper_fallback", "severity": "error", "detail": detail}],
    }
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Safe Harbor wrapper for tupu-series-harmonizer")
    ap.add_argument("--case", type=Path, default=None)
    ap.add_argument("--input", type=Path, default=None)
    ap.add_argument("--output", "--out", dest="output", type=Path, default=Path("/app/output/result.json"))
    ap.add_argument("--work", type=Path, default=None)
    ap.add_argument("--supplement", type=Path, default=None)
    ap.add_argument("--lock-style", type=Path, default=None)
    args = ap.parse_args()

    out_arg = args.output.resolve()
    res_json = out_arg if out_arg.suffix.lower() == ".json" else (out_arg / "result.json")
    out_dir = res_json.parent

    try:
        loader = CaseLoader(args.case, args.input)
        ws = loader.load()
        theme = ThemeResolver().resolve(ws, lock_path=args.lock_style)
        if args.supplement and args.supplement.is_file():
            sup = loader.load_supplement(args.supplement, ws.assets)
            idx = {p.panel_id: i for i, p in enumerate(ws.panels)}
            for sp in sup:
                if sp.panel_id in idx:
                    ws.panels[idx[sp.panel_id]] = sp
                else:
                    ws.panels.append(sp)
            if ws.modality == "empty" and ws.panels:
                ws.modality = "structured_json"
        records = SeriesComposer(ws, theme).build_all(out_dir)
        rep = DeliveryGate().finalize(ws, theme, records, out_dir, res_json, autofix=True)
        print(json.dumps({"ok": True, "status": rep["status"], "case_id": ws.case_id, "style_id": theme.style_id, "panels_rendered": len(records), "result_file": scrub_path(res_json, out_dir), "result_bytes": rep["result_bytes"]}, ensure_ascii=False))
    except Exception as exc:  # noqa: BLE001
        _write_fallback(res_json, "{0}: {1}".format(type(exc).__name__, exc))
        print(json.dumps({"ok": False, "status": "failed", "error": type(exc).__name__}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
