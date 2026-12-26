"""Visual theme resolution: Tol/Okabe-Ito CVD palette, WCAG 2.1 AAA tints, and style_id locking."""

import hashlib
import json
import re
from collections import ChainMap
from pathlib import Path
from types import SimpleNamespace

try:
    from PIL import Image as _PILImage  # type: ignore
except ImportError:
    _PILImage = None  # type: ignore

CVD_PALETTE = ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#332288", "#44AA99")
BADGES = ("circle", "square", "triangle", "diamond", "hexagon", "capsule")
BADGE_MAP = {
    "circle": "circle", "dot": "circle", "round": "circle", "ellipse": "circle",
    "square": "square", "box": "square", "rect": "square", "rectangle": "square",
    "triangle": "triangle", "tri": "triangle", "delta": "triangle",
    "diamond": "diamond", "rhombus": "diamond", "rhomb": "diamond",
    "hexagon": "hexagon", "hex": "hexagon",
    "capsule": "capsule", "pill": "capsule", "rounded": "capsule",
}
DEFAULT_STACK = "Arial, Helvetica, DejaVu Sans, Noto Sans CJK SC, Source Han Sans SC, sans-serif"
HEX_RE = re.compile(r"^#?([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$")


def norm_hex(raw):
    if not isinstance(raw, str):
        return None
    m = HEX_RE.match(raw.strip())
    if not m:
        return None
    d = m.group(1)
    return "#" + ("".join(c + c for c in d) if len(d) == 3 else d).upper()


def _to_rgb(hx):
    c = norm_hex(hx) or "#000000"
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def _luminance(hx):
    ch = [((v / 255.0) / 12.92 if (v / 255.0) <= 0.03928 else (((v / 255.0) + 0.055) / 1.055) ** 2.4) for v in _to_rgb(hx)]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def wcag_ratio(a, b):
    la, lb = _luminance(a), _luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def make_aaa_fill(accent_hex, ink_hex="#182230"):
    r, g, b = _to_rgb(accent_hex)
    for k in range(9):
        t = min(0.96, 0.86 + k * 0.025)
        cand = "#{0:02X}{1:02X}{2:02X}".format(int(round(r + (255 - r) * t)), int(round(g + (255 - g) * t)), int(round(b + (255 - b) * t)))
        ratio = wcag_ratio(cand, ink_hex)
        if ratio >= 7.0:
            return cand, round(ratio, 2)
    return "#F4F7FA", round(wcag_ratio("#F4F7FA", ink_hex), 2)


def _px(raw, fallback, is_pt=False):
    if raw is None:
        return float(fallback)
    if isinstance(raw, (int, float)):
        return float(raw) * (96.0 / 72.0) if is_pt else float(raw)
    m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*(pt|px)?\s*$", str(raw), re.I)
    if not m:
        return float(fallback)
    v = float(m.group(1))
    u = (m.group(2) or "").lower()
    return v * (96.0 / 72.0) if (u == "pt" or (not u and is_pt)) else v


def _clamp(v, lo, hi):
    return round(max(lo, min(hi, float(v))), 2)


