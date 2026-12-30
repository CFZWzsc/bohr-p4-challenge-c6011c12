"""Publication-grade Type-42 vector PDF and 300-DPI white-flattened RGB PNG exporter."""

from __future__ import annotations

import logging
import math
import re
import struct
import warnings
import xml.etree.ElementTree as ET
import zlib
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from .vector_engine import (
    MM_PER_INCH,
    PT_PER_MM,
    ColorEngine,
    HarmonizedPanel,
    PathGeometry,
)

try:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import lines as mpl_lines
    from matplotlib import patches as mpl_patches
    from matplotlib import path as mpl_path
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.backends.backend_pdf import FigureCanvasPdf, PdfPages
    from matplotlib.figure import Figure
    from matplotlib.font_manager import FontProperties, findSystemFonts

    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    FontProperties = None  # type: ignore[assignment]
    findSystemFonts = None  # type: ignore[assignment]

try:
    import pymupdf as fitz  # PyMuPDF >= 1.24

    HAS_FITZ = True
except ImportError:
    try:
        import fitz  # legacy PyMuPDF import alias

        HAS_FITZ = True
    except ImportError:
        HAS_FITZ = False

try:
    from PIL import Image as PilImage

    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class FontResolver:
    """Resolves CJK TrueType fonts on demand for clean Type-42 PDF glyph embedding."""

    _cjk_cache: dict[str, Any] | None = None

    @classmethod
    def _discover_cjk(cls) -> dict[str, Any]:
        if cls._cjk_cache is not None:
            return cls._cjk_cache

        def _first_existing(paths: list[str]) -> str:
            for item in paths:
                if item and Path(item).is_file():
                    return item
            return ""

        cjk_reg = _first_existing(
            [
                "C:/Windows/Fonts/simhei.ttf",
                "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
                "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.otf",
                "C:/Windows/Fonts/msyh.ttc",
            ]
        )
        cjk_bold = _first_existing(
            [
                "C:/Windows/Fonts/simhei.ttf",
                "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.otf",
                "C:/Windows/Fonts/msyhbd.ttc",
            ]
        ) or cjk_reg

        if not cjk_reg and findSystemFonts is not None:
            try:
                for fpath in findSystemFonts():
                    low = Path(fpath).name.lower().replace("-", "").replace("_", "")
                    if any(k in low for k in ("simhei", "notosanscjk", "wqymicrohei", "wqyzenhei", "sourcehansans", "msyh")):
                        cjk_reg = fpath
                        cjk_bold = fpath
                        break
            except Exception:
                pass

        cls._cjk_cache = {
            "cjk_reg": cjk_reg,
            "cjk_bold": cjk_bold or cjk_reg,
            "has_cjk": bool(cjk_reg),
        }
        return cls._cjk_cache

    @staticmethod
    def contains_cjk(text: str) -> bool:
        return any(ord(ch) >= 0x2E80 for ch in text)

    @classmethod
    def font_properties(cls, text: str, bold: bool) -> Any | None:
        if FontProperties is None or not cls.contains_cjk(text):
            return None
        info = cls._discover_cjk()
        if not info.get("has_cjk"):
            return None
        fpath = info.get("cjk_bold" if bold else "cjk_reg", "")
        if not fpath:
            return None
        try:
            return FontProperties(fname=fpath)
        except Exception:
            return None


@contextmanager
def _quiet_matplotlib() -> Iterator[None]:
    mpl_logger = logging.getLogger("matplotlib")
    ft_logger = logging.getLogger("fontTools")
    prev_mpl = mpl_logger.level
    prev_ft = ft_logger.level
    mpl_logger.setLevel(logging.ERROR)
    ft_logger.setLevel(logging.ERROR)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            yield
    finally:
        mpl_logger.setLevel(prev_mpl)
        ft_logger.setLevel(prev_ft)


def flatten_3d_panes(fig: Any) -> int:
    """Forces opaque white panes on any Axes3D to prevent alpha < 1.0 PDF transparency."""
    adjusted = 0
    for ax in getattr(fig, "axes", []):
        if getattr(ax, "name", "") == "3d" or (hasattr(ax, "xaxis") and hasattr(ax.xaxis, "panecolor")):
            try:
                ax.set_facecolor("#FFFFFF")
                for axis_name in ("xaxis", "yaxis", "zaxis"):
                    axis_obj = getattr(ax, axis_name, None)
                    if axis_obj is not None and hasattr(axis_obj, "panecolor"):
                        axis_obj.panecolor = (1.0, 1.0, 1.0, 1.0)
                adjusted += 1
            except Exception:
                continue
    return adjusted


