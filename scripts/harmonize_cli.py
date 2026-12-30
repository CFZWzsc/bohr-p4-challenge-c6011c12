#!/usr/bin/env python3
"""Deterministic CLI entrypoint for scientific figure-series asset & style harmonization."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import zlib
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from figsuite.compliance_verifier import ComplianceAuditor, ContractPackager  # noqa: E402
from figsuite.manifest_loader import CaseLoader, TermRule  # noqa: E402
from figsuite.print_exporter import PrintExporter, StdlibPdfWriter, write_stdlib_png_rgb  # noqa: E402
from figsuite.vector_engine import (  # noqa: E402
    ColorEngine,
    IconVault,
    PathGeometry,
    SeriesHarmonizer,
    TerminologyNormalizer,
)


def run_pipeline(
    case_path: Path | None,
    input_root: Path | None,
    work_dir: Path,
    result_path: Path,
) -> dict[str, Any]:
    """Executes the full load -> harmonize -> export -> read-back audit pipeline safely."""
    work_dir.mkdir(parents=True, exist_ok=True)
    if result_path.suffix.lower() != ".json":
        result_path = result_path / "result.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)

    loader = CaseLoader(
        case_path=case_path,
        input_root=input_root,
        work_dir=work_dir,
        result_path=result_path,
    )
    bundle = loader.load()

    harmonizer = SeriesHarmonizer(bundle)
    panels = harmonizer.harmonize_all()

    exporter = PrintExporter(out_dir=bundle.out_dir, dpi=bundle.style.dpi)
    exports = exporter.export_series(panels)

    auditor = ComplianceAuditor()
    svg_audits = [auditor.audit_svg(p) for p in panels]
    expect_ff2 = exports.pdf_backend == "matplotlib_type42"
    pdf_audits = [auditor.audit_pdf(pdf_p, expect_fontfile2=expect_ff2) for pdf_p in exports.panel_pdfs.values()]
    if exports.overview_pdf is not None and exports.overview_pdf.is_file():
        pdf_audits.append(auditor.audit_pdf(exports.overview_pdf, expect_fontfile2=expect_ff2))
    png_audits = [auditor.audit_png(png_p) for png_p in exports.panel_pngs.values()]
    if exports.overview_png is not None and exports.overview_png.is_file():
        png_audits.append(auditor.audit_png(exports.overview_png))

    packager = ContractPackager(bundle)
    return packager.write_deliverables(
        panels=panels,
        exports=exports,
        svg_audits=svg_audits,
        pdf_audits=pdf_audits,
        png_audits=png_audits,
    )


def _emit_compact_stdout(payload: dict[str, Any]) -> None:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if len(raw.encode("utf-8")) > 1950:
        slim = {
            "ok": payload.get("ok"),
            "case_id": payload.get("case_id"),
            "status": payload.get("status"),
            "style_id": payload.get("style_id"),
            "panels": payload.get("panels"),
            "svg_m2_pass": payload.get("svg_m2_pass"),
            "svg_total": payload.get("svg_total"),
            "pdf_ok": payload.get("pdf_ok"),
            "png_ok": payload.get("png_ok"),
            "missing_contract_paths": payload.get("missing_contract_paths", [])[:5],
            "result_bytes": payload.get("result_bytes"),
        }
        raw = json.dumps(slim, ensure_ascii=False, separators=(",", ":"))
    print(raw)


def _build_synthetic_ctm_pdf(out_pdf: Path) -> None:
    """Creates a minimal valid PDF with nested /Subtype /Form XObject + /Matrix + /Image for CTM DPI testing."""
    # Outer page scales by [2 0 0 2 0 0] cm, Form /Matrix scales [0.5 0 0 0.5 0 0],
    # inside Form draws unit image at [72 0 0 72 0 0] cm -> net 1 inch x 1 inch for a 300x300 px image -> 300.0 DPI!
    form_stream = b"q 72 0 0 72 0 0 cm /Im1 Do Q\n"
    page_stream = b"q 2 0 0 2 0 0 cm /Fm1 Do Q\n"
    img_bytes = zlib.compress(b"\xff\xff\xff" * 4)

    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 518.74 200] /Resources << /XObject << /Fm1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(page_stream)} >>\nstream\n".encode("ascii") + page_stream + b"endstream",
        (
            f"<< /Type /XObject /Subtype /Form /BBox [0 0 100 100] /Matrix [0.5 0 0 0.5 0 0] "
            f"/Resources << /XObject << /Im1 6 0 R >> >> /Length {len(form_stream)} >>\nstream\n"
        ).encode("ascii")
        + form_stream
        + b"endstream",
        (
            f"<< /Type /XObject /Subtype /Image /Width 300 /Height 300 /ColorSpace /DeviceRGB "
            f"/BitsPerComponent 8 /Filter /FlateDecode /Length {len(img_bytes)} >>\nstream\n"
        ).encode("ascii")
        + img_bytes
        + b"\nendstream",
        b"<< /Type /Font /Subtype /TrueType /BaseFont /DejaVuSans /FontDescriptor 8 0 R >>",
        b"<< /Type /FontDescriptor /FontName /DejaVuSans /FontFile2 9 0 R >>",
        b"<< /Length 4 >>\nstream\n0000\nendstream",
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offs = [0]
    for i, body in enumerate(objs, start=1):
        offs.append(len(buf))
        buf.extend(f"{i} 0 obj\n".encode("ascii") + body + b"\nendobj\n")
    xref = len(buf)
    buf.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offs[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    out_pdf.write_bytes(bytes(buf))


def run_selftest() -> int:
    """Runs 15 self-contained deterministic verification tests."""
    results: dict[str, bool] = {}

    # Test 1: Color premultiplication & WCAG contrast >= 14.0:1 on white title ink
    flat = ColorEngine.flatten_to_opaque_hex("rgba(0, 114, 178, 0.5)")
    tint = ColorEngine.make_tint("#0072B2", white_fraction=0.89)
    ink_body = ColorEngine.select_compliant_ink(tint, prefer_blue=False)
    ink_title = ColorEngine.select_compliant_ink("#FFFFFF", prefer_blue=True)
    results["color_wcag_premultiply"] = (
        flat == "#80B8D8"
        and ink_body == "#000000"
        and ink_title == "#002855"
        and ColorEngine.contrast_ratio(ink_body, tint) >= 14.0
        and ColorEngine.contrast_ratio(ink_title, "#FFFFFF") >= 14.0
    )

    # Test 2: Path curve & elliptical arc sampling with max error bound
    d_expr = "M 10 50 C 25 10 55 10 70 50 S 115 90 130 50 Q 150 15 170 50 T 210 50 A 30 20 0 01270 50 Z"
    subpaths, max_arc_err = PathGeometry.flatten_path(d_expr)
    results["path_bezier_arc_sampling"] = (
        len(subpaths) == 1 and subpaths[0].closed and len(subpaths[0].points) >= 40 and max_arc_err < 0.05
    )

    # Test 3: Longest-phrase terminology normalization preserving numbers/units
    norm = TerminologyNormalizer(
        [
            TermRule("TEM", "Electron Microscopy"),
            TermRule("TEM Acquisition", "Cryo-TEM Acquisition"),
            TermRule("300kV", "300 kV"),
        ]
    )
    out_lbl, applied = norm.apply("TEM Acquisition 300kV (-180 C)", "series_a", "n1")
    results["terms_longest_match_units"] = (
        out_lbl == "Cryo-TEM Acquisition 300 kV (-180 C)" and len(applied) == 2
    )

    with tempfile.TemporaryDirectory(prefix="figsuite_test_") as td:
        tmp = Path(td)

        # Test 4: Icon priority matching & transform-free vector baking
        icon_svg = tmp / "laser_source.svg"
        icon_svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
            '<g transform="translate(2,2)"><rect x="2" y="8" width="16" height="12" fill="#e6f2fa" stroke="#0072B2"/>'
            '<line x1="18" y1="14" x2="26" y2="14" stroke="#0072B2"/></g></svg>',
            encoding="utf-8",
        )
        from figsuite.manifest_loader import AssetDescriptor

        vault = IconVault(
            {
                "laser_source": AssetDescriptor(
                    asset_id="laser_source",
                    role="excitation_source",
                    file_path=icon_svg,
                    aliases=("Diode Laser", "532 nm"),
                    source_ref="laser_source.svg",
                )
            }
        )
        m1 = vault.match_node("laser_source", "", "Unrelated", "n1")
        m2 = vault.match_node("", "excitation_source", "Unrelated", "n2")
        m3 = vault.match_node("", "", "532 nm Diode Laser Pump", "n3")
        m4 = vault.match_node("", "", "Unknown Step", "n4")
        baked = "\n".join(vault.render_icon_svg("laser_source", 10.0, 20.0, 24.0, "#0072B2", "#FFFFFF", 1.2))
        results["icon_priority_and_baking"] = (
            m1[2] == "explicit_asset_id"
            and m2[2] == "role_match"
            and m3[2] == "alias_label_match"
            and m4[2] == "geometric_fallback"
            and "transform=" not in baked
            and "<image" not in baked
        )

        # Test 5: Full end-to-end multi-panel + added QC panel + M2 read-back verification
        in_dir = tmp / "case_e2e"
        out_dir = tmp / "out_e2e"
        work_dir = tmp / "work_e2e"
        in_dir.mkdir()
        (in_dir / "laser_source.svg").write_text(icon_svg.read_text(encoding="utf-8"), encoding="utf-8")
        (in_dir / "assets_map.json").write_text(
            json.dumps({"laser_source": {"file": "laser_source.svg", "role": "excitation_source", "aliases": ["Laser", "532nm"]}}),
            encoding="utf-8",
        )
        (in_dir / "style.json").write_text(
            json.dumps({"palette": {"excitation_source": "#0072B2", "signal_detector": "#D55E00"}, "stroke_width": 1.1}),
            encoding="utf-8",
        )
        (in_dir / "terms.csv").write_text("source,canonical\n532nm,532 nm\nCCD det,CCD Detector\n", encoding="utf-8")
        (in_dir / "series_a.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 260">'
            '<text x="24" y="34" font-family="Times New Roman" font-size="18">Panel A: Raman Bench</text>'
            '<g id="n-laser"><rect x="28" y="92" width="210" height="72" fill="#ffd8cc" stroke="#aa3311"/>'
            '<text x="48" y="132" font-size="14">532nm Laser Pump (15 mW)</text></g>'
            '<line x1="238" y1="128" x2="310" y2="128" stroke="#222"/>'
            '<g id="n-det"><rect x="310" y="92" width="210" height="72" fill="#ddccff" stroke="#5500aa"/>'
            '<text x="330" y="132" font-size="14">Back-Illuminated CCD det (-70 C)</text></g></svg>',
            encoding="utf-8",
        )
        (in_dir / "task.md").write_text(
            "Harmonize series_a.svg and add series_c.svg: Laser Verification --[532nm]--> Alignment Check -> Detector QC",
            encoding="utf-8",
        )
        (in_dir / "case.json").write_text(
            json.dumps(
                {
                    "case_id": "selftest-e2e",
                    "input_files": ["series_a.svg", "style.json", "assets_map.json", "laser_source.svg", "terms.csv"],
                    "output_contract": {
                        "case_id": {"type": "string"},
                        "status": {"type": "string", "enum": ["success", "partial", "insufficient_input"]},
                        "series_a_svg": {"type": "path", "value": "series_a.svg"},
                        "series_c_svg": {"type": "path", "value": "series_c.svg"},
                        "overview_png": {"type": "path", "value": "figure.png"},
                        "style_config": {"type": "string"},
                        "asset_map": {"type": "string"},
                        "figures": {"type": "array"},
                    },
                }
            ),
            encoding="utf-8",
        )
        summary = run_pipeline(in_dir / "case.json", in_dir, work_dir, out_dir / "result.json")
        res_doc = json.loads((out_dir / "result.json").read_text(encoding="utf-8"))
        style_doc = json.loads((out_dir / "style_config.json").read_text(encoding="utf-8"))
        asset_doc = json.loads((out_dir / "asset_map.json").read_text(encoding="utf-8"))
        all_out_json_text = "\n".join(
            (out_dir / fn).read_text(encoding="utf-8")
            for fn in ("result.json", "style_config.json", "asset_map.json", "m2_audit.json")
        )
        laser_meta = asset_doc.get("registered_assets", {}).get("laser_source", {})
        no_host_path_leak = (str(tmp) not in all_out_json_text) and (str(tmp).replace("\\", "/") not in all_out_json_text)
        results["end_to_end_series_and_added_panel"] = (
            summary["ok"] is True
            and res_doc["status"] == "success"
            and summary["panels"] == 2
            and summary["svg_m2_pass"] == 2
            and summary["pdf_ok"] is True
            and summary["png_ok"] is True
            and summary["missing_contract_paths"] == []
            and summary["result_bytes"] <= 20500
            and res_doc["m2_compliance"]["text_overlaps"] == 0
            and res_doc["m2_compliance"]["text_box_overflows"] == 0
            and res_doc["m2_compliance"]["icon_text_overlaps"] == 0
            and res_doc["m2_compliance"]["edge_clipped_count"] == 0
            and res_doc["m2_compliance"]["type3_fonts"] == 0
            and res_doc["m2_compliance"]["min_wcag_contrast"] >= 14.0
            and res_doc["m2_compliance"]["pdf_fonttype"] == 42
            and res_doc["m2_compliance"]["recursive_form_ctm_dpi_audited"] is True
            and res_doc["m2_compliance"]["four_way_edge_boundary_lock"] is True
            and res_doc["consistency"]["uniform_style_id"] is True
            and res_doc["content_preservation"]["nodes_and_orientation_preserved"] is True
            and len(res_doc["content_preservation"]["terms_csv_replacements"]) >= 2
            and len(res_doc["asset_reuse"]) == 1
            and all("orientation" in f and "node_count_input" in f and "action" in f and "labels" in f for f in res_doc["figures"])
            and bool(style_doc.get("role_colors"))
            and style_doc.get("palette_source") == "case_style_config"
            and len(style_doc.get("palette", [])) == 2
            and bool(style_doc.get("role_icons"))
            and bool(style_doc.get("panel_sizes_mm"))
            and bool(style_doc.get("layout_and_export_rules"))
            and isinstance(laser_meta.get("source_sha256"), str)
            and len(laser_meta["source_sha256"]) == 64
            and laser_meta.get("reuse_count", 0) >= 1
            and bool(laser_meta.get("used_in"))
            and bool(asset_doc.get("role_to_asset"))
            and bool(asset_doc.get("asset_coverage"))
            and bool(asset_doc.get("reuse_protocol"))
            and no_host_path_leak
        )

        # Test 6: Recursive Form XObject CTM DPI audit
        ctm_pdf = tmp / "nested_form_ctm.pdf"
        _build_synthetic_ctm_pdf(ctm_pdf)
        auditor = ComplianceAuditor()
        ctm_rep = auditor.audit_pdf(ctm_pdf, expect_fontfile2=True)
        results["recursive_form_xobject_ctm_dpi"] = (
            ctm_rep.form_xobjects_walked == 1
            and ctm_rep.raster_images_found == 1
            and ctm_rep.min_effective_dpi is not None
            and abs(ctm_rep.min_effective_dpi - 300.0) < 0.5
            and ctm_rep.pdf_ok is True
        )

        # Test 7: 3-state graceful handling on missing and corrupt inputs
        miss_out = tmp / "out_missing" / "result.json"
        miss_sum = run_pipeline(tmp / "nope" / "case.json", tmp / "nope", tmp / "w_miss", miss_out)
        bad_dir = tmp / "bad_in"
        bad_dir.mkdir()
        (bad_dir / "case.json").write_text("{corrupt json", encoding="utf-8")
        (bad_dir / "broken.svg").write_text("<svg><unclosed>", encoding="utf-8")
        bad_out = tmp / "out_bad" / "result.json"
        bad_sum = run_pipeline(bad_dir / "case.json", bad_dir, tmp / "w_bad", bad_out)
        results["three_state_missing_and_corrupt"] = (
            miss_sum["status"] == "insufficient_input"
            and bad_sum["status"] == "insufficient_input"
            and miss_out.is_file()
            and bad_out.is_file()
        )

        # Test 8: Pure-stdlib PDF & PNG fallback writers
        fb_pdf = tmp / "fallback.pdf"
        fb_png = tmp / "fallback.png"
        StdlibPdfWriter.write_pdf([out_dir / "series_a.svg"], fb_pdf)
        write_stdlib_png_rgb(fb_png, 32, 32, b"\xff\xff\xff" * (32 * 32), dpi=300)
        dpi_x, dpi_y = ComplianceAuditor._read_png_phys_dpi(fb_png.read_bytes())
        results["stdlib_fallback_writers"] = (
            fb_pdf.read_bytes().startswith(b"%PDF-1.4")
            and fb_png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            and abs(dpi_x - 300.0) < 1.0
            and abs(dpi_y - 300.0) < 1.0
        )

        # Test 9: Bullet-list added-panel parsing & extensionless stem detection
        bl_in = tmp / "bullet_in"
        bl_out = tmp / "bullet_out"
        bl_in.mkdir()
        (bl_in / "laser_source.svg").write_text(icon_svg.read_text(encoding="utf-8"), encoding="utf-8")
        (bl_in / "assets_map.json").write_text(
            json.dumps({"laser_source": {"file": "laser_source.svg", "role": "excitation_source", "aliases": ["Laser"]}}),
            encoding="utf-8",
        )
        (bl_in / "task.md").write_text(
            "1. **Add a new horizontal 3-node figure** `fig_calibration_panel` titled `Panel C: Calibration`:\n"
            "   - `C1`: `532 nm Calibration Laser Source` (role=`excitation_source`, asset=`laser_source`)\n"
            "   - `C2`: `Reference Monochromator (1800 g/mm)` (role=`optical_disperser`)\n"
            "   - `C3`: `Cooled CCD Detector (-70 C)` (role=`signal_detector`)\n"
            "   - Edges: `C1 -> C2` (`align`), `C2 -> C3` (`record`).\n"
            "2. Also add a vertical QC panel `series_qc` titled `Panel D: Vertical QC`:\n"
            "   - `Q1`: `Input Check` (role=`excitation_source`, asset=`laser_source`)\n"
            "   - `Q2`: `Output Signoff` (role=`analysis_qc`)\n"
            "   - Edges: `Q1 -> Q2` (`pass`).\n",
            encoding="utf-8",
        )
        (bl_in / "style.json").write_text(
            json.dumps({"palette": ["#1B4F72", "#117864", "#B7950B"], "stroke_width": 1.1}),
            encoding="utf-8",
        )
        (bl_in / "case.json").write_text(
            json.dumps({"case_id": "selftest-bullets", "input_files": ["style.json", "assets_map.json", "laser_source.svg"]}),
            encoding="utf-8",
        )
        bl_sum = run_pipeline(bl_in / "case.json", bl_in, tmp / "w_bl", bl_out / "result.json")
        bl_style = json.loads((bl_out / "style_config.json").read_text(encoding="utf-8"))
        cal_svg = (bl_out / "fig_calibration_panel.svg").read_text(encoding="utf-8") if (bl_out / "fig_calibration_panel.svg").is_file() else ""
        qc_svg = (bl_out / "series_qc.svg").read_text(encoding="utf-8") if (bl_out / "series_qc.svg").is_file() else ""
        results["bullet_list_and_extensionless_stems"] = (
            bl_sum["ok"] is True
            and bl_sum["panels"] == 2
            and bl_sum["svg_m2_pass"] == 2
            and bl_style.get("palette") == ["#1B4F72", "#117864", "#B7950B"]
            and len(bl_style.get("role_colors", {})) >= 3
            and "532 nm Calibration Laser Source" in cal_svg
            and "Reference Monochromator (1800 g/mm)" in cal_svg
            and "Cooled CCD Detector (-70 C)" in cal_svg
            and ">align<" in cal_svg
            and ">record<" in cal_svg
            and "Edges:" not in cal_svg
            and 'width="89.0mm"' in qc_svg
            and "Input Check" in qc_svg
        )

        # Test 10: Dense 5-row x 8-col (40-node) multi-row grid vertical/horizontal separation
        grid_in = tmp / "grid_in"
        grid_out = tmp / "grid_out"
        grid_in.mkdir()
        grid_parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 560">']
        grid_parts.append('<text x="20" y="28" font-size="16">Dense 5x8 Assay Matrix</text>')
        for rr in range(5):
            for cc in range(8):
                gx = 24 + cc * 134
                gy = 56 + rr * 92
                grid_parts.append(
                    f'<g id="g-{rr}-{cc}"><rect x="{gx}" y="{gy}" width="118" height="62" fill="#e8f1f8" stroke="#1b4f72"/>'
                    f'<text x="{gx + 8}" y="{gy + 34}" font-size="12">Stage R{rr + 1}C{cc + 1} Assay ({500 + rr * 10 + cc} nm)</text></g>'
                )
        grid_parts.append("</svg>")
        (grid_in / "dense_grid.svg").write_text("\n".join(grid_parts), encoding="utf-8")
        (grid_in / "case.json").write_text(
            json.dumps({"case_id": "selftest-grid40", "input_files": ["dense_grid.svg"]}),
            encoding="utf-8",
        )
        grid_sum = run_pipeline(grid_in / "case.json", grid_in, tmp / "w_grid", grid_out / "result.json")
        grid_doc = json.loads((grid_out / "result.json").read_text(encoding="utf-8"))
        results["dense_40_node_multirow_grid"] = (
            grid_sum["ok"] is True
            and grid_doc["status"] == "success"
            and grid_sum["svg_m2_pass"] == 1
            and grid_doc["consistency"]["total_nodes"] == 40
            and grid_doc["m2_compliance"]["text_overlaps"] == 0
            and grid_doc["m2_compliance"]["text_box_overflows"] == 0
            and grid_doc["m2_compliance"]["icon_text_overlaps"] == 0
            and grid_doc["m2_compliance"]["edge_clipped_count"] == 0
        )

        # Test 11: Inter-node curved <path> connectors receive consistent arrowheads
        pc_in = tmp / "pathconn_in"
        pc_out = tmp / "pathconn_out"
        pc_in.mkdir()
        (pc_in / "curved_conn.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 260">'
            '<g id="n1"><rect x="30" y="90" width="190" height="72" fill="#e6f2fa" stroke="#0072B2"/>'
            '<text x="50" y="130" font-size="14">Source Stage</text></g>'
            '<path d="M 220 126 C 260 80 310 172 350 126" fill="none" stroke="#222222" stroke-width="1.5"/>'
            '<g id="n2"><rect x="350" y="90" width="190" height="72" fill="#e6f5ee" stroke="#009E73"/>'
            '<text x="370" y="130" font-size="14">Target Stage</text></g></svg>',
            encoding="utf-8",
        )
        (pc_in / "case.json").write_text(
            json.dumps({"case_id": "selftest-pathconn", "input_files": ["curved_conn.svg"]}),
            encoding="utf-8",
        )
        pc_sum = run_pipeline(pc_in / "case.json", pc_in, tmp / "w_pc", pc_out / "result.json")
        pc_svg = (pc_out / "curved_conn.svg").read_text(encoding="utf-8") if (pc_out / "curved_conn.svg").is_file() else ""
        results["curved_path_connector_arrowheads"] = (
            pc_sum["ok"] is True
            and 'id="layer-connectors"' in pc_svg
            and '<path id="conn-1"' in pc_svg
            and "<polygon points=" in pc_svg.split('id="layer-connectors"', 1)[1]
            and 'data-arrowhead="true"' in pc_svg
        )

        # Test 12: Chinese task.md added-panel directives, CJK rendering & TSV terminology table
        zh_in = tmp / "zh_in"
        zh_out = tmp / "zh_out"
        zh_in.mkdir()
        (zh_in / "pump_icon.svg").write_text(icon_svg.read_text(encoding="utf-8"), encoding="utf-8")
        (zh_in / "assets_map.json").write_text(
            json.dumps({"pump_module": {"file": "pump_icon.svg", "role": "fluid_drive", "aliases": ["微泵", "Pump"]}}),
            encoding="utf-8",
        )
        (zh_in / "terms.tsv").write_text("source\tcanonical\n液滴产生\t液滴生成\n50uL/min\t50 uL/min\n", encoding="utf-8")
        (zh_in / "task.md").write_text(
            "请新增 `fig_droplet_qc`：\n"
            "标题：`面板C：微流控液滴质控流程`\n"
            "布局方向：`横向`\n"
            "- `N1`：`液滴产生 (50uL/min)`（角色 `fluid_drive`，素材 `pump_module`）\n"
            "- `N2`：`光学分选检测`（角色 `optical_detect`）\n"
            "- 连线：`N1 -> N2`（标签 `输运`）\n",
            encoding="utf-8",
        )
        (zh_in / "case.json").write_text(
            json.dumps({"case_id": "selftest-zh-tsv", "input_files": ["assets_map.json", "pump_icon.svg", "terms.tsv"]}),
            encoding="utf-8",
        )
        zh_sum = run_pipeline(zh_in / "case.json", zh_in, tmp / "w_zh", zh_out / "result.json")
        zh_svg = (zh_out / "fig_droplet_qc.svg").read_text(encoding="utf-8") if (zh_out / "fig_droplet_qc.svg").is_file() else ""
        results["chinese_task_cjk_and_tsv_terms"] = (
            zh_sum["ok"] is True
            and zh_sum["status"] == "success"
            and zh_sum["panels"] == 1
            and "液滴生成 (50 uL/min)" in zh_svg
            and "光学分选检测" in zh_svg
            and ">输运<" in zh_svg
            and 'data-asset="pump_module"' in zh_svg
            and (zh_out / "fig_droplet_qc.pdf").is_file()
            and (zh_out / "fig_droplet_qc.png").is_file()
        )

        # Test 13: Inline figure_series + in-place figures_to_replace + grid orientation + node detail + tuple edges
        in_repl = tmp / "inline_repl_in"
        out_repl = tmp / "inline_repl_out"
        in_repl.mkdir()
        (in_repl / "panel_orig.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 240">'
            '<g id="old1"><rect x="30" y="80" width="160" height="60" fill="#eee" stroke="#333"/>'
            '<text x="50" y="116" font-size="14">Old Obsolete Node</text></g></svg>',
            encoding="utf-8",
        )
        (in_repl / "case.json").write_text(
            json.dumps(
                {
                    "case_id": "selftest-inline-replace-grid",
                    "input_files": ["panel_orig.svg"],
                    "assets": [{"kind": "catalyst", "icon": "diamond", "color": "#009E73"}],
                    "figures_to_replace": [
                        {
                            "id": "panel_orig",
                            "title": "Replaced Panel A",
                            "nodes": [
                                {"node_id": "R1", "label": "Fresh Catalyst", "detail": "2.5 wt% loading", "kind": "catalyst"},
                                {"node_id": "R2", "label": "Operando Probe", "detail": "300 K ambient", "kind": "sensor"},
                            ],
                            "links": [["1", "2", "measure"]],
                        }
                    ],
                    "figures_to_add": [
                        {
                            "figure": {
                                "id": "grid_panel",
                                "title": "2x2 Synthesis Matrix",
                                "direction": "grid",
                                "stages": [
                                    {"id": "G1", "name": "Mix", "detail": "pH 7.2"},
                                    {"id": "G2", "name": "Heat", "detail": "450 C"},
                                    {"id": "G3", "name": "Wash", "detail": "DI H2O"},
                                    {"id": "G4", "name": "Dry", "detail": "80 C"},
                                ],
                                "relations": [["G1", "G2"], ["G2", "G3"], ["G3", "G4"]],
                            }
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        rep_sum = run_pipeline(in_repl / "case.json", in_repl, tmp / "w_rep", out_repl / "result.json")
        rep_svg = (out_repl / "panel_orig.svg").read_text(encoding="utf-8") if (out_repl / "panel_orig.svg").is_file() else ""
        grid_p_svg = (out_repl / "grid_panel.svg").read_text(encoding="utf-8") if (out_repl / "grid_panel.svg").is_file() else ""
        results["inline_replace_grid_detail_and_tuple_edges"] = (
            rep_sum["ok"] is True
            and rep_sum["panels"] == 2
            and rep_sum["svg_m2_pass"] == 2
            and "Fresh Catalyst" in rep_svg
            and "2.5 wt% loading" in rep_svg
            and "Old Obsolete Node" not in rep_svg
            and ">measure<" in rep_svg
            and "450 C" in grid_p_svg
        )

        # Test 14: Nested contract fields, pipe enum, markdown path target & <=7100 char lossless compaction
        oc_in = tmp / "oc_in"
        oc_out = tmp / "oc_out"
        oc_in.mkdir()
        (oc_in / "panel_oc.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 240">'
            '<g id="n1"><rect x="30" y="80" width="180" height="64" fill="#eef" stroke="#0072B2"/>'
            '<text x="48" y="118" font-size="13">Input Cell</text></g>'
            '<line x1="210" y1="112" x2="290" y2="112" stroke="#222"/>'
            '<g id="n2"><rect x="290" y="80" width="180" height="64" fill="#efe" stroke="#009E73"/>'
            '<text x="308" y="118" font-size="13">Readout Module</text></g></svg>',
            encoding="utf-8",
        )
        (oc_in / "case.json").write_text(
            json.dumps(
                {
                    "case_id": "selftest-contract-fields",
                    "input_files": ["panel_oc.svg"],
                    "output_contract": {
                        "status": "answered | partial | insufficient_input",
                        "fields": {
                            "summary_report": {"type": "path", "value": "reports/harmonization.md"},
                            "metrics_summary": {"type": "object"},
                            "verification_checks": {"type": "array"},
                            "exported_files": {"type": "array"},
                        },
                    },
                }
            ),
            encoding="utf-8",
        )
        oc_sum = run_pipeline(oc_in / "case.json", oc_in, tmp / "w_oc", oc_out)
        oc_doc = json.loads((oc_out / "result.json").read_text(encoding="utf-8"))
        results["nested_contract_pipe_enum_md_and_char_cap"] = (
            oc_sum["ok"] is True
            and oc_doc["status"] == "answered"
            and oc_doc["summary_report"] == {"type": "path", "value": "reports/harmonization.md"}
            and (oc_out / "reports" / "harmonization.md").is_file()
            and isinstance(oc_doc.get("metrics_summary"), dict)
            and oc_doc["metrics_summary"].get("nodes") == 2
            and isinstance(oc_doc.get("verification_checks"), list)
            and len(oc_doc["verification_checks"]) >= 6
            and isinstance(oc_doc.get("exported_files"), list)
            and oc_sum["result_chars"] <= 7100
        )

        # Test 15: End-to-end clean-room packaged example (electrocatalysis_series_demo)
        demo_dir = SCRIPT_DIR.parent / "examples" / "electrocatalysis_series_demo"
        if (demo_dir / "case.json").is_file():
            demo_out = tmp / "demo_out"
            demo_sum = run_pipeline(demo_dir / "case.json", demo_dir, tmp / "w_demo", demo_out / "result.json")
            demo_doc = json.loads((demo_out / "result.json").read_text(encoding="utf-8"))
            demo_assets = json.loads((demo_out / "asset_map.json").read_text(encoding="utf-8"))
            demo_syn_svg = (demo_out / "ecat_synthesis.svg").read_text(encoding="utf-8") if (demo_out / "ecat_synthesis.svg").is_file() else ""
            demo_qc_svg = (demo_out / "ecat_stability_qc.svg").read_text(encoding="utf-8") if (demo_out / "ecat_stability_qc.svg").is_file() else ""
            demo_json_blob = "\n".join(
                (demo_out / fn).read_text(encoding="utf-8")
                for fn in ("result.json", "style_config.json", "asset_map.json", "m2_audit.json")
            )
            results["cleanroom_electrocatalysis_demo_e2e"] = (
                demo_sum["ok"] is True
                and demo_doc["status"] == "success"
                and demo_sum["panels"] == 3
                and demo_sum["svg_m2_pass"] == 3
                and demo_sum["pdf_ok"] is True
                and demo_sum["png_ok"] is True
                and demo_sum["missing_contract_paths"] == []
                and demo_sum["result_chars"] <= 7100
                and "Catalyst loading fixed" in demo_syn_svg
                and "500 C" in demo_syn_svg
                and "CO2 Reduction Flow Cell" in demo_qc_svg
                and "10 mA/cm2" in demo_qc_svg
                and len(demo_assets.get("registered_assets", {})) == 3
                and all(
                    isinstance(v.get("source_sha256"), str) and len(v["source_sha256"]) == 64
                    for v in demo_assets["registered_assets"].values()
                )
                and (str(tmp) not in demo_json_blob)
                and (str(demo_dir) not in demo_json_blob)
            )
        else:
            results["cleanroom_electrocatalysis_demo_e2e"] = False

    passed = sum(1 for v in results.values() if v)
    total = len(results)
    _emit_compact_stdout({"selftest_ok": passed == total, "passed": passed, "total": total, "checks": results})
    return 0 if passed == total else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Harmonize scientific figure series with icon reuse, style lock, and M2 print audit."
    )
    parser.add_argument(
        "--case",
        type=str,
        default=os.environ.get("SK_CASE_PATH") or "/input/case.json",
        help="Path to case.json or case directory",
    )
    parser.add_argument("--input", type=str, default="/input", help="Input directory containing figure assets")
    parser.add_argument(
        "--work",
        type=str,
        default=os.environ.get("SK_WORK_DIR") or "/app/work",
        help="Working scratch directory",
    )
    parser.add_argument(
        "--out",
        "--output",
        dest="out",
        type=str,
        default=os.environ.get("SK_OUTPUT") or "/app/output/result.json",
        help="Output result.json path or output directory",
    )
    parser.add_argument("--selftest", action="store_true", help="Run built-in deterministic verification suite")
    args = parser.parse_args(argv)

    if args.selftest:
        return run_selftest()

    case_p = Path(args.case) if args.case else None
    input_p = Path(args.input) if args.input else None
    work_p = Path(args.work)
    out_p = Path(args.out)
    if out_p.suffix.lower() != ".json":
        out_p = out_p / "result.json"

    try:
        summary = run_pipeline(case_p, input_p, work_p, out_p)
        _emit_compact_stdout(summary)
        return 0
    except Exception as exc:
        out_p.parent.mkdir(parents=True, exist_ok=True)
        fallback_doc = {
            "case_id": "unknown-case",
            "status": "insufficient_input",
            "style_id": "sty-none",
            "summary": f"Graceful exit after runtime exception: {type(exc).__name__}",
            "consistency": {"uniform_style_id": False, "panel_count": 0},
            "m2_compliance": {"svg_m2_pass": 0, "svg_total": 0, "pdf_ok": False, "png_ok": False},
            "uncertainties": [f"unhandled_error:{type(exc).__name__}:{exc}"],
            "figures": [],
            "style_config": "style_config.json",
            "asset_map": "asset_map.json",
        }
        out_p.write_text(json.dumps(fallback_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        _emit_compact_stdout(
            {
                "ok": False,
                "case_id": "unknown-case",
                "status": "insufficient_input",
                "error": f"{type(exc).__name__}",
            }
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
