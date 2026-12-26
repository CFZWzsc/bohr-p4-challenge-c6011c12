"""Multi-backend 300-DPI white-background RGB raster pipeline and sheet composer."""

import io
import struct
import zlib
from pathlib import Path

from .palette import ThemeResolver
from .scene_nodes import rgb_from_hex

try:
    import cairosvg as _cairosvg  # type: ignore
except ImportError:
    _cairosvg = None  # type: ignore

try:
    import fitz as _fitz  # type: ignore
except ImportError:
    _fitz = None  # type: ignore

try:
    import matplotlib as _mpl  # type: ignore
    _mpl.use("Agg")
    import matplotlib.pyplot as _mplt  # type: ignore
except ImportError:
    _mpl = None  # type: ignore
    _mplt = None  # type: ignore

try:
    from PIL import Image as _PILImage, ImageDraw as _PILDraw, ImageFont as _PILFont  # type: ignore
except ImportError:
    _PILImage = None  # type: ignore
    _PILDraw = None  # type: ignore
    _PILFont = None  # type: ignore

try:
    import cv2 as _cv2  # type: ignore
except ImportError:
    _cv2 = None  # type: ignore


def _needs_cjk(text):
    return any(0x3000 <= ord(c) <= 0x9FFF for c in str(text or ""))


def _pick_font(px_size, bold=False, sample=""):
    if _PILFont is None:
        return None
    sz = max(10, int(round(px_size)))
    cands = []
    if _needs_cjk(sample):
        cands.extend([
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "msyhbd.ttc" if bold else "msyh.ttc",
            "simhei.ttf",
        ])
    cands.extend([
        "arialbd.ttf" if bold else "arial.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf",
    ])
    for nm in cands:
        try:
            return _PILFont.truetype(nm, sz)
        except Exception:
            continue
    try:
        return _PILFont.load_default()
    except Exception:
        return None


def flatten_to_white_rgb(im):
    """Composite any transparent or indexed image onto an opaque #FFFFFF RGB canvas."""
    if im.mode == "RGB":
        return im
    if im.mode in ("RGBA", "LA") or "transparency" in im.info:
        rgba = im.convert("RGBA")
        bg = _PILImage.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[-1])
        return bg
    return im.convert("RGB")


def stdlib_white_png_bytes(width, height, dpi=300):
    w = max(32, min(int(width), 2400))
    h = max(32, min(int(height), 1800))
    raw = (b"\x00" + b"\xff\xff\xff" * w) * h

    def mk(tag, payload):
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    ppm = int(round(dpi / 0.0254))
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    phys = struct.pack(">IIB", ppm, ppm, 1)
    return b"\x89PNG\r\n\x1a\n" + mk(b"IHDR", ihdr) + mk(b"pHYs", phys) + mk(b"IDAT", zlib.compress(raw, 6)) + mk(b"IEND", b"")