@dataclass
class ExportArtifacts:
    panel_pdfs: dict[str, Path]
    panel_pngs: dict[str, Path]
    overview_pdf: Path | None
    overview_png: Path | None
    pdf_backend: str
    png_backend: str
    max_arc_error_pt: float


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _num(raw: str | None, default: float = 0.0) -> float:
    if raw is None:
        return default
    m = re.search(r"[-+]?\d*\.?\d+", str(raw))
    return float(m.group(0)) if m else default


def _parse_svg_dims(root: ET.Element) -> tuple[float, float, float, float]:
    """Returns (phys_w_mm, phys_h_mm, vb_w, vb_h)."""
    vb = root.attrib.get("viewBox") or root.attrib.get("viewbox") or "0 0 720 260"
    nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", vb)]
    vb_w = nums[2] if len(nums) >= 4 and nums[2] > 0 else 720.0
    vb_h = nums[3] if len(nums) >= 4 and nums[3] > 0 else 260.0
    w_raw = root.attrib.get("width", "")
    h_raw = root.attrib.get("height", "")
    phys_w_mm = _num(w_raw, 183.0 if vb_w >= vb_h else 89.0)
    phys_h_mm = _num(h_raw, phys_w_mm * (vb_h / vb_w))
    return phys_w_mm, phys_h_mm, vb_w, vb_h


def _hex_to_rgb01(hex_color: str) -> tuple[float, float, float]:
    parsed = ColorEngine.parse_rgba(hex_color)
    if parsed is None:
        return (0.0, 0.0, 0.0)
    return (parsed[0] / 255.0, parsed[1] / 255.0, parsed[2] / 255.0)


def _hex_to_rgb255(hex_color: str) -> tuple[int, int, int]:
    parsed = ColorEngine.parse_rgba(hex_color)
    if parsed is None:
        return (0, 0, 0)
    return (parsed[0], parsed[1], parsed[2])


def write_stdlib_png_rgb(path: Path, width: int, height: int, rgb_bytes: bytes, dpi: int = 300) -> None:
    """Pure-stdlib RGB PNG writer with exact pHYs DPI metadata."""

    def _chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack("!I", len(payload)) + tag + payload + struct.pack("!I", crc)

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = _chunk(b"IHDR", struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0))
    ppm = int(round(dpi / 0.0254))
    phys = _chunk(b"pHYs", struct.pack("!IIB", ppm, ppm, 1))

    stride = width * 3
    raw_rows = bytearray()
    for row in range(height):
        raw_rows.append(0)  # filter type 0
        start = row * stride
        raw_rows.extend(rgb_bytes[start : start + stride])
    idat = _chunk(b"IDAT", zlib.compress(bytes(raw_rows), level=6))
    iend = _chunk(b"IEND", b"")
    path.write_bytes(sig + ihdr + phys + idat + iend)


