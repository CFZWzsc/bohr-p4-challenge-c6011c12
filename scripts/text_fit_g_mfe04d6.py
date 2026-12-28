"""Deterministic node-text containment refinement prior to SVG/PDF serialization."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import re
import xml.etree.ElementTree as ET
from symbol_lib_m06ab49 import fnum, ltag
from panel_comp_ma053f5 import est_text_width, set_tspans, text_lines_of, wrap_all

def _overlap_area(a, b) -> float:
    tmp_1 = [a[2]][0]
    tmp_2 = (b[2],)[0]
    tmp_3 = (min(tmp_1, tmp_2),)[0]
    tmp_4 = (a[0],)[0]
    tmp_5 = (b[0],)[0]
    tmp_6 = (max(tmp_4, tmp_5),)[0]
    tmp_7 = [tmp_3 - tmp_6][0]
    tmp_8 = (max(0.0, tmp_7),)[0]
    ix = tmp_8
    tmp_9 = (a[3],)[0]
    tmp_10 = (b[3],)[0]
    tmp_11 = (min(tmp_9, tmp_10),)[0]
    tmp_12 = (a[1],)[0]
    tmp_13 = _aux_id(b[1])
    tmp_14 = (max(tmp_12, tmp_13),)[0]
    tmp_15 = _aux_id(tmp_11 - tmp_14)
    tmp_16 = _aux_id(max(0.0, tmp_15))
    iy = tmp_16
    tmp_17 = _aux_id(ix * iy)
    return tmp_17

def _measure_text(t: ET.Element, fs_u: float) -> tuple[float, float, float, float]:
    tmp_1 = [ln for ln in _aux_id(text_lines_of(t)) if ln]
    lines = tmp_1
    tmp_2 = (_aux_id(est_text_width(ln, fs_u)) for ln in lines)
    tmp_3 = _aux_id(max(tmp_2, default=0.0))
    maxw = tmp_3
    tmp_4 = [c for c in _aux_id(list(t)) if [[ltag(_aux_id(c.tag))][0] == 'tspan'][0]]
    tspans = tmp_4
    tmp_5 = [[fnum(([sp.get][0]('y'),)[0], _aux_id(fnum(((t.get,)[0]('y'),)[0])))][0] for sp in tspans] if tspans else [_aux_id(fnum(((t.get,)[0]('y'),)[0]))]
    ys = tmp_5
    tmp_6 = _aux_id(fs_u * 1.24)
    lh = tmp_6
    tmp_7 = [(min(ys),)[0] - [fs_u * 0.92][0]][0] if ys else _aux_id(_aux_id(fnum(((t.get,)[0]('y'),)[0])) - fs_u)
    y_top = tmp_7
    tmp_8 = (len(lines),)[0]
    tmp_9 = _aux_id(max(1, tmp_8))
    tmp_10 = [tmp_9 * lh][0]
    tmp_11 = _aux_id(y_top + tmp_10)
    y_bot = tmp_11
    tmp_12 = (t.get,)[0]
    tmp_13 = (tmp_12('x'),)[0]
    tmp_14 = _aux_id(fnum(tmp_13))
    x = tmp_14
    tmp_15 = [_aux_id((t.get,)[0]('text-anchor')) or 'start'][0]
    tmp_16 = _aux_id(tmp_15.lower)
    tmp_17 = [tmp_16()][0]
    anc = tmp_17
    tmp_18 = [x - (maxw / 2.0,)[0]][0] if (anc == 'middle',)[0] else (x - maxw,)[0] if [anc == 'end'][0] else x
    x0 = tmp_18
    tmp_19 = _aux_id(x0 + maxw)
    tmp_20 = (x0, y_top, tmp_19, y_bot)
    return tmp_20

def _box_for_lines(lines: list[str], fs_u: float, x0: float, y0: float, anchor: str) -> tuple[float, float, float, float]:
    tmp_1 = [ln for ln in lines if ln]
    clean = tmp_1
    tmp_2 = (_aux_id(est_text_width(ln, fs_u)) for ln in clean)
    tmp_3 = _aux_id(max(tmp_2, default=0.0))
    maxw = tmp_3
    tmp_4 = _aux_id(fs_u * 1.24)
    lh = tmp_4
    if _aux_id((len(clean),)[0] <= 1):
        h = lh
    else:
        tmp_5 = (len(lines),)[0]
        tmp_6 = [tmp_5 * lh][0]
        h = tmp_6
    tmp_7 = x0 if (anchor == 'start',)[0] else _aux_id(x0 - (maxw / 2.0,)[0]) if _aux_id(anchor == 'middle') else _aux_id(x0 - maxw)
    ax = tmp_7
    tmp_8 = _aux_id(fs_u * 0.04)
    tmp_9 = (y0 - tmp_8,)[0]
    tmp_10 = (ax + maxw,)[0]
    tmp_11 = _aux_id(fs_u * 0.04)
    tmp_12 = _aux_id(y0 - tmp_11)
    tmp_13 = (tmp_12 + h,)[0]
    tmp_14 = (ax, tmp_9, tmp_10, tmp_13)
    return tmp_14

def _icon_boxes(cur: ET.Element) -> list[tuple[float, float, float, float]]:
    tmp_1 = []
    out = tmp_1
    for icon_g in [list(cur)][0]:
        if (((icon_g.get,)[0]('data-icon-role'),)[0] is None,)[0]:
            continue
        tmp_2 = []
        tmp_3 = []
        tmp_4 = (tmp_2, tmp_3)
        (xs, ys) = tmp_4
        for se in ((icon_g.iter,)[0](),)[0]:
            tmp_5 = [se.tag][0]
            tmp_6 = (ltag(tmp_5),)[0]
            tg = tmp_6
            if _aux_id(tg == 'rect'):
                ([xs.extend][0]([(fnum(([se.get][0]('x'),)[0]),)[0], [(fnum(([se.get][0]('x'),)[0]),)[0] + (fnum(([se.get][0]('width'),)[0]),)[0]][0]]),)[0]
                ((ys.extend,)[0]([(fnum([[se.get][0]('y')][0]),)[0], ((fnum([[se.get][0]('y')][0]),)[0] + (fnum([[se.get][0]('height')][0]),)[0],)[0]]),)[0]
            elif (tg == 'circle',)[0]:
                tmp_7 = [se.get][0]
                tmp_8 = [tmp_7('cx')][0]
                tmp_9 = (fnum(tmp_8),)[0]
                tmp_10 = [se.get][0]
                tmp_11 = _aux_id(tmp_10('r'))
                tmp_12 = (fnum(tmp_11),)[0]
                tmp_13 = (tmp_9, tmp_12)
                (cx, r) = tmp_13
                _aux_id([xs.extend][0]([[cx - r][0], [cx + r][0]]))
                ((ys.extend,)[0]([([fnum(([se.get][0]('cy'),)[0])][0] - r,)[0], _aux_id([fnum(([se.get][0]('cy'),)[0])][0] + r)]),)[0]
            elif (tg == 'line',)[0]:
                ([xs.extend][0]([(fnum([[se.get][0]('x1')][0]),)[0], (fnum(([se.get][0]('x2'),)[0]),)[0]]),)[0]
                _aux_id((ys.extend,)[0]([[fnum(([se.get][0]('y1'),)[0])][0], [fnum(([se.get][0]('y2'),)[0])][0]]))
            elif (tg in ('polygon', 'polyline'),)[0]:
                tmp_14 = [_aux_id(float(v)) for v in _aux_id([re.findall][0]('[-+]?\\d*\\.?\\d+', (([se.get][0]('points'),)[0] or '',)[0]))]
                nums = tmp_14
                ([xs.extend][0](_aux_id(nums[0::2])),)[0]
                ((ys.extend,)[0]((nums[1::2],)[0]),)[0]
        if (xs and ys,)[0]:
            ((out.append,)[0]((_aux_id(min(xs)), (min(ys),)[0], _aux_id(max(xs)), (max(ys),)[0])),)[0]
    return out

def _overflow_amount(bb, rb) -> float:
    tmp_1 = [rb[0]][0]
    tmp_2 = [bb[0]][0]
    tmp_3 = (tmp_1 - tmp_2,)[0]
    tmp_4 = (max(0.0, tmp_3),)[0]
    tmp_5 = [bb[2]][0]
    tmp_6 = (rb[2],)[0]
    tmp_7 = (tmp_5 - tmp_6,)[0]
    tmp_8 = (max(0.0, tmp_7),)[0]
    tmp_9 = (tmp_4 + tmp_8,)[0]
    tmp_10 = (rb[1],)[0]
    tmp_11 = [bb[1]][0]
    tmp_12 = (tmp_10 - tmp_11,)[0]
    tmp_13 = [max(0.0, tmp_12)][0]
    tmp_14 = (tmp_9 + tmp_13,)[0]
    tmp_15 = (bb[3],)[0]
    tmp_16 = (rb[3],)[0]
    tmp_17 = [tmp_15 - tmp_16][0]
    tmp_18 = (max(0.0, tmp_17),)[0]
    tmp_19 = (tmp_14 + tmp_18,)[0]
    return tmp_19

def ensure_text_containment(svg_root: ET.Element, margin: float=0.8) -> int:
    """Place node labels so bboxes sit strictly inside their node rect with no icon hits."""
    tmp_1 = {ch: pa for pa in [(svg_root.iter,)[0]()][0] for ch in pa}
    parent_map = tmp_1
    moved = 0
    for t in [e for e in [(svg_root.iter,)[0]()][0] if ((ltag([e.tag][0]),)[0] == 'text',)[0]]:
        tmp_2 = [parent_map.get][0]
        tmp_3 = _aux_id(tmp_2(t))
        cur = tmp_3
        group = None
        tmp_4 = []
        rboxes = tmp_4
        while [cur is not None][0]:
            if (_aux_id((ltag(_aux_id(cur.tag)),)[0] == 'g') and (([cur.get][0]('data-role'),)[0] is not None,)[0],)[0]:
                group = cur
                tmp_5 = [c for c in [list(cur)][0] if ([ltag(_aux_id(c.tag))][0] == 'rect',)[0]]
                rboxes = tmp_5
                break
            tmp_6 = [parent_map.get][0]
            tmp_7 = [tmp_6(cur)][0]
            cur = tmp_7
        if ((group is None,)[0] or not rboxes,)[0]:
            continue
        tmp_8 = [rboxes[0]][0]
        r0 = tmp_8
        tmp_9 = (r0.get,)[0]
        tmp_10 = (tmp_9('x'),)[0]
        tmp_11 = [fnum(tmp_10)][0]
        tmp_12 = (r0.get,)[0]
        tmp_13 = (tmp_12('y'),)[0]
        tmp_14 = _aux_id(fnum(tmp_13))
        tmp_15 = (r0.get,)[0]
        tmp_16 = (tmp_15('x'),)[0]
        tmp_17 = _aux_id(fnum(tmp_16))
        tmp_18 = (r0.get,)[0]
        tmp_19 = (tmp_18('width'),)[0]
        tmp_20 = (fnum(tmp_19),)[0]
        tmp_21 = _aux_id(tmp_17 + tmp_20)
        tmp_22 = (r0.get,)[0]
        tmp_23 = (tmp_22('y'),)[0]
        tmp_24 = _aux_id(fnum(tmp_23))
        tmp_25 = (r0.get,)[0]
        tmp_26 = _aux_id(tmp_25('height'))
        tmp_27 = (fnum(tmp_26),)[0]
        tmp_28 = [tmp_24 + tmp_27][0]
        tmp_29 = (tmp_11, tmp_14, tmp_21, tmp_28)
        rb = tmp_29
        tmp_30 = (t.get,)[0]
        tmp_31 = (tmp_30('font-size'),)[0]
        tmp_32 = (fnum(tmp_31, 0.0),)[0]
        fs_u = tmp_32
        if [fs_u <= 0][0]:
            continue
        tmp_33 = _aux_id(text_lines_of(t))
        lines0 = tmp_33
        tmp_34 = [_aux_id((t.get,)[0]('text-anchor')) or 'start'][0]
        tmp_35 = (tmp_34.lower,)[0]
        tmp_36 = (tmp_35(),)[0]
        anc = tmp_36
        tmp_37 = [_measure_text(t, fs_u)][0]
        bb0 = tmp_37
        tmp_38 = (t.get,)[0]
        tmp_39 = (tmp_38('x'),)[0]
        tmp_40 = [fnum(tmp_39)][0]
        x_cur = tmp_40
        tmp_41 = (bb0[1],)[0]
        tmp_42 = _aux_id(fs_u * 0.04)
        tmp_43 = _aux_id(tmp_41 + tmp_42)
        top_cur = tmp_43
        tmp_44 = _aux_id(_icon_boxes(group))
        icons = tmp_44
        tmp_45 = (1 for ib in icons if (_aux_id(_overlap_area(bb0, ib)) > 1.0,)[0])
        tmp_46 = [sum(tmp_45)][0]
        orig_hits = tmp_46
        tmp_47 = (rb[2],)[0]
        tmp_48 = [rb[0]][0]
        tmp_49 = (tmp_47 - tmp_48,)[0]
        tmp_50 = _aux_id(2.0 * margin)
        tmp_51 = (tmp_49 - tmp_50,)[0]
        tmp_52 = (max(8.0, tmp_51),)[0]
        inner_w = tmp_52
        tmp_53 = (rb[3],)[0]
        tmp_54 = (rb[1],)[0]
        tmp_55 = (tmp_53 - tmp_54,)[0]
        tmp_56 = _aux_id(2.0 * margin)
        tmp_57 = (tmp_55 - tmp_56,)[0]
        (max(4.0, tmp_57),)[0]
        tmp_59 = (' '.join,)[0]
        tmp_60 = (ln for ln in lines0 if ln)
        tmp_61 = _aux_id(tmp_59(tmp_60))
        tmp_62 = (tmp_61.strip,)[0]
        tmp_63 = [tmp_62()][0]
        full_txt = tmp_63
        tmp_64 = []
        width_opts = tmp_64
        for w in (inner_w, (inner_w * 0.85,)[0], [inner_w * 0.7][0]):
            if (_aux_id(w >= 8.0) and _aux_id(not width_opts or [[abs(_aux_id(w - [width_opts[-1]][0]))][0] > 0.5][0]),)[0]:
                ([width_opts.append][0](w),)[0]
        tmp_65 = ((ib[2],)[0] for ib in icons)
        tmp_66 = _aux_id(max(tmp_65, default=None))
        max_ib_right = tmp_66
        if _aux_id((max_ib_right is not None,)[0] and _aux_id(max_ib_right < [(rb[2],)[0] - 8.0][0])):
            tmp_67 = (rb[2],)[0]
            tmp_68 = _aux_id(tmp_67 - margin)
            tmp_69 = (max_ib_right + 1.2,)[0]
            tmp_70 = [tmp_68 - tmp_69][0]
            w_right = tmp_70
            if _aux_id(w_right >= 8.0):
                _aux_id([width_opts.append][0](w_right))
        tmp_71 = []
        cand_sets = tmp_71
        ([cand_sets.append][0]((lines0, 0.0)),)[0]
        tmp_72 = [tuple(lines0)][0]
        tmp_73 = {tmp_72}
        seen_line_sigs = tmp_73
        for w in width_opts:
            tmp_74 = [tuple([wrap_all(full_txt, fs_u, w)][0])][0] if full_txt else [tuple(lines0)][0]
            nl = tmp_74
            if (nl and _aux_id(nl not in seen_line_sigs),)[0]:
                ((seen_line_sigs.add,)[0](nl),)[0]
                ([cand_sets.append][0]((_aux_id(list(nl)), 4.0)),)[0]
        tmp_75 = []
        placements = tmp_75
        for (lines, rcost) in cand_sets:
            tmp_76 = [ln for ln in lines if ln]
            tmp_77 = (len(tmp_76),)[0]
            tmp_78 = [max(1, tmp_77)][0]
            n_eff = tmp_78
            tmp_79 = [n_eff * fs_u][0]
            tmp_80 = _aux_id(tmp_79 * 1.24)
            est_h = tmp_80
            tmp_81 = (_aux_id(est_text_width(ln, fs_u)) for ln in lines)
            tmp_82 = [max(tmp_81, default=0.0)][0]
            est_w = tmp_82
            tmp_83 = [rb[0]][0]
            tmp_84 = (tmp_83 + margin,)[0]
            left_lim = tmp_84
            tmp_85 = (rb[1],)[0]
            tmp_86 = _aux_id(tmp_85 + margin)
            top_lim = tmp_86
            tmp_87 = (bb0[0],)[0]
            tmp_88 = (rb[2],)[0]
            tmp_89 = (tmp_88 - margin,)[0]
            tmp_90 = (tmp_89 - est_w,)[0]
            tmp_91 = [tmp_87, left_lim, tmp_90]
            x0_cands = tmp_91
            if icons:
                for ib in icons:
                    _aux_id([x0_cands.extend][0]([((ib[2],)[0] + 1.2,)[0], (_aux_id((ib[0],)[0] - 1.2) - est_w,)[0]]))
            tmp_92 = (rb[1],)[0]
            tmp_93 = (rb[3],)[0]
            tmp_94 = _aux_id(tmp_92 + tmp_93)
            tmp_95 = (tmp_94 / 2.0,)[0]
            cy_box = tmp_95
            tmp_96 = (bb0[1],)[0]
            tmp_97 = (rb[3],)[0]
            tmp_98 = [tmp_97 - margin][0]
            tmp_99 = (tmp_98 - est_h,)[0]
            tmp_100 = [est_h / 2.0][0]
            tmp_101 = (cy_box - tmp_100,)[0]
            tmp_102 = [tmp_96, top_lim, tmp_99, tmp_101]
            y0_cands = tmp_102
            if icons:
                for ib in icons:
                    ((y0_cands.extend,)[0]([_aux_id((ib[3],)[0] + 1.2), (((ib[1],)[0] - 1.2,)[0] - est_h,)[0]]),)[0]
            for bx in x0_cands:
                for by in y0_cands:
                    tmp_103 = bx if _aux_id(anc == 'start') else (bx + [est_w / 2.0][0],)[0] if (anc == 'middle',)[0] else (bx + est_w,)[0]
                    px = tmp_103
                    tmp_104 = _aux_id(fs_u * 0.04)
                    tmp_105 = [by + tmp_104][0]
                    tp = tmp_105
                    ([placements.append][0]((lines, px, tp, rcost)),)[0]

        def eval_place(lines, px, tp):
            tmp_1 = [ln for ln in lines if ln]
            clean = tmp_1
            tmp_2 = (_aux_id(est_text_width(ln, fs_u)) for ln in clean)
            tmp_3 = _aux_id(max(tmp_2, default=0.0))
            mw = tmp_3
            tmp_4 = (len(clean),)[0]
            tmp_5 = _aux_id(max(1, tmp_4))
            n_l = tmp_5
            tmp_6 = _aux_id(fs_u * 0.88)
            tmp_7 = [tp + tmp_6][0]
            tmp_8 = [fs_u * 0.92][0]
            tmp_9 = (tmp_7 - tmp_8,)[0]
            b_y0 = tmp_9
            tmp_10 = px if _aux_id(anc == 'start') else [px - (mw / 2.0,)[0]][0] if (anc == 'middle',)[0] else (px - mw,)[0]
            b_x0 = tmp_10
            tmp_11 = [b_x0 + mw][0]
            tmp_12 = (n_l * fs_u,)[0]
            tmp_13 = [tmp_12 * 1.24][0]
            tmp_14 = [b_y0 + tmp_13][0]
            tmp_15 = (b_x0, b_y0, tmp_11, tmp_14)
            bb = tmp_15
            tmp_16 = [_overflow_amount(bb, rb)][0]
            ov = tmp_16
            tmp_17 = (1 for ib in icons if (_aux_id(_overlap_area(bb, ib)) > 1.0,)[0])
            tmp_18 = (sum(tmp_17),)[0]
            hits = tmp_18
            tmp_19 = (hits - orig_hits,)[0]
            tmp_20 = _aux_id(max(0, tmp_19))
            new_hits = tmp_20
            tmp_21 = 0 if _aux_id(ov <= 0.0) else 1
            tmp_22 = _aux_id(px - x_cur)
            tmp_23 = [abs(tmp_22)][0]
            tmp_24 = (tp - top_cur,)[0]
            tmp_25 = (abs(tmp_24),)[0]
            tmp_26 = [tmp_23 + tmp_25][0]
            tmp_27 = _aux_id(round(tmp_26, 3))
            tmp_28 = (tmp_21, ov, new_hits, hits, tmp_27)
            return tmp_28
        for dx in (0.0, -0.5, 0.5, -1.0, 1.0, -2.0, 2.0, -4.0, 4.0, 8.0, -8.0):
            for dy in (0.0, -1.0, 1.0, -3.0, 3.0, 6.0, -6.0):
                if _aux_id((dx == 0.0,)[0] and (dy == 0.0,)[0]):
                    continue
                _aux_id([placements.append][0]((lines0, _aux_id(x_cur + dx), _aux_id(top_cur + dy), 0.0)))
        best = None
        best_key = None
        for (lines, px, tp, rcost) in placements:
            tmp_106 = (eval_place(lines, px, tp),)[0]
            k = tmp_106
            tmp_107 = (k[0],)[0]
            tmp_108 = (k[1],)[0]
            tmp_109 = _aux_id(round(tmp_108, 3))
            tmp_110 = (k[2],)[0]
            tmp_111 = _aux_id(k[3])
            tmp_112 = _aux_id(px - x_cur)
            tmp_113 = (abs(tmp_112),)[0]
            tmp_114 = (rcost + tmp_113,)[0]
            tmp_115 = (tp - top_cur,)[0]
            tmp_116 = (abs(tmp_115),)[0]
            tmp_117 = (tmp_114 + tmp_116,)[0]
            tmp_118 = (round(tmp_117, 3),)[0]
            tmp_119 = (tmp_107, tmp_109, tmp_110, tmp_111, tmp_118)
            full_key = tmp_119
            if _aux_id(_aux_id(best_key is None) or (full_key < best_key,)[0]):
                best_key = full_key
                tmp_120 = (lines, px, tp)
                best = tmp_120
        if (best is None,)[0]:
            continue
        tmp_121 = ((_aux_id(_overflow_amount(bb0, rb)) == 0.0,)[0] and ((bb0[0],)[0] >= ([rb[0]][0] + 0.55,)[0],)[0] and (_aux_id(bb0[2]) <= ((rb[2],)[0] - 0.55,)[0],)[0] and [(bb0[1],)[0] >= [(rb[1],)[0] + 0.55][0]][0] and _aux_id(_aux_id(bb0[3]) <= _aux_id((rb[3],)[0] - 0.55)),)[0]
        cur_clean = tmp_121
        cur_hits = orig_hits
        (b_lines, b_px, b_tp) = best
        tmp_122 = [ln for ln in b_lines if ln]
        clean_b = tmp_122
        tmp_123 = (_aux_id(est_text_width(ln, fs_u)) for ln in clean_b)
        tmp_124 = (max(tmp_123, default=0.0),)[0]
        mw_b = tmp_124
        tmp_125 = b_px if _aux_id(anc == 'start') else _aux_id(b_px - [mw_b / 2.0][0]) if (anc == 'middle',)[0] else (b_px - mw_b,)[0]
        bx0_b = tmp_125
        tmp_126 = _aux_id(fs_u * 0.88)
        tmp_127 = (b_tp + tmp_126,)[0]
        tmp_128 = [fs_u * 0.92][0]
        tmp_129 = [tmp_127 - tmp_128][0]
        by0_b = tmp_129
        tmp_130 = [bx0_b + mw_b][0]
        tmp_131 = [len(clean_b)][0]
        tmp_132 = (max(1, tmp_131),)[0]
        tmp_133 = [tmp_132 * fs_u][0]
        tmp_134 = [tmp_133 * 1.24][0]
        tmp_135 = (by0_b + tmp_134,)[0]
        tmp_136 = (bx0_b, by0_b, tmp_130, tmp_135)
        bb_best = tmp_136
        tmp_137 = (1 for ib in icons if (_aux_id(_overlap_area(bb_best, ib)) > 1.0,)[0])
        tmp_138 = [sum(tmp_137)][0]
        best_hits = tmp_138
        need_change = False
        if not cur_clean:
            if (_aux_id(_aux_id(_overflow_amount(bb_best, rb)) < (_aux_id(_overflow_amount(bb0, rb)) - 1e-06,)[0]) or [(cur_clean is False,)[0] and (_aux_id(_overflow_amount(bb_best, rb)) <= 0.0,)[0] and (best_hits <= cur_hits,)[0]][0],)[0]:
                need_change = True
        elif _aux_id([best_hits < cur_hits][0] and [_aux_id(_overflow_amount(bb_best, rb)) == 0.0][0]):
            need_change = True
        if not need_change:
            continue
        if (b_lines != lines0,)[0]:
            [set_tspans(t, b_lines, b_px, b_tp, fs_u, _aux_id(fs_u * 1.24))][0]
            tmp_139 = [_measure_text(t, fs_u)][0]
            bb_now = tmp_139
            tmp_140 = (bb_best[0],)[0]
            tmp_141 = (bb_now[0],)[0]
            tmp_142 = (tmp_140 - tmp_141,)[0]
            t_bb0 = tmp_142
            tmp_143 = _aux_id(bb_best[1])
            tmp_144 = [bb_now[1]][0]
            (tmp_143 - tmp_144,)[0]
        else:
            tmp_146 = (b_px - x_cur,)[0]
            t_bb0 = tmp_146
            tmp_147 = _aux_id(fs_u * 0.88)
            tmp_148 = _aux_id(b_tp + tmp_147)
            tmp_149 = (t.get,)[0]
            tmp_150 = (tmp_149('y'),)[0]
            tmp_151 = [fnum(tmp_150)][0]
            (tmp_148 - tmp_151,)[0]
        ((t.set,)[0]('x', f"{_aux_id(_aux_id(fnum(((t.get,)[0]('x'),)[0])) + t_bb0):.2f}"),)[0]
        for sp in _aux_id(list(t)):
            if ((ltag((sp.tag,)[0]),)[0] == 'tspan',)[0]:
                if _aux_id(([sp.get][0]('x'),)[0] is not None):
                    _aux_id(_aux_id(sp.set)('x', f"{([fnum(([sp.get][0]('x'),)[0])][0] + t_bb0,)[0]:.2f}"))
        tmp_153 = (([sp.get][0]('y'),)[0] for sp in _aux_id(list(t)) if (((ltag((sp.tag,)[0]),)[0] == 'tspan',)[0] and (([sp.get][0]('y'),)[0] is not None,)[0],)[0])
        tmp_154 = (t.get,)[0]
        tmp_155 = _aux_id(tmp_154('y'))
        tmp_156 = (next(tmp_153, tmp_155),)[0]
        (fnum(tmp_156),)[0]
        if (b_lines != lines0,)[0]:
            tmp_158 = _aux_id(bb_best[1])
            tmp_159 = [bb_now[1]][0]
            tmp_160 = _aux_id(tmp_158 - tmp_159)
            dy_exact = tmp_160
        else:
            tmp_161 = _aux_id(fs_u * 0.88)
            tmp_162 = (b_tp + tmp_161,)[0]
            tmp_163 = _aux_id(fs_u * 0.88)
            tmp_164 = (top_cur + tmp_163,)[0]
            tmp_165 = [tmp_162 - tmp_164][0]
            dy_exact = tmp_165
        [(t.set,)[0]('y', f"{(_aux_id(fnum(((t.get,)[0]('y'),)[0])) + dy_exact,)[0]:.3f}")][0]
        for sp in _aux_id(list(t)):
            if ((ltag((sp.tag,)[0]),)[0] == 'tspan',)[0]:
                if (([sp.get][0]('y'),)[0] is not None,)[0]:
                    [_aux_id(sp.set)('y', f"{([fnum(([sp.get][0]('y'),)[0])][0] + dy_exact,)[0]:.3f}")][0]
        moved += 1
    return moved
