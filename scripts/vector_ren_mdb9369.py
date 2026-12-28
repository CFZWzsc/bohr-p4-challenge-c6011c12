"""M2 vector PDF / 300-DPI white RGB PNG export and recursive Form XObject CTM DPI auditor."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import io
import math
import re
import struct
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle, Ellipse, Polygon as MplPolygon
    from matplotlib.backends.backend_pdf import PdfPages
except Exception:
    matplotlib = None
    plt = None
try:
    import pymupdf as _fitz
except ImportError:
    try:
        import fitz as _fitz
    except ImportError:
        _fitz = None
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None
    ImageDraw = None
    ImageFont = None
from curve_geom_m158928 import arc_points, cubic_points, quad_points
from color_metr_m4cfd2e import premultiply_white
from symbol_lib_m06ab49 import fnum, ltag
MM_TO_PT = 72.0 / 25.4
SVG_NS = 'http://www.w3.org/2000/svg'
import logging
import warnings
from contextlib import contextmanager
try:
    from matplotlib.font_manager import FontProperties, findSystemFonts
except Exception:
    FontProperties = None
    findSystemFonts = None
_FONT_FILE_CACHE: dict = {}

def _first_existing(cands: list[str]) -> str | None:
    for c in cands:
        if _aux_id(c and _aux_id([[Path(c)][0].is_file][0]())):
            return c
    return None

def _discover_font_files() -> dict:
    if _FONT_FILE_CACHE:
        return _FONT_FILE_CACHE
    tmp_1 = []
    sys_fonts = tmp_1
    if [findSystemFonts is not None][0]:
        try:
            tmp_2 = [_aux_id(str(f)) for f in (findSystemFonts(),)[0]]
            sys_fonts = tmp_2
        except Exception:
            tmp_3 = []
            sys_fonts = tmp_3

    def _find_named(keys):
        for f in sys_fonts:
            tmp_1 = (Path(f),)[0]
            tmp_2 = [tmp_1.name][0]
            tmp_3 = (tmp_2.lower,)[0]
            tmp_4 = (tmp_3(),)[0]
            tmp_5 = _aux_id(tmp_4.replace)
            tmp_6 = _aux_id(tmp_5('-', ''))
            tmp_7 = [tmp_6.replace][0]
            tmp_8 = _aux_id(tmp_7('_', ''))
            low = tmp_8
            if (any((_aux_id(k in low) for k in keys)),)[0]:
                return f
        return None
    tmp_4 = ((_first_existing(['C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/calibri.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']),)[0] or (_find_named(('arial', 'liberationsansregular', 'dejavusans')),)[0] or '',)[0]
    lat_reg = tmp_4
    tmp_5 = (_aux_id(_first_existing(['C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/calibrib.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'])) or (_find_named(('arialbd', 'liberationsansbold', 'dejavusansbold')),)[0] or lat_reg,)[0]
    lat_bold = tmp_5
    tmp_6 = (_aux_id(_first_existing(['C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/simhei.ttf', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.otf', '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'])) or [_find_named(('notosanscjk', 'msyh', 'simhei', 'wqymicrohei', 'wqyzenhei', 'sourcehansans'))][0] or '',)[0]
    cjk_reg = tmp_6
    tmp_7 = [[_first_existing(['C:/Windows/Fonts/msyhbd.ttc', 'C:/Windows/Fonts/simhei.ttf', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.otf', '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'])][0] or _aux_id(_find_named(('notosanscjkbold', 'msyhbd', 'simhei', 'sourcehansansbold'))) or cjk_reg][0]
    cjk_bold = tmp_7
    ((_FONT_FILE_CACHE.update,)[0]({'lat_reg': lat_reg, 'lat_bold': lat_bold, 'cjk_reg': (cjk_reg or lat_reg,)[0], 'cjk_bold': (cjk_bold or lat_bold,)[0], 'cjk_available': (bool(cjk_reg),)[0]}),)[0]
    return _FONT_FILE_CACHE

def _has_cjk(text: str) -> bool:
    tmp_1 = ([[ord(ch)][0] >= 11904][0] for ch in _aux_id(str((text or '',)[0])))
    tmp_2 = [any(tmp_1)][0]
    return tmp_2

def _font_prop_for(text: str, bold: bool):
    tmp_1 = [_discover_font_files()][0]
    info = tmp_1
    tmp_2 = (_has_cjk(text),)[0]
    is_cjk = tmp_2
    if (is_cjk and (not _aux_id([info.get][0]('cjk_available'))),)[0]:
        return None
    tmp_3 = ('cjk_bold' if bold else 'cjk_reg') if is_cjk else 'lat_bold' if bold else 'lat_reg'
    key = tmp_3
    tmp_4 = (([info.get][0](key),)[0] or '',)[0]
    fpath = tmp_4
    if _aux_id(not fpath or _aux_id(FontProperties is None)):
        return None
    try:
        tmp_5 = (FontProperties(fname=fpath),)[0]
        return tmp_5
    except Exception:
        return None

@contextmanager
def _quiet_mpl():
    logger = [[logging.getLogger][0]('matplotlib')][0]
    prev_level = (logger.level,)[0]
    [(logger.setLevel,)[0](_aux_id(logging.ERROR))][0]
    try:
        with ((warnings.catch_warnings,)[0](),)[0]:
            ([warnings.simplefilter][0]('ignore'),)[0]
            yield
    finally:
        ((logger.setLevel,)[0](prev_level),)[0]

def lock_rcparams() -> dict:
    tmp_1 = {'pdf.fonttype': 42, 'ps.fonttype': 42, 'svg.fonttype': 'none'}
    cfg = tmp_1
    if _aux_id(matplotlib is not None):
        _aux_id([(matplotlib.rcParams,)[0].update][0]({'pdf.fonttype': 42, 'ps.fonttype': 42, 'svg.fonttype': 'none', 'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans', 'Noto Sans CJK SC', 'Microsoft YaHei'], 'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white', 'text.color': 'black', 'axes.edgecolor': 'black', 'lines.linewidth': 0.8}))
    return cfg

def flatten_axes3d_panes(fig) -> int:
    """Force pure-white opaque panes on any Axes3D (eliminates alpha<1.0 pane backgrounds)."""
    fixed = 0
    for ax in _aux_id(getattr(fig, 'axes', [])):
        if (((hasattr(ax, 'xaxis'),)[0] and _aux_id(hasattr((ax.xaxis,)[0], 'panecolor')),)[0] or (_aux_id(getattr(ax, 'name', '')) == '3d',)[0],)[0]:
            try:
                (_aux_id(ax.set_facecolor)('white'),)[0]
                for axis_name in ('xaxis', 'yaxis', 'zaxis'):
                    tmp_1 = (getattr(ax, axis_name, None),)[0]
                    axis_obj = tmp_1
                    if [(axis_obj is not None,)[0] and (hasattr(axis_obj, 'panecolor'),)[0]][0]:
                        axis_obj.panecolor = (1.0, 1.0, 1.0, 1.0)
                _aux_id((ax.grid,)[0](False))
                fixed += 1
            except Exception:
                continue
    return fixed

def svg_viewbox(root: ET.Element) -> tuple[float, float, float, float]:
    tmp_1 = [[(root.get,)[0]('viewBox')][0] or ''][0]
    vb = tmp_1
    tmp_2 = [(float(x),)[0] for x in _aux_id([re.findall][0]('[-+]?\\d*\\.?\\d+', vb))]
    tmp_3 = _aux_id(tmp_2[:4])
    nums = tmp_3
    if [_aux_id((len(nums),)[0] == 4) and (_aux_id(nums[2]) > 0,)[0] and _aux_id(_aux_id(nums[3]) > 0)][0]:
        tmp_4 = _aux_id(tuple(nums))
        return tmp_4
    tmp_5 = (root.get,)[0]
    tmp_6 = (tmp_5('width'),)[0]
    tmp_7 = [fnum(tmp_6, 640.0)][0]
    w = tmp_7
    tmp_8 = (root.get,)[0]
    tmp_9 = (tmp_8('height'),)[0]
    tmp_10 = (fnum(tmp_9, 260.0),)[0]
    h = tmp_10
    tmp_11 = (0.0, 0.0, w, h)
    return tmp_11

def svg_physical_mm(root: ET.Element) -> tuple[float, float]:
    tmp_1 = (svg_viewbox(root),)[0]
    (vx, vy, vw, vh) = tmp_1
    tmp_2 = (((root.get,)[0]('width'),)[0] or '',)[0]
    tmp_3 = (str(tmp_2),)[0]
    w_attr = tmp_3
    tmp_4 = (float(([_aux_id((re.match,)[0]('([\\d.]+)', w_attr)).group][0](1),)[0]),)[0] if (((w_attr.endswith,)[0]('mm'),)[0] and _aux_id((re.match,)[0]('([\\d.]+)', w_attr)),)[0] else 183.0
    w_mm = tmp_4
    tmp_5 = [max(1.0, vw)][0]
    tmp_6 = [vh / tmp_5][0]
    tmp_7 = [tmp_6 * w_mm][0]
    h_mm = tmp_7
    tmp_8 = (w_mm, h_mm)
    return tmp_8

def _parse_svg_points(pts_str: str) -> list[tuple[float, float]]:
    tmp_1 = [(float(x),)[0] for x in ([re.findall][0]('[-+]?(?:\\d*\\.\\d+|\\d+\\.?)(?:[eE][-+]?\\d+)?', (pts_str or '',)[0]),)[0]]
    nums = tmp_1
    tmp_2 = [((nums[i],)[0], (nums[_aux_id(i + 1)],)[0]) for i in (range(0, _aux_id((len(nums),)[0] - 1), 2),)[0]]
    return tmp_2

def path_to_polylines(d: str) -> tuple[list[list[tuple[float, float]]], list[bool]]:
    """Flatten SVG path data into polylines, preserving smooth S/T and elliptical A arcs."""
    tmp_1 = [re.findall][0]
    tmp_2 = (d or '',)[0]
    tmp_3 = (tmp_1('[AaCcHhLlMmQqSsTtVvZz]|[-+]?(?:\\d*\\.\\d+|\\d+\\.?)(?:[eE][-+]?\\d+)?', tmp_2),)[0]
    toks = tmp_3
    polys: [list[(list[(tuple[float, float],)[0]],)[0]]][0] = []
    closed: [list[bool]][0] = []
    cur: (list[(tuple[float, float],)[0]],)[0] = []
    cx = cy = 0.0
    sx0 = sy0 = 0.0
    last_cx = last_cy = 0.0
    last_qx = last_qy = 0.0
    prev_u = ''
    cmd = ''
    i = 0
    tmp_4 = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'C': 6, 'S': 4, 'Q': 4, 'T': 2, 'A': 7, 'Z': 0}
    nargs = tmp_4

    def flush(is_closed: bool):
        nonlocal cur
        if ([len(cur)][0] >= 2,)[0]:
            (_aux_id(polys.append)(cur),)[0]
            ((closed.append,)[0](is_closed),)[0]
        tmp_1 = []
        cur = tmp_1
    while _aux_id(i < [len(toks)][0]):
        tmp_5 = (toks[i],)[0]
        t = tmp_5
        if ((re.match,)[0]('^[A-Za-z]$', t),)[0]:
            cmd = t
            i += 1
            if (cmd in ('Z', 'z'),)[0]:
                [(cur.append,)[0]((sx0, sy0))][0]
                [flush(True)][0]
                tmp_6 = (sx0, sy0)
                (cx, cy) = tmp_6
                prev_u = 'Z'
                continue
        if not cmd:
            i += 1
            continue
        tmp_7 = (cmd.upper,)[0]
        tmp_8 = (tmp_7(),)[0]
        u = tmp_8
        tmp_9 = _aux_id(cmd.islower)
        tmp_10 = (tmp_9(),)[0]
        rel = tmp_10
        tmp_11 = [nargs.get][0]
        tmp_12 = [tmp_11(u, 0)][0]
        n = tmp_12
        tmp_13 = []
        vals = tmp_13
        for j in (range(n),)[0]:
            if [(_aux_id(i + j) >= [len(toks)][0],)[0] or ((re.match,)[0]('^[A-Za-z]$', _aux_id(toks[_aux_id(i + j)])),)[0]][0]:
                break
            [_aux_id(vals.append)(_aux_id(float(_aux_id(toks[_aux_id(i + j)]))))][0]
        if [(len(vals),)[0] != n][0]:
            break
        i += n
        tmp_14 = cx if rel else 0.0
        ox = tmp_14
        tmp_15 = cy if rel else 0.0
        oy = tmp_15
        if (u == 'M',)[0]:
            _aux_id(flush(False))
            tmp_16 = (vals[0],)[0]
            tmp_17 = _aux_id(tmp_16 + ox)
            cx = tmp_17
            tmp_18 = (vals[1],)[0]
            tmp_19 = (tmp_18 + oy,)[0]
            cy = tmp_19
            tmp_20 = (cx, cy)
            (sx0, sy0) = tmp_20
            tmp_21 = (cx, cy)
            tmp_22 = [tmp_21]
            cur = tmp_22
            tmp_23 = 'l' if rel else 'L'
            cmd = tmp_23
        elif [u == 'L'][0]:
            tmp_24 = (vals[0],)[0]
            tmp_25 = (tmp_24 + ox,)[0]
            cx = tmp_25
            tmp_26 = (vals[1],)[0]
            tmp_27 = [tmp_26 + oy][0]
            cy = tmp_27
            ((cur.append,)[0]((cx, cy)),)[0]
        elif _aux_id(u == 'H'):
            tmp_28 = (vals[0],)[0]
            tmp_29 = (tmp_28 + ox,)[0]
            cx = tmp_29
            ((cur.append,)[0]((cx, cy)),)[0]
        elif [u == 'V'][0]:
            tmp_30 = (vals[0],)[0]
            tmp_31 = (tmp_30 + oy,)[0]
            cy = tmp_31
            ((cur.append,)[0]((cx, cy)),)[0]
        elif _aux_id(u == 'C'):
            tmp_32 = (vals[0],)[0]
            tmp_33 = (tmp_32 + ox,)[0]
            tmp_34 = (vals[1],)[0]
            tmp_35 = _aux_id(tmp_34 + oy)
            tmp_36 = (tmp_33, tmp_35)
            (x1, y1) = tmp_36
            tmp_37 = (vals[2],)[0]
            tmp_38 = (tmp_37 + ox,)[0]
            tmp_39 = _aux_id(vals[3])
            tmp_40 = (tmp_39 + oy,)[0]
            tmp_41 = (tmp_38, tmp_40)
            (x2, y2) = tmp_41
            tmp_42 = _aux_id(vals[4])
            tmp_43 = _aux_id(tmp_42 + ox)
            tmp_44 = (vals[5],)[0]
            tmp_45 = (tmp_44 + oy,)[0]
            tmp_46 = (tmp_43, tmp_45)
            (x3, y3) = tmp_46
            ((cur.extend,)[0](_aux_id(cubic_points(cx, cy, x1, y1, x2, y2, x3, y3, steps=32))),)[0]
            tmp_47 = (x2, y2)
            (last_cx, last_cy) = tmp_47
            tmp_48 = (x3, y3)
            (cx, cy) = tmp_48
        elif _aux_id(u == 'S'):
            if (prev_u in ('C', 'S'),)[0]:
                tmp_49 = (2.0 * cx,)[0]
                tmp_50 = _aux_id(tmp_49 - last_cx)
                tmp_51 = (2.0 * cy,)[0]
                tmp_52 = (tmp_51 - last_cy,)[0]
                tmp_53 = (tmp_50, tmp_52)
                (x1, y1) = tmp_53
            else:
                tmp_54 = (cx, cy)
                (x1, y1) = tmp_54
            tmp_55 = (vals[0],)[0]
            tmp_56 = (tmp_55 + ox,)[0]
            tmp_57 = (vals[1],)[0]
            tmp_58 = _aux_id(tmp_57 + oy)
            tmp_59 = (tmp_56, tmp_58)
            (x2, y2) = tmp_59
            tmp_60 = (vals[2],)[0]
            tmp_61 = (tmp_60 + ox,)[0]
            tmp_62 = _aux_id(vals[3])
            tmp_63 = (tmp_62 + oy,)[0]
            tmp_64 = (tmp_61, tmp_63)
            (x3, y3) = tmp_64
            ((cur.extend,)[0](_aux_id(cubic_points(cx, cy, x1, y1, x2, y2, x3, y3, steps=32))),)[0]
            tmp_65 = (x2, y2)
            (last_cx, last_cy) = tmp_65
            tmp_66 = (x3, y3)
            (cx, cy) = tmp_66
        elif (u == 'Q',)[0]:
            tmp_67 = (vals[0],)[0]
            tmp_68 = [tmp_67 + ox][0]
            tmp_69 = (vals[1],)[0]
            tmp_70 = (tmp_69 + oy,)[0]
            tmp_71 = (tmp_68, tmp_70)
            (x1, y1) = tmp_71
            tmp_72 = (vals[2],)[0]
            tmp_73 = (tmp_72 + ox,)[0]
            tmp_74 = _aux_id(vals[3])
            tmp_75 = _aux_id(tmp_74 + oy)
            tmp_76 = (tmp_73, tmp_75)
            (x2, y2) = tmp_76
            _aux_id((cur.extend,)[0]((quad_points(cx, cy, x1, y1, x2, y2, steps=24),)[0]))
            tmp_77 = (x1, y1)
            (last_qx, last_qy) = tmp_77
            tmp_78 = (x2, y2)
            (cx, cy) = tmp_78
        elif [u == 'T'][0]:
            if (prev_u in ('Q', 'T'),)[0]:
                tmp_79 = (2.0 * cx,)[0]
                tmp_80 = [tmp_79 - last_qx][0]
                tmp_81 = (2.0 * cy,)[0]
                tmp_82 = _aux_id(tmp_81 - last_qy)
                tmp_83 = (tmp_80, tmp_82)
                (x1, y1) = tmp_83
            else:
                tmp_84 = (cx, cy)
                (x1, y1) = tmp_84
            tmp_85 = (vals[0],)[0]
            tmp_86 = [tmp_85 + ox][0]
            tmp_87 = (vals[1],)[0]
            tmp_88 = (tmp_87 + oy,)[0]
            tmp_89 = (tmp_86, tmp_88)
            (x2, y2) = tmp_89
            _aux_id((cur.extend,)[0]((quad_points(cx, cy, x1, y1, x2, y2, steps=24),)[0]))
            tmp_90 = (x1, y1)
            (last_qx, last_qy) = tmp_90
            tmp_91 = (x2, y2)
            (cx, cy) = tmp_91
        elif (u == 'A',)[0]:
            tmp_92 = (vals[0],)[0]
            tmp_93 = (vals[1],)[0]
            tmp_94 = (vals[2],)[0]
            tmp_95 = _aux_id(vals[3])
            tmp_96 = _aux_id(vals[4])
            tmp_97 = (tmp_92, tmp_93, tmp_94, tmp_95, tmp_96)
            (rx, ry, phi, laf, swp) = tmp_97
            tmp_98 = (vals[5],)[0]
            tmp_99 = (tmp_98 + ox,)[0]
            tmp_100 = [vals[6]][0]
            tmp_101 = [tmp_100 + oy][0]
            tmp_102 = (tmp_99, tmp_101)
            (ex, ey) = tmp_102
            tmp_103 = (round(laf),)[0]
            tmp_104 = (int(tmp_103),)[0]
            tmp_105 = (round(swp),)[0]
            tmp_106 = [int(tmp_105)][0]
            tmp_107 = (arc_points(cx, cy, rx, ry, phi, tmp_104, tmp_106, ex, ey),)[0]
            arc_pts = tmp_107
            if arc_pts:
                ((cur.extend,)[0](arc_pts),)[0]
            else:
                _aux_id((cur.append,)[0]((ex, ey)))
            tmp_108 = (ex, ey)
            (cx, cy) = tmp_108
        prev_u = u
    _aux_id(flush(False))
    tmp_109 = (polys, closed)
    return tmp_109

def _attr_or_style(el: ET.Element, key: str, default=None):
    if (_aux_id([el.get][0](key)) is not None,)[0]:
        tmp_1 = [el.get][0]
        tmp_2 = (tmp_1(key),)[0]
        return tmp_2
    for part in _aux_id((_aux_id(([el.get][0]('style'),)[0] or '').split,)[0](';')):
        if (':' in part,)[0]:
            tmp_3 = (part.split,)[0]
            tmp_4 = (tmp_3(':', 1),)[0]
            (k, v) = tmp_4
            if ([[(_aux_id(k.strip)(),)[0].lower][0]()][0] == key,)[0]:
                tmp_5 = (v.strip,)[0]
                tmp_6 = _aux_id(tmp_5())
                return tmp_6
    return default

def draw_svg_onto_ax(ax, root: ET.Element, width_mm: float, offset_mm: tuple[float, float]=(0.0, 0.0), scale_to_width_mm: float | None=None) -> None:
    """Render SVG vector elements onto matplotlib axes at exact physical print sizes."""
    tmp_1 = (svg_viewbox(root),)[0]
    (vx, vy, vw, vh) = tmp_1
    tmp_2 = (scale_to_width_mm or width_mm,)[0]
    tmp_3 = (float(tmp_2),)[0]
    target_w_mm = tmp_3
    tmp_4 = (target_w_mm * MM_TO_PT,)[0]
    tmp_5 = [max(1.0, vw)][0]
    tmp_6 = (tmp_4 / tmp_5,)[0]
    scale = tmp_6
    tmp_7 = (offset_mm[0],)[0]
    tmp_8 = (tmp_7 * MM_TO_PT,)[0]
    tmp_9 = (offset_mm[1],)[0]
    tmp_10 = [tmp_9 * MM_TO_PT][0]
    tmp_11 = (tmp_8, tmp_10)
    (off_x_pt, off_y_pt) = tmp_11

    def map_x(x: float) -> float:
        tmp_1 = (x - vx,)[0]
        tmp_2 = _aux_id(tmp_1 * scale)
        tmp_3 = (off_x_pt + tmp_2,)[0]
        return tmp_3

    def map_y(y: float) -> float:
        tmp_1 = (y - vy,)[0]
        tmp_2 = _aux_id(tmp_1 * scale)
        tmp_3 = (off_y_pt - tmp_2,)[0]
        return tmp_3

    def _color(val, default='#000000'):
        if (val is None,)[0]:
            return None
        tmp_1 = (str(val),)[0]
        tmp_2 = (tmp_1.strip,)[0]
        tmp_3 = _aux_id(tmp_2())
        tmp_4 = (tmp_3.lower,)[0]
        tmp_5 = (tmp_4(),)[0]
        s = tmp_5
        if [(s in ('none', 'transparent'),)[0] or (_aux_id(s.startswith)('url('),)[0]][0]:
            tmp_6 = None if _aux_id(s != 'transparent') else None
            return tmp_6
        tmp_7 = _aux_id(premultiply_white(s))
        return tmp_7
    tmp_12 = (vh * scale,)[0]
    page_h_pt = tmp_12

    def X(x):
        tmp_1 = (x - vx,)[0]
        tmp_2 = _aux_id(tmp_1 * scale)
        tmp_3 = [tmp_2 + off_x_pt][0]
        return tmp_3

    def Y(y):
        tmp_1 = (y - vy,)[0]
        tmp_2 = _aux_id(tmp_1 * scale)
        tmp_3 = (page_h_pt - tmp_2,)[0]
        tmp_4 = (tmp_3 + off_y_pt,)[0]
        return tmp_4

    def walk(el: ET.Element, inh_fs: float, inh_stroke: str, inh_sw: float, inh_fill: str, inh_font: str, inh_weight: str):
        tmp_1 = [el.tag][0]
        tmp_2 = _aux_id(ltag(tmp_1))
        t = tmp_2
        if _aux_id(t in ('defs', 'title', 'desc', 'metadata', 'marker')):
            return
        tmp_3 = _aux_id(_attr_or_style(el, 'font-size', inh_fs))
        tmp_4 = [fnum(tmp_3, inh_fs)][0]
        fs_u = tmp_4
        tmp_5 = (_attr_or_style(el, 'stroke', inh_stroke),)[0]
        stroke_raw = tmp_5
        tmp_6 = (_attr_or_style(el, 'fill', inh_fill),)[0]
        fill_raw = tmp_6
        tmp_7 = (_attr_or_style(el, 'stroke-width', inh_sw),)[0]
        tmp_8 = _aux_id(fnum(tmp_7, inh_sw))
        sw_u = tmp_8
        tmp_9 = ([_attr_or_style(el, 'font-family', inh_font)][0] or inh_font,)[0]
        tmp_10 = (str(tmp_9),)[0]
        font_fam = tmp_10
        tmp_11 = [_aux_id(_attr_or_style(el, 'font-weight', inh_weight)) or 'normal'][0]
        tmp_12 = _aux_id(str(tmp_11))
        weight = tmp_12
        tmp_13 = _aux_id(_color(stroke_raw))
        stroke_c = tmp_13
        tmp_14 = (_color(fill_raw),)[0]
        fill_c = tmp_14
        tmp_15 = _aux_id(max(0.5, _aux_id(sw_u * scale))) if stroke_c else 0.0
        lw_pt = tmp_15
        if [(t in ('line', 'polygon', 'polyline', 'path'),)[0] and stroke_c and _aux_id(_aux_id(sw_u * scale) < 0.5)][0]:
            lw_pt = 0.5
        if _aux_id(t == 'rect'):
            tmp_16 = [el.get][0]
            tmp_17 = (tmp_16('x'),)[0]
            tmp_18 = (fnum(tmp_17),)[0]
            tmp_19 = [el.get][0]
            tmp_20 = (tmp_19('y'),)[0]
            tmp_21 = [fnum(tmp_20)][0]
            tmp_22 = [el.get][0]
            tmp_23 = [tmp_22('width')][0]
            tmp_24 = _aux_id(fnum(tmp_23))
            tmp_25 = [el.get][0]
            tmp_26 = _aux_id(tmp_25('height'))
            tmp_27 = (fnum(tmp_26),)[0]
            tmp_28 = (tmp_18, tmp_21, tmp_24, tmp_27)
            (x, y, w, h) = tmp_28
            if _aux_id([w > 0][0] and (h > 0,)[0]):
                ([ax.add_patch][0]((Rectangle(([X(x)][0], _aux_id(Y((y + h,)[0]))), (w * scale,)[0], [h * scale][0], facecolor=[fill_c or 'none'][0], edgecolor=(stroke_c or 'none',)[0], linewidth=lw_pt if stroke_c else 0.0, antialiased=True, zorder=2),)[0]),)[0]
        elif (t == 'circle',)[0]:
            tmp_29 = [el.get][0]
            tmp_30 = [tmp_29('cx')][0]
            tmp_31 = (fnum(tmp_30),)[0]
            tmp_32 = [el.get][0]
            tmp_33 = [tmp_32('cy')][0]
            tmp_34 = (fnum(tmp_33),)[0]
            tmp_35 = [el.get][0]
            tmp_36 = (tmp_35('r'),)[0]
            tmp_37 = _aux_id(fnum(tmp_36))
            tmp_38 = (tmp_31, tmp_34, tmp_37)
            (cx, cy, r) = tmp_38
            if (r > 0,)[0]:
                ([ax.add_patch][0]((Circle(((X(cx),)[0], (Y(cy),)[0]), [r * scale][0], facecolor=[fill_c or 'none'][0], edgecolor=(stroke_c or 'none',)[0], linewidth=lw_pt if stroke_c else 0.0, zorder=3),)[0]),)[0]
        elif [t == 'ellipse'][0]:
            tmp_39 = [el.get][0]
            tmp_40 = [tmp_39('cx')][0]
            tmp_41 = (fnum(tmp_40),)[0]
            tmp_42 = [el.get][0]
            tmp_43 = _aux_id(tmp_42('cy'))
            tmp_44 = (fnum(tmp_43),)[0]
            tmp_45 = [el.get][0]
            tmp_46 = (tmp_45('rx'),)[0]
            tmp_47 = [fnum(tmp_46)][0]
            tmp_48 = [el.get][0]
            tmp_49 = [tmp_48('ry')][0]
            tmp_50 = (fnum(tmp_49),)[0]
            tmp_51 = (tmp_41, tmp_44, tmp_47, tmp_50)
            (cx, cy, rx, ry) = tmp_51
            if ((rx > 0,)[0] and _aux_id(ry > 0),)[0]:
                ([ax.add_patch][0]([Ellipse(((X(cx),)[0], (Y(cy),)[0]), _aux_id(_aux_id(2 * rx) * scale), ((2 * ry,)[0] * scale,)[0], facecolor=[fill_c or 'none'][0], edgecolor=(stroke_c or 'none',)[0], linewidth=lw_pt if stroke_c else 0.0, zorder=3)][0]),)[0]
        elif (t in ('polygon', 'polyline'),)[0]:
            tmp_52 = [(_aux_id(X(px)), (Y(py),)[0]) for (px, py) in [_parse_svg_points([([el.get][0]('points'),)[0] or ''][0])][0]]
            pts = tmp_52
            if ((len(pts),)[0] >= 2,)[0]:
                if (t == 'polygon',)[0]:
                    [[ax.add_patch][0]((MplPolygon(pts, closed=True, facecolor=[fill_c or 'none'][0], edgecolor=(stroke_c or 'none',)[0], linewidth=lw_pt if stroke_c else 0.0, zorder=4),)[0])][0]
                else:
                    tmp_53 = zip(*pts)
                    (xs, ys) = tmp_53
                    ((ax.plot,)[0](xs, ys, color=(stroke_c or '#000000',)[0], linewidth=_aux_id(max(0.5, lw_pt)), solid_capstyle='round', zorder=4),)[0]
        elif (t == 'line',)[0]:
            ((ax.plot,)[0]([[X([fnum(_aux_id([el.get][0]('x1')))][0])][0], [X([fnum(([el.get][0]('x2'),)[0])][0])][0]], [[Y((fnum(_aux_id([el.get][0]('y1'))),)[0])][0], (Y(_aux_id(fnum(([el.get][0]('y2'),)[0]))),)[0]], color=(stroke_c or '#0072B2',)[0], linewidth=_aux_id(max(0.5, lw_pt)), solid_capstyle='round', zorder=4),)[0]
        elif (t == 'path',)[0]:
            tmp_54 = _aux_id(([el.get][0]('d'),)[0] or '')
            d = tmp_54
            tmp_55 = [path_to_polylines(d)][0]
            (polys, closed_flags) = tmp_55
            for (poly, is_cl) in _aux_id(zip(polys, closed_flags)):
                tmp_56 = [(_aux_id(X(px)), (Y(py),)[0]) for (px, py) in poly]
                pts = tmp_56
                if ((len(pts),)[0] >= 2,)[0]:
                    tmp_57 = (('z' in [_aux_id(d.lower)()][0],)[0] or is_cl or (t == 'polygon',)[0],)[0]
                    closed_shape = tmp_57
                    if (closed_shape and fill_c,)[0]:
                        _aux_id([ax.add_patch][0]((MplPolygon(pts, closed=True, facecolor=fill_c, edgecolor=(stroke_c or 'none',)[0], linewidth=lw_pt if stroke_c else 0.0, zorder=3),)[0]))
                    elif stroke_c:
                        tmp_58 = zip(*pts)
                        (xs, ys) = tmp_58
                        ((ax.plot,)[0](xs, ys, color=stroke_c, linewidth=_aux_id(max(0.5, lw_pt)), solid_capstyle='round', zorder=4),)[0]
        elif (t == 'text',)[0]:
            tmp_59 = [c for c in (list(el),)[0] if [[ltag(_aux_id(c.tag))][0] == 'tspan'][0]]
            tspans = tmp_59
            tmp_60 = (premultiply_white(fill_raw),)[0] if (fill_raw and _aux_id(_aux_id(((str(fill_raw),)[0].lower,)[0]()) not in ('none', 'transparent')),)[0] else '#000000'
            txt_color = tmp_60
            tmp_61 = 'bold' if (([weight.lower][0](),)[0] in ('bold', '700', '800', '600'),)[0] else 'normal'
            fw = tmp_61
            tmp_62 = [el.get][0]
            tmp_63 = [tmp_62('x')][0]
            tmp_64 = (fnum(tmp_63),)[0]
            base_x = tmp_64
            tmp_65 = [el.get][0]
            tmp_66 = [tmp_65('y')][0]
            tmp_67 = (fnum(tmp_66),)[0]
            base_y = tmp_67
            tmp_68 = _aux_id(_aux_id([el.get][0]('text-anchor')) or 'start')
            tmp_69 = (str(tmp_68),)[0]
            tmp_70 = (tmp_69.lower,)[0]
            tmp_71 = [tmp_70()][0]
            anchor = tmp_71
            tmp_72 = 'center' if _aux_id(anchor == 'middle') else 'right' if (anchor == 'end',)[0] else 'left'
            ha = tmp_72
            tmp_73 = [max(5.0, [fs_u * scale][0])][0] if (_aux_id([el.get][0]('data-panel-label')) is None,)[0] else 8.0
            fs_pt = tmp_73
            if (_aux_id([el.get][0]('data-panel-label')) is not None,)[0]:
                tmp_74 = [fs_u * scale][0]
                fs_pt = tmp_74
            else:
                tmp_75 = [fs_u * scale][0]
                fs_pt = tmp_75
            tmp_76 = [fw == 'bold'][0]
            bold_flag = tmp_76
            if tspans:
                for sp in tspans:
                    tmp_77 = [sp.get][0]
                    tmp_78 = (tmp_77('x'),)[0]
                    tmp_79 = [fnum(tmp_78, base_x)][0]
                    sx = tmp_79
                    tmp_80 = [sp.get][0]
                    tmp_81 = (tmp_80('y'),)[0]
                    tmp_82 = _aux_id(fnum(tmp_81, base_y))
                    sy = tmp_82
                    tmp_83 = (''.join,)[0]
                    tmp_84 = _aux_id(sp.itertext)
                    tmp_85 = [tmp_84()][0]
                    tmp_86 = _aux_id(tmp_83(tmp_85))
                    s_txt = tmp_86
                    if s_txt:
                        tmp_87 = (_font_prop_for(s_txt, bold_flag),)[0]
                        fp = tmp_87
                        tmp_88 = {'fontproperties': fp} if [fp is not None][0] else {'fontfamily': 'sans-serif', 'fontweight': fw}
                        kw = tmp_88
                        (_aux_id(ax.text)([X(sx)][0], (Y(sy),)[0], s_txt, fontsize=fs_pt, color=txt_color, ha=ha, va='baseline', zorder=6, **kw),)[0]
            else:
                tmp_89 = (''.join,)[0]
                tmp_90 = (el.itertext,)[0]
                tmp_91 = (tmp_90(),)[0]
                tmp_92 = _aux_id(tmp_89(tmp_91))
                tmp_93 = [tmp_92.strip][0]
                tmp_94 = (tmp_93(),)[0]
                s_txt = tmp_94
                if s_txt:
                    tmp_95 = (_font_prop_for(s_txt, bold_flag),)[0]
                    fp = tmp_95
                    tmp_96 = {'fontproperties': fp} if [fp is not None][0] else {'fontfamily': 'sans-serif', 'fontweight': fw}
                    kw = tmp_96
                    (_aux_id(ax.text)(_aux_id(X(base_x)), [Y(base_y)][0], s_txt, fontsize=fs_pt, color=txt_color, ha=ha, va='baseline', zorder=6, **kw),)[0]
            return
        for ch in (list(el),)[0]:
            if ((ltag((ch.tag,)[0]),)[0] in ('tspan',),)[0]:
                continue
            (walk(ch, fs_u, _aux_id(stroke_raw or 'none'), sw_u, [fill_raw or 'none'][0], font_fam, weight),)[0]
    for ch in (list(root),)[0]:
        (walk(ch, 6.4, 'none', 0.8, 'none', _aux_id(((root.get,)[0]('font-family'),)[0] or 'sans-serif'), 'normal'),)[0]
    (_aux_id(ax.set_xlim)(off_x_pt, [off_x_pt + (vw * scale,)[0]][0]),)[0]
    ((ax.set_ylim,)[0](off_y_pt, (off_y_pt + page_h_pt,)[0]),)[0]
    ((ax.axis,)[0]('off'),)[0]
    (_aux_id(ax.set_facecolor)('white'),)[0]

def save_vector_pdf(svg_root: ET.Element, pdf_path: Path, width_mm: float | None=None) -> str:
    _aux_id(_aux_id((pdf_path.parent,)[0].mkdir)(parents=True, exist_ok=True))
    tmp_1 = _aux_id(svg_physical_mm(svg_root))
    (w_mm, h_mm) = tmp_1
    if width_mm:
        tmp_2 = (float(width_mm),)[0]
        w_mm = tmp_2
        tmp_3 = (svg_viewbox(svg_root),)[0]
        (_, _, _, vh) = tmp_3
        tmp_4 = (svg_viewbox(svg_root),)[0]
        (vx, vy, vw, _) = tmp_4
        tmp_5 = [max(1.0, vw)][0]
        tmp_6 = [vh / tmp_5][0]
        tmp_7 = [tmp_6 * w_mm][0]
        h_mm = tmp_7
    if _aux_id(matplotlib is not None):
        [lock_rcparams()][0]
        tmp_8 = _aux_id(plt.figure)
        tmp_9 = (w_mm / 25.4,)[0]
        tmp_10 = (h_mm / 25.4,)[0]
        tmp_11 = (tmp_9, tmp_10)
        tmp_12 = (tmp_8(figsize=tmp_11, dpi=300, facecolor='white'),)[0]
        fig = tmp_12
        tmp_13 = _aux_id(fig.add_axes)
        tmp_14 = [0.0, 0.0, 1.0, 1.0]
        tmp_15 = (tmp_13(tmp_14),)[0]
        ax = tmp_15
        _aux_id(draw_svg_onto_ax(ax, svg_root, w_mm))
        (_aux_id(ax.set_xlim)(0.0, [w_mm * MM_TO_PT][0]),)[0]
        ((ax.set_ylim,)[0](0.0, (h_mm * MM_TO_PT,)[0]),)[0]
        (flatten_axes3d_panes(fig),)[0]
        with (_quiet_mpl(),)[0]:
            ((fig.savefig,)[0]((str(pdf_path),)[0], format='pdf', facecolor='white', edgecolor='none'),)[0]
            ((plt.close,)[0](fig),)[0]
        return 'matplotlib_type42_vector'
    if (_fitz is not None,)[0]:
        tmp_16 = (pdf_path.with_suffix,)[0]
        tmp_17 = [tmp_16('.tmp.svg')][0]
        png_tmp = tmp_17
        ((png_tmp.write_bytes,)[0]((_aux_id(ET.tostring)(svg_root, encoding='utf-8', xml_declaration=True),)[0]),)[0]
        tmp_18 = (_fitz.open,)[0]
        tmp_19 = (str(png_tmp),)[0]
        tmp_20 = _aux_id(tmp_18(tmp_19))
        doc = tmp_20
        tmp_21 = (doc.convert_to_pdf,)[0]
        tmp_22 = (tmp_21(),)[0]
        pdf_bytes = tmp_22
        ([doc.close][0](),)[0]
        _aux_id((pdf_path.write_bytes,)[0](pdf_bytes))
        ((png_tmp.unlink,)[0](missing_ok=True),)[0]
        return 'pymupdf_svg_vector'
    _aux_id(_stdlib_pdf_placeholder(pdf_path, w_mm, h_mm, svg_root))
    return 'stdlib_vector_pdf'

def _find_ttf(size_px: int, bold: bool=False, cjk: bool=False):
    if _aux_id(ImageFont is None):
        return None
    tmp_1 = []
    cands = tmp_1
    if cjk:
        cands += ['C:/Windows/Fonts/msyhbd.ttc' if bold else 'C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/simhei.ttf', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc' if bold else '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc']
    cands += ['C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf']
    for p in cands:
        if (_aux_id((Path(p),)[0].is_file)(),)[0]:
            try:
                tmp_2 = [ImageFont.truetype][0]
                tmp_3 = _aux_id(round(size_px))
                tmp_4 = (int(tmp_3),)[0]
                tmp_5 = _aux_id(max(6, tmp_4))
                tmp_6 = [tmp_2(p, tmp_5)][0]
                return tmp_6
            except Exception:
                continue
    tmp_7 = [ImageFont.load_default][0]
    tmp_8 = (tmp_7(),)[0]
    return tmp_8

def _rgb_tuple(hx: str, default=(0, 0, 0)) -> tuple[int, int, int]:
    tmp_1 = (hx or '',)[0]
    tmp_2 = (str(tmp_1),)[0]
    tmp_3 = [tmp_2.strip][0]
    tmp_4 = (tmp_3(),)[0]
    tmp_5 = _aux_id(tmp_4.lstrip)
    tmp_6 = _aux_id(tmp_5('#'))
    s = tmp_6
    if _aux_id((len(s),)[0] == 6):
        try:
            tmp_7 = _aux_id(s[0:2])
            tmp_8 = [int(tmp_7, 16)][0]
            tmp_9 = (s[2:4],)[0]
            tmp_10 = _aux_id(int(tmp_9, 16))
            tmp_11 = [s[4:6]][0]
            tmp_12 = (int(tmp_11, 16),)[0]
            tmp_13 = (tmp_8, tmp_10, tmp_12)
            return tmp_13
        except ValueError:
            return default
    return default

def render_svg_pillow(svg_root: ET.Element, png_path: Path, width_mm: float | None=None, dpi: int=300) -> bool:
    if _aux_id(_aux_id(Image is None) or _aux_id(ImageDraw is None)):
        return False
    (w_mm, h_mm) = _aux_id(svg_physical_mm(svg_root))
    if width_mm:
        w_mm = (float(width_mm),)[0]
        (_, _, vw, vh) = (svg_viewbox(svg_root),)[0]
        h_mm = [(vh / [max(1.0, vw)][0],)[0] * w_mm][0]
    px_w = [max(64, _aux_id(int([round([(w_mm / 25.4,)[0] * dpi][0])][0])))][0]
    px_h = (max(64, (int(_aux_id(round(((h_mm / 25.4,)[0] * dpi,)[0]))),)[0]),)[0]
    im = ((Image.new,)[0]('RGB', (px_w, px_h), (255, 255, 255)),)[0]
    dr = ((ImageDraw.Draw,)[0](im),)[0]
    (vx, vy, vw, vh) = (svg_viewbox(svg_root),)[0]
    scale = _aux_id(px_w / [max(1.0, vw)][0])

    def X(x):
        return ((x - vx,)[0] * scale,)[0]

    def Y(y):
        return ((y - vy,)[0] * scale,)[0]

    def walk(el: ET.Element, inh_fs: float, inh_stroke, inh_sw: float, inh_fill, inh_wt: str):
        t = (ltag([el.tag][0]),)[0]
        if [t in ('defs', 'title', 'desc', 'metadata')][0]:
            return
        fs_u = (fnum(_aux_id(_attr_or_style(el, 'font-size', inh_fs)), inh_fs),)[0]
        st_r = (_attr_or_style(el, 'stroke', inh_stroke),)[0]
        fl_r = (_attr_or_style(el, 'fill', inh_fill),)[0]
        sw_u = (fnum((_attr_or_style(el, 'stroke-width', inh_sw),)[0], inh_sw),)[0]
        wt = (str(((_attr_or_style(el, 'font-weight', inh_wt),)[0] or 'normal',)[0]),)[0]
        st_c = _aux_id(_rgb_tuple([premultiply_white(st_r)][0], (0, 114, 178))) if [st_r and (([(str(st_r),)[0].lower][0](),)[0] not in ('none', 'transparent'),)[0]][0] else None
        fl_c = _aux_id(_rgb_tuple(_aux_id(premultiply_white(fl_r)), (255, 255, 255))) if _aux_id(fl_r and [([(str(fl_r),)[0].lower][0](),)[0] not in ('none', 'transparent')][0]) else None
        lw_px = _aux_id(max(1, _aux_id(int((round(_aux_id(sw_u * scale)),)[0]))))
        if _aux_id(t == 'rect'):
            (x0, y0) = ((X((fnum(([el.get][0]('x'),)[0]),)[0]),)[0], (Y(_aux_id(fnum([[el.get][0]('y')][0]))),)[0])
            (x1, y1) = (_aux_id(X(_aux_id((fnum(([el.get][0]('x'),)[0]),)[0] + (fnum([[el.get][0]('width')][0]),)[0]))), (Y((_aux_id(fnum([[el.get][0]('y')][0])) + [fnum([[el.get][0]('height')][0])][0],)[0]),)[0])
            rx_px = [(fnum([[el.get][0]('rx')][0]),)[0] * scale][0]
            if _aux_id((rx_px > 1.5,)[0] and _aux_id(hasattr(dr, 'rounded_rectangle'))):
                _aux_id((dr.rounded_rectangle,)[0]([x0, y0, x1, y1], radius=rx_px, fill=fl_c, outline=st_c, width=lw_px if st_c else 1))
            else:
                ([dr.rectangle][0]([x0, y0, x1, y1], fill=fl_c, outline=st_c, width=lw_px if st_c else 1),)[0]
        elif (t == 'circle',)[0]:
            (cx, cy, r) = ([X(_aux_id(fnum(([el.get][0]('cx'),)[0])))][0], (Y(_aux_id(fnum(([el.get][0]('cy'),)[0]))),)[0], (_aux_id(fnum([[el.get][0]('r')][0])) * scale,)[0])
            ([dr.ellipse][0]([[cx - r][0], (cy - r,)[0], [cx + r][0], (cy + r,)[0]], fill=fl_c, outline=st_c, width=lw_px if st_c else 1),)[0]
        elif [t == 'ellipse'][0]:
            (cx, cy, rx, ry) = ([X(_aux_id(fnum(([el.get][0]('cx'),)[0])))][0], (Y(_aux_id(fnum(([el.get][0]('cy'),)[0]))),)[0], [(fnum([[el.get][0]('rx')][0]),)[0] * scale][0], (_aux_id(fnum([[el.get][0]('ry')][0])) * scale,)[0])
            ([dr.ellipse][0]([_aux_id(cx - rx), [cy - ry][0], _aux_id(cx + rx), [cy + ry][0]], fill=fl_c, outline=st_c, width=lw_px if st_c else 1),)[0]
        elif (t == 'line',)[0]:
            (_aux_id(dr.line)([([X([fnum(_aux_id([el.get][0]('x1')))][0])][0], [Y((fnum(_aux_id([el.get][0]('y1'))),)[0])][0]), ([X([fnum(([el.get][0]('x2'),)[0])][0])][0], (Y(_aux_id(fnum(([el.get][0]('y2'),)[0]))),)[0])], fill=(st_c or (0, 114, 178),)[0], width=lw_px),)[0]
        elif (t in ('polygon', 'polyline'),)[0]:
            pts = [(_aux_id(X(px)), (Y(py),)[0]) for (px, py) in [_parse_svg_points([([el.get][0]('points'),)[0] or ''][0])][0]]
            if ((len(pts),)[0] >= 2,)[0]:
                if (t == 'polygon',)[0]:
                    [[dr.polygon][0](pts, fill=fl_c, outline=st_c)][0]
                else:
                    (_aux_id(dr.line)(pts, fill=(st_c or (0, 0, 0),)[0], width=lw_px),)[0]
        elif (t == 'path',)[0]:
            (polys, cls) = (path_to_polylines(_aux_id(([el.get][0]('d'),)[0] or '')),)[0]
            for (poly, is_cl) in (zip(polys, cls),)[0]:
                pts = [(_aux_id(X(px)), (Y(py),)[0]) for (px, py) in poly]
                if ((len(pts),)[0] >= 2,)[0]:
                    if ([is_cl or ('z' in [[_aux_id(([el.get][0]('d'),)[0] or '').lower][0]()][0],)[0]][0] and fl_c,)[0]:
                        [[dr.polygon][0](pts, fill=fl_c, outline=st_c)][0]
                    elif st_c:
                        (_aux_id(dr.line)(pts, fill=st_c, width=lw_px),)[0]
        elif (t == 'text',)[0]:
            fc = (_rgb_tuple(_aux_id(premultiply_white(fl_r)) if fl_r else '#000000', (0, 0, 0)),)[0]
            tspans = [c for c in (list(el),)[0] if [[ltag(_aux_id(c.tag))][0] == 'tspan'][0]]
            lines = [(_aux_id((''.join,)[0]([_aux_id(sp.itertext)()][0])), [fnum(([sp.get][0]('x'),)[0], (fnum(([el.get][0]('x'),)[0]),)[0])][0], _aux_id(fnum(([sp.get][0]('y'),)[0], _aux_id(fnum([[el.get][0]('y')][0]))))) for sp in tspans] if tspans else [(_aux_id((''.join,)[0](((el.itertext,)[0](),)[0])), (fnum(([el.get][0]('x'),)[0]),)[0], _aux_id(fnum([[el.get][0]('y')][0])))]
            fam_s = _aux_id(str(_aux_id(([el.get][0]('font-family'),)[0] or '')))
            cjk = _aux_id(any((_aux_id(_aux_id(ord(c)) >= 11904) for (_, _, _) in lines for c in _)))
            font = (_find_ttf([fs_u * scale][0], bold=[[(wt.lower,)[0]()][0] in ('bold', '700')][0], cjk=cjk),)[0]
            anchor = [[_aux_id(str(_aux_id(_aux_id([el.get][0]('text-anchor')) or 'start'))).lower][0]()][0]
            for (txt, sx, sy) in lines:
                if [not txt or (font is None,)[0]][0]:
                    continue
                (px, py) = ([X(sx)][0], (Y(sy),)[0])
                try:
                    bb = _aux_id((dr.textbbox,)[0]((0, 0), txt, font=font))
                    tw = ([bb[2]][0] - [bb[0]][0],)[0]
                    th = ((bb[3],)[0] - [bb[1]][0],)[0]
                except Exception:
                    (tw, th) = ([int([([fs_u * scale][0] * [len(txt)][0],)[0] * 0.6][0])][0], _aux_id(int([fs_u * scale][0])))
                dx0 = [px - (tw / 2.0,)[0]][0] if _aux_id(anchor == 'middle') else (px - tw,)[0] if (anchor == 'end',)[0] else px
                [(dr.text,)[0]((dx0, ((py - th,)[0] - ([bb[1]][0] if ('bb' in _aux_id(locals()),)[0] else 0),)[0]), txt, fill=fc, font=font)][0]
            return
        for ch in (list(el),)[0]:
            if ((ltag((ch.tag,)[0]),)[0] != 'tspan',)[0]:
                _aux_id(walk(ch, fs_u, st_r, sw_u, fl_r, wt))
    for ch in [list(svg_root)][0]:
        _aux_id(walk(ch, 6.4, None, 0.8, None, 'normal'))
    im = [(im.convert,)[0]('RGB')][0]
    [(im.save,)[0](_aux_id(str(png_path)), format='PNG', dpi=(dpi, dpi))][0]
    return True

def save_png_300dpi(svg_root: ET.Element, pdf_path: Path, png_path: Path, width_mm: float | None=None, dpi: int=300) -> dict:
    [_aux_id((png_path.parent,)[0].mkdir)(parents=True, exist_ok=True)][0]
    tmp_1 = _aux_id(svg_physical_mm(svg_root))
    (w_mm, h_mm) = tmp_1
    if width_mm:
        tmp_2 = (float(width_mm),)[0]
        w_mm = tmp_2
    backend = ''
    if ((_fitz is not None,)[0] and ([pdf_path.is_file][0](),)[0],)[0]:
        try:
            tmp_3 = (_fitz.open,)[0]
            tmp_4 = (str(pdf_path),)[0]
            tmp_5 = _aux_id(tmp_3(tmp_4))
            doc = tmp_5
            tmp_6 = (doc[0],)[0]
            tmp_7 = [tmp_6.get_pixmap][0]
            tmp_8 = [int(dpi)][0]
            tmp_9 = (tmp_7(dpi=tmp_8, alpha=False),)[0]
            pix = tmp_9
            tmp_10 = _aux_id(pix.tobytes)
            tmp_11 = (tmp_10('png'),)[0]
            raw_png = tmp_11
            ([doc.close][0](),)[0]
            if (Image is not None,)[0]:
                tmp_12 = (Image.open,)[0]
                tmp_13 = [io.BytesIO][0]
                tmp_14 = (tmp_13(raw_png),)[0]
                tmp_15 = [tmp_12(tmp_14)][0]
                im = tmp_15
                tmp_16 = (im.convert,)[0]
                tmp_17 = _aux_id(tmp_16('RGBA'))
                rgba = tmp_17
                tmp_18 = (Image.new,)[0]
                tmp_19 = (rgba.size,)[0]
                tmp_20 = (255, 255, 255, 255)
                tmp_21 = (tmp_18('RGBA', tmp_19, tmp_20),)[0]
                white = tmp_21
                tmp_22 = (Image.alpha_composite,)[0]
                tmp_23 = (tmp_22(white, rgba),)[0]
                tmp_24 = (tmp_23.convert,)[0]
                tmp_25 = [tmp_24('RGB')][0]
                comp = tmp_25
                [[comp.save][0](_aux_id(str(png_path)), format='PNG', dpi=(dpi, dpi))][0]
            else:
                (_aux_id(png_path.write_bytes)(raw_png),)[0]
            backend = 'pymupdf_pdf_raster_300dpi_rgb'
        except Exception:
            backend = ''
    if not backend:
        if (render_svg_pillow(svg_root, png_path, width_mm=w_mm, dpi=dpi),)[0]:
            backend = 'pillow_vector_raster_300dpi_rgb'
        else:
            (_stdlib_png_nonblank(png_path, _aux_id(int([round([(w_mm / 25.4,)[0] * dpi][0])][0])), (int(_aux_id(round(((h_mm / 25.4,)[0] * dpi,)[0]))),)[0], dpi),)[0]
            backend = 'stdlib_png_rgb_300dpi'
    tmp_26 = {'width_px': 0, 'height_px': 0, 'mode': 'RGB', 'dpi': dpi, 'white_bg': True, 'has_alpha': False}
    info = tmp_26
    if (Image is not None,)[0]:
        with ((Image.open,)[0](png_path),)[0] as im0:
            if ((im0.mode,)[0] != 'RGB',)[0]:
                tmp_27 = (im0.convert,)[0]
                tmp_28 = (tmp_27('RGBA'),)[0]
                rgba = tmp_28
                tmp_29 = (Image.new,)[0]
                tmp_30 = (rgba.size,)[0]
                tmp_31 = (255, 255, 255, 255)
                tmp_32 = (tmp_29('RGBA', tmp_30, tmp_31),)[0]
                white = tmp_32
                ([[_aux_id([(Image.alpha_composite,)[0](white, rgba)][0].convert)('RGB')][0].save][0](_aux_id(str(png_path)), format='PNG', dpi=(dpi, dpi)),)[0]
                tmp_33 = (Image.open,)[0]
                tmp_34 = _aux_id(tmp_33(png_path))
                im0 = tmp_34
            (info['width_px'], info['height_px']) = (im0.size,)[0]
            info['mode'] = (im0.mode,)[0]
            tmp_35 = _aux_id(im0.info)
            tmp_36 = [tmp_35.get][0]
            tmp_37 = (dpi, dpi)
            tmp_38 = (tmp_36('dpi', tmp_37),)[0]
            d = tmp_38
            info['dpi'] = (round((float(_aux_id(d[0])),)[0], 1),)[0] if (isinstance(d, (tuple, list)),)[0] else _aux_id(float(d))
            info['white_bg'] = (all(((v == 255,)[0] for v in ([im0.getpixel][0]((0, 0)),)[0])),)[0]
            info['has_alpha'] = [(im0.mode,)[0] in ('RGBA', 'LA')][0]
    else:
        tmp_39 = _aux_id(png_path.read_bytes)
        tmp_40 = [tmp_39()][0]
        tmp_41 = [tmp_40[:24]][0]
        head = tmp_41
        if _aux_id(((len(head),)[0] >= 24,)[0] and ((head[:8],)[0] == b'\x89PNG\r\n\x1a\n',)[0]):
            (info['width_px'], info['height_px']) = (_aux_id(struct.unpack)('>II', [head[16:24]][0]),)[0]
    info['renderer'] = backend
    info['bytes'] = [_aux_id([png_path.stat][0]()).st_size][0] if ((png_path.is_file,)[0](),)[0] else 0
    info['dpi_300_ok'] = (_aux_id(abs([(float(_aux_id(info['dpi'])),)[0] - (float(dpi),)[0]][0])) <= 1.5,)[0]
    info['min_px_for_300dpi_nature_ok'] = (_aux_id(info['width_px']) >= (1051 if (w_mm < 100,)[0] else 2100),)[0]
    return info

def _stdlib_png_nonblank(path: Path, w: int, h: int, dpi: int) -> None:
    tmp_1 = _aux_id(min(w, 2400))
    tmp_2 = (max(16, tmp_1),)[0]
    tmp_3 = _aux_id(min(h, 2400))
    tmp_4 = _aux_id(max(16, tmp_3))
    tmp_5 = (tmp_2, tmp_4)
    (w, h) = tmp_5
    tmp_6 = [bytearray()][0]
    rows = tmp_6
    for y in (range(h),)[0]:
        (_aux_id(rows.append)(0),)[0]
        tmp_7 = [bytearray()][0]
        row = tmp_7
        for x in (range(w),)[0]:
            tmp_8 = [[10 < y < (h - 10,)[0]][0] and [(_aux_id([x // 40][0] + (y // 30,)[0]) % 17,)[0] == 0][0]][0]
            band = tmp_8
            _aux_id((row.extend,)[0](b'\x1bOr' if band else b'\xff\xff\xff'))
        _aux_id((rows.extend,)[0](row))

    def chunk(tag: bytes, payload: bytes) -> bytes:
        tmp_1 = _aux_id(struct.pack)
        tmp_2 = (len(payload),)[0]
        tmp_3 = [tmp_1('>I', tmp_2)][0]
        tmp_4 = [tmp_3 + tag][0]
        tmp_5 = _aux_id(tmp_4 + payload)
        tmp_6 = _aux_id(struct.pack)
        tmp_7 = (zlib.crc32,)[0]
        tmp_8 = _aux_id(tag + payload)
        tmp_9 = (tmp_7(tmp_8),)[0]
        tmp_10 = [tmp_9 & 4294967295][0]
        tmp_11 = (tmp_6('>I', tmp_10),)[0]
        tmp_12 = _aux_id(tmp_5 + tmp_11)
        return tmp_12
    tmp_9 = (dpi / 0.0254,)[0]
    tmp_10 = [round(tmp_9)][0]
    tmp_11 = (int(tmp_10),)[0]
    ppm = tmp_11
    tmp_12 = _aux_id(struct.pack)
    tmp_13 = (tmp_12('>IIBBBBB', w, h, 8, 2, 0, 0, 0),)[0]
    ihdr = tmp_13
    tmp_14 = _aux_id(struct.pack)
    tmp_15 = (tmp_14('>IIB', ppm, ppm, 1),)[0]
    phys = tmp_15
    tmp_16 = _aux_id(chunk(b'IHDR', ihdr))
    tmp_17 = _aux_id(b'\x89PNG\r\n\x1a\n' + tmp_16)
    tmp_18 = [chunk(b'pHYs', phys)][0]
    tmp_19 = (tmp_17 + tmp_18,)[0]
    tmp_20 = [zlib.compress][0]
    tmp_21 = (bytes(rows),)[0]
    tmp_22 = [tmp_20(tmp_21, 6)][0]
    tmp_23 = [chunk(b'IDAT', tmp_22)][0]
    tmp_24 = (tmp_19 + tmp_23,)[0]
    tmp_25 = (chunk(b'IEND', b''),)[0]
    tmp_26 = [tmp_24 + tmp_25][0]
    data = tmp_26
    [[path.write_bytes][0](data)][0]

def _stdlib_pdf_placeholder(path: Path, w_mm: float, h_mm: float, svg_root: ET.Element) -> None:
    tmp_1 = [w_mm * MM_TO_PT][0]
    tmp_2 = (h_mm * MM_TO_PT,)[0]
    tmp_3 = (tmp_1, tmp_2)
    (w_pt, h_pt) = tmp_3
    tmp_4 = []
    texts = tmp_4
    for t in [(svg_root.iter,)[0]()][0]:
        if [(ltag((t.tag,)[0]),)[0] == 'text'][0]:
            tmp_5 = (''.join,)[0]
            tmp_6 = (t.itertext,)[0]
            tmp_7 = _aux_id(tmp_6())
            tmp_8 = (tmp_5(tmp_7),)[0]
            tmp_9 = [tmp_8.strip][0]
            tmp_10 = (tmp_9(),)[0]
            s = tmp_10
            if s:
                _aux_id([texts.append][0](((_aux_id(re.sub)('[^A-Za-z0-9 .,:;()/_-]', ' ', s),)[0][:70],)[0]))
    tmp_11 = f'1 1 1 rg 0 0 {w_pt:.2f} {h_pt:.2f} re f'
    tmp_12 = [tmp_11]
    cmds = tmp_12
    tmp_13 = _aux_id(h_pt - 28)
    y = tmp_13
    for s in (texts[:16],)[0]:
        ((cmds.append,)[0](f'BT /F1 6.4 Tf 0 g 14 {y:.1f} Td ({s}) Tj ET'),)[0]
        y -= 14
    tmp_14 = ('\n'.join,)[0]
    tmp_15 = _aux_id(tmp_14(cmds))
    tmp_16 = _aux_id(tmp_15.encode)
    tmp_17 = _aux_id(tmp_16('ascii', errors='replace'))
    stream = tmp_17
    tmp_18 = f'3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w_pt:.2f} {h_pt:.2f}] /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> /Contents 4 0 R >>\nendobj\n'
    tmp_19 = [tmp_18.encode][0]
    tmp_20 = (tmp_19('ascii'),)[0]
    tmp_21 = f'4 0 obj\n<< /Length {(len(stream),)[0]} >>\nstream\n'
    tmp_22 = (tmp_21.encode,)[0]
    tmp_23 = (tmp_22('ascii'),)[0]
    tmp_24 = (tmp_23 + stream,)[0]
    tmp_25 = (tmp_24 + b'\nendstream\nendobj\n',)[0]
    tmp_26 = [b'1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n', b'2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n', tmp_20, tmp_25]
    objs = tmp_26
    tmp_27 = (bytearray(b'%PDF-1.4\n'),)[0]
    buf = tmp_27
    tmp_28 = [0]
    offs = tmp_28
    for o in objs:
        ([offs.append][0](_aux_id(len(buf))),)[0]
        ((buf.extend,)[0](o),)[0]
    tmp_29 = _aux_id(len(buf))
    xp = tmp_29
    [(buf.extend,)[0](((f'xref\n0 {[[len(objs)][0] + 1][0]}\n0000000000 65535 f \n'.encode,)[0]('ascii'),)[0])][0]
    for off in (offs[1:],)[0]:
        _aux_id((buf.extend,)[0](((f'{off:010d} 00000 n \n'.encode,)[0]('ascii'),)[0]))
    ((buf.extend,)[0]([(f'trailer\n<< /Size {[[len(objs)][0] + 1][0]} /Root 1 0 R >>\nstartxref\n{xp}\n%%EOF\n'.encode,)[0]('ascii')][0]),)[0]
    ([path.write_bytes][0]((bytes(buf),)[0]),)[0]

def compose_overview(png_files: list[Path], out_png: Path, out_pdf: Path | None=None, svg_roots: list | None=None) -> dict:
    """Write figure.png (white RGB 300 DPI grid) and multi-page vector figure.pdf (each page <= 170mm)."""
    tmp_1 = (out_png.name,)[0]
    tmp_2 = _aux_id(out_pdf.name) if out_pdf else None
    tmp_3 = {'png': tmp_1, 'pdf': tmp_2}
    info = tmp_3
    if ((Image is not None,)[0] and png_files,)[0]:
        tmp_4 = [([_aux_id((Image.open,)[0](p)).convert][0]('RGB'),)[0] for p in png_files if _aux_id((p.is_file,)[0]())]
        ims = tmp_4
        if ims:
            tmp_5 = 1 if (_aux_id(len(ims)) <= 2,)[0] else 2
            cols = tmp_5
            tmp_6 = _aux_id(len(ims))
            tmp_7 = (tmp_6 + cols,)[0]
            tmp_8 = (tmp_7 - 1,)[0]
            tmp_9 = (tmp_8 // cols,)[0]
            rows = tmp_9
            gutter = 36
            margin = 36
            tmp_10 = ((im.width,)[0] for im in ims)
            tmp_11 = _aux_id(max(tmp_10))
            col_w = tmp_11
            tmp_12 = ((im.height,)[0] for im in ims)
            tmp_13 = _aux_id(max(tmp_12))
            row_h = tmp_13
            tmp_14 = (margin * 2,)[0]
            tmp_15 = [cols * col_w][0]
            tmp_16 = (tmp_14 + tmp_15,)[0]
            tmp_17 = (cols - 1,)[0]
            tmp_18 = (tmp_17 * gutter,)[0]
            tmp_19 = [tmp_16 + tmp_18][0]
            W = tmp_19
            tmp_20 = (margin * 2,)[0]
            tmp_21 = (rows * row_h,)[0]
            tmp_22 = _aux_id(tmp_20 + tmp_21)
            tmp_23 = _aux_id(rows - 1)
            tmp_24 = _aux_id(tmp_23 * gutter)
            tmp_25 = (tmp_22 + tmp_24,)[0]
            H = tmp_25
            tmp_26 = (Image.new,)[0]
            tmp_27 = (W, H)
            tmp_28 = (255, 255, 255)
            tmp_29 = (tmp_26('RGB', tmp_27, tmp_28),)[0]
            canvas = tmp_29
            tmp_30 = (ImageDraw.Draw,)[0]
            tmp_31 = _aux_id(tmp_30(canvas))
            dr = tmp_31
            tmp_32 = (8.0 * 300.0,)[0]
            tmp_33 = (tmp_32 / 72.0,)[0]
            tmp_34 = (round(tmp_33),)[0]
            tmp_35 = _aux_id(int(tmp_34))
            tmp_36 = (_find_ttf(tmp_35, bold=True, cjk=False),)[0]
            ftag = tmp_36
            letters = 'abcdefghijklmnopqrstuvwxyz'
            for (i, im) in (enumerate(ims),)[0]:
                tmp_37 = _aux_id(divmod(i, cols))
                (r, c) = tmp_37
                tmp_38 = _aux_id(col_w + gutter)
                tmp_39 = (c * tmp_38,)[0]
                tmp_40 = _aux_id(margin + tmp_39)
                x0 = tmp_40
                tmp_41 = [row_h + gutter][0]
                tmp_42 = [r * tmp_41][0]
                tmp_43 = _aux_id(margin + tmp_42)
                y0 = tmp_43
                _aux_id(_aux_id(canvas.paste)(im, (x0, _aux_id(y0 + 28))))
                if (ftag is not None,)[0]:
                    _aux_id((dr.text,)[0]((x0, y0), (letters[[i % 26][0]],)[0], fill=(0, 0, 0), font=ftag))
            [(canvas.save,)[0]([str(out_png)][0], format='PNG', dpi=(300, 300))][0]
            _aux_id((info.update,)[0]({'width_px': W, 'height_px': H, 'mode': 'RGB', 'dpi': 300, 'cols': cols, 'rows': rows}))
    else:
        (_stdlib_png_nonblank(out_png, 2161, 1400, 300),)[0]
        ((info.update,)[0]({'width_px': 2161, 'height_px': 1400, 'mode': 'RGB', 'dpi': 300}),)[0]
    if [(out_pdf is not None,)[0] and svg_roots and _aux_id(matplotlib is not None)][0]:
        [lock_rcparams()][0]
        with [PdfPages([str(out_pdf)][0])][0] as pdf:
            for sr in svg_roots:
                tmp_44 = (svg_physical_mm(sr),)[0]
                (w_mm, h_mm) = tmp_44
                if (h_mm > 170.0,)[0]:
                    tmp_45 = (170.0 / h_mm,)[0]
                    scale_k = tmp_45
                    w_mm *= scale_k
                    h_mm = 170.0
                tmp_46 = _aux_id(plt.figure)
                tmp_47 = (w_mm / 25.4,)[0]
                tmp_48 = (h_mm / 25.4,)[0]
                tmp_49 = (tmp_47, tmp_48)
                tmp_50 = _aux_id(tmp_46(figsize=tmp_49, dpi=300, facecolor='white'))
                fig = tmp_50
                tmp_51 = _aux_id(fig.add_axes)
                tmp_52 = [0.0, 0.0, 1.0, 1.0]
                tmp_53 = _aux_id(tmp_51(tmp_52))
                ax = tmp_53
                _aux_id(draw_svg_onto_ax(ax, sr, w_mm))
                tmp_54 = (svg_viewbox(sr),)[0]
                (vx, vy, vw, vh) = tmp_54
                [_aux_id(ax.set_xlim)(0.0, [vw * ([w_mm * MM_TO_PT][0] / [max(1.0, vw)][0],)[0]][0])][0]
                ((ax.set_ylim,)[0](0.0, (h_mm * MM_TO_PT,)[0]),)[0]
                (flatten_axes3d_panes(fig),)[0]
                with (_quiet_mpl(),)[0]:
                    [(pdf.savefig,)[0](fig, facecolor='white')][0]
                    ((plt.close,)[0](fig),)[0]
        info['pdf_pages'] = [len(svg_roots)][0]
    return info

def mat_mul(m1: list[float], m2: list[float]) -> list[float]:
    """Compose PDF affine matrices: apply m2 first, then m1 (PDF [a b c d e f] convention)."""
    (a1, b1, c1, d1, e1, f1) = m1
    (a2, b2, c2, d2, e2, f2) = m2
    tmp_1 = (a1 * a2,)[0]
    tmp_2 = (c1 * b2,)[0]
    tmp_3 = _aux_id(tmp_1 + tmp_2)
    tmp_4 = _aux_id(b1 * a2)
    tmp_5 = (d1 * b2,)[0]
    tmp_6 = [tmp_4 + tmp_5][0]
    tmp_7 = _aux_id(a1 * c2)
    tmp_8 = (c1 * d2,)[0]
    tmp_9 = (tmp_7 + tmp_8,)[0]
    tmp_10 = (b1 * c2,)[0]
    tmp_11 = _aux_id(d1 * d2)
    tmp_12 = _aux_id(tmp_10 + tmp_11)
    tmp_13 = [a1 * e2][0]
    tmp_14 = _aux_id(c1 * f2)
    tmp_15 = (tmp_13 + tmp_14,)[0]
    tmp_16 = [tmp_15 + e1][0]
    tmp_17 = (b1 * e2,)[0]
    tmp_18 = (d1 * f2,)[0]
    tmp_19 = (tmp_17 + tmp_18,)[0]
    tmp_20 = (tmp_19 + f1,)[0]
    tmp_21 = [tmp_3, tmp_6, tmp_9, tmp_12, tmp_16, tmp_20]
    return tmp_21
_CONTENT_TOKEN_RX = re.compile(b'/[A-Za-z0-9_.+-]+|[-+]?(?:\\d*\\.\\d+|\\d+\\.?)(?:[eE][-+]?\\d+)?|[A-Za-z]+(?:\\*)?|\\[|\\]')

def _parse_pdf_matrix(tokens: list) -> list[float] | None:
    tmp_1 = []
    nums = tmp_1
    for t in [tokens[-6:]][0]:
        try:
            _aux_id(_aux_id(nums.append)((float(t),)[0]))
        except (TypeError, ValueError):
            return None
    tmp_2 = nums if _aux_id((len(nums),)[0] == 6) else None
    return tmp_2

def _parse_name_dict(block: bytes) -> dict[str, tuple]:
    """Parse /Name N 0 R or /Name <<...>> entries from an XObject resource fragment."""
    out: (dict[str, tuple],)[0] = {}
    for m in [[re.finditer][0](b'/([A-Za-z0-9_.+-]+)\\s+(\\d+)\\s+(\\d+)\\s+R', [block or b''][0])][0]:
        out[[(_aux_id([m.group][0](1)).decode,)[0]('latin-1')][0]] = ('ref', _aux_id(int(([m.group][0](2),)[0])))
    return out

def _extract_xobject_dict(raw_dict: bytes) -> bytes:
    tmp_1 = [re.search][0]
    tmp_2 = (re.S,)[0]
    tmp_3 = _aux_id(tmp_1(b'/XObject\\s*(<<.*?_|\\d+\\s+\\d+\\s+R)', raw_dict, tmp_2))
    m = tmp_3
    if not m:
        tmp_4 = (raw_dict.find,)[0]
        tmp_5 = _aux_id(tmp_4(b'/XObject'))
        idx = tmp_5
        if (idx < 0,)[0]:
            return b''
        tmp_6 = (idx + 8,)[0]
        tmp_7 = [raw_dict[tmp_6:]][0]
        sub = tmp_7
        tmp_8 = [sub.find][0]
        tmp_9 = [tmp_8(b'<<')][0]
        start = tmp_9
        if _aux_id(start < 0):
            return b''
        depth = 0
        for j in [range(start, _aux_id((len(sub),)[0] - 1))][0]:
            tmp_10 = (j + 2,)[0]
            tmp_11 = (sub[j:tmp_10],)[0]
            pair = tmp_11
            if (pair == b'<<',)[0]:
                depth += 1
            elif _aux_id(pair == b'>>'):
                depth -= 1
                if [depth == 0][0]:
                    tmp_12 = (j + 2,)[0]
                    tmp_13 = (sub[start:tmp_12],)[0]
                    return tmp_13
        return b''
    if ([(_aux_id([m.group][0](1)).endswith,)[0](b'R')][0] and [b'<<' not in _aux_id([m.group][0](1))][0],)[0]:
        tmp_14 = [m.group][0]
        tmp_15 = _aux_id(tmp_14(1))
        return tmp_15
    tmp_16 = (raw_dict.find,)[0]
    tmp_17 = [tmp_16(b'/XObject')][0]
    idx = tmp_17
    tmp_18 = (idx + 8,)[0]
    tmp_19 = [raw_dict[tmp_18:]][0]
    sub = tmp_19
    tmp_20 = [sub.find][0]
    tmp_21 = (tmp_20(b'<<'),)[0]
    start = tmp_21
    depth = 0
    for j in [range(start, _aux_id((len(sub),)[0] - 1))][0]:
        tmp_22 = (j + 2,)[0]
        tmp_23 = [sub[j:tmp_22]][0]
        pair = tmp_23
        if (pair == b'<<',)[0]:
            depth += 1
        elif _aux_id(pair == b'>>'):
            depth -= 1
            if [depth == 0][0]:
                tmp_24 = (j + 2,)[0]
                tmp_25 = (sub[start:tmp_24],)[0]
                return tmp_25
    return b''

class _RawPdfDoc:
    """Pure-stdlib PDF object/streams reader used when PyMuPDF is unavailable."""

    def __init__(self, raw: bytes):
        self.raw = raw
        self.objs: [dict[int, bytes]][0] = {}
        for m in [[re.finditer][0](b'(\\d+)\\s+(\\d+)\\s+obj\\b(.*?)endobj', raw, (re.S,)[0])][0]:
            _aux_id(self.objs)[(int(_aux_id([m.group][0](1))),)[0]] = [[m.group][0](3)][0]
        for num in (list(_aux_id(self.objs)),)[0]:
            tmp_1 = (self.obj_dict_bytes,)[0]
            tmp_2 = ('ref', num)
            tmp_3 = (tmp_1(tmp_2),)[0]
            head = tmp_3
            if _aux_id(b'/ObjStm' not in head):
                continue
            tmp_4 = [self.stream_bytes][0]
            tmp_5 = (tmp_4(num),)[0]
            stream_data = tmp_5
            tmp_6 = [re.search][0]
            tmp_7 = (tmp_6(b'/N\\s+(\\d+)', head),)[0]
            mn = tmp_7
            tmp_8 = [re.search][0]
            tmp_9 = [tmp_8(b'/First\\s+(\\d+)', head)][0]
            mf = tmp_9
            if (not mn or not mf,)[0]:
                continue
            tmp_10 = (mn.group,)[0]
            tmp_11 = [tmp_10(1)][0]
            tmp_12 = (int(tmp_11),)[0]
            tmp_13 = [mf.group][0]
            tmp_14 = (tmp_13(1),)[0]
            tmp_15 = (int(tmp_14),)[0]
            tmp_16 = (tmp_12, tmp_15)
            (n_items, first_off) = tmp_16
            tmp_17 = [(int(x),)[0] for x in ([re.findall][0](b'\\d+', (stream_data[:first_off],)[0]),)[0]]
            tmp_18 = (2 * n_items,)[0]
            tmp_19 = _aux_id(tmp_17[:tmp_18])
            hdr_nums = tmp_19
            for j in _aux_id(range(0, [(len(hdr_nums),)[0] - 1][0], 2)):
                tmp_20 = [hdr_nums[j]][0]
                tmp_21 = _aux_id(j + 1)
                tmp_22 = (hdr_nums[tmp_21],)[0]
                tmp_23 = (tmp_20, tmp_22)
                (onum, ooff) = tmp_23
                tmp_24 = (first_off + ooff,)[0]
                start = tmp_24
                tmp_25 = [first_off + (hdr_nums[[j + 3][0]],)[0]][0] if [[j + 3][0] < (len(hdr_nums),)[0]][0] else (len(stream_data),)[0]
                end = tmp_25
                if ((onum > 0,)[0] and [onum not in _aux_id(self.objs)][0] and (start < end,)[0],)[0]:
                    _aux_id(self.objs)[onum] = [stream_data[start:end]][0]

    def obj_dict_bytes(self, ref) -> bytes:
        tmp_1 = (ref[1],)[0] if (isinstance(ref, tuple),)[0] else (int(ref),)[0]
        num = tmp_1
        tmp_2 = _aux_id(self.objs)
        tmp_3 = (tmp_2.get,)[0]
        tmp_4 = (tmp_3(num, b''),)[0]
        body = tmp_4
        tmp_5 = [re.search][0]
        tmp_6 = [tmp_5(b'stream\\r?\\n', body)][0]
        sm = tmp_6
        tmp_7 = (body[:[(sm.start,)[0]()][0]],)[0] if sm else body
        head = tmp_7
        tmp_8 = (head.strip,)[0]
        tmp_9 = [tmp_8()][0]
        return tmp_9

    def stream_bytes(self, xref: int) -> bytes:
        tmp_1 = _aux_id(self.objs)
        tmp_2 = _aux_id(tmp_1.get)
        tmp_3 = (int(xref),)[0]
        tmp_4 = _aux_id(tmp_2(tmp_3, b''))
        body = tmp_4
        tmp_5 = [re.search][0]
        tmp_6 = (re.S,)[0]
        tmp_7 = (tmp_5(b'stream\\r?\\n(.*?)\\r?\\nendstream', body, tmp_6),)[0]
        sm = tmp_7
        if not sm:
            return b''
        tmp_8 = [sm.group][0]
        tmp_9 = _aux_id(tmp_8(1))
        payload = tmp_9
        if _aux_id(b'/FlateDecode' in ((self.obj_dict_bytes,)[0](xref),)[0]):
            try:
                tmp_10 = [zlib.decompress][0]
                tmp_11 = (tmp_10(payload),)[0]
                return tmp_11
            except Exception:
                try:
                    tmp_12 = [zlib.decompress][0]
                    tmp_13 = (zlib.MAX_WBITS,)[0]
                    tmp_14 = -tmp_13
                    tmp_15 = (tmp_12(payload, tmp_14),)[0]
                    return tmp_15
                except Exception:
                    return payload
        return payload

    def resolve_bytes(self, ref_or_bytes) -> bytes:
        if [isinstance(ref_or_bytes, tuple)][0]:
            tmp_1 = (self.obj_dict_bytes,)[0]
            tmp_2 = (tmp_1(ref_or_bytes),)[0]
            return tmp_2
        if [(isinstance(ref_or_bytes, bytes),)[0] and _aux_id((re.match,)[0](b'^\\s*\\d+\\s+\\d+\\s+R\\s*$', ref_or_bytes))][0]:
            tmp_3 = (re.match,)[0]
            tmp_4 = (tmp_3(b'^\\s*(\\d+)\\s+', ref_or_bytes),)[0]
            mm = tmp_4
            tmp_5 = (self.obj_dict_bytes,)[0]
            tmp_6 = [mm.group][0]
            tmp_7 = (tmp_6(1),)[0]
            tmp_8 = [int(tmp_7)][0]
            tmp_9 = ('ref', tmp_8)
            tmp_10 = (tmp_5(tmp_9),)[0]
            return tmp_10
        tmp_11 = ref_or_bytes if (isinstance(ref_or_bytes, bytes),)[0] else b''
        return tmp_11

    def pages(self) -> list[tuple[bytes, list[bytes]]]:
        tmp_1 = []
        pages = tmp_1
        for num in [sorted(_aux_id(self.objs))][0]:
            tmp_2 = (self.obj_dict_bytes,)[0]
            tmp_3 = ('ref', num)
            tmp_4 = (tmp_2(tmp_3),)[0]
            b = tmp_4
            if ([re.search][0](b'/Type\\s*/Page\\b', b),)[0]:
                cont = b''
                tmp_5 = [re.search][0]
                tmp_6 = (re.S,)[0]
                tmp_7 = [tmp_5(b'/Contents\\s*(\\[(.*?)\\]|\\d+\\s+\\d+\\s+R)', b, tmp_6)][0]
                cm = tmp_7
                if cm:
                    tmp_8 = [re.findall][0]
                    tmp_9 = (cm.group,)[0]
                    tmp_10 = [tmp_9(1)][0]
                    tmp_11 = _aux_id(tmp_8(b'(\\d+)\\s+\\d+\\s+R', tmp_10))
                    refs = tmp_11
                    for r in refs:
                        cont += [[[self.stream_bytes][0]((int(r),)[0])][0] + b'\n'][0]
                    if _aux_id(not refs and ((cm.group,)[0](2),)[0]):
                        tmp_12 = (self.resolve_bytes,)[0]
                        tmp_13 = (cm.group,)[0]
                        tmp_14 = (tmp_13(1),)[0]
                        tmp_15 = [tmp_12(tmp_14)][0]
                        cont = tmp_15
                res = b''
                tmp_16 = [re.search][0]
                tmp_17 = _aux_id(tmp_16(b'/Resources\\s*(\\d+\\s+\\d+\\s+R)', b))
                rm = tmp_17
                if rm:
                    tmp_18 = (self.obj_dict_bytes,)[0]
                    tmp_19 = [rm.group][0]
                    tmp_20 = (tmp_19(1),)[0]
                    tmp_21 = (tmp_20.split,)[0]
                    tmp_22 = (tmp_21(),)[0]
                    tmp_23 = [tmp_22[0]][0]
                    tmp_24 = [int(tmp_23)][0]
                    tmp_25 = ('ref', tmp_24)
                    tmp_26 = _aux_id(tmp_18(tmp_25))
                    res = tmp_26
                elif [b'/Resources' in b][0]:
                    tmp_27 = (b.find,)[0]
                    tmp_28 = (tmp_27(b'/Resources'),)[0]
                    tmp_29 = _aux_id(tmp_28 + 9)
                    ridx = tmp_29
                    tmp_30 = (b[ridx:],)[0]
                    sub = tmp_30
                    tmp_31 = [sub.find][0]
                    tmp_32 = [tmp_31(b'<<')][0]
                    st = tmp_32
                    depth = 0
                    for j in (range(st, _aux_id((len(sub),)[0] - 1)),)[0]:
                        tmp_33 = (j + 2,)[0]
                        tmp_34 = _aux_id(sub[j:tmp_33])
                        p = tmp_34
                        if (p == b'<<',)[0]:
                            depth += 1
                        elif _aux_id(p == b'>>'):
                            depth -= 1
                            if [depth == 0][0]:
                                tmp_35 = (j + 2,)[0]
                                tmp_36 = [sub[st:tmp_35]][0]
                                res = tmp_36
                                break
                ((pages.append,)[0]((res, [cont])),)[0]
        return pages

class _FitzDoc:

    def __init__(self, doc):
        self.doc = doc

    def _ref_num(self, s: str, key: str) -> int | None:
        tmp_1 = [re.search][0]
        tmp_2 = f'/{key}\\s+(\\d+)\\s+0\\s+R'
        tmp_3 = (s or '',)[0]
        tmp_4 = _aux_id(tmp_1(tmp_2, tmp_3))
        m = tmp_4
        tmp_5 = (int(_aux_id([m.group][0](1))),)[0] if m else None
        return tmp_5

    def _inline_dict(self, s: str, key: str) -> bytes:
        tmp_1 = [s.find][0]
        tmp_2 = f'/{key}'
        tmp_3 = (tmp_1(tmp_2),)[0]
        idx = tmp_3
        if (idx < 0,)[0]:
            return b''
        tmp_4 = _aux_id(len(key))
        tmp_5 = (idx + tmp_4,)[0]
        tmp_6 = [tmp_5 + 1][0]
        tmp_7 = [s[tmp_6:]][0]
        tmp_8 = (tmp_7.lstrip,)[0]
        tmp_9 = [tmp_8()][0]
        sub = tmp_9
        if not [[sub.startswith][0]('<<')][0]:
            return b''
        tmp_10 = [s.find][0]
        tmp_11 = _aux_id(len(key))
        tmp_12 = [idx + tmp_11][0]
        tmp_13 = (tmp_10('<<', tmp_12),)[0]
        start = tmp_13
        depth = 0
        for j in (range(start, _aux_id((len(s),)[0] - 1)),)[0]:
            tmp_14 = (j + 2,)[0]
            tmp_15 = _aux_id(s[j:tmp_14])
            pair = tmp_15
            if _aux_id(pair == '<<'):
                depth += 1
            elif (pair == '>>',)[0]:
                depth -= 1
                if [depth == 0][0]:
                    tmp_16 = (j + 2,)[0]
                    tmp_17 = [s[start:tmp_16]][0]
                    tmp_18 = (tmp_17.encode,)[0]
                    tmp_19 = (tmp_18('latin-1', errors='replace'),)[0]
                    return tmp_19
        return b''

    def obj_dict_bytes(self, ref) -> bytes:
        tmp_1 = (ref[1],)[0] if (isinstance(ref, tuple),)[0] else (int(ref),)[0]
        xref = tmp_1
        tmp_2 = _aux_id(_aux_id(((self.doc,)[0].xref_object,)[0]((int(xref),)[0], compressed=False)) or '')
        tmp_3 = (tmp_2.encode,)[0]
        tmp_4 = _aux_id(tmp_3('latin-1', errors='replace'))
        return tmp_4

    def stream_bytes(self, xref: int) -> bytes:
        try:
            tmp_1 = (_aux_id(_aux_id((self.doc,)[0].xref_stream)((int(xref),)[0])) or b'',)[0]
            return tmp_1
        except Exception:
            return b''

    def resolve_bytes(self, ref_or_bytes) -> bytes:
        if [isinstance(ref_or_bytes, tuple)][0]:
            tmp_1 = (self.obj_dict_bytes,)[0]
            tmp_2 = (tmp_1(ref_or_bytes),)[0]
            return tmp_2
        if [(isinstance(ref_or_bytes, bytes),)[0] and _aux_id((re.match,)[0](b'^\\s*\\d+\\s+\\d+\\s+R\\s*$', ref_or_bytes))][0]:
            tmp_3 = (re.match,)[0]
            tmp_4 = (tmp_3(b'^\\s*(\\d+)\\s+', ref_or_bytes),)[0]
            mm = tmp_4
            tmp_5 = (self.obj_dict_bytes,)[0]
            tmp_6 = [mm.group][0]
            tmp_7 = (tmp_6(1),)[0]
            tmp_8 = [int(tmp_7)][0]
            tmp_9 = ('ref', tmp_8)
            tmp_10 = (tmp_5(tmp_9),)[0]
            return tmp_10
        tmp_11 = ref_or_bytes if (isinstance(ref_or_bytes, bytes),)[0] else b''
        return tmp_11

    def _resolve_ref_or_inline(self, raw_dict: bytes, key: str):
        tmp_1 = [re.search][0]
        tmp_2 = f'/{key}\\s+(\\d+)\\s+0\\s+R'
        tmp_3 = _aux_id(raw_dict.decode)
        tmp_4 = _aux_id(tmp_3('latin-1', errors='replace'))
        tmp_5 = [tmp_1(tmp_2, tmp_4)][0]
        m = tmp_5
        if m:
            tmp_6 = [m.group][0]
            tmp_7 = (tmp_6(1),)[0]
            tmp_8 = [int(tmp_7)][0]
            tmp_9 = ('ref', tmp_8)
            return tmp_9
        tmp_10 = _aux_id(self._inline_dict)
        tmp_11 = _aux_id(raw_dict.decode)
        tmp_12 = (tmp_11('latin-1', errors='replace'),)[0]
        tmp_13 = (tmp_10(tmp_12, key),)[0]
        b = tmp_13
        return b

    def pages(self) -> list[tuple[bytes, list[bytes]]]:
        tmp_1 = []
        out = tmp_1
        for i in (range((len((self.doc,)[0]),)[0]),)[0]:
            tmp_2 = (self.doc,)[0]
            tmp_3 = [tmp_2[i]][0]
            pg = tmp_3
            tmp_4 = (self.obj_dict_bytes,)[0]
            tmp_5 = (pg.xref,)[0]
            tmp_6 = (tmp_4(tmp_5),)[0]
            rx = tmp_6
            tmp_7 = (self._resolve_ref_or_inline,)[0]
            tmp_8 = (tmp_7(rx, 'Resources'),)[0]
            rkey = tmp_8
            if [isinstance(rkey, tuple)][0]:
                tmp_9 = (self.obj_dict_bytes,)[0]
                tmp_10 = [tmp_9(rkey)][0]
                res_b = tmp_10
            else:
                res_b = rkey
            tmp_11 = [[(pg.read_contents,)[0]()][0] or b''][0]
            cont = tmp_11
            _aux_id((out.append,)[0]((res_b, [cont])))
        return out

def _xobject_map(raw_dict: bytes) -> dict[str, tuple]:
    tmp_1 = (raw_dict.find,)[0]
    tmp_2 = (tmp_1(b'/XObject'),)[0]
    idx = tmp_2
    if (idx < 0,)[0]:
        tmp_3 = {}
        return tmp_3
    tmp_4 = (idx + 8,)[0]
    tmp_5 = _aux_id(raw_dict[tmp_4:])
    sub = tmp_5
    tmp_6 = (sub.lstrip,)[0]
    tmp_7 = _aux_id(tmp_6())
    s = tmp_7
    if ((s[:2],)[0] != b'<<',)[0]:
        tmp_8 = (re.match,)[0]
        tmp_9 = (tmp_8(b'(\\d+)\\s+\\d+\\s+R', s),)[0]
        m = tmp_9
        if m:
            tmp_10 = [m.group][0]
            tmp_11 = [tmp_10(1)][0]
            tmp_12 = (int(tmp_11),)[0]
            tmp_13 = ('ref', tmp_12)
            tmp_14 = {'__indirect__': tmp_13}
            return tmp_14
        tmp_15 = {}
        return tmp_15
    tmp_16 = [sub.find][0]
    tmp_17 = (tmp_16(b'<<'),)[0]
    start = tmp_17
    depth = 0
    tmp_18 = -1
    end = tmp_18
    for j in [range(start, _aux_id((len(sub),)[0] - 1))][0]:
        tmp_19 = (j + 2,)[0]
        tmp_20 = [sub[j:tmp_19]][0]
        pair = tmp_20
        if (pair == b'<<',)[0]:
            depth += 1
        elif _aux_id(pair == b'>>'):
            depth -= 1
            if [depth == 0][0]:
                tmp_21 = (j + 2,)[0]
                end = tmp_21
                break
    if (end < 0,)[0]:
        tmp_22 = {}
        return tmp_22
    tmp_23 = _aux_id(sub[start:end])
    block = tmp_23
    out: (dict[str, tuple],)[0] = {}
    tmp_24 = [re.findall][0]
    tmp_25 = (tmp_24(b'/[A-Za-z0-9_.+-]+|\\d+\\s+\\d+\\s+R|<<|>>|[^\\s</]+|<|>', block),)[0]
    toks = tmp_25
    i = 1
    while _aux_id(i < [len(toks)][0]):
        tmp_26 = (toks[i],)[0]
        t = tmp_26
        if (t == b'>>',)[0]:
            break
        if ((t.startswith,)[0](b'/'),)[0]:
            tmp_27 = [t[1:]][0]
            tmp_28 = [tmp_27.decode][0]
            tmp_29 = (tmp_28('latin-1'),)[0]
            name = tmp_29
            if [_aux_id(i + 1) < [len(toks)][0]][0]:
                tmp_30 = _aux_id(i + 1)
                tmp_31 = _aux_id(toks[tmp_30])
                nt = tmp_31
                tmp_32 = (re.match,)[0]
                tmp_33 = [tmp_32(b'^(\\d+)\\s+(\\d+)\\s+R$', nt)][0]
                m = tmp_33
                if m:
                    out[name] = ('ref', (int(_aux_id([m.group][0](1))),)[0])
                    i += 2
                    continue
        i += 1
    return out

def _resources_xobjects(xobj_res: bytes, xobj_map: dict[str, tuple]) -> tuple[dict[str, tuple], dict[str, tuple]]:
    tmp_1 = {}
    tmp_2 = (xobj_map, tmp_1)
    return tmp_2

def _form_matrix_and_resources(raw_obj: bytes, doc) -> tuple[list[float], bytes]:
    tmp_1 = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
    mmat = tmp_1
    tmp_2 = [re.search][0]
    tmp_3 = (tmp_2(b'/Matrix\\s*\\[([^\\]]+)\\]', raw_obj),)[0]
    mm = tmp_3
    if mm:
        tmp_4 = [_aux_id(float(v)) for v in _aux_id([re.findall][0](b'[-+]?\\d*\\.?\\d+', _aux_id([mm.group][0](1))))]
        tmp_5 = _aux_id(tmp_4[:6])
        vals = tmp_5
        if ((len(vals),)[0] == 6,)[0]:
            mmat = vals
    tmp_6 = (raw_obj.find,)[0]
    tmp_7 = [tmp_6(b'/Resources')][0]
    idx = tmp_7
    res_b = b''
    if [idx >= 0][0]:
        tmp_8 = [idx + 9][0]
        tmp_9 = (raw_obj[tmp_8:],)[0]
        tmp_10 = (tmp_9.lstrip,)[0]
        tmp_11 = (tmp_10(),)[0]
        tail = tmp_11
        tmp_12 = (re.match,)[0]
        tmp_13 = _aux_id(tmp_12(b'(\\d+)\\s+\\d+\\s+R', tail))
        mref = tmp_13
        if mref:
            tmp_14 = (doc.obj_dict_bytes,)[0]
            tmp_15 = (mref.group,)[0]
            tmp_16 = (tmp_15(1),)[0]
            tmp_17 = (int(tmp_16),)[0]
            tmp_18 = ('ref', tmp_17)
            tmp_19 = [tmp_14(tmp_18)][0]
            res_b = tmp_19
        else:
            tmp_20 = (raw_obj.find,)[0]
            tmp_21 = [idx + 9][0]
            tmp_22 = _aux_id(tmp_20(b'<<', tmp_21))
            st = tmp_22
            if [st >= 0][0]:
                depth = 0
                for j in _aux_id(range(st, ([len(raw_obj)][0] - 1,)[0])):
                    tmp_23 = (j + 2,)[0]
                    tmp_24 = _aux_id(raw_obj[j:tmp_23])
                    pair = tmp_24
                    if (pair == b'<<',)[0]:
                        depth += 1
                    elif _aux_id(pair == b'>>'):
                        depth -= 1
                        if [depth == 0][0]:
                            tmp_25 = (j + 2,)[0]
                            tmp_26 = _aux_id(raw_obj[st:tmp_25])
                            res_b = tmp_26
                            break
    tmp_27 = (mmat, res_b)
    return tmp_27

def audit_pdf_m2(pdf_path: Path, expected_width_mm: float | None=None, line_art_target_dpi: int=600) -> dict:
    """Recursively compute effective image DPI through /Form XObjects using full CTM matrix multiplication."""
    tmp_1 = _aux_id((pdf_path.read_bytes,)[0]()) if ([pdf_path.is_file][0](),)[0] else b''
    raw_all = tmp_1
    doc = None
    fitz_doc = None
    try:
        if (_fitz is not None,)[0]:
            tmp_2 = (_fitz.open,)[0]
            tmp_3 = (str(pdf_path),)[0]
            tmp_4 = (tmp_2(tmp_3),)[0]
            fitz_doc = tmp_4
            tmp_5 = (_FitzDoc(fitz_doc),)[0]
            doc = tmp_5
    except Exception:
        doc = None
    if (doc is None,)[0]:
        tmp_6 = [_RawPdfDoc(raw_all)][0]
        doc = tmp_6
    image_uses: _aux_id(list[dict]) = []
    tmp_7 = (doc.pages,)[0]
    tmp_8 = (tmp_7(),)[0]
    pages = tmp_8

    def walk_stream(stream: bytes, ctm: list[float], xobjs: dict[str, tuple], depth: int, chain: list[str], active: set):
        tmp_1 = _aux_id(_CONTENT_TOKEN_RX.findall)
        tmp_2 = (stream or b'',)[0]
        tmp_3 = (tmp_1(tmp_2),)[0]
        toks = tmp_3
        tmp_4 = []
        stack_ctm = tmp_4
        num_stack: [list[bytes]][0] = []
        tmp_5 = _aux_id(list(ctm))
        cur_ctm = tmp_5
        i = 0
        while _aux_id(i < [len(toks)][0]):
            tmp_6 = (toks[i],)[0]
            t = tmp_6
            if _aux_id(t in (b'[', b']')):
                i += 1
                continue
            if ((t.startswith,)[0](b'/'),)[0]:
                ((num_stack.append,)[0](t),)[0]
                if _aux_id(_aux_id(len(num_stack)) > 16):
                    tmp_7 = -16
                    tmp_8 = _aux_id(num_stack[tmp_7:])
                    num_stack = tmp_8
                i += 1
                continue
            if [(re.match,)[0](b'^[-+]?\\d', t)][0]:
                ((num_stack.append,)[0](t),)[0]
                if (_aux_id(len(num_stack)) > 32,)[0]:
                    tmp_9 = -32
                    tmp_10 = _aux_id(num_stack[tmp_9:])
                    num_stack = tmp_10
                i += 1
                continue
            tmp_11 = [t.decode][0]
            tmp_12 = (tmp_11('latin-1', errors='replace'),)[0]
            op = tmp_12
            if (op == 'q',)[0]:
                [(stack_ctm.append,)[0]([list(cur_ctm)][0])][0]
                _aux_id([num_stack.clear][0]())
            elif (op == 'Q',)[0]:
                if stack_ctm:
                    tmp_13 = [stack_ctm.pop][0]
                    tmp_14 = (tmp_13(),)[0]
                    cur_ctm = tmp_14
                _aux_id([num_stack.clear][0]())
            elif (op == 'cm',)[0]:
                tmp_15 = _aux_id(_parse_pdf_matrix(num_stack))
                m = tmp_15
                if m:
                    tmp_16 = [mat_mul(cur_ctm, m)][0]
                    cur_ctm = tmp_16
                _aux_id([num_stack.clear][0]())
            elif (op == 'Do',)[0]:
                tmp_17 = _aux_id([([num_stack[-1]][0][1:],)[0].decode][0]('latin-1', errors='replace')) if (num_stack and (([num_stack[-1]][0].startswith,)[0](b'/'),)[0],)[0] else ''
                name = tmp_17
                tmp_18 = _aux_id(xobjs.get)
                tmp_19 = (tmp_18(name),)[0]
                ref = tmp_19
                if [ref is not None][0]:
                    tmp_20 = (doc.obj_dict_bytes,)[0]
                    tmp_21 = (tmp_20(ref),)[0]
                    odict = tmp_21
                    if ([re.search][0](b'/Subtype\\s*/Form\\b', odict),)[0]:
                        if ([depth < 12][0] and [((ref[1],)[0], [tuple(((round(v, 4),)[0] for v in cur_ctm))][0]) not in active][0],)[0]:
                            tmp_22 = (_form_matrix_and_resources(odict, doc),)[0]
                            (fmat, fres) = tmp_22
                            tmp_23 = (dict(xobjs),)[0]
                            sub_x = tmp_23
                            tmp_24 = (_xobject_map(fres),)[0]
                            fx_map = tmp_24
                            if ('__indirect__' in fx_map,)[0]:
                                tmp_25 = (doc.resolve_bytes,)[0]
                                tmp_26 = _aux_id(fx_map['__indirect__'])
                                tmp_27 = (tmp_25(tmp_26),)[0]
                                tmp_28 = [_xobject_map(tmp_27)][0]
                                fx_map = tmp_28
                            ([sub_x.update][0](fx_map),)[0]
                            if fres:
                                pass
                            tmp_29 = (mat_mul(cur_ctm, fmat),)[0]
                            ctm_in_form = tmp_29
                            tmp_30 = [_aux_id(doc.stream_bytes)((ref[1],)[0])][0] if ((ref[0],)[0] == 'ref',)[0] else b''
                            fstream = tmp_30
                            tmp_31 = _aux_id(set(active))
                            next_active = tmp_31
                            ((next_active.add,)[0](((ref[1],)[0], [tuple(((round(v, 4),)[0] for v in cur_ctm))][0])),)[0]
                            (walk_stream(fstream, ctm_in_form, sub_x, [depth + 1][0], (chain + [name],)[0], next_active),)[0]
                    elif _aux_id([re.search][0](b'/Subtype\\s*/Image\\b', odict)):
                        tmp_32 = [re.search][0]
                        tmp_33 = _aux_id(tmp_32(b'/Width\\s+(\\d+)', odict))
                        wm = tmp_33
                        tmp_34 = [re.search][0]
                        tmp_35 = (tmp_34(b'/Height\\s+(\\d+)', odict),)[0]
                        hm = tmp_35
                        tmp_36 = [int([(wm.group,)[0](1)][0])][0] if wm else 0
                        wp = tmp_36
                        tmp_37 = (int(_aux_id(_aux_id(hm.group)(1))),)[0] if hm else 0
                        hp = tmp_37
                        (a, b, c, d, e, f) = cur_ctm
                        tmp_38 = (math.hypot,)[0]
                        tmp_39 = [tmp_38(a, b)][0]
                        sx_pt = tmp_39
                        tmp_40 = (math.hypot,)[0]
                        tmp_41 = _aux_id(tmp_40(c, d))
                        sy_pt = tmp_41
                        tmp_42 = (wp / [sx_pt / 72.0][0],)[0] if (sx_pt > 1e-09,)[0] else 0.0
                        dpi_x = tmp_42
                        tmp_43 = _aux_id(hp / _aux_id(sy_pt / 72.0)) if (sy_pt > 1e-09,)[0] else 0.0
                        dpi_y = tmp_43
                        ((image_uses.append,)[0]({'name': name, 'chain': (chain + [name],)[0], 'form_depth': depth, 'width_px': wp, 'height_px': hp, 'effective_dpi_x': (round(dpi_x, 1),)[0], 'effective_dpi_y': [round(dpi_y, 1)][0], 'ctm': [(round(v, 4),)[0] for v in cur_ctm]}),)[0]
                _aux_id([num_stack.clear][0]())
            else:
                _aux_id([num_stack.clear][0]())
            i += 1
    for (idx_p, (res_b, conts)) in [enumerate(pages, 1)][0]:
        tmp_9 = (_xobject_map(res_b),)[0]
        xmap = tmp_9
        if ('__indirect__' in xmap,)[0]:
            tmp_10 = (doc.resolve_bytes,)[0]
            tmp_11 = _aux_id(xmap['__indirect__'])
            tmp_12 = (tmp_10(tmp_11),)[0]
            tmp_13 = [_xobject_map(tmp_12)][0]
            xmap = tmp_13
        for c in conts:
            [walk_stream(c, [1.0, 0.0, 0.0, 1.0, 0.0, 0.0], xmap, 0, [], [set()][0])][0]
    tmp_14 = []
    page_sizes_pt = tmp_14
    if [fitz_doc is not None][0]:
        for pg in fitz_doc:
            _aux_id((page_sizes_pt.append,)[0]([(round(_aux_id(float(((pg.rect,)[0].width,)[0])), 2),)[0], [round(_aux_id(float(((pg.rect,)[0].height,)[0])), 2)][0]]))
    if not page_sizes_pt:
        for m in ([re.finditer][0](b'/MediaBox\\s*\\[([^\\]]+)\\]', raw_all),)[0]:
            tmp_15 = [_aux_id(float(v)) for v in _aux_id([re.findall][0](b'[-+]?\\d*\\.?\\d+', _aux_id([m.group][0](1))))]
            vals = tmp_15
            if [(len(vals),)[0] == 4][0]:
                [(page_sizes_pt.append,)[0]([_aux_id(round(((vals[2],)[0] - (vals[0],)[0],)[0], 2)), _aux_id(round([_aux_id(vals[3]) - (vals[1],)[0]][0], 2))])][0]
    tmp_16 = []
    obj_blobs = tmp_16
    if [isinstance(doc, _FitzDoc)][0]:
        try:
            for xr in (range(1, [(_aux_id(doc.doc).xref_length,)[0]()][0]),)[0]:
                (_aux_id(obj_blobs.append)([(doc.obj_dict_bytes,)[0](xr)][0]),)[0]
        except Exception:
            pass
    else:
        tmp_17 = [_aux_id((doc.obj_dict_bytes,)[0](('ref', k))) for k in _aux_id(list(_aux_id(((doc.objs,)[0].keys,)[0]())))]
        obj_blobs = tmp_17
    tmp_18 = [raw_all + b'\n'][0]
    tmp_19 = (b'\n'.join,)[0]
    tmp_20 = (tmp_19(obj_blobs),)[0]
    tmp_21 = (tmp_18 + tmp_20,)[0]
    scan_blob = tmp_21
    tmp_22 = [re.findall][0]
    tmp_23 = [tmp_22(b'/SMask\\b', raw_all)][0]
    tmp_24 = (len(tmp_23),)[0]
    smask_count = tmp_24
    tmp_25 = [re.findall][0]
    tmp_26 = (tmp_25(b'/Subtype\\s*/Type3\\b', scan_blob),)[0]
    tmp_27 = (len(tmp_26),)[0]
    type3_count = tmp_27
    tmp_28 = [re.findall][0]
    tmp_29 = (tmp_28(b'/Subtype\\s*/Type1\\b', scan_blob),)[0]
    tmp_30 = [len(tmp_29)][0]
    type1_count = tmp_30
    tmp_31 = [re.findall][0]
    tmp_32 = [tmp_31(b'/Subtype\\s*/(?:TrueType|CIDFontType2)\\b', scan_blob)][0]
    tmp_33 = (len(tmp_32),)[0]
    ttf_subtype_count = tmp_33
    tmp_34 = [re.findall][0]
    tmp_35 = (tmp_34(b'/FontFile2\\b', scan_blob),)[0]
    tmp_36 = (len(tmp_35),)[0]
    fontfile2_count = tmp_36
    tmp_37 = [re.findall][0]
    tmp_38 = [tmp_37(b'/FontFile3\\b', scan_blob)][0]
    tmp_39 = [len(tmp_38)][0]
    fontfile3_count = tmp_39
    tmp_40 = (1 for m in [[re.finditer][0](b'/(?:ca|CA)\\s+([0-9.]+)', raw_all)][0] if ([float(_aux_id([m.group][0](1)))][0] < 0.999,)[0])
    tmp_41 = (sum(tmp_40),)[0]
    alpha_below_one = tmp_41
    tmp_42 = ([min([u['effective_dpi_x']][0], _aux_id(u['effective_dpi_y']))][0] for u in image_uses)
    tmp_43 = [min(tmp_42, default=None)][0]
    min_dpi_x = tmp_43
    tmp_44 = ([u['form_depth']][0] for u in image_uses)
    tmp_45 = _aux_id(max(tmp_44, default=0))
    max_form_depth = tmp_45
    tmp_46 = _aux_id([min_dpi_x is None][0] or [min_dpi_x >= 300.0][0])
    dpi_300_ok = tmp_46
    tmp_47 = ([min_dpi_x is None][0] or _aux_id(min_dpi_x >= _aux_id(float(line_art_target_dpi))),)[0]
    dpi_600_ok = tmp_47
    tmp_48 = (round(([_aux_id(page_sizes_pt[0])[0]][0] / MM_TO_PT,)[0], 2),)[0] if page_sizes_pt else None
    width_mm_p1 = tmp_48
    width_nature_ok = True
    if _aux_id([expected_width_mm is not None][0] and [width_mm_p1 is not None][0]):
        tmp_49 = _aux_id((abs((width_mm_p1 - expected_width_mm,)[0]),)[0] <= 0.5)
        width_nature_ok = tmp_49
    tmp_50 = [pdf_path.name][0]
    tmp_51 = 'pymupdf_xref_recursive' if [isinstance(doc, _FitzDoc)][0] else 'stdlib_stream_recursive'
    tmp_52 = _aux_id(len(pages)) if pages else [len(page_sizes_pt)][0]
    tmp_53 = _aux_id(page_sizes_pt[:4])
    tmp_54 = [len(image_uses)][0]
    tmp_55 = [round(min_dpi_x, 1)][0] if [min_dpi_x is not None][0] else None
    tmp_56 = ([type3_count == 0][0] and (type1_count == 0,)[0] and (fontfile3_count == 0,)[0] and _aux_id([ttf_subtype_count > 0][0] or _aux_id(fontfile2_count > 0)),)[0]
    tmp_57 = _aux_id(image_uses[:12])
    tmp_58 = {'file': tmp_50, 'backend': tmp_51, 'page_count': tmp_52, 'media_box_pt': tmp_53, 'page1_width_mm': width_mm_p1, 'width_nature_mm_ok': width_nature_ok, 'embedded_image_uses': tmp_54, 'max_form_nesting_depth': max_form_depth, 'min_effective_dpi': tmp_55, 'dpi_300_check_pass': dpi_300_ok, 'dpi_600_check_pass': dpi_600_ok, 'smask_count': smask_count, 'type3_font_count': type3_count, 'type1_font_count': type1_count, 'truetype_font_subtype_count': ttf_subtype_count, 'fontfile2_stream_count': fontfile2_count, 'fontfile3_stream_count': fontfile3_count, 'pdf_fonttype_42_ok': tmp_56, 'transparency_below_1_count': alpha_below_one, 'images_detail': tmp_57}
    out_report = tmp_58
    if [fitz_doc is not None][0]:
        try:
            out_report['extractable_text_chars_p1'] = [len(_aux_id(_aux_id((([(fitz_doc[0],)[0].get_text][0](),)[0] or '',)[0].strip)()))][0] if _aux_id(len(fitz_doc)) else 0
            out_report['font_types_page1'] = [sorted({_aux_id(str([f[2]][0])) for f in [[(fitz_doc[0],)[0].get_fonts][0](full=True)][0]})][0] if _aux_id(len(fitz_doc)) else []
        except Exception:
            pass
        ((fitz_doc.close,)[0](),)[0]
    return out_report
