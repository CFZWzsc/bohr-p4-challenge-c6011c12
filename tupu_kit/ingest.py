"""Workspace ingestion using ChainMap config layering and pure-stdlib parsers."""

import csv
import json
import os
import re
import xml.etree.ElementTree as ET
from collections import ChainMap
from pathlib import Path
from types import SimpleNamespace

try:
    import lxml.etree as _lxml_et  # type: ignore
except ImportError:
    _lxml_et = None  # type: ignore

try:
    import yaml as _yaml  # type: ignore
except ImportError:
    _yaml = None  # type: ignore

SVG_EXTS = frozenset({".svg"})
RASTER_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"})
REF_RE = re.compile(r"(?:^ref[_\-\.]|reference|style[_\-]?ref|moodboard|template)", re.I)
VERT_RE = re.compile(r"(?:vert|top[\-_]?to[\-_]?bottom|tb|column|portrait|stack)", re.I)
GRID_RE = re.compile(r"(?:grid|matrix|tile|mosaic|2x2|3x2)", re.I)

SERIES_KEYS = ("figures", "figure_series", "series", "panels", "charts", "figure_set", "existing_figures")
ADD_KEYS = ("figures_to_add", "add_figures", "new_figures", "supplement_figures")
REPLACE_KEYS = ("figures_to_replace", "replace_figures", "updated_figures")
NODE_KEYS = ("nodes", "objects", "elements", "components", "items", "blocks", "steps", "entities", "parts", "stages", "cells", "node_list")
EDGE_KEYS = ("edges", "links", "relations", "connections", "arrows", "transitions")


