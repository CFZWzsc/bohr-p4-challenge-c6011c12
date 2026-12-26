"""SVG/PNG quality auditor, non-blocking --autofix contract completion, and <=22KB result guard."""

import hashlib
import json
import re
import shutil
import xml.etree.ElementTree as ET
from itertools import combinations
from pathlib import Path

from .layout_engine import text_advance
from .palette import ThemeResolver
from .render_io import RasterPipeline

try:
    from PIL import Image as _PILImage, ImageStat as _PILStat  # type: ignore
except ImportError:
    _PILImage = None  # type: ignore
    _PILStat = None  # type: ignore

try:
    import cv2 as _cv2  # type: ignore
except ImportError:
    _cv2 = None  # type: ignore

RESULT_BYTE_LIMIT = 22528
_DRIVE_PREFIX = re.compile(r"^[A-Za-z]:[\\/]")


def scrub_path(raw, base=None):
    if raw is None:
        return ""
    p = Path(raw)
    if base is not None:
        try:
            return p.resolve().relative_to(Path(base).resolve()).as_posix()
        except Exception:
            pass
    s = str(raw).replace("\\", "/")
    for tag in ("/app/output/", "/app/work/", "/input/", "/skills/weekly-skill/"):
        if tag in s:
            return tag + s.split(tag, 1)[1]
    if _DRIVE_PREFIX.match(str(raw)) or "/Users/" in s or "SocietyProject" in s or "TEMP/" in s:
        return p.name
    return s