class StdlibPdfWriter:
    """Minimal pure-stdlib multi-page vector PDF 1.4 writer (fallback when Matplotlib is absent)."""

    @staticmethod
    def _pdf_escape(text: str) -> str:
        ascii_safe = text.encode("latin-1", "replace").decode("latin-1")
        return ascii_safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    @classmethod
    def _svg_to_pdf_stream(cls, svg_path: Path) -> tuple[float, float, bytes, float]:
        root = ET.fromstring(svg_path.read_text(encoding="utf-8-sig"))
        phys_w_mm, phys_h_mm, vb_w, vb_h = _parse_svg_dims(root)
        w_pt = phys_w_mm * PT_PER_MM
        h_pt = phys_h_mm * PT_PER_MM
        sx = w_pt / vb_w
        sy = h_pt / vb_h
        max_arc_vu = 0.0

        def _pt(x: float, y: float) -> tuple[float, float]:
            return x * sx, h_pt - y * sy

        ops: list[str] = [f"1 1 1 rg 0 0 {w_pt:.2f} {h_pt:.2f} re f"]
        for elem in root.iter():
            tag = _strip_ns(elem.tag).lower()
            fill = elem.attrib.get("fill", "none")
            stroke = elem.attrib.get("stroke", "none")
            sw_pt = max(0.5, _num(elem.attrib.get("stroke-width"), 1.0) * sx)
            do_fill = fill not in ("", "none", "transparent")
            do_stroke = stroke not in ("", "none", "transparent")

            if tag == "rect":
                x, y = _num(elem.attrib.get("x")), _num(elem.attrib.get("y"))
                w, h = _num(elem.attrib.get("width")), _num(elem.attrib.get("height"))
                px, py_top = _pt(x, y)
                pw, ph = w * sx, h * sy
                py = py_top - ph
                if do_fill:
                    r, g, b = _hex_to_rgb01(fill)
                    ops.append(f"{r:.3f} {g:.3f} {b:.3f} rg")
                if do_stroke:
                    r, g, b = _hex_to_rgb01(stroke)
                    ops.append(f"{sw_pt:.2f} w {r:.3f} {g:.3f} {b:.3f} RG")
                paint = "B" if (do_fill and do_stroke) else ("f" if do_fill else ("S" if do_stroke else "n"))
                ops.append(f"{px:.2f} {py:.2f} {pw:.2f} {ph:.2f} re {paint}")
            elif tag == "line":
                x1, y1 = _pt(_num(elem.attrib.get("x1")), _num(elem.attrib.get("y1")))
                x2, y2 = _pt(_num(elem.attrib.get("x2")), _num(elem.attrib.get("y2")))
                r, g, b = _hex_to_rgb01(stroke if do_stroke else "#222222")
                ops.append(f"{sw_pt:.2f} w {r:.3f} {g:.3f} {b:.3f} RG {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")
            elif tag in ("polygon", "polyline"):
                nums = [float(v) for v in re.findall(r"[-+]?\d*\.?\d+", elem.attrib.get("points", ""))]
                pts = [_pt(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
                if len(pts) >= 2:
                    if do_fill:
                        r, g, b = _hex_to_rgb01(fill)
                        ops.append(f"{r:.3f} {g:.3f} {b:.3f} rg")
                    if do_stroke:
                        r, g, b = _hex_to_rgb01(stroke)
                        ops.append(f"{sw_pt:.2f} w {r:.3f} {g:.3f} {b:.3f} RG")
                    seg = [f"{pts[0][0]:.2f} {pts[0][1]:.2f} m"]
                    seg.extend(f"{px:.2f} {py:.2f} l" for px, py in pts[1:])
                    if tag == "polygon":
                        seg.append("h")
                    paint = "B" if (do_fill and do_stroke and tag == "polygon") else ("f" if (do_fill and tag == "polygon") else "S")
                    ops.append(" ".join(seg) + f" {paint}")
            elif tag in ("circle", "ellipse"):
                cx, cy = _num(elem.attrib.get("cx")), _num(elem.attrib.get("cy"))
                rx = _num(elem.attrib.get("rx") or elem.attrib.get("r"))
                ry = _num(elem.attrib.get("ry") or elem.attrib.get("r"))
                if rx > 0 and ry > 0:
                    pts = [_pt(cx + rx * math.cos(2 * math.pi * k / 24), cy + ry * math.sin(2 * math.pi * k / 24)) for k in range(24)]
                    if do_fill:
                        r, g, b = _hex_to_rgb01(fill)
                        ops.append(f"{r:.3f} {g:.3f} {b:.3f} rg")
                    if do_stroke:
                        r, g, b = _hex_to_rgb01(stroke)
                        ops.append(f"{sw_pt:.2f} w {r:.3f} {g:.3f} {b:.3f} RG")
                    seg = [f"{pts[0][0]:.2f} {pts[0][1]:.2f} m"]
                    seg.extend(f"{px:.2f} {py:.2f} l" for px, py in pts[1:])
                    seg.append("h")
                    paint = "B" if (do_fill and do_stroke) else ("f" if do_fill else "S")
                    ops.append(" ".join(seg) + f" {paint}")
            elif tag == "path":
                subpaths, err = PathGeometry.flatten_path(elem.attrib.get("d", ""))
                max_arc_vu = max(max_arc_vu, err)
                for sp in subpaths:
                    if len(sp.points) < 2:
                        continue
                    pts = [_pt(px, py) for px, py in sp.points]
                    if do_fill:
                        r, g, b = _hex_to_rgb01(fill)
                        ops.append(f"{r:.3f} {g:.3f} {b:.3f} rg")
                    if do_stroke:
                        r, g, b = _hex_to_rgb01(stroke)
                        ops.append(f"{sw_pt:.2f} w {r:.3f} {g:.3f} {b:.3f} RG")
                    seg = [f"{pts[0][0]:.2f} {pts[0][1]:.2f} m"]
                    seg.extend(f"{px:.2f} {py:.2f} l" for px, py in pts[1:])
                    if sp.closed:
                        seg.append("h")
                    paint = "B" if (do_fill and do_stroke) else ("f" if do_fill else "S")
                    ops.append(" ".join(seg) + f" {paint}")
            elif tag == "text":
                fs_pt = max(5.0, _num(elem.attrib.get("font-size"), 9.0) * sx)
                r, g, b = _hex_to_rgb01(fill if do_fill else "#000000")
                bold = str(elem.attrib.get("font-weight", "")).lower() in ("bold", "600", "700", "800")
                font_key = "/F2" if bold else "/F1"
                tspans = [c for c in list(elem) if _strip_ns(c.tag).lower() == "tspan"]
                if tspans:
                    for ts in tspans:
                        txt = (ts.text or "").strip()
                        if not txt:
                            continue
                        tx, ty = _pt(_num(ts.attrib.get("x") or elem.attrib.get("x")), _num(ts.attrib.get("y") or elem.attrib.get("y")))
                        ops.append(f"BT {r:.3f} {g:.3f} {b:.3f} rg {font_key} {fs_pt:.2f} Tf {tx:.2f} {ty:.2f} Td ({cls._pdf_escape(txt)}) Tj ET")
                else:
                    txt = (elem.text or "").strip()
                    if txt:
                        tx, ty = _pt(_num(elem.attrib.get("x")), _num(elem.attrib.get("y")))
                        ops.append(f"BT {r:.3f} {g:.3f} {b:.3f} rg {font_key} {fs_pt:.2f} Tf {tx:.2f} {ty:.2f} Td ({cls._pdf_escape(txt)}) Tj ET")

        stream = ("\n".join(ops) + "\n").encode("latin-1", "replace")
        return w_pt, h_pt, stream, max_arc_vu * sx

    @classmethod
    def write_pdf(cls, svg_paths: list[Path], out_pdf: Path) -> float:
        pages_data = [cls._svg_to_pdf_stream(p) for p in svg_paths]
        max_err = max((item[3] for item in pages_data), default=0.0)

        objects: list[bytes] = []
        # 1: Catalog, 2: Pages, 3: Regular TrueType ref, 4: Bold TrueType ref
        objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
        page_ids: list[int] = []
        next_id = 5
        page_objs: list[bytes] = []
        for w_pt, h_pt, stream_raw, _ in pages_data:
            content_id = next_id
            page_id = next_id + 1
            next_id += 2
            compressed = zlib.compress(stream_raw)
            content_obj = (
                f"<< /Length {len(compressed)} /Filter /FlateDecode >>\nstream\n".encode("ascii")
                + compressed
                + b"\nendstream"
            )
            page_obj = (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w_pt:.2f} {h_pt:.2f}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_id} 0 R >>"
            ).encode("ascii")
            page_objs.append(content_obj)
            page_objs.append(page_obj)
            page_ids.append(page_id)

        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii"))
        objects.append(b"<< /Type /Font /Subtype /TrueType /BaseFont /DejaVuSans /Encoding /WinAnsiEncoding >>")
        objects.append(b"<< /Type /Font /Subtype /TrueType /BaseFont /DejaVuSans-Bold /Encoding /WinAnsiEncoding >>")
        objects.extend(page_objs)

        buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: list[int] = [0]
        for idx, body in enumerate(objects, start=1):
            offsets.append(len(buf))
            buf.extend(f"{idx} 0 obj\n".encode("ascii"))
            buf.extend(body)
            buf.extend(b"\nendobj\n")

        xref_pos = len(buf)
        buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        buf.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        buf.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
        )
        out_pdf.write_bytes(bytes(buf))
        return round(max_err, 5)


