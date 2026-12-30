"""Vector SVG harmonizer: color/WCAG math, curve geometry, icon baking, and M2 layout."""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from .manifest_loader import (
    AssetDescriptor,
    CaseBundle,
    PanelInput,
    StyleTokenSet,
    TermRule,
)

MM_PER_INCH = 25.4
PT_PER_INCH = 72.0
PT_PER_MM = PT_PER_INCH / MM_PER_INCH

CSS_NAMED_COLORS: dict[str, tuple[int, int, int]] = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "red": (204, 0, 0),
    "green": (0, 128, 0),
    "blue": (0, 0, 204),
    "navy": (0, 0, 128),
    "teal": (0, 128, 128),
    "gray": (128, 128, 128),
    "grey": (128, 128, 128),
    "silver": (192, 192, 192),
    "orange": (230, 138, 0),
    "purple": (128, 0, 128),
    "yellow": (230, 204, 0),
    "cyan": (0, 180, 216),
    "magenta": (204, 0, 153),
    "brown": (139, 69, 19),
}

UNIT_GLUE_PATTERN = re.compile(
    r"([-+]?\d+(?:\.\d+)?)\s+"
    r"(uL/min|µL/min|mL/min|mA/cm2|mA/cm²|mV/dec|g/mm|cm-1|cm⁻¹|wt%|at%|"
    r"nm|um|µm|mm|cm|m|kV|MV|V|mV|mW|uW|W|kW|MHz|GHz|kHz|Hz|ps|ns|us|µs|ms|s|min|h|"
    r"C|°C|K|A|Å|eV|keV|MeV|rpm|bar|Pa|kPa|MPa|mol|mM|uM|µM|nM|M|mg|ug|µg|mL|uL|µL|L|%)(?=$|[\s,.;:)\]])"
)


class ColorEngine:
    """Alpha premultiplication over white and WCAG 2.1 contrast enforcement."""

    @staticmethod
    def parse_rgba(raw: str | None) -> tuple[int, int, int, float] | None:
        if raw is None:
            return None
        s = raw.strip().lower()
        if not s or s in ("none", "transparent"):
            return None
        if s in CSS_NAMED_COLORS:
            r, g, b = CSS_NAMED_COLORS[s]
            return r, g, b, 1.0
        if re.fullmatch(r"#[0-9a-f]{3}", s):
            return int(s[1] * 2, 16), int(s[2] * 2, 16), int(s[3] * 2, 16), 1.0
        if re.fullmatch(r"#[0-9a-f]{6}", s):
            return int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16), 1.0
        if re.fullmatch(r"#[0-9a-f]{8}", s):
            return (
                int(s[1:3], 16),
                int(s[3:5], 16),
                int(s[5:7], 16),
                int(s[7:9], 16) / 255.0,
            )
        m_rgb = re.fullmatch(r"rgb\(\s*([^)]+)\s*\)", s)
        if m_rgb:
            parts = [p.strip() for p in m_rgb.group(1).split(",")]
            if len(parts) == 3:
                vals = [max(0, min(255, int(round(float(p.rstrip("%")) * (2.55 if p.endswith("%") else 1.0))))) for p in parts]
                return vals[0], vals[1], vals[2], 1.0
        m_rgba = re.fullmatch(r"rgba\(\s*([^)]+)\s*\)", s)
        if m_rgba:
            parts = [p.strip() for p in m_rgba.group(1).split(",")]
            if len(parts) == 4:
                vals = [max(0, min(255, int(round(float(p))))) for p in parts[:3]]
                alpha = max(0.0, min(1.0, float(parts[3])))
                return vals[0], vals[1], vals[2], alpha
        return None

    @staticmethod
    def premultiply_over_white(r: int, g: int, b: int, alpha: float) -> str:
        a = max(0.0, min(1.0, float(alpha)))
        pr = max(0, min(255, round(r * a + 255.0 * (1.0 - a))))
        pg = max(0, min(255, round(g * a + 255.0 * (1.0 - a))))
        pb = max(0, min(255, round(b * a + 255.0 * (1.0 - a))))
        return f"#{pr:02X}{pg:02X}{pb:02X}"

    @classmethod
    def flatten_to_opaque_hex(cls, raw: str | None, opacity: float = 1.0, fallback: str = "#000000") -> str:
        if raw is not None and raw.strip().lower() == "none":
            return "none"
        parsed = cls.parse_rgba(raw)
        if parsed is None:
            return fallback
        r, g, b, a = parsed
        return cls.premultiply_over_white(r, g, b, a * max(0.0, min(1.0, opacity)))

    @classmethod
    def make_tint(cls, accent_hex: str, white_fraction: float = 0.89) -> str:
        parsed = cls.parse_rgba(accent_hex)
        if parsed is None:
            return "#F4F7FA"
        r, g, b, _ = parsed
        return cls.premultiply_over_white(r, g, b, 1.0 - white_fraction)

    @classmethod
    def relative_luminance(cls, hex_color: str) -> float:
        parsed = cls.parse_rgba(hex_color)
        if parsed is None:
            return 1.0
        r, g, b, _ = parsed

        def _lin(ch: int) -> float:
            c = ch / 255.0
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

        return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)

    @classmethod
    def contrast_ratio(cls, fg_hex: str, bg_hex: str) -> float:
        l1 = cls.relative_luminance(fg_hex)
        l2 = cls.relative_luminance(bg_hex)
        hi, lo = max(l1, l2), min(l1, l2)
        return (hi + 0.05) / (lo + 0.05)

    @classmethod
    def select_compliant_ink(cls, bg_hex: str, prefer_blue: bool = False) -> str:
        if prefer_blue and cls.contrast_ratio("#002855", bg_hex) >= 7.0:
            return "#002855"
        if cls.contrast_ratio("#000000", bg_hex) >= 4.5:
            return "#000000"
        return "#000000"


@dataclass(frozen=True)
class Affine2D:
    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0
    e: float = 0.0
    f: float = 0.0

    def multiply(self, other: Affine2D) -> Affine2D:
        return Affine2D(
            self.a * other.a + self.c * other.b,
            self.b * other.a + self.d * other.b,
            self.a * other.c + self.c * other.d,
            self.b * other.c + self.d * other.d,
            self.a * other.e + self.c * other.f + self.e,
            self.b * other.e + self.d * other.f + self.f,
        )

    def apply(self, x: float, y: float) -> tuple[float, float]:
        return (self.a * x + self.c * y + self.e, self.b * x + self.d * y + self.f)

    @classmethod
    def parse(cls, expr: str | None) -> Affine2D:
        if not expr:
            return cls()
        mat = cls()
        for fn, arg_str in re.findall(r"([a-zA-Z]+)\s*\(([^)]*)\)", expr):
            vals = [float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", arg_str)]
            name = fn.lower()
            step = cls()
            if name == "translate" and vals:
                tx = vals[0]
                ty = vals[1] if len(vals) > 1 else 0.0
                step = cls(1.0, 0.0, 0.0, 1.0, tx, ty)
            elif name == "scale" and vals:
                sx = vals[0]
                sy = vals[1] if len(vals) > 1 else sx
                step = cls(sx, 0.0, 0.0, sy, 0.0, 0.0)
            elif name == "rotate" and vals:
                rad = math.radians(vals[0])
                cos_r, sin_r = math.cos(rad), math.sin(rad)
                rot = cls(cos_r, sin_r, -sin_r, cos_r, 0.0, 0.0)
                if len(vals) >= 3:
                    cx, cy = vals[1], vals[2]
                    step = cls(1, 0, 0, 1, cx, cy).multiply(rot).multiply(cls(1, 0, 0, 1, -cx, -cy))
                else:
                    step = rot
            elif name == "matrix" and len(vals) >= 6:
                step = cls(vals[0], vals[1], vals[2], vals[3], vals[4], vals[5])
            elif name == "skewx" and vals:
                step = cls(1.0, 0.0, math.tan(math.radians(vals[0])), 1.0, 0.0, 0.0)
            elif name == "skewy" and vals:
                step = cls(1.0, math.tan(math.radians(vals[0])), 0.0, 1.0, 0.0, 0.0)
            mat = mat.multiply(step)
        return mat


@dataclass
class FlattenedSubpath:
    points: list[tuple[float, float]]
    closed: bool = False


class PathGeometry:
    """SVG path parser supporting M/L/H/V/C/S/Q/T/A/Z with cubic Bezier arc conversion."""

    _CMD_OR_NUM = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")

    @classmethod
    def _tokenize(cls, d: str) -> list[str]:
        return cls._CMD_OR_NUM.findall(d or "")

    @staticmethod
    def _consume_arc_args(tokens: list[str], idx: int) -> tuple[tuple[float, float, float, int, int, float, float] | None, int]:
        """Consumes 7 elliptical arc arguments handling glued 0/1 flags."""
        raw_stream: list[str] = []
        pos = idx
        while len(raw_stream) < 7 and pos < len(tokens):
            tok = tokens[pos]
            if tok.isalpha():
                break
            if len(raw_stream) in (3, 4):
                if tok in ("0", "1"):
                    raw_stream.append(tok)
                    pos += 1
                elif len(tok) > 1 and tok[0] in ("0", "1"):
                    raw_stream.append(tok[0])
                    remainder = tok[1:]
                    tokens = list(tokens)
                    tokens[pos] = remainder
                    # Keep scanning remaining digits for the second flag or x coord
                    if len(raw_stream) == 4 and remainder[0] in ("0", "1") and len(remainder) > 1:
                        raw_stream.append(remainder[0])
                        tokens[pos] = remainder[1:]
                    elif len(raw_stream) == 4 and remainder in ("0", "1"):
                        raw_stream.append(remainder)
                        pos += 1
                else:
                    raw_stream.append("1" if float(tok) != 0.0 else "0")
                    pos += 1
            else:
                raw_stream.append(tok)
                pos += 1
        if len(raw_stream) < 7:
            return None, pos
        return (
            float(raw_stream[0]),
            float(raw_stream[1]),
            float(raw_stream[2]),
            int(float(raw_stream[3]) != 0.0),
            int(float(raw_stream[4]) != 0.0),
            float(raw_stream[5]),
            float(raw_stream[6]),
        ), pos

    @staticmethod
    def arc_to_cubics(
        x1: float,
        y1: float,
        rx_in: float,
        ry_in: float,
        phi_deg: float,
        large_arc: int,
        sweep: int,
        x2: float,
        y2: float,
    ) -> tuple[list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]], float]:
        """Converts SVG elliptical arc to cubic Bezier segments and returns (cubics, max_err_vu)."""
        if math.hypot(x2 - x1, y2 - y1) < 1e-9:
            return [], 0.0
        rx, ry = abs(rx_in), abs(ry_in)
        if rx < 1e-9 or ry < 1e-9:
            p1 = (x1 + (x2 - x1) / 3.0, y1 + (y2 - y1) / 3.0)
            p2 = (x1 + 2.0 * (x2 - x1) / 3.0, y1 + 2.0 * (y2 - y1) / 3.0)
            return [(p1, p2, (x2, y2))], 0.0

        phi = math.radians(phi_deg % 360.0)
        cos_p, sin_p = math.cos(phi), math.sin(phi)
        dx2 = (x1 - x2) * 0.5
        dy2 = (y1 - y2) * 0.5
        x1p = cos_p * dx2 + sin_p * dy2
        y1p = -sin_p * dx2 + cos_p * dy2

        lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
        if lam > 1.0:
            scale = math.sqrt(lam)
            rx *= scale
            ry *= scale

        rx2, ry2 = rx * rx, ry * ry
        x1p2, y1p2 = x1p * x1p, y1p * y1p
        num = max(0.0, rx2 * ry2 - rx2 * y1p2 - ry2 * x1p2)
        den = rx2 * y1p2 + ry2 * x1p2
        coef = math.sqrt(num / den) if den > 1e-12 else 0.0
        if large_arc == sweep:
            coef = -coef
        cxp = coef * (rx * y1p / ry)
        cyp = coef * (-ry * x1p / rx)

        cx = cos_p * cxp - sin_p * cyp + (x1 + x2) * 0.5
        cy = sin_p * cxp + cos_p * cyp + (y1 + y2) * 0.5

        def _vec_angle(ux: float, uy: float, vx: float, vy: float) -> float:
            dot = ux * vx + uy * vy
            det = ux * vy - uy * vx
            return math.atan2(det, dot)

        ux, uy = (x1p - cxp) / rx, (y1p - cyp) / ry
        vx, vy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
        theta1 = _vec_angle(1.0, 0.0, ux, uy)
        dtheta = _vec_angle(ux, uy, vx, vy)
        if sweep == 0 and dtheta > 0.0:
            dtheta -= 2.0 * math.pi
        elif sweep == 1 and dtheta < 0.0:
            dtheta += 2.0 * math.pi

        segs = max(1, int(math.ceil(abs(dtheta) / (math.pi / 6.0))))
        step = dtheta / segs
        alpha = (4.0 / 3.0) * math.tan(step * 0.25)

        def _ellipse_pt(ang: float) -> tuple[float, float]:
            ex, ey = rx * math.cos(ang), ry * math.sin(ang)
            return (cx + cos_p * ex - sin_p * ey, cy + sin_p * ex + cos_p * ey)

        def _ellipse_deriv(ang: float) -> tuple[float, float]:
            dx, dy = -rx * math.sin(ang), ry * math.cos(ang)
            return (cos_p * dx - sin_p * dy, sin_p * dx + cos_p * dy)

        cubics: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]] = []
        max_err = 0.0
        for i in range(segs):
            t0 = theta1 + i * step
            t1 = t0 + step
            p0 = _ellipse_pt(t0)
            p3 = _ellipse_pt(t1)
            d0 = _ellipse_deriv(t0)
            d1 = _ellipse_deriv(t1)
            c1 = (p0[0] + alpha * d0[0], p0[1] + alpha * d0[1])
            c2 = (p3[0] - alpha * d1[0], p3[1] - alpha * d1[1])
            cubics.append((c1, c2, p3))

            # Measure exact radial error at segment midpoint t=0.5
            mid_true = _ellipse_pt(0.5 * (t0 + t1))
            mid_bez = (
                0.125 * p0[0] + 0.375 * c1[0] + 0.375 * c2[0] + 0.125 * p3[0],
                0.125 * p0[1] + 0.375 * c1[1] + 0.375 * c2[1] + 0.125 * p3[1],
            )
            err = math.hypot(mid_true[0] - mid_bez[0], mid_true[1] - mid_bez[1])
            if err > max_err:
                max_err = err
        return cubics, max_err

    @staticmethod
    def _sample_cubic(
        p0: tuple[float, float],
        p1: tuple[float, float],
        p2: tuple[float, float],
        p3: tuple[float, float],
    ) -> list[tuple[float, float]]:
        poly_len = (
            math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            + math.hypot(p2[0] - p1[0], p2[1] - p1[1])
            + math.hypot(p3[0] - p2[0], p3[1] - p2[1])
        )
        steps = max(12, min(48, int(math.ceil(poly_len / 2.2))))
        out: list[tuple[float, float]] = []
        for i in range(1, steps + 1):
            t = i / steps
            mt = 1.0 - t
            x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
            out.append((x, y))
        return out

    @staticmethod
    def _sample_quadratic(
        p0: tuple[float, float],
        p1: tuple[float, float],
        p2: tuple[float, float],
    ) -> list[tuple[float, float]]:
        poly_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        steps = max(10, min(40, int(math.ceil(poly_len / 2.2))))
        out: list[tuple[float, float]] = []
        for i in range(1, steps + 1):
            t = i / steps
            mt = 1.0 - t
            x = mt**2 * p0[0] + 2 * mt * t * p1[0] + t**2 * p2[0]
            y = mt**2 * p0[1] + 2 * mt * t * p1[1] + t**2 * p2[1]
            out.append((x, y))
        return out

    @classmethod
    def flatten_path(
        cls, d: str, transform: Affine2D | None = None
    ) -> tuple[list[FlattenedSubpath], float]:
        """Flattens SVG path string into smooth polylines and returns (subpaths, max_arc_err_vu)."""
        tokens = cls._tokenize(d)
        subpaths: list[FlattenedSubpath] = []
        cur_pts: list[tuple[float, float]] = []
        cx, cy = 0.0, 0.0
        sx, sy = 0.0, 0.0
        last_cmd = ""
        last_ctrl: tuple[float, float] | None = None
        max_arc_err = 0.0

        def _xf(pt: tuple[float, float]) -> tuple[float, float]:
            return transform.apply(pt[0], pt[1]) if transform is not None else pt

        def _flush(closed: bool = False) -> None:
            nonlocal cur_pts
            if len(cur_pts) >= 2:
                subpaths.append(FlattenedSubpath([_xf(p) for p in cur_pts], closed=closed))
            cur_pts = []

        idx = 0
        cmd = ""
        n_tok = len(tokens)
        while idx < n_tok:
            tok = tokens[idx]
            if tok.isalpha():
                cmd = tok
                idx += 1
            elif not cmd:
                idx += 1
                continue

            if cmd in ("M", "m"):
                if idx + 1 >= n_tok:
                    break
                x, y = float(tokens[idx]), float(tokens[idx + 1])
                idx += 2
                if cmd == "m":
                    x, y = cx + x, cy + y
                _flush(closed=False)
                cx, cy = x, y
                sx, sy = x, y
                cur_pts = [(cx, cy)]
                last_ctrl = None
                last_cmd = cmd
                cmd = "L" if cmd == "M" else "l"
            elif cmd in ("L", "l"):
                if idx + 1 >= n_tok:
                    break
                x, y = float(tokens[idx]), float(tokens[idx + 1])
                idx += 2
                if cmd == "l":
                    x, y = cx + x, cy + y
                if not cur_pts:
                    cur_pts = [(cx, cy)]
                cx, cy = x, y
                cur_pts.append((cx, cy))
                last_ctrl = None
                last_cmd = cmd
            elif cmd in ("H", "h"):
                x = float(tokens[idx])
                idx += 1
                cx = cx + x if cmd == "h" else x
                if not cur_pts:
                    cur_pts = [(cx, cy)]
                cur_pts.append((cx, cy))
                last_ctrl = None
                last_cmd = cmd
            elif cmd in ("V", "v"):
                y = float(tokens[idx])
                idx += 1
                cy = cy + y if cmd == "v" else y
                if not cur_pts:
                    cur_pts = [(cx, cy)]
                cur_pts.append((cx, cy))
                last_ctrl = None
                last_cmd = cmd
            elif cmd in ("C", "c"):
                if idx + 5 >= n_tok:
                    break
                x1, y1, x2, y2, x, y = (float(tokens[idx + k]) for k in range(6))
                idx += 6
                if cmd == "c":
                    x1, y1, x2, y2, x, y = cx + x1, cy + y1, cx + x2, cy + y2, cx + x, cy + y
                if not cur_pts:
                    cur_pts = [(cx, cy)]
                cur_pts.extend(cls._sample_cubic((cx, cy), (x1, y1), (x2, y2), (x, y)))
                last_ctrl = (x2, y2)
                cx, cy = x, y
                last_cmd = cmd
            elif cmd in ("S", "s"):
                if idx + 3 >= n_tok:
                    break
                x2, y2, x, y = (float(tokens[idx + k]) for k in range(4))
                idx += 4
                if cmd == "s":
                    x2, y2, x, y = cx + x2, cy + y2, cx + x, cy + y
                if last_cmd in ("C", "c", "S", "s") and last_ctrl is not None:
                    x1, y1 = 2.0 * cx - last_ctrl[0], 2.0 * cy - last_ctrl[1]
                else:
                    x1, y1 = cx, cy
                if not cur_pts:
                    cur_pts = [(cx, cy)]
                cur_pts.extend(cls._sample_cubic((cx, cy), (x1, y1), (x2, y2), (x, y)))
                last_ctrl = (x2, y2)
                cx, cy = x, y
                last_cmd = cmd
            elif cmd in ("Q", "q"):
                if idx + 3 >= n_tok:
                    break
                x1, y1, x, y = (float(tokens[idx + k]) for k in range(4))
                idx += 4
                if cmd == "q":
                    x1, y1, x, y = cx + x1, cy + y1, cx + x, cy + y
                if not cur_pts:
                    cur_pts = [(cx, cy)]
                cur_pts.extend(cls._sample_quadratic((cx, cy), (x1, y1), (x, y)))
                last_ctrl = (x1, y1)
                cx, cy = x, y
                last_cmd = cmd
            elif cmd in ("T", "t"):
                if idx + 1 >= n_tok:
                    break
                x, y = float(tokens[idx]), float(tokens[idx + 1])
                idx += 2
                if cmd == "t":
                    x, y = cx + x, cy + y
                if last_cmd in ("Q", "q", "T", "t") and last_ctrl is not None:
                    x1, y1 = 2.0 * cx - last_ctrl[0], 2.0 * cy - last_ctrl[1]
                else:
                    x1, y1 = cx, cy
                if not cur_pts:
                    cur_pts = [(cx, cy)]
                cur_pts.extend(cls._sample_quadratic((cx, cy), (x1, y1), (x, y)))
                last_ctrl = (x1, y1)
                cx, cy = x, y
                last_cmd = cmd
            elif cmd in ("A", "a"):
                arc_args, next_idx = cls._consume_arc_args(tokens, idx)
                if arc_args is None:
                    break
                idx = next_idx
                rx, ry, phi, laf, sf, x, y = arc_args
                if cmd == "a":
                    x, y = cx + x, cy + y
                if not cur_pts:
                    cur_pts = [(cx, cy)]
                cubics, err = cls.arc_to_cubics(cx, cy, rx, ry, phi, laf, sf, x, y)
                if err > max_arc_err:
                    max_arc_err = err
                p_start = (cx, cy)
                for c1, c2, p3 in cubics:
                    cur_pts.extend(cls._sample_cubic(p_start, c1, c2, p3))
                    p_start = p3
                cx, cy = x, y
                last_ctrl = None
                last_cmd = cmd
            elif cmd in ("Z", "z"):
                if cur_pts and math.hypot(cx - sx, cy - sy) > 1e-6:
                    cur_pts.append((sx, sy))
                cx, cy = sx, sy
                _flush(closed=True)
                last_ctrl = None
                last_cmd = cmd
                cmd = ""
            else:
                idx += 1

        _flush(closed=False)
        return subpaths, max_arc_err

    @classmethod
    def subpaths_to_svg_d(cls, subpaths: list[FlattenedSubpath]) -> str:
        segs: list[str] = []
        for sp in subpaths:
            if len(sp.points) < 2:
                continue
            x0, y0 = sp.points[0]
            parts = [f"M {x0:.2f} {y0:.2f}"]
            for px, py in sp.points[1:]:
                parts.append(f"L {px:.2f} {py:.2f}")
            if sp.closed:
                parts.append("Z")
            segs.append(" ".join(parts))
        return " ".join(segs)


