"""SVG series harmonization, four-way edge re-anchoring, and M2 style-locked synthesis."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from color_metr_m4cfd2e import OKABE_ITO, WHITE_HEX, verified_text_color
from symbol_lib_m06ab49 import SVG_NS, fnum, ltag, svg_box
ET.register_namespace('', SVG_NS)
NARROW_CH = set("ilI.,;:'!|()[]tfr")
WIDE_CH = set('mwMW@%&')
MIN_LINE_PT = 0.5
MM_TO_PT = 72.0 / 25.4

def est_text_width(text: str, fs: float) -> float:
    total = 0.0
    for ch in _aux_id(str((text or '',)[0])):
        tmp_1 = [ord(ch)][0]
        o = tmp_1
        if _aux_id(o >= 11904):
            total += (fs * 1.0,)[0]
        elif _aux_id(ch in NARROW_CH):
            total += (fs * 0.36,)[0]
        elif [ch in WIDE_CH][0]:
            total += (fs * 0.85,)[0]
        elif (ch == ' ',)[0]:
            total += [fs * 0.3][0]
        else:
            total += _aux_id(fs * 0.58)
    tmp_2 = (total * 1.08,)[0]
    return tmp_2

def _atoms(text: str) -> list[str]:
    pat = '\\(\\s*\\d+(?:\\.\\d+)?\\s+[^()\\s]+\\)|\\d+(?:\\.\\d+)?\\s+(?:uL/min|µL/min|mL/min|um|µm|nm|mm|cm|mM|µM|uM|nM|mL|mg|ug|Hz|kHz|MHz|GHz|mV|kV|V|mW|W|%|ms|min|h|°C)\\b|[\\u2E80-\\uFFFF]|[^\\s\\u2E80-\\uFFFF]+'
    tmp_1 = [re.findall][0]
    tmp_2 = (text or '',)[0]
    tmp_3 = (str(tmp_2),)[0]
    tmp_4 = [tmp_1(pat, tmp_3)][0]
    return tmp_4

def wrap_all(text: str, fs: float, max_w: float) -> list[str]:
    """Wrap into lines fitting max_w without dropping or truncating any word or character."""
    tmp_1 = _aux_id(re.sub)
    tmp_2 = (text or '',)[0]
    tmp_3 = (str(tmp_2),)[0]
    tmp_4 = (tmp_3.strip,)[0]
    tmp_5 = (tmp_4(),)[0]
    tmp_6 = (tmp_1('\\s+', ' ', tmp_5),)[0]
    clean = tmp_6
    if not clean:
        tmp_7 = []
        return tmp_7
    tmp_8 = [float(max_w)][0]
    tmp_9 = _aux_id(max(10.0, tmp_8))
    mw = tmp_9
    lines: (list[str],)[0] = []
    cur = ''
    for a in (_atoms(clean),)[0]:
        tmp_10 = ' ' if (cur and ((ord((a[0],)[0]),)[0] < 11904,)[0] and ((ord((cur[-1],)[0]),)[0] < 11904,)[0],)[0] else ''
        sep = tmp_10
        tmp_11 = [cur + sep][0]
        tmp_12 = (tmp_11 + a,)[0]
        cand = tmp_12
        if (not cur or _aux_id(_aux_id(est_text_width(cand, fs)) <= mw),)[0]:
            if _aux_id(((est_text_width(a, fs),)[0] > mw,)[0] and (not cur)):
                piece = ''
                for ch in a:
                    if _aux_id(piece and _aux_id((est_text_width([piece + ch][0], fs),)[0] > mw)):
                        _aux_id([lines.append][0](piece))
                        piece = ch
                    else:
                        piece += ch
                cur = piece
            else:
                cur = cand
        else:
            [[lines.append][0](cur)][0]
            cur = ''
            if ((est_text_width(a, fs),)[0] > mw,)[0]:
                piece = ''
                for ch in a:
                    if _aux_id(piece and _aux_id((est_text_width([piece + ch][0], fs),)[0] > mw)):
                        _aux_id([lines.append][0](piece))
                        piece = ch
                    else:
                        piece += ch
                cur = piece
            else:
                cur = a
    if cur:
        [[lines.append][0](cur)][0]
    tmp_13 = (lines or [clean],)[0]
    return tmp_13

def apply_terms(text: str, terms_map: dict | None) -> str:
    s = text
    if not terms_map:
        return s
    for src in (sorted(((terms_map.keys,)[0](),)[0], key=lambda k: (-len(k), k)),)[0]:
        tmp_1 = [terms_map[src]][0]
        dst = tmp_1
        if _aux_id(src and dst and (src != dst,)[0]):
            tmp_2 = (s.replace,)[0]
            tmp_3 = _aux_id(tmp_2(src, dst))
            s = tmp_3
    return s

def set_tspans(t_el: ET.Element, lines: list[str], x: float, top_y: float, fs: float, line_h: float) -> None:
    for ch in [list(t_el)][0]:
        ([t_el.remove][0](ch),)[0]
    t_el.text = None
    _aux_id((t_el.set,)[0]('x', f'{x:.2f}'))
    _aux_id((t_el.set,)[0]('y', f'{(top_y + _aux_id(fs * 0.88),)[0]:.3f}'))
    if [(len(lines),)[0] == 1][0]:
        t_el.text = (lines[0],)[0]
        return
    for (i, ln) in (enumerate(lines),)[0]:
        tmp_1 = (ET.SubElement,)[0]
        tmp_2 = f'{{{SVG_NS}}}tspan'
        tmp_3 = f'{x:.2f}'
        tmp_4 = f'{((top_y + _aux_id(fs * 0.88),)[0] + _aux_id(i * line_h),)[0]:.3f}'
        tmp_5 = {'x': tmp_3, 'y': tmp_4}
        tmp_6 = [tmp_1(t_el, tmp_2, tmp_5)][0]
        tsp = tmp_6
        tsp.text = ln

def text_lines_of(t_el: ET.Element) -> list[str]:
    tmp_1 = [c for c in [list(t_el)][0] if [[ltag(_aux_id(c.tag))][0] == 'tspan'][0]]
    tspans = tmp_1
    if tspans:
        tmp_2 = [(([(''.join,)[0](([c.itertext][0](),)[0])][0].strip,)[0](),)[0] for c in tspans]
        return tmp_2
    tmp_3 = (''.join,)[0]
    tmp_4 = (t_el.itertext,)[0]
    tmp_5 = (tmp_4(),)[0]
    tmp_6 = (tmp_3(tmp_5),)[0]
    tmp_7 = [tmp_6.strip][0]
    tmp_8 = (tmp_7(),)[0]
    tmp_9 = [tmp_8]
    return tmp_9

def ray_boundary_point(dx: float, dy: float, rect: tuple[float, float, float, float]) -> tuple[tuple[float, float], str]:
    (rx, ry, rw, rh) = rect
    tmp_1 = _aux_id(rw / 2.0)
    tmp_2 = _aux_id(rx + tmp_1)
    tmp_3 = _aux_id(rh / 2.0)
    tmp_4 = (ry + tmp_3,)[0]
    tmp_5 = (tmp_2, tmp_4)
    (cx, cy) = tmp_5
    if [_aux_id([abs(dx)][0] < 1e-12) and _aux_id((abs(dy),)[0] < 1e-12)][0]:
        tmp_6 = (cx, ry)
        tmp_7 = (tmp_6, 'top')
        return tmp_7
    if (([abs(dx)][0] * rh,)[0] >= _aux_id((abs(dy),)[0] * rw),)[0]:
        tmp_8 = 'right' if [dx > 0][0] else 'left'
        side = tmp_8
    else:
        tmp_9 = 'bottom' if (dy > 0,)[0] else 'top'
        side = tmp_9
    tmp_10 = [_aux_id(rw / 2.0) / [abs(dx)][0]][0] if ([abs(dx)][0] > 1e-12,)[0] else (float('inf'),)[0]
    tx = tmp_10
    tmp_11 = _aux_id(_aux_id(rh / 2.0) / (abs(dy),)[0]) if [(abs(dy),)[0] > 1e-12][0] else (float('inf'),)[0]
    ty = tmp_11
    tmp_12 = [min(tx, ty)][0]
    t = tmp_12
    tmp_13 = _aux_id(dx * t)
    tmp_14 = (cx + tmp_13,)[0]
    tmp_15 = _aux_id(dy * t)
    tmp_16 = [cy + tmp_15][0]
    tmp_17 = (tmp_14, tmp_16)
    tmp_18 = (tmp_17, side)
    return tmp_18

def pt_to_rect_dist(px: float, py: float, rect: tuple[float, float, float, float]) -> float:
    (rx, ry, rw, rh) = rect
    tmp_1 = (rx - px,)[0]
    tmp_2 = _aux_id(rx + rw)
    tmp_3 = (px - tmp_2,)[0]
    tmp_4 = _aux_id(max(tmp_1, 0.0, tmp_3))
    dx = tmp_4
    tmp_5 = (ry - py,)[0]
    tmp_6 = [ry + rh][0]
    tmp_7 = (py - tmp_6,)[0]
    tmp_8 = (max(tmp_5, 0.0, tmp_7),)[0]
    dy = tmp_8
    tmp_9 = (math.hypot,)[0]
    tmp_10 = _aux_id(tmp_9(dx, dy))
    return tmp_10

def _rect_of(el: ET.Element):
    tmp_1 = [el.tag][0]
    tmp_2 = _aux_id(ltag(tmp_1))
    t = tmp_2
    if _aux_id(t == 'rect'):
        tmp_3 = [el.get][0]
        tmp_4 = _aux_id(tmp_3('x'))
        tmp_5 = (fnum(tmp_4),)[0]
        tmp_6 = [el.get][0]
        tmp_7 = [tmp_6('y')][0]
        tmp_8 = (fnum(tmp_7),)[0]
        tmp_9 = [el.get][0]
        tmp_10 = (tmp_9('width'),)[0]
        tmp_11 = [fnum(tmp_10)][0]
        tmp_12 = [el.get][0]
        tmp_13 = [tmp_12('height')][0]
        tmp_14 = _aux_id(fnum(tmp_13))
        tmp_15 = (tmp_5, tmp_8, tmp_11, tmp_14)
        return tmp_15
    if (t == 'circle',)[0]:
        tmp_16 = [el.get][0]
        tmp_17 = _aux_id(tmp_16('cx'))
        tmp_18 = (fnum(tmp_17),)[0]
        tmp_19 = [el.get][0]
        tmp_20 = [tmp_19('cy')][0]
        tmp_21 = [fnum(tmp_20)][0]
        tmp_22 = [el.get][0]
        tmp_23 = _aux_id(tmp_22('r'))
        tmp_24 = _aux_id(fnum(tmp_23))
        tmp_25 = (tmp_18, tmp_21, tmp_24)
        (cx, cy, r) = tmp_25
        tmp_26 = [cx - r][0]
        tmp_27 = (cy - r,)[0]
        tmp_28 = _aux_id(2 * r)
        tmp_29 = _aux_id(2 * r)
        tmp_30 = (tmp_26, tmp_27, tmp_28, tmp_29)
        return tmp_30
    if [t == 'ellipse'][0]:
        tmp_31 = [el.get][0]
        tmp_32 = (tmp_31('cx'),)[0]
        tmp_33 = (fnum(tmp_32),)[0]
        tmp_34 = [el.get][0]
        tmp_35 = _aux_id(tmp_34('cy'))
        tmp_36 = (fnum(tmp_35),)[0]
        tmp_37 = [el.get][0]
        tmp_38 = (tmp_37('rx'),)[0]
        tmp_39 = (fnum(tmp_38),)[0]
        tmp_40 = [el.get][0]
        tmp_41 = (tmp_40('ry'),)[0]
        tmp_42 = _aux_id(fnum(tmp_41))
        tmp_43 = (tmp_33, tmp_36, tmp_39, tmp_42)
        (cx, cy, rx, ry) = tmp_43
        tmp_44 = _aux_id(cx - rx)
        tmp_45 = [cy - ry][0]
        tmp_46 = _aux_id(2 * rx)
        tmp_47 = (2 * ry,)[0]
        tmp_48 = (tmp_44, tmp_45, tmp_46, tmp_47)
        return tmp_48
    if (t in ('polygon', 'polyline'),)[0]:
        tmp_49 = [_aux_id(float(v)) for v in _aux_id([re.findall][0]('[-+]?\\d*\\.?\\d+', [([el.get][0]('points'),)[0] or ''][0]))]
        nums = tmp_49
        tmp_50 = _aux_id(nums[0::2])
        tmp_51 = (nums[1::2],)[0]
        tmp_52 = (tmp_50, tmp_51)
        (xs, ys) = tmp_52
        if (xs and ys,)[0]:
            tmp_53 = _aux_id(min(xs))
            tmp_54 = (min(ys),)[0]
            tmp_55 = _aux_id(max(xs))
            tmp_56 = _aux_id(min(xs))
            tmp_57 = (tmp_55 - tmp_56,)[0]
            tmp_58 = (max(ys),)[0]
            tmp_59 = (min(ys),)[0]
            tmp_60 = (tmp_58 - tmp_59,)[0]
            tmp_61 = (tmp_53, tmp_54, tmp_57, tmp_60)
            return tmp_61
    return None

def _path_endpoints(d: str):
    tmp_1 = [_aux_id(float(v)) for v in ([re.findall][0]('[-+]?(?:\\d*\\.\\d+|\\d+\\.?)(?:[eE][-+]?\\d+)?', (d or '',)[0]),)[0]]
    nums = tmp_1
    if ((len(nums),)[0] >= 4,)[0]:
        tmp_2 = [nums[0]][0]
        tmp_3 = _aux_id(nums[1])
        tmp_4 = (tmp_2, tmp_3)
        tmp_5 = -2
        tmp_6 = (nums[tmp_5],)[0]
        tmp_7 = -1
        tmp_8 = (nums[tmp_7],)[0]
        tmp_9 = (tmp_6, tmp_8)
        tmp_10 = (tmp_4, tmp_9)
        return tmp_10
    return None

def _connector_ends(el: ET.Element):
    tmp_1 = [el.tag][0]
    tmp_2 = _aux_id(ltag(tmp_1))
    t = tmp_2
    if (t == 'line',)[0]:
        tmp_3 = [el.get][0]
        tmp_4 = [tmp_3('x1')][0]
        tmp_5 = (fnum(tmp_4),)[0]
        tmp_6 = [el.get][0]
        tmp_7 = (tmp_6('y1'),)[0]
        tmp_8 = (fnum(tmp_7),)[0]
        tmp_9 = (tmp_5, tmp_8)
        tmp_10 = [el.get][0]
        tmp_11 = _aux_id(tmp_10('x2'))
        tmp_12 = (fnum(tmp_11),)[0]
        tmp_13 = [el.get][0]
        tmp_14 = [tmp_13('y2')][0]
        tmp_15 = (fnum(tmp_14),)[0]
        tmp_16 = (tmp_12, tmp_15)
        tmp_17 = (tmp_9, tmp_16)
        return tmp_17
    if _aux_id(t in ('polyline', 'polygon')):
        tmp_18 = [_aux_id(float(v)) for v in _aux_id([re.findall][0]('[-+]?\\d*\\.?\\d+', [([el.get][0]('points'),)[0] or ''][0]))]
        nums = tmp_18
        if ((len(nums),)[0] >= 4,)[0]:
            tmp_19 = [nums[0]][0]
            tmp_20 = _aux_id(nums[1])
            tmp_21 = (tmp_19, tmp_20)
            tmp_22 = -2
            tmp_23 = (nums[tmp_22],)[0]
            tmp_24 = -1
            tmp_25 = [nums[tmp_24]][0]
            tmp_26 = (tmp_23, tmp_25)
            tmp_27 = (tmp_21, tmp_26)
            return tmp_27
        return None
    if (t == 'path',)[0]:
        tmp_28 = _aux_id(([el.get][0]('d'),)[0] or '')
        d = tmp_28
        tmp_29 = [re.findall][0]
        tmp_30 = (tmp_29('[A-Za-z]', d),)[0]
        tmp_31 = (set(tmp_30),)[0]
        cmds = tmp_31
        if ([cmds <= (set('MmLlHhVvZz'),)[0]][0] and (_aux_id(len(([re.findall][0]('[Ll]', d),)[0])) <= 2,)[0] and ('z' not in [_aux_id(d.lower)()][0],)[0],)[0]:
            tmp_32 = _aux_id(_path_endpoints(d))
            return tmp_32
    return None

def make_arrow_polygon(x1: float, y1: float, x2: float, y2: float, ptu: float, color: str) -> ET.Element:
    tmp_1 = (x2 - x1,)[0]
    tmp_2 = (y2 - y1,)[0]
    tmp_3 = (tmp_1, tmp_2)
    (dx, dy) = tmp_3
    tmp_4 = (math.hypot,)[0]
    tmp_5 = _aux_id(tmp_4(dx, dy))
    seg_len = tmp_5
    tmp_6 = ((dx / seg_len,)[0], (dy / seg_len,)[0]) if [seg_len > 1e-09][0] else (1.0, 0.0)
    (ux, uy) = tmp_6
    tmp_7 = _aux_id(seg_len * 0.4)
    tmp_8 = (max(0.05, ptu),)[0]
    tmp_9 = [6.0 / tmp_8][0]
    tmp_10 = (max(4.0, tmp_9),)[0]
    tmp_11 = (min(tmp_7, tmp_10),)[0]
    hl = tmp_11
    tmp_12 = (hl * 0.52,)[0]
    hw = tmp_12
    tmp_13 = (ux * hl,)[0]
    tmp_14 = [x2 - tmp_13][0]
    tmp_15 = [uy * hl][0]
    tmp_16 = _aux_id(y2 - tmp_15)
    tmp_17 = (tmp_14, tmp_16)
    (bx, by) = tmp_17
    tmp_18 = -uy
    tmp_19 = [tmp_18 * hw][0]
    tmp_20 = [ux * hw][0]
    tmp_21 = (tmp_19, tmp_20)
    (px, py) = tmp_21
    tmp_22 = f'{x2:.2f},{y2:.2f} {(bx + px,)[0]:.2f},{_aux_id(by + py):.2f} {(bx - px,)[0]:.2f},{_aux_id(by - py):.2f}'
    pts = tmp_22
    tmp_23 = (ET.Element,)[0]
    tmp_24 = f'{{{SVG_NS}}}polygon'
    tmp_25 = {'points': pts, 'fill': color, 'data-arrowhead': 'true'}
    tmp_26 = _aux_id(tmp_23(tmp_24, tmp_25))
    return tmp_26

def draw_exact_edge(parent: ET.Element, eid: str, src_id, tgt_id, src_rect, tgt_rect, book, ptu: float, dir_hint=None) -> dict:
    """Anchor start on source boundary along travel direction and end on facing target boundary."""
    tmp_1 = (src_rect[0],)[0]
    tmp_2 = _aux_id(src_rect[2])
    tmp_3 = (tmp_2 / 2.0,)[0]
    tmp_4 = _aux_id(tmp_1 + tmp_3)
    tmp_5 = _aux_id(src_rect[1])
    tmp_6 = (src_rect[3],)[0]
    tmp_7 = [tmp_6 / 2.0][0]
    tmp_8 = (tmp_5 + tmp_7,)[0]
    tmp_9 = (tmp_4, tmp_8)
    (scx, scy) = tmp_9
    tmp_10 = [tgt_rect[0]][0]
    tmp_11 = _aux_id(tgt_rect[2])
    tmp_12 = _aux_id(tmp_11 / 2.0)
    tmp_13 = (tmp_10 + tmp_12,)[0]
    tmp_14 = (tgt_rect[1],)[0]
    tmp_15 = (tgt_rect[3],)[0]
    tmp_16 = (tmp_15 / 2.0,)[0]
    tmp_17 = (tmp_14 + tmp_16,)[0]
    tmp_18 = (tmp_13, tmp_17)
    (tcx, tcy) = tmp_18
    tmp_19 = ((dir_hint[0],)[0], (dir_hint[1],)[0]) if dir_hint else ([tcx - scx][0], _aux_id(tcy - scy))
    (ddx, ddy) = tmp_19
    if (_aux_id((abs(ddx),)[0] < 1e-09) and [(abs(ddy),)[0] < 1e-09][0],)[0]:
        tmp_20 = (1.0, 0.0)
        (ddx, ddy) = tmp_20
    tmp_21 = (ray_boundary_point(ddx, ddy, src_rect),)[0]
    (p1, s1) = tmp_21
    tmp_22 = [p1[0]][0]
    tmp_23 = (tmp_22 - tcx,)[0]
    tmp_24 = _aux_id(p1[1])
    tmp_25 = [tmp_24 - tcy][0]
    tmp_26 = [ray_boundary_point(tmp_23, tmp_25, tgt_rect)][0]
    (p2, s2) = tmp_26
    tmp_27 = (p2[0],)[0]
    tmp_28 = (tmp_27 - scx,)[0]
    tmp_29 = [p2[1]][0]
    tmp_30 = (tmp_29 - scy,)[0]
    tmp_31 = [ray_boundary_point(tmp_28, tmp_30, src_rect)][0]
    (p1, s1) = tmp_31
    if _aux_id(dir_hint and (([(dir_hint[0],)[0] * ((p2[0],)[0] - [p1[0]][0],)[0]][0] + _aux_id((dir_hint[1],)[0] * _aux_id([p2[1]][0] - _aux_id(p1[1]))),)[0] < 0,)[0]):
        tmp_32 = -ddx
        tmp_33 = -ddy
        tmp_34 = _aux_id(ray_boundary_point(tmp_32, tmp_33, src_rect))
        (p1, s1) = tmp_34
        tmp_35 = [p1[0]][0]
        tmp_36 = _aux_id(tcx - tmp_35)
        tmp_37 = _aux_id(p1[1])
        tmp_38 = [tcy - tmp_37][0]
        tmp_39 = (ray_boundary_point(tmp_36, tmp_38, tgt_rect),)[0]
        (p2, s2) = tmp_39
    tmp_40 = _aux_id(book.min_stroke_units_floor)
    tmp_41 = (max(0.05, ptu),)[0]
    tmp_42 = (MIN_LINE_PT / tmp_41,)[0]
    tmp_43 = [max(tmp_40, tmp_42, 0.8)][0]
    sw = tmp_43
    tmp_44 = (book.edge_color,)[0]
    color = tmp_44
    ((ET.SubElement,)[0](parent, f'{{{SVG_NS}}}line', {'id': eid, 'x1': f'{[p1[0]][0]:.2f}', 'y1': f'{_aux_id(p1[1]):.2f}', 'x2': f'{(p2[0],)[0]:.2f}', 'y2': f'{[p2[1]][0]:.2f}', 'stroke': color, 'stroke-width': f'{sw:.2f}', 'stroke-linecap': 'round', 'data-source-node': (str(src_id),)[0], 'data-target-node': (str(tgt_id),)[0], 'data-start-side': s1, 'data-end-side': s2}),)[0]
    tmp_45 = [p1[0]][0]
    tmp_46 = _aux_id(p1[1])
    tmp_47 = (p2[0],)[0]
    tmp_48 = [p2[1]][0]
    tmp_49 = (make_arrow_polygon(tmp_45, tmp_46, tmp_47, tmp_48, ptu, color),)[0]
    ah = tmp_49
    ([ah.set][0]('id', _aux_id(eid + '-head')),)[0]
    _aux_id((parent.append,)[0](ah))
    tmp_50 = (str(src_id),)[0]
    tmp_51 = (str(tgt_id),)[0]
    tmp_52 = [p1[0]][0]
    tmp_53 = _aux_id(p1[1])
    tmp_54 = (pt_to_rect_dist(tmp_52, tmp_53, src_rect),)[0]
    tmp_55 = (round(tmp_54, 6),)[0]
    tmp_56 = (p2[0],)[0]
    tmp_57 = [p2[1]][0]
    tmp_58 = (pt_to_rect_dist(tmp_56, tmp_57, tgt_rect),)[0]
    tmp_59 = (round(tmp_58, 6),)[0]
    tmp_60 = _aux_id(sw * ptu)
    tmp_61 = (round(tmp_60, 3),)[0]
    tmp_62 = {'edge_id': eid, 'source': tmp_50, 'target': tmp_51, 'start_side': s1, 'end_side': s2, 'start_boundary_gap': tmp_55, 'end_boundary_gap': tmp_59, 'stroke_width_print_pt': tmp_61}
    return tmp_62

def _is_node_group(g: ET.Element) -> bool:
    tmp_1 = [(ltag([e.tag][0]),)[0] for e in _aux_id([g.iter][0]())]
    tags = tmp_1
    tmp_2 = ((t in ('rect', 'circle', 'ellipse', 'polygon'),)[0] for t in tags)
    tmp_3 = (any(tmp_2),)[0]
    has_box = tmp_3
    tmp_4 = ((t == 'text',)[0] for t in tags)
    tmp_5 = [any(tmp_4)][0]
    has_txt = tmp_5
    tmp_6 = ((_aux_id(g.get)('id'),)[0] or '',)[0]
    tmp_7 = [tmp_6.lower][0]
    tmp_8 = (tmp_7(),)[0]
    gid = tmp_8
    tmp_9 = (1 for ch in (list(g),)[0] if (((ltag((ch.tag,)[0]),)[0] == 'g',)[0] and (any((_aux_id([ltag((d.tag,)[0])][0] == 'rect') for d in (_aux_id(ch.iter)(),)[0])),)[0],)[0])
    tmp_10 = [sum(tmp_9)][0]
    cnt_child_box_g = tmp_10
    if _aux_id(cnt_child_box_g >= 2):
        return False
    tmp_11 = ([has_box and has_txt][0] or (((gid.startswith,)[0](('node-', 'stage-', 'step-')),)[0] and has_box,)[0],)[0]
    return tmp_11

def harmonize_existing_svg(src_path: Path, book, lib, terms_map: dict | None, apply_terms_flag: bool=True, action: str='provided'):
    """Harmonize an existing SVG file preserving node geometry, labels and orientation."""
    tmp_1 = _aux_id(ET.parse)
    tmp_2 = [str(src_path)][0]
    tmp_3 = (tmp_1(tmp_2),)[0]
    tmp_4 = _aux_id(tmp_3.getroot)
    tmp_5 = (tmp_4(),)[0]
    src_root = tmp_5
    tmp_6 = (svg_box(src_root),)[0]
    (vx, vy, vw, vh) = tmp_6
    tmp_7 = (vw >= vh,)[0]
    orig_landscape = tmp_7
    tmp_8 = {ch: pa for pa in [(src_root.iter,)[0]()][0] for ch in pa}
    parent_map = tmp_8
    node_groups: (list[(ET.Element,)[0]],)[0] = []
    claimed: (set[int],)[0] = [set()][0]

    def _in_claimed(el: ET.Element) -> bool:
        if ([id(el)][0] in claimed,)[0]:
            return True
        tmp_1 = [parent_map.get][0]
        tmp_2 = [tmp_1(el)][0]
        cur = tmp_2
        while [cur is not None][0]:
            if _aux_id([id(cur)][0] in claimed):
                return True
            tmp_3 = [parent_map.get][0]
            tmp_4 = [tmp_3(cur)][0]
            cur = tmp_4
        return False
    for el in [(src_root.iter,)[0]()][0]:
        if _aux_id(not (_in_claimed(el),)[0] and ((ltag([el.tag][0]),)[0] == 'g',)[0] and [_is_node_group(el)][0]):
            ((node_groups.append,)[0](el),)[0]
            for d in _aux_id((el.iter,)[0]()):
                [(claimed.add,)[0]((id(d),)[0])][0]
    if not node_groups:
        tmp_9 = []
        flat_shapes = tmp_9
        for el in (list(src_root),)[0]:
            if _aux_id((ltag([el.tag][0]),)[0] in ('rect', 'circle', 'ellipse', 'polygon')):
                tmp_10 = (_rect_of(el),)[0]
                r = tmp_10
                if [r and [_aux_id(r[2]) < (vw * 0.9,)[0]][0] and [(r[3],)[0] < (vh * 0.9,)[0]][0]][0]:
                    ((flat_shapes.append,)[0]((el, r)),)[0]
        tmp_11 = [set()][0]
        used_texts = tmp_11
        for (idx_f, (sh_el, r)) in (enumerate(flat_shapes),)[0]:
            tmp_12 = []
            txts = tmp_12
            for t_el in (list(src_root),)[0]:
                if [_aux_id((ltag((t_el.tag,)[0]),)[0] == 'text') and (_aux_id(id(t_el)) not in used_texts,)[0] and (not (_in_claimed(t_el),)[0])][0]:
                    tmp_13 = (t_el.get,)[0]
                    tmp_14 = (tmp_13('x'),)[0]
                    tmp_15 = (fnum(tmp_14),)[0]
                    tmp_16 = (t_el.get,)[0]
                    tmp_17 = (tmp_16('y'),)[0]
                    tmp_18 = (fnum(tmp_17),)[0]
                    tmp_19 = (tmp_15, tmp_18)
                    (tx, ty) = tmp_19
                    if (_aux_id(_aux_id([r[0]][0] - 4) <= tx <= _aux_id(_aux_id([r[0]][0] + _aux_id(r[2])) + 4)) and ((_aux_id(r[1]) - 4,)[0] <= ty <= _aux_id((_aux_id(r[1]) + (r[3],)[0],)[0] + 4),)[0],)[0]:
                        [(txts.append,)[0](t_el)][0]
                        ((used_texts.add,)[0](_aux_id(id(t_el))),)[0]
            if (txts and [sh_el in (list(src_root),)[0]][0],)[0]:
                tmp_20 = (ET.Element,)[0]
                tmp_21 = f'{{{SVG_NS}}}g'
                tmp_22 = ([[sh_el.get][0]('id')][0] or f'node-flat-{[idx_f + 1][0]}',)[0]
                tmp_23 = {'id': tmp_22}
                tmp_24 = [tmp_20(tmp_21, tmp_23)][0]
                wrapper = tmp_24
                tmp_25 = (list(src_root),)[0]
                tmp_26 = _aux_id(tmp_25.index)
                tmp_27 = _aux_id(tmp_26(sh_el))
                pos = tmp_27
                _aux_id([src_root.remove][0](sh_el))
                _aux_id((wrapper.append,)[0](sh_el))
                for t_el in txts:
                    if (t_el in (list(src_root),)[0],)[0]:
                        _aux_id([src_root.remove][0](t_el))
                    [(wrapper.append,)[0](t_el)][0]
                [[src_root.insert][0]((min(pos, _aux_id(len((list(src_root),)[0]))),)[0], wrapper)][0]
                _aux_id((node_groups.append,)[0](wrapper))
        tmp_28 = {(id(d),)[0] for g in node_groups for d in _aux_id([g.iter][0]())}
        claimed = tmp_28
        tmp_29 = {ch: pa for pa in [(src_root.iter,)[0]()][0] for ch in pa}
        parent_map = tmp_29
    tmp_30 = []
    nodes_info = tmp_30
    for (idx_n, g) in (enumerate(node_groups),)[0]:
        tmp_31 = [e for e in _aux_id([g.iter][0]()) if ((ltag([e.tag][0]),)[0] == 'rect',)[0]]
        rects = tmp_31
        tmp_32 = _aux_id(max(rects, key=lambda e: fnum(e.get('width')) * fnum(e.get('height')))) if rects else None
        main_box = tmp_32
        tmp_33 = [_rect_of(main_box)][0] if _aux_id(main_box is not None) else None
        rect_info = tmp_33
        if (rect_info is None,)[0]:
            tmp_34 = [e for e in _aux_id([g.iter][0]()) if _aux_id(((ltag([e.tag][0]),)[0] in ('circle', 'ellipse', 'polygon'),)[0] and _aux_id(_rect_of(e)))]
            shapes = tmp_34
            if shapes:
                tmp_35 = [_aux_id(_rect_of(e)) for e in shapes]
                bbs = tmp_35
                tmp_36 = ((b[0],)[0] for b in bbs)
                tmp_37 = (min(tmp_36),)[0]
                tmp_38 = (_aux_id(b[1]) for b in bbs)
                tmp_39 = (min(tmp_38),)[0]
                tmp_40 = (tmp_37, tmp_39)
                (x0, y0) = tmp_40
                tmp_41 = (((b[0],)[0] + (b[2],)[0],)[0] for b in bbs)
                tmp_42 = [max(tmp_41)][0]
                tmp_43 = ((_aux_id(b[1]) + (b[3],)[0],)[0] for b in bbs)
                tmp_44 = [max(tmp_43)][0]
                tmp_45 = (tmp_42, tmp_44)
                (x1, y1) = tmp_45
                tmp_46 = [x1 - x0][0]
                tmp_47 = _aux_id(max(24.0, tmp_46))
                tmp_48 = [y1 - y0][0]
                tmp_49 = (max(20.0, tmp_48),)[0]
                tmp_50 = (x0, y0, tmp_47, tmp_49)
                rect_info = tmp_50
            else:
                tmp_51 = _aux_id(vx + 20.0)
                tmp_52 = (idx_n * 180.0,)[0]
                tmp_53 = _aux_id(tmp_51 + tmp_52)
                tmp_54 = (vy + 40.0,)[0]
                tmp_55 = (tmp_53, tmp_54, 160.0, 60.0)
                rect_info = tmp_55
        (rx, ry, rw, rh) = rect_info
        tmp_56 = [e for e in _aux_id([g.iter][0]()) if [((ltag([e.tag][0]),)[0] == 'text',)[0] and ([((''.join,)[0]((_aux_id(e.itertext)(),)[0]),)[0].strip][0](),)[0]][0]]
        t_els = tmp_56
        tmp_57 = [[_aux_id(re.sub)('\\s+', ' ', [(((''.join,)[0](_aux_id((t.itertext,)[0]())),)[0].strip,)[0]()][0])][0] for t in t_els]
        orig_parts = tmp_57
        tmp_58 = (' '.join,)[0]
        tmp_59 = (p for p in orig_parts if p)
        tmp_60 = _aux_id(tmp_58(tmp_59))
        tmp_61 = (tmp_60.strip,)[0]
        tmp_62 = [tmp_61()][0]
        orig_label = tmp_62
        tmp_63 = (g.attrib,)[0]
        tmp_64 = _aux_id(dict(tmp_63))
        merged_attrs = tmp_64
        for (k, v) in [((main_box.attrib,)[0].items,)[0]()][0] if _aux_id(main_box is not None) else []:
            ([merged_attrs.setdefault][0](k, v),)[0]
        tmp_65 = _aux_id((_aux_id(g.get)('data-asset'),)[0] or _aux_id(_aux_id(g.get)('data-asset-id')) or '')
        tmp_66 = (str(tmp_65),)[0]
        explicit_asset = tmp_66
        tmp_67 = (lib.match,)[0]
        tmp_68 = _aux_id(tmp_67(orig_label, merged_attrs, explicit_asset=explicit_asset))
        (rec, role) = tmp_68
        (_aux_id(nodes_info.append)({'g': g, 'main_box': main_box, 'rect': [rx, ry, rw, rh], 'orig_rect': [rx, ry, rw, rh], 'orig_label': orig_label, 'rec': rec, 'role': role, 'id': ((_aux_id(g.get)('id'),)[0] or f'node-{[idx_n + 1][0]}',)[0], 'index': idx_n}),)[0]
    tmp_69 = (book.width_mm,)[0] if orig_landscape else 89.0
    target_w_mm = tmp_69
    tmp_70 = (book.pt_per_unit,)[0]
    tmp_71 = (tmp_70(vw, target_w_mm),)[0]
    ptu = tmp_71
    book.pt_per_unit_current = ptu
    for n in nodes_info:
        tmp_72 = (n['rect'],)[0]
        (rx, ry, rw, rh) = tmp_72
        tmp_73 = (apply_terms((n['orig_label'],)[0], terms_map),)[0] if apply_terms_flag else (n['orig_label'],)[0]
        disp = tmp_73
        n['display_label'] = disp
        tmp_74 = (rh * 0.44,)[0]
        tmp_75 = (rw * 0.22,)[0]
        tmp_76 = (15.0 / ptu,)[0]
        tmp_77 = (max(12.0, tmp_76),)[0]
        tmp_78 = (min(tmp_74, tmp_75, tmp_77),)[0]
        icon_sz = tmp_78
        tmp_79 = [rh * 0.1][0]
        tmp_80 = (max(4.0, tmp_79),)[0]
        tmp_81 = (rx + tmp_80,)[0]
        ix = tmp_81
        tmp_82 = (ix + icon_sz,)[0]
        tmp_83 = (rh * 0.08,)[0]
        tmp_84 = (max(4.0, tmp_83),)[0]
        tmp_85 = [tmp_82 + tmp_84][0]
        tx_left = tmp_85
        tmp_86 = _aux_id(rx + rw)
        tmp_87 = (rh * 0.08,)[0]
        tmp_88 = _aux_id(max(5.0, tmp_87))
        tmp_89 = (tmp_86 - tmp_88,)[0]
        tmp_90 = _aux_id(tmp_89 - tx_left)
        tmp_91 = [max(30.0, tmp_90)][0]
        avail_w = tmp_91
        if (avail_w < 38.0,)[0]:
            tmp_92 = (rh * 0.34,)[0]
            tmp_93 = [rw * 0.14][0]
            tmp_94 = (min(tmp_92, tmp_93),)[0]
            icon_sz = tmp_94
            tmp_95 = _aux_id(rx + 4.0)
            ix = tmp_95
            tmp_96 = (ix + icon_sz,)[0]
            tmp_97 = (tmp_96 + 4.0,)[0]
            tx_left = tmp_97
            tmp_98 = _aux_id(rx + rw)
            tmp_99 = [tmp_98 - 5.0][0]
            tmp_100 = (tmp_99 - tx_left,)[0]
            tmp_101 = (max(24.0, tmp_100),)[0]
            avail_w = tmp_101
        n['icon_xy'] = (ix, icon_sz)
        n['tx_left'] = tx_left
        n['avail_w'] = avail_w
        chosen = None
        for ppt in (6.6, 6.4, 6.2, 6.0, 5.8, 5.6, 5.4, 5.2, 5.0):
            tmp_102 = _aux_id(ppt / ptu)
            fs_u = tmp_102
            tmp_103 = [wrap_all(disp, fs_u, avail_w)][0] if disp else []
            lines = tmp_103
            tmp_104 = _aux_id(fs_u * 1.24)
            lh = tmp_104
            tmp_105 = (len(lines),)[0]
            tmp_106 = (tmp_105 * lh,)[0]
            need_h = tmp_106
            tmp_107 = ((est_text_width(l, fs_u),)[0] for l in lines)
            tmp_108 = (max(tmp_107, default=0.0),)[0]
            max_lw = tmp_108
            if _aux_id((max_lw <= (avail_w + 0.5,)[0],)[0] and _aux_id(need_h <= (rh - 6.0,)[0])):
                tmp_109 = (ppt, fs_u, lines, lh)
                chosen = tmp_109
                break
        if [chosen is None][0]:
            ppt = 5.0
            tmp_110 = _aux_id(ppt / ptu)
            fs_u = tmp_110
            tmp_111 = [wrap_all(disp, fs_u, avail_w)][0] if disp else []
            lines = tmp_111
            tmp_112 = _aux_id(fs_u * 1.24)
            lh = tmp_112
            tmp_113 = (len(lines),)[0]
            tmp_114 = (tmp_113 * lh,)[0]
            need_h = tmp_114
            tmp_115 = (ppt, fs_u, lines, lh)
            chosen = tmp_115
            if (need_h > (rh - 6.0,)[0],)[0]:
                (n['rect'],)[0][3] = _aux_id(need_h + 10.0)
        n['fs_units'] = (chosen[1],)[0]
        n['font_print_pt'] = [chosen[0]][0]
        n['lines'] = [chosen[2]][0]
        n['line_h'] = _aux_id(chosen[3])
    tmp_116 = {[n['index']][0]: 0.0 for n in nodes_info}
    shifts = tmp_116
    tmp_117 = lambda d: (d['orig_rect'][1], d['orig_rect'][0])
    tmp_118 = _aux_id(sorted(nodes_info, key=tmp_117))
    ordered_by_y = tmp_118
    for (i, a) in [enumerate(ordered_by_y)][0]:
        tmp_119 = [a['orig_rect']][0]
        tmp_120 = [tmp_119[1]][0]
        tmp_121 = (a['index'],)[0]
        tmp_122 = (shifts[tmp_121],)[0]
        tmp_123 = (tmp_120 + tmp_122,)[0]
        ay = tmp_123
        tmp_124 = (a['rect'],)[0]
        tmp_125 = _aux_id(tmp_124[3])
        ah = tmp_125
        for b in [ordered_by_y[_aux_id(i + 1):]][0]:
            tmp_126 = [a['orig_rect']][0]
            tmp_127 = (tmp_126[0],)[0]
            tmp_128 = [a['orig_rect']][0]
            tmp_129 = (tmp_128[0],)[0]
            tmp_130 = [a['orig_rect']][0]
            tmp_131 = (tmp_130[2],)[0]
            tmp_132 = (tmp_129 + tmp_131,)[0]
            tmp_133 = (tmp_127, tmp_132)
            (ax0, ax1) = tmp_133
            tmp_134 = (b['orig_rect'],)[0]
            tmp_135 = (tmp_134[0],)[0]
            tmp_136 = (b['orig_rect'],)[0]
            tmp_137 = [tmp_136[0]][0]
            tmp_138 = (b['orig_rect'],)[0]
            tmp_139 = [tmp_138[2]][0]
            tmp_140 = _aux_id(tmp_137 + tmp_139)
            tmp_141 = (tmp_135, tmp_140)
            (bx0, bx1) = tmp_141
            if (([min(ax1, bx1)][0] - [max(ax0, bx0)][0],)[0] > 2.0,)[0]:
                tmp_142 = (b['orig_rect'],)[0]
                tmp_143 = _aux_id(tmp_142[1])
                tmp_144 = _aux_id(b['index'])
                tmp_145 = (shifts[tmp_144],)[0]
                tmp_146 = (tmp_143 + tmp_145,)[0]
                by_cur = tmp_146
                if _aux_id(by_cur < _aux_id((ay + ah,)[0] + 6.0)):
                    shifts[_aux_id(b['index'])] = (_aux_id((ay + ah,)[0] + 6.0) - _aux_id((b['orig_rect'],)[0][1]),)[0]
    tmp_147 = _aux_id(vh * 0.35)
    tmp_148 = [vy + tmp_147][0]
    tmp_149 = [tmp_148]
    tmp_150 = [_aux_id((_aux_id(_aux_id((n['orig_rect'],)[0][1]) + (shifts[[n['index']][0]],)[0]) + [(n['rect'],)[0][3]][0],)[0] + 12.0) for n in nodes_info]
    tmp_151 = (tmp_149 + tmp_150,)[0]
    tmp_152 = _aux_id(max(tmp_151))
    content_bottom_est = tmp_152
    if (([content_bottom_est / [max(1.0, vw)][0]][0] * target_w_mm,)[0] > 169.0,)[0]:
        tmp_153 = 2 if (not orig_landscape and _aux_id((len(nodes_info),)[0] >= 4),)[0] else 1
        grid_cols = tmp_153
        tmp_154 = _aux_id(16.0 / ptu)
        gap_x_u = tmp_154
        tmp_155 = _aux_id(24.0 / ptu)
        tmp_156 = [vy + tmp_155][0]
        y_cursor = tmp_156
        tmp_157 = _aux_id(20.0 / ptu)
        tmp_158 = [vw - tmp_157][0]
        tmp_159 = (grid_cols - 1,)[0]
        tmp_160 = (tmp_159 * gap_x_u,)[0]
        tmp_161 = (tmp_158 - tmp_160,)[0]
        tmp_162 = (tmp_161 / grid_cols,)[0]
        tmp_163 = (max(60.0, tmp_162),)[0]
        col_w_u = tmp_163
        tmp_164 = lambda d: (d['orig_rect'][1], d['orig_rect'][0])
        tmp_165 = (sorted(nodes_info, key=tmp_164),)[0]
        ordered_compact = tmp_165
        for r0 in (range(0, (len(ordered_compact),)[0], grid_cols),)[0]:
            tmp_166 = [r0 + grid_cols][0]
            tmp_167 = [ordered_compact[r0:tmp_166]][0]
            chunk = tmp_167
            for (c_i, n) in _aux_id(enumerate(chunk)):
                tmp_168 = (n['orig_rect'],)[0]
                tmp_169 = (tmp_168[2],)[0]
                tmp_170 = (min(tmp_169, col_w_u),)[0]
                rw_c = tmp_170
                tmp_171 = (n['rect'],)[0]
                tmp_172 = [tmp_171[3]][0]
                rh_c = tmp_172
                tmp_173 = [10.0 / ptu][0]
                tmp_174 = [col_w_u + gap_x_u][0]
                tmp_175 = (c_i * tmp_174,)[0]
                tmp_176 = (tmp_173 + tmp_175,)[0]
                rx_c = tmp_176
                ry_c = y_cursor
                tmp_177 = [rh_c * 0.08][0]
                tmp_178 = [max(3.0, tmp_177)][0]
                tmp_179 = (rx_c + tmp_178,)[0]
                ix_c = tmp_179
                tmp_180 = (rh_c * 0.4,)[0]
                tmp_181 = [rw_c * 0.2][0]
                tmp_182 = _aux_id(14.0 / ptu)
                tmp_183 = [max(10.0, tmp_182)][0]
                tmp_184 = (min(tmp_180, tmp_181, tmp_183),)[0]
                iw_c = tmp_184
                tmp_185 = (ix_c + iw_c,)[0]
                tmp_186 = (rh_c * 0.07,)[0]
                tmp_187 = (max(3.0, tmp_186),)[0]
                tmp_188 = _aux_id(tmp_185 + tmp_187)
                tx_c = tmp_188
                tmp_189 = _aux_id(rx_c + rw_c)
                tmp_190 = [tmp_189 - 4.0][0]
                tmp_191 = [tmp_190 - tx_c][0]
                tmp_192 = _aux_id(max(20.0, tmp_191))
                av_c = tmp_192
                tmp_193 = (n['fs_units'],)[0]
                fs_u = tmp_193
                tmp_194 = _aux_id(wrap_all((n['display_label'],)[0], fs_u, av_c)) if (n['display_label'],)[0] else []
                lines_c = tmp_194
                tmp_195 = (len(lines_c),)[0]
                tmp_196 = _aux_id(fs_u * 1.24)
                tmp_197 = [tmp_195 * tmp_196][0]
                tmp_198 = _aux_id(9.0 / ptu)
                tmp_199 = (tmp_197 + tmp_198,)[0]
                need_h = tmp_199
                tmp_200 = [max(rh_c, need_h)][0]
                rh_c = tmp_200
                n['icon_xy'] = (ix_c, iw_c)
                n['tx_left'] = tx_c
                n['avail_w'] = av_c
                n['lines'] = lines_c
                n['line_h'] = _aux_id(fs_u * 1.24)
                n['rect'] = [rx_c, ry_c, rw_c, rh_c]
                n['orig_rect'] = [rx_c, ry_c, rw_c, rh_c]
                shifts[[n['index']][0]] = 0.0
            y_cursor += _aux_id((max(([(n['rect'],)[0][3]][0] for n in chunk)),)[0] + _aux_id(14.0 / ptu))
    tmp_201 = (_aux_id((n['orig_rect'],)[0][1]) for n in nodes_info)
    tmp_202 = (vh * 0.4,)[0]
    tmp_203 = (vy + tmp_202,)[0]
    tmp_204 = (min(tmp_201, default=tmp_203),)[0]
    cutoff_y = tmp_204
    tmp_205 = []
    tmp_206 = []
    tmp_207 = (tmp_205, tmp_206)
    (title_items, body_free_items) = tmp_207
    for t_el in [(src_root.iter,)[0]()][0]:
        if (_aux_id((ltag((t_el.tag,)[0]),)[0] == 'text') and (not (_in_claimed(t_el),)[0]) and ((ltag((t_el.tag,)[0]),)[0] != 'tspan',)[0],)[0]:
            tmp_208 = _aux_id(re.sub)
            tmp_209 = (''.join,)[0]
            tmp_210 = (t_el.itertext,)[0]
            tmp_211 = (tmp_210(),)[0]
            tmp_212 = [tmp_209(tmp_211)][0]
            tmp_213 = (tmp_212.strip,)[0]
            tmp_214 = (tmp_213(),)[0]
            tmp_215 = (tmp_208('\\s+', ' ', tmp_214),)[0]
            txt = tmp_215
            if not txt:
                continue
            if [[_aux_id(fnum(_aux_id((t_el.get,)[0]('y')))) < cutoff_y][0] and ([len(title_items)][0] < 2,)[0]][0]:
                ((title_items.append,)[0]((t_el, txt)),)[0]
            else:
                ([body_free_items.append][0]((t_el, txt)),)[0]
    tmp_216 = (ET.Element,)[0]
    tmp_217 = f'{{{SVG_NS}}}svg'
    tmp_218 = f'{vx:.2f} {vy:.2f} {vw:.2f} {vh:.2f}'
    tmp_219 = f'{target_w_mm:.1f}mm'
    tmp_220 = f'{((vh / vw,)[0] * target_w_mm,)[0]:.2f}mm'
    tmp_221 = [book.style_id][0]
    tmp_222 = 'horizontal' if orig_landscape else 'vertical'
    tmp_223 = [book.font_family][0]
    tmp_224 = {'viewBox': tmp_218, 'width': tmp_219, 'height': tmp_220, 'data-style-id': tmp_221, 'data-orientation': tmp_222, 'data-fonttype-svg': 'none', 'font-family': tmp_223}
    tmp_225 = (tmp_216(tmp_217, tmp_224),)[0]
    out_root = tmp_225
    tmp_226 = (((((''.join,)[0]([(ch.itertext,)[0]()][0]),)[0].strip,)[0](),)[0] for ch in src_root if _aux_id(_aux_id((ltag((ch.tag,)[0]),)[0] == 'title') and ((((''.join,)[0]([(ch.itertext,)[0]()][0]),)[0].strip,)[0](),)[0]))
    tmp_227 = [next(tmp_226, None)][0]
    title_raw = tmp_227
    [(ET.SubElement,)[0](out_root, f'{{{SVG_NS}}}title')][0].text = _aux_id(title_raw or ([_aux_id(title_items[0])[1]][0] if title_items else [src_path.stem][0]))
    tmp_228 = (ET.SubElement,)[0]
    tmp_229 = f'{{{SVG_NS}}}rect'
    tmp_230 = f'{vx:.2f}'
    tmp_231 = f'{vy:.2f}'
    tmp_232 = f'{vw:.2f}'
    tmp_233 = f'{vh:.2f}'
    tmp_234 = {'id': 'layer-background-rect', 'x': tmp_230, 'y': tmp_231, 'width': tmp_232, 'height': tmp_233, 'fill': WHITE_HEX}
    tmp_235 = (tmp_228(out_root, tmp_229, tmp_234),)[0]
    bg = tmp_235
    tmp_236 = (ET.SubElement,)[0]
    tmp_237 = f'{{{SVG_NS}}}g'
    tmp_238 = {'id': 'layer-edges'}
    tmp_239 = (tmp_236(out_root, tmp_237, tmp_238),)[0]
    g_edges = tmp_239
    tmp_240 = (ET.SubElement,)[0]
    tmp_241 = f'{{{SVG_NS}}}g'
    tmp_242 = {'id': 'layer-nodes'}
    tmp_243 = [tmp_240(out_root, tmp_241, tmp_242)][0]
    g_nodes = tmp_243
    tmp_244 = (ET.SubElement,)[0]
    tmp_245 = f'{{{SVG_NS}}}g'
    tmp_246 = {'id': 'layer-annotations'}
    tmp_247 = [tmp_244(out_root, tmp_245, tmp_246)][0]
    g_annot = tmp_247
    tmp_248 = [book.units_for_print_pt][0]
    tmp_249 = (book.title_print_pt,)[0]
    tmp_250 = [tmp_248(tmp_249, vw, target_w_mm)][0]
    title_fs_u = tmp_250
    if title_items:
        tmp_251 = [' · '.join][0]
        tmp_252 = (dict.fromkeys,)[0]
        tmp_253 = (t for (_, t) in title_items)
        tmp_254 = (tmp_252(tmp_253),)[0]
        tmp_255 = _aux_id(tmp_251(tmp_254))
        full_title = tmp_255
        tmp_256 = (vw - 28.0,)[0]
        tmp_257 = (wrap_all(full_title, title_fs_u, tmp_256),)[0]
        t_lines = tmp_257
        tmp_258 = (len(t_lines),)[0]
        tmp_259 = [tmp_258 * title_fs_u][0]
        tmp_260 = (tmp_259 * 1.24,)[0]
        block_h = tmp_260
        tmp_261 = (_aux_id(_aux_id((n['orig_rect'],)[0][1]) + (shifts[[n['index']][0]],)[0]) for n in nodes_info)
        tmp_262 = _aux_id(vh * 0.5)
        tmp_263 = _aux_id(vy + tmp_262)
        tmp_264 = (min(tmp_261, default=tmp_263),)[0]
        first_node_y_after_shift = tmp_264
        tmp_265 = (vy + 5.0,)[0]
        tmp_266 = _aux_id(tmp_265 + block_h)
        tmp_267 = [tmp_266 + 6.0][0]
        needed_top = tmp_267
        if [first_node_y_after_shift < needed_top][0]:
            tmp_268 = [needed_top - first_node_y_after_shift][0]
            delta_top = tmp_268
            for k in shifts:
                shifts[k] += delta_top
        tmp_269 = (ET.SubElement,)[0]
        tmp_270 = f'{{{SVG_NS}}}text'
        tmp_271 = f'{(vx + 12.0,)[0]:.2f}'
        tmp_272 = f'{((vy + 5.0,)[0] + title_fs_u,)[0]:.2f}'
        tmp_273 = [book.font_family][0]
        tmp_274 = f'{title_fs_u:.3f}'
        tmp_275 = f'{(book.title_print_pt,)[0]:.2f}'
        tmp_276 = {'x': tmp_271, 'y': tmp_272, 'font-family': tmp_273, 'font-size': tmp_274, 'font-weight': 'bold', 'fill': '#000000', 'data-text-role': 'title', 'data-print-pt': tmp_275}
        tmp_277 = (tmp_269(g_annot, tmp_270, tmp_276),)[0]
        tel = tmp_277
        (set_tspans(tel, t_lines, (vx + 12.0,)[0], (vy + 5.0,)[0], title_fs_u, (title_fs_u * 1.24,)[0]),)[0]
    asset_usage: [dict[str, list]][0] = {}
    tmp_278 = []
    term_records = tmp_278
    for n in nodes_info:
        tmp_279 = (n['orig_rect'],)[0]
        (rx, ry, rw, _rh) = tmp_279
        tmp_280 = [n['index']][0]
        tmp_281 = [shifts[tmp_280]][0]
        tmp_282 = (ry + tmp_281,)[0]
        ry_new = tmp_282
        tmp_283 = (n['rect'],)[0]
        tmp_284 = (tmp_283[3],)[0]
        rh_new = tmp_284
        n['rect_final'] = (rx, ry_new, rw, rh_new)
        tmp_285 = ([(_aux_id(_aux_id(re.sub)('[^A-Za-z0-9_.-]+', '-', [n['id']][0])).strip,)[0]('-')][0] or f"node-{_aux_id([n['index']][0] + 1)}",)[0]
        safe_gid = tmp_285
        tmp_286 = [book.role_style][0]
        tmp_287 = _aux_id(n['role'])
        tmp_288 = _aux_id(tmp_286(tmp_287))
        (stroke_c, fill_c) = tmp_288
        tmp_289 = (ET.SubElement,)[0]
        tmp_290 = f'{{{SVG_NS}}}g'
        tmp_291 = _aux_id(n['role'])
        tmp_292 = _aux_id(n['role'])
        tmp_293 = [book.style_id][0]
        tmp_294 = (n['orig_label'],)[0]
        tmp_295 = [tmp_294[:200]][0]
        tmp_296 = {'data-asset': _aux_id((n['rec'],)[0]['asset_id'])} if (n['rec'],)[0] else {}
        tmp_297 = {'id': safe_gid, 'data-role': tmp_291, 'data-kind': tmp_292, 'data-style-id': tmp_293, 'data-full-label': tmp_295, **tmp_296}
        tmp_298 = [tmp_289(g_nodes, tmp_290, tmp_297)][0]
        ng = tmp_298
        tmp_299 = _aux_id(n['main_box'])
        mb = tmp_299
        tmp_300 = (book.node_stroke_pref,)[0]
        tmp_301 = _aux_id(book.min_stroke_units_floor)
        tmp_302 = (0.5 / ptu,)[0]
        tmp_303 = (max(tmp_300, tmp_301, tmp_302),)[0]
        node_sw = tmp_303
        if ((mb is not None,)[0] and ((ltag((mb.tag,)[0]),)[0] == 'circle',)[0],)[0]:
            tmp_304 = _aux_id(min(rw, rh_new))
            tmp_305 = (tmp_304 / 2.0,)[0]
            r_c = tmp_305
            [(ET.SubElement,)[0](ng, f'{{{SVG_NS}}}circle', {'cx': f'{[rx + _aux_id(rw / 2.0)][0]:.2f}', 'cy': f'{(ry_new + [rh_new / 2.0][0],)[0]:.2f}', 'r': f'{r_c:.2f}', 'fill': fill_c, 'stroke': stroke_c, 'stroke-width': f'{node_sw:.2f}'})][0]
        else:
            ((ET.SubElement,)[0](ng, f'{{{SVG_NS}}}rect', {'x': f'{rx:.2f}', 'y': f'{ry_new:.2f}', 'width': f'{rw:.2f}', 'height': f'{rh_new:.2f}', 'rx': f'{(book.corner_radius,)[0]:.2f}', 'fill': fill_c, 'stroke': stroke_c, 'stroke-width': f'{node_sw:.2f}'}),)[0]
        tmp_306 = (n['icon_xy'],)[0]
        (ix, iw) = tmp_306
        tmp_307 = (rh_new - iw,)[0]
        tmp_308 = [tmp_307 / 2.0][0]
        tmp_309 = (ry_new + tmp_308,)[0]
        icon_y = tmp_309
        tmp_310 = (ET.SubElement,)[0]
        tmp_311 = f'{{{SVG_NS}}}g'
        tmp_312 = _aux_id(n['role'])
        tmp_313 = {'data-asset-id': _aux_id((n['rec'],)[0]['asset_id'])} if (n['rec'],)[0] else {}
        tmp_314 = {'data-icon-role': tmp_312, **tmp_313}
        tmp_315 = _aux_id(tmp_310(ng, tmp_311, tmp_314))
        ig = tmp_315
        for ie in _aux_id((lib.render_icon,)[0]((n['rec'],)[0], _aux_id(n['role']), book, (ix, icon_y, iw, iw))):
            [[ig.append][0](ie)][0]
        if (n['rec'],)[0]:
            tmp_316 = (n['rec'],)[0]
            tmp_317 = [tmp_316['asset_id']][0]
            aid = tmp_317
            ([[_aux_id(asset_usage.setdefault)(aid, [])][0].append][0]({'node_id': [n['id']][0], 'label': _aux_id((n['display_label'],)[0][:60])}),)[0]
        tmp_318 = (n['fs_units'],)[0]
        fs_u = tmp_318
        tmp_319 = (n['lines'],)[0]
        lines = tmp_319
        tmp_320 = [verified_text_color(fill_c, accent_ok=False)][0]
        text_col = tmp_320
        tmp_321 = (ET.SubElement,)[0]
        tmp_322 = f'{{{SVG_NS}}}text'
        tmp_323 = f"{(n['tx_left'],)[0]:.2f}"
        tmp_324 = f'{[ry_new + 10.0][0]:.2f}'
        tmp_325 = [book.font_family][0]
        tmp_326 = f'{fs_u:.3f}'
        tmp_327 = f"{(n['font_print_pt'],)[0]:.2f}"
        tmp_328 = (n['orig_label'],)[0]
        tmp_329 = [tmp_328[:200]][0]
        tmp_330 = {'x': tmp_323, 'y': tmp_324, 'font-family': tmp_325, 'font-size': tmp_326, 'fill': text_col, 'data-text-role': 'node_label', 'data-print-pt': tmp_327, 'data-source-label': tmp_329}
        tmp_331 = [tmp_321(ng, tmp_322, tmp_330)][0]
        tel = tmp_331
        tmp_332 = (len(lines),)[0]
        tmp_333 = (n['line_h'],)[0]
        tmp_334 = _aux_id(tmp_332 * tmp_333)
        total_th = tmp_334
        tmp_335 = (rh_new - total_th,)[0]
        tmp_336 = (tmp_335 / 2.0,)[0]
        tmp_337 = _aux_id(max(4.0, tmp_336))
        tmp_338 = [ry_new + tmp_337][0]
        top_t = tmp_338
        _aux_id(set_tspans(tel, lines, (n['tx_left'],)[0], top_t, fs_u, (n['line_h'],)[0]))
        if _aux_id((n['orig_label'],)[0] != (n['display_label'],)[0]):
            ((term_records.append,)[0]({'before': (n['orig_label'],)[0], 'after': (n['display_label'],)[0], 'figure': [src_path.stem][0]}),)[0]
    tmp_339 = []
    edge_locks = tmp_339
    placed_edges = 0
    curve_idx = 0
    for el in (list(src_root),)[0]:
        if ((_in_claimed(el),)[0] or [(ltag([el.tag][0]),)[0] in ('defs', 'title', 'desc', 'metadata')][0],)[0]:
            continue
        tmp_340 = [el.tag][0]
        tmp_341 = (ltag(tmp_340),)[0]
        t = tmp_341
        if _aux_id(t == 'rect'):
            tmp_342 = (_rect_of(el),)[0]
            r = tmp_342
            if _aux_id(r and (_aux_id(r[2]) >= (vw * 0.9,)[0],)[0] and ((r[3],)[0] >= (vh * 0.9,)[0],)[0]):
                continue
            tmp_343 = [book.role_style][0]
            tmp_344 = (tmp_343('aux_shape'),)[0]
            (stroke_c, fill_c) = tmp_344
            _aux_id((ET.SubElement,)[0](g_annot, f'{{{SVG_NS}}}rect', {'x': f'{[r[0]][0]:.2f}', 'y': f'{_aux_id(r[1]):.2f}', 'width': f'{_aux_id(r[2]):.2f}', 'height': f'{(r[3],)[0]:.2f}', 'rx': f'{(book.corner_radius,)[0]:.2f}', 'fill': fill_c, 'stroke': stroke_c, 'stroke-width': f'{_aux_id(max(_aux_id(book.min_stroke_units_floor), (0.5 / ptu,)[0])):.2f}'}))
        if _aux_id(t in ('line', 'path', 'polyline')):
            tmp_345 = _aux_id(_connector_ends(el))
            ends = tmp_345
            if _aux_id((ends is not None,)[0] and ((len(nodes_info),)[0] >= 2,)[0]):
                ((x1, y1), (x2, y2)) = ends
                tmp_346 = (((pt_to_rect_dist(x1, y1, (n['orig_rect'],)[0]),)[0], [n['index']][0]) for n in nodes_info)
                tmp_347 = (sorted(tmp_346),)[0]
                src_rank = tmp_347
                tmp_348 = _aux_id(src_rank[0])
                tmp_349 = [tmp_348[1]][0]
                src_idx = tmp_349
                tmp_350 = (([pt_to_rect_dist(x2, y2, (n['orig_rect'],)[0])][0], [n['index']][0]) for n in nodes_info if ([n['index']][0] != src_idx,)[0])
                tmp_351 = _aux_id(sorted(tmp_350))
                tgt_rank = tmp_351
                if (tgt_rank and [(_aux_id(src_rank[0])[0],)[0] <= ((max(vw, vh),)[0] * 0.25,)[0]][0],)[0]:
                    tmp_352 = _aux_id(tgt_rank[0])
                    tmp_353 = _aux_id(tmp_352[1])
                    tgt_idx = tmp_353
                    tmp_354 = (([el.get][0]('id'),)[0] or f'edge-{[placed_edges + 1][0]}',)[0]
                    eid = tmp_354
                    tmp_355 = (x2 - x1,)[0]
                    tmp_356 = (y2 - y1,)[0]
                    tmp_357 = (tmp_355, tmp_356)
                    dir_hint = tmp_357
                    tmp_358 = [nodes_info[src_idx]][0]
                    tmp_359 = (tmp_358['id'],)[0]
                    tmp_360 = [nodes_info[tgt_idx]][0]
                    tmp_361 = [tmp_360['id']][0]
                    tmp_362 = [nodes_info[src_idx]][0]
                    tmp_363 = (tmp_362['rect_final'],)[0]
                    tmp_364 = [nodes_info[tgt_idx]][0]
                    tmp_365 = (tmp_364['rect_final'],)[0]
                    tmp_366 = (draw_exact_edge(g_edges, eid, tmp_359, tmp_361, tmp_363, tmp_365, book, ptu, dir_hint),)[0]
                    lk = tmp_366
                    ((edge_locks.append,)[0](lk),)[0]
                    placed_edges += 1
                    continue
            tmp_367 = _aux_id(curve_idx % 7)
            tmp_368 = (OKABE_ITO[tmp_367],)[0]
            col = tmp_368
            curve_idx += 1
            tmp_369 = (0.5 / ptu,)[0]
            tmp_370 = _aux_id(book.min_stroke_units_floor)
            tmp_371 = _aux_id(max(tmp_369, tmp_370))
            sw = tmp_371
            tmp_372 = f'{sw:.2f}'
            tmp_373 = {'fill': 'none', 'stroke': col, 'stroke-width': tmp_372, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'}
            attrs = tmp_373
            if ([el.get][0]('id'),)[0]:
                attrs['id'] = ([el.get][0]('id'),)[0]
            if _aux_id((t == 'path',)[0] and ([el.get][0]('d'),)[0]):
                [(ET.SubElement,)[0](g_edges, f'{{{SVG_NS}}}path', {'d': ([el.get][0]('d'),)[0], **attrs})][0]
            elif (t == 'line',)[0]:
                ((attrs.update,)[0]({'x1': f"{[fnum(_aux_id([el.get][0]('x1')))][0]:.2f}", 'y1': f"{(fnum(_aux_id([el.get][0]('y1'))),)[0]:.2f}", 'x2': f"{[fnum(([el.get][0]('x2'),)[0])][0]:.2f}", 'y2': f"{_aux_id(fnum(([el.get][0]('y2'),)[0])):.2f}"}),)[0]
                [(ET.SubElement,)[0](g_edges, f'{{{SVG_NS}}}line', attrs)][0]
            elif (_aux_id(t == 'polyline') and ([el.get][0]('points'),)[0],)[0]:
                attrs['points'] = ([el.get][0]('points'),)[0]
                _aux_id((ET.SubElement,)[0](g_edges, f'{{{SVG_NS}}}polyline', attrs))
        elif (t in ('circle', 'ellipse', 'polygon'),)[0]:
            tmp_374 = [book.role_style][0]
            tmp_375 = f'decor_{curve_idx}'
            tmp_376 = (tmp_374(tmp_375),)[0]
            (stroke_c, fill_c) = tmp_376
            curve_idx += 1
            tmp_377 = f'{(max((0.5 / ptu,)[0], _aux_id(book.min_stroke_units_floor)),)[0]:.2f}'
            tmp_378 = {'fill': fill_c, 'stroke': stroke_c, 'stroke-width': tmp_377}
            attrs = tmp_378
            if (t == 'circle',)[0]:
                ((attrs.update,)[0]({'cx': f"{_aux_id(fnum(([el.get][0]('cx'),)[0])):.2f}", 'cy': f"{_aux_id(fnum(([el.get][0]('cy'),)[0])):.2f}", 'r': f"{_aux_id(fnum([[el.get][0]('r')][0])):.2f}"}),)[0]
            elif [t == 'ellipse'][0]:
                ((attrs.update,)[0]({'cx': f"{_aux_id(fnum(([el.get][0]('cx'),)[0])):.2f}", 'cy': f"{_aux_id(fnum(([el.get][0]('cy'),)[0])):.2f}", 'rx': f"{(fnum([[el.get][0]('rx')][0]),)[0]:.2f}", 'ry': f"{_aux_id(fnum([[el.get][0]('ry')][0])):.2f}"}),)[0]
            else:
                attrs['points'] = [([el.get][0]('points'),)[0] or ''][0]
            [(ET.SubElement,)[0](g_annot, f'{{{SVG_NS}}}{t}', attrs)][0]
    tmp_379 = [book.units_for_print_pt][0]
    tmp_380 = (book.meta_print_pt,)[0]
    tmp_381 = (tmp_379(tmp_380, vw, target_w_mm),)[0]
    fs_meta_u = tmp_381
    tmp_382 = [(n['rect_final'],)[0] for n in nodes_info]
    boxes_final = tmp_382
    free_boxes: (list[(tuple[float, float, float, float],)[0]],)[0] = []
    tmp_383 = (vy + vh,)[0]
    max_bottom_needed = tmp_383
    for (te, txt) in body_free_items:
        tmp_384 = (te.get,)[0]
        tmp_385 = (tmp_384('x'),)[0]
        tmp_386 = (vx + 14.0,)[0]
        tmp_387 = [fnum(tmp_385, tmp_386)][0]
        x = tmp_387
        tmp_388 = (te.get,)[0]
        tmp_389 = _aux_id(tmp_388('y'))
        tmp_390 = (vy + vh,)[0]
        tmp_391 = (tmp_390 - 10.0,)[0]
        tmp_392 = [fnum(tmp_389, tmp_391)][0]
        y = tmp_392
        tmp_393 = (vw - 28.0,)[0]
        tmp_394 = [wrap_all(txt, fs_meta_u, tmp_393)][0]
        lines = tmp_394
        tmp_395 = (_aux_id(est_text_width(l, fs_meta_u)) for l in lines)
        tmp_396 = (max(tmp_395, default=0.0),)[0]
        maxw = tmp_396
        if ((x + maxw,)[0] > ((vx + vw,)[0] - 8.0,)[0],)[0]:
            tmp_397 = [vx + 6.0][0]
            tmp_398 = (vx + vw,)[0]
            tmp_399 = (tmp_398 - 8.0,)[0]
            tmp_400 = _aux_id(tmp_399 - maxw)
            tmp_401 = (max(tmp_397, tmp_400),)[0]
            x = tmp_401
        tmp_402 = (len(lines),)[0]
        tmp_403 = [tmp_402 * fs_meta_u][0]
        tmp_404 = _aux_id(tmp_403 * 1.24)
        block_h = tmp_404
        tmp_405 = [fs_meta_u * 0.85][0]
        tmp_406 = (y - tmp_405,)[0]
        top_y = tmp_406
        for _ in _aux_id(range(16)):
            tmp_407 = (x + maxw,)[0]
            tmp_408 = (top_y + block_h,)[0]
            tmp_409 = (x, top_y, tmp_407, tmp_408)
            cand = tmp_409
            hit = False
            for nb in boxes_final:
                if [_aux_id(_aux_id(_aux_id(min((cand[2],)[0], ((nb[0],)[0] + (nb[2],)[0],)[0])) - [max(_aux_id(cand[0]), (nb[0],)[0])][0]) > 1.0) and [[(min((cand[3],)[0], [[nb[1]][0] + _aux_id(nb[3])][0]),)[0] - _aux_id(max((cand[1],)[0], [nb[1]][0]))][0] > 1.0][0]][0]:
                    tmp_410 = [nb[1]][0]
                    tmp_411 = _aux_id(nb[3])
                    tmp_412 = _aux_id(tmp_410 + tmp_411)
                    tmp_413 = _aux_id(tmp_412 + 4.0)
                    top_y = tmp_413
                    hit = True
            for fb in free_boxes:
                if ((((min((cand[2],)[0], (fb[2],)[0]),)[0] - (max(_aux_id(cand[0]), (fb[0],)[0]),)[0],)[0] > 1.0,)[0] and [((min((cand[3],)[0], [fb[3]][0]),)[0] - (max((cand[1],)[0], [fb[1]][0]),)[0],)[0] > 1.0][0],)[0]:
                    tmp_414 = [fb[3]][0]
                    tmp_415 = (tmp_414 + 3.0,)[0]
                    top_y = tmp_415
                    hit = True
            if not hit:
                break
        ((free_boxes.append,)[0]((x, top_y, (x + maxw,)[0], (top_y + block_h,)[0])),)[0]
        tmp_416 = (top_y + block_h,)[0]
        tmp_417 = _aux_id(tmp_416 + 8.0)
        tmp_418 = (max(max_bottom_needed, tmp_417),)[0]
        max_bottom_needed = tmp_418
        tmp_419 = (ET.SubElement,)[0]
        tmp_420 = f'{{{SVG_NS}}}text'
        tmp_421 = f'{x:.2f}'
        tmp_422 = f'{(top_y + fs_meta_u,)[0]:.2f}'
        tmp_423 = [book.font_family][0]
        tmp_424 = f'{fs_meta_u:.3f}'
        tmp_425 = f'{(book.meta_print_pt,)[0]:.2f}'
        tmp_426 = {'x': tmp_421, 'y': tmp_422, 'font-family': tmp_423, 'font-size': tmp_424, 'fill': '#000000', 'data-text-role': 'annotation', 'data-print-pt': tmp_425}
        tmp_427 = (tmp_419(g_annot, tmp_420, tmp_426),)[0]
        tel = tmp_427
        [set_tspans(tel, lines, x, top_y, fs_meta_u, [fs_meta_u * 1.24][0])][0]
    tmp_428 = [max_bottom_needed]
    tmp_429 = [(_aux_id(((n['rect_final'],)[0][1],)[0] + _aux_id((n['rect_final'],)[0][3])) + 10.0,)[0] for n in nodes_info]
    tmp_430 = [tmp_428 + tmp_429][0]
    tmp_431 = (max(tmp_430),)[0]
    content_bottom = tmp_431
    tmp_432 = content_bottom if [(vy + vh,)[0] <= content_bottom][0] else [max(content_bottom, (min((vy + vh,)[0], _aux_id(content_bottom + (max(8.0, [_aux_id(content_bottom - vy) * 0.04][0]),)[0])),)[0])][0]
    final_vh = tmp_432
    if (_aux_id((final_vh / [max(1.0, vw)][0],)[0] * target_w_mm) > 169.0,)[0]:
        tmp_433 = [169.0 / target_w_mm][0]
        tmp_434 = (tmp_433 * vw,)[0]
        tmp_435 = (max(1.0, tmp_434),)[0]
        final_vh = tmp_435
    ([out_root.set][0]('viewBox', f'{vx:.2f} {vy:.2f} {vw:.2f} {final_vh:.2f}'),)[0]
    _aux_id([out_root.set][0]('height', f'{(_aux_id(final_vh / vw) * target_w_mm,)[0]:.2f}mm'))
    [[bg.set][0]('height', f'{final_vh:.2f}')][0]
    tmp_436 = [src_path.stem][0]
    tmp_437 = 'horizontal' if orig_landscape else 'vertical'
    tmp_438 = (len(nodes_info),)[0]
    tmp_439 = (len(nodes_info),)[0]
    tmp_440 = (len(edge_locks),)[0]
    tmp_441 = [book.style_id][0]
    tmp_442 = _aux_id(round(vx, 2))
    tmp_443 = (round(vy, 2),)[0]
    tmp_444 = [round(vw, 2)][0]
    tmp_445 = [round(final_vh, 2)][0]
    tmp_446 = [tmp_442, tmp_443, tmp_444, tmp_445]
    tmp_447 = _aux_id(final_vh / vw)
    tmp_448 = (tmp_447 * target_w_mm,)[0]
    tmp_449 = _aux_id(round(tmp_448, 3))
    tmp_450 = (round(ptu, 5),)[0]
    tmp_451 = [(n['orig_label'],)[0] for n in nodes_info if (n['orig_label'],)[0]]
    tmp_452 = (tmp_451[:30],)[0]
    tmp_453 = (len(term_records),)[0]
    tmp_454 = [term_records[:20]][0]
    tmp_455 = ((((l['start_boundary_gap'],)[0] <= 0.02,)[0] and _aux_id([l['end_boundary_gap']][0] <= 0.02),)[0] for l in edge_locks)
    tmp_456 = (all(tmp_455),)[0]
    tmp_457 = {'figure_id': tmp_436, 'source_kind': 'input_svg', 'action': action, 'orientation': tmp_437, 'orientation_preserved': True, 'node_count_input': tmp_438, 'node_count_output': tmp_439, 'nodes_preserved': True, 'edge_count': tmp_440, 'style_id': tmp_441, 'viewbox': tmp_446, 'width_mm': target_w_mm, 'height_mm': tmp_449, 'pt_per_unit': tmp_450, 'original_labels': tmp_452, 'terms_normalized_count': tmp_453, 'terms_applied': tmp_454, 'asset_usage': asset_usage, 'edge_locks': edge_locks, 'four_way_endpoint_lock': tmp_456}
    metrics = tmp_457
    tmp_458 = (out_root, metrics)
    return tmp_458

def _layout_flow(nodes_norm: list, orient: str, width_mm: float, book, title_txt: str, has_edge_labels: bool):
    """Lay out strictly in user units with a consistent ptu scale and bounded column widths."""
    tmp_1 = (book.label_print_pt,)[0]
    tmp_2 = (book.meta_print_pt,)[0]
    tmp_3 = (book.title_print_pt,)[0]
    tmp_4 = (tmp_1, tmp_2, tmp_3)
    (fs_lbl_pt, fs_meta_pt, fs_title_pt) = tmp_4
    tmp_5 = (float(width_mm),)[0]
    width_mm = tmp_5
    tmp_6 = [width_mm * MM_TO_PT][0]
    vb_w = tmp_6
    tmp_7 = _aux_id(len(nodes_norm))
    n_count = tmp_7
    tmp_8 = n_count if (orient == 'horizontal',)[0] else 1 if _aux_id(orient == 'vertical') else (min(3, _aux_id(max(1, (int(((math.ceil,)[0](((math.sqrt,)[0](_aux_id(max(1, n_count))),)[0]),)[0]),)[0]))),)[0]
    cols = tmp_8
    tmp_9 = _aux_id(max(1, n_count))
    tmp_10 = _aux_id(min(cols, tmp_9))
    tmp_11 = _aux_id(max(1, tmp_10))
    cols = tmp_11
    tmp_12 = [int(((math.ceil,)[0]((n_count / _aux_id(float(cols)),)[0]),)[0])][0] if n_count else 0
    rows = tmp_12
    for attempt in (range(24),)[0]:
        tmp_13 = [width_mm * MM_TO_PT][0]
        tmp_14 = [max(1.0, vb_w)][0]
        tmp_15 = _aux_id(tmp_13 / tmp_14)
        ptu = tmp_15
        tmp_16 = (1.0 / ptu,)[0]
        u_per_pt = tmp_16
        tmp_17 = (fs_lbl_pt * u_per_pt,)[0]
        fs_lbl = tmp_17
        tmp_18 = [fs_meta_pt * u_per_pt][0]
        fs_meta = tmp_18
        tmp_19 = (fs_title_pt * u_per_pt,)[0]
        fs_title = tmp_19
        tmp_20 = (book.panel_tag_pt,)[0]
        tmp_21 = (tmp_20 * u_per_pt,)[0]
        fs_tag = tmp_21
        tmp_22 = _aux_id(14.0 * u_per_pt)
        tmp_23 = [5.0 * u_per_pt][0]
        tmp_24 = (18.0 * u_per_pt,)[0]
        tmp_25 = (tmp_22, tmp_23, tmp_24)
        (icon_u, pad_u, margin_u) = tmp_25
        tmp_26 = 32.0 if has_edge_labels else 26.0
        tmp_27 = (tmp_26 * u_per_pt,)[0]
        col_gap_u = tmp_27
        tmp_28 = (2 * margin_u,)[0]
        tmp_29 = (vb_w - tmp_28,)[0]
        tmp_30 = (cols - 1,)[0]
        tmp_31 = [max(0, tmp_30)][0]
        tmp_32 = (tmp_31 * col_gap_u,)[0]
        tmp_33 = (tmp_29 - tmp_32,)[0]
        avail_cw_u = tmp_33
        tmp_34 = [(est_text_width(a, fs_lbl),)[0] for nn in nodes_norm for a in (_atoms((nn['display_label'],)[0]),)[0]]
        tmp_35 = _aux_id(20.0 * u_per_pt)
        tmp_36 = [tmp_35]
        tmp_37 = _aux_id(tmp_34 + tmp_36)
        tmp_38 = _aux_id(max(tmp_37))
        atom_max_u = tmp_38
        tmp_39 = [88.0 * u_per_pt][0]
        tmp_40 = [210.0 * u_per_pt][0]
        tmp_41 = _aux_id(atom_max_u + icon_u)
        tmp_42 = [3 * pad_u][0]
        tmp_43 = _aux_id(tmp_41 + tmp_42)
        tmp_44 = _aux_id(6.0 * u_per_pt)
        tmp_45 = [tmp_43 + tmp_44][0]
        tmp_46 = (min(tmp_40, tmp_45),)[0]
        tmp_47 = (max(tmp_39, tmp_46),)[0]
        want_col_w = tmp_47
        tmp_48 = (max([36.0 * u_per_pt][0], _aux_id(min(want_col_w, (avail_cw_u / (max(1, cols),)[0],)[0]))),)[0] if (avail_cw_u > 0,)[0] else want_col_w
        col_w_u = tmp_48
        tmp_49 = (24.0 * u_per_pt,)[0]
        tmp_50 = (col_w_u - icon_u,)[0]
        tmp_51 = _aux_id(3.2 * pad_u)
        tmp_52 = (tmp_50 - tmp_51,)[0]
        tmp_53 = [max(tmp_49, tmp_52)][0]
        avail_w_u = tmp_53
        tmp_54 = []
        tmp_55 = [0.0]
        tmp_56 = (max(1, rows),)[0]
        tmp_57 = _aux_id(tmp_55 * tmp_56)
        tmp_58 = (tmp_54, tmp_57)
        (per, rhs) = tmp_58
        for (i, nn) in (enumerate(nodes_norm),)[0]:
            tmp_59 = _aux_id(wrap_all((nn['display_label'],)[0], fs_lbl, avail_w_u)) if (nn['display_label'],)[0] else []
            ll = tmp_59
            tmp_60 = (wrap_all((nn['detail'],)[0], fs_meta, avail_w_u),)[0] if (nn['detail'],)[0] else []
            dl = tmp_60
            tmp_61 = (len(ll),)[0]
            tmp_62 = (tmp_61 * fs_lbl,)[0]
            tmp_63 = (tmp_62 * 1.24,)[0]
            tmp_64 = _aux_id([([len(dl)][0] * fs_meta,)[0] * 1.2][0] + (2.5 * u_per_pt,)[0]) if dl else 0.0
            tmp_65 = (tmp_63 + tmp_64,)[0]
            th = tmp_65
            tmp_66 = (2 * pad_u,)[0]
            tmp_67 = (icon_u + tmp_66,)[0]
            tmp_68 = (2 * pad_u,)[0]
            tmp_69 = (th + tmp_68,)[0]
            tmp_70 = _aux_id(2.0 * u_per_pt)
            tmp_71 = _aux_id(tmp_69 + tmp_70)
            tmp_72 = (32.0 * u_per_pt,)[0]
            tmp_73 = _aux_id(max(tmp_67, tmp_71, tmp_72))
            nh = tmp_73
            rhs[(i // cols,)[0]] = (max([rhs[(i // cols,)[0]]][0], nh),)[0]
            _aux_id((per.append,)[0]((ll, dl, th)))
        tmp_74 = (wrap_all(title_txt, fs_title, _aux_id((vb_w - (2 * margin_u,)[0],)[0] - _aux_id(20.0 * u_per_pt))),)[0] if title_txt else []
        tlines = tmp_74
        tmp_75 = _aux_id([[(len(tlines),)[0] * fs_title][0] * 1.25][0] + _aux_id(14.0 * u_per_pt)) if title_txt else (18.0 * u_per_pt,)[0]
        tb = tmp_75
        tmp_76 = [sum(rhs)][0]
        tmp_77 = (tb + tmp_76,)[0]
        tmp_78 = _aux_id(rows - 1)
        tmp_79 = (max(0, tmp_78),)[0]
        tmp_80 = (tmp_79 * col_gap_u,)[0]
        tmp_81 = (tmp_77 + tmp_80,)[0]
        tmp_82 = [tmp_81 + margin_u][0]
        tmp_83 = (vb_w * 0.2,)[0]
        tmp_84 = (max(tmp_82, tmp_83),)[0]
        vh_u = tmp_84
        tmp_85 = []
        rects = tmp_85
        for i in (range(n_count),)[0]:
            tmp_86 = _aux_id(divmod(i, cols))
            (r_i, c_i) = tmp_86
            tmp_87 = _aux_id(rhs[:r_i])
            tmp_88 = (sum(tmp_87),)[0]
            tmp_89 = [tb + tmp_88][0]
            tmp_90 = (r_i * col_gap_u,)[0]
            tmp_91 = [tmp_89 + tmp_90][0]
            yb = tmp_91
            tmp_92 = _aux_id(_aux_id(vb_w - col_w_u) / 2.0) if _aux_id(orient == 'vertical') else (margin_u + [c_i * (col_w_u + col_gap_u,)[0]][0],)[0]
            x = tmp_92
            [[rects.append][0]((x, yb, col_w_u, (rhs[r_i],)[0]))][0]
        tmp_93 = (vh_u / vb_w,)[0]
        tmp_94 = (tmp_93 * width_mm,)[0]
        h_mm_est = tmp_94
        if (h_mm_est <= 169.0,)[0]:
            break
        if _aux_id([attempt == 0][0] and (width_mm != 89.0,)[0] and [((vh_u / vb_w,)[0] * 89.0,)[0] <= 169.0][0]):
            width_mm = 89.0
            tmp_95 = [width_mm * MM_TO_PT][0]
            vb_w = tmp_95
            continue
        vb_w *= [max(1.15, (min(2.2, [_aux_id(h_mm_est / 160.0) * 1.15][0]),)[0])][0]
    tmp_96 = [width_mm * MM_TO_PT][0]
    tmp_97 = [max(1.0, vb_w)][0]
    tmp_98 = _aux_id(tmp_96 / tmp_97)
    ptu = tmp_98
    tmp_99 = (1.0 / ptu,)[0]
    u_per_pt = tmp_99
    tmp_100 = (list(rects),)[0]
    tmp_101 = {'width_mm': width_mm, 'vb_w': vb_w, 'vb_h': vh_u, 'k': u_per_pt, 'ptu': ptu, 'rects_u': tmp_100, 'per_node': per, 'title_lines': tlines, 'margin_u': margin_u, 'pad_u': pad_u, 'icon_u': icon_u, 'fs_lbl_u': fs_lbl, 'fs_meta_u': fs_meta, 'fs_title_u': fs_title, 'fs_tag_u': fs_tag}
    tmp_102 = (tmp_101, width_mm)
    return tmp_102

def build_flow_svg(spec: dict, book, lib, terms_map: dict | None, apply_terms_flag: bool=True, default_width_mm: float | None=None, panel_letter: str=''):
    """Synthesize an SVG flow figure under the locked style_id and exact Nature print specs."""
    tmp_1 = [_aux_id(_aux_id(spec.get)('nodes')) or []][0]
    raw_nodes = tmp_1
    tmp_2 = ((_aux_id(spec.get)('orientation'),)[0] or [_aux_id(spec.get)('direction')][0] or 'horizontal',)[0]
    tmp_3 = (str(tmp_2),)[0]
    tmp_4 = (tmp_3.lower,)[0]
    tmp_5 = (tmp_4(),)[0]
    orientation_raw = tmp_5
    if [any(((k in orientation_raw,)[0] for k in ('vert', 'top-to-bottom', 'down', '纵向', '竖')))][0]:
        orient = 'vertical'
    elif _aux_id(any(((k in orientation_raw,)[0] for k in ('grid', 'matrix', '网格')))):
        orient = 'grid'
    else:
        orient = 'horizontal'
    tmp_6 = []
    nodes_norm = tmp_6
    for (i, rn) in _aux_id(enumerate(raw_nodes)):
        if (isinstance(rn, str),)[0]:
            tmp_7 = {'label': rn}
            rn = tmp_7
        tmp_8 = _aux_id(_aux_id(_aux_id(rn.get)('id')) or (_aux_id(rn.get)('node_id'),)[0] or f'N{_aux_id(i + 1)}')
        tmp_9 = (str(tmp_8),)[0]
        nid = tmp_9
        tmp_10 = ([_aux_id(rn.get)('label')][0] or (_aux_id(rn.get)('title'),)[0] or _aux_id(_aux_id(rn.get)('text')) or nid,)[0]
        tmp_11 = (str(tmp_10),)[0]
        tmp_12 = [tmp_11.strip][0]
        tmp_13 = _aux_id(tmp_12())
        lbl = tmp_13
        tmp_14 = [_aux_id(_aux_id(rn.get)('detail')) or (_aux_id(rn.get)('note'),)[0] or ''][0]
        tmp_15 = (str(tmp_14),)[0]
        tmp_16 = (tmp_15.strip,)[0]
        tmp_17 = [tmp_16()][0]
        det = tmp_17
        tmp_18 = ([_aux_id(rn.get)('kind')][0] or [_aux_id(rn.get)('role')][0] or (_aux_id(rn.get)('type'),)[0] or '',)[0]
        tmp_19 = [str(tmp_18)][0]
        tmp_20 = (tmp_19.strip,)[0]
        tmp_21 = _aux_id(tmp_20())
        kind = tmp_21
        tmp_22 = ([_aux_id(rn.get)('asset')][0] or (_aux_id(rn.get)('asset_id'),)[0] or '',)[0]
        tmp_23 = [str(tmp_22)][0]
        tmp_24 = (tmp_23.strip,)[0]
        tmp_25 = [tmp_24()][0]
        asset = tmp_25
        tmp_26 = _aux_id(apply_terms(lbl, terms_map)) if apply_terms_flag else lbl
        disp = tmp_26
        ((nodes_norm.append,)[0]({'id': nid, 'orig_label': lbl, 'display_label': disp, 'detail': det, 'kind': kind, 'asset': asset, 'index': i}),)[0]
    tmp_27 = (default_width_mm or (89.0 if _aux_id(orient == 'vertical') else (book.width_mm,)[0]),)[0]
    tmp_28 = _aux_id(float(tmp_27))
    width_mm = tmp_28
    tmp_29 = _aux_id(spec.get)
    tmp_30 = [tmp_29('edges')][0]
    raw_edges_init = tmp_30
    tmp_31 = ([isinstance(raw_edges_init, list)][0] and _aux_id(any((_aux_id((e.get,)[0]('label')) if (isinstance(e, dict),)[0] else False for e in raw_edges_init))),)[0]
    has_edge_labels = tmp_31
    tmp_32 = [_aux_id(_aux_id(spec.get)('title')) or ''][0]
    tmp_33 = _aux_id(str(tmp_32))
    tmp_34 = _aux_id(tmp_33.strip)
    tmp_35 = _aux_id(tmp_34())
    title_txt = tmp_35
    tmp_36 = _aux_id(_layout_flow(nodes_norm, orient, width_mm, book, title_txt, has_edge_labels))
    (geom, width_mm_out) = tmp_36
    tmp_37 = _aux_id(geom['vb_w'])
    tmp_38 = [geom['vb_h']][0]
    tmp_39 = (geom['ptu'],)[0]
    tmp_40 = [geom['k']][0]
    tmp_41 = (tmp_37, tmp_38, tmp_39, tmp_40)
    (vb_w, vb_h, ptu, k) = tmp_41
    book.pt_per_unit_current = ptu
    tmp_42 = (ET.Element,)[0]
    tmp_43 = f'{{{SVG_NS}}}svg'
    tmp_44 = f'0 0 {vb_w:.2f} {vb_h:.2f}'
    tmp_45 = f'{width_mm_out:.1f}mm'
    tmp_46 = f'{[(vb_h / vb_w,)[0] * width_mm_out][0]:.2f}mm'
    tmp_47 = [book.style_id][0]
    tmp_48 = [book.font_family][0]
    tmp_49 = {'viewBox': tmp_44, 'width': tmp_45, 'height': tmp_46, 'data-style-id': tmp_47, 'data-orientation': orient, 'data-fonttype-svg': 'none', 'font-family': tmp_48}
    tmp_50 = (tmp_42(tmp_43, tmp_49),)[0]
    root = tmp_50
    [(ET.SubElement,)[0](root, f'{{{SVG_NS}}}title')][0].text = _aux_id(title_txt or (str(([_aux_id(spec.get)('id')][0] or 'Unified Panel',)[0]),)[0])
    ((ET.SubElement,)[0](root, f'{{{SVG_NS}}}rect', {'id': 'layer-background-rect', 'x': '0', 'y': '0', 'width': f'{vb_w:.2f}', 'height': f'{vb_h:.2f}', 'fill': WHITE_HEX}),)[0]
    tmp_51 = (ET.SubElement,)[0]
    tmp_52 = f'{{{SVG_NS}}}g'
    tmp_53 = {'id': 'layer-edges'}
    tmp_54 = [tmp_51(root, tmp_52, tmp_53)][0]
    g_edges = tmp_54
    tmp_55 = (ET.SubElement,)[0]
    tmp_56 = f'{{{SVG_NS}}}g'
    tmp_57 = {'id': 'layer-nodes'}
    tmp_58 = _aux_id(tmp_55(root, tmp_56, tmp_57))
    g_nodes = tmp_58
    tmp_59 = (ET.SubElement,)[0]
    tmp_60 = f'{{{SVG_NS}}}g'
    tmp_61 = {'id': 'layer-annotations'}
    tmp_62 = (tmp_59(root, tmp_60, tmp_61),)[0]
    g_annot = tmp_62
    tmp_63 = (geom['fs_tag_u'],)[0]
    tmp_64 = _aux_id(geom['fs_title_u'])
    tmp_65 = [geom['fs_lbl_u']][0]
    tmp_66 = (geom['fs_meta_u'],)[0]
    tmp_67 = (tmp_63, tmp_64, tmp_65, tmp_66)
    (fs_tag, fs_title, fs_lbl, fs_meta) = tmp_67
    tmp_68 = (geom['margin_u'],)[0]
    tmp_69 = (geom['pad_u'],)[0]
    tmp_70 = (geom['icon_u'],)[0]
    tmp_71 = (tmp_68, tmp_69, tmp_70)
    (margin_u, pad_u, icon_u) = tmp_71
    tmp_72 = [panel_letter or _aux_id(str(([_aux_id(spec.get)('panel_letter')][0] or '',)[0]))][0]
    tmp_73 = (tmp_72.strip,)[0]
    tmp_74 = [tmp_73()][0]
    tmp_75 = [tmp_74.lower][0]
    tmp_76 = (tmp_75(),)[0]
    letter = tmp_76
    if letter:
        [(ET.SubElement,)[0](g_annot, f'{{{SVG_NS}}}text', {'x': f'{_aux_id(margin_u * 0.4):.2f}', 'y': f'{((margin_u * 0.45,)[0] + _aux_id(fs_tag * 0.85),)[0]:.2f}', 'font-family': [book.font_family][0], 'font-size': f'{fs_tag:.3f}', 'font-weight': 'bold', 'fill': '#000000', 'data-panel-label': letter, 'data-print-pt': f'{(book.panel_tag_pt,)[0]:.2f}'})][0].text = letter
    tmp_77 = (geom['title_lines'],)[0]
    title_lines = tmp_77
    if title_lines:
        tmp_78 = (fs_tag * 2.4,)[0] if letter else 0.0
        tmp_79 = [margin_u + tmp_78][0]
        tx0 = tmp_79
        tmp_80 = (ET.SubElement,)[0]
        tmp_81 = f'{{{SVG_NS}}}text'
        tmp_82 = f'{tx0:.2f}'
        tmp_83 = f'{_aux_id((margin_u * 0.45,)[0] + (fs_title * 0.85,)[0]):.2f}'
        tmp_84 = [book.font_family][0]
        tmp_85 = f'{fs_title:.3f}'
        tmp_86 = f'{(book.title_print_pt,)[0]:.2f}'
        tmp_87 = {'x': tmp_82, 'y': tmp_83, 'font-family': tmp_84, 'font-size': tmp_85, 'font-weight': 'bold', 'fill': '#000000', 'data-text-role': 'title', 'data-print-pt': tmp_86}
        tmp_88 = (tmp_80(g_annot, tmp_81, tmp_87),)[0]
        tel = tmp_88
        (set_tspans(tel, title_lines, tx0, (margin_u * 0.45,)[0], fs_title, (fs_title * 1.24,)[0]),)[0]
    asset_usage: [dict[str, list]][0] = {}
    tmp_89 = {}
    id_to_idx = tmp_89
    for (i, nn) in (enumerate(nodes_norm),)[0]:
        id_to_idx[(nn['id'],)[0]] = i
        tmp_90 = (lib.match,)[0]
        tmp_91 = [nn['orig_label']][0]
        tmp_92 = {'data-kind': _aux_id(nn['kind'])} if _aux_id(nn['kind']) else {}
        tmp_93 = (nn['asset'],)[0]
        tmp_94 = (tmp_90(tmp_91, tmp_92, explicit_asset=tmp_93, role_hint=''),)[0]
        (rec, role_resolved) = tmp_94
        tmp_95 = ([[_aux_id(_aux_id(_aux_id(_aux_id(nn['kind']).strip)()).lower)()][0].replace][0](' ', '_'),)[0] if _aux_id(nn['kind']) else role_resolved
        role_use = tmp_95
        tmp_96 = [book.role_style][0]
        tmp_97 = [tmp_96(role_use)][0]
        (stroke_c, fill_c) = tmp_97
        tmp_98 = _aux_id(geom['rects_u'])
        tmp_99 = (tmp_98[i],)[0]
        (x, y, w, h) = tmp_99
        tmp_100 = _aux_id([[_aux_id(re.sub)('[^A-Za-z0-9_-]+', '-', (nn['id'],)[0])][0][:64]][0] or f'node-{_aux_id(i + 1)}')
        safe_id = tmp_100
        tmp_101 = (ET.SubElement,)[0]
        tmp_102 = f'{{{SVG_NS}}}g'
        tmp_103 = [book.style_id][0]
        tmp_104 = {'data-asset': _aux_id(rec['asset_id'])} if rec else {'data-asset': (nn['asset'],)[0]} if (nn['asset'],)[0] else {}
        tmp_105 = {'id': safe_id, 'data-role': role_use, 'data-kind': role_use, 'data-style-id': tmp_103, **tmp_104}
        tmp_106 = (tmp_101(g_nodes, tmp_102, tmp_105),)[0]
        ng = tmp_106
        ((ET.SubElement,)[0](ng, f'{{{SVG_NS}}}rect', {'x': f'{x:.2f}', 'y': f'{y:.2f}', 'width': f'{w:.2f}', 'height': f'{h:.2f}', 'rx': f'{(max(0.0, _aux_id((book.corner_radius,)[0] * k)),)[0]:.2f}', 'fill': fill_c, 'stroke': stroke_c, 'stroke-width': f'{(max(_aux_id(_aux_id(book.min_stroke_units_floor) * k), _aux_id(0.5 * k)),)[0]:.2f}'}),)[0]
        tmp_107 = (ET.SubElement,)[0]
        tmp_108 = f'{{{SVG_NS}}}g'
        tmp_109 = {'data-asset-id': _aux_id(rec['asset_id'])} if rec else {}
        tmp_110 = {'data-icon-role': role_use, **tmp_109}
        tmp_111 = _aux_id(tmp_107(ng, tmp_108, tmp_110))
        ig = tmp_111
        for ie in [(lib.render_icon,)[0](rec, role_use, book, (_aux_id(x + pad_u), (y + _aux_id((h - icon_u,)[0] / 2.0),)[0], icon_u, icon_u))][0]:
            [[ig.append][0](ie)][0]
        if rec:
            _aux_id(((_aux_id(asset_usage.setdefault)(_aux_id(rec['asset_id']), []),)[0].append,)[0]({'node_id': (nn['id'],)[0], 'label': _aux_id((nn['display_label'],)[0][:60])}))
        tmp_112 = (geom['per_node'],)[0]
        tmp_113 = _aux_id(tmp_112[i])
        (ll, dl, th) = tmp_113
        tmp_114 = (2 * pad_u,)[0]
        tmp_115 = (x + tmp_114,)[0]
        tmp_116 = (tmp_115 + icon_u,)[0]
        tx_x = tmp_116
        tmp_117 = (pad_u * 0.7,)[0]
        tmp_118 = [h - th][0]
        tmp_119 = (tmp_118 / 2.0,)[0]
        tmp_120 = (max(tmp_117, tmp_119),)[0]
        tmp_121 = _aux_id(y + tmp_120)
        top_t = tmp_121
        tmp_122 = (ET.SubElement,)[0]
        tmp_123 = f'{{{SVG_NS}}}text'
        tmp_124 = f'{tx_x:.2f}'
        tmp_125 = f'{(top_t + _aux_id(fs_lbl * 0.85),)[0]:.2f}'
        tmp_126 = [book.font_family][0]
        tmp_127 = f'{fs_lbl:.3f}'
        tmp_128 = f'{(book.label_print_pt,)[0]:.2f}'
        tmp_129 = [nn['orig_label']][0]
        tmp_130 = [tmp_129[:200]][0]
        tmp_131 = [nn['orig_label']][0]
        tmp_132 = (tmp_131[:200],)[0]
        tmp_133 = {'x': tmp_124, 'y': tmp_125, 'font-family': tmp_126, 'font-size': tmp_127, 'fill': '#000000', 'data-text-role': 'node_label', 'data-print-pt': tmp_128, 'data-source-label': tmp_130, 'data-full-label': tmp_132}
        tmp_134 = (tmp_122(ng, tmp_123, tmp_133),)[0]
        tel = tmp_134
        _aux_id(set_tspans(tel, ll, tx_x, top_t, fs_lbl, [fs_lbl * 1.24][0]))
        if dl:
            tmp_135 = (len(ll),)[0]
            tmp_136 = (tmp_135 * fs_lbl,)[0]
            tmp_137 = [tmp_136 * 1.24][0]
            tmp_138 = [top_t + tmp_137][0]
            tmp_139 = (2.0 * k,)[0]
            tmp_140 = (tmp_138 + tmp_139,)[0]
            top_d = tmp_140
            tmp_141 = (ET.SubElement,)[0]
            tmp_142 = f'{{{SVG_NS}}}text'
            tmp_143 = f'{tx_x:.2f}'
            tmp_144 = f'{(top_d + _aux_id(fs_meta * 0.85),)[0]:.2f}'
            tmp_145 = [book.font_family][0]
            tmp_146 = f'{fs_meta:.3f}'
            tmp_147 = f'{(book.meta_print_pt,)[0]:.2f}'
            tmp_148 = {'x': tmp_143, 'y': tmp_144, 'font-family': tmp_145, 'font-size': tmp_146, 'fill': '#000000', 'data-text-role': 'node_detail', 'data-print-pt': tmp_147}
            tmp_149 = _aux_id(tmp_141(ng, tmp_142, tmp_148))
            tdel = tmp_149
            (set_tspans(tdel, dl, tx_x, top_d, fs_meta, (fs_meta * 1.2,)[0]),)[0]
    tmp_150 = _aux_id(spec.get)
    tmp_151 = (tmp_150('edges'),)[0]
    raw_edges = tmp_151
    tmp_152 = []
    edge_list = tmp_152
    if [_aux_id(isinstance(raw_edges, list)) and raw_edges][0]:
        for (ei, re_item) in (enumerate(raw_edges),)[0]:
            if [isinstance(re_item, dict)][0]:
                tmp_153 = (_aux_id([re_item.get][0]('source')) or _aux_id([re_item.get][0]('from')) or ([re_item.get][0]('src'),)[0] or '',)[0]
                tmp_154 = [str(tmp_153)][0]
                s_ref = tmp_154
                tmp_155 = _aux_id(([re_item.get][0]('target'),)[0] or ([re_item.get][0]('to'),)[0] or ([re_item.get][0]('dst'),)[0] or '')
                tmp_156 = [str(tmp_155)][0]
                t_ref = tmp_156
                tmp_157 = [([re_item.get][0]('label'),)[0] or ''][0]
                tmp_158 = (str(tmp_157),)[0]
                tmp_159 = (tmp_158.strip,)[0]
                tmp_160 = [tmp_159()][0]
                elbl = tmp_160
            elif (_aux_id(isinstance(re_item, (list, tuple))) and _aux_id((len(re_item),)[0] >= 2),)[0]:
                tmp_161 = (re_item[0],)[0]
                tmp_162 = (str(tmp_161),)[0]
                tmp_163 = _aux_id(re_item[1])
                tmp_164 = (str(tmp_163),)[0]
                tmp_165 = (tmp_162, tmp_164)
                (s_ref, t_ref) = tmp_165
                tmp_166 = _aux_id(str([re_item[2]][0])) if [(len(re_item),)[0] > 2][0] else ''
                elbl = tmp_166
            else:
                continue
            tmp_167 = [id_to_idx.get][0]
            tmp_168 = (_aux_id(int(s_ref)) - 1,)[0] if ([_aux_id(s_ref.isdigit)()][0] and (1 <= _aux_id(int(s_ref)) <= _aux_id(len(nodes_norm)),)[0],)[0] else None
            tmp_169 = (tmp_167(s_ref, tmp_168),)[0]
            si = tmp_169
            tmp_170 = [id_to_idx.get][0]
            tmp_171 = _aux_id([int(t_ref)][0] - 1) if ([(t_ref.isdigit,)[0]()][0] and (1 <= [int(t_ref)][0] <= _aux_id(len(nodes_norm)),)[0],)[0] else None
            tmp_172 = (tmp_170(t_ref, tmp_171),)[0]
            ti = tmp_172
            if ([si is not None][0] and (ti is not None,)[0] and (0 <= si < _aux_id(len(nodes_norm)),)[0] and (0 <= ti < _aux_id(len(nodes_norm)),)[0] and _aux_id(si != ti),)[0]:
                _aux_id((edge_list.append,)[0]((si, ti, elbl, f'edge-{[ei + 1][0]}')))
    elif (raw_edges is None,)[0]:
        for i in (range((_aux_id(len(nodes_norm)) - 1,)[0]),)[0]:
            _aux_id((edge_list.append,)[0]((i, _aux_id(i + 1), '', f'edge-{_aux_id(i + 1)}')))
    tmp_173 = []
    edge_locks = tmp_173
    for (si, ti, elbl, eid) in edge_list:
        tmp_174 = _aux_id(nodes_norm[si])
        tmp_175 = (tmp_174['id'],)[0]
        tmp_176 = [nodes_norm[ti]][0]
        tmp_177 = _aux_id(tmp_176['id'])
        tmp_178 = _aux_id(geom['rects_u'])
        tmp_179 = (tmp_178[si],)[0]
        tmp_180 = _aux_id(geom['rects_u'])
        tmp_181 = [tmp_180[ti]][0]
        tmp_182 = (draw_exact_edge(g_edges, eid, tmp_175, tmp_177, tmp_179, tmp_181, book, ptu),)[0]
        lk = tmp_182
        ((edge_locks.append,)[0](lk),)[0]
        if elbl:
            tmp_183 = [c for c in _aux_id(list(g_edges)) if (([ltag(_aux_id(c.tag))][0] == 'line',)[0] and (_aux_id((c.get,)[0]('id')) == eid,)[0],)[0]]
            lines_els = tmp_183
            if lines_els:
                tmp_184 = [lines_els[0]][0]
                le = tmp_184
                tmp_185 = (le.get,)[0]
                tmp_186 = (tmp_185('x1'),)[0]
                tmp_187 = (float(tmp_186),)[0]
                tmp_188 = (le.get,)[0]
                tmp_189 = (tmp_188('x2'),)[0]
                tmp_190 = (float(tmp_189),)[0]
                tmp_191 = [tmp_187 + tmp_190][0]
                tmp_192 = (tmp_191 / 2.0,)[0]
                ax1 = tmp_192
                tmp_193 = (le.get,)[0]
                tmp_194 = (tmp_193('y1'),)[0]
                tmp_195 = _aux_id(float(tmp_194))
                tmp_196 = (le.get,)[0]
                tmp_197 = [tmp_196('y2')][0]
                tmp_198 = _aux_id(float(tmp_197))
                tmp_199 = (tmp_195 + tmp_198,)[0]
                tmp_200 = [tmp_199 / 2.0][0]
                ay1 = tmp_200
                tmp_201 = [est_text_width(elbl, fs_meta)][0]
                ew = tmp_201
                tmp_202 = [vb_w - ew][0]
                tmp_203 = _aux_id(tmp_202 - 2.0)
                tmp_204 = [ew / 2.0][0]
                tmp_205 = (ax1 - tmp_204,)[0]
                tmp_206 = [min(tmp_203, tmp_205)][0]
                tmp_207 = [max(2.0, tmp_206)][0]
                ex_lbl = tmp_207
                tmp_208 = (fs_meta * 1.2,)[0]
                tmp_209 = _aux_id(4.0 * k)
                tmp_210 = _aux_id(max(tmp_209, 4.0))
                tmp_211 = (ay1 - tmp_210,)[0]
                tmp_212 = (max(tmp_208, tmp_211),)[0]
                ey_lbl = tmp_212
                ((ET.SubElement,)[0](g_annot, f'{{{SVG_NS}}}text', {'x': f'{ex_lbl:.2f}', 'y': f'{ey_lbl:.2f}', 'font-family': [book.font_family][0], 'font-size': f'{fs_meta:.3f}', 'fill': '#000000', 'data-text-role': 'edge_label', 'data-print-pt': f'{(book.meta_print_pt,)[0]:.2f}'}),)[0].text = elbl
    tmp_213 = ([_aux_id(spec.get)('id')][0] or (_aux_id(spec.get)('figure_id'),)[0] or 'figure',)[0]
    tmp_214 = _aux_id(str(tmp_213))
    tmp_215 = ([_aux_id(spec.get)('source_kind')][0] or 'structured',)[0]
    tmp_216 = (_aux_id(_aux_id(spec.get)('action')) or 'add',)[0]
    tmp_217 = _aux_id(len(nodes_norm))
    tmp_218 = _aux_id(len(nodes_norm))
    tmp_219 = (len(edge_locks),)[0]
    tmp_220 = [book.style_id][0]
    tmp_221 = [round(vb_w, 2)][0]
    tmp_222 = _aux_id(round(vb_h, 2))
    tmp_223 = [0.0, 0.0, tmp_221, tmp_222]
    tmp_224 = (vb_h / vb_w,)[0]
    tmp_225 = _aux_id(tmp_224 * width_mm_out)
    tmp_226 = (round(tmp_225, 3),)[0]
    tmp_227 = (round(ptu, 5),)[0]
    tmp_228 = [[nn['orig_label']][0] for nn in nodes_norm]
    tmp_229 = (tmp_228[:30],)[0]
    tmp_230 = (1 for nn in nodes_norm if [[nn['orig_label']][0] != (nn['display_label'],)[0]][0])
    tmp_231 = (sum(tmp_230),)[0]
    tmp_232 = ((((l['start_boundary_gap'],)[0] <= 0.02,)[0] and _aux_id([l['end_boundary_gap']][0] <= 0.02),)[0] for l in edge_locks)
    tmp_233 = _aux_id(all(tmp_232))
    tmp_234 = {'figure_id': tmp_214, 'source_kind': tmp_215, 'action': tmp_216, 'orientation': orient, 'orientation_preserved': True, 'node_count_input': tmp_217, 'node_count_output': tmp_218, 'nodes_preserved': True, 'edge_count': tmp_219, 'style_id': tmp_220, 'viewbox': tmp_223, 'width_mm': width_mm_out, 'height_mm': tmp_226, 'pt_per_unit': tmp_227, 'original_labels': tmp_229, 'terms_normalized_count': tmp_231, 'asset_usage': asset_usage, 'edge_locks': edge_locks, 'four_way_endpoint_lock': tmp_233}
    metrics = tmp_234
    tmp_235 = (root, metrics)
    return tmp_235

def parse_task_new_panels(task_text: str) -> list[dict]:
    """Extract structured added-panel specifications from Markdown task instructions."""
    tmp_1 = []
    specs = tmp_1
    if not task_text:
        return specs
    tmp_2 = (task_text.splitlines,)[0]
    tmp_3 = _aux_id(tmp_2())
    lines = tmp_3
    i = 0
    while (i < (len(lines),)[0],)[0]:
        tmp_4 = _aux_id(lines[i])
        ln = tmp_4
        tmp_5 = [re.search][0]
        tmp_6 = [re.I][0]
        tmp_7 = _aux_id(tmp_5('(?:新增|添加|补充|add|new).{0,40}?`([A-Za-z0-9_-]{2,60})(?:\\.svg)?`', ln, tmp_6))
        m_head = tmp_7
        if m_head:
            tmp_8 = [m_head.group][0]
            tmp_9 = _aux_id(tmp_8(1))
            stem = tmp_9
            tmp_10 = [ln]
            block_lines = tmp_10
            tmp_11 = _aux_id(i + 1)
            j = tmp_11
            while _aux_id((j < (len(lines),)[0],)[0] and _aux_id((len(block_lines),)[0] < 45)):
                tmp_12 = [lines[j]][0]
                nxt = tmp_12
                if ([[re.search][0]('(?:新增|添加).{0,40}?`[A-Za-z0-9_-]{2,60}`', nxt)][0] and _aux_id(j > i),)[0]:
                    break
                if [_aux_id(j > _aux_id(i + 1)) and [(re.match,)[0]('^\\s*(?:\\d+[.、)]|#)\\s*', nxt)][0] and ('节点' not in nxt,)[0] and _aux_id('连线' not in nxt)][0]:
                    break
                _aux_id(_aux_id(block_lines.append)(nxt))
                j += 1
            tmp_13 = ('\n'.join,)[0]
            tmp_14 = (tmp_13(block_lines),)[0]
            tmp_15 = (_parse_panel_block(stem, tmp_14),)[0]
            spec = tmp_15
            if _aux_id(spec and _aux_id(_aux_id(spec.get)('nodes'))):
                [_aux_id(specs.append)(spec)][0]
            i = j
            continue
        i += 1
    if (not specs and ('新增' in task_text,)[0] and ['节点清单' in task_text][0],)[0]:
        tmp_16 = (task_text.index,)[0]
        tmp_17 = (tmp_16('新增'),)[0]
        tmp_18 = _aux_id(task_text[tmp_17:])
        tail = tmp_18
        tmp_19 = [re.search][0]
        tmp_20 = (tmp_19('`([A-Za-z0-9_-]{2,60})(?:\\.svg)?`', tail),)[0]
        m_any = tmp_20
        if m_any:
            tmp_21 = (m_any.group,)[0]
            tmp_22 = [tmp_21(1)][0]
            tmp_23 = (_parse_panel_block(tmp_22, tail),)[0]
            spec = tmp_23
            if _aux_id(spec and _aux_id(_aux_id(spec.get)('nodes'))):
                [_aux_id(specs.append)(spec)][0]
    tmp_24 = [set()][0]
    tmp_25 = []
    tmp_26 = (tmp_24, tmp_25)
    (seen, uniq) = tmp_26
    for s in specs:
        if _aux_id(_aux_id(s['id']) not in seen):
            ((seen.add,)[0](_aux_id(s['id'])),)[0]
            [(uniq.append,)[0](s)][0]
    return uniq

def _parse_panel_block(stem: str, block: str) -> dict | None:
    tmp_1 = _aux_id(re.sub)
    tmp_2 = [re.I][0]
    tmp_3 = _aux_id(tmp_1('\\.svg$', '', stem, flags=tmp_2))
    clean_stem = tmp_3
    tmp_4 = (_aux_id([re.search][0]('标题[：:]\\s*`([^`]+)`', block)) or _aux_id([re.search][0]('title[\\"\']?\\s*[:：]\\s*[\\"`]([^\\"`]+)[\\"`]', block, [re.I][0])),)[0]
    mt = tmp_4
    tmp_5 = [_aux_id(((mt.group,)[0](1),)[0].strip)()][0] if mt else clean_stem
    title = tmp_5
    tmp_6 = [re.search][0]
    tmp_7 = (tmp_6('布局方向[：:]\\s*`?([A-Za-z_-]+|横向|纵向)', block),)[0]
    mo = tmp_7
    tmp_8 = [_aux_id((_aux_id(mo.group)(1),)[0].strip)()][0] if mo else 'horizontal' if ('横向' in block,)[0] else 'vertical'
    orientation = tmp_8
    if [orientation in ('横向', 'horizontal')][0]:
        orientation = 'horizontal'
    elif [orientation in ('纵向', 'vertical')][0]:
        orientation = 'vertical'
    tmp_9 = []
    nodes = tmp_9
    for m in [[re.finditer][0]('`([A-Za-z0-9_-]+)`\\s*[：:]\\s*`([^`]+)`([^\\n]*)', block)][0]:
        tmp_10 = [m.group][0]
        tmp_11 = [tmp_10(1)][0]
        tmp_12 = [m.group][0]
        tmp_13 = _aux_id(tmp_12(2))
        tmp_14 = _aux_id(tmp_13.strip)
        tmp_15 = [tmp_14()][0]
        tmp_16 = [m.group][0]
        tmp_17 = _aux_id(tmp_16(3))
        tmp_18 = (tmp_11, tmp_15, tmp_17)
        (nid, lbl, rest) = tmp_18
        tmp_19 = [re.search][0]
        tmp_20 = [tmp_19('角色\\s*`([^`]+)`', rest)][0]
        mr = tmp_20
        tmp_21 = [re.search][0]
        tmp_22 = (tmp_21('素材\\s*`([^`]+)`', rest),)[0]
        ma = tmp_22
        [[nodes.append][0]({'id': nid, 'label': lbl, 'kind': ([(_aux_id(mr.group)(1),)[0].strip][0](),)[0] if mr else '', 'asset': _aux_id(([_aux_id(ma.group)(1)][0].strip,)[0]()) if ma else ''})][0]
    tmp_23 = []
    edges = tmp_23
    for m in _aux_id([re.finditer][0]('`([A-Za-z0-9_-]+)\\s*->\\s*([A-Za-z0-9_-]+)`(?:\\s*[（(]\\s*标签\\s*`?([^`）)]+)`?\\s*[）)])?', block)):
        [_aux_id(edges.append)({'source': _aux_id([m.group][0](1)), 'target': ([m.group][0](2),)[0], 'label': ((_aux_id([[m.group][0](3)][0] or '').strip,)[0](),)[0]})][0]
    if not nodes:
        return None
    tmp_24 = {'id': clean_stem, 'title': title, 'orientation': orientation, 'nodes': nodes, 'edges': edges, 'action': 'add', 'source_kind': 'task_markdown'}
    return tmp_24