class PrintExporter:
    """Exports physical-size Type-42 PDFs and 300-DPI white-flattened RGB PNGs."""

    def __init__(self, out_dir: Path, dpi: int = 300) -> None:
        self.out_dir = out_dir
        self.dpi = max(300, dpi)

    def export_series(self, panels: list[HarmonizedPanel]) -> ExportArtifacts:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        panel_pdfs: dict[str, Path] = {}
        panel_pngs: dict[str, Path] = {}
        pdf_backend = "matplotlib_type42" if HAS_MATPLOTLIB else "stdlib_pdf_fallback"
        png_backend = "pymupdf_pil_300dpi" if (HAS_FITZ and HAS_PIL) else ("matplotlib_agg_300dpi" if HAS_MATPLOTLIB else "stdlib_png_300dpi")
        max_arc_err_pt = max((p.max_arc_error_pt for p in panels), default=0.0)

        if not panels:
            return ExportArtifacts(
                panel_pdfs={},
                panel_pngs={},
                overview_pdf=None,
                overview_png=None,
                pdf_backend=pdf_backend,
                png_backend=png_backend,
                max_arc_error_pt=0.0,
            )

        svg_paths = [p.svg_path for p in panels]

        # 1. Render per-panel vector PDFs and combined multi-page figure.pdf
        overview_pdf = self.out_dir / "figure.pdf"
        if HAS_MATPLOTLIB:
            rc_overrides = {
                "pdf.fonttype": 42,
                "ps.fonttype": 42,
                "svg.fonttype": "none",
                "font.family": "sans-serif",
                "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica", "Liberation Sans", "SimHei", "Noto Sans CJK SC"],
                "figure.facecolor": "#FFFFFF",
                "axes.facecolor": "#FFFFFF",
                "savefig.facecolor": "#FFFFFF",
            }
            with matplotlib.rc_context(rc=rc_overrides), _quiet_matplotlib():
                for p in panels:
                    pdf_path = self.out_dir / f"{p.stem}.pdf"
                    fig, err_pt = self._build_mpl_figure(p.svg_path)
                    flatten_3d_panes(fig)
                    max_arc_err_pt = max(max_arc_err_pt, err_pt)
                    canvas = FigureCanvasPdf(fig)
                    canvas.print_pdf(str(pdf_path))
                    panel_pdfs[p.stem] = pdf_path

                with PdfPages(str(overview_pdf)) as pdf_book:
                    for p in panels:
                        fig, err_pt = self._build_mpl_figure(p.svg_path, max_height_mm=170.0)
                        flatten_3d_panes(fig)
                        max_arc_err_pt = max(max_arc_err_pt, err_pt)
                        pdf_book.savefig(fig, facecolor="#FFFFFF")
        else:
            for p in panels:
                pdf_path = self.out_dir / f"{p.stem}.pdf"
                err_pt = StdlibPdfWriter.write_pdf([p.svg_path], pdf_path)
                max_arc_err_pt = max(max_arc_err_pt, err_pt)
                panel_pdfs[p.stem] = pdf_path
            err_pt = StdlibPdfWriter.write_pdf(svg_paths, overview_pdf)
            max_arc_err_pt = max(max_arc_err_pt, err_pt)

        # 2. Rasterize per-panel 300 DPI white-flattened RGB PNGs
        for p in panels:
            png_path = self.out_dir / f"{p.stem}.png"
            pdf_path = panel_pdfs[p.stem]
            self._rasterize_panel_png(p.svg_path, pdf_path, png_path)
            panel_pngs[p.stem] = png_path

        # 3. Compose combined 300 DPI white-flattened RGB overview figure.png
        overview_png = self.out_dir / "figure.png"
        self._compose_overview_png([panel_pngs[p.stem] for p in panels], overview_png)

        return ExportArtifacts(
            panel_pdfs=panel_pdfs,
            panel_pngs=panel_pngs,
            overview_pdf=overview_pdf,
            overview_png=overview_png,
            pdf_backend=pdf_backend,
            png_backend=png_backend,
            max_arc_error_pt=round(max_arc_err_pt, 5),
        )

    def _build_mpl_figure(self, svg_path: Path, max_height_mm: float | None = None) -> tuple[Any, float]:
        root = ET.fromstring(svg_path.read_text(encoding="utf-8-sig"))
        phys_w_mm, phys_h_mm, vb_w, vb_h = _parse_svg_dims(root)
        if max_height_mm is not None and phys_h_mm > max_height_mm:
            scale_down = max_height_mm / phys_h_mm
            phys_w_mm *= scale_down
            phys_h_mm = max_height_mm
        vu_per_pt = vb_w / (phys_w_mm * PT_PER_MM)

        fig = Figure(figsize=(phys_w_mm / MM_PER_INCH, phys_h_mm / MM_PER_INCH), dpi=self.dpi, facecolor="#FFFFFF")
        ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(0.0, vb_w)
        ax.set_ylim(vb_h, 0.0)
        ax.set_axis_off()

        max_arc_vu = 0.0
        z_counter = 1.0

        for elem in root.iter():
            tag = _strip_ns(elem.tag).lower()
            z_counter += 0.01
            fill = elem.attrib.get("fill", "none")
            stroke = elem.attrib.get("stroke", "none")
            fc = "none" if fill in ("", "none", "transparent") else ColorEngine.flatten_to_opaque_hex(fill)
            ec = "none" if stroke in ("", "none", "transparent") else ColorEngine.flatten_to_opaque_hex(stroke)
            lw_pt = max(0.5, _num(elem.attrib.get("stroke-width"), 1.0) / vu_per_pt) if ec != "none" else 0.0

            if tag == "rect":
                x, y = _num(elem.attrib.get("x")), _num(elem.attrib.get("y"))
                w, h = _num(elem.attrib.get("width")), _num(elem.attrib.get("height"))
                rx = min(_num(elem.attrib.get("rx"), 0.0), 0.45 * min(w, h))
                if rx > 0.2:
                    patch = mpl_patches.FancyBboxPatch(
                        (x, y),
                        w,
                        h,
                        boxstyle=f"round,pad=0,rounding_size={rx:.2f}",
                        facecolor=fc,
                        edgecolor=ec,
                        linewidth=lw_pt,
                        zorder=z_counter,
                    )
                else:
                    patch = mpl_patches.Rectangle(
                        (x, y),
                        w,
                        h,
                        facecolor=fc,
                        edgecolor=ec,
                        linewidth=lw_pt,
                        zorder=z_counter,
                    )
                ax.add_patch(patch)
            elif tag == "circle":
                cx, cy, r = _num(elem.attrib.get("cx")), _num(elem.attrib.get("cy")), _num(elem.attrib.get("r"))
                if r > 0:
                    ax.add_patch(
                        mpl_patches.Circle((cx, cy), r, facecolor=fc, edgecolor=ec, linewidth=lw_pt, zorder=z_counter)
                    )
            elif tag == "ellipse":
                cx, cy = _num(elem.attrib.get("cx")), _num(elem.attrib.get("cy"))
                rx, ry = _num(elem.attrib.get("rx")), _num(elem.attrib.get("ry"))
                if rx > 0 and ry > 0:
                    ax.add_patch(
                        mpl_patches.Ellipse(
                            (cx, cy), 2 * rx, 2 * ry, facecolor=fc, edgecolor=ec, linewidth=lw_pt, zorder=z_counter
                        )
                    )
            elif tag == "line":
                x1, y1 = _num(elem.attrib.get("x1")), _num(elem.attrib.get("y1"))
                x2, y2 = _num(elem.attrib.get("x2")), _num(elem.attrib.get("y2"))
                if ec != "none":
                    ax.add_line(
                        mpl_lines.Line2D(
                            [x1, x2],
                            [y1, y2],
                            color=ec,
                            linewidth=lw_pt,
                            solid_capstyle="round",
                            zorder=z_counter,
                        )
                    )
            elif tag in ("polyline", "polygon"):
                nums = [float(v) for v in re.findall(r"[-+]?\d*\.?\d+", elem.attrib.get("points", ""))]
                pts = [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
                if len(pts) >= 2:
                    ax.add_patch(
                        mpl_patches.Polygon(
                            pts,
                            closed=(tag == "polygon"),
                            facecolor=fc if tag == "polygon" else "none",
                            edgecolor=ec,
                            linewidth=lw_pt,
                            joinstyle="round",
                            zorder=z_counter,
                        )
                    )
            elif tag == "path":
                subpaths, err = PathGeometry.flatten_path(elem.attrib.get("d", ""))
                max_arc_vu = max(max_arc_vu, err)
                for sp in subpaths:
                    if len(sp.points) < 2:
                        continue
                    verts = list(sp.points)
                    codes = [mpl_path.Path.MOVETO] + [mpl_path.Path.LINETO] * (len(verts) - 1)
                    if sp.closed:
                        verts.append(sp.points[0])
                        codes.append(mpl_path.Path.CLOSEPOLY)
                    mp = mpl_path.Path(verts, codes)
                    ax.add_patch(
                        mpl_patches.PathPatch(
                            mp,
                            facecolor=fc if sp.closed else "none",
                            edgecolor=ec,
                            linewidth=lw_pt,
                            capstyle="round",
                            joinstyle="round",
                            zorder=z_counter,
                        )
                    )
            elif tag == "text":
                fs_pt = _num(elem.attrib.get("font-size"), 9.0) / vu_per_pt
                weight_raw = str(elem.attrib.get("font-weight", "normal")).lower()
                weight = "bold" if weight_raw in ("bold", "600", "700", "800") else "normal"
                anchor = str(elem.attrib.get("text-anchor", "start")).lower()
                ha = "center" if anchor == "middle" else ("right" if anchor == "end" else "left")
                ink = "#000000" if fc == "none" else fc
                bold_flag = weight == "bold"
                tspans = [c for c in list(elem) if _strip_ns(c.tag).lower() == "tspan"]
                if tspans:
                    for ts in tspans:
                        txt = ts.text or ""
                        if not txt.strip():
                            continue
                        tx = _num(ts.attrib.get("x") or elem.attrib.get("x"))
                        ty = _num(ts.attrib.get("y") or elem.attrib.get("y"))
                        fp = FontResolver.font_properties(txt, bold_flag)
                        font_kw: dict[str, Any] = (
                            {"fontproperties": fp}
                            if fp is not None
                            else {"fontfamily": "sans-serif", "fontweight": weight}
                        )
                        ax.text(
                            tx,
                            ty,
                            txt,
                            fontsize=fs_pt,
                            color=ink,
                            ha=ha,
                            va="baseline",
                            zorder=z_counter + 5.0,
                            **font_kw,
                        )
                else:
                    txt = elem.text or ""
                    if txt.strip():
                        tx, ty = _num(elem.attrib.get("x")), _num(elem.attrib.get("y"))
                        fp = FontResolver.font_properties(txt, bold_flag)
                        font_kw = (
                            {"fontproperties": fp}
                            if fp is not None
                            else {"fontfamily": "sans-serif", "fontweight": weight}
                        )
                        ax.text(
                            tx,
                            ty,
                            txt,
                            fontsize=fs_pt,
                            color=ink,
                            ha=ha,
                            va="baseline",
                            zorder=z_counter + 5.0,
                            **font_kw,
                        )

        return fig, round(max_arc_vu / max(1e-6, vu_per_pt), 5)

    def _rasterize_panel_png(self, svg_path: Path, pdf_path: Path, out_png: Path) -> None:
        if HAS_FITZ and pdf_path.is_file():
            doc = fitz.open(str(pdf_path))
            try:
                page = doc[0]
                scale = self.dpi / 72.0
                pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
                if HAS_PIL:
                    img = PilImage.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    img.save(str(out_png), format="PNG", dpi=(self.dpi, self.dpi))
                else:
                    write_stdlib_png_rgb(out_png, pix.width, pix.height, bytes(pix.samples), dpi=self.dpi)
                return
            finally:
                doc.close()

        if HAS_MATPLOTLIB:
            fig, _ = self._build_mpl_figure(svg_path)
            canvas = FigureCanvasAgg(fig)
            canvas.draw()
            w, h = canvas.get_width_height()
            rgba = bytes(canvas.buffer_rgba())
            if HAS_PIL:
                im_rgba = PilImage.frombytes("RGBA", (w, h), rgba)
                white = PilImage.new("RGB", (w, h), (255, 255, 255))
                white.paste(im_rgba, mask=im_rgba.split()[3])
                white.save(str(out_png), format="PNG", dpi=(self.dpi, self.dpi))
            else:
                rgb = self._composite_rgba_over_white(rgba)
                write_stdlib_png_rgb(out_png, w, h, rgb, dpi=self.dpi)
            return

        self._rasterize_svg_stdlib(svg_path, out_png)

    @staticmethod
    def _composite_rgba_over_white(rgba: bytes) -> bytes:
        out = bytearray((len(rgba) // 4) * 3)
        j = 0
        for i in range(0, len(rgba), 4):
            a = rgba[i + 3]
            if a == 255:
                out[j] = rgba[i]
                out[j + 1] = rgba[i + 1]
                out[j + 2] = rgba[i + 2]
            else:
                inv = 255 - a
                out[j] = (rgba[i] * a + 255 * inv) // 255
                out[j + 1] = (rgba[i + 1] * a + 255 * inv) // 255
                out[j + 2] = (rgba[i + 2] * a + 255 * inv) // 255
            j += 3
        return bytes(out)

    def _rasterize_svg_stdlib(self, svg_path: Path, out_png: Path) -> None:
        """Pure-stdlib RGB rasterizer fallback drawing boxes, borders, and connectors cleanly."""
        root = ET.fromstring(svg_path.read_text(encoding="utf-8-sig"))
        phys_w_mm, phys_h_mm, vb_w, vb_h = _parse_svg_dims(root)
        px_w = max(320, min(2400, int(round(phys_w_mm / MM_PER_INCH * self.dpi))))
        px_h = max(160, min(2400, int(round(phys_h_mm / MM_PER_INCH * self.dpi))))
        sx = px_w / vb_w
        sy = px_h / vb_h
        buf = bytearray(b"\xff" * (px_w * px_h * 3))

        def _fill_rect(x0: int, y0: int, x1: int, y1: int, rgb: tuple[int, int, int]) -> None:
            cx0, cy0 = max(0, x0), max(0, y0)
            cx1, cy1 = min(px_w, x1), min(px_h, y1)
            if cx1 <= cx0 or cy1 <= cy0:
                return
            row_chunk = bytes(rgb) * (cx1 - cx0)
            for yy in range(cy0, cy1):
                off = (yy * px_w + cx0) * 3
                buf[off : off + len(row_chunk)] = row_chunk

        for elem in root.iter():
            tag = _strip_ns(elem.tag).lower()
            fill = elem.attrib.get("fill", "none")
            stroke = elem.attrib.get("stroke", "none")
            if tag == "rect":
                x = int(round(_num(elem.attrib.get("x")) * sx))
                y = int(round(_num(elem.attrib.get("y")) * sy))
                w = int(round(_num(elem.attrib.get("width")) * sx))
                h = int(round(_num(elem.attrib.get("height")) * sy))
                if fill not in ("", "none", "transparent"):
                    _fill_rect(x, y, x + w, y + h, _hex_to_rgb255(fill))
                if stroke not in ("", "none", "transparent"):
                    rgb = _hex_to_rgb255(stroke)
                    t = max(2, int(round(_num(elem.attrib.get("stroke-width"), 1.0) * sx)))
                    _fill_rect(x, y, x + w, y + t, rgb)
                    _fill_rect(x, y + h - t, x + w, y + h, rgb)
                    _fill_rect(x, y, x + t, y + h, rgb)
                    _fill_rect(x + w - t, y, x + w, y + h, rgb)
            elif tag == "line" and stroke not in ("", "none", "transparent"):
                x1, y1 = int(round(_num(elem.attrib.get("x1")) * sx)), int(round(_num(elem.attrib.get("y1")) * sy))
                x2, y2 = int(round(_num(elem.attrib.get("x2")) * sx)), int(round(_num(elem.attrib.get("y2")) * sy))
                rgb = _hex_to_rgb255(stroke)
                _fill_rect(min(x1, x2) - 1, min(y1, y2) - 1, max(x1, x2) + 2, max(y1, y2) + 2, rgb)

        write_stdlib_png_rgb(out_png, px_w, px_h, bytes(buf), dpi=self.dpi)

    def _compose_overview_png(self, panel_pngs: list[Path], out_png: Path) -> None:
        if not panel_pngs:
            return
        if HAS_PIL:
            imgs = [PilImage.open(str(p)).convert("RGB") for p in panel_pngs if p.is_file()]
            if not imgs:
                return
            cols = 1 if len(imgs) <= 2 else 2
            rows = (len(imgs) + cols - 1) // cols
            margin = 48
            gap = 36
            cell_w = max(im.width for im in imgs)
            cell_h = max(im.height for im in imgs)
            canvas_w = margin * 2 + cols * cell_w + max(0, cols - 1) * gap
            canvas_h = margin * 2 + rows * cell_h + max(0, rows - 1) * gap
            canvas = PilImage.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
            for idx, im in enumerate(imgs):
                r_i, c_i = divmod(idx, cols)
                ox = margin + c_i * (cell_w + gap) + (cell_w - im.width) // 2
                oy = margin + r_i * (cell_h + gap) + (cell_h - im.height) // 2
                canvas.paste(im, (ox, oy))
                im.close()
            canvas.save(str(out_png), format="PNG", dpi=(self.dpi, self.dpi))
            return

        # Pure-stdlib fallback: copy first panel PNG directly
        out_png.write_bytes(panel_pngs[0].read_bytes())