class ThemeResolver:
    """Builds or reloads a locked visual theme with deterministic style_id and glossary normalization."""

    def resolve(self, ws, lock_path=None):
        if lock_path and Path(lock_path).is_file():
            loaded = self._load_locked(Path(lock_path))
            if loaded is not None:
                self._sync_roles(ws, loaded)
                return loaded

        s_in = ws.style_hints
        f_in = ws.font_hints
        nt = s_in.get("typography") if isinstance(s_in.get("typography"), dict) else {}
        merged_font = ChainMap(f_in, nt, s_in)

        bg = norm_hex(s_in.get("background")) or "#FFFFFF"
        family = str(merged_font.get("font_family") or merged_font.get("primary_font") or DEFAULT_STACK).strip() or DEFAULT_STACK
        if isinstance(f_in.get("fallback_fonts"), list):
            fb = ", ".join(str(x).strip() for x in f_in["fallback_fonts"] if str(x).strip())
            if fb and fb.lower() not in family.lower():
                family = "{0}, {1}".format(family, fb)

        def fsize(px_ks, pt_ks, dflt, lo, hi):
            for layer in (f_in, nt, s_in):
                for k in px_ks:
                    if layer.get(k) is not None:
                        return _clamp(_px(layer[k], dflt, False), lo, hi)
                for k in pt_ks:
                    if layer.get(k) is not None:
                        return _clamp(_px(layer[k], dflt, True), lo, hi)
            return float(dflt)

        floor_px = fsize(("floor_px", "min_floor_px", "min_font_px"), ("min_font_pt",), 10.0, 10.0, 14.0)
        typography = {
            "font_family": family,
            "title_px": fsize(("title_px", "title", "title_size"), ("title_pt",), 22.0, 20.0, 38.0),
            "subtitle_px": fsize(("subtitle_px", "subtitle", "panel_title_px"), ("subtitle_pt",), 13.5, 11.5, 18.0),
            "label_px": fsize(("label_px", "label", "body_px", "node_label_px"), ("label_pt", "body_pt"), 13.0, max(12.0, floor_px), 18.0),
            "meta_px": fsize(("meta_px", "meta", "caption_px", "tick_px"), ("meta_pt", "caption_pt", "tick_pt"), 11.0, floor_px, 14.0),
            "floor_px": floor_px,
        }

        ns = s_in.get("stroke") if isinstance(s_in.get("stroke"), dict) else {}
        nn = s_in.get("node") if isinstance(s_in.get("node"), dict) else {}
        np_sp = s_in.get("spacing") if isinstance(s_in.get("spacing"), dict) else {}
        min_sw = _clamp(_px(f_in.get("min_stroke_pt"), 0.75, True) if "min_stroke_pt" in f_in else 0.75, 0.75, 2.0)
        node_sw = _clamp(_px(ns.get("node") or s_in.get("stroke_width") or f_in.get("stroke_width_px"), 1.8), min_sw, 4.0)
        edge_sw = _clamp(_px(ns.get("edge") or s_in.get("connector_stroke") or node_sw, 1.6), min_sw, 3.5)
        geometry = {
            "node_stroke_px": node_sw,
            "edge_stroke_px": edge_sw,
            "min_stroke_px": min_sw,
            "corner_rx": _clamp(_px(nn.get("radius") or s_in.get("corner_radius"), 8.0), 0.0, 18.0),
            "box_width": _clamp(_px(nn.get("width") or s_in.get("node_width"), 208.0), 144.0, 320.0),
            "inner_pad": _clamp(_px(nn.get("pad"), 14.0), 8.0, 26.0),
            "icon_dim": _clamp(_px(nn.get("icon"), 22.0), 14.0, 32.0),
            "col_spacing": _clamp(_px(np_sp.get("column"), 84.0), 48.0, 180.0),
            "row_spacing": _clamp(_px(np_sp.get("row"), 28.0), 14.0, 72.0),
            "outer_margin": 42.0,
            "dpi_target": int(_clamp(float(f_in.get("dpi") or s_in.get("dpi") or 300), 300, 600)),
        }

        role_map, swatches, origin, alerts = {}, [], "tol_okabe_default", []
        raw_pal = s_in.get("palette") or s_in.get("colors") or s_in.get("series_colors")
        if isinstance(raw_pal, dict):
            for rk, rv in raw_pal.items():
                hx = norm_hex(rv)
                if hx:
                    role_map[str(rk).strip()] = hx
                    if hx not in swatches:
                        swatches.append(hx)
            if swatches:
                origin = "input_role_palette"
        elif isinstance(raw_pal, list):
            for item in raw_pal:
                hx = norm_hex(item)
                if hx and hx not in swatches:
                    swatches.append(hx)
            if swatches:
                origin = "input_palette_list"

        for a in ws.assets.values():
            hx = norm_hex(a.preferred_hex)
            if hx:
                role_map.setdefault(a.role, hx)
                if hx not in swatches:
                    swatches.append(hx)
                    if origin == "tol_okabe_default":
                        origin = "asset_palette"

        if not swatches and ws.reference_files:
            sampled = self._sample_refs(ws.reference_files, ws.input_root)
            if sampled:
                swatches.extend(sampled)
                origin = "reference_sampled"

        if not swatches:
            alerts.append({"code": "default_palette_applied", "severity": "info", "detail": "Applied Tol/Okabe-Ito CVD palette."})

        for c in CVD_PALETTE:
            if len(swatches) >= 8:
                break
            if c not in swatches:
                swatches.append(c)

        fp_blob = json.dumps({"background": bg, "palette": swatches, "typography": typography, "geometry": geometry}, sort_keys=True, separators=(",", ":")).encode("utf-8")
        sid = hashlib.sha256(fp_blob).hexdigest()[:16]
        theme = SimpleNamespace(
            style_id=sid, origin=origin, background_hex=bg, ink_hex="#182230", subink_hex="#475569",
            connector_hex="#334155", palette=tuple(swatches), typography=typography, geometry=geometry,
            roles={}, locked_source=None, alerts=alerts,
        )
        for rk, hx in role_map.items():
            self.ensure_role(theme, rk, preferred_hex=hx)
        self._sync_roles(ws, theme)
        return theme

    def _sample_refs(self, refs, root):
        if _PILImage is None:
            return []
        found = []
        for rel in refs[:2]:
            fp = Path(rel) if Path(rel).is_file() else (root / rel if root else Path(rel))
            if not fp.is_file() or fp.suffix.lower() == ".svg":
                continue
            try:
                with _PILImage.open(fp) as im:
                    q = im.convert("RGB").resize((96, 96)).quantize(colors=12)
                    pal = q.getpalette() or []
                    for _, idx in sorted(q.getcolors() or [], reverse=True):
                        r, g, b = pal[idx * 3 : idx * 3 + 3]
                        if (max(r, g, b) > 235 and min(r, g, b) > 220) or max(r, g, b) < 28 or (max(r, g, b) - min(r, g, b)) < 24:
                            continue
                        hx = "#{0:02X}{1:02X}{2:02X}".format(r, g, b)
                        if hx not in found:
                            found.append(hx)
                        if len(found) >= 6:
                            return found
            except Exception:
                continue
        return found

    def ensure_role(self, theme, role_name, preferred_hex=None, preferred_badge=None, asset_id=None):
        key = str(role_name or "default").strip() or "default"
        if key in theme.roles:
            return theme.roles[key]
        slot = len(theme.roles)
        accent = norm_hex(preferred_hex) or theme.palette[slot % len(theme.palette)]
        badge = BADGE_MAP.get(str(preferred_badge or "").strip().lower()) or BADGES[slot % len(BADGES)]
        fill, cr_ink = make_aaa_fill(accent, theme.ink_hex)
        tok = {
            "role": key, "accent_hex": accent, "fill_hex": fill, "ink_hex": theme.ink_hex,
            "badge_shape": badge, "asset_id": asset_id, "contrast_ink_fill": cr_ink,
            "contrast_accent_bg": round(wcag_ratio(accent, theme.background_hex), 2),
        }
        theme.roles[key] = tok
        return tok

    def _sync_roles(self, ws, theme):
        seen_badge = {}
        for a in ws.assets.values():
            b = BADGE_MAP.get(str(a.badge_shape or "").strip().lower())
            if b:
                prev = seen_badge.get(a.role)
                if prev and prev != b:
                    theme.alerts.append({"code": "icon_shape_conflict", "severity": "warn", "detail": "Role {0} icon conflict ({1} vs {2})".format(a.role, prev, b)})
                else:
                    seen_badge[a.role] = b
            self.ensure_role(theme, a.role, a.preferred_hex, seen_badge.get(a.role), a.asset_id)
        for p in ws.panels:
            for nd in p.nodes:
                b = BADGE_MAP.get(str(nd.shape_hint or "").strip().lower())
                if b:
                    prev = seen_badge.get(nd.role)
                    if prev and prev != b:
                        theme.alerts.append({"code": "icon_shape_conflict", "severity": "warn", "detail": "Role {0} node icon conflict ({1} vs {2})".format(nd.role, prev, b)})
                    else:
                        seen_badge[nd.role] = b
                self.ensure_role(theme, nd.role, None, seen_badge.get(nd.role), nd.asset_id)

    def _load_locked(self, fp):
        try:
            raw = json.loads(fp.read_text(encoding="utf-8-sig"))
        except Exception:
            return None
        if not isinstance(raw, dict) or not raw.get("style_id"):
            return None
        t, g = raw.get("typography") or {}, raw.get("geometry") or {}
        pal = tuple(norm_hex(c) or CVD_PALETTE[0] for c in (raw.get("palette") or CVD_PALETTE))
        roles = {}
        for rk, rv in (raw.get("roles") or {}).items():
            if isinstance(rv, dict):
                roles[str(rk)] = {
                    "role": str(rv.get("role") or rk),
                    "accent_hex": norm_hex(rv.get("accent_hex")) or pal[0],
                    "fill_hex": norm_hex(rv.get("fill_hex") or rv.get("fill_tint_hex")) or "#F4F7FA",
                    "ink_hex": norm_hex(rv.get("ink_hex") or rv.get("text_hex")) or "#182230",
                    "badge_shape": str(rv.get("badge_shape") or rv.get("icon_shape") or "circle"),
                    "asset_id": rv.get("asset_id"),
                    "contrast_ink_fill": float(rv.get("contrast_ink_fill") or 14.0),
                    "contrast_accent_bg": float(rv.get("contrast_accent_bg") or 4.5),
                }
        return SimpleNamespace(
            style_id=str(raw["style_id"]), origin="locked_style_config",
            background_hex=norm_hex(raw.get("background")) or "#FFFFFF",
            ink_hex=norm_hex(raw.get("ink_hex")) or "#182230",
            subink_hex=norm_hex(raw.get("subink_hex")) or "#475569",
            connector_hex=norm_hex(raw.get("connector_hex")) or "#334155",
            palette=pal, typography=dict(t), geometry=dict(g), roles=roles,
            locked_source=fp.name, alerts=[],
        )

    @staticmethod
    def to_config_dict(theme):
        return {
            "schema": "tupu-series-harmonizer/style-config-v2",
            "style_id": theme.style_id,
            "source": theme.origin,
            "locked_from": theme.locked_source,
            "background": theme.background_hex,
            "ink_hex": theme.ink_hex,
            "subink_hex": theme.subink_hex,
            "connector_hex": theme.connector_hex,
            "palette": list(theme.palette),
            "typography": dict(theme.typography),
            "geometry": dict(theme.geometry),
            "roles": dict(theme.roles),
            "reuse_policy": {
                "incremental_lock": "Use --supplement <spec.json> --lock-style style_config.json to keep style_id invariant.",
                "wcag_tint_floor": 7.0,
                "min_font_px": theme.typography.get("floor_px", 10.0),
                "min_stroke_px": theme.geometry.get("min_stroke_px", 0.75),
            },
        }

    @staticmethod
    def apply_glossary(text, glossary):
        if not text or not glossary:
            return text, []
        res, hits = text, []
        for src, dst in glossary:
            if not src or src == dst or src not in res:
                continue
            lb = r"(?<![A-Za-z0-9_])" if re.match(r"^[A-Za-z0-9_]", src) else ""
            rb = r"(?![A-Za-z0-9_])" if re.search(r"[A-Za-z0-9_]$", src) else ""
            nxt, cnt = re.subn(lb + re.escape(src) + rb, dst, res)
            if cnt > 0:
                res = nxt
                hits.append({"source": src, "canonical": dst, "count": str(cnt)})
        return res, hits

    @staticmethod
    def match_asset(label, assets, explicit_id=None, group_id=None):
        if explicit_id and explicit_id in assets:
            return assets[explicit_id]
        hay = "{0} {1}".format(group_id or "", label or "").lower()
        hits = [(len(al.strip()), a) for a in assets.values() for al in a.aliases if al.strip() and al.strip().lower() in hay]
        hits.sort(key=lambda pair: (-pair[0], pair[1].asset_id))
        return hits[0][1] if hits else None