def make_slug(raw, default="panel"):
    cleaned = re.sub(r"[^A-Za-z0-9_\-]+", "_", str(raw or "").strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_-")
    return cleaned or default


def parse_direction(raw):
    val = str(raw or "").strip()
    if GRID_RE.search(val):
        return "grid"
    if VERT_RE.search(val):
        return "vertical"
    return "horizontal"


def load_json_safe(fp):
    if fp is None or not Path(fp).is_file():
        return None, "missing_file"
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            txt = Path(fp).read_text(encoding=enc)
            return (json.loads(txt), None) if txt.strip() else (None, "empty_json")
        except UnicodeDecodeError:
            continue
        except json.JSONDecodeError as exc:
            return None, "invalid_json:{0}".format(exc.msg)
        except OSError:
            return None, "io_error"
    return None, "decode_error"


def inspect_runtime_env():
    libs = {}
    for name in ("PIL", "fitz", "cairosvg", "matplotlib", "lxml", "cv2", "numpy", "yaml"):
        try:
            __import__(name)
            libs[name] = True
        except Exception:
            libs[name] = False
    hints = ["env:" + k for k in ("IMAGE_GEN_ENDPOINT", "IMGGEN_API_URL", "HARBOR_IMGGEN_TOOL", "OPENAI_IMAGE_MODEL") if os.environ.get(k, "").strip()]
    for res in (Path("/app/environment/resources.yaml"), Path("/input/environment/resources.yaml")):
        if res.is_file():
            try:
                if re.search(r"image[_\-]?gen|t2i|flux|dall|sdxl|imggen", res.read_text(encoding="utf-8", errors="ignore"), re.I):
                    hints.append("mount:" + res.name)
            except OSError:
                pass
    return {"libraries": libs, "native_imggen_detected": bool(hints), "native_imggen_hints": hints}


class CaseLoader:
    """Scans /input/case.json, associated config/asset/glossary files, and output_contract."""

    def __init__(self, case_path=None, input_dir=None):
        self.case_path = Path(case_path) if case_path else None
        self.input_dir = Path(input_dir) if input_dir else None

    def _find_case_and_root(self):
        if self.case_path is not None:
            if self.case_path.is_dir():
                for nm in ("case.json", "input.json"):
                    if (self.case_path / nm).is_file():
                        return self.case_path / nm, self.case_path
                return None, self.case_path
            return self.case_path, (self.input_dir or self.case_path.parent)
        if self.input_dir is not None and self.input_dir.is_dir():
            for nm in ("case.json", "input.json"):
                if (self.input_dir / nm).is_file():
                    return self.input_dir / nm, self.input_dir
            found = sorted(self.input_dir.glob("environment/cases/*/input.json"))
            if found:
                return found[0], found[0].parent
            return None, self.input_dir
        std = Path("/input/case.json")
        return (std, std.parent) if std.is_file() else (None, None)

    def _rel_str(self, fp, root):
        if root is None:
            return fp.name
        try:
            return fp.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return fp.name

    def _resolve_ref(self, ref, root):
        s = str(ref or "").strip()
        if not s:
            return None
        p = Path(s)
        if p.is_file():
            return p
        if root is None:
            return None
        rel = s.lstrip("/\\")
        for cand in (root / rel, root / rel[6:] if rel.lower().startswith("input/") else None):
            if cand is not None and cand.is_file():
                return cand
        ec = root / "environment" / "cases"
        if ec.is_dir():
            for sub in sorted(ec.iterdir()):
                if (sub / rel).is_file():
                    return sub / rel
        return None

    def _gather_files(self, data, root):
        ordered, seen = [], set()

        def add(fp):
            if fp is None or not fp.is_file():
                return
            key = str(fp.resolve())
            if key not in seen:
                seen.add(key)
                ordered.append(fp)

        for key in ("input_files", "files", "materials", "attachments", "inputs"):
            val = data.get(key)
            seq = list(val.values()) if isinstance(val, dict) else (val if isinstance(val, list) else [])
            for item in seq:
                if isinstance(item, str):
                    add(self._resolve_ref(item, root))
                elif isinstance(item, dict):
                    hit = next((item[k] for k in ("path", "file", "value", "src", "href") if item.get(k)), None)
                    if hit:
                        add(self._resolve_ref(hit, root))
        for sk in ("font_rules_file", "style_file", "style_guide_file", "assets_map_file", "terms_file", "original_image"):
            if isinstance(data.get(sk), str):
                add(self._resolve_ref(data[sk], root))
        if root is not None and root.is_dir():
            for p in sorted(root.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts and not p.name.startswith(".") and p.name.lower() not in {"case.json", "task.md", "result.json", "input.json"}:
                    add(p)
        return ordered

    def _parse_contract(self, data, root):
        out = {}
        raw = data.get("output_contract")
        if isinstance(raw, dict):
            src = raw.get("properties") if isinstance(raw.get("properties"), dict) else raw
            for k, v in src.items():
                ks = str(k)
                if ks.lower() in {"$schema", "title", "description", "type", "required", "definitions", "$defs"}:
                    continue
                if isinstance(v, dict):
                    out[ks] = SimpleNamespace(name=ks, kind=str(v.get("type") or "any").lower(), target_path=str(v["value"]).strip() if v.get("value") not in (None, "") else None, raw_value=v)
                elif isinstance(v, str):
                    low = v.strip().lower()
                    kind = low if low in {"string", "array", "object", "number", "integer", "boolean", "path"} else "any"
                    out[ks] = SimpleNamespace(name=ks, kind=kind, target_path=None, raw_value=v)
                else:
                    out[ks] = SimpleNamespace(name=ks, kind="any", target_path=None, raw_value=v)
        elif isinstance(raw, list):
            for entry in raw:
                if isinstance(entry, str) and entry.strip():
                    nm = entry.strip()
                    out[nm] = SimpleNamespace(name=nm, kind="any", target_path=None, raw_value=entry)
                elif isinstance(entry, dict):
                    nm = str(entry.get("name") or entry.get("field") or entry.get("key") or "").strip()
                    if nm:
                        out[nm] = SimpleNamespace(name=nm, kind=str(entry.get("type") or "any").lower(), target_path=str(entry["value"]).strip() if entry.get("value") not in (None, "") else None, raw_value=entry)
        if root is not None:
            req = root / "environment" / "common" / "output-requirements.md"
            if req.is_file():
                try:
                    for tok in re.findall(r"`([a-z][a-z0-9_]{2,32})`", req.read_text(encoding="utf-8", errors="ignore")):
                        if tok in {"status", "summary", "figures", "style_config", "asset_map", "consistency", "uncertainties"}:
                            out.setdefault(tok, SimpleNamespace(name=tok, kind="any", target_path=None, raw_value=None))
                except OSError:
                    pass
        return out

    def _read_style_layers(self, data, files, root):
        ext_style, ext_font = {}, {}
        for fp in files:
            if fp.suffix.lower() != ".json":
                continue
            low = fp.name.lower()
            if "font_rule" in low or "typography" in low:
                obj, err = load_json_safe(fp)
                if isinstance(obj, dict) and not err:
                    ext_font.update(obj)
            elif any(w in low for w in ("style", "palette", "theme", "visual")) and "asset" not in low:
                obj, err = load_json_safe(fp)
                if isinstance(obj, dict) and not err:
                    ext_style = dict(ChainMap(ext_style, obj))

        in_style, in_font = {}, {}
        for k in ("style", "style_guide", "style_config", "style_reference", "reference_style", "theme", "tokens"):
            val = data.get(k)
            if isinstance(val, dict):
                in_style.update(val)
            elif isinstance(val, str):
                obj, err = load_json_safe(self._resolve_ref(val, root))
                if isinstance(obj, dict) and not err:
                    in_style.update(obj)
        for k in ("font_rules", "typography", "fonts"):
            val = data.get(k)
            if isinstance(val, dict):
                in_font.update(val)
            elif isinstance(val, str):
                obj, err = load_json_safe(self._resolve_ref(val, root))
                if isinstance(obj, dict) and not err:
                    in_font.update(obj)
        for pk in ("palette", "colors", "color_palette"):
            if data.get(pk):
                in_style["palette"] = data[pk]
        if isinstance(data.get("font_family"), str) and data["font_family"].strip():
            in_font["font_family"] = data["font_family"].strip()
        return dict(ChainMap(in_style, ext_style)), dict(ChainMap(in_font, ext_font))

    def _read_glossary(self, data, files):
        pairs = []
        raw_t = data.get("terminology") or data.get("terms")
        if isinstance(raw_t, dict):
            pairs.extend((str(k).strip(), str(v).strip()) for k, v in raw_t.items() if str(k).strip() and str(v).strip())
        elif isinstance(raw_t, list):
            for r in raw_t:
                if isinstance(r, dict):
                    s = str(r.get("source") or r.get("alias") or r.get("from") or "").strip()
                    t = str(r.get("canonical") or r.get("target") or r.get("to") or "").strip()
                    if s and t:
                        pairs.append((s, t))
        for fp in files:
            if fp.suffix.lower() != ".csv" or not any(w in fp.name.lower() for w in ("term", "gloss", "vocab", "norm")):
                continue
            try:
                with fp.open("r", encoding="utf-8-sig", newline="") as fh:
                    rdr = csv.DictReader(fh)
                    lut = {c.strip().lower(): c for c in (rdr.fieldnames or []) if c}
                    sc = next((lut[k] for k in ("source", "alias", "raw", "from", "variant", "old") if k in lut), None)
                    dc = next((lut[k] for k in ("canonical", "target", "standard", "to", "preferred", "new") if k in lut), None)
                    if sc and dc:
                        for row in rdr:
                            s, t = str(row.get(sc) or "").strip(), str(row.get(dc) or "").strip()
                            if s and t and s != t:
                                pairs.append((s, t))
            except OSError:
                pass
        dedup, out = set(), []
        for s, t in sorted(pairs, key=lambda kv: (-len(kv[0]), kv[0])):
            if s not in dedup:
                dedup.add(s)
                out.append((s, t))
        return out

    def _ingest_asset_pool(self, blob, root, assets, claimed, notices):
        pairs = []
        if isinstance(blob, dict):
            if isinstance(blob.get("assets"), (list, dict)) and len(blob) <= 4:
                self._ingest_asset_pool(blob["assets"], root, assets, claimed, notices)
                return
            pairs = [(str(k), v) for k, v in blob.items() if isinstance(v, dict)]
        elif isinstance(blob, list):
            pairs = [(None, v) for v in blob if isinstance(v, dict)]
        for idx, (mk, m) in enumerate(pairs, start=1):
            aid = str(m.get("asset_id") or m.get("id") or m.get("name") or mk or "asset_{0}".format(idx)).strip()
            if not aid:
                continue
            role = str(m.get("role") or m.get("kind") or m.get("category") or aid).strip()
            fref = m.get("file") or m.get("path") or m.get("svg") or m.get("src")
            file_rel, akind = None, "semantic_badge"
            if isinstance(fref, str) and fref.strip():
                rp = self._resolve_ref(fref, root)
                if rp:
                    claimed.add(str(rp.resolve()))
                    file_rel = self._rel_str(rp, root)
                    akind = "vector_icon" if rp.suffix.lower() == ".svg" else "raster_icon"
                else:
                    file_rel = Path(fref.strip()).name
                    notices.append({"code": "missing_asset_file", "severity": "warn", "detail": "Asset {0} missing file {1}".format(aid, file_rel)})
            aliases = [aid, aid.replace("_", " "), aid.replace("-", " ")]
            if isinstance(m.get("label"), str) and m["label"].strip():
                aliases.append(m["label"].strip())
            if isinstance(m.get("aliases") or m.get("keywords"), list):
                aliases.extend(str(a).strip() for a in (m.get("aliases") or m.get("keywords")) if str(a).strip())
            assets[aid] = SimpleNamespace(
                asset_id=aid, role=role, file_rel=file_rel,
                badge_shape=str(m["icon"]).strip() if m.get("icon") else None,
                preferred_hex=str(m["color"]).strip() if m.get("color") else None,
                aliases=tuple(dict.fromkeys(aliases)),
                expected_uses=int(m["count"]) if isinstance(m.get("count"), int) else None,
                asset_kind=akind,
            )

    def parse_structured_figures(self, data, assets, notices):
        panels, seq = [], 1

        def parse_one(rf, def_mode):
            nonlocal seq
            raw_nodes = next((rf[k] for k in NODE_KEYS if isinstance(rf.get(k), list)), None)
            if raw_nodes is None:
                return None
            pid = make_slug(rf.get("id") or rf.get("figure_id") or rf.get("name") or "panel_{0:02d}".format(seq), "panel_{0:02d}".format(seq))
            seq += 1
            heading = str(rf.get("title") or pid.replace("_", " ").title()).strip()
            sub = str(rf.get("subtitle") or rf.get("caption") or "").strip()
            ldir = parse_direction(rf.get("orientation") or rf.get("layout") or rf.get("direction"))
            act = str(rf.get("action") or "").strip().lower()
            emode = "add" if act in {"add", "new", "append"} else ("replace" if act in {"replace", "update"} else def_mode)

            nodes, seen, valid_ids = [], {}, set()
            for pos, item in enumerate(raw_nodes):
                if isinstance(item, str):
                    nid = "N{0}".format(pos + 1)
                    nodes.append(SimpleNamespace(node_id=nid, label=item.strip(), role="default", asset_id=None, shape_hint=None, sublabel=""))
                    valid_ids.add(nid)
                    continue
                if not isinstance(item, dict):
                    continue
                base = str(item.get("id") or item.get("node_id") or "N{0}".format(pos + 1)).strip()
                seen[base] = seen.get(base, 0) + 1
                nid = base if seen[base] == 1 else "{0}-{1}".format(base, seen[base])
                lbl = str(item.get("label") or item.get("name") or item.get("title") or nid).strip()
                aref = item.get("asset") or item.get("asset_id") or item.get("material")
                aid = str(aref).strip() if aref else None
                role = str(item.get("role") or item.get("kind") or item.get("category") or item.get("type") or "").strip()
                if not role and aid and aid in assets:
                    role = assets[aid].role
                nodes.append(SimpleNamespace(node_id=nid, label=lbl, role=role or aid or "default", asset_id=aid, shape_hint=str(item["icon"]).strip() if item.get("icon") else None, sublabel=str(item.get("detail") or item.get("sublabel") or item.get("unit") or "").strip()))
                valid_ids.add(nid)
            if not nodes:
                notices.append({"code": "empty_panel_nodes", "severity": "warn", "detail": "Panel {0} has zero nodes".format(pid)})

            links = []
            for ed in next((rf[k] for k in EDGE_KEYS if isinstance(rf.get(k), list)), []):
                if isinstance(ed, dict):
                    src = str(ed.get("source") or ed.get("from") or ed.get("src") or "").strip()
                    dst = str(ed.get("target") or ed.get("to") or ed.get("dst") or "").strip()
                    cap = str(ed.get("label") or ed.get("text") or "").strip()
                elif isinstance(ed, (list, tuple)) and len(ed) >= 2:
                    src, dst = str(ed[0]).strip(), str(ed[1]).strip()
                    cap = str(ed[2]).strip() if len(ed) >= 3 else ""
                else:
                    continue
                if not src or not dst or src == dst or src not in valid_ids or dst not in valid_ids:
                    notices.append({"code": "dangling_edge_dropped", "severity": "warn", "detail": "Dropped invalid edge {0}->{1} in {2}".format(src, dst, pid)})
                    continue
                links.append(SimpleNamespace(src=src, dst=dst, caption=cap))
            return SimpleNamespace(panel_id=pid, heading=heading, subheading=sub, layout_dir=ldir, edit_mode=emode, origin_kind="structured", origin_rel=None, nodes=tuple(nodes), links=tuple(links))

        for k in SERIES_KEYS:
            for item in (data.get(k) if isinstance(data.get(k), list) else []):
                if isinstance(item, dict):
                    p = parse_one(item, "existing")
                    if p:
                        panels.append(p)
        for sk in ("figure", "current_figure"):
            if isinstance(data.get(sk), dict):
                p = parse_one(data[sk], "existing")
                if p:
                    panels.append(p)
        for k, mode in ((ADD_KEYS, "add"), (REPLACE_KEYS, "replace")):
            for kk in k:
                for item in (data.get(kk) if isinstance(data.get(kk), list) else []):
                    if isinstance(item, dict):
                        p = parse_one(item, mode)
                        if p:
                            panels.append(p)
        return panels

    def _quick_svg_meta(self, fp):
        info = {"valid": False, "w": 0.0, "h": 0.0, "texts": 0, "title": ""}
        try:
            root = ET.fromstring(fp.read_text(encoding="utf-8-sig", errors="replace"))
            info["valid"] = True
            nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", root.attrib.get("viewBox") or root.attrib.get("viewbox") or "")]
            if len(nums) == 4:
                info["w"], info["h"] = nums[2], nums[3]
            else:
                wm = re.findall(r"\d*\.?\d+", str(root.attrib.get("width", "")))
                hm = re.findall(r"\d*\.?\d+", str(root.attrib.get("height", "")))
                info["w"], info["h"] = (float(wm[0]) if wm else 0.0), (float(hm[0]) if hm else 0.0)
            banner = ""
            for el in root.iter():
                tag = el.tag.split("}")[-1].lower()
                if tag == "title" and not info["title"]:
                    info["title"] = (el.text or "").strip()
                elif tag == "text":
                    txt = "".join(el.itertext()).strip()
                    if txt:
                        info["texts"] += 1
                        ym = re.findall(r"[-+]?\d*\.?\d+", str(el.attrib.get("y", "999")))
                        fm = re.findall(r"[-+]?\d*\.?\d+", str(el.attrib.get("font-size", "12")))
                        if not banner and ((float(ym[0]) if ym else 999.0) < 72.0 or (float(fm[0]) if fm else 12.0) >= 16.0):
                            banner = txt
            if not info["title"]:
                info["title"] = banner
        except Exception:
            pass
        return info

    def load_supplement(self, spec_path, assets):
        obj, err = load_json_safe(spec_path)
        if err or not isinstance(obj, dict):
            return []
        notices = []
        raw = self.parse_structured_figures(obj, assets, notices)
        for p in raw:
            p.edit_mode = "replace" if p.edit_mode == "replace" else "add"
        return raw

    def load(self):
        caps = inspect_runtime_env()
        cfile, root = self._find_case_and_root()
        if cfile is None or not cfile.is_file():
            return SimpleNamespace(case_id="unknown", case_file=cfile, input_root=root, task_text="", modality="empty", panels=[], assets={}, reference_files=[], glossary=[], style_hints={}, font_hints={}, contract={}, capabilities=caps, file_inventory=[], notices=[{"code": "case_missing", "severity": "error", "detail": "Input case.json missing."}], case_broken=True, broken_reason="case_json_missing")
        data, err = load_json_safe(cfile)
        if err or not isinstance(data, dict):
            return SimpleNamespace(case_id="unknown", case_file=cfile, input_root=root, task_text="", modality="empty", panels=[], assets={}, reference_files=[], glossary=[], style_hints={}, font_hints={}, contract={}, capabilities=caps, file_inventory=[], notices=[{"code": "case_invalid", "severity": "error", "detail": "Invalid case.json: {0}".format(err or "not_dict")}], case_broken=True, broken_reason=err or "root_not_object")

        cid = str(data.get("case_id") or data.get("id") or cfile.parent.name or "case-unknown")
        notices = []
        files = self._gather_files(data, root)
        contract = self._parse_contract(data, root)
        style_hints, font_hints = self._read_style_layers(data, files, root)
        glossary = self._read_glossary(data, files)

        assets, claimed = {}, set()
        for fp in files:
            if fp.suffix.lower() == ".json" and any(w in fp.name.lower() for w in ("asset", "icon_map", "symbol_map")):
                obj, aerr = load_json_safe(fp)
                if not aerr and obj is not None:
                    self._ingest_asset_pool(obj, root, assets, claimed, notices)
        for k in ("assets", "asset_library", "asset_map", "icons"):
            if data.get(k) is not None:
                self._ingest_asset_pool(data[k], root, assets, claimed, notices)

        panels = self.parse_structured_figures(data, assets, notices)
        known_rel = {p.origin_rel for p in panels if p.origin_rel}
        refs = []
        for fp in files:
            ext = fp.suffix.lower()
            if ext not in (SVG_EXTS | RASTER_EXTS) or str(fp.resolve()) in claimed:
                continue
            rel = self._rel_str(fp, root)
            if REF_RE.search(fp.stem) or "reference" in [part.lower() for part in fp.parts]:
                refs.append(rel)
                continue
            if ext in SVG_EXTS:
                meta = self._quick_svg_meta(fp)
                if meta["valid"] and meta["texts"] == 0 and 0 < max(meta["w"], meta["h"]) <= 96.0:
                    aid = make_slug(fp.stem, "icon")
                    assets.setdefault(aid, SimpleNamespace(asset_id=aid, role=aid, file_rel=rel, badge_shape=None, preferred_hex=None, aliases=(fp.stem, fp.stem.replace("_", " "), fp.stem.replace("-", " ")), expected_uses=None, asset_kind="vector_icon"))
                    claimed.add(str(fp.resolve()))
                    continue
                if rel not in known_rel:
                    panels.append(SimpleNamespace(panel_id=make_slug(fp.stem, "series"), heading=meta["title"] or fp.stem.replace("_", " ").replace("-", " ").title(), subheading="", layout_dir="horizontal", edit_mode="existing", origin_kind="svg_file", origin_rel=rel, nodes=(), links=()))
            elif rel not in known_rel:
                panels.append(SimpleNamespace(panel_id=make_slug(fp.stem, "raster"), heading=fp.stem.replace("_", " ").replace("-", " ").title(), subheading="", layout_dir="horizontal", edit_mode="existing", origin_kind="raster_file", origin_rel=rel, nodes=(), links=()))

        kinds = {p.origin_kind for p in panels}
        modality = "empty" if not kinds else ("svg_series" if kinds == {"svg_file"} else ("structured_json" if kinds == {"structured"} else ("raster_panels" if kinds == {"raster_file"} else "mixed_series")))
        if modality == "empty":
            notices.append({"code": "no_panels_found", "severity": "warn", "detail": "No SVG, raster, or structured figures detected."})

        task_parts = [str(data[k]).strip() for k in ("task_instruction", "task", "instruction", "prompt", "description", "title") if isinstance(data.get(k), str) and data[k].strip()]
        if root is not None:
            for tr in ("task.md", "environment/common/task-instruction.txt"):
                if (root / tr).is_file():
                    try:
                        task_parts.append((root / tr).read_text(encoding="utf-8-sig", errors="replace").strip()[:4500])
                    except OSError:
                        pass

        return SimpleNamespace(
            case_id=cid, case_file=cfile, input_root=root, task_text="\n\n".join(task_parts),
            modality=modality, panels=panels, assets=assets, reference_files=refs,
            glossary=glossary, style_hints=style_hints, font_hints=font_hints, contract=contract,
            capabilities=caps, file_inventory=[self._rel_str(p, root) for p in files],
            notices=notices, case_broken=False, broken_reason=None,
        )
