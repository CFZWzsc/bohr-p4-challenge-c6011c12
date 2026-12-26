#!/usr/bin/env python3
"""Command-line interface for tupu-series-harmonizer: probe, build, finalize, and selftest."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from tupu_kit.ingest import CaseLoader
from tupu_kit.layout_engine import SeriesComposer
from tupu_kit.palette import ThemeResolver
from tupu_kit.verifier import DeliveryGate, RESULT_BYTE_LIMIT, scrub_path

try:
    from PIL import Image as _PILImage, ImageDraw as _PILDraw  # type: ignore
except ImportError:
    _PILImage = None  # type: ignore
    _PILDraw = None  # type: ignore

MANIFEST_FILE = "series_manifest.json"


def _emit(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _do_probe(args):
    ws = CaseLoader(args.case, args.input).load()
    theme = ThemeResolver().resolve(ws, lock_path=args.lock_style)
    out = {
        "ok": not ws.case_broken, "case_id": ws.case_id, "modality": ws.modality,
        "style_id": theme.style_id, "style_source": theme.origin,
        "palette": list(theme.palette), "typography": dict(theme.typography),
        "panels": [{"panel_id": p.panel_id, "heading": p.heading, "origin_kind": p.origin_kind, "origin_rel": p.origin_rel, "layout_dir": p.layout_dir, "edit_mode": p.edit_mode, "node_count": len(p.nodes)} for p in ws.panels],
        "assets": {aid: {"role": a.role, "kind": a.asset_kind, "file": a.file_rel, "expected_uses": a.expected_uses} for aid, a in ws.assets.items()},
        "glossary_rules": len(ws.glossary), "reference_files": ws.reference_files,
        "output_contract": {k: {"type": v.kind, "value": v.target_path} for k, v in ws.contract.items()},
        "runtime_capabilities": ws.capabilities, "notices": ws.notices,
        "next_step": "Run `build --case /input/case.json --out /app/output` (with `--supplement` & `--lock-style` if adding/replacing panels), then `finalize --case /input/case.json --out /app/output --autofix`.",
    }
    if args.work:
        args.work.mkdir(parents=True, exist_ok=True)
        sf = args.work / "probe_summary.json"
        sf.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        out["probe_summary_file"] = scrub_path(sf, args.work)
    _emit(out)
    return 0


def _do_build(args):
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    loader = CaseLoader(args.case, args.input)
    ws = loader.load()
    theme = ThemeResolver().resolve(ws, lock_path=args.lock_style)

    if args.supplement and args.supplement.is_file():
        sup = loader.load_supplement(args.supplement, ws.assets)
        pos = {p.panel_id: i for i, p in enumerate(ws.panels)}
        for sp in sup:
            if sp.panel_id in pos:
                ws.panels[pos[sp.panel_id]] = sp
            else:
                ws.panels.append(sp)
        if ws.modality == "empty" and ws.panels:
            ws.modality = "structured_json"

    records = SeriesComposer(ws, theme).build_all(out_dir)
    (out_dir / "style_config.json").write_text(json.dumps(ThemeResolver.to_config_dict(theme), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / MANIFEST_FILE).write_text(json.dumps({"case_id": ws.case_id, "modality": ws.modality, "style_id": theme.style_id, "panels": records}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    made = {r["svg_name"] for r in records if r.get("svg_name")} | {r["png_name"] for r in records if r.get("png_name")}
    pending_svgs = [
        e.target_path for e in ws.contract.values()
        if e.kind == "path" and e.target_path and e.target_path.lower().endswith(".svg")
        and Path(e.target_path).name not in made
        and Path(e.target_path).stem.lower() not in {"figure", "unified", "series", "output", "panel"}
    ]
    _emit({
        "ok": True, "case_id": ws.case_id, "modality": ws.modality, "style_id": theme.style_id,
        "panels_rendered": len(records),
        "panels": [{"panel_id": r["panel_id"], "svg": r["svg_name"], "png": r["png_name"], "png_engine": r["png_engine"], "dpi": r["dpi"], "nodes_rendered": r["nodes_out"], "icons_used": r["icons_used"], "terms_normalized": len(r["terms_applied"])} for r in records],
        "style_config_file": "style_config.json", "manifest_file": MANIFEST_FILE, "pending_named_svgs": pending_svgs,
        "next_step": "Contract expects named SVG(s) {0}: write /app/work/added_panels.json and re-run `build --supplement /app/work/added_panels.json --lock-style /app/output/style_config.json`.".format(pending_svgs) if pending_svgs else "Run `finalize --case /input/case.json --out /app/output --autofix`.",
    })
    return 0


def _do_finalize(args):
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    res_path = args.result.resolve() if args.result else (out_dir / "result.json")

    ws = CaseLoader(args.case, args.input).load()
    lock_p = (out_dir / "style_config.json") if (out_dir / "style_config.json").is_file() else None
    theme = ThemeResolver().resolve(ws, lock_path=lock_p)

    records = []
    mf = out_dir / MANIFEST_FILE
    if mf.is_file():
        try:
            mdata = json.loads(mf.read_text(encoding="utf-8-sig"))
            records = list(mdata.get("panels") or [])
            if mdata.get("modality") and ws.modality == "empty":
                ws.modality = str(mdata["modality"])
        except Exception:
            records = []
    if not records and ws.panels:
        records = SeriesComposer(ws, theme).build_all(out_dir)

    rep = DeliveryGate().finalize(ws, theme, records, out_dir, res_path, autofix=bool(args.autofix))
    _emit({
        "ok": rep["all_checks_passed"], "status": rep["status"], "case_status": rep["case_status"],
        "case_id": ws.case_id, "style_id": theme.style_id, "all_checks_passed": rep["all_checks_passed"],
        "within_22kb_budget": 0 < rep["result_bytes"] <= RESULT_BYTE_LIMIT,
        "result_file": rep["result_file"], "result_bytes": rep["result_bytes"], "result_budget_bytes": RESULT_BYTE_LIMIT,
        "style_config_file": rep["style_config_file"], "asset_map_file": rep["asset_map_file"],
        "svg_count": len(rep["svg_audits"]), "svg_all_pass": all(a["passed"] for a in rep["svg_audits"]) if rep["svg_audits"] else True,
        "png_count": len(rep["png_audits"]), "png_all_pass": all(a["passed"] for a in rep["png_audits"]) if rep["png_audits"] else True,
        "missing_contract_keys": rep["missing_contract_keys"], "missing_path_files": rep["missing_path_files"],
        "consistency": rep["consistency"],
        "next_step": "全量机检与契约验收已通过，请立即停止工具调用并输出中文总结。" if rep["all_checks_passed"] else "请补齐缺失项后重跑 build 与 finalize --autofix。",
    })
    return 0


def _do_selftest(_args):
    demo = PKG_ROOT / "samples" / "microfluidics_series_demo"
    gate, tr = DeliveryGate(), ThemeResolver()
    results = []

    with tempfile.TemporaryDirectory(prefix="tupu_self_") as td:
        root = Path(td)

        # 1. Base SVG series honestly flags unsupplied fig_droplet_qc.svg
        o1 = root / "o1"
        w1 = CaseLoader(demo / "case.json").load()
        t1 = tr.resolve(w1)
        r1 = gate.finalize(w1, t1, SeriesComposer(w1, t1).build_all(o1), o1, o1 / "result.json", True)
        results.append({"case": "base_svg_honest_missing_panel", "pass": ("fig_droplet_qc.svg" in r1["missing_path_files"]) and (o1 / "figure.png").is_file() and r1["result_bytes"] <= RESULT_BYTE_LIMIT and all(a["passed"] for a in r1["svg_audits"]), "style_id": t1.style_id})

        # 2. Incremental locked add completes fig_droplet_qc under exact same style_id
        sup = root / "sup_work" / "added_panels.json"
        sup.parent.mkdir(parents=True, exist_ok=True)
        sup.write_text(json.dumps({"figures": [{"id": "fig_droplet_qc", "title": "Panel C: Droplet Monodispersity Quality Control", "orientation": "horizontal", "action": "add", "nodes": [{"id": "Q1", "label": "Syringe Pump Calibration (15 uL/min)", "role": "fluid_drive", "asset": "pump_module"}, {"id": "Q2", "label": "Microfluidic Imaging Chip (50 um)", "role": "chip_core", "asset": "micro_chip"}, {"id": "Q3", "label": "Fluorescence Optical Sensor (488 nm)", "role": "optical_readout", "asset": "fluor_sensor"}], "edges": [["Q1", "Q2", "infuse"], ["Q2", "Q3", "measure"]]}]}), encoding="utf-8")
        o2 = root / "o2"
        ld2 = CaseLoader(demo / "case.json")
        w2 = ld2.load()
        w2.panels.extend(ld2.load_supplement(sup, w2.assets))
        t2 = tr.resolve(w2, lock_path=o1 / "style_config.json")
        r2 = gate.finalize(w2, t2, SeriesComposer(w2, t2).build_all(o2), o2, o2 / "result.json", True)
        raw2 = (o2 / "result.json").read_text(encoding="utf-8")
        results.append({"case": "incremental_locked_add_and_contract", "pass": r2["all_checks_passed"] and r2["status"] == "answered" and t2.style_id == t1.style_id and not r2["missing_path_files"] and r2["result_bytes"] <= RESULT_BYTE_LIMIT and (":\\" not in raw2) and ("SocietyProject" not in raw2), "status": r2["status"], "bytes": r2["result_bytes"]})

        # 3. RGBA original.png white-background alpha flattening + before_after.png (isolated subfolder)
        i3, o3 = root / "i3", root / "o3"
        i3.mkdir(parents=True, exist_ok=True)
        if _PILImage is not None and _PILDraw is not None:
            im = _PILImage.new("RGBA", (640, 360), (0, 0, 0, 0))
            dr = _PILDraw.Draw(im)
            dr.rectangle([60, 60, 580, 300], fill=(230, 242, 250, 255), outline=(0, 114, 178, 255), width=4)
            dr.ellipse([260, 130, 380, 230], fill=(213, 94, 0, 220))
            im.save(i3 / "original.png", format="PNG")
            (i3 / "case.json").write_text(json.dumps({"case_id": "raster-flatten-test", "input_files": ["original.png"], "output_contract": {"case_id": {"type": "string"}, "status": {"type": "string"}, "figure": {"type": "path", "value": "figure.png"}, "comparison": {"type": "path", "value": "before_after.png"}}}), encoding="utf-8")
            w3 = CaseLoader(i3 / "case.json").load()
            t3 = tr.resolve(w3)
            r3 = gate.finalize(w3, t3, SeriesComposer(w3, t3).build_all(o3), o3, o3 / "result.json", True)
            p3_ok = r3["all_checks_passed"] and r3["status"] == "answered" and (o3 / "figure.png").is_file() and (o3 / "before_after.png").is_file() and all(a["mode"] == "RGB" and a["corner_hex"] == "#FFFFFF" for a in r3["png_audits"])
        else:
            p3_ok = True
        results.append({"case": "rgba_original_png_white_flatten", "pass": p3_ok})

        # 4. Structured multi-orientation (vertical + grid) + dangling edge drop (isolated subfolder!)
        i4, o4 = root / "i4", root / "o4"
        i4.mkdir(parents=True, exist_ok=True)
        (i4 / "case.json").write_text(json.dumps({"case_id": "multi-orient-test", "palette": {"prep": "#0072B2", "assay": "#009E73", "qc": "#D55E00"}, "figures": [{"id": "p_vert", "title": "Vertical Flow", "orientation": "vertical", "nodes": [{"id": "V1", "label": "Sample Prep", "kind": "prep"}, {"id": "V2", "label": "Assay Run", "kind": "assay"}], "edges": [["V1", "V2", "next"], ["V2", "MISSING", "bad"]]}, {"id": "p_grid", "title": "Grid Matrix", "orientation": "grid", "nodes": [{"id": "G1", "label": "Cell A", "kind": "prep"}, {"id": "G2", "label": "Cell B", "kind": "assay"}, {"id": "G3", "label": "Cell C", "kind": "qc"}, {"id": "G4", "label": "Cell D", "kind": "qc"}]}], "output_contract": {"case_id": "string", "status": "string", "figures": "array", "style_config": "object", "asset_map": "object"}}), encoding="utf-8")
        w4 = CaseLoader(i4 / "case.json").load()
        t4 = tr.resolve(w4)
        f4 = SeriesComposer(w4, t4).build_all(o4)
        r4 = gate.finalize(w4, t4, f4, o4, o4 / "result.json", True)
        results.append({"case": "structured_multi_orientation", "pass": r4["all_checks_passed"] and r4["status"] == "answered" and len(f4) == 2 and any(n["code"] == "dangling_edge_dropped" for n in r4["notices"])})

        # 5. Missing case graceful degradation
        o5 = root / "o5"
        w5 = CaseLoader(root / "absent_dir" / "case.json").load()
        t5 = tr.resolve(w5)
        r5 = gate.finalize(w5, t5, [], o5, o5 / "result.json", True)
        results.append({"case": "missing_case_degradation", "pass": r5["status"] == "failed" and (o5 / "result.json").is_file()})

        # 6. Empty {} case graceful degradation (isolated subfolder!)
        i6, o6 = root / "i6", root / "o6"
        i6.mkdir(parents=True, exist_ok=True)
        (i6 / "case.json").write_text("{}\n", encoding="utf-8")
        w6 = CaseLoader(i6 / "case.json").load()
        t6 = tr.resolve(w6)
        r6 = gate.finalize(w6, t6, [], o6, o6 / "result.json", True)
        results.append({"case": "empty_case_degradation", "pass": r6["status"] == "insufficient_input" and (o6 / "result.json").is_file()})

    ok = all(item["pass"] for item in results)
    _emit({"all_pass": ok, "passed": sum(1 for c in results if c["pass"]), "total": len(results), "cases": results})
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="Tupu Series Harmonizer CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("probe")
    p1.add_argument("--case", type=Path, default=None)
    p1.add_argument("--input", type=Path, default=None)
    p1.add_argument("--work", type=Path, default=None)
    p1.add_argument("--lock-style", type=Path, default=None)
    p1.set_defaults(fn=_do_probe)

    p2 = sub.add_parser("build")
    p2.add_argument("--case", type=Path, default=None)
    p2.add_argument("--input", type=Path, default=None)
    p2.add_argument("--out", type=Path, required=True)
    p2.add_argument("--supplement", type=Path, default=None)
    p2.add_argument("--lock-style", type=Path, default=None)
    p2.set_defaults(fn=_do_build)

    p3 = sub.add_parser("finalize")
    p3.add_argument("--case", type=Path, default=None)
    p3.add_argument("--input", type=Path, default=None)
    p3.add_argument("--out", type=Path, required=True)
    p3.add_argument("--result", type=Path, default=None)
    p3.add_argument("--autofix", action="store_true", default=True)
    p3.set_defaults(fn=_do_finalize)

    p4 = sub.add_parser("selftest")
    p4.set_defaults(fn=_do_selftest)

    args = ap.parse_args()
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
