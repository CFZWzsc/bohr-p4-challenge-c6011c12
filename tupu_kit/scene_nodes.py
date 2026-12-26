"""Polymorphic declarative scene-graph primitives for SVG XML and direct PIL/MPL rendering."""

import math
from xml.sax.saxutils import escape as xml_esc


def qattr(val):
    return xml_esc(str(val), {'"': "&quot;"})


def rgb_from_hex(code):
    raw = str(code or "#182230").strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(c + c for c in raw)
    if len(raw) != 6:
        return (24, 34, 48)
    return (int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16))


class SymbolAsset:
    """Reusable <symbol> vector icon converted from external SVG markup."""

    def __init__(self, sym_id, view_box, inner_fragments):
        self.sym_id = sym_id
        self.view_box = view_box
        self.inner_fragments = list(inner_fragments)

    def to_svg_lines(self):
        head = '    <symbol id="{0}" viewBox="{1}">'.format(qattr(self.sym_id), qattr(self.view_box))
        body = ["      " + frag for frag in self.inner_fragments]
        return [head] + body + ["    </symbol>"]


class BannerText:
    """Title, subtitle, or standalone caption element."""

    def __init__(self, text, x, y, font_px, font_family, fill_hex, bold=False, anchor="start"):
        self.text = text
        self.x = float(x)
        self.y = float(y)
        self.font_px = float(font_px)
        self.font_family = font_family
        self.fill_hex = fill_hex
        self.bold = bool(bold)
        self.anchor = anchor

    def to_svg_lines(self):
        wt = "700" if self.bold else "400"
        anc = ' text-anchor="{0}"'.format(self.anchor) if self.anchor != "start" else ""
        return [
            '    <text x="{0:.1f}" y="{1:.1f}"{2} font-family="{3}" font-size="{4:g}" font-weight="{5}" fill="{6}">{7}</text>'.format(
                self.x, self.y, anc, qattr(self.font_family), self.font_px, wt, qattr(self.fill_hex), xml_esc(self.text)
            )
        ]

    def paint_pil(self, draw, scale, font_picker):
        fnt = font_picker(self.font_px * scale, self.bold, self.text)
        tx = self.x * scale
        if self.anchor == "middle":
            tx -= len(self.text) * self.font_px * scale * 0.25
        draw.text((tx, (self.y - self.font_px * 0.85) * scale), self.text, fill=rgb_from_hex(self.fill_hex), font=fnt)

    def paint_mpl(self, ax):
        ha = {"middle": "center", "end": "right"}.get(self.anchor, "left")
        ax.text(
            self.x, self.y, self.text,
            fontsize=max(7.5, self.font_px * 0.75),
            fontweight="bold" if self.bold else "normal",
            color=self.fill_hex, ha=ha, va="baseline",
        )


