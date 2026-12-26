"""Layout composer converting existing SVGs, structured diagrams, and rasters into SceneDocuments."""

import math
import re
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

from .palette import ThemeResolver
from .render_io import RasterPipeline
from .scene_nodes import (
    ArrowSegment,
    BannerText,
    LegendStrip,
    NodeCard,
    RawPathLink,
    SceneDocument,
    SymbolAsset,
    qattr,
)


def _ltag(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _flt(raw, default=0.0):
    if raw is None:
        return float(default)
    if isinstance(raw, (int, float)):
        return float(raw)
    m = re.search(r"[-+]?\d*\.?\d+", str(raw))
    return float(m.group(0)) if m else float(default)


def text_advance(text, font_px, bold=False):
    if not text:
        return 0.0
    total = 0.0
    for ch in str(text):
        cp = ord(ch)
        if (0x4E00 <= cp <= 0x9FFF) or (0x3000 <= cp <= 0x30FF) or (0xFF00 <= cp <= 0xFFEF):
            total += 1.04
        elif ch in "ilIjtf1|!.,:;()[] ":
            total += 0.36
        elif ch in "mwMW@#%&":
            total += 0.86
        elif ch.isupper():
            total += 0.68
        else:
            total += 0.57
    return total * float(font_px) * (1.08 if bold else 1.0)


def wrap_text(text, max_px, font_px, cap=3):
    clean = " ".join(str(text or "").split())
    if not clean or text_advance(clean, font_px) <= max_px:
        return [clean]
    tokens = re.findall(r"[A-Za-z0-9_./+\-%()]+|[\u4e00-\u9fff]|[^\s]", clean)
    lines, cur = [], ""
    for tok in tokens:
        sep = "" if (not cur or re.match(r"[\u4e00-\u9fff]", tok) or re.match(r"[\u4e00-\u9fff]$", cur)) else " "
        cand = cur + sep + tok
        if len(lines) < cap - 1:
            if not cur or text_advance(cand, font_px) <= max_px:
                cur = cand
            else:
                lines.append(cur)
                cur = tok
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines or [clean]


def _extract_symbol_asset(asset, role_tok, root_dir):
    if not asset or not asset.file_rel:
        return None
    fp = Path(asset.file_rel)
    if not fp.is_file() and root_dir is not None:
        fp = Path(root_dir) / asset.file_rel
    if not fp.is_file() or fp.suffix.lower() != ".svg":
        return None
    try:
        src = ET.fromstring(fp.read_text(encoding="utf-8-sig", errors="replace"))
    except Exception:
        return None
    vb = src.attrib.get("viewBox") or src.attrib.get("viewbox") or "0 0 {0:g} {1:g}".format(_flt(src.attrib.get("width"), 32.0), _flt(src.attrib.get("height"), 32.0))

    def render_elem(el):
        nm = _ltag(el.tag)
        if nm in {"title", "desc", "metadata", "defs"}:
            return ""
        attrs = {_ltag(k): v for k, v in el.attrib.items() if _ltag(k) not in {"xmlns", "id"}}
        if nm in {"rect", "circle", "ellipse", "polygon", "polyline", "path", "line"}:
            st, fl = attrs.get("stroke", "").strip().lower(), attrs.get("fill", "").strip().lower()
            if st and st != "none":
                attrs["stroke"] = role_tok["accent_hex"]
            if fl and fl != "none":
                attrs["fill"] = role_tok["accent_hex"] if (nm == "circle" and _flt(attrs.get("r"), 10.0) <= 4.5) else role_tok["fill_hex"]
            if "stroke-width" in attrs:
                attrs["stroke-width"] = "{0:.2f}".format(max(1.2, _flt(attrs["stroke-width"], 1.8)))
        attr_str = "".join(' {0}="{1}"'.format(k, qattr(v)) for k, v in attrs.items())
        children = [render_elem(c) for c in list(el)]
        inner = "".join(c for c in children if c)
        return "<{0}{1}>{2}</{0}>".format(nm, attr_str, inner) if inner else "<{0}{1}/>".format(nm, attr_str)

    frags = [render_elem(ch) for ch in list(src)]
    return SymbolAsset("icon-" + asset.asset_id, vb, [f for f in frags if f])


def _snap_point(px, py, boxes, y_push, is_end):
    best = None
    for b in boxes:
        ox, oy, ow, oh = b["orig_x"], b["orig_y"] + y_push, b["orig_w"], b["orig_h"]
        nx, ny, nw, nh = b["x"], b["y"], b["w"], b["h"]
        pad = 2.0 if is_end else 0.0
        pairs = (
            ((ox + ow, oy + oh * 0.5), (nx + nw + pad, ny + nh * 0.5)),
            ((ox, oy + oh * 0.5), (nx - pad, ny + nh * 0.5)),
            ((ox + ow * 0.5, oy + oh), (nx + nw * 0.5, ny + nh + pad)),
            ((ox + ow * 0.5, oy), (nx + nw * 0.5, ny - pad)),
        )
        for (ax, ay), (tx, ty) in pairs:
            d = math.hypot(px - ax, py - ay)
            if d <= 26.0 and (best is None or d < best[0]):
                best = (d, tx, ty)
    return (best[1], best[2]) if best is not None else (px, py)


class SeriesComposer:
    """Harmonizes SVG panels, synthesizes structured graphs, and flattens raster figures."""

    def __init__(self, ws, theme):
        self.ws = ws
        self.theme = theme
        self.resolver = ThemeResolver()
        self.raster = RasterPipeline()

    def build_all(self, out_dir):
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        records = []
        for panel in self.ws.panels:
            if panel.origin_kind == "svg_file" and panel.origin_rel:
                records.append(self._harmonize_svg(panel, out_path))
            elif panel.origin_kind == "raster_file" and panel.origin_rel:
                records.append(self._harmonize_raster(panel, out_path))
            else:
                records.append(self._synthesize_structured(panel, out_path))
        return records

    def _unpack_svg(self, root, vw, vh):
        groups, texts, edges = [], [], []

        def visit(parent):
            for ch in list(parent):
                nm = _ltag(ch.tag)
                if nm in {"defs", "title", "desc", "metadata"}:
                    continue
                if nm == "g":
                    gid = str(ch.attrib.get("id") or "").lower()
                    nested = [sub for sub in list(ch) if _ltag(sub.tag) == "g"]
                    if gid.startswith("layer-") or (nested and not any(_ltag(sub.tag) == "rect" for sub in list(ch))):
                        if gid not in {"layer-legend", "layer-background"}:
                            visit(ch)
                    else:
                        groups.append(ch)
                elif nm == "text":
                    texts.append(ch)
                elif nm in {"line", "polyline", "path"}:
                    edges.append(ch)
                elif nm == "rect" and _flt(ch.attrib.get("width")) >= vw * 0.9 and _flt(ch.attrib.get("height")) >= vh * 0.9:
                    continue

        visit(root)
        return groups, texts, edges

    def _harmonize_svg(self, panel, out_dir):
        src = Path(panel.origin_rel)
        if not src.is_file() and self.ws.input_root is not None:
            src = Path(self.ws.input_root) / panel.origin_rel
        dpi = int(self.theme.geometry["dpi_target"])
        try:
            root = ET.fromstring(src.read_text(encoding="utf-8-sig", errors="replace"))
        except Exception as exc:
            return {"panel_id": panel.panel_id, "heading": panel.heading, "layout_dir": panel.layout_dir, "edit_mode": panel.edit_mode, "origin_kind": "svg_file", "style_id": self.theme.style_id, "svg_name": None, "png_name": None, "png_engine": "none", "dpi": dpi, "nodes_in": 0, "nodes_out": 0, "icons_used": 0, "terms_applied": [], "bindings": [], "notes": ["svg_parse_err:" + type(exc).__name__]}

        vb_nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", root.attrib.get("viewBox") or root.attrib.get("viewbox") or "")]
        vw, vh = (vb_nums[2], vb_nums[3]) if len(vb_nums) == 4 else (_flt(root.attrib.get("width"), 760.0), _flt(root.attrib.get("height"), 280.0))
        groups, free_texts, connectors = self._unpack_svg(root, vw, vh)

        fnt, gm = self.theme.typography, self.theme.geometry
        symbols, seen_syms, terms_hit, bindings = [], set(), [], []
        boxes = []
        for idx, grp in enumerate(groups):
            gid = grp.attrib.get("id") or "node-{0}".format(idx + 1)
            raw_lbl = " ".join("".join(t.itertext()).strip() for t in grp.iter() if _ltag(t.tag) == "text" and "".join(t.itertext()).strip())
            norm_lbl, hit = ThemeResolver.apply_glossary(raw_lbl, self.ws.glossary)
            terms_hit.extend(hit)

            asset = ThemeResolver.match_asset(norm_lbl, self.ws.assets, grp.attrib.get("data-asset") or grp.attrib.get("data-asset-id"), gid)
            rname = grp.attrib.get("data-role") or grp.attrib.get("data-kind") or (asset.role if asset else None) or "role_{0}".format((idx % len(self.theme.palette)) + 1)
            rtok = self.resolver.ensure_role(self.theme, rname, asset.preferred_hex if asset else None, asset.badge_shape if asset else None, asset.asset_id if asset else None)

            rects = [c for c in grp.iter() if _ltag(c.tag) == "rect"]
            rx = _flt(rects[0].attrib.get("x"), 32.0 + idx * 240.0) if rects else 32.0 + idx * 240.0
            ry = _flt(rects[0].attrib.get("y"), 92.0) if rects else 92.0
            rw = max(144.0, _flt(rects[0].attrib.get("width"), gm["box_width"])) if rects else gm["box_width"]
            rh = max(62.0, _flt(rects[0].attrib.get("height"), 74.0)) if rects else 74.0

            sym_id = None
            if asset and asset.file_rel:
                if asset.asset_id not in seen_syms:
                    sa = _extract_symbol_asset(asset, rtok, self.ws.input_root)
                    if sa is not None:
                        symbols.append(sa)
                        seen_syms.add(asset.asset_id)
                if asset.asset_id in seen_syms:
                    sym_id = "icon-" + asset.asset_id

            avail = max(84.0, rw - (11.5 + gm["icon_dim"] + 9.5 + 12.0))
            lines = wrap_text(norm_lbl or gid, avail, fnt["label_px"], 3)
            widest = max((text_advance(ln, fnt["label_px"]) for ln in lines), default=44.0)
            nw = max(rw, 11.5 + gm["icon_dim"] + 9.5 + widest + 18.0)
            nh = max(rh, len(lines) * (fnt["label_px"] * 1.32) + 26.0)
            boxes.append({"orig_x": rx, "orig_y": ry, "orig_w": rw, "orig_h": rh, "x": rx, "y": ry, "w": nw, "h": nh, "gid": gid, "label": norm_lbl or gid, "lines": lines, "role": rtok, "asset": asset, "sym_id": sym_id})

        boxes.sort(key=lambda b: (round(b["y"] / 42.0), b["x"]))
        rows = []
        for b in boxes:
            bucket = next((r for r in rows if abs(r[0]["orig_y"] - b["orig_y"]) < 36.0), None)
            if bucket is not None:
                bucket.append(b)
            else:
                rows.append([b])
        for row in rows:
            rmax, rtop = max(b["h"] for b in row), min(b["y"] for b in row)
            for b in row:
                b["h"], b["y"] = rmax, rtop

        for i in range(1, len(boxes)):
            prev, cur = boxes[i - 1], boxes[i]
            if abs(prev["y"] - cur["y"]) < max(prev["h"], cur["h"]) * 0.75:
                shift = (prev["x"] + prev["w"] + 40.0) - cur["x"]
                if shift > 0.0:
                    cur["x"] += shift

        banners, has_hdr = [], False
        for te in free_texts:
            raw_t = "".join(te.itertext()).strip()
            if not raw_t:
                continue
            nt, hit = ThemeResolver.apply_glossary(raw_t, self.ws.glossary)
            terms_hit.extend(hit)
            tx, ty = max(24.0, _flt(te.attrib.get("x"), 32.0)), max(28.0, _flt(te.attrib.get("y"), 38.0))
            ofs = _flt(te.attrib.get("font-size"), fnt["title_px"])
            is_h = ty < 72.0 or ofs >= 16.0
            has_hdr = has_hdr or is_h
            fs = fnt["title_px"] if is_h else max(fnt["floor_px"], min(fnt["label_px"], ofs))
            banners.append(BannerText(nt, tx, ty, fs, fnt["font_family"], self.theme.ink_hex, bold=is_h))

        norm_head, _ = ThemeResolver.apply_glossary(panel.heading, self.ws.glossary)
        if not has_hdr and norm_head:
            banners.append(BannerText(norm_head, 32.0, 38.0, fnt["title_px"], fnt["font_family"], self.theme.ink_hex, bold=True))

        hdr_bot = max((bn.y + 18.0 for bn in banners if bn.bold), default=0.0)
        y_push = max(0.0, (hdr_bot + 18.0) - min((b["y"] for b in boxes), default=96.0)) if boxes else 0.0
        if y_push > 0.0:
            for b in boxes:
                b["y"] += y_push

        used_roles, seen_r = [], set()
        for b in boxes:
            rk = b["role"]["role"]
            if rk not in seen_r:
                seen_r.add(rk)
                used_roles.append({"role": rk, "fill_hex": b["role"]["fill_hex"], "accent_hex": b["role"]["accent_hex"], "advance": text_advance(rk, fnt["meta_px"])})

        max_x = max([vw] + [b["x"] + b["w"] + 36.0 for b in boxes] + [bn.x + text_advance(bn.text, bn.font_px, bn.bold) + 36.0 for bn in banners])
        max_y = max([vh + y_push] + [b["y"] + b["h"] + 28.0 for b in boxes])
        leg_w = 40.0 + sum(24.0 + item["advance"] + 22.0 for item in used_roles)
        fw = int(math.ceil(max(max_x, leg_w + 32.0, 760.0)))
        ly = max_y + 10.0
        fh = int(math.ceil(max_y + (34.0 if used_roles else 0.0) + 26.0))

        scene = SceneDocument(fw, fh, norm_head, panel.panel_id, self.theme.style_id, panel.layout_dir, self.theme.background_hex)
        scene.symbols = symbols
        scene.banners = banners

        for cn in connectors:
            nm = _ltag(cn.tag)
            pts = []
            if nm == "line":
                pts = [(_flt(cn.attrib.get("x1")), _flt(cn.attrib.get("y1")) + y_push), (_flt(cn.attrib.get("x2")), _flt(cn.attrib.get("y2")) + y_push)]
            elif nm == "path":
                pn = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", cn.attrib.get("d", ""))]
                if len(pn) == 4:
                    pts = [(pn[0], pn[1] + y_push), (pn[2], pn[3] + y_push)]
                elif cn.attrib.get("d"):
                    scene.connectors.append(RawPathLink(cn.attrib["d"], self.theme.connector_hex, gm["edge_stroke_px"], y_push))
            if len(pts) == 2:
                x1, y1 = _snap_point(pts[0][0], pts[0][1], boxes, y_push, False)
                x2, y2 = _snap_point(pts[1][0], pts[1][1], boxes, y_push, True)
                scene.connectors.append(ArrowSegment(x1, y1, x2, y2, self.theme.connector_hex, gm["edge_stroke_px"]))

        icons_used = 0
        for idx, b in enumerate(boxes):
            rt, ast = b["role"], b["asset"]
            if b["sym_id"]:
                icons_used += 1
            scene.cards.append(NodeCard({
                "svg_id": b["gid"], "role": rt["role"], "asset_id": ast.asset_id if ast else rt["role"],
                "style_id": self.theme.style_id, "order": idx + 1, "x": b["x"], "y": b["y"], "w": b["w"], "h": b["h"],
                "corner_rx": gm["corner_rx"], "fill_hex": rt["fill_hex"], "accent_hex": rt["accent_hex"],
                "stroke_px": gm["node_stroke_px"], "icon_dim": gm["icon_dim"], "sym_id": b["sym_id"],
                "badge_shape": rt["badge_shape"], "lines": b["lines"], "sublabel": "", "label_px": fnt["label_px"],
                "meta_px": fnt["meta_px"], "font_family": fnt["font_family"], "ink_hex": rt["ink_hex"], "subink_hex": self.theme.subink_hex,
            }))
            bindings.append({"node_id": b["gid"], "label": b["label"], "role": rt["role"], "asset_id": ast.asset_id if ast else rt["role"], "icon_embedded": bool(b["sym_id"]), "accent_hex": rt["accent_hex"], "fill_hex": rt["fill_hex"]})
        if used_roles:
            scene.legend = LegendStrip(used_roles, 32.0, ly, fnt["meta_px"], fnt["font_family"], self.theme.subink_hex)

        return self._write_scene(scene, panel, norm_head, "svg_file", len(groups), len(boxes), icons_used, terms_hit, bindings, out_dir)

    def _compute_layers(self, panel):
        adj = {n.node_id: [] for n in panel.nodes}
        indeg = {n.node_id: 0 for n in panel.nodes}
        for e in panel.links:
            if e.src in adj and e.dst in indeg:
                adj[e.src].append(e.dst)
                indeg[e.dst] += 1
        lv = {n.node_id: 0 for n in panel.nodes if indeg[n.node_id] == 0}
        q = deque(lv.keys())
        steps, cap = 0, max(1, len(panel.nodes) * 3)
        while q and steps < cap:
            steps += 1
            u = q.popleft()
            for v in adj[u]:
                lv[v] = min(max(lv.get(v, 0), lv[u] + 1), max(0, len(panel.nodes) - 1))
                indeg[v] -= 1
                if indeg[v] <= 0:
                    q.append(v)
        for n in panel.nodes:
            lv.setdefault(n.node_id, 0)
        return lv

    def _synthesize_structured(self, panel, out_dir):
        fnt, gm = self.theme.typography, self.theme.geometry
        symbols, seen_syms, terms_hit, bindings = [], set(), [], []
        used_roles, seen_r = [], set()
        boxes = {}

        for nd in panel.nodes:
            lbl, h1 = ThemeResolver.apply_glossary(nd.label, self.ws.glossary)
            sub, h2 = ThemeResolver.apply_glossary(nd.sublabel, self.ws.glossary)
            terms_hit.extend(h1 + h2)
            asset = ThemeResolver.match_asset(lbl, self.ws.assets, nd.asset_id, nd.node_id)
            rt = self.resolver.ensure_role(self.theme, nd.role, asset.preferred_hex if asset else None, nd.shape_hint or (asset.badge_shape if asset else None), asset.asset_id if asset else nd.asset_id)
            if rt["role"] not in seen_r:
                seen_r.add(rt["role"])
                used_roles.append({"role": rt["role"], "fill_hex": rt["fill_hex"], "accent_hex": rt["accent_hex"], "advance": text_advance(rt["role"], fnt["meta_px"])})
            sym_id = None
            if asset and asset.file_rel:
                if asset.asset_id not in seen_syms:
                    sa = _extract_symbol_asset(asset, rt, self.ws.input_root)
                    if sa is not None:
                        symbols.append(sa)
                        seen_syms.add(asset.asset_id)
                if asset.asset_id in seen_syms:
                    sym_id = "icon-" + asset.asset_id
            avail = gm["box_width"] - (12.0 + gm["icon_dim"] + 10.0 + 12.0)
            lines = wrap_text(lbl, avail, fnt["label_px"], 3)
            widest = max([text_advance(ln, fnt["label_px"]) for ln in lines] + ([text_advance(sub, fnt["meta_px"])] if sub else [48.0]))
            bw = max(gm["box_width"], 12.0 + gm["icon_dim"] + 10.0 + widest + 16.0)
            bh = max(68.0, len(lines) * (fnt["label_px"] * 1.32) + (fnt["meta_px"] * 1.45 if sub else 0.0) + 24.0)
            boxes[nd.node_id] = {"node": nd, "label": lbl, "sub": sub, "lines": lines, "role": rt, "asset": asset, "sym_id": sym_id, "w": bw, "h": bh, "x": 0.0, "y": 0.0}

        margin = gm["outer_margin"]
        top_y = margin + (68.0 if panel.subheading else 48.0)
        lv = self._compute_layers(panel)

        if panel.layout_dir == "grid":
            cols = max(1, int(math.ceil(math.sqrt(max(1, len(panel.nodes))))))
            cw = max((b["w"] for b in boxes.values()), default=gm["box_width"])
            ch = max((b["h"] for b in boxes.values()), default=74.0)
            for idx, nd in enumerate(panel.nodes):
                boxes[nd.node_id]["x"] = margin + (idx % cols) * (cw + gm["col_spacing"] * 0.7)
                boxes[nd.node_id]["y"] = top_y + (idx // cols) * (ch + gm["row_spacing"] + 18.0)
        elif panel.layout_dir == "vertical":
            by_l = {}
            for nd in panel.nodes:
                by_l.setdefault(lv[nd.node_id], []).append(nd.node_id)
            cy = top_y
            for k in sorted(by_l):
                cx, mh = margin, 0.0
                for nid in by_l[k]:
                    boxes[nid]["x"], boxes[nid]["y"] = cx, cy
                    cx += boxes[nid]["w"] + gm["col_spacing"] * 0.65
                    mh = max(mh, boxes[nid]["h"])
                cy += mh + max(gm["row_spacing"] + 28.0, 52.0)
        else:
            by_l = {}
            for nd in panel.nodes:
                by_l.setdefault(lv[nd.node_id], []).append(nd.node_id)
            if by_l and all(len(v) == 1 for v in by_l.values()):
                uh = max((b["h"] for b in boxes.values()), default=74.0)
                for b in boxes.values():
                    b["h"] = uh
            cx = margin
            for k in sorted(by_l):
                cy, mw = top_y, 0.0
                for nid in by_l[k]:
                    boxes[nid]["x"], boxes[nid]["y"] = cx, cy
                    cy += boxes[nid]["h"] + gm["row_spacing"]
                    mw = max(mw, boxes[nid]["w"])
                cx += mw + gm["col_spacing"]

        norm_head, _ = ThemeResolver.apply_glossary(panel.heading, self.ws.glossary)
        rx_max = max((b["x"] + b["w"] for b in boxes.values()), default=margin + 420.0)
        by_max = max((b["y"] + b["h"] for b in boxes.values()), default=top_y + 120.0)
        fw = int(math.ceil(max(rx_max + margin, text_advance(norm_head, fnt["title_px"], True) + margin * 2, (text_advance(panel.subheading, fnt["subtitle_px"]) + margin * 2) if panel.subheading else 0.0, margin * 2 + sum(22.0 + r["advance"] + 22.0 for r in used_roles), 720.0)))
        ly = by_max + 26.0
        fh = int(math.ceil(ly + (36.0 if used_roles else 16.0) + 18.0))

        scene = SceneDocument(fw, fh, norm_head, panel.panel_id, self.theme.style_id, panel.layout_dir, self.theme.background_hex)
        scene.symbols = symbols
        scene.banners.append(BannerText(norm_head, margin, margin + 12.0, fnt["title_px"], fnt["font_family"], self.theme.ink_hex, bold=True))
        if panel.subheading:
            scene.banners.append(BannerText(panel.subheading, margin, margin + 34.0, fnt["subtitle_px"], fnt["font_family"], self.theme.subink_hex, bold=False))

        for e in panel.links:
            if e.src in boxes and e.dst in boxes:
                sb, tb = boxes[e.src], boxes[e.dst]
                if panel.layout_dir == "vertical":
                    x1, y1, x2, y2 = sb["x"] + sb["w"] * 0.5, sb["y"] + sb["h"], tb["x"] + tb["w"] * 0.5, tb["y"] - 2.0
                else:
                    x1, y1, x2, y2 = sb["x"] + sb["w"], sb["y"] + sb["h"] * 0.5, tb["x"] - 2.0, tb["y"] + tb["h"] * 0.5
                scene.connectors.append(ArrowSegment(x1, y1, x2, y2, self.theme.connector_hex, gm["edge_stroke_px"], e.caption, fnt["meta_px"], fnt["font_family"], self.theme.subink_hex, panel.layout_dir == "vertical"))

        icons_used = 0
        for idx, nd in enumerate(panel.nodes):
            b = boxes[nd.node_id]
            rt, ast = b["role"], b["asset"]
            if b["sym_id"]:
                icons_used += 1
            scene.cards.append(NodeCard({
                "svg_id": "node-" + nd.node_id, "role": rt["role"], "asset_id": ast.asset_id if ast else (nd.asset_id or rt["role"]),
                "style_id": self.theme.style_id, "order": idx + 1, "x": b["x"], "y": b["y"], "w": b["w"], "h": b["h"],
                "corner_rx": gm["corner_rx"], "fill_hex": rt["fill_hex"], "accent_hex": rt["accent_hex"],
                "stroke_px": gm["node_stroke_px"], "icon_dim": gm["icon_dim"], "sym_id": b["sym_id"],
                "badge_shape": rt["badge_shape"], "lines": b["lines"], "sublabel": b["sub"], "label_px": fnt["label_px"],
                "meta_px": fnt["meta_px"], "font_family": fnt["font_family"], "ink_hex": rt["ink_hex"], "subink_hex": self.theme.subink_hex,
            }))
            bindings.append({"node_id": nd.node_id, "label": b["label"], "role": rt["role"], "asset_id": ast.asset_id if ast else (nd.asset_id or rt["role"]), "icon_embedded": bool(b["sym_id"]), "accent_hex": rt["accent_hex"], "fill_hex": rt["fill_hex"]})
        if used_roles:
            scene.legend = LegendStrip(used_roles, margin, ly, fnt["meta_px"], fnt["font_family"], self.theme.subink_hex)

        return self._write_scene(scene, panel, norm_head, "structured", len(panel.nodes), len(panel.nodes), icons_used, terms_hit, bindings, out_dir)

    def _write_scene(self, scene, panel, norm_head, kind, n_in, n_out, icons, terms, bindings, out_dir):
        svg_name, png_name = panel.panel_id + ".svg", panel.panel_id + ".png"
        svg_path, png_path = out_dir / svg_name, out_dir / png_name
        svg_path.write_text(scene.serialize_svg(), encoding="utf-8")
        dpi = int(self.theme.geometry["dpi_target"])
        ok, eng = self.raster.render_scene(scene, svg_path, png_path, dpi)
        return {
            "panel_id": panel.panel_id, "heading": norm_head, "layout_dir": panel.layout_dir,
            "edit_mode": panel.edit_mode, "origin_kind": kind, "style_id": self.theme.style_id,
            "svg_name": svg_name, "png_name": png_name if ok else None, "png_engine": eng, "dpi": dpi,
            "nodes_in": n_in, "nodes_out": n_out, "icons_used": icons, "terms_applied": terms,
            "bindings": bindings, "notes": [] if ok else ["png_render_failed"],
        }

    def _harmonize_raster(self, panel, out_dir):
        src = Path(panel.origin_rel)
        if not src.is_file() and self.ws.input_root is not None:
            src = Path(self.ws.input_root) / panel.origin_rel
        png_name = panel.panel_id + ".png"
        dpi = int(self.theme.geometry["dpi_target"])
        ok, eng, applied = self.raster.harmonize_raster(src, out_dir / png_name, panel.heading, self.theme, self.ws.glossary)
        return {
            "panel_id": panel.panel_id, "heading": panel.heading, "layout_dir": panel.layout_dir,
            "edit_mode": panel.edit_mode, "origin_kind": "raster_file", "style_id": self.theme.style_id,
            "svg_name": None, "png_name": png_name if ok else None, "png_engine": eng, "dpi": dpi,
            "nodes_in": 1, "nodes_out": 1, "icons_used": 0, "terms_applied": applied,
            "bindings": [], "notes": [] if ok else ["raster_flatten_failed"],
        }