class TerminologyNormalizer:
    """Applies single-pass longest-phrase-first terminology normalization preserving numbers/units."""

    def __init__(self, rules: list[TermRule]) -> None:
        self.rules = sorted(
            [r for r in rules if r.source and r.canonical and r.source != r.canonical],
            key=lambda r: (-len(r.source), r.source.lower()),
        )
        self._pattern: re.Pattern[str] | None = None
        self._lookup: dict[str, TermRule] = {}
        if self.rules:
            branches: list[str] = []
            for idx, rule in enumerate(self.rules):
                key = f"r{idx}"
                self._lookup[key] = rule
                esc = re.escape(rule.source)
                prefix = r"(?<![A-Za-z0-9_])" if rule.source[0].isalnum() else ""
                suffix = r"(?![A-Za-z0-9_])" if rule.source[-1].isalnum() else ""
                branches.append(f"(?P<{key}>{prefix}{esc}{suffix})")
            self._pattern = re.compile("|".join(branches), flags=re.IGNORECASE)

    def apply(self, text: str, panel_stem: str, node_id: str) -> tuple[str, list[dict[str, str]]]:
        if self._pattern is None or not text:
            return text, []
        applied: list[dict[str, str]] = []

        def _repl(match: re.Match[str]) -> str:
            gname = match.lastgroup
            if not gname or gname not in self._lookup:
                return match.group(0)
            rule = self._lookup[gname]
            applied.append(
                {
                    "panel": panel_stem,
                    "node_id": node_id,
                    "source": match.group(0),
                    "canonical": rule.canonical,
                }
            )
            return rule.canonical

        result = self._pattern.sub(_repl, text)
        return result, applied


@dataclass
class BakedIconShape:
    kind: str  # rect | circle | ellipse | line | polyline | polygon | path
    attrs: dict[str, Any]


@dataclass
class LoadedIcon:
    asset_id: str
    role: str
    aliases: tuple[str, ...]
    source_ref: str
    vb_w: float
    vb_h: float
    shapes: list[BakedIconShape]


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _parse_style_attr(elem: ET.Element) -> dict[str, str]:
    out: dict[str, str] = {}
    raw = elem.attrib.get("style", "")
    for item in raw.split(";"):
        if ":" in item:
            k, v = item.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def _get_attr(elem: ET.Element, name: str, default: str | None = None) -> str | None:
    if name in elem.attrib:
        return elem.attrib[name]
    st = _parse_style_attr(elem)
    return st.get(name.lower(), default)


def _num(raw: str | None, default: float = 0.0) -> float:
    if raw is None:
        return default
    m = re.search(r"[-+]?\d*\.?\d+", str(raw))
    return float(m.group(0)) if m else default


