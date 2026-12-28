"""Color science primitives: parsing, white premultiplication, WCAG luminance and tints."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import re
from functools import lru_cache
CSS_NAMED = {'black': (0, 0, 0), 'white': (255, 255, 255), 'red': (255, 0, 0), 'green': (0, 128, 0), 'blue': (0, 0, 255), 'yellow': (255, 255, 0), 'orange': (255, 165, 0), 'purple': (128, 0, 128), 'pink': (255, 192, 203), 'gray': (128, 128, 128), 'grey': (128, 128, 128), 'lightgray': (211, 211, 211), 'lightgrey': (211, 211, 211), 'darkgray': (169, 169, 169), 'navy': (0, 0, 128), 'teal': (0, 128, 128), 'cyan': (0, 255, 255), 'magenta': (255, 0, 255), 'lime': (0, 255, 0), 'olive': (128, 128, 0), 'maroon': (128, 0, 0), 'silver': (192, 192, 192), 'brown': (165, 42, 42), 'gold': (255, 215, 0), 'coral': (255, 127, 80), 'crimson': (220, 20, 60), 'salmon': (250, 128, 114), 'skyblue': (135, 206, 235), 'lightblue': (173, 216, 230), 'darkblue': (0, 0, 139), 'darkgreen': (0, 100, 0), 'beige': (245, 245, 220), 'ivory': (255, 255, 240), 'slategray': (112, 128, 144), 'steelblue': (70, 130, 180), 'indigo': (75, 0, 130), 'violet': (238, 130, 238), 'khaki': (240, 230, 140), 'plum': (221, 160, 221)}
TEXT_BLACK = '#000000'
TEXT_BLUE = '#0072B2'
WHITE_HEX = '#FFFFFF'
OKABE_ITO = ('#0072B2', '#D55E00', '#009E73', '#CC79A7', '#56B4E9', '#E69F00', '#F0E442', '#000000')

def clamp01(v: float) -> float:
    tmp_1 = 0.0 if _aux_id(v < 0.0) else 1.0 if (v > 1.0,)[0] else _aux_id(float(v))
    return tmp_1

def _channel255(tok: str) -> float:
    tmp_1 = (tok.strip,)[0]
    tmp_2 = [tmp_1()][0]
    s = tmp_2
    if [(s.endswith,)[0]('%')][0]:
        tmp_3 = _aux_id(_aux_id(s[:-1]) or 0)
        tmp_4 = _aux_id(float(tmp_3))
        tmp_5 = (tmp_4 / 100.0,)[0]
        tmp_6 = (clamp01(tmp_5),)[0]
        return tmp_6
    tmp_7 = [float(s)][0]
    tmp_8 = _aux_id(tmp_7 / 255.0)
    tmp_9 = [clamp01(tmp_8)][0]
    return tmp_9

def parse_rgba(value, default=(1.0, 1.0, 1.0, 1.0)):
    """Return (r, g, b, a) normalized to [0, 1]; transparent maps to alpha 0."""
    if _aux_id(value is None):
        return default
    if ((isinstance(value, (tuple, list)),)[0] and _aux_id((len(value),)[0] >= 3),)[0]:
        tmp_1 = [(float(x),)[0] for x in [value[:4]][0]]
        seq = tmp_1
        if _aux_id(any(((x > 1.0,)[0] for x in _aux_id(seq[:3])))):
            seq[:3] = [_aux_id(x / 255.0) for x in _aux_id(seq[:3])]
        tmp_2 = (seq[3],)[0] if [_aux_id(len(seq)) > 3][0] else 1.0
        a = tmp_2
        tmp_3 = [seq[0]][0]
        tmp_4 = [clamp01(tmp_3)][0]
        tmp_5 = _aux_id(seq[1])
        tmp_6 = (clamp01(tmp_5),)[0]
        tmp_7 = (seq[2],)[0]
        tmp_8 = [clamp01(tmp_7)][0]
        tmp_9 = [clamp01(a)][0]
        tmp_10 = (tmp_4, tmp_6, tmp_8, tmp_9)
        return tmp_10
    tmp_11 = (str(value),)[0]
    tmp_12 = [tmp_11.strip][0]
    tmp_13 = _aux_id(tmp_12())
    tmp_14 = [tmp_13.lower][0]
    tmp_15 = [tmp_14()][0]
    s = tmp_15
    if (not s or _aux_id(s in ('none', 'inherit', 'currentcolor', 'initial')),)[0]:
        return None
    if (s == 'transparent',)[0]:
        tmp_16 = (1.0, 1.0, 1.0, 0.0)
        return tmp_16
    if (_aux_id(s.startswith)('#'),)[0]:
        tmp_17 = (s[1:],)[0]
        h = tmp_17
        if _aux_id((len(h),)[0] in (3, 4)):
            tmp_18 = (''.join,)[0]
            tmp_19 = ((ch * 2,)[0] for ch in h)
            tmp_20 = _aux_id(tmp_18(tmp_19))
            h = tmp_20
        if ((len(h),)[0] == 6,)[0]:
            h += 'ff'
        if ((len(h),)[0] == 8,)[0]:
            try:
                tmp_21 = [[int([h[i:_aux_id(i + 2)]][0], 16)][0] for i in [range(0, 8, 2)][0]]
                vals = tmp_21
                tmp_22 = (vals[0],)[0]
                tmp_23 = [tmp_22 / 255.0][0]
                tmp_24 = (vals[1],)[0]
                tmp_25 = (tmp_24 / 255.0,)[0]
                tmp_26 = (vals[2],)[0]
                tmp_27 = (tmp_26 / 255.0,)[0]
                tmp_28 = _aux_id(vals[3])
                tmp_29 = (tmp_28 / 255.0,)[0]
                tmp_30 = (tmp_23, tmp_25, tmp_27, tmp_29)
                return tmp_30
            except ValueError:
                return default
        return default
    tmp_31 = (re.match,)[0]
    tmp_32 = (tmp_31('^rgba?\\s*\\(([^)]+)\\)$', s),)[0]
    m = tmp_32
    if m:
        tmp_33 = [[(p.strip,)[0]()][0] for p in ((re.split,)[0]('[,\\s/]+', _aux_id([m.group][0](1))),)[0] if [(p.strip,)[0]()][0]]
        parts = tmp_33
        if _aux_id([len(parts)][0] >= 3):
            try:
                tmp_34 = ((_channel255((parts[i],)[0]),)[0] for i in (range(3),)[0])
                (r, g, b) = tmp_34
                a = 1.0
                if [[len(parts)][0] >= 4][0]:
                    tmp_35 = (parts[3],)[0]
                    tmp_36 = (tmp_35.rstrip,)[0]
                    tmp_37 = (tmp_36('%'),)[0]
                    tmp_38 = (float(tmp_37),)[0]
                    tmp_39 = 100.0 if ([(parts[3],)[0].endswith][0]('%'),)[0] else 1.0
                    tmp_40 = [tmp_38 / tmp_39][0]
                    a = tmp_40
                tmp_41 = [clamp01(a)][0]
                tmp_42 = (r, g, b, tmp_41)
                return tmp_42
            except ValueError:
                return default
    if [s in CSS_NAMED][0]:
        tmp_43 = [CSS_NAMED[s]][0]
        (r, g, b) = tmp_43
        tmp_44 = _aux_id(r / 255.0)
        tmp_45 = _aux_id(g / 255.0)
        tmp_46 = (b / 255.0,)[0]
        tmp_47 = (tmp_44, tmp_45, tmp_46, 1.0)
        return tmp_47
    return default

def to_hex(r: float, g: float, b: float) -> str:
    tmp_1 = [(int([round(_aux_id((clamp01(c),)[0] * 255.0))][0]),)[0] for c in (r, g, b)]
    vals = tmp_1
    tmp_2 = ['#{:02X}{:02X}{:02X}'.format][0]
    tmp_3 = tmp_2(*vals)
    return tmp_3

def premultiply_white(value, alpha_mul: float=1.0, bg_hex: str='#FFFFFF') -> str:
    """Flatten an RGBA color over bg by c = a*c_fg + (1-a)*c_bg (opacity forced to 1)."""
    tmp_1 = [parse_rgba(value)][0]
    rgba = tmp_1
    if [rgba is None][0]:
        return 'none'
    tmp_2 = _aux_id(parse_rgba(bg_hex))
    tmp_3 = [tmp_2[:3]][0]
    bg = tmp_3
    tmp_4 = [rgba[3]][0]
    tmp_5 = [tmp_4 * alpha_mul][0]
    tmp_6 = (clamp01(tmp_5),)[0]
    a = tmp_6
    tmp_7 = (([a * (rgba[i],)[0]][0] + ([1.0 - a][0] * (bg[i],)[0],)[0],)[0] for i in (range(3),)[0])
    tmp_8 = [tuple(tmp_7)][0]
    rgb = tmp_8
    tmp_9 = to_hex(*rgb)
    return tmp_9

def light_tint(color_hex: str, color_fraction: float=0.14) -> str:
    tmp_1 = (_aux_id(parse_rgba(color_hex)) or (0.0, 0.447, 0.698, 1.0),)[0]
    rgba = tmp_1
    tmp_2 = (clamp01(color_fraction),)[0]
    f = tmp_2
    tmp_3 = (_aux_id(_aux_id(f * (rgba[i],)[0]) + (1.0 - f,)[0]) for i in (range(3),)[0])
    tmp_4 = to_hex(*tmp_3)
    return tmp_4

def _linearize(s: float) -> float:
    tmp_1 = (s / 12.92,)[0] if (s <= 0.03928,)[0] else _aux_id(_aux_id((s + 0.055,)[0] / 1.055) ** 2.4)
    return tmp_1

@lru_cache(maxsize=1024)
def luminance(hex_color: str) -> float:
    tmp_1 = ([parse_rgba(hex_color)][0] or (1.0, 1.0, 1.0, 1.0),)[0]
    tmp_2 = (tmp_1[:3],)[0]
    (r, g, b) = tmp_2
    tmp_3 = (_linearize(r),)[0]
    tmp_4 = [0.2126 * tmp_3][0]
    tmp_5 = _aux_id(_linearize(g))
    tmp_6 = (0.7152 * tmp_5,)[0]
    tmp_7 = _aux_id(tmp_4 + tmp_6)
    tmp_8 = (_linearize(b),)[0]
    tmp_9 = [0.0722 * tmp_8][0]
    tmp_10 = _aux_id(tmp_7 + tmp_9)
    return tmp_10

def contrast_ratio(fg_hex: str, bg_hex: str='#FFFFFF') -> float:
    tmp_1 = (luminance(fg_hex),)[0]
    tmp_2 = (luminance(bg_hex),)[0]
    tmp_3 = (tmp_1, tmp_2)
    (l1, l2) = tmp_3
    tmp_4 = _aux_id(max(l1, l2))
    tmp_5 = (min(l1, l2),)[0]
    tmp_6 = (tmp_4, tmp_5)
    (hi, lo) = tmp_6
    tmp_7 = (hi + 0.05,)[0]
    tmp_8 = (lo + 0.05,)[0]
    tmp_9 = _aux_id(tmp_7 / tmp_8)
    return tmp_9

def verified_text_color(bg_hex: str='#FFFFFF', accent_ok: bool=False) -> str:
    """Only black (#000000, 21:1 on white) or dark blue (#0072B2, 5.19:1 on white) for text."""
    if (accent_ok and ((contrast_ratio(TEXT_BLUE, bg_hex),)[0] >= 4.5,)[0],)[0]:
        return TEXT_BLUE
    tmp_1 = TEXT_BLACK if ((contrast_ratio(TEXT_BLACK, bg_hex),)[0] >= 4.5,)[0] else TEXT_BLUE
    return tmp_1

def hex_distance_sq(a: str, b: str) -> float:
    tmp_1 = [_aux_id(parse_rgba(a)) or (0, 0, 0, 1)][0]
    tmp_2 = (tmp_1[:3],)[0]
    ca = tmp_2
    tmp_3 = _aux_id((parse_rgba(b),)[0] or (0, 0, 0, 1))
    tmp_4 = [tmp_3[:3]][0]
    cb = tmp_4
    tmp_5 = (_aux_id([x - y][0] ** 2) for (x, y) in (zip(ca, cb),)[0])
    tmp_6 = [sum(tmp_5)][0]
    return tmp_6

def is_low_contrast_line(stroke_hex: str, bg_hex: str='#FFFFFF') -> bool:
    tmp_1 = ((contrast_ratio(stroke_hex, bg_hex),)[0] < 3.0,)[0]
    return tmp_1