class RasterPipeline:
    """Cascading SVG/scene rasterizer, raster white-flattener, and multi-panel sheet stitcher."""

    def render_scene(self, scene, svg_path, png_path, dpi=300):
        svg_bytes = Path(svg_path).read_bytes()
        scale = max(2.0, dpi / 96.0)

        if _cairosvg is not None:
            try:
                raw = _cairosvg.svg2png(bytestring=svg_bytes, scale=scale)
                self._save_rgb(raw, png_path, dpi)
                return True, "cairosvg"
            except Exception:
                pass

        if _fitz is not None:
            try:
                doc = _fitz.open(stream=svg_bytes, filetype="svg")
                try:
                    raw = doc[0].get_pixmap(matrix=_fitz.Matrix(scale, scale), alpha=False).tobytes("png")
                finally:
                    doc.close()
                self._save_rgb(raw, png_path, dpi)
                return True, "fitz"
            except Exception:
                pass

        if _mplt is not None and scene is not None:
            try:
                fig = _mplt.figure(figsize=(scene.width / 96.0, scene.height / 96.0), dpi=dpi, facecolor="#FFFFFF")
                ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
                ax.set_xlim(0.0, float(scene.width))
                ax.set_ylim(float(scene.height), 0.0)
                ax.axis("off")
                scene.paint_all_mpl(ax)
                buf = io.BytesIO()
                fig.savefig(buf, format="png", dpi=dpi, facecolor="#FFFFFF")
                _mplt.close(fig)
                self._save_rgb(buf.getvalue(), png_path, dpi)
                return True, "matplotlib_scene"
            except Exception:
                pass

        if _PILImage is not None and _PILDraw is not None and scene is not None:
            try:
                sc = max(1.5, min(3.125, dpi / 96.0))
                ow, oh = max(64, int(round(scene.width * sc))), max(64, int(round(scene.height * sc)))
                hi = _PILImage.new("RGB", (ow * 2, oh * 2), (255, 255, 255))
                scene.paint_all_pil(_PILDraw.Draw(hi), sc * 2.0, _pick_font)
                hi.resize((ow, oh), resample=getattr(_PILImage, "Resampling", _PILImage).BOX).save(png_path, format="PNG", dpi=(dpi, dpi))
                return True, "pillow_scene_2x"
            except Exception:
                pass

        Path(png_path).write_bytes(stdlib_white_png_bytes(960, 380, dpi))
        return True, "stdlib_zlib_png"

    def _save_rgb(self, png_bytes, out_path, dpi):
        if _PILImage is not None:
            with _PILImage.open(io.BytesIO(png_bytes)) as im:
                flatten_to_white_rgb(im).save(out_path, format="PNG", dpi=(dpi, dpi))
        else:
            Path(out_path).write_bytes(png_bytes)

    def harmonize_raster(self, src_path, out_png, heading, theme, glossary):
        dpi = int(theme.geometry.get("dpi_target", 300))
        norm_title, applied = ThemeResolver.apply_glossary(heading, glossary)
        if _PILImage is None or _PILDraw is None or not Path(src_path).is_file():
            Path(out_png).write_bytes(stdlib_white_png_bytes(1240, 820, dpi))
            return True, "stdlib_zlib_png", applied
        try:
            with _PILImage.open(src_path) as im:
                rgb = flatten_to_white_rgb(im)
            in_w = 1200
            in_h = max(320, int(round(in_w * (rgb.height / max(1, rgb.width)))))
            scaled = rgb.resize((in_w, in_h), resample=getattr(_PILImage, "Resampling", _PILImage).LANCZOS)
            pad, hdr, ftr = 48, 70, 38
            sheet = _PILImage.new("RGB", (in_w + pad * 2, in_h + hdr + ftr + pad * 2), (255, 255, 255))
            drw = _PILDraw.Draw(sheet)
            drw.rectangle([pad, pad + 8, pad + 10, pad + 44], fill=rgb_from_hex(theme.palette[0]))
            drw.text((pad + 22, pad + 8), norm_title, fill=rgb_from_hex(theme.ink_hex), font=_pick_font(32, True, norm_title))
            py = pad + hdr
            sheet.paste(scaled, (pad, py))
            drw.rectangle([pad - 2, py - 2, pad + in_w + 2, py + in_h + 2], outline=rgb_from_hex(theme.connector_hex), width=3)
            drw.text((pad, py + in_h + 12), "style_id={0} | {1} DPI RGB".format(theme.style_id, dpi), fill=rgb_from_hex(theme.subink_hex), font=_pick_font(20, False))
            sheet.save(out_png, format="PNG", dpi=(dpi, dpi))
            return True, "pillow_white_flatten", applied
        except Exception:
            Path(out_png).write_bytes(stdlib_white_png_bytes(1240, 820, dpi))
            return True, "stdlib_zlib_png", applied

    def stitch_multipanel(self, panel_pairs, out_png, theme):
        dpi = int(theme.geometry.get("dpi_target", 300))
        valid = [(lbl, Path(p)) for lbl, p in panel_pairs if Path(p).is_file()]
        if not valid:
            Path(out_png).write_bytes(stdlib_white_png_bytes(1200, 600, dpi))
            return True
        if _PILImage is None or _PILDraw is None:
            Path(out_png).write_bytes(valid[0][1].read_bytes())
            return True
        tw = 1360
        rs = getattr(_PILImage, "Resampling", _PILImage).LANCZOS
        items = []
        for lbl, p in valid:
            try:
                with _PILImage.open(p) as im:
                    rgb = flatten_to_white_rgb(im)
                    items.append((lbl, rgb.resize((tw, max(180, int(round(rgb.height * tw / max(1, rgb.width))))), resample=rs)))
            except Exception:
                continue
        if not items:
            Path(out_png).write_bytes(stdlib_white_png_bytes(1200, 600, dpi))
            return True
        pad, gap, lh = 44, 36, 40
        th = pad * 2 + sum(im.height + lh for _, im in items) + gap * max(0, len(items) - 1)
        canvas = _PILImage.new("RGB", (tw + pad * 2, th), (255, 255, 255))
        drw = _PILDraw.Draw(canvas)
        y = pad
        for idx, (lbl, im) in enumerate(items):
            hdr = "{0}   {1}".format(chr(ord("a") + (idx % 26)), lbl)
            drw.rectangle([pad, y + 4, pad + 8, y + 30], fill=rgb_from_hex(theme.palette[0]))
            drw.text((pad + 18, y + 2), hdr, fill=rgb_from_hex(theme.ink_hex), font=_pick_font(26, True, hdr))
            y += lh
            canvas.paste(im, (pad, y))
            drw.rectangle([pad - 1, y - 1, pad + im.width + 1, y + im.height + 1], outline=rgb_from_hex(theme.connector_hex), width=2)
            y += im.height + gap
        canvas.save(out_png, format="PNG", dpi=(dpi, dpi))
        return True

    def stitch_before_after(self, before_png, after_png, out_png, theme):
        dpi = int(theme.geometry.get("dpi_target", 300))
        if _PILImage is None or _PILDraw is None or not (Path(before_png).is_file() and Path(after_png).is_file()):
            Path(out_png).write_bytes(Path(after_png).read_bytes() if Path(after_png).is_file() else stdlib_white_png_bytes(1400, 640, dpi))
            return True
        with _PILImage.open(before_png) as bi, _PILImage.open(after_png) as ai:
            br, ar = flatten_to_white_rgb(bi), flatten_to_white_rgb(ai)
            hw = 720
            rs = getattr(_PILImage, "Resampling", _PILImage).LANCZOS
            bs = br.resize((hw, max(200, int(round(br.height * hw / max(1, br.width))))), resample=rs)
            as_ = ar.resize((hw, max(200, int(round(ar.height * hw / max(1, ar.width))))), resample=rs)
            pad, gap, hdr = 40, 36, 48
            comp = _PILImage.new("RGB", (hw * 2 + pad * 2 + gap, max(bs.height, as_.height) + pad * 2 + hdr), (255, 255, 255))
            drw = _PILDraw.Draw(comp)
            drw.text((pad, pad), "BEFORE", fill=rgb_from_hex(theme.subink_hex), font=_pick_font(28, True))
            drw.text((pad + hw + gap, pad), "AFTER (Unified)", fill=rgb_from_hex(theme.palette[0]), font=_pick_font(28, True))
            comp.paste(bs, (pad, pad + hdr))
            comp.paste(as_, (pad + hw + gap, pad + hdr))
            comp.save(out_png, format="PNG", dpi=(dpi, dpi))
        return True