class ArrowSegment:
    """Directed straight connector with explicit vector triangular arrowhead."""

    def __init__(self, x1, y1, x2, y2, color_hex, stroke_px, caption="", caption_font_px=11.0, font_family="Arial", caption_color="#475569", vertical_hint=False):
        self.x1, self.y1 = float(x1), float(y1)
        self.x2, self.y2 = float(x2), float(y2)
        self.color_hex = color_hex
        self.stroke_px = float(stroke_px)
        self.caption = caption
        self.caption_font_px = float(caption_font_px)
        self.font_family = font_family
        self.caption_color = caption_color
        self.vertical_hint = vertical_hint

    def _arrow_geom(self):
        dx, dy = self.x2 - self.x1, self.y2 - self.y1
        dist = math.hypot(dx, dy)
        if dist < 1.0:
            return None
        ux, uy = dx / dist, dy / dist
        hl, hw = 8.5, 4.2
        sx2 = self.x2 - ux * min(hl * 0.85, dist * 0.4)
        sy2 = self.y2 - uy * min(hl * 0.85, dist * 0.4)
        bx, by = self.x2 - ux * hl, self.y2 - uy * hl
        px, py = -uy * hw, ux * hw
        tri = [(self.x2, self.y2), (bx + px, by + py), (bx - px, by - py)]
        return (sx2, sy2, tri)

    def to_svg_lines(self):
        g = self._arrow_geom()
        if g is None:
            return []
        sx2, sy2, tri = g
        pts = " ".join("{0:.1f},{1:.1f}".format(a, b) for a, b in tri)
        out = [
            '    <line x1="{0:.1f}" y1="{1:.1f}" x2="{2:.1f}" y2="{3:.1f}" stroke="{4}" stroke-width="{5:.2f}"/>'.format(
                self.x1, self.y1, sx2, sy2, qattr(self.color_hex), self.stroke_px
            ),
            '    <polygon points="{0}" fill="{1}"/>'.format(pts, qattr(self.color_hex)),
        ]
        if self.caption:
            mx = (self.x1 + self.x2) * 0.5 + (10.0 if self.vertical_hint else 0.0)
            my = (self.y1 + self.y2) * 0.5 + (4.0 if self.vertical_hint else -8.0)
            anc = "start" if self.vertical_hint else "middle"
            out.append(
                '    <text x="{0:.1f}" y="{1:.1f}" text-anchor="{2}" font-family="{3}" font-size="{4:g}" fill="{5}">{6}</text>'.format(
                    mx, my, anc, qattr(self.font_family), self.caption_font_px, qattr(self.caption_color), xml_esc(self.caption)
                )
            )
        return out

    def paint_pil(self, draw, scale, font_picker):
        g = self._arrow_geom()
        if g is None:
            return
        sx2, sy2, tri = g
        col = rgb_from_hex(self.color_hex)
        draw.line([self.x1 * scale, self.y1 * scale, sx2 * scale, sy2 * scale], fill=col, width=max(1, int(round(self.stroke_px * scale))))
        draw.polygon([(a * scale, b * scale) for a, b in tri], fill=col)
        if self.caption:
            mx = (self.x1 + self.x2) * 0.5 + (10.0 if self.vertical_hint else 0.0)
            my = (self.y1 + self.y2) * 0.5 + (4.0 if self.vertical_hint else -8.0)
            fnt = font_picker(self.caption_font_px * scale, False, self.caption)
            draw.text((mx * scale, (my - self.caption_font_px * 0.85) * scale), self.caption, fill=rgb_from_hex(self.caption_color), font=fnt)

    def paint_mpl(self, ax):
        import matplotlib.patches as mpatches  # type: ignore

        g = self._arrow_geom()
        if g is None:
            return
        sx2, sy2, tri = g
        ax.plot([self.x1, sx2], [self.y1, sy2], color=self.color_hex, linewidth=self.stroke_px * 0.75)
        ax.add_patch(mpatches.Polygon(tri, closed=True, facecolor=self.color_hex, edgecolor="none"))
        if self.caption:
            mx = (self.x1 + self.x2) * 0.5 + (10.0 if self.vertical_hint else 0.0)
            my = (self.y1 + self.y2) * 0.5 + (4.0 if self.vertical_hint else -8.0)
            ax.text(mx, my, self.caption, fontsize=max(7.5, self.caption_font_px * 0.75), color=self.caption_color, ha="left" if self.vertical_hint else "center", va="baseline")


class RawPathLink:
    """Preserved non-straight <path> connector shifted vertically if needed."""

    def __init__(self, d_str, color_hex, stroke_px, dy=0.0):
        self.d_str = d_str
        self.color_hex = color_hex
        self.stroke_px = float(stroke_px)
        self.dy = float(dy)

    def to_svg_lines(self):
        tf = ' transform="translate(0,{0:.1f})"'.format(self.dy) if self.dy > 0.0 else ""
        return [
            '    <path d="{0}" fill="none" stroke="{1}" stroke-width="{2:.2f}"{3}/>'.format(
                qattr(self.d_str), qattr(self.color_hex), self.stroke_px, tf
            )
        ]

    def paint_pil(self, draw, scale, font_picker):
        return None

    def paint_mpl(self, ax):
        return None