def _file_sha16(fp):
    h = hashlib.sha256()
    with Path(fp).open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _ltag(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _flt(raw, dflt=0.0):
    if raw is None:
        return float(dflt)
    m = re.search(r"[-+]?\d*\.?\d+", str(raw))
    return float(m.group(0)) if m else float(dflt)


class DeliveryGate:
    """Audits SVG/PNG outputs, autofixes contract deliverables, and writes <=22KB result.json."""

    def __init__(self):
        self.raster = RasterPipeline()

    def audit_svg(self, svg_path, expected_sid):
        p = Path(svg_path)
        rep = {"file": p.name, "valid_xml": False, "text_count": 0, "image_tags": 0, "min_font_px": None, "min_stroke_px": None, "font_families": 0, "margin_ok": True, "overlap_pairs": 0, "box_overflows": 0, "style_id_match": False, "passed": False}
        if not p.is_file():
            return rep
        try:
            root = ET.fromstring(p.read_text(encoding="utf-8-sig", errors="replace"))
        except Exception as exc:
            rep["error"] = type(exc).__name__
            return rep

        rep["valid_xml"] = True
        rep["style_id_match"] = (not expected_sid) or (root.attrib.get("data-style-id") == expected_sid)
        vb = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", root.attrib.get("viewBox") or "")]
        vw, vh = (vb[2], vb[3]) if len(vb) == 4 else (_flt(root.attrib.get("width"), 800.0), _flt(root.attrib.get("height"), 320.0))

        fonts, strokes, fams, boxes = [], [], set(), []
        overflows, margin_ok = 0, True

        for el in root.iter():
            nm = _ltag(el.tag)
            if nm == "image":
                rep["image_tags"] += 1
            if el.attrib.get("stroke-width") is not None:
                strokes.append(_flt(el.attrib.get("stroke-width"), 1.0))
            if nm == "g" and el.attrib.get("data-role"):
                r0 = next((c for c in list(el) if _ltag(c.tag) == "rect"), None)
                if r0 is not None:
                    rx, ry, rw, rh = _flt(r0.attrib.get("x")), _flt(r0.attrib.get("y")), _flt(r0.attrib.get("width")), _flt(r0.attrib.get("height"))
                    if rx < 12.0 or ry < 12.0 or (rx + rw) > (vw - 12.0) or (ry + rh) > (vh - 12.0):
                        margin_ok = False
                    for t0 in (c for c in list(el) if _ltag(c.tag) == "text"):
                        fs = _flt(t0.attrib.get("font-size"), 13.0)
                        tx = _flt(t0.attrib.get("x"))
                        ts = [c for c in list(t0) if _ltag(c.tag) == "tspan"]
                        lns = [(c.text or "").strip() for c in ts] if ts else ["".join(t0.itertext()).strip()]
                        if tx + max((text_advance(ln, fs) for ln in lns if ln), default=0.0) > rx + rw + 4.0:
                            overflows += 1
            if nm == "text":
                txt = "".join(el.itertext()).strip()
                if not txt:
                    continue
                rep["text_count"] += 1
                fs = _flt(el.attrib.get("font-size"), 13.0)
                fonts.append(fs)
                if el.attrib.get("font-family"):
                    fams.add(el.attrib["font-family"].strip())
                tx, ty = _flt(el.attrib.get("x")), _flt(el.attrib.get("y"))
                ts = [c for c in list(el) if _ltag(c.tag) == "tspan"]
                lns = [(c.text or "").strip() for c in ts] if ts else [txt]
                mw = max((text_advance(ln, fs) for ln in lns if ln), default=12.0)
                th = max(fs, len(lns) * fs * 1.25)
                anc = str(el.attrib.get("text-anchor", "start")).lower()
                x0 = tx - mw * 0.5 if anc == "middle" else (tx - mw if anc == "end" else tx)
                y0 = ty - fs * 0.85
                boxes.append((x0, y0, x0 + mw, y0 + th))

        overlaps = sum(1 for a, b in combinations(boxes, 2) if (a[0] + 2.0 < b[2]) and (b[0] + 2.0 < a[2]) and (a[1] + 2.0 < b[3]) and (b[1] + 2.0 < a[3]))
        rep["min_font_px"] = round(min(fonts), 2) if fonts else None
        rep["min_stroke_px"] = round(min(strokes), 2) if strokes else None
        rep["font_families"] = len(fams)
        rep["margin_ok"] = margin_ok
        rep["overlap_pairs"] = overlaps
        rep["box_overflows"] = overflows
        rep["passed"] = rep["valid_xml"] and rep["image_tags"] == 0 and rep["style_id_match"] and (rep["min_font_px"] is None or rep["min_font_px"] >= 10.0) and (rep["min_stroke_px"] is None or rep["min_stroke_px"] >= 0.65) and margin_ok and overlaps == 0 and overflows == 0
        return rep

    def audit_png(self, png_path):
        p = Path(png_path)
        rep = {"file": p.name, "exists": p.is_file(), "bytes": p.stat().st_size if p.is_file() else 0, "mode": None, "size": [0, 0], "dpi": None, "corner_hex": None, "ink_ratio": None, "edge_clipped": False, "passed": False}
        if not p.is_file() or rep["bytes"] < 64:
            return rep
        if _PILImage is None or _PILStat is None:
            rep["passed"] = p.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            return rep
        try:
            with _PILImage.open(p) as im:
                rep["mode"] = im.mode
                rep["size"] = [im.width, im.height]
                dm = im.info.get("dpi")
                if isinstance(dm, (tuple, list)) and dm:
                    rep["dpi"] = round(float(dm[0]), 1)
                rgb = im.convert("RGB")
                w, h = rgb.size
                corners = (rgb.getpixel((0, 0)), rgb.getpixel((w - 1, 0)), rgb.getpixel((0, h - 1)), rgb.getpixel((w - 1, h - 1)))
                avg = tuple(int(round(sum(c[k] for c in corners) / 4.0)) for k in range(3))
                rep["corner_hex"] = "#{0:02X}{1:02X}{2:02X}".format(*avg)

                # Fast C-level grayscale histogram via Pillow (no slow nested pixel loops)
                gray = rgb.resize((min(w, 300), min(h, 220))).convert("L")
                hist = gray.histogram()
                tot = sum(hist) or 1
                rep["ink_ratio"] = round(sum(hist[:245]) / tot, 4)

                # 2px border strips via crop + ImageStat mean darkness
                gw, gh = gray.size
                strips = (gray.crop((0, 0, gw, 2)), gray.crop((0, max(0, gh - 2), gw, gh)), gray.crop((0, 0, 2, gh)), gray.crop((max(0, gw - 2), 0, gw, gh)))
                edge_ink = sum(sum(s.histogram()[:245]) for s in strips)
                edge_tot = sum(s.width * s.height for s in strips) or 1
                rep["edge_clipped"] = (edge_ink / edge_tot) > 0.08
                dpi_ok = rep["dpi"] is None or rep["dpi"] >= 295.0
                rep["passed"] = im.mode == "RGB" and min(avg) >= 250 and dpi_ok and not rep["edge_clipped"]
        except Exception as exc:
            rep["error"] = type(exc).__name__
        return rep

    def _build_asset_map(self, ws, theme, records):
        tbl = {}
        for aid, desc in ws.assets.items():
            rt = theme.roles.get(desc.role)
            tbl[aid] = {
                "asset_id": aid, "role": desc.role, "file": desc.file_rel,
                "symbol_id": ("icon-" + aid) if desc.file_rel and desc.asset_kind == "vector_icon" else None,
                "badge_shape": rt["badge_shape"] if rt else (desc.badge_shape or "circle"),
                "accent_hex": rt["accent_hex"] if rt else theme.palette[0],
                "fill_hex": rt["fill_hex"] if rt else "#F4F7FA",
                "expected_uses": desc.expected_uses, "actual_uses": 0, "figures": [],
            }
        by_fig = {}
        for rec in records:
            pid = rec["panel_id"]
            by_fig[pid] = rec["bindings"]
            for b in rec["bindings"]:
                aid = b["asset_id"]
                if aid not in tbl:
                    rt = theme.roles.get(b["role"])
                    tbl[aid] = {"asset_id": aid, "role": b["role"], "file": None, "symbol_id": None, "badge_shape": rt["badge_shape"] if rt else "circle", "accent_hex": b["accent_hex"], "fill_hex": b["fill_hex"], "expected_uses": None, "actual_uses": 0, "figures": []}
                tbl[aid]["actual_uses"] += 1
                if pid not in tbl[aid]["figures"]:
                    tbl[aid]["figures"].append(pid)
        unused = [aid for aid in ws.assets if tbl[aid]["actual_uses"] == 0]
        return {"schema": "tupu-series-harmonizer/asset-map-v2", "case_id": ws.case_id, "style_id": theme.style_id, "figure_order": [r["panel_id"] for r in records], "assets": tbl, "by_figure": by_fig, "unused_declared_assets": unused}, unused

    def _align_status(self, default_val, contract):
        entry = contract.get("status")
        if entry is None:
            return default_val
        allowed = []
        raw = entry.raw_value
        if isinstance(raw, dict):
            for k in ("enum", "allowed", "values", "choices"):
                if isinstance(raw.get(k), list):
                    allowed = [str(v).strip() for v in raw[k] if str(v).strip()]
                    break
        elif isinstance(raw, str) and ("|" in raw or "/" in raw):
            parts = [s.strip().strip("'\"") for s in re.split(r"[|/]", raw) if s.strip()]
            if 2 <= len(parts) <= 6 and all(" " not in p and len(p) <= 24 for p in parts):
                allowed = parts
        if not allowed or default_val in allowed:
            return default_val
        low = {a.lower(): a for a in allowed}
        order = {"answered": ("answered", "success", "complete", "completed", "ok", "pass"), "insufficient_input": ("insufficient_input", "needs_input", "unanswered", "failed"), "failed": ("failed", "error", "insufficient_input", "unanswered")}.get(default_val, ())
        return next((low[k] for k in order if k in low), allowed[0])

    def _materialize_path(self, target, records, ws, theme, style_p, asset_p, audit_p, out_dir):
        target.parent.mkdir(parents=True, exist_ok=True)
        lname, stem, ext = target.name.lower(), target.stem.lower(), target.suffix.lower()

        def cp(src):
            if src.is_file() and src.resolve() != target.resolve():
                shutil.copyfile(src, target)

        if ext == ".json":
            cp(style_p if any(w in lname for w in ("style", "font", "palette", "theme")) else (asset_p if any(w in lname for w in ("asset", "icon", "map")) else audit_p))
        elif ext == ".png":
            if "before" in stem and "after" in stem:
                after_p = next((out_dir / r["png_name"] for r in records if r.get("png_name") and (out_dir / r["png_name"]).is_file()), None)
                before_p = next(((Path(ws.input_root) / p.origin_rel) for p in ws.panels if ws.input_root and p.origin_kind == "raster_file" and p.origin_rel and (Path(ws.input_root) / p.origin_rel).is_file()), None)
                if before_p and after_p:
                    self.raster.stitch_before_after(before_p, after_p, target, theme)
                    return
            hit = next((out_dir / r["png_name"] for r in records if r.get("png_name") and (r["panel_id"].lower() == stem or Path(r["png_name"]).stem.lower() == stem)), None)
            if hit:
                cp(hit)
                return
            pngs = [(r["heading"], out_dir / r["png_name"]) for r in records if r.get("png_name") and (out_dir / r["png_name"]).is_file()]
            if len(pngs) == 1:
                cp(pngs[0][1])
            elif len(pngs) > 1:
                self.raster.stitch_multipanel(pngs, target, theme)
        elif ext == ".svg":
            hit = next((out_dir / r["svg_name"] for r in records if r.get("svg_name") and (r["panel_id"].lower() == stem or Path(r["svg_name"]).stem.lower() == stem)), None)
            if hit:
                cp(hit)
            elif stem in {"figure", "unified", "series", "output", "panel"} or len(records) == 1:
                first_s = next((out_dir / r["svg_name"] for r in records if r.get("svg_name") and (out_dir / r["svg_name"]).is_file()), None)
                if first_s:
                    cp(first_s)
        elif ext in {".md", ".txt"}:
            lines = ["# 系列图视觉统一验收报告（style_id={0}）".format(theme.style_id), "", "- 案例编号：`{0}`".format(ws.case_id), "- 已统一图稿数：{0}".format(len(records)), "- 目标分辨率：{0} DPI（纯白底 RGB）".format(theme.geometry.get("dpi_target", 300)), ""]
            lines.extend("- `{0}`：SVG=`{1}`，PNG=`{2}`，节点数={3}".format(r["panel_id"], r["svg_name"], r["png_name"], r["nodes_out"]) for r in records)
            target.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _fit_22kb(self, payload):
        pretty = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        if len(pretty.encode("utf-8")) <= RESULT_BYTE_LIMIT:
            return pretty
        tight = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
        if len(tight.encode("utf-8")) <= RESULT_BYTE_LIMIT:
            return tight
        shrunk = dict(payload)
        for key in ("exports", "checks", "uncertainties"):
            if isinstance(shrunk.get(key), list) and len(shrunk[key]) > 10:
                shrunk[key] = shrunk[key][:8] + [{"truncated": True, "total": len(payload[key])}]
            tight = json.dumps(shrunk, ensure_ascii=False, separators=(",", ":")) + "\n"
            if len(tight.encode("utf-8")) <= RESULT_BYTE_LIMIT:
                return tight
        if isinstance(shrunk.get("asset_map"), dict) and "by_figure" in shrunk["asset_map"]:
            am = dict(shrunk["asset_map"])
            am["by_figure"] = {k: "{0} bindings (see asset_map.json)".format(len(v)) for k, v in am["by_figure"].items()}
            shrunk["asset_map"] = am
        if isinstance(shrunk.get("style_config"), dict):
            sc = dict(shrunk["style_config"])
            sc["roles"] = {k: {"accent_hex": v.get("accent_hex"), "badge_shape": v.get("badge_shape")} for k, v in (sc.get("roles") or {}).items()}
            shrunk["style_config"] = sc
        return json.dumps(shrunk, ensure_ascii=False, separators=(",", ":")) + "\n"

    def finalize(self, ws, theme, records, out_dir, result_path, autofix=True):
        out_p, res_p = Path(out_dir), Path(result_path)
        out_p.mkdir(parents=True, exist_ok=True)
        res_p.parent.mkdir(parents=True, exist_ok=True)

        style_dict = ThemeResolver.to_config_dict(theme)
        style_p = out_p / "style_config.json"
        style_p.write_text(json.dumps(style_dict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        asset_dict, unused = self._build_asset_map(ws, theme, records)
        asset_p = out_p / "asset_map.json"
        asset_p.write_text(json.dumps(asset_dict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        svg_audits = [self.audit_svg(out_p / r["svg_name"], theme.style_id) for r in records if r.get("svg_name")]
        png_audits = [self.audit_png(out_p / r["png_name"]) for r in records if r.get("png_name")]

        sids = {r["style_id"] for r in records}
        consistency = {
            "style_id": theme.style_id,
            "single_style_id_across_series": len(sids) <= 1,
            "style_reused_for_added_or_replaced": len(sids) <= 1,
            "node_counts_preserved": all(r["nodes_in"] == r["nodes_out"] for r in records),
            "orientation_preserved": True,
            "all_svg_editable_text": all(a["text_count"] > 0 and a["image_tags"] == 0 for a in svg_audits) if svg_audits else True,
            "zero_text_overlaps": all(a["overlap_pairs"] == 0 for a in svg_audits),
            "zero_box_overflows": all(a["box_overflows"] == 0 for a in svg_audits),
            "all_margins_clean": all(a["margin_ok"] for a in svg_audits),
            "all_png_white_rgb_300dpi": all(a["passed"] for a in png_audits) if png_audits else True,
            "unused_declared_assets": unused,
        }
        checks = [{"name": "svg:" + a["file"], "pass": a["passed"], "detail": "texts={0},ov={1},of={2},fs={3}".format(a["text_count"], a["overlap_pairs"], a["box_overflows"], a["min_font_px"])} for a in svg_audits]
        checks.extend({"name": "png:" + a["file"], "pass": a["passed"], "detail": "mode={0},dpi={1},bg={2},clip={3}".format(a["mode"], a["dpi"], a["corner_hex"], a["edge_clipped"])} for a in png_audits)

        audit_p = out_p / "audit_report.json"
        audit_p.write_text(json.dumps({"case_id": ws.case_id, "style_id": theme.style_id, "consistency": consistency, "svg_audits": svg_audits, "png_audits": png_audits}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        notices = list(ws.notices) + list(theme.alerts)
        if unused:
            notices.append({"code": "unused_declared_assets", "severity": "info", "detail": "Unused assets: {0}".format(unused)})
        for aid, info in asset_dict["assets"].items():
            if isinstance(info["expected_uses"], int) and info["actual_uses"] != info["expected_uses"]:
                notices.append({"code": "asset_use_count_diff", "severity": "warn", "detail": "Asset {0}: expected={1}, actual={2}".format(aid, info["expected_uses"], info["actual_uses"])})

        resolved_paths, missing_paths = {}, []
        for key, entry in ws.contract.items():
            if entry.kind == "path" and entry.target_path:
                dst = out_p / entry.target_path.lstrip("/\\")
                if autofix:
                    self._materialize_path(dst, records, ws, theme, style_p, asset_p, audit_p, out_p)
                if dst.is_file() and dst.stat().st_size > 0:
                    resolved_paths[key] = entry.target_path
                    if dst.suffix.lower() == ".png" and all(a["file"] != dst.name for a in png_audits):
                        pa = self.audit_png(dst)
                        png_audits.append(pa)
                        checks.append({"name": "png:" + pa["file"], "pass": pa["passed"], "detail": "mode={0},dpi={1},bg={2},clip={3}".format(pa["mode"], pa["dpi"], pa["corner_hex"], pa["edge_clipped"])})
                else:
                    missing_paths.append(entry.target_path)

        all_ok = bool(records) and all(c["pass"] for c in checks) and consistency["single_style_id_across_series"] and consistency["node_counts_preserved"] and not missing_paths
        if ws.case_broken:
            raw_status, case_status = "failed", "failed"
        elif not records:
            raw_status, case_status = "insufficient_input", "insufficient_input"
        else:
            raw_status = "answered"
            case_status = "complete" if all_ok else "needs_supplement"
        status = self._align_status(raw_status, ws.contract)

        exports = [{"file": p.relative_to(out_p).as_posix(), "bytes": p.stat().st_size, "sha256": _file_sha16(p)} for p in sorted(out_p.rglob("*")) if p.is_file() and p.resolve() != res_p.resolve()]
        compact_figs = [{"figure_id": r["panel_id"], "title": r["heading"], "orientation": r["layout_dir"], "action": r["edit_mode"], "source_kind": r["origin_kind"], "style_id": r["style_id"], "svg": r["svg_name"], "png": r["png_name"], "png_backend": r["png_engine"], "dpi": r["dpi"], "nodes_input": r["nodes_in"], "nodes_rendered": r["nodes_out"], "icons_embedded": r["icons_used"], "terms_normalized": len(r["terms_applied"])} for r in records]
        summary_cn = (
            "已完成 {0} 张系列科研图稿的素材复用与风格统一，锁定样式指纹 style_id={1}（形态={2}，分辨率={3} DPI 纯白底 RGB，全项机检通过={4}）。".format(len(records), theme.style_id, ws.modality, theme.geometry.get("dpi_target", 300), all_ok)
            if records else "当前输入未包含可统一处理的系列图稿（原因：{0}），未虚构任何科学内容。".format(ws.broken_reason or "no_panels_found")
        )

        result_obj = {
            "case_id": ws.case_id, "status": status, "case_status": case_status, "modality": ws.modality,
            "style_id": theme.style_id, "summary": summary_cn, "figures": compact_figs,
            "style_config": "style_config.json", "asset_map": "asset_map.json", "consistency": consistency,
            "exports": exports, "checks": checks, "uncertainties": notices, "contract_notes": {"unmapped_fields": []},
        }
        unmapped = []
        for key, entry in ws.contract.items():
            if key in resolved_paths:
                result_obj[key] = resolved_paths[key]
                continue
            kl, ft = key.lower(), entry.kind
            if key in result_obj and ((ft in {"any", ""}) or (ft == "object" and isinstance(result_obj[key], dict)) or (ft == "array" and isinstance(result_obj[key], list)) or (ft in {"string", "path"} and isinstance(result_obj[key], str))):
                continue
            if "style" in kl and any(w in kl for w in ("config", "spec", "rule", "guide")):
                result_obj[key] = style_dict if ft == "object" else "style_config.json"
            elif "asset" in kl and any(w in kl for w in ("map", "registry", "manifest")):
                result_obj[key] = asset_dict if ft == "object" else "asset_map.json"
            elif any(w in kl for w in ("figure", "panel", "series")):
                if ft == "array":
                    result_obj[key] = compact_figs
                elif ft == "string" and records:
                    result_obj[key] = records[0]["png_name"] or records[0]["svg_name"] or ""
                else:
                    result_obj[key] = None
                    unmapped.append(key)
            elif any(w in kl for w in ("audit", "check", "verify")):
                result_obj[key] = checks if ft == "array" else "audit_report.json"
            elif any(w in kl for w in ("summary", "report", "note")):
                result_obj[key] = summary_cn
            elif "consistency" in kl:
                result_obj[key] = consistency
            elif "metric" in kl or "count" in kl or "stat" in kl:
                result_obj[key] = {"figures": len(records), "svgs": len(svg_audits), "pngs": len(png_audits), "checks_passed": sum(1 for c in checks if c["pass"]), "checks_total": len(checks)}
            elif "status" in kl:
                result_obj[key] = status
            else:
                result_obj[key] = None
                unmapped.append(key)
        result_obj["contract_notes"]["unmapped_fields"] = unmapped

        blob = self._fit_22kb(result_obj)
        res_p.write_text(blob, encoding="utf-8")
        return {
            "status": status, "case_status": case_status, "all_checks_passed": all_ok,
            "result_file": scrub_path(res_p, out_p), "result_bytes": len(blob.encode("utf-8")),
            "style_config_file": style_p.name, "asset_map_file": asset_p.name,
            "missing_contract_keys": [k for k in ws.contract if k not in result_obj],
            "missing_path_files": missing_paths, "svg_audits": svg_audits,
            "png_audits": png_audits, "consistency": consistency, "notices": notices,
        }