class IconVault:
    """Loads vector icons, matches nodes by strict priority, and bakes transform-free geometry."""

    def __init__(
        self,
        descriptors: dict[str, AssetDescriptor],
        role_icon_hints: dict[str, str] | None = None,
    ) -> None:
        self.descriptors = descriptors
        self.role_icon_hints: dict[str, str] = dict(role_icon_hints or {})
        self.loaded: dict[str, LoadedIcon] = {}
        self.max_arc_error_vu: float = 0.0
        for aid, desc in descriptors.items():
            icon = self._load_svg_icon(desc)
            if icon is not None:
                self.loaded[aid] = icon

    def _load_svg_icon(self, desc: AssetDescriptor) -> LoadedIcon | None:
        if desc.file_path is None or not desc.file_path.is_file():
            return None
        try:
            root = ET.fromstring(desc.file_path.read_text(encoding="utf-8-sig"))
        except Exception:
            return None
        if _strip_ns(root.tag).lower() != "svg":
            return None

        vb_x, vb_y, vb_w, vb_h = 0.0, 0.0, 32.0, 32.0
        vb = root.attrib.get("viewBox") or root.attrib.get("viewbox")
        if vb:
            nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", vb)]
            if len(nums) >= 4 and nums[2] > 0 and nums[3] > 0:
                vb_x, vb_y, vb_w, vb_h = nums[0], nums[1], nums[2], nums[3]
        else:
            vb_w = max(1.0, _num(root.attrib.get("width"), 32.0))
            vb_h = max(1.0, _num(root.attrib.get("height"), 32.0))

        norm_mat = Affine2D(1.0 / vb_w, 0.0, 0.0, 1.0 / vb_h, -vb_x / vb_w, -vb_y / vb_h)
        shapes: list[BakedIconShape] = []
        self._walk_icon_node(root, norm_mat, shapes)
        if not shapes:
            return None
        return LoadedIcon(
            asset_id=desc.asset_id,
            role=desc.role,
            aliases=desc.aliases,
            source_ref=desc.source_ref,
            vb_w=vb_w,
            vb_h=vb_h,
            shapes=shapes,
        )

    def _walk_icon_node(self, elem: ET.Element, parent_mat: Affine2D, out: list[BakedIconShape]) -> None:
        local = Affine2D.parse(elem.attrib.get("transform"))
        mat = parent_mat.multiply(local)
        tag = _strip_ns(elem.tag).lower()
        if tag in ("defs", "image", "style", "script", "metadata", "title", "desc"):
            return

        fill_raw = _get_attr(elem, "fill")
        stroke_raw = _get_attr(elem, "stroke")
        has_fill = fill_raw is not None and fill_raw.strip().lower() not in ("none", "transparent")
        has_stroke = stroke_raw is not None and stroke_raw.strip().lower() not in ("none", "transparent")
        if not has_fill and not has_stroke and tag in ("rect", "circle", "ellipse", "polygon", "path"):
            has_stroke = True

        if tag == "rect":
            x, y = _num(elem.attrib.get("x")), _num(elem.attrib.get("y"))
            w, h = _num(elem.attrib.get("width")), _num(elem.attrib.get("height"))
            if w > 0 and h > 0:
                p0 = mat.apply(x, y)
                p1 = mat.apply(x + w, y + h)
                rx = abs(mat.a) * _num(elem.attrib.get("rx"), 0.0)
                out.append(
                    BakedIconShape(
                        "rect",
                        {
                            "x": min(p0[0], p1[0]),
                            "y": min(p0[1], p1[1]),
                            "width": abs(p1[0] - p0[0]),
                            "height": abs(p1[1] - p0[1]),
                            "rx": rx,
                            "filled": has_fill,
                            "stroked": has_stroke,
                        },
                    )
                )
        elif tag == "circle":
            cx, cy, r = _num(elem.attrib.get("cx")), _num(elem.attrib.get("cy")), _num(elem.attrib.get("r"))
            if r > 0:
                c = mat.apply(cx, cy)
                rx = math.hypot(mat.a, mat.b) * r
                ry = math.hypot(mat.c, mat.d) * r
                out.append(
                    BakedIconShape(
                        "ellipse",
                        {"cx": c[0], "cy": c[1], "rx": rx, "ry": ry, "filled": has_fill, "stroked": has_stroke},
                    )
                )
        elif tag == "ellipse":
            cx, cy = _num(elem.attrib.get("cx")), _num(elem.attrib.get("cy"))
            rx, ry = _num(elem.attrib.get("rx")), _num(elem.attrib.get("ry"))
            if rx > 0 and ry > 0:
                c = mat.apply(cx, cy)
                out.append(
                    BakedIconShape(
                        "ellipse",
                        {
                            "cx": c[0],
                            "cy": c[1],
                            "rx": math.hypot(mat.a, mat.b) * rx,
                            "ry": math.hypot(mat.c, mat.d) * ry,
                            "filled": has_fill,
                            "stroked": has_stroke,
                        },
                    )
                )
        elif tag == "line":
            p1 = mat.apply(_num(elem.attrib.get("x1")), _num(elem.attrib.get("y1")))
            p2 = mat.apply(_num(elem.attrib.get("x2")), _num(elem.attrib.get("y2")))
            out.append(
                BakedIconShape(
                    "line",
                    {"x1": p1[0], "y1": p1[1], "x2": p2[0], "y2": p2[1], "filled": False, "stroked": True},
                )
            )
        elif tag in ("polyline", "polygon"):
            nums = [float(v) for v in re.findall(r"[-+]?\d*\.?\d+", elem.attrib.get("points", ""))]
            pts = [mat.apply(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
            if len(pts) >= 2:
                out.append(
                    BakedIconShape(
                        tag,
                        {"points": pts, "filled": has_fill if tag == "polygon" else False, "stroked": has_stroke or tag == "polyline"},
                    )
                )
        elif tag == "path":
            d = elem.attrib.get("d", "")
            subpaths, err = PathGeometry.flatten_path(d, transform=mat)
            if err > self.max_arc_error_vu:
                self.max_arc_error_vu = err
            if subpaths:
                out.append(
                    BakedIconShape(
                        "path",
                        {"subpaths": subpaths, "filled": has_fill, "stroked": has_stroke or not has_fill},
                    )
                )

        for child in list(elem):
            self._walk_icon_node(child, mat, out)

    def match_node(
        self,
        explicit_asset: str,
        node_role: str,
        original_label: str,
        node_id: str,
        normalized_label: str = "",
    ) -> tuple[str, str, str]:
        """Returns (asset_id, resolved_role, match_reason) by strict priority order."""
        # Priority 1: explicit node asset id
        exp = explicit_asset.strip()
        if exp:
            for aid, desc in self.descriptors.items():
                if exp.lower() == aid.lower() or exp.lower() == Path(desc.source_ref).stem.lower():
                    return aid, desc.role, "explicit_asset_id"

        # Priority 2: node role matching asset role
        role_low = node_role.strip().lower()
        if role_low:
            for aid, desc in self.descriptors.items():
                if desc.role.lower() == role_low:
                    return aid, desc.role, "role_match"

        # Priority 3: longest alias / phrase match against untouched original label first, then normalized label
        for candidate_text in (
            f"{original_label} {node_id.replace('-', ' ').replace('_', ' ')}",
            normalized_label,
        ):
            haystack = candidate_text.lower().strip()
            if not haystack:
                continue
            best_hit: tuple[int, str, str] | None = None
            for aid, desc in self.descriptors.items():
                for alias in desc.aliases:
                    al = alias.strip().lower()
                    if len(al) < 2:
                        continue
                    if al in haystack:
                        score = len(al)
                        if best_hit is None or score > best_hit[0]:
                            best_hit = (score, aid, desc.role)
            if best_hit is not None:
                return best_hit[1], best_hit[2], "alias_label_match"

        # Priority 4: clean geometric vector fallback inferred from role hints or label keywords
        inferred = self._infer_semantic_role(f"{node_role} {original_label} {normalized_label} {node_id}")
        norm_role = node_role.strip().lower().replace(" ", "_") if node_role.strip() else inferred
        shape_hint = self.role_icon_hints.get(norm_role)
        if shape_hint:
            return f"builtin_{shape_hint}", norm_role, "geometric_fallback"
        return f"builtin_{inferred}", norm_role, "geometric_fallback"

    @staticmethod
    def _infer_semantic_role(text: str) -> str:
        low = text.lower()
        if any(k in low for k in ("laser", "source", "pump", "excitation", "emit", "beam")):
            return "excitation_source"
        if any(k in low for k in ("mono", "grating", "prism", "dispers", "filter", "spectrom")):
            return "optical_disperser"
        if any(k in low for k in ("detect", "ccd", "sensor", "reader", "photodiode", "camera", "acq", "microscop", "tem")):
            return "signal_detector"
        if any(k in low for k in ("grid", "tube", "sample", "specimen", "vitrif", "plunge", "prep")):
            return "specimen_carrier"
        if any(k in low for k in ("incubat", "cryo", "temp", "thermal", "stage", "cool")):
            return "environment_stage"
        if any(k in low for k in ("qc", "quality", "check", "valid", "calibrat", "refine", "screen", "analy")):
            return "analysis_qc"
        return "workflow_stage"

    def render_icon_svg(
        self,
        asset_id: str,
        slot_x: float,
        slot_y: float,
        slot_size: float,
        stroke_hex: str,
        tint_hex: str,
        stroke_vu: float,
    ) -> list[str]:
        """Renders transform-free SVG elements inside (slot_x, slot_y, slot_size, slot_size)."""
        icon = self.loaded.get(asset_id)
        if icon is not None and icon.shapes:
            lines: list[str] = []
            for sh in icon.shapes:
                fill_val = tint_hex if sh.attrs.get("filled") else "none"
                stroke_val = stroke_hex if sh.attrs.get("stroked") else "none"
                if sh.kind == "rect":
                    x = slot_x + sh.attrs["x"] * slot_size
                    y = slot_y + sh.attrs["y"] * slot_size
                    w = max(0.5, sh.attrs["width"] * slot_size)
                    h = max(0.5, sh.attrs["height"] * slot_size)
                    rx = sh.attrs.get("rx", 0.0) * slot_size
                    lines.append(
                        f'      <rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
                        f'rx="{rx:.2f}" fill="{fill_val}" stroke="{stroke_val}" stroke-width="{stroke_vu:.2f}"/>'
                    )
                elif sh.kind == "ellipse":
                    cx = slot_x + sh.attrs["cx"] * slot_size
                    cy = slot_y + sh.attrs["cy"] * slot_size
                    rx = max(0.5, sh.attrs["rx"] * slot_size)
                    ry = max(0.5, sh.attrs["ry"] * slot_size)
                    lines.append(
                        f'      <ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" '
                        f'fill="{fill_val}" stroke="{stroke_val}" stroke-width="{stroke_vu:.2f}"/>'
                    )
                elif sh.kind == "line":
                    x1 = slot_x + sh.attrs["x1"] * slot_size
                    y1 = slot_y + sh.attrs["y1"] * slot_size
                    x2 = slot_x + sh.attrs["x2"] * slot_size
                    y2 = slot_y + sh.attrs["y2"] * slot_size
                    lines.append(
                        f'      <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                        f'stroke="{stroke_hex}" stroke-width="{stroke_vu:.2f}" stroke-linecap="round"/>'
                    )
                elif sh.kind in ("polyline", "polygon"):
                    pts_str = " ".join(
                        f"{slot_x + px * slot_size:.2f},{slot_y + py * slot_size:.2f}"
                        for px, py in sh.attrs["points"]
                    )
                    lines.append(
                        f'      <{sh.kind} points="{pts_str}" fill="{fill_val}" '
                        f'stroke="{stroke_val}" stroke-width="{stroke_vu:.2f}" stroke-linejoin="round"/>'
                    )
                elif sh.kind == "path":
                    scaled = [
                        FlattenedSubpath(
                            [(slot_x + px * slot_size, slot_y + py * slot_size) for px, py in sp.points],
                            closed=sp.closed,
                        )
                        for sp in sh.attrs["subpaths"]
                    ]
                    d_str = PathGeometry.subpaths_to_svg_d(scaled)
                    if d_str:
                        lines.append(
                            f'      <path d="{d_str}" fill="{fill_val}" stroke="{stroke_val}" '
                            f'stroke-width="{stroke_vu:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
                        )
            if lines:
                return lines

        desc = self.descriptors.get(asset_id)
        shape_key = (desc.icon_shape if desc and desc.icon_shape else None) or asset_id
        return self._render_builtin_glyph(shape_key, slot_x, slot_y, slot_size, stroke_hex, tint_hex, stroke_vu)

    @staticmethod
    def _render_builtin_glyph(
        asset_id: str,
        x: float,
        y: float,
        s: float,
        stroke_hex: str,
        tint_hex: str,
        sw: float,
    ) -> list[str]:
        low = asset_id.lower()
        cx, cy = x + 0.5 * s, y + 0.5 * s
        if low in ("circle", "builtin_circle"):
            return [
                f'      <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{0.40 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        if low in ("square", "rect", "box", "builtin_square"):
            return [
                f'      <rect x="{x + 0.10 * s:.2f}" y="{y + 0.10 * s:.2f}" width="{0.80 * s:.2f}" height="{0.80 * s:.2f}" rx="{0.10 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        if low in ("triangle", "tri", "builtin_triangle"):
            return [
                f'      <polygon points="{cx:.2f},{y + 0.10 * s:.2f} {x + 0.90 * s:.2f},{y + 0.88 * s:.2f} {x + 0.10 * s:.2f},{y + 0.88 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        if low in ("diamond", "rhomb", "builtin_diamond"):
            return [
                f'      <polygon points="{cx:.2f},{y + 0.08 * s:.2f} {x + 0.92 * s:.2f},{cy:.2f} {cx:.2f},{y + 0.92 * s:.2f} {x + 0.08 * s:.2f},{cy:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        if low in ("pill", "builtin_pill"):
            return [
                f'      <rect x="{x + 0.06 * s:.2f}" y="{y + 0.22 * s:.2f}" width="{0.88 * s:.2f}" height="{0.56 * s:.2f}" rx="{0.28 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        if "source" in low or "laser" in low:
            return [
                f'      <rect x="{x + 0.08 * s:.2f}" y="{y + 0.28 * s:.2f}" width="{0.52 * s:.2f}" height="{0.44 * s:.2f}" rx="{0.08 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
                f'      <line x1="{x + 0.60 * s:.2f}" y1="{cy:.2f}" x2="{x + 0.90 * s:.2f}" y2="{cy:.2f}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
                f'      <polygon points="{x + 0.78 * s:.2f},{y + 0.36 * s:.2f} {x + 0.94 * s:.2f},{cy:.2f} {x + 0.78 * s:.2f},{y + 0.64 * s:.2f}" fill="{stroke_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        if "dispers" in low or "mono" in low:
            return [
                f'      <polygon points="{cx:.2f},{y + 0.14 * s:.2f} {x + 0.88 * s:.2f},{y + 0.84 * s:.2f} {x + 0.12 * s:.2f},{y + 0.84 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
                f'      <line x1="{x + 0.34 * s:.2f}" y1="{y + 0.64 * s:.2f}" x2="{x + 0.66 * s:.2f}" y2="{y + 0.64 * s:.2f}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        if "detect" in low or "sensor" in low:
            return [
                f'      <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{0.36 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
                f'      <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{0.14 * s:.2f}" fill="{stroke_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        if "specimen" in low or "grid" in low:
            return [
                f'      <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{0.38 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
                f'      <line x1="{x + 0.22 * s:.2f}" y1="{cy:.2f}" x2="{x + 0.78 * s:.2f}" y2="{cy:.2f}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
                f'      <line x1="{cx:.2f}" y1="{y + 0.22 * s:.2f}" x2="{cx:.2f}" y2="{y + 0.78 * s:.2f}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        if "qc" in low or "analysis" in low:
            return [
                f'      <rect x="{x + 0.12 * s:.2f}" y="{y + 0.12 * s:.2f}" width="{0.76 * s:.2f}" height="{0.76 * s:.2f}" rx="{0.14 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
                f'      <polyline points="{x + 0.28 * s:.2f},{y + 0.52 * s:.2f} {x + 0.44 * s:.2f},{y + 0.68 * s:.2f} {x + 0.74 * s:.2f},{y + 0.34 * s:.2f}" fill="none" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
            ]
        return [
            f'      <polygon points="{cx:.2f},{y + 0.10 * s:.2f} {x + 0.86 * s:.2f},{y + 0.32 * s:.2f} {x + 0.86 * s:.2f},{y + 0.68 * s:.2f} {cx:.2f},{y + 0.90 * s:.2f} {x + 0.14 * s:.2f},{y + 0.68 * s:.2f} {x + 0.14 * s:.2f},{y + 0.32 * s:.2f}" fill="{tint_hex}" stroke="{stroke_hex}" stroke-width="{sw:.2f}"/>',
        ]


def estimate_text_width(text: str, font_size_vu: float, bold: bool = False) -> float:
    """Conservative width estimate in viewBox units for sans-serif glyphs."""
    if not text:
        return 0.0
    total_em = 0.0
    for ch in text:
        if ch in " iIl1|!.,:;`'":
            total_em += 0.36
        elif ch in "MW@#%&":
            total_em += 0.92
        elif ch in "()[]{}/\\-":
            total_em += 0.42
        elif ch.isupper():
            total_em += 0.72
        elif ord(ch) > 127:
            total_em += 1.02
        else:
            total_em += 0.58
    scale = 1.09 if bold else 1.05
    return total_em * font_size_vu * scale


def tokenize_preserving_units(text: str) -> list[str]:
    """Splits label text into tokens keeping numeric values attached to physical units."""
    glued = UNIT_GLUE_PATTERN.sub("\\1\u00A0\\2", text.strip())
    raw_tokens = [tok.replace("\u00A0", " ") for tok in re.split(r"[ \t\r\n]+", glued) if tok]
    return raw_tokens


def _split_long_token(token: str, max_width_vu: float, font_size_vu: float, bold: bool = False) -> list[str]:
    """Splits a single unbreakable token without dropping characters only if wider than max_width_vu."""
    if estimate_text_width(token, font_size_vu, bold=bold) <= max_width_vu or len(token) <= 2:
        return [token]
    # Try splitting at internal punctuation first (_, -, /)
    sub_parts = re.split(r"(?<=[_\-/])", token)
    if len(sub_parts) > 1:
        merged: list[str] = []
        cur = ""
        for sp in sub_parts:
            if not sp:
                continue
            if not cur:
                cur = sp
            elif estimate_text_width(cur + sp, font_size_vu, bold=bold) <= max_width_vu:
                cur += sp
            else:
                merged.append(cur)
                cur = sp
        if cur:
            merged.append(cur)
        if all(estimate_text_width(p, font_size_vu, bold=bold) <= max_width_vu for p in merged):
            return merged

    chunks: list[str] = []
    cur = ""
    for ch in token:
        if cur and estimate_text_width(cur + ch, font_size_vu, bold=bold) > max_width_vu:
            chunks.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        chunks.append(cur)
    return chunks or [token]


def wrap_label_lines(
    text: str,
    max_width_vu: float,
    font_size_vu: float,
    bold: bool = False,
    split_long_tokens: bool = False,
) -> list[str]:
    """Wraps text cleanly into lines without losing a single character."""
    raw_tokens = tokenize_preserving_units(text)
    if not raw_tokens:
        return [""]
    tokens: list[str] = []
    for tok in raw_tokens:
        if split_long_tokens and estimate_text_width(tok, font_size_vu, bold=bold) > max_width_vu:
            tokens.extend(_split_long_token(tok, max_width_vu, font_size_vu, bold=bold))
        else:
            tokens.append(tok)
    lines: list[str] = []
    current = tokens[0]
    for tok in tokens[1:]:
        trial = f"{current} {tok}"
        if estimate_text_width(trial, font_size_vu, bold=bold) <= max_width_vu:
            current = trial
        else:
            lines.append(current)
            current = tok
    lines.append(current)
    return lines


@dataclass
class BoxRect:
    x: float
    y: float
    w: float
    h: float

    @property
    def x2(self) -> float:
        return self.x + self.w

    @property
    def y2(self) -> float:
        return self.y + self.h

    @property
    def cx(self) -> float:
        return self.x + 0.5 * self.w

    @property
    def cy(self) -> float:
        return self.y + 0.5 * self.h

    def intersection_area(self, other: BoxRect) -> float:
        ix = max(0.0, min(self.x2, other.x2) - max(self.x, other.x))
        iy = max(0.0, min(self.y2, other.y2) - max(self.y, other.y))
        return ix * iy

    def boundary_anchor_with_side(self, target_x: float, target_y: float) -> tuple[tuple[float, float], str]:
        """Returns ((x, y), side) for exact ray-rectangle intersection on left/right/top/bottom."""
        dx = target_x - self.cx
        dy = target_y - self.cy
        if abs(dx) < 1e-6 and abs(dy) < 1e-6:
            return (self.x2, self.cy), "right"
        hw, hh = max(1e-6, 0.5 * self.w), max(1e-6, 0.5 * self.h)
        if abs(dx) * hh >= abs(dy) * hw:
            side = "right" if dx > 0 else "left"
        else:
            side = "bottom" if dy > 0 else "top"
        tx = hw / abs(dx) if abs(dx) > 1e-9 else float("inf")
        ty = hh / abs(dy) if abs(dy) > 1e-9 else float("inf")
        t = min(tx, ty)
        return (self.cx + dx * t, self.cy + dy * t), side

    def boundary_anchor(self, target_x: float, target_y: float) -> tuple[float, float]:
        """Returns exact ray-rectangle boundary intersection on left/right/top/bottom side."""
        pt, _ = self.boundary_anchor_with_side(target_x, target_y)
        return pt

    def point_distance(self, px: float, py: float) -> float:
        dx = max(self.x - px, 0.0, px - self.x2)
        dy = max(self.y - py, 0.0, py - self.y2)
        return math.hypot(dx, dy)


@dataclass
class NodeElement:
    node_id: str
    rect: BoxRect
    original_label: str
    normalized_label: str = ""
    detail: str = ""
    role: str = ""
    explicit_asset: str = ""
    matched_asset_id: str = ""
    match_reason: str = ""
    stroke_hex: str = "#0072B2"
    fill_hex: str = "#EBF4FA"
    text_ink: str = "#000000"
    icon_box: BoxRect | None = None
    lines: list[str] = field(default_factory=list)
    font_size_vu: float = 9.0
    text_x: float = 0.0
    text_first_y: float = 0.0
    line_height_vu: float = 11.0
    detail_lines: list[str] = field(default_factory=list)
    detail_fs_vu: float = 7.5
    detail_first_y: float = 0.0
    detail_lh_vu: float = 9.2


@dataclass
class ConnectorElement:
    src_idx: int
    dst_idx: int
    p1: tuple[float, float]
    p2: tuple[float, float]
    label: str = ""
    label_pos: tuple[float, float] | None = None
    waypoints: list[tuple[float, float]] = field(default_factory=list)
    start_side: str = "right"
    end_side: str = "left"
    start_gap: float = 0.0
    end_gap: float = 0.0


@dataclass
class FreeAnnotation:
    x: float
    y: float
    text: str
    lines: list[str] = field(default_factory=list)


@dataclass
class ExtraVectorShape:
    kind: str  # path | polyline | polygon | circle | ellipse | line
    points: list[tuple[float, float]] = field(default_factory=list)
    subpaths: list[FlattenedSubpath] = field(default_factory=list)
    cx: float = 0.0
    cy: float = 0.0
    rx: float = 0.0
    ry: float = 0.0
    stroke_hex: str = "#0072B2"
    fill_hex: str = "none"
    stroke_pt: float = 0.8
    has_arrow: bool = False


@dataclass
class HarmonizedPanel:
    stem: str
    panel_letter: str
    title: str
    is_added: bool
    svg_path: Path
    phys_w_mm: float
    phys_h_mm: float
    vb_w: float
    vb_h: float
    vu_per_pt: float
    input_node_count: int
    output_node_count: int
    orientation: str
    reading_direction: str
    style_id: str
    node_asset_bindings: list[dict[str, Any]]
    term_mappings: list[dict[str, str]]
    max_arc_error_pt: float
    action: str = "provided"
    node_labels: list[str] = field(default_factory=list)
    edge_count: int = 0
    four_way_edge_lock_ok: bool = True


class SeriesHarmonizer:
    """Harmonizes all input panels and synthesizes requested added panels."""

    def __init__(self, bundle: CaseBundle) -> None:
        self.bundle = bundle
        self.style: StyleTokenSet = bundle.style
        self.vault = IconVault(bundle.assets, role_icon_hints=bundle.style.role_icon_hints)
        self.normalizer = TerminologyNormalizer(bundle.terms)
        self.role_color_cache: dict[str, str] = dict(bundle.style.role_colors)

    def _color_for_role(self, role: str, fallback_idx: int) -> str:
        key = role.strip()
        if key in self.role_color_cache:
            return self.role_color_cache[key]
        for k, v in self.role_color_cache.items():
            if k.lower() == key.lower():
                return v
        pal = self.style.palette
        slot = len(self.role_color_cache) if key else fallback_idx
        chosen = pal[slot % len(pal)]
        if key:
            self.role_color_cache[key] = chosen
        return chosen

    def harmonize_all(self) -> list[HarmonizedPanel]:
        results: list[HarmonizedPanel] = []
        self.bundle.out_dir.mkdir(parents=True, exist_ok=True)
        for panel in self.bundle.panels:
            if panel.svg_path is not None and panel.svg_path.is_file():
                hp = self._harmonize_existing_svg(panel)
            elif panel.directive is not None:
                hp = self._synthesize_added_panel(panel)
            else:
                continue
            results.append(hp)
        return results

    def _harmonize_existing_svg(self, panel: PanelInput) -> HarmonizedPanel:
        assert panel.svg_path is not None
        root = ET.fromstring(panel.svg_path.read_text(encoding="utf-8-sig"))
        vb_x, vb_y, vb_w, vb_h = self._extract_viewbox(root)

        title_text, nodes, raw_connectors, extra_shapes, free_notes, max_arc_vu = self._extract_panel_scene(
            root, vb_x, vb_y, vb_w, vb_h
        )
        input_node_count = len(nodes)
        if not title_text:
            title_text = panel.stem.replace("_", " ").title()

        return self._layout_and_emit(
            panel=panel,
            title_text=title_text,
            nodes=nodes,
            raw_connectors=raw_connectors,
            extra_shapes=extra_shapes,
            free_annotations=free_notes,
            orig_vb=(vb_x, vb_y, vb_w, vb_h),
            input_node_count=input_node_count,
            max_arc_vu=max(max_arc_vu, self.vault.max_arc_error_vu),
        )

    def _synthesize_added_panel(self, panel: PanelInput) -> HarmonizedPanel:
        directive = panel.directive
        assert directive is not None
        n_nodes = max(1, len(directive.nodes))
        portrait = directive.orientation == "portrait"
        is_grid = directive.orientation == "grid"

        nodes: list[NodeElement] = []
        if portrait:
            box_w, box_h, gap_y = 260.0, 74.0, 44.0
            start_x, start_y = 60.0, 68.0
            for idx, spec in enumerate(directive.nodes):
                y = start_y + idx * (box_h + gap_y)
                nodes.append(
                    NodeElement(
                        node_id=str(spec.get("id") or f"{panel.stem}-node-{idx + 1}"),
                        rect=BoxRect(start_x, y, box_w, box_h),
                        original_label=str(spec.get("label") or f"Stage {idx + 1}"),
                        detail=str(spec.get("detail") or ""),
                        role=str(spec.get("role") or ""),
                        explicit_asset=str(spec.get("asset") or ""),
                    )
                )
            vb_w = 380.0
            vb_h = max(460.0, start_y + n_nodes * box_h + (n_nodes - 1) * gap_y + 44.0)
        elif is_grid:
            cols = min(3, max(2, int(math.ceil(math.sqrt(n_nodes)))))
            rows = max(1, int(math.ceil(n_nodes / cols)))
            box_w, box_h, gap_x, gap_y = 205.0, 76.0, 44.0, 46.0
            start_x, start_y = 32.0, 78.0
            for idx, spec in enumerate(directive.nodes):
                r_i, c_i = divmod(idx, cols)
                x = start_x + c_i * (box_w + gap_x)
                y = start_y + r_i * (box_h + gap_y)
                nodes.append(
                    NodeElement(
                        node_id=str(spec.get("id") or f"{panel.stem}-node-{idx + 1}"),
                        rect=BoxRect(x, y, box_w, box_h),
                        original_label=str(spec.get("label") or f"Stage {idx + 1}"),
                        detail=str(spec.get("detail") or ""),
                        role=str(spec.get("role") or ""),
                        explicit_asset=str(spec.get("asset") or ""),
                    )
                )
            vb_w = max(720.0, start_x * 2 + cols * box_w + (cols - 1) * gap_x)
            vb_h = max(260.0, start_y + rows * box_h + (rows - 1) * gap_y + 42.0)
        else:
            box_w = min(215.0, max(165.0, (700.0 - 44.0 * max(0, n_nodes - 1)) / n_nodes))
            box_h = 76.0
            gap_x = 46.0
            start_x, start_y = 32.0, 92.0
            for idx, spec in enumerate(directive.nodes):
                x = start_x + idx * (box_w + gap_x)
                nodes.append(
                    NodeElement(
                        node_id=str(spec.get("id") or f"{panel.stem}-node-{idx + 1}"),
                        rect=BoxRect(x, start_y, box_w, box_h),
                        original_label=str(spec.get("label") or f"Stage {idx + 1}"),
                        detail=str(spec.get("detail") or ""),
                        role=str(spec.get("role") or ""),
                        explicit_asset=str(spec.get("asset") or ""),
                    )
                )
            vb_w = max(720.0, start_x * 2 + n_nodes * box_w + max(0, n_nodes - 1) * gap_x)
            vb_h = 260.0

        id_to_idx = {nd.node_id: i for i, nd in enumerate(nodes)}
        raw_connectors: list[ConnectorElement] = []
        if directive.edges:
            for e in directive.edges:
                si = id_to_idx.get(str(e.get("source", "")))
                ti = id_to_idx.get(str(e.get("target", "")))
                if si is not None and ti is not None and si != ti:
                    raw_connectors.append(
                        ConnectorElement(
                            src_idx=si,
                            dst_idx=ti,
                            p1=(nodes[si].rect.cx, nodes[si].rect.cy),
                            p2=(nodes[ti].rect.cx, nodes[ti].rect.cy),
                            label=str(e.get("label") or ""),
                        )
                    )
        else:
            for i in range(len(nodes) - 1):
                raw_connectors.append(
                    ConnectorElement(
                        src_idx=i,
                        dst_idx=i + 1,
                        p1=(nodes[i].rect.cx, nodes[i].rect.cy),
                        p2=(nodes[i + 1].rect.cx, nodes[i + 1].rect.cy),
                        label="",
                    )
                )

        return self._layout_and_emit(
            panel=panel,
            title_text=directive.title,
            nodes=nodes,
            raw_connectors=raw_connectors,
            extra_shapes=[],
            free_annotations=[],
            orig_vb=(0.0, 0.0, vb_w, vb_h),
            input_node_count=len(nodes),
            max_arc_vu=self.vault.max_arc_error_vu,
        )

    @staticmethod
    def _extract_viewbox(root: ET.Element) -> tuple[float, float, float, float]:
        vb = root.attrib.get("viewBox") or root.attrib.get("viewbox")
        if vb:
            nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", vb)]
            if len(nums) >= 4 and nums[2] > 0 and nums[3] > 0:
                return nums[0], nums[1], nums[2], nums[3]
        w = max(120.0, _num(root.attrib.get("width"), 720.0))
        h = max(120.0, _num(root.attrib.get("height"), 260.0))
        return 0.0, 0.0, w, h

    def _extract_panel_scene(
        self,
        root: ET.Element,
        vb_x: float,
        vb_y: float,
        vb_w: float,
        vb_h: float,
    ) -> tuple[str, list[NodeElement], list[ConnectorElement], list[ExtraVectorShape], list[FreeAnnotation], float]:
        title_candidates: list[tuple[float, float, str]] = []
        nodes: list[NodeElement] = []
        raw_lines: list[tuple[tuple[float, float], tuple[float, float]]] = []
        raw_path_conns: list[tuple[list[tuple[float, float]], str, str, bool]] = []
        loose_texts: list[tuple[float, float, str]] = []
        loose_rects: list[tuple[str, BoxRect, ET.Element]] = []
        extra_shapes: list[ExtraVectorShape] = []
        max_arc_vu = 0.0

        def _is_canvas_bg(r: BoxRect) -> bool:
            return r.w >= 0.85 * vb_w and r.h >= 0.85 * vb_h

        for idx, child in enumerate(list(root)):
            tag = _strip_ns(child.tag).lower()
            mat = Affine2D.parse(child.attrib.get("transform"))

            if tag == "g":
                g_rect: BoxRect | None = None
                g_texts: list[str] = []
                g_has_circle = False
                for sub in child.iter():
                    st = _strip_ns(sub.tag).lower()
                    smat = mat.multiply(Affine2D.parse(sub.attrib.get("transform"))) if sub is not child else mat
                    if st == "rect" and g_rect is None:
                        rx0, ry0 = _num(sub.attrib.get("x")), _num(sub.attrib.get("y"))
                        rw, rh = _num(sub.attrib.get("width")), _num(sub.attrib.get("height"))
                        p0 = smat.apply(rx0, ry0)
                        p1 = smat.apply(rx0 + rw, ry0 + rh)
                        cand = BoxRect(min(p0[0], p1[0]), min(p0[1], p1[1]), abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))
                        if cand.w >= 20.0 and cand.h >= 16.0 and not _is_canvas_bg(cand):
                            g_rect = cand
                    elif st in ("circle", "ellipse") and g_rect is None:
                        cx0, cy0 = _num(sub.attrib.get("cx")), _num(sub.attrib.get("cy"))
                        rrx = _num(sub.attrib.get("rx") or sub.attrib.get("r"))
                        rry = _num(sub.attrib.get("ry") or sub.attrib.get("r"))
                        if rrx >= 15.0 and rry >= 15.0:
                            c = smat.apply(cx0, cy0)
                            g_rect = BoxRect(c[0] - rrx, c[1] - rry, 2 * rrx, 2 * rry)
                            g_has_circle = True
                    elif st == "text":
                        txt = " ".join("".join(sub.itertext()).split())
                        if txt:
                            g_texts.append(txt)

                if g_rect is not None and g_texts:
                    nid = child.attrib.get("id") or f"node-{len(nodes) + 1}"
                    role = (
                        child.attrib.get("data-role")
                        or child.attrib.get("role")
                        or child.attrib.get("data-kind")
                        or ""
                    )
                    explicit_asset = (
                        child.attrib.get("data-asset")
                        or child.attrib.get("asset_id")
                        or child.attrib.get("asset")
                        or ""
                    )
                    nodes.append(
                        NodeElement(
                            node_id=nid,
                            rect=g_rect,
                            original_label=" ".join(g_texts),
                            role=role,
                            explicit_asset=explicit_asset,
                        )
                    )
                else:
                    # Collect any lines or paths inside non-node groups
                    for sub in child.iter():
                        st = _strip_ns(sub.tag).lower()
                        smat = mat.multiply(Affine2D.parse(sub.attrib.get("transform"))) if sub is not child else mat
                        if st == "line":
                            p1 = smat.apply(_num(sub.attrib.get("x1")), _num(sub.attrib.get("y1")))
                            p2 = smat.apply(_num(sub.attrib.get("x2")), _num(sub.attrib.get("y2")))
                            raw_lines.append((p1, p2))
                        elif st == "path":
                            subpaths, err = PathGeometry.flatten_path(sub.attrib.get("d", ""), smat)
                            max_arc_vu = max(max_arc_vu, err)
                            fill_raw = _get_attr(sub, "fill")
                            stroke_hex = ColorEngine.flatten_to_opaque_hex(_get_attr(sub, "stroke"), fallback="#0072B2")
                            has_mk = bool(_get_attr(sub, "marker-end"))
                            if (
                                len(subpaths) == 1
                                and not subpaths[0].closed
                                and len(subpaths[0].points) >= 2
                                and (not fill_raw or fill_raw.strip().lower() in ("none", "transparent"))
                            ):
                                raw_path_conns.append((subpaths[0].points, stroke_hex, "none", has_mk))
                            elif subpaths:
                                extra_shapes.append(
                                    ExtraVectorShape(
                                        kind="path",
                                        subpaths=subpaths,
                                        stroke_hex=stroke_hex,
                                        fill_hex="none",
                                        has_arrow=has_mk,
                                    )
                                )
                        elif st == "text" and not g_has_circle:
                            txt = " ".join("".join(sub.itertext()).split())
                            if txt:
                                pt = smat.apply(_num(sub.attrib.get("x")), _num(sub.attrib.get("y")))
                                loose_texts.append((pt[0], pt[1], txt))

            elif tag == "rect":
                rx0, ry0 = _num(child.attrib.get("x")), _num(child.attrib.get("y"))
                rw, rh = _num(child.attrib.get("width")), _num(child.attrib.get("height"))
                p0 = mat.apply(rx0, ry0)
                p1 = mat.apply(rx0 + rw, ry0 + rh)
                rbox = BoxRect(min(p0[0], p1[0]), min(p0[1], p1[1]), abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))
                if rbox.w >= 24.0 and rbox.h >= 18.0 and not _is_canvas_bg(rbox):
                    loose_rects.append((child.attrib.get("id") or f"rect-{idx + 1}", rbox, child))
            elif tag == "text":
                txt = " ".join("".join(child.itertext()).split())
                if txt:
                    tx, ty = mat.apply(_num(child.attrib.get("x")), _num(child.attrib.get("y")))
                    fs = _num(_get_attr(child, "font-size"), 12.0)
                    if ty <= vb_y + 0.25 * vb_h:
                        title_candidates.append((ty, -fs, txt))
                    else:
                        loose_texts.append((tx, ty, txt))
            elif tag == "line":
                p1 = mat.apply(_num(child.attrib.get("x1")), _num(child.attrib.get("y1")))
                p2 = mat.apply(_num(child.attrib.get("x2")), _num(child.attrib.get("y2")))
                raw_lines.append((p1, p2))
            elif tag == "polyline":
                nums = [float(v) for v in re.findall(r"[-+]?\d*\.?\d+", child.attrib.get("points", ""))]
                pts = [mat.apply(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
                if len(pts) >= 2:
                    if len(pts) == 2:
                        raw_lines.append((pts[0], pts[1]))
                    else:
                        raw_path_conns.append(
                            (
                                pts,
                                ColorEngine.flatten_to_opaque_hex(_get_attr(child, "stroke"), fallback="#0072B2"),
                                "none",
                                bool(_get_attr(child, "marker-end")),
                            )
                        )
            elif tag == "circle":
                cx0, cy0 = _num(child.attrib.get("cx")), _num(child.attrib.get("cy"))
                rr = _num(child.attrib.get("r"))
                if rr >= 2.0:
                    c = mat.apply(cx0, cy0)
                    stroke_hex = ColorEngine.flatten_to_opaque_hex(_get_attr(child, "stroke"), fallback="#0072B2")
                    fill_raw = _get_attr(child, "fill")
                    fill_hex = (
                        ColorEngine.make_tint(ColorEngine.flatten_to_opaque_hex(fill_raw, fallback=stroke_hex))
                        if fill_raw and fill_raw.strip().lower() not in ("none", "transparent")
                        else "none"
                    )
                    extra_shapes.append(
                        ExtraVectorShape(
                            kind="circle",
                            cx=c[0],
                            cy=c[1],
                            rx=rr * math.hypot(mat.a, mat.b),
                            ry=rr * math.hypot(mat.c, mat.d),
                            stroke_hex=stroke_hex,
                            fill_hex=fill_hex,
                        )
                    )
            elif tag == "ellipse":
                cx0, cy0 = _num(child.attrib.get("cx")), _num(child.attrib.get("cy"))
                rrx, rry = _num(child.attrib.get("rx")), _num(child.attrib.get("ry"))
                if rrx >= 2.0 and rry >= 2.0:
                    c = mat.apply(cx0, cy0)
                    stroke_hex = ColorEngine.flatten_to_opaque_hex(_get_attr(child, "stroke"), fallback="#0072B2")
                    fill_raw = _get_attr(child, "fill")
                    fill_hex = (
                        ColorEngine.make_tint(ColorEngine.flatten_to_opaque_hex(fill_raw, fallback=stroke_hex))
                        if fill_raw and fill_raw.strip().lower() not in ("none", "transparent")
                        else "none"
                    )
                    extra_shapes.append(
                        ExtraVectorShape(
                            kind="ellipse",
                            cx=c[0],
                            cy=c[1],
                            rx=rrx * math.hypot(mat.a, mat.b),
                            ry=rry * math.hypot(mat.c, mat.d),
                            stroke_hex=stroke_hex,
                            fill_hex=fill_hex,
                        )
                    )
            elif tag == "polygon":
                nums = [float(v) for v in re.findall(r"[-+]?\d*\.?\d+", child.attrib.get("points", ""))]
                pts = [mat.apply(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
                if len(pts) >= 3:
                    stroke_hex = ColorEngine.flatten_to_opaque_hex(_get_attr(child, "stroke"), fallback="#0072B2")
                    fill_raw = _get_attr(child, "fill")
                    fill_hex = (
                        ColorEngine.make_tint(ColorEngine.flatten_to_opaque_hex(fill_raw, fallback=stroke_hex))
                        if fill_raw and fill_raw.strip().lower() not in ("none", "transparent")
                        else "none"
                    )
                    extra_shapes.append(
                        ExtraVectorShape(kind="polygon", points=pts, stroke_hex=stroke_hex, fill_hex=fill_hex)
                    )
            elif tag == "path":
                d = child.attrib.get("d", "")
                subpaths, err = PathGeometry.flatten_path(d, mat)
                max_arc_vu = max(max_arc_vu, err)
                fill_raw = _get_attr(child, "fill")
                stroke_hex = ColorEngine.flatten_to_opaque_hex(_get_attr(child, "stroke"), fallback="#0072B2")
                has_mk = bool(_get_attr(child, "marker-end"))
                if len(subpaths) == 1 and not subpaths[0].closed and len(subpaths[0].points) == 2:
                    raw_lines.append((subpaths[0].points[0], subpaths[0].points[1]))
                elif (
                    len(subpaths) == 1
                    and not subpaths[0].closed
                    and len(subpaths[0].points) >= 2
                    and (not fill_raw or fill_raw.strip().lower() in ("none", "transparent"))
                ):
                    raw_path_conns.append((subpaths[0].points, stroke_hex, "none", has_mk))
                elif subpaths:
                    extra_shapes.append(
                        ExtraVectorShape(
                            kind="path",
                            subpaths=subpaths,
                            stroke_hex=stroke_hex,
                            fill_hex=(
                                ColorEngine.make_tint(ColorEngine.flatten_to_opaque_hex(fill_raw, fallback="#0072B2"))
                                if fill_raw and fill_raw.lower() != "none"
                                else "none"
                            ),
                            has_arrow=has_mk,
                        )
                    )

        # Pair any loose rectangles with nearby loose text elements
        consumed_loose_text: set[int] = set()
        for rid, rbox, rel in loose_rects:
            inside_labels: list[str] = []
            for ti, (tx, ty, txt) in enumerate(loose_texts):
                if rbox.x - 6 <= tx <= rbox.x2 + 6 and rbox.y - 6 <= ty <= rbox.y2 + 12:
                    inside_labels.append(txt)
                    consumed_loose_text.add(ti)
            if inside_labels:
                nodes.append(
                    NodeElement(
                        node_id=rid,
                        rect=rbox,
                        original_label=" ".join(inside_labels),
                        role=rel.attrib.get("data-role") or rel.attrib.get("role") or "",
                        explicit_asset=rel.attrib.get("data-asset") or rel.attrib.get("asset_id") or "",
                    )
                )

        # Match raw line segments and directed inter-node paths to nearest source/target node rectangles
        connectors: list[ConnectorElement] = []
        used_pairs: set[tuple[int, int]] = set()
        if len(nodes) >= 2:
            for p1, p2 in raw_lines:
                si = self._nearest_node_idx(p1, nodes)
                di = self._nearest_node_idx(p2, nodes)
                if si is not None and di is not None and si != di and (si, di) not in used_pairs:
                    used_pairs.add((si, di))
                    mx, my = 0.5 * (p1[0] + p2[0]), 0.5 * (p1[1] + p2[1])
                    elbl = ""
                    for ti, (tx, ty, txt) in enumerate(loose_texts):
                        if ti in consumed_loose_text:
                            continue
                        if math.hypot(tx - mx, ty - my) <= 64.0:
                            elbl = txt
                            consumed_loose_text.add(ti)
                            break
                    connectors.append(ConnectorElement(src_idx=si, dst_idx=di, p1=p1, p2=p2, label=elbl))

        for pts, stroke_hex, fill_hex, has_mk in raw_path_conns:
            si = self._nearest_node_idx(pts[0], nodes) if len(nodes) >= 2 else None
            di = self._nearest_node_idx(pts[-1], nodes) if len(nodes) >= 2 else None
            if si is not None and di is not None and si != di and (si, di) not in used_pairs:
                used_pairs.add((si, di))
                mid = pts[len(pts) // 2]
                elbl = ""
                for ti, (tx, ty, txt) in enumerate(loose_texts):
                    if ti in consumed_loose_text:
                        continue
                    if math.hypot(tx - mid[0], ty - mid[1]) <= 64.0:
                        elbl = txt
                        consumed_loose_text.add(ti)
                        break
                connectors.append(
                    ConnectorElement(
                        src_idx=si,
                        dst_idx=di,
                        p1=pts[0],
                        p2=pts[-1],
                        label=elbl,
                        waypoints=list(pts[1:-1]),
                    )
                )
            else:
                extra_shapes.append(
                    ExtraVectorShape(
                        kind="path",
                        subpaths=[FlattenedSubpath(points=pts, closed=False)],
                        stroke_hex=stroke_hex,
                        fill_hex=fill_hex,
                        has_arrow=has_mk,
                    )
                )

        title = ""
        if title_candidates:
            title_candidates.sort(key=lambda item: (item[0], item[1]))
            title = title_candidates[0][2]

        # Preserve remaining unconsumed free annotations (footnotes, legend notes, scale callouts)
        free_notes: list[FreeAnnotation] = []
        for ti, (tx, ty, txt) in enumerate(loose_texts):
            if ti in consumed_loose_text or not txt.strip():
                continue
            free_notes.append(FreeAnnotation(x=tx, y=ty, text=txt.strip()))

        return title, nodes, connectors, extra_shapes, free_notes, max_arc_vu

    @staticmethod
    def _nearest_node_idx(pt: tuple[float, float], nodes: list[NodeElement]) -> int | None:
        best_i: int | None = None
        best_dist = float("inf")
        px, py = pt
        for idx, nd in enumerate(nodes):
            dx = max(nd.rect.x - px, 0.0, px - nd.rect.x2)
            dy = max(nd.rect.y - py, 0.0, py - nd.rect.y2)
            dist = math.hypot(dx, dy)
            if dist < best_dist:
                best_dist = dist
                best_i = idx
        return best_i if best_dist <= 90.0 else None

    def _layout_and_emit(
        self,
        panel: PanelInput,
        title_text: str,
        nodes: list[NodeElement],
        raw_connectors: list[ConnectorElement],
        extra_shapes: list[ExtraVectorShape],
        free_annotations: list[FreeAnnotation],
        orig_vb: tuple[float, float, float, float],
        input_node_count: int,
        max_arc_vu: float,
    ) -> HarmonizedPanel:
        ox, oy, ow, oh = orig_vb
        orientation = "portrait" if oh > ow * 1.05 else "landscape"
        phys_w_mm = 89.0 if orientation == "portrait" else self.style.default_width_mm

        # Normalize title terminology too
        title_norm, title_maps = self.normalizer.apply(title_text, panel.stem, "panel-title")
        all_term_maps: list[dict[str, str]] = list(title_maps)

        # Normalize free annotations terminology too
        for fa_idx, fa in enumerate(free_annotations):
            fa_norm, fa_maps = self.normalizer.apply(fa.text, panel.stem, f"annotation-{fa_idx + 1}")
            fa.text = fa_norm
            all_term_maps.extend(fa_maps)

        # Match icons & normalize node labels (and optional detail subtitles)
        node_bindings: list[dict[str, Any]] = []
        for idx, nd in enumerate(nodes):
            norm_lbl, maps = self.normalizer.apply(nd.original_label, panel.stem, nd.node_id)
            nd.normalized_label = norm_lbl
            all_term_maps.extend(maps)
            if nd.detail:
                det_norm, det_maps = self.normalizer.apply(nd.detail, panel.stem, f"{nd.node_id}-detail")
                nd.detail = det_norm
                all_term_maps.extend(det_maps)

            aid, resolved_role, reason = self.vault.match_node(
                nd.explicit_asset, nd.role, nd.original_label, nd.node_id, normalized_label=nd.normalized_label
            )
            nd.matched_asset_id = aid
            nd.role = resolved_role
            nd.match_reason = reason
            nd.stroke_hex = self._color_for_role(resolved_role, idx)
            nd.fill_hex = ColorEngine.make_tint(nd.stroke_hex, white_fraction=0.89)
            nd.text_ink = ColorEngine.select_compliant_ink(nd.fill_hex, prefer_blue=False)
            node_bindings.append(
                {
                    "node_id": nd.node_id,
                    "original_label": nd.original_label,
                    "label": nd.normalized_label,
                    "role": nd.role,
                    "asset_id": nd.matched_asset_id,
                    "mode": "source_svg" if nd.matched_asset_id in self.vault.loaded else "builtin_shape",
                    "match_reason": nd.match_reason,
                    "stroke": nd.stroke_hex,
                    "fill": nd.fill_hex,
                }
            )

        # Detect reading direction from node centers
        reading_direction = "horizontal_ltr"
        if len(nodes) >= 2:
            xs = [nd.rect.cx for nd in nodes]
            ys = [nd.rect.cy for nd in nodes]
            span_x = max(xs) - min(xs)
            span_y = max(ys) - min(ys)
            if span_y > span_x * 1.1:
                reading_direction = "vertical_ttb" if ys[-1] >= ys[0] else "vertical_btt"
            else:
                reading_direction = "horizontal_ltr" if xs[-1] >= xs[0] else "horizontal_rtl"

        # Compute content bounds and establish generous safe margins (prevents PNG edge clipping!)
        min_x, min_y = ox, oy
        max_x, max_y = ox + ow, oy + oh
        if nodes:
            min_x = min(nd.rect.x for nd in nodes)
            min_y = min(nd.rect.y for nd in nodes)
            max_x = max(nd.rect.x2 for nd in nodes)
            max_y = max(nd.rect.y2 for nd in nodes)
        for ex in extra_shapes:
            if ex.kind in ("circle", "ellipse"):
                min_x, min_y = min(min_x, ex.cx - ex.rx), min(min_y, ex.cy - ex.ry)
                max_x, max_y = max(max_x, ex.cx + ex.rx), max(max_y, ex.cy + ex.ry)
            for p in ex.points:
                min_x, min_y = min(min_x, p[0]), min(min_y, p[1])
                max_x, max_y = max(max_x, p[0]), max(max_y, p[1])
            for sp in ex.subpaths:
                for p in sp.points:
                    min_x, min_y = min(min_x, p[0]), min(min_y, p[1])
                    max_x, max_y = max(max_x, p[0]), max(max_y, p[1])

        content_w = max(240.0, max_x - min_x)
        content_h = max(76.0, max_y - min_y)
        margin_x = max(28.0, 0.045 * content_w)
        header_band = max(48.0, 0.14 * max(content_h, 180.0))
        margin_bot = max(24.0, 0.12 * max(content_h, 160.0))

        vb_w = max(ow, content_w + 2.0 * margin_x)
        vb_h = content_h + header_band + margin_bot

        # Center content horizontally when original canvas was slightly wider than nodes
        extra_x = max(0.0, vb_w - (content_w + 2.0 * margin_x))
        shift_x = margin_x + 0.5 * extra_x - min_x
        shift_y = header_band - min_y

        # Enforce Nature physical height bounds (<= 170.0 mm, >= 42.0 mm)
        phys_h_mm = phys_w_mm * (vb_h / vb_w)
        if phys_h_mm > 170.0:
            vb_w = vb_h * (phys_w_mm / 168.0)
            extra_pad_x = 0.5 * (vb_w - (content_w + 2.0 * margin_x))
            shift_x = margin_x + max(0.0, extra_pad_x) - min_x
            phys_h_mm = phys_w_mm * (vb_h / vb_w)
        elif phys_h_mm < 42.0:
            target_vh = vb_w * (44.0 / phys_w_mm)
            extra_pad_y = 0.5 * (target_vh - vb_h)
            shift_y += max(0.0, extra_pad_y)
            vb_h = target_vh
            phys_h_mm = phys_w_mm * (vb_h / vb_w)

        # Record initial node positions before translation/separation so waypoints follow node shifts smoothly
        orig_node_centers: list[tuple[float, float]] = [(nd.rect.cx, nd.rect.cy) for nd in nodes]

        # Apply canvas translation to nodes, extra shapes, and free annotations
        for nd in nodes:
            nd.rect = BoxRect(nd.rect.x + shift_x, nd.rect.y + shift_y, nd.rect.w, nd.rect.h)
        for ex in extra_shapes:
            if ex.kind in ("circle", "ellipse"):
                ex.cx += shift_x
                ex.cy += shift_y
            ex.points = [(px + shift_x, py + shift_y) for px, py in ex.points]
            ex.subpaths = [
                FlattenedSubpath([(px + shift_x, py + shift_y) for px, py in sp.points], closed=sp.closed)
                for sp in ex.subpaths
            ]
        for fa in free_annotations:
            fa.x += shift_x
            fa.y += shift_y

        # Cluster nodes into logical horizontal rows BEFORE any vertical box expansion
        row_groups = self._cluster_rows(nodes)
        max_cols = max((len(r) for r in row_groups), default=1)
        num_rows = max(1, len(row_groups))
        is_dense = len(nodes) >= 12 or max_cols >= 5 or num_rows >= 4
        min_gap_x = max(12.0, min(28.0, 160.0 / max(1, max_cols)))
        min_gap_y = max(14.0, min(28.0, 140.0 / max(1, num_rows)))

        phys_w_pt = phys_w_mm * PT_PER_MM
        vu_per_pt = vb_w / phys_w_pt

        # Converge typography, node interior fit, multi-row grid separation, and Nature canvas bounds
        for _iter in range(6):
            vu_per_pt = vb_w / phys_w_pt
            body_vu_default = self.style.body_pt * vu_per_pt
            min_body_vu = 5.0 * vu_per_pt

            for nd in nodes:
                self._fit_node_interior(nd, body_vu_default, min_body_vu, dense_mode=is_dense)

            self._separate_grid_rows(nodes, row_groups, min_gap_x, min_gap_y)

            if not nodes:
                break
            prev_w, prev_h = vb_w, vb_h
            need_w = max(nd.rect.x2 for nd in nodes) + margin_x
            need_h = max(nd.rect.y2 for nd in nodes) + margin_bot
            vb_w = max(vb_w, need_w)
            vb_h = max(vb_h, need_h)
            phys_h_mm = phys_w_mm * (vb_h / vb_w)
            if phys_h_mm > 170.0:
                vb_w = vb_h * (phys_w_mm / 168.0)
                phys_h_mm = phys_w_mm * (vb_h / vb_w)
            if abs(vb_w - prev_w) < 0.5 and abs(vb_h - prev_h) < 0.5:
                break

        # Final locked physical-to-viewBox metrics
        vu_per_pt = vb_w / phys_w_pt
        panel_tag_vu = self.style.panel_tag_pt * vu_per_pt  # 8.0 pt bold
        title_vu = self.style.title_pt * vu_per_pt  # in [5.0, 7.0] pt
        annot_vu = self.style.annotation_pt * vu_per_pt  # in [5.0, 7.0] pt
        min_stroke_vu = self.style.min_stroke_pt * vu_per_pt
        node_stroke_vu = max(min_stroke_vu, self.style.node_stroke_pt * vu_per_pt)
        conn_stroke_vu = max(min_stroke_vu, self.style.connector_stroke_pt * vu_per_pt)
        icon_stroke_vu = max(min_stroke_vu, 0.65 * vu_per_pt)

        # Header layout: panel tag letter (`a`, `b`, ...) at top-left, title right beside it
        tag_x = margin_x
        tag_y = max(18.0, 0.45 * header_band + 0.35 * panel_tag_vu)
        tag_w = estimate_text_width(panel.panel_letter, panel_tag_vu, bold=True)
        title_x = tag_x + tag_w + max(10.0, panel_tag_vu * 0.9)
        title_y = tag_y
        title_max_w = max(80.0, vb_w - margin_x - title_x)
        title_lines = wrap_label_lines(title_norm, title_max_w, title_vu, bold=True)
        title_ink = ColorEngine.select_compliant_ink(self.style.background_hex, prefer_blue=True)

        # Ensure header never collides vertically with top-most node (translate nodes in lockstep!)
        header_bottom = title_y + max(0, len(title_lines) - 1) * (title_vu * 1.25) + 0.35 * title_vu
        if nodes:
            top_node_y = min(nd.rect.y for nd in nodes)
            if top_node_y < header_bottom + 12.0:
                push_y = (header_bottom + 12.0) - top_node_y
                for nd in nodes:
                    self._translate_node(nd, 0.0, push_y)
                for ex in extra_shapes:
                    if ex.kind in ("circle", "ellipse"):
                        ex.cy += push_y
                    ex.points = [(px, py + push_y) for px, py in ex.points]
                    ex.subpaths = [
                        FlattenedSubpath([(px, py + push_y) for px, py in sp.points], closed=sp.closed)
                        for sp in ex.subpaths
                    ]
                for fa in free_annotations:
                    fa.y += push_y
                vb_h = max(vb_h, max(nd.rect.y2 for nd in nodes) + margin_bot)
                phys_h_mm = phys_w_mm * (vb_h / vb_w)
                if phys_h_mm > 170.0:
                    vb_w = vb_h * (phys_w_mm / 168.0)
                    phys_h_mm = phys_w_mm * (vb_h / vb_w)
                    vu_per_pt = vb_w / phys_w_pt
                    panel_tag_vu = self.style.panel_tag_pt * vu_per_pt
                    title_vu = self.style.title_pt * vu_per_pt
                    body_vu_default = self.style.body_pt * vu_per_pt
                    min_body_vu = 5.0 * vu_per_pt
                    annot_vu = self.style.annotation_pt * vu_per_pt
                    min_stroke_vu = self.style.min_stroke_pt * vu_per_pt
                    node_stroke_vu = max(min_stroke_vu, self.style.node_stroke_pt * vu_per_pt)
                    conn_stroke_vu = max(min_stroke_vu, self.style.connector_stroke_pt * vu_per_pt)
                    icon_stroke_vu = max(min_stroke_vu, 0.65 * vu_per_pt)
                    for nd in nodes:
                        self._fit_node_interior(nd, body_vu_default, min_body_vu, dense_mode=is_dense)
                    self._separate_grid_rows(nodes, row_groups, min_gap_x, min_gap_y)
                    vb_w = max(vb_w, max(nd.rect.x2 for nd in nodes) + margin_x)
                    vb_h = max(vb_h, max(nd.rect.y2 for nd in nodes) + margin_bot)
                    phys_h_mm = phys_w_mm * (vb_h / vb_w)

        # Anchor every connector cleanly onto final node rectangle boundaries (with 4-way side & gap measurement)
        anchored_connectors: list[ConnectorElement] = []
        for conn in raw_connectors:
            src = nodes[conn.src_idx].rect
            dst = nodes[conn.dst_idx].rect
            shifted_wps: list[tuple[float, float]] = []
            if conn.waypoints and conn.src_idx < len(orig_node_centers) and conn.dst_idx < len(orig_node_centers):
                oc1 = orig_node_centers[conn.src_idx]
                oc2 = orig_node_centers[conn.dst_idx]
                dx1, dy1 = src.cx - oc1[0], src.cy - oc1[1]
                dx2, dy2 = dst.cx - oc2[0], dst.cy - oc2[1]
                total_wp = len(conn.waypoints)
                for wi, (wx, wy) in enumerate(conn.waypoints):
                    t = (wi + 1) / (total_wp + 1)
                    shifted_wps.append((wx + (1.0 - t) * dx1 + t * dx2, wy + (1.0 - t) * dy1 + t * dy2))
            if shifted_wps:
                p1, s1 = src.boundary_anchor_with_side(shifted_wps[0][0], shifted_wps[0][1])
                p2, s2 = dst.boundary_anchor_with_side(shifted_wps[-1][0], shifted_wps[-1][1])
                mid_pt = shifted_wps[len(shifted_wps) // 2]
            else:
                p1, s1 = src.boundary_anchor_with_side(dst.cx, dst.cy)
                p2, s2 = dst.boundary_anchor_with_side(src.cx, src.cy)
                mid_pt = (0.5 * (p1[0] + p2[0]), 0.5 * (p1[1] + p2[1]))
            start_gap = round(src.point_distance(p1[0], p1[1]), 6)
            end_gap = round(dst.point_distance(p2[0], p2[1]), 6)
            elbl = ""
            if conn.label:
                elbl, emaps = self.normalizer.apply(conn.label, panel.stem, f"edge-{conn.src_idx}-{conn.dst_idx}")
                all_term_maps.extend(emaps)
            lbl_pos = (mid_pt[0], mid_pt[1] - max(7.0, annot_vu * 1.05)) if elbl else None
            anchored_connectors.append(
                ConnectorElement(
                    src_idx=conn.src_idx,
                    dst_idx=conn.dst_idx,
                    p1=p1,
                    p2=p2,
                    label=elbl,
                    label_pos=lbl_pos,
                    waypoints=shifted_wps,
                    start_side=s1,
                    end_side=s2,
                    start_gap=start_gap,
                    end_gap=end_gap,
                )
            )

        # Nudge connector labels if any overlap with nodes or other connector labels
        edge_label_boxes = self._resolve_edge_label_collisions(anchored_connectors, nodes, annot_vu, header_bottom)

        # Place preserved free annotations with strict collision avoidance against nodes, header & edge labels
        if free_annotations:
            max_fa_bottom = self._place_free_annotations(
                free_annotations, nodes, edge_label_boxes, annot_vu, margin_x, vb_w, header_bottom
            )
            if max_fa_bottom + margin_bot > vb_h:
                vb_h = max_fa_bottom + margin_bot
                phys_h_mm = phys_w_mm * (vb_h / vb_w)
                if phys_h_mm > 170.0:
                    vb_w = vb_h * (phys_w_mm / 168.0)
                    phys_h_mm = phys_w_mm * (vb_h / vb_w)
                    vu_per_pt = vb_w / phys_w_pt
                    panel_tag_vu = self.style.panel_tag_pt * vu_per_pt
                    title_vu = self.style.title_pt * vu_per_pt
                    annot_vu = self.style.annotation_pt * vu_per_pt
                    min_stroke_vu = self.style.min_stroke_pt * vu_per_pt
                    node_stroke_vu = max(min_stroke_vu, self.style.node_stroke_pt * vu_per_pt)
                    conn_stroke_vu = max(min_stroke_vu, self.style.connector_stroke_pt * vu_per_pt)
                    icon_stroke_vu = max(min_stroke_vu, 0.65 * vu_per_pt)

        # Serialize crisp M2-compliant SVG
        svg_text = self._serialize_svg(
            panel=panel,
            phys_w_mm=phys_w_mm,
            phys_h_mm=phys_h_mm,
            vb_w=vb_w,
            vb_h=vb_h,
            tag_x=tag_x,
            tag_y=tag_y,
            panel_tag_vu=panel_tag_vu,
            title_x=title_x,
            title_y=title_y,
            title_vu=title_vu,
            title_lines=title_lines,
            title_ink=title_ink,
            nodes=nodes,
            connectors=anchored_connectors,
            extra_shapes=extra_shapes,
            free_annotations=free_annotations,
            node_stroke_vu=node_stroke_vu,
            conn_stroke_vu=conn_stroke_vu,
            icon_stroke_vu=icon_stroke_vu,
            annot_vu=annot_vu,
        )

        out_svg = self.bundle.out_dir / f"{panel.stem}.svg"
        out_svg.write_text(svg_text, encoding="utf-8")

        four_way_ok = all(c.start_gap <= 0.02 and c.end_gap <= 0.02 for c in anchored_connectors)
        panel_action = panel.directive.action if panel.directive is not None else ("add" if panel.is_added else "provided")
        return HarmonizedPanel(
            stem=panel.stem,
            panel_letter=panel.panel_letter,
            title=title_norm,
            is_added=panel.is_added,
            svg_path=out_svg,
            phys_w_mm=round(phys_w_mm, 2),
            phys_h_mm=round(phys_h_mm, 2),
            vb_w=round(vb_w, 2),
            vb_h=round(vb_h, 2),
            vu_per_pt=vu_per_pt,
            input_node_count=input_node_count,
            output_node_count=len(nodes),
            orientation=orientation,
            reading_direction=reading_direction,
            style_id=self.style.style_id,
            node_asset_bindings=node_bindings,
            term_mappings=all_term_maps,
            max_arc_error_pt=round(max_arc_vu / max(1e-6, vu_per_pt), 5),
            action=panel_action,
            node_labels=[nd.normalized_label for nd in nodes],
            edge_count=len(anchored_connectors),
            four_way_edge_lock_ok=four_way_ok,
        )

    def _fit_node_interior(
        self,
        nd: NodeElement,
        target_vu: float,
        min_vu: float,
        dense_mode: bool = False,
    ) -> None:
        r = nd.rect
        if dense_mode:
            icon_pad = max(min_vu * 0.40, min(8.0, 0.04 * r.w))
            icon_size = max(min_vu * 1.35, min(min_vu * 2.2, r.h * 0.36, r.w * 0.16))
            gap_icon_text = max(min_vu * 0.40, min(7.0, 0.04 * r.w))
            right_pad = max(min_vu * 0.45, min(8.0, 0.04 * r.w))
            v_pad = max(min_vu * 0.55, min(9.0, 0.09 * r.h))
        else:
            icon_pad = max(6.0, min(11.0, 0.05 * r.w))
            icon_size = max(14.0, min(26.0, r.h * 0.44, r.w * 0.16))
            gap_icon_text = max(6.0, min(10.0, 0.04 * r.w))
            right_pad = max(7.0, min(12.0, 0.05 * r.w))
            v_pad = max(7.0, min(11.0, 0.12 * r.h))

        text_x = r.x + icon_pad + icon_size + gap_icon_text
        avail_w = max(min_vu * 3.5, (r.x2 - right_pad) - text_x)

        chosen_fs = target_vu
        chosen_lines = wrap_label_lines(nd.normalized_label, avail_w, chosen_fs, bold=True)
        line_h = chosen_fs * 1.26

        # Step font down gently within [min_vu, target_vu] if needed
        while chosen_fs > min_vu + 1e-4:
            max_lw = max(estimate_text_width(ln, chosen_fs, bold=True) for ln in chosen_lines)
            block_h = len(chosen_lines) * line_h
            if max_lw <= avail_w - 2.5 and block_h <= r.h - 2.0 * v_pad:
                break
            chosen_fs = max(min_vu, chosen_fs * 0.94)
            chosen_lines = wrap_label_lines(nd.normalized_label, avail_w, chosen_fs, bold=True)
            line_h = chosen_fs * 1.26

        # On dense multi-column grids, wrap oversized single tokens cleanly instead of inflating vb_w
        max_lw = max(estimate_text_width(ln, chosen_fs, bold=True) for ln in chosen_lines)
        if dense_mode and max_lw > avail_w - 2.0:
            chosen_lines = wrap_label_lines(
                nd.normalized_label, avail_w - 2.0, chosen_fs, bold=True, split_long_tokens=True
            )
            max_lw = max(estimate_text_width(ln, chosen_fs, bold=True) for ln in chosen_lines)

        # Expand box width minimally only if text still exceeds avail_w
        if max_lw > avail_w - 2.5:
            extra_w = (max_lw - (avail_w - 2.5)) + 5.0
            r = BoxRect(r.x, r.y, r.w + extra_w, r.h)
            nd.rect = r
            avail_w = (r.x2 - right_pad) - text_x
            chosen_lines = wrap_label_lines(
                nd.normalized_label, avail_w, chosen_fs, bold=True, split_long_tokens=dense_mode
            )

        # Optional node detail subtitle sizing (strictly within [min_vu, target_vu])
        detail_fs = max(min_vu, min(chosen_fs * 0.90, min_vu * 1.08))
        detail_lh = detail_fs * 1.22
        detail_lines: list[str] = []
        detail_gap = 0.0
        if nd.detail:
            detail_lines = wrap_label_lines(
                nd.detail, avail_w - 2.0, detail_fs, bold=False, split_long_tokens=dense_mode
            )
            detail_max_w = max(estimate_text_width(ln, detail_fs, bold=False) for ln in detail_lines)
            if detail_max_w > avail_w - 2.5:
                extra_w = (detail_max_w - (avail_w - 2.5)) + 5.0
                r = BoxRect(r.x, r.y, r.w + extra_w, r.h)
                nd.rect = r
                avail_w = (r.x2 - right_pad) - text_x
                detail_lines = wrap_label_lines(
                    nd.detail, avail_w - 2.0, detail_fs, bold=False, split_long_tokens=dense_mode
                )
            detail_gap = max(2.5, detail_fs * 0.45)

        # Expand box height downward (anchoring top edge r.y so previous rows are never invaded)
        label_h = (len(chosen_lines) - 1) * line_h + chosen_fs * 1.15
        det_h = ((len(detail_lines) - 1) * detail_lh + detail_fs * 1.15 + detail_gap) if detail_lines else 0.0
        block_h = label_h + det_h
        if block_h > r.h - 2.0 * v_pad:
            needed_h = block_h + 2.0 * v_pad + 3.0
            r = BoxRect(r.x, r.y, r.w, needed_h)
            nd.rect = r

        icon_y = r.y + 0.5 * (r.h - icon_size)
        nd.icon_box = BoxRect(r.x + icon_pad, icon_y, icon_size, icon_size)
        nd.font_size_vu = chosen_fs
        nd.line_height_vu = line_h
        nd.lines = chosen_lines
        nd.text_x = text_x
        total_text_h = (len(chosen_lines) - 1) * line_h + chosen_fs + det_h
        top_y = r.y + max(v_pad, 0.5 * (r.h - total_text_h))
        nd.text_first_y = top_y + chosen_fs * 0.82
        nd.detail_lines = detail_lines
        nd.detail_fs_vu = detail_fs
        nd.detail_lh_vu = detail_lh
        nd.detail_first_y = nd.text_first_y + (len(chosen_lines) - 1) * line_h + chosen_fs * 0.35 + detail_gap + detail_fs * 0.82

    @staticmethod
    def _translate_node(nd: NodeElement, dx: float, dy: float) -> None:
        if abs(dx) < 1e-6 and abs(dy) < 1e-6:
            return
        nd.rect = BoxRect(nd.rect.x + dx, nd.rect.y + dy, nd.rect.w, nd.rect.h)
        if nd.icon_box is not None:
            nd.icon_box = BoxRect(nd.icon_box.x + dx, nd.icon_box.y + dy, nd.icon_box.w, nd.icon_box.h)
        nd.text_x += dx
        nd.text_first_y += dy
        nd.detail_first_y += dy

    @staticmethod
    def _cluster_rows(nodes: list[NodeElement]) -> list[list[int]]:
        """Groups nodes into top-to-bottom horizontal rows, each sorted left-to-right."""
        if not nodes:
            return []
        order_y = sorted(range(len(nodes)), key=lambda i: (nodes[i].rect.cy, nodes[i].rect.x))
        rows: list[list[int]] = []
        row_cys: list[float] = []
        row_hs: list[float] = []
        for idx in order_y:
            nd = nodes[idx]
            placed = False
            for r_idx, r_cy in enumerate(row_cys):
                tol = 0.55 * max(nd.rect.h, row_hs[r_idx])
                if abs(nd.rect.cy - r_cy) <= tol:
                    rows[r_idx].append(idx)
                    cnt = len(rows[r_idx])
                    row_cys[r_idx] = (r_cy * (cnt - 1) + nd.rect.cy) / cnt
                    row_hs[r_idx] = max(row_hs[r_idx], nd.rect.h)
                    placed = True
                    break
            if not placed:
                rows.append([idx])
                row_cys.append(nd.rect.cy)
                row_hs.append(nd.rect.h)
        for row in rows:
            row.sort(key=lambda i: nodes[i].rect.x)
        return rows

    @classmethod
    def _separate_grid_rows(
        cls,
        nodes: list[NodeElement],
        row_groups: list[list[int]],
        min_gap_x: float,
        min_gap_y: float,
    ) -> None:
        """Enforces horizontal intra-row separation AND row-level vertical separation for multi-row grids."""
        if len(nodes) < 2:
            return
        # Pass 1: horizontal separation within every row
        for row in row_groups:
            for k in range(1, len(row)):
                prev_nd = nodes[row[k - 1]]
                curr_nd = nodes[row[k]]
                shift_x = (prev_nd.rect.x2 + min_gap_x) - curr_nd.rect.x
                if shift_x > 0.0:
                    cls._translate_node(curr_nd, shift_x, 0.0)

        # Pass 2: vertical separation across rows (pushes subsequent rows cleanly downward)
        for r_idx in range(1, len(row_groups)):
            prev_bottom = max(nodes[i].rect.y2 for i in row_groups[r_idx - 1])
            curr_top = min(nodes[i].rect.y for i in row_groups[r_idx])
            shift_y = (prev_bottom + min_gap_y) - curr_top
            if shift_y > 0.0:
                for i in row_groups[r_idx]:
                    cls._translate_node(nodes[i], 0.0, shift_y)

        # Pass 3: pairwise safeguard for irregular staggered layouts
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                ni, nj = nodes[i], nodes[j]
                if ni.rect.intersection_area(nj.rect) > 0.1:
                    if nj.rect.cy >= ni.rect.cy:
                        dy = (ni.rect.y2 + min_gap_y) - nj.rect.y
                        if dy > 0.0:
                            cls._translate_node(nj, 0.0, dy)
                    else:
                        dy = (nj.rect.y2 + min_gap_y) - ni.rect.y
                        if dy > 0.0:
                            cls._translate_node(ni, 0.0, dy)

    @staticmethod
    def _resolve_edge_label_collisions(
        connectors: list[ConnectorElement],
        nodes: list[NodeElement],
        annot_vu: float,
        header_bottom: float,
    ) -> list[BoxRect]:
        placed: list[BoxRect] = [nd.rect for nd in nodes]
        label_boxes: list[BoxRect] = []
        for conn in connectors:
            if not conn.label or conn.label_pos is None:
                continue
            w = estimate_text_width(conn.label, annot_vu)
            h = annot_vu * 1.2
            lx, ly = conn.label_pos
            for attempt in range(8):
                cand = BoxRect(lx - 0.5 * w, ly - annot_vu, w, h)
                collides = cand.y < header_bottom + 4.0 or any(cand.intersection_area(b) > 0.1 for b in placed)
                if not collides:
                    conn.label_pos = (lx, ly)
                    placed.append(cand)
                    label_boxes.append(cand)
                    break
                ly = ly - (h + 4.0) if attempt % 2 == 0 else ly + (h + 10.0)
        return label_boxes

    @staticmethod
    def _place_free_annotations(
        free_annotations: list[FreeAnnotation],
        nodes: list[NodeElement],
        edge_label_boxes: list[BoxRect],
        annot_vu: float,
        margin_x: float,
        vb_w: float,
        header_bottom: float,
    ) -> float:
        """Places preserved non-node annotations cleanly without colliding with nodes or labels."""
        obstacles: list[BoxRect] = [nd.rect for nd in nodes] + list(edge_label_boxes)
        max_w = max(80.0, vb_w - 2.0 * margin_x)
        line_h = annot_vu * 1.24
        max_bottom = header_bottom

        for fa in free_annotations:
            lines = wrap_label_lines(fa.text, max_w, annot_vu, bold=False)
            bw = max((estimate_text_width(ln, annot_vu, bold=False) for ln in lines), default=20.0)
            bh = (len(lines) - 1) * line_h + annot_vu * 1.1
            x = max(margin_x, min(fa.x, vb_w - margin_x - bw))
            top_y = max(header_bottom + 8.0, fa.y - annot_vu * 0.85)
            for _ in range(24):
                cand = BoxRect(x, top_y, bw, bh)
                hit = False
                for ob in obstacles:
                    if cand.intersection_area(ob) > 0.2:
                        top_y = ob.y2 + 6.0
                        hit = True
                        break
                if not hit:
                    break
            fa.x = x
            fa.y = top_y + annot_vu * 0.82
            fa.lines = lines
            placed_box = BoxRect(x, top_y, bw, bh)
            obstacles.append(placed_box)
            max_bottom = max(max_bottom, placed_box.y2)
        return max_bottom

    def _serialize_svg(
        self,
        panel: PanelInput,
        phys_w_mm: float,
        phys_h_mm: float,
        vb_w: float,
        vb_h: float,
        tag_x: float,
        tag_y: float,
        panel_tag_vu: float,
        title_x: float,
        title_y: float,
        title_vu: float,
        title_lines: list[str],
        title_ink: str,
        nodes: list[NodeElement],
        connectors: list[ConnectorElement],
        extra_shapes: list[ExtraVectorShape],
        free_annotations: list[FreeAnnotation],
        node_stroke_vu: float,
        conn_stroke_vu: float,
        icon_stroke_vu: float,
        annot_vu: float,
    ) -> str:
        ff = xml_escape(self.style.font_family)
        sid = xml_escape(self.style.style_id)
        cr = self.style.corner_radius_vu
        edge_col = (
            self.style.edge_color
            if ColorEngine.contrast_ratio(self.style.edge_color, self.style.background_hex) >= 3.0
            else "#222222"
        )

        out: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{phys_w_mm:.1f}mm" height="{phys_h_mm:.1f}mm" '
            f'viewBox="0 0 {vb_w:.2f} {vb_h:.2f}" data-style-id="{sid}" '
            f'data-panel-stem="{xml_escape(panel.stem)}" data-panel-letter="{xml_escape(panel.panel_letter)}" '
            f'data-fonttype-svg="none">',
            f'  <rect id="layer-background-rect" x="0" y="0" width="{vb_w:.2f}" height="{vb_h:.2f}" fill="{self.style.background_hex}" stroke="none"/>',
            f'  <text x="{tag_x:.2f}" y="{tag_y:.2f}" font-family="{ff}" font-size="{panel_tag_vu:.2f}" '
            f'font-weight="700" fill="#000000" data-panel-label="{xml_escape(panel.panel_letter)}">{xml_escape(panel.panel_letter)}</text>',
        ]

        if len(title_lines) == 1:
            out.append(
                f'  <text x="{title_x:.2f}" y="{title_y:.2f}" font-family="{ff}" font-size="{title_vu:.2f}" '
                f'font-weight="700" fill="{title_ink}" data-role="panel-title">{xml_escape(title_lines[0])}</text>'
            )
        else:
            out.append(
                f'  <text x="{title_x:.2f}" y="{title_y:.2f}" font-family="{ff}" font-size="{title_vu:.2f}" '
                f'font-weight="700" fill="{title_ink}" data-role="panel-title">'
            )
            for li, ln in enumerate(title_lines):
                ly = title_y + li * (title_vu * 1.25)
                out.append(f'    <tspan x="{title_x:.2f}" y="{ly:.2f}">{xml_escape(ln)}</tspan>')
            out.append("  </text>")

        # Preserved non-node scientific vector artwork (curves/paths/polylines/polygons/circles/ellipses)
        if extra_shapes:
            out.append(f'  <g id="layer-artwork" data-style-id="{sid}">')
            arrow_len_ex = max(6.0, conn_stroke_vu * 4.5)
            arrow_half_ex = max(3.0, conn_stroke_vu * 2.3)
            min_sw_vu = self.style.min_stroke_pt * (vb_w / (phys_w_mm * PT_PER_MM))
            for ex in extra_shapes:
                sw = max(conn_stroke_vu, ex.stroke_pt * (vb_w / (phys_w_mm * PT_PER_MM)))
                if ex.kind == "polyline" and len(ex.points) >= 2:
                    pts = " ".join(f"{px:.2f},{py:.2f}" for px, py in ex.points)
                    out.append(
                        f'    <polyline points="{pts}" fill="none" stroke="{ex.stroke_hex}" stroke-width="{sw:.2f}" stroke-linejoin="round"/>'
                    )
                elif ex.kind == "polygon" and len(ex.points) >= 3:
                    pts = " ".join(f"{px:.2f},{py:.2f}" for px, py in ex.points)
                    out.append(
                        f'    <polygon points="{pts}" fill="{ex.fill_hex}" stroke="{ex.stroke_hex}" stroke-width="{sw:.2f}" stroke-linejoin="round"/>'
                    )
                elif ex.kind == "circle" and ex.rx > 0:
                    out.append(
                        f'    <circle cx="{ex.cx:.2f}" cy="{ex.cy:.2f}" r="{ex.rx:.2f}" fill="{ex.fill_hex}" stroke="{ex.stroke_hex}" stroke-width="{sw:.2f}"/>'
                    )
                elif ex.kind == "ellipse" and ex.rx > 0 and ex.ry > 0:
                    out.append(
                        f'    <ellipse cx="{ex.cx:.2f}" cy="{ex.cy:.2f}" rx="{ex.rx:.2f}" ry="{ex.ry:.2f}" fill="{ex.fill_hex}" stroke="{ex.stroke_hex}" stroke-width="{sw:.2f}"/>'
                    )
                elif ex.kind == "path" and ex.subpaths:
                    d_str = PathGeometry.subpaths_to_svg_d(ex.subpaths)
                    if d_str:
                        out.append(
                            f'    <path d="{d_str}" fill="{ex.fill_hex}" stroke="{ex.stroke_hex}" stroke-width="{sw:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
                        )
                    if ex.has_arrow and ex.subpaths[-1].points and len(ex.subpaths[-1].points) >= 2:
                        sp_pts = ex.subpaths[-1].points
                        ax1, ay1 = sp_pts[-2]
                        ax2, ay2 = sp_pts[-1]
                        adist = math.hypot(ax2 - ax1, ay2 - ay1)
                        if adist > 1e-3:
                            ux, uy = (ax2 - ax1) / adist, (ay2 - ay1) / adist
                            bx, by = ax2 - ux * arrow_len_ex, ay2 - uy * arrow_len_ex
                            px, py = -uy * arrow_half_ex, ux * arrow_half_ex
                            apts = f"{ax2:.2f},{ay2:.2f} {bx + px:.2f},{by + py:.2f} {bx - px:.2f},{by - py:.2f}"
                            out.append(
                                f'    <polygon points="{apts}" fill="{ex.stroke_hex}" stroke="{ex.stroke_hex}" stroke-width="{max(sw * 0.65, min_sw_vu):.2f}" data-arrowhead="true"/>'
                            )
            out.append("  </g>")

        # Connectors (straight lines and multi-point curved/elbow paths) with consistent boundary-anchored arrowheads
        if connectors:
            out.append(f'  <g id="layer-connectors" data-style-id="{sid}">')
            arrow_len = max(6.0, conn_stroke_vu * 4.5)
            arrow_half = max(3.0, conn_stroke_vu * 2.3)
            min_sw_vu = self.style.min_stroke_pt * (vb_w / (phys_w_mm * PT_PER_MM))
            for ci, conn in enumerate(connectors):
                x1, y1 = conn.p1
                x2, y2 = conn.p2
                prev_pt = conn.waypoints[-1] if conn.waypoints else (x1, y1)
                dx, dy = x2 - prev_pt[0], y2 - prev_pt[1]
                dist = math.hypot(dx, dy)
                if dist < 1e-3:
                    dx, dy = x2 - x1, y2 - y1
                    dist = math.hypot(dx, dy)
                if dist < 1e-3:
                    continue
                ux, uy = dx / dist, dy / dist
                bx, by = x2 - ux * arrow_len, y2 - uy * arrow_len
                px, py = -uy * arrow_half, ux * arrow_half
                src_nid = xml_escape(nodes[conn.src_idx].node_id)
                dst_nid = xml_escape(nodes[conn.dst_idx].node_id)
                side_attrs = (
                    f'data-source-node="{src_nid}" data-target-node="{dst_nid}" '
                    f'data-start-side="{conn.start_side}" data-end-side="{conn.end_side}"'
                )
                if conn.waypoints:
                    path_pts = [(x1, y1), *conn.waypoints, (bx, by)]
                    d_parts = [f"M {path_pts[0][0]:.2f} {path_pts[0][1]:.2f}"]
                    d_parts.extend(f"L {pt[0]:.2f} {pt[1]:.2f}" for pt in path_pts[1:])
                    out.append(
                        f'    <path id="conn-{ci + 1}" d="{" ".join(d_parts)}" fill="none" '
                        f'stroke="{edge_col}" stroke-width="{conn_stroke_vu:.2f}" stroke-linecap="round" '
                        f'stroke-linejoin="round" {side_attrs}/>'
                    )
                else:
                    out.append(
                        f'    <line id="conn-{ci + 1}" x1="{x1:.2f}" y1="{y1:.2f}" x2="{bx:.2f}" y2="{by:.2f}" '
                        f'stroke="{edge_col}" stroke-width="{conn_stroke_vu:.2f}" stroke-linecap="round" {side_attrs}/>'
                    )
                pts = f"{x2:.2f},{y2:.2f} {bx + px:.2f},{by + py:.2f} {bx - px:.2f},{by - py:.2f}"
                out.append(
                    f'    <polygon points="{pts}" fill="{edge_col}" stroke="{edge_col}" '
                    f'stroke-width="{max(conn_stroke_vu * 0.65, min_sw_vu):.2f}" data-arrowhead="true"/>'
                )
                if conn.label and conn.label_pos is not None:
                    lx, ly = conn.label_pos
                    out.append(
                        f'    <text x="{lx:.2f}" y="{ly:.2f}" text-anchor="middle" font-family="{ff}" '
                        f'font-size="{annot_vu:.2f}" font-weight="400" fill="#000000" data-role="edge-label">{xml_escape(conn.label)}</text>'
                    )
            out.append("  </g>")

        # Harmonized nodes with baked vector icons and wrapped non-overlapping labels + optional detail subtitles
        for nd in nodes:
            r = nd.rect
            out.append(
                f'  <g id="{xml_escape(nd.node_id)}" data-style-id="{sid}" '
                f'data-role="{xml_escape(nd.role)}" data-kind="{xml_escape(nd.role)}" '
                f'data-asset="{xml_escape(nd.matched_asset_id)}" data-asset-id="{xml_escape(nd.matched_asset_id)}" '
                f'data-source-label="{xml_escape(nd.original_label)}" '
                f'data-full-label="{xml_escape(nd.normalized_label)}">'
            )
            out.append(
                f'    <rect x="{r.x:.2f}" y="{r.y:.2f}" width="{r.w:.2f}" height="{r.h:.2f}" '
                f'rx="{cr:.2f}" ry="{cr:.2f}" fill="{nd.fill_hex}" stroke="{nd.stroke_hex}" '
                f'stroke-width="{node_stroke_vu:.2f}"/>'
            )
            if nd.icon_box is not None:
                ib = nd.icon_box
                out.append(
                    f'    <g data-icon-slot="true" data-icon-role="{xml_escape(nd.role)}" '
                    f'data-asset-id="{xml_escape(nd.matched_asset_id)}" '
                    f'data-icon-bbox="{ib.x:.2f},{ib.y:.2f},{ib.w:.2f},{ib.h:.2f}">'
                )
                out.extend(
                    self.vault.render_icon_svg(
                        asset_id=nd.matched_asset_id,
                        slot_x=ib.x,
                        slot_y=ib.y,
                        slot_size=ib.w,
                        stroke_hex=nd.stroke_hex,
                        tint_hex="#FFFFFF",
                        stroke_vu=icon_stroke_vu,
                    )
                )
                out.append("    </g>")

            if len(nd.lines) == 1:
                out.append(
                    f'    <text x="{nd.text_x:.2f}" y="{nd.text_first_y:.2f}" font-family="{ff}" '
                    f'font-size="{nd.font_size_vu:.2f}" font-weight="600" fill="{nd.text_ink}" '
                    f'data-text-role="node_label" data-source-label="{xml_escape(nd.original_label)}" '
                    f'data-full-label="{xml_escape(nd.normalized_label)}">{xml_escape(nd.lines[0])}</text>'
                )
            else:
                out.append(
                    f'    <text x="{nd.text_x:.2f}" y="{nd.text_first_y:.2f}" font-family="{ff}" '
                    f'font-size="{nd.font_size_vu:.2f}" font-weight="600" fill="{nd.text_ink}" '
                    f'data-text-role="node_label" data-source-label="{xml_escape(nd.original_label)}" '
                    f'data-full-label="{xml_escape(nd.normalized_label)}">'
                )
                for li, ln in enumerate(nd.lines):
                    ly = nd.text_first_y + li * nd.line_height_vu
                    out.append(f'      <tspan x="{nd.text_x:.2f}" y="{ly:.2f}">{xml_escape(ln)}</tspan>')
                out.append("    </text>")

            if nd.detail_lines:
                if len(nd.detail_lines) == 1:
                    out.append(
                        f'    <text x="{nd.text_x:.2f}" y="{nd.detail_first_y:.2f}" font-family="{ff}" '
                        f'font-size="{nd.detail_fs_vu:.2f}" font-weight="400" fill="{nd.text_ink}" '
                        f'data-text-role="node_detail">{xml_escape(nd.detail_lines[0])}</text>'
                    )
                else:
                    out.append(
                        f'    <text x="{nd.text_x:.2f}" y="{nd.detail_first_y:.2f}" font-family="{ff}" '
                        f'font-size="{nd.detail_fs_vu:.2f}" font-weight="400" fill="{nd.text_ink}" '
                        f'data-text-role="node_detail">'
                    )
                    for li, ln in enumerate(nd.detail_lines):
                        ly = nd.detail_first_y + li * nd.detail_lh_vu
                        out.append(f'      <tspan x="{nd.text_x:.2f}" y="{ly:.2f}">{xml_escape(ln)}</tspan>')
                    out.append("    </text>")
            out.append("  </g>")

        # Preserved non-node free-standing annotations (legend/footnote text)
        if free_annotations:
            out.append(f'  <g id="layer-annotations" data-style-id="{sid}">')
            fa_lh = annot_vu * 1.24
            for fa in free_annotations:
                lines = fa.lines or [fa.text]
                if len(lines) == 1:
                    out.append(
                        f'    <text x="{fa.x:.2f}" y="{fa.y:.2f}" font-family="{ff}" font-size="{annot_vu:.2f}" '
                        f'font-weight="400" fill="#000000" data-text-role="annotation">{xml_escape(lines[0])}</text>'
                    )
                else:
                    out.append(
                        f'    <text x="{fa.x:.2f}" y="{fa.y:.2f}" font-family="{ff}" font-size="{annot_vu:.2f}" '
                        f'font-weight="400" fill="#000000" data-text-role="annotation">'
                    )
                    for li, ln in enumerate(lines):
                        ly = fa.y + li * fa_lh
                        out.append(f'      <tspan x="{fa.x:.2f}" y="{ly:.2f}">{xml_escape(ln)}</tspan>')
                    out.append("    </text>")
            out.append("  </g>")

        out.append("</svg>")
        return "\n".join(out) + "\n"