class NodeCard:
    """Semantic scientific object card with embedded <use> icon or geometric badge and wrapped text."""

    def __init__(self, spec):
        self.spec = spec

    def _badge_svg(self, ix, iy, sz, fill, stroke, shape):
        cx, cy, r = ix + sz * 0.5, iy + sz * 0.5, sz * 0.42
        if shape == "square":
            return '<rect x="{0:.1f}" y="{1:.1f}" width="{2:.1f}" height="{3:.1f}" rx="2.5" fill="{4}" stroke="{5}" stroke-width="1.8"/>'.format(
                ix + sz * 0.12, iy + sz * 0.12, sz * 0.76, sz * 0.76, fill, stroke
            )
        if shape == "triangle":
            pts = "{0:.1f},{1:.1f} {2:.1f},{3:.1f} {4:.1f},{5:.1f}".format(cx, iy + sz * 0.1, ix + sz * 0.9, iy + sz * 0.88, ix + sz * 0.1, iy + sz * 0.88)
            return '<polygon points="{0}" fill="{1}" stroke="{2}" stroke-width="1.8"/>'.format(pts, fill, stroke)
        if shape == "diamond":
            pts = "{0:.1f},{1:.1f} {2:.1f},{3:.1f} {4:.1f},{5:.1f} {6:.1f},{7:.1f}".format(cx, iy + sz * 0.08, ix + sz * 0.92, cy, cx, iy + sz * 0.92, ix + sz * 0.08, cy)
            return '<polygon points="{0}" fill="{1}" stroke="{2}" stroke-width="1.8"/>'.format(pts, fill, stroke)
        if shape == "hexagon":
            pts = " ".join("{0:.1f},{1:.1f}".format(cx + r * math.cos(math.radians(60 * k - 30)), cy + r * math.sin(math.radians(60 * k - 30))) for k in range(6))
            return '<polygon points="{0}" fill="{1}" stroke="{2}" stroke-width="1.8"/>'.format(pts, fill, stroke)
        if shape == "capsule":
            return '<rect x="{0:.1f}" y="{1:.1f}" width="{2:.1f}" height="{3:.1f}" rx="{4:.1f}" fill="{5}" stroke="{6}" stroke-width="1.8"/>'.format(
                ix + sz * 0.06, iy + sz * 0.24, sz * 0.88, sz * 0.52, sz * 0.26, fill, stroke
            )
        return '<circle cx="{0:.1f}" cy="{1:.1f}" r="{2:.1f}" fill="{3}" stroke="{4}" stroke-width="1.8"/>'.format(cx, cy, r, fill, stroke)

    def to_svg_lines(self):
        s = self.spec
        x, y, w, h = s["x"], s["y"], s["w"], s["h"]
        ix, iy, isz = x + 11.5, y + (h - s["icon_dim"]) * 0.5, s["icon_dim"]
        lines = [
            '    <g id="{0}" data-role="{1}" data-asset="{2}" data-style-id="{3}" data-order="{4}">'.format(
                qattr(s["svg_id"]), qattr(s["role"]), qattr(s["asset_id"]), qattr(s["style_id"]), s["order"]
            ),
            '      <rect x="{0:.1f}" y="{1:.1f}" width="{2:.1f}" height="{3:.1f}" rx="{4:.1f}" ry="{4:.1f}" fill="{5}" stroke="{6}" stroke-width="{7:.2f}"/>'.format(
                x, y, w, h, s["corner_rx"], qattr(s["fill_hex"]), qattr(s["accent_hex"]), s["stroke_px"]
            ),
        ]
        if s.get("sym_id"):
            lines.append(
                '      <use href="#{0}" x="{1:.1f}" y="{2:.1f}" width="{3:.1f}" height="{4:.1f}"/>'.format(
                    qattr(s["sym_id"]), ix, iy, isz, isz
                )
            )
        else:
            lines.append("      " + self._badge_svg(ix, iy, isz, qattr(s["fill_hex"]), qattr(s["accent_hex"]), s["badge_shape"]))

        tx = ix + isz + 9.5
        fpx = s["label_px"]
        lh = fpx * 1.32
        sub = s.get("sublabel") or ""
        sub_h = s["meta_px"] * 1.45 if sub else 0.0
        text_lines = s["lines"]
        y0 = y + (h - (len(text_lines) * lh + sub_h)) * 0.5 + fpx * 0.88
        if len(text_lines) == 1:
            lines.append(
                '      <text x="{0:.1f}" y="{1:.1f}" font-family="{2}" font-size="{3:g}" font-weight="600" fill="{4}">{5}</text>'.format(
                    tx, y0, qattr(s["font_family"]), fpx, qattr(s["ink_hex"]), xml_esc(text_lines[0])
                )
            )
        else:
            lines.append(
                '      <text x="{0:.1f}" y="{1:.1f}" font-family="{2}" font-size="{3:g}" font-weight="600" fill="{4}">'.format(
                    tx, y0, qattr(s["font_family"]), fpx, qattr(s["ink_hex"])
                )
            )
            for idx, ln in enumerate(text_lines):
                dy = "0" if idx == 0 else "{0:.1f}".format(lh)
                lines.append('        <tspan x="{0:.1f}" dy="{1}">{2}</tspan>'.format(tx, dy, xml_esc(ln)))
            lines.append("      </text>")
        if sub:
            lines.append(
                '      <text x="{0:.1f}" y="{1:.1f}" font-family="{2}" font-size="{3:g}" fill="{4}">{5}</text>'.format(
                    tx, y0 + len(text_lines) * lh + 2.0, qattr(s["font_family"]), s["meta_px"], qattr(s["subink_hex"]), xml_esc(sub)
                )
            )
        lines.append("    </g>")
        return lines

    def paint_pil(self, draw, scale, font_picker):
        s = self.spec
        x, y, w, h = s["x"] * scale, s["y"] * scale, s["w"] * scale, s["h"] * scale
        fc, ec = rgb_from_hex(s["fill_hex"]), rgb_from_hex(s["accent_hex"])
        sw = max(1, int(round(s["stroke_px"] * scale)))
        rx = s["corner_rx"] * scale
        if hasattr(draw, "rounded_rectangle") and rx > 1.0:
            draw.rounded_rectangle([x, y, x + w, y + h], radius=rx, fill=fc, outline=ec, width=sw)
        else:
            draw.rectangle([x, y, x + w, y + h], fill=fc, outline=ec, width=sw)

        ix = (s["x"] + 11.5) * scale
        iy = (s["y"] + (s["h"] - s["icon_dim"]) * 0.5) * scale
        isz = s["icon_dim"] * scale
        draw.ellipse([ix + isz * 0.1, iy + isz * 0.1, ix + isz * 0.9, iy + isz * 0.9], fill=fc, outline=ec, width=max(1, int(round(1.8 * scale))))

        tx = (s["x"] + 11.5 + s["icon_dim"] + 9.5) * scale
        fpx = s["label_px"]
        lh = fpx * 1.32
        sub = s.get("sublabel") or ""
        sub_h = s["meta_px"] * 1.45 if sub else 0.0
        y0 = s["y"] + (s["h"] - (len(s["lines"]) * lh + sub_h)) * 0.5 + fpx * 0.88
        ink = rgb_from_hex(s["ink_hex"])
        for idx, ln in enumerate(s["lines"]):
            fnt = font_picker(fpx * scale, True, ln)
            draw.text((tx, (y0 + idx * lh - fpx * 0.85) * scale), ln, fill=ink, font=fnt)
        if sub:
            mfnt = font_picker(s["meta_px"] * scale, False, sub)
            draw.text((tx, (y0 + len(s["lines"]) * lh + 2.0 - s["meta_px"] * 0.85) * scale), sub, fill=rgb_from_hex(s["subink_hex"]), font=mfnt)

    def paint_mpl(self, ax):
        import matplotlib.patches as mpatches  # type: ignore

        s = self.spec
        x, y, w, h = s["x"], s["y"], s["w"], s["h"]
        ax.add_patch(mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size={0}".format(s["corner_rx"]), facecolor=s["fill_hex"], edgecolor=s["accent_hex"], linewidth=s["stroke_px"] * 0.75))
        ix, iy, isz = x + 11.5, y + (h - s["icon_dim"]) * 0.5, s["icon_dim"]
        ax.add_patch(mpatches.Circle((ix + isz * 0.5, iy + isz * 0.5), radius=isz * 0.4, facecolor=s["fill_hex"], edgecolor=s["accent_hex"], linewidth=1.3))
        tx = ix + isz + 9.5
        fpx = s["label_px"]
        lh = fpx * 1.32
        sub = s.get("sublabel") or ""
        sub_h = s["meta_px"] * 1.45 if sub else 0.0
        y0 = y + (h - (len(s["lines"]) * lh + sub_h)) * 0.5 + fpx * 0.88
        for idx, ln in enumerate(s["lines"]):
            ax.text(tx, y0 + idx * lh, ln, fontsize=max(7.5, fpx * 0.75), fontweight="semibold", color=s["ink_hex"], ha="left", va="baseline")
        if sub:
            ax.text(tx, y0 + len(s["lines"]) * lh + 2.0, sub, fontsize=max(7.5, s["meta_px"] * 0.75), color=s["subink_hex"], ha="left", va="baseline")


class LegendStrip:
    """Bottom role swatch legend strip."""

    def __init__(self, items, start_x, y, meta_px, font_family, subink_hex):
        self.items = list(items)
        self.start_x = float(start_x)
        self.y = float(y)
        self.meta_px = float(meta_px)
        self.font_family = font_family
        self.subink_hex = subink_hex

    def to_svg_lines(self):
        if not self.items:
            return []
        out = ['  <g id="layer-legend">']
        cx = self.start_x
        for item in self.items:
            out.append(
                '    <rect x="{0:.1f}" y="{1:.1f}" width="14" height="14" rx="3" fill="{2}" stroke="{3}" stroke-width="1.6"/>'.format(
                    cx, self.y, qattr(item["fill_hex"]), qattr(item["accent_hex"])
                )
            )
            out.append(
                '    <text x="{0:.1f}" y="{1:.1f}" font-family="{2}" font-size="{3:g}" fill="{4}">{5}</text>'.format(
                    cx + 20.0, self.y + 11.5, qattr(self.font_family), self.meta_px, qattr(self.subink_hex), xml_esc(item["role"])
                )
            )
            cx += 20.0 + item["advance"] + 22.0
        out.append("  </g>")
        return out

    def paint_pil(self, draw, scale, font_picker):
        cx = self.start_x
        for item in self.items:
            draw.rectangle([cx * scale, self.y * scale, (cx + 14.0) * scale, (self.y + 14.0) * scale], fill=rgb_from_hex(item["fill_hex"]), outline=rgb_from_hex(item["accent_hex"]), width=max(1, int(round(1.6 * scale))))
            fnt = font_picker(self.meta_px * scale, False, item["role"])
            draw.text(((cx + 20.0) * scale, (self.y + 11.5 - self.meta_px * 0.85) * scale), item["role"], fill=rgb_from_hex(self.subink_hex), font=fnt)
            cx += 20.0 + item["advance"] + 22.0

    def paint_mpl(self, ax):
        import matplotlib.patches as mpatches  # type: ignore

        cx = self.start_x
        for item in self.items:
            ax.add_patch(mpatches.Rectangle((cx, self.y), 14.0, 14.0, facecolor=item["fill_hex"], edgecolor=item["accent_hex"], linewidth=1.2))
            ax.text(cx + 20.0, self.y + 11.5, item["role"], fontsize=max(7.5, self.meta_px * 0.75), color=self.subink_hex, ha="left", va="baseline")
            cx += 20.0 + item["advance"] + 22.0


class SceneDocument:
    """Unified multi-layer scene graph supporting SVG XML emission and direct rasterization."""

    def __init__(self, width, height, title, figure_id, style_id, orientation, bg_hex):
        self.width = int(width)
        self.height = int(height)
        self.title = title
        self.figure_id = figure_id
        self.style_id = style_id
        self.orientation = orientation
        self.bg_hex = bg_hex
        self.symbols = []
        self.banners = []
        self.connectors = []
        self.cards = []
        self.legend = None

    def serialize_svg(self):
        parts = [
            '<?xml version="1.0" encoding="utf-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {0} {1}" width="{0}" height="{1}" data-style-id="{2}" data-figure-id="{3}" data-orientation="{4}">'.format(
                self.width, self.height, qattr(self.style_id), qattr(self.figure_id), qattr(self.orientation)
            ),
            "  <title>{0}</title>".format(xml_esc(self.title)),
        ]
        if self.symbols:
            parts.append("  <defs>")
            for sym in self.symbols:
                parts.extend(sym.to_svg_lines())
            parts.append("  </defs>")
        parts.append('  <rect id="canvas-bg" x="0" y="0" width="{0}" height="{1}" fill="{2}"/>'.format(self.width, self.height, qattr(self.bg_hex)))

        parts.append('  <g id="layer-title">')
        for bn in self.banners:
            parts.extend(bn.to_svg_lines())
        parts.append("  </g>")

        parts.append('  <g id="layer-connectors">')
        for edge in self.connectors:
            parts.extend(edge.to_svg_lines())
        parts.append("  </g>")

        parts.append('  <g id="layer-nodes">')
        for card in self.cards:
            parts.extend(card.to_svg_lines())
        parts.append("  </g>")

        if self.legend is not None:
            parts.extend(self.legend.to_svg_lines())
        parts.append("</svg>")
        return "\n".join(parts) + "\n"

    def paint_all_pil(self, draw, scale, font_picker):
        for group in (self.banners, self.connectors, self.cards):
            for elem in group:
                elem.paint_pil(draw, scale, font_picker)
        if self.legend is not None:
            self.legend.paint_pil(draw, scale, font_picker)

    def paint_all_mpl(self, ax):
        for group in (self.banners, self.connectors, self.cards):
            for elem in group:
                elem.paint_mpl(ax)
        if self.legend is not None:
            self.legend.paint_mpl(ax)
