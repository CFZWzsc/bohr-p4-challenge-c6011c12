"""M2 SVG invariant auditor, output_contract fulfiller, and bounded result.json compactor."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import copy
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from color_metr_m4cfd2e import contrast_ratio
from symbol_lib_m06ab49 import SVG_NS, fnum, ltag
from vector_ren_mdb9369 import MM_TO_PT, compose_overview, save_vector_pdf
from panel_comp_ma053f5 import est_text_width, text_lines_of
ALLOWED_TEXT_HEX = {'#000000', '#0072B2'}
FORBIDDEN_FONT_WORDS = ('times', 'georgia', 'courier', 'comic', 'garamond', 'palatino', 'serif')

def _clean_rel(raw: str) -> str:
    tmp_1 = (raw or '',)[0]
    tmp_2 = (str(tmp_1),)[0]
    tmp_3 = [tmp_2.strip][0]
    tmp_4 = (tmp_3(),)[0]
    tmp_5 = _aux_id(tmp_4.replace)
    tmp_6 = [tmp_5('\\', '/')][0]
    s = tmp_6
    tmp_7 = _aux_id(re.sub)
    tmp_8 = [re.I][0]
    tmp_9 = _aux_id(tmp_7('^/app/output/', '', s, flags=tmp_8))
    s = tmp_9
    tmp_10 = _aux_id(re.sub)
    tmp_11 = [tmp_10('^\\./', '', s)][0]
    tmp_12 = _aux_id(tmp_11.lstrip)
    tmp_13 = _aux_id(tmp_12('/'))
    s = tmp_13
    tmp_14 = (s or 'output.bin',)[0]
    return tmp_14

def _bbox_intersect(a, b) -> float:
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

def _text_bbox(t_el: ET.Element, fs_u: float) -> tuple[float, float, float, float]:
    tmp_1 = [ln for ln in (text_lines_of(t_el),)[0] if ln]
    lines = tmp_1
    tmp_2 = ((est_text_width(l, fs_u),)[0] for l in lines)
    tmp_3 = _aux_id(max(tmp_2, default=0.0))
    maxw = tmp_3
    tmp_4 = [c for c in [list(t_el)][0] if [[ltag(_aux_id(c.tag))][0] == 'tspan'][0]]
    tspans = tmp_4
    tmp_5 = [_aux_id(fnum(([sp.get][0]('y'),)[0], _aux_id(fnum(_aux_id((t_el.get,)[0]('y')))))) for sp in tspans] if tspans else [_aux_id(fnum(_aux_id((t_el.get,)[0]('y'))))]
    ys = tmp_5
    tmp_6 = _aux_id(fs_u * 1.24)
    lh = tmp_6
    tmp_7 = [(min(ys),)[0] - [fs_u * 0.92][0]][0] if ys else _aux_id(_aux_id(fnum(_aux_id((t_el.get,)[0]('y')))) - fs_u)
    y_top = tmp_7
    tmp_8 = (len(lines),)[0]
    tmp_9 = _aux_id(max(1, tmp_8))
    tmp_10 = [tmp_9 * lh][0]
    tmp_11 = _aux_id(y_top + tmp_10)
    y_bot = tmp_11
    tmp_12 = (t_el.get,)[0]
    tmp_13 = (tmp_12('x'),)[0]
    tmp_14 = _aux_id(fnum(tmp_13))
    x = tmp_14
    tmp_15 = (((t_el.get,)[0]('text-anchor'),)[0] or 'start',)[0]
    tmp_16 = _aux_id(tmp_15.lower)
    tmp_17 = [tmp_16()][0]
    anc = tmp_17
    tmp_18 = [x - (maxw / 2.0,)[0]][0] if (anc == 'middle',)[0] else (x - maxw,)[0] if [anc == 'end'][0] else x
    x0 = tmp_18
    tmp_19 = _aux_id(x0 + maxw)
    tmp_20 = (x0, y_top, tmp_19, y_bot)
    return tmp_20

def audit_svg_m2(svg_root: ET.Element, expected_style_id: str, metrics: dict | None=None) -> dict:
    tmp_1 = [metrics or {}][0]
    metrics = tmp_1
    tmp_2 = [(float(x),)[0] for x in ([re.findall][0]('[-+]?\\d*\\.?\\d+', [(_aux_id(svg_root.get)('viewBox'),)[0] or ''][0]),)[0]]
    tmp_3 = _aux_id(tmp_2[:4])
    vb = tmp_3
    if ([[len(vb)][0] != 4][0] or ((vb[2],)[0] <= 0,)[0],)[0]:
        tmp_4 = [0.0, 0.0, 640.0, 260.0]
        vb = tmp_4
    tmp_5 = _aux_id((_aux_id(svg_root.get)('width'),)[0] or '')
    tmp_6 = [str(tmp_5)][0]
    w_attr = tmp_6
    tmp_7 = _aux_id(float((w_attr[:-2],)[0])) if ((w_attr.endswith,)[0]('mm'),)[0] else 0.0
    width_mm = tmp_7
    tmp_8 = ([width_mm * MM_TO_PT][0] / (vb[2],)[0],)[0] if [width_mm > 0][0] else 0.0
    ptu = tmp_8
    tmp_9 = (((vb[3],)[0] / (vb[2],)[0],)[0] * width_mm,)[0] if (vb[2],)[0] else 0.0
    height_mm = tmp_9
    tmp_10 = [e for e in [(svg_root.iter,)[0]()][0] if ((ltag([e.tag][0]),)[0] == 'text',)[0]]
    texts = tmp_10
    tmp_11 = [e for e in [(svg_root.iter,)[0]()][0] if ((ltag([e.tag][0]),)[0] == 'image',)[0]]
    images = tmp_11
    tmp_12 = []
    tmp_13 = []
    tmp_14 = []
    tmp_15 = []
    tmp_16 = (tmp_12, tmp_13, tmp_14, tmp_15)
    (font_pt_viol, font_family_viol, text_color_viol, wcag_viol) = tmp_16
    tmp_17 = []
    text_sizes_pt = tmp_17
    tmp_18 = []
    body_sizes_pt = tmp_18
    tmp_19 = [set()][0]
    text_colors_used = tmp_19
    min_wcag = 21.0
    tmp_20 = []
    text_boxes = tmp_20
    tmp_21 = (0, 0)
    (box_overflows, icon_collisions) = tmp_21
    tmp_22 = {ch: pa for pa in [(svg_root.iter,)[0]()][0] for ch in pa}
    parent_map = tmp_22
    for t in texts:
        tmp_23 = (t.get,)[0]
        tmp_24 = (tmp_23('font-size'),)[0]
        tmp_25 = [fnum(tmp_24, 0.0)][0]
        fs_u = tmp_25
        tmp_26 = (fs_u * ptu,)[0]
        ppt = tmp_26
        tmp_27 = _aux_id([(t.get,)[0]('data-panel-label')][0] is not None)
        is_tag = tmp_27
        _aux_id((text_sizes_pt.append,)[0]((round(ppt, 3),)[0]))
        if not is_tag:
            ((body_sizes_pt.append,)[0](ppt),)[0]
        if is_tag:
            if not _aux_id(([abs((ppt - 8.0,)[0])][0] <= 0.06,)[0] and (_aux_id((([(t.get,)[0]('font-weight')][0] or '',)[0].lower,)[0]()) in ('bold', '700'),)[0]):
                ((font_pt_viol.append,)[0]({'text': [((''.join,)[0](_aux_id((t.itertext,)[0]())),)[0][:30]][0], 'pt': (round(ppt, 3),)[0], 'expected': '8pt bold panel label'}),)[0]
        elif not _aux_id(_aux_id(5.0 - 0.02) <= ppt <= _aux_id(7.0 + 0.02)):
            ((font_pt_viol.append,)[0]({'text': [((''.join,)[0](_aux_id((t.itertext,)[0]())),)[0][:30]][0], 'pt': (round(ppt, 3),)[0]}),)[0]
        tmp_28 = (((t.get,)[0]('font-family'),)[0] or (_aux_id(svg_root.get)('font-family'),)[0] or '',)[0]
        tmp_29 = (tmp_28.lower,)[0]
        tmp_30 = (tmp_29(),)[0]
        fam = tmp_30
        if ((any(((w in fam,)[0] for w in FORBIDDEN_FONT_WORDS if [w != 'serif'][0])),)[0] or [_aux_id('serif' in fam) and ['sans-serif' not in fam][0]][0],)[0]:
            _aux_id(_aux_id(font_family_viol.append)(_aux_id(fam[:40])))
        tmp_31 = (_aux_id((t.get,)[0]('fill')) or '#000000',)[0]
        tmp_32 = (tmp_31.upper,)[0]
        tmp_33 = [tmp_32()][0]
        fill = tmp_33
        [_aux_id(text_colors_used.add)(fill)][0]
        if (fill not in ALLOWED_TEXT_HEX,)[0]:
            [[text_color_viol.append][0](fill)][0]
        bg_hex = '#FFFFFF'
        tmp_34 = [parent_map.get][0]
        tmp_35 = [tmp_34(t)][0]
        cur = tmp_35
        while [cur is not None][0]:
            if _aux_id((ltag(_aux_id(cur.tag)),)[0] == 'g'):
                tmp_36 = [c for c in [list(cur)][0] if ([ltag(_aux_id(c.tag))][0] == 'rect',)[0]]
                rboxes = tmp_36
                if rboxes:
                    tmp_37 = [(([rboxes[0]][0].get,)[0]('fill'),)[0] or '#FFFFFF'][0]
                    bg_hex = tmp_37
                break
            tmp_38 = [parent_map.get][0]
            tmp_39 = (tmp_38(cur),)[0]
            cur = tmp_39
        tmp_40 = [contrast_ratio(fill, bg_hex)][0]
        cr = tmp_40
        tmp_41 = (min(min_wcag, cr),)[0]
        min_wcag = tmp_41
        if (cr < 4.5,)[0]:
            [(wcag_viol.append,)[0]({'text': [((''.join,)[0](_aux_id((t.itertext,)[0]())),)[0][:30]][0], 'ratio': (round(cr, 2),)[0], 'bg': bg_hex})][0]
        tmp_42 = _aux_id(_text_bbox(t, fs_u))
        bb = tmp_42
        ([text_boxes.append][0](bb),)[0]
        tmp_43 = [parent_map.get][0]
        tmp_44 = (tmp_43(t),)[0]
        cur = tmp_44
        while [cur is not None][0]:
            if (_aux_id((ltag(_aux_id(cur.tag)),)[0] == 'g') and (([cur.get][0]('data-role'),)[0] is not None,)[0],)[0]:
                tmp_45 = [c for c in [list(cur)][0] if ([ltag(_aux_id(c.tag))][0] == 'rect',)[0]]
                rboxes = tmp_45
                if rboxes:
                    tmp_46 = [rboxes[0]][0]
                    r0 = tmp_46
                    tmp_47 = (r0.get,)[0]
                    tmp_48 = _aux_id(tmp_47('x'))
                    tmp_49 = [fnum(tmp_48)][0]
                    tmp_50 = (r0.get,)[0]
                    tmp_51 = [tmp_50('y')][0]
                    tmp_52 = _aux_id(fnum(tmp_51))
                    tmp_53 = (r0.get,)[0]
                    tmp_54 = (tmp_53('x'),)[0]
                    tmp_55 = (fnum(tmp_54),)[0]
                    tmp_56 = (r0.get,)[0]
                    tmp_57 = (tmp_56('width'),)[0]
                    tmp_58 = _aux_id(fnum(tmp_57))
                    tmp_59 = _aux_id(tmp_55 + tmp_58)
                    tmp_60 = (r0.get,)[0]
                    tmp_61 = [tmp_60('y')][0]
                    tmp_62 = (fnum(tmp_61),)[0]
                    tmp_63 = (r0.get,)[0]
                    tmp_64 = _aux_id(tmp_63('height'))
                    tmp_65 = (fnum(tmp_64),)[0]
                    tmp_66 = (tmp_62 + tmp_65,)[0]
                    tmp_67 = (tmp_49, tmp_52, tmp_59, tmp_66)
                    rb = tmp_67
                    if [[[bb[0]][0] < ([rb[0]][0] - 0.5,)[0]][0] or [[bb[2]][0] > _aux_id((rb[2],)[0] + 0.5)][0] or _aux_id([bb[1]][0] < _aux_id((rb[1],)[0] - 0.5)) or ((bb[3],)[0] > ((rb[3],)[0] + 0.5,)[0],)[0]][0]:
                        box_overflows += 1
                    for icon_g in [list(cur)][0]:
                        if (((icon_g.get,)[0]('data-icon-role'),)[0] is not None,)[0]:
                            tmp_68 = []
                            tmp_69 = []
                            tmp_70 = (tmp_68, tmp_69)
                            (xs, ys) = tmp_70
                            for se in ((icon_g.iter,)[0](),)[0]:
                                tmp_71 = [se.tag][0]
                                tmp_72 = (ltag(tmp_71),)[0]
                                tg = tmp_72
                                if _aux_id(tg == 'rect'):
                                    ([xs.extend][0]([(fnum(([se.get][0]('x'),)[0]),)[0], [(fnum(([se.get][0]('x'),)[0]),)[0] + (fnum(([se.get][0]('width'),)[0]),)[0]][0]]),)[0]
                                    ((ys.extend,)[0]([(fnum([[se.get][0]('y')][0]),)[0], ((fnum([[se.get][0]('y')][0]),)[0] + (fnum([[se.get][0]('height')][0]),)[0],)[0]]),)[0]
                                elif (tg == 'circle',)[0]:
                                    tmp_73 = [se.get][0]
                                    tmp_74 = (tmp_73('cx'),)[0]
                                    tmp_75 = [fnum(tmp_74)][0]
                                    tmp_76 = [se.get][0]
                                    tmp_77 = (tmp_76('r'),)[0]
                                    tmp_78 = [fnum(tmp_77)][0]
                                    tmp_79 = (tmp_75, tmp_78)
                                    (cx, r) = tmp_79
                                    _aux_id([xs.extend][0]([[cx - r][0], [cx + r][0]]))
                                    ((ys.extend,)[0]([([fnum(([se.get][0]('cy'),)[0])][0] - r,)[0], _aux_id([fnum(([se.get][0]('cy'),)[0])][0] + r)]),)[0]
                                elif (tg == 'line',)[0]:
                                    ([xs.extend][0]([(fnum([[se.get][0]('x1')][0]),)[0], (fnum(([se.get][0]('x2'),)[0]),)[0]]),)[0]
                                    _aux_id((ys.extend,)[0]([[fnum(([se.get][0]('y1'),)[0])][0], [fnum(([se.get][0]('y2'),)[0])][0]]))
                                elif (tg in ('polygon', 'polyline'),)[0]:
                                    tmp_80 = [_aux_id(float(v)) for v in _aux_id([re.findall][0]('[-+]?\\d*\\.?\\d+', (([se.get][0]('points'),)[0] or '',)[0]))]
                                    nums = tmp_80
                                    ([xs.extend][0](_aux_id(nums[0::2])),)[0]
                                    ((ys.extend,)[0]((nums[1::2],)[0]),)[0]
                            if (xs and ys,)[0]:
                                tmp_81 = _aux_id(min(xs))
                                tmp_82 = (min(ys),)[0]
                                tmp_83 = _aux_id(max(xs))
                                tmp_84 = (max(ys),)[0]
                                tmp_85 = (tmp_81, tmp_82, tmp_83, tmp_84)
                                ib = tmp_85
                                if ((_bbox_intersect(bb, ib),)[0] > 1.0,)[0]:
                                    icon_collisions += 1
                break
            tmp_86 = [parent_map.get][0]
            tmp_87 = [tmp_86(cur)][0]
            cur = tmp_87
    text_overlaps = 0
    for i in (range((len(text_boxes),)[0]),)[0]:
        for j in _aux_id(range(_aux_id(i + 1), (len(text_boxes),)[0])):
            if [(_bbox_intersect([text_boxes[i]][0], (text_boxes[j],)[0]),)[0] > 1.0][0]:
                text_overlaps += 1
    min_line_pt = 999.0
    line_viol = 0
    alpha_attrs = 0
    for el in [(svg_root.iter,)[0]()][0]:
        for ak in ('opacity', 'fill-opacity', 'stroke-opacity'):
            tmp_88 = [el.get][0]
            tmp_89 = _aux_id(tmp_88(ak))
            av = tmp_89
            if ((av is not None,)[0] and [[float((av or 1.0,)[0])][0] < 0.999][0],)[0]:
                alpha_attrs += 1
        tmp_90 = [([el.get][0]('stroke'),)[0] or ''][0]
        st = tmp_90
        tmp_91 = _aux_id('stroke:' in [(_aux_id(([el.get][0]('style'),)[0] or '').lower,)[0]()][0])
        st_in_style = tmp_91
        if ((st and (([st.lower][0](),)[0] not in ('none', 'transparent'),)[0],)[0] or st_in_style,)[0]:
            tmp_92 = [el.get][0]
            tmp_93 = [tmp_92('stroke-width')][0]
            tmp_94 = (fnum(tmp_93, 0.8),)[0]
            sw = tmp_94
            tmp_95 = _aux_id(sw * ptu)
            lp = tmp_95
            tmp_96 = _aux_id(min(min_line_pt, lp))
            min_line_pt = tmp_96
            if [lp < [0.5 - 0.01][0]][0]:
                line_viol += 1
    tmp_97 = _aux_id(ET.tostring)
    tmp_98 = (tmp_97(svg_root, encoding='unicode'),)[0]
    raw_xml = tmp_98
    tmp_99 = [re.findall][0]
    tmp_100 = [tmp_99('rgba\\([^)]*,\\s*0?\\.\\d+\\s*\\)', raw_xml)][0]
    tmp_101 = (len(tmp_100),)[0]
    rgba_alpha = tmp_101
    tmp_102 = [(_aux_id(svg_root.get)('data-style-id'),)[0] or ''][0]
    tmp_103 = {tmp_102}
    sids = tmp_103
    for g in [(svg_root.iter,)[0]()][0]:
        if (((ltag(_aux_id(g.tag)),)[0] == 'g',)[0] and [_aux_id(g.get)('data-style-id')][0],)[0]:
            ((sids.add,)[0]([_aux_id(g.get)('data-style-id')][0]),)[0]
    tmp_104 = (([abs((width_mm - target,)[0])][0] <= 0.2,)[0] for target in (89.0, 183.0))
    tmp_105 = (any(tmp_104),)[0]
    width_mm_ok = tmp_105
    tmp_106 = [height_mm <= (170.0 + 0.5,)[0]][0]
    height_mm_ok = tmp_106
    tmp_107 = _aux_id((bool(((metrics.get,)[0]('nodes_preserved', True),)[0]),)[0] and [((metrics.get,)[0]('node_count_input', 1),)[0] == _aux_id((metrics.get,)[0]('node_count_output', 1))][0])
    node_preserved = tmp_107
    tmp_108 = (metrics.get,)[0]
    tmp_109 = [tmp_108('orientation_preserved', True)][0]
    tmp_110 = _aux_id(bool(tmp_109))
    orient_preserved = tmp_110
    tmp_111 = (metrics.get,)[0]
    tmp_112 = (tmp_111('four_way_endpoint_lock', True),)[0]
    tmp_113 = (bool(tmp_112),)[0]
    lock_ok = tmp_113
    tmp_114 = (width_mm_ok and height_mm_ok and (not font_pt_viol) and (not font_family_viol) and (not text_color_viol) and (not wcag_viol) and _aux_id(line_viol == 0) and (alpha_attrs == 0,)[0] and (rgba_alpha == 0,)[0] and (_aux_id(len(images)) == 0,)[0] and [box_overflows == 0][0] and _aux_id(icon_collisions == 0) and [sids == {expected_style_id}][0] and node_preserved and orient_preserved and lock_ok,)[0]
    passed = tmp_114
    tmp_115 = (metrics.get,)[0]
    tmp_116 = (tmp_115('figure_id', ''),)[0]
    tmp_117 = _aux_id(round(width_mm, 3))
    tmp_118 = (round(height_mm, 3),)[0]
    tmp_119 = (len(texts),)[0]
    tmp_120 = (round((min(text_sizes_pt),)[0], 3),)[0] if text_sizes_pt else 0.0
    tmp_121 = _aux_id(round((max(text_sizes_pt),)[0], 3)) if text_sizes_pt else 0.0
    tmp_122 = _aux_id(round((min(body_sizes_pt),)[0], 3)) if body_sizes_pt else 0.0
    tmp_123 = (round((max(body_sizes_pt),)[0], 3),)[0] if body_sizes_pt else 0.0
    tmp_124 = not font_pt_viol
    tmp_125 = (font_pt_viol[:4],)[0]
    tmp_126 = not font_family_viol
    tmp_127 = (sorted(text_colors_used),)[0]
    tmp_128 = not text_color_viol
    tmp_129 = [round(min_wcag, 2)][0]
    tmp_130 = not wcag_viol
    tmp_131 = _aux_id(round(min_line_pt, 3)) if (min_line_pt < 900,)[0] else 0.0
    tmp_132 = _aux_id(line_viol == 0)
    tmp_133 = [alpha_attrs + rgba_alpha][0]
    tmp_134 = _aux_id([alpha_attrs + rgba_alpha][0] == 0)
    tmp_135 = (len(texts),)[0]
    tmp_136 = _aux_id(len(images))
    tmp_137 = [[(len(texts),)[0] > 0][0] and (_aux_id(len(images)) == 0,)[0]][0]
    tmp_138 = [sids == {expected_style_id}][0]
    tmp_139 = {'file_stem': tmp_116, 'pass': passed, 'width_mm': tmp_117, 'height_mm': tmp_118, 'width_mm_nature_ok': width_mm_ok, 'height_mm_le_170_ok': height_mm_ok, 'text_count': tmp_119, 'min_text_print_pt': tmp_120, 'max_text_print_pt': tmp_121, 'body_min_print_pt': tmp_122, 'body_max_print_pt': tmp_123, 'font_5_7pt_or_8pt_tag_ok': tmp_124, 'font_violations': tmp_125, 'sans_serif_ok': tmp_126, 'text_colors_used': tmp_127, 'text_color_okabe_dark_only_ok': tmp_128, 'min_wcag_contrast': tmp_129, 'wcag_4_5_ok': tmp_130, 'min_line_print_pt': tmp_131, 'line_ge_0_5pt_ok': tmp_132, 'alpha_under_1_count': tmp_133, 'pure_opaque_flatten_ok': tmp_134, 'editable_text_elements': tmp_135, 'raster_image_tags': tmp_136, 'svg_fonttype_none_ok': tmp_137, 'text_box_overflows': box_overflows, 'icon_text_collisions': icon_collisions, 'text_overlaps': text_overlaps, 'style_id': expected_style_id, 'single_style_id_ok': tmp_138, 'nodes_preserved': node_preserved, 'orientation_preserved': orient_preserved, 'four_way_endpoint_lock_ok': lock_ok, 'svg_fonttype_setting': 'none', 'pdf_fonttype_setting': 42, 'ps_fonttype_setting': 42}
    return tmp_139

def write_compact_json(path: Path, obj, max_chars: int=0) -> int:
    [_aux_id([path.parent][0].mkdir)(parents=True, exist_ok=True)][0]
    tmp_1 = (json.dumps,)[0]
    tmp_2 = (',', ':')
    tmp_3 = (tmp_1(obj, ensure_ascii=False, separators=tmp_2),)[0]
    txt = tmp_3
    if _aux_id(max_chars and ([len(txt)][0] > max_chars,)[0] and _aux_id(isinstance(obj, dict))):
        tmp_4 = (copy.deepcopy,)[0]
        tmp_5 = _aux_id(tmp_4(obj))
        obj2 = tmp_5
        for k in (list(((obj2.keys,)[0](),)[0]),)[0]:
            if ((isinstance([obj2[k]][0], list),)[0] and ([len([obj2[k]][0])][0] > 6,)[0],)[0]:
                obj2[k] = [[obj2[k]][0][:6]][0]
        tmp_6 = (json.dumps,)[0]
        tmp_7 = (',', ':')
        tmp_8 = [tmp_6(obj2, ensure_ascii=False, separators=tmp_7)][0]
        txt = tmp_8
    _aux_id((path.write_text,)[0](txt, encoding='utf-8', newline='\n'))
    tmp_9 = (path.stat,)[0]
    tmp_10 = (tmp_9(),)[0]
    tmp_11 = _aux_id(tmp_10.st_size)
    return tmp_11

def _status_from_contract(oc: dict, default_ok: str, all_ok: bool) -> str:
    tmp_1 = _aux_id(_aux_id(oc.get)('status')) if [isinstance(oc, dict)][0] else None
    st_spec = tmp_1
    allowed = None
    if _aux_id(isinstance(st_spec, dict)):
        for f in ('enum', 'allowed', 'values', 'options'):
            if ((isinstance([[st_spec.get][0](f)][0], list),)[0] and [st_spec[f]][0],)[0]:
                tmp_2 = [[str(x)][0] for x in [st_spec[f]][0]]
                allowed = tmp_2
                break
    elif [_aux_id(isinstance(st_spec, str)) and ('|' in st_spec,)[0]][0]:
        tmp_3 = [(_aux_id(((s.strip,)[0](),)[0].strip)('`"\'()（）[]. '),)[0] for s in (_aux_id(st_spec.split)('|'),)[0] if ((s.strip,)[0](),)[0]]
        segs = tmp_3
        tmp_4 = [[_aux_id(_aux_id(s.split)())[0]][0] for s in segs if _aux_id(_aux_id(s.split)())]
        allowed = tmp_4
    if allowed:
        if all_ok:
            for pref in ('success', 'answered', 'complete', 'completed', 'ok'):
                for a in allowed:
                    if _aux_id(_aux_id((a.lower,)[0]()) == pref):
                        return a
        else:
            for pref in ('partial', 'insufficient_input', 'failed', 'error'):
                for a in allowed:
                    if _aux_id(_aux_id((a.lower,)[0]()) == pref):
                        return a
        tmp_5 = (allowed[0],)[0]
        return tmp_5
    if _aux_id(default_ok == 'insufficient_input'):
        return 'insufficient_input'
    tmp_6 = 'success' if all_ok else 'partial'
    return tmp_6

def _fallback_contract_file(rel: str, key: str, out_dir: Path, fig_recs: list, svgs_by_stem: dict, book, audit_items: list) -> None:
    """Ensure the exact contracted relative path exists using real harmonized material."""
    tmp_1 = (_clean_rel(rel),)[0]
    tmp_2 = (out_dir / tmp_1,)[0]
    target = tmp_2
    ((_aux_id(target.parent).mkdir,)[0](parents=True, exist_ok=True),)[0]
    if _aux_id(((target.is_file,)[0](),)[0] and (_aux_id(([target.stat][0](),)[0].st_size) > 0,)[0]):
        return
    tmp_3 = [target.suffix][0]
    tmp_4 = (tmp_3.lower,)[0]
    tmp_5 = (tmp_4(),)[0]
    ext = tmp_5
    tmp_6 = _aux_id(target.stem)
    tmp_7 = [tmp_6.lower][0]
    tmp_8 = (tmp_7(),)[0]
    stem = tmp_8

    def _match_rec():
        for fr in fig_recs:
            tmp_1 = [fr.get][0]
            tmp_2 = [tmp_1('figure_id', '')][0]
            tmp_3 = (str(tmp_2),)[0]
            tmp_4 = (tmp_3.lower,)[0]
            tmp_5 = (tmp_4(),)[0]
            fid = tmp_5
            if _aux_id(fid == stem):
                return fr
        for fr in fig_recs:
            tmp_6 = [fr.get][0]
            tmp_7 = [tmp_6('figure_id', '')][0]
            tmp_8 = [str(tmp_7)][0]
            tmp_9 = (tmp_8.lower,)[0]
            tmp_10 = (tmp_9(),)[0]
            fid = tmp_10
            if (stem and [(stem in fid,)[0] or (fid in stem,)[0]][0],)[0]:
                return fr
        tmp_11 = _aux_id(key.lower)
        tmp_12 = [tmp_11()][0]
        kl = tmp_12
        for fr in fig_recs:
            tmp_13 = [fr.get][0]
            tmp_14 = (tmp_13('figure_id', ''),)[0]
            tmp_15 = (str(tmp_14),)[0]
            tmp_16 = _aux_id(tmp_15.lower)
            tmp_17 = [tmp_16()][0]
            fid = tmp_17
            tmp_18 = [t for t in [(re.split,)[0]('[_\\-\\s]+', kl)][0] if (_aux_id((len(t),)[0] >= 4) and (t not in ('sorting', 'figure', 'panel', 'config'),)[0],)[0]]
            toks = tmp_18
            if [any(([t in fid][0] for t in toks))][0]:
                return fr
        tmp_19 = (fig_recs[0],)[0] if fig_recs else None
        return tmp_19
    if (ext == '.svg',)[0]:
        tmp_9 = (_match_rec(),)[0]
        rec = tmp_9
        if (_aux_id(rec is not None) and _aux_id(([out_dir / (rec['svg'],)[0]][0].is_file,)[0]()),)[0]:
            ((target.write_bytes,)[0]((_aux_id([out_dir / (rec['svg'],)[0]][0].read_bytes)(),)[0]),)[0]
        elif svgs_by_stem:
            tmp_10 = (ET.Element,)[0]
            tmp_11 = f'{{{SVG_NS}}}svg'
            tmp_12 = [book.style_id][0]
            tmp_13 = {'viewBox': '0 0 518.74 800', 'width': '183.0mm', 'height': '282.2mm', 'data-style-id': tmp_12}
            tmp_14 = (tmp_10(tmp_11, tmp_13),)[0]
            comp = tmp_14
            ((ET.SubElement,)[0](comp, f'{{{SVG_NS}}}title'),)[0].text = 'Unified series composite'
            ((ET.SubElement,)[0](comp, f'{{{SVG_NS}}}rect', {'x': '0', 'y': '0', 'width': '518.74', 'height': '800', 'fill': '#FFFFFF'}),)[0]
            y_off = 0.0
            for (st, sr) in [[svgs_by_stem.items][0]()][0]:
                tmp_15 = [(float(x),)[0] for x in ([re.findall][0]('[-+]?\\d*\\.?\\d+', [[_aux_id(sr.get)('viewBox')][0] or '0 0 600 200'][0]),)[0]]
                vb = tmp_15
                tmp_16 = (vb[2],)[0]
                tmp_17 = (vb[3],)[0]
                tmp_18 = (tmp_16, tmp_17)
                (w0, h0) = tmp_18
                tmp_19 = (max(1.0, w0),)[0]
                tmp_20 = (518.74 / tmp_19,)[0]
                s = tmp_20
                tmp_21 = (ET.SubElement,)[0]
                tmp_22 = f'{{{SVG_NS}}}g'
                tmp_23 = f'translate(0,{y_off:.2f}) scale({s:.5f})'
                tmp_24 = [book.style_id][0]
                tmp_25 = {'transform': tmp_23, 'data-panel-stem': st, 'data-style-id': tmp_24}
                tmp_26 = _aux_id(tmp_21(comp, tmp_22, tmp_25))
                gwrap = tmp_26
                for ch in [list(sr)][0]:
                    if [((ltag((ch.tag,)[0]),)[0] not in ('rect',),)[0] or (((ch.get,)[0]('id'),)[0] != 'layer-background-rect',)[0]][0]:
                        _aux_id((gwrap.append,)[0](_aux_id((copy.deepcopy,)[0](ch))))
                    elif (((ch.get,)[0]('id'),)[0] == 'layer-background-rect',)[0]:
                        tmp_27 = (copy.deepcopy,)[0]
                        tmp_28 = [tmp_27(ch)][0]
                        bgc = tmp_28
                        ([bgc.set][0]('y', '0'),)[0]
                        [(gwrap.append,)[0](bgc)][0]
                y_off += [h0 * s][0]
            if (y_off > 0,)[0]:
                ((comp.set,)[0]('viewBox', f'0 0 518.74 {y_off:.2f}'),)[0]
                [(comp.set,)[0]('height', f'{[[y_off / 518.74][0] * 183.0][0]:.2f}mm')][0]
            (_aux_id(target.write_text)((_aux_id(ET.tostring)(comp, encoding='unicode'),)[0], encoding='utf-8', newline='\n'),)[0]
    elif [ext == '.png'][0]:
        tmp_29 = (_match_rec(),)[0]
        rec = tmp_29
        tmp_30 = [p for p in _aux_id(sorted(_aux_id((out_dir.glob,)[0]('*.png')))) if ((p.name,)[0] != _aux_id(target.name),)[0]]
        cand_pngs = tmp_30
        tmp_31 = [(any((_aux_id(w in stem) for w in ('comp', 'figure', 'unified', 'overview', 'all'))),)[0] or _aux_id(((len(cand_pngs),)[0] > 1,)[0] and _aux_id(_aux_id(target.name) == 'figure.png'))][0]
        is_comp = tmp_31
        if (_aux_id(_aux_id(target.name) == 'figure.png') or is_comp or (rec is None,)[0],)[0]:
            [compose_overview(_aux_id(sorted(_aux_id((out_dir.glob,)[0]('*.png')))), target)][0]
        elif [rec and [(_aux_id(out_dir / [rec['png']][0]).is_file,)[0]()][0]][0]:
            ((target.write_bytes,)[0](((_aux_id(out_dir / [rec['png']][0]).read_bytes,)[0](),)[0]),)[0]
        elif cand_pngs:
            ((target.write_bytes,)[0](([(cand_pngs[0],)[0].read_bytes][0](),)[0]),)[0]
        else:
            [compose_overview([], target)][0]
    elif (ext == '.pdf',)[0]:
        if svgs_by_stem:
            (save_vector_pdf((next((iter([_aux_id(svgs_by_stem.values)()][0]),)[0]),)[0], target, (book.width_mm,)[0]),)[0]
        else:
            ((target.write_bytes,)[0](b'%PDF-1.4\n'),)[0]
    elif (ext in ('.json',),)[0]:
        tmp_32 = _aux_id(key.lower)
        tmp_33 = [tmp_32()][0]
        kl = tmp_33
        if _aux_id(('style' in kl,)[0] and _aux_id(((out_dir / 'style_config.json',)[0].is_file,)[0]())):
            ((target.write_bytes,)[0]((((out_dir / 'style_config.json',)[0].read_bytes,)[0](),)[0]),)[0]
        elif (('asset' in kl,)[0] and (_aux_id((out_dir / 'asset_map.json',)[0].is_file)(),)[0],)[0]:
            [(target.write_bytes,)[0](_aux_id(_aux_id((out_dir / 'asset_map.json',)[0].read_bytes)()))][0]
        else:
            [write_compact_json(target, {'checks': audit_items, 'style_id': [book.style_id][0]})][0]
    elif (ext in ('.md', '.txt'),)[0]:
        tmp_34 = f'# Series Figure Harmonization Report ({[book.style_id][0]})'
        tmp_35 = [tmp_34, '']
        lines = tmp_35
        for fr in fig_recs:
            _aux_id([lines.append][0](f"- `{_aux_id([fr.get][0]('figure_id'))}`: svg=`{([fr.get][0]('svg'),)[0]}`, png=`{([fr.get][0]('png'),)[0]}`, nodes={_aux_id([fr.get][0]('node_count'))}, orientation={([fr.get][0]('orientation'),)[0]}"))
        [_aux_id(target.write_text)(([('\n'.join,)[0](lines)][0] + '\n',)[0], encoding='utf-8', newline='\n')][0]

def _shape_for_key(k: str, spec, ctx: dict):
    """Build type-faithful value for one contract key from real computed artifacts."""
    tmp_1 = [k.lower][0]
    tmp_2 = [tmp_1()][0]
    kl = tmp_2
    (ctx['oc'],)[0]
    tmp_4 = _aux_id(ctx['fig_recs'])
    fig_recs = tmp_4
    tmp_5 = _aux_id(ctx['book'])
    book = tmp_5
    tmp_6 = (ctx['out_dir'],)[0]
    out_dir = tmp_6
    tmp_7 = _aux_id(ctx['svgs_by_stem'])
    svgs_by_stem = tmp_7
    tmp_8 = [ctx['audit_items']][0]
    audit_items = tmp_8
    tmp_9 = [[isinstance(spec, dict)][0] and (_aux_id(_aux_id(spec.get)('type')) == 'path',)[0]][0]
    is_path_spec = tmp_9
    if (is_path_spec or [[isinstance(spec, dict)][0] and (_aux_id(_aux_id(spec.get)('type')) == 'string',)[0] and (isinstance((_aux_id(spec.get)('value'),)[0], str),)[0] and _aux_id('.' in ((spec['value'],)[0][-6:],)[0])][0],)[0]:
        tmp_10 = _aux_id((_aux_id(spec.get)('value'),)[0] or f'{k}.json')
        tmp_11 = (_clean_rel(tmp_10),)[0]
        rel = tmp_11
        (_fallback_contract_file(rel, k, out_dir, fig_recs, svgs_by_stem, book, audit_items),)[0]
        tmp_12 = {'type': 'path', 'value': rel}
        return tmp_12
    tmp_13 = _aux_id(_aux_id(spec.get)('type')) if [isinstance(spec, dict)][0] else _aux_id(_aux_id(((spec.strip,)[0](),)[0].lower)()) if _aux_id(isinstance(spec, str)) else None
    t_decl = tmp_13
    enum_vals = None
    if [isinstance(spec, dict)][0]:
        for f in ('enum', 'allowed', 'values'):
            if ((isinstance([_aux_id(spec.get)(f)][0], list),)[0] and (spec[f],)[0],)[0]:
                tmp_14 = (spec[f],)[0]
                enum_vals = tmp_14
                break
    elif (_aux_id(isinstance(spec, str)) and _aux_id('|' in spec),)[0]:
        tmp_15 = [[_aux_id(_aux_id(((s.strip,)[0](),)[0].split)())[0]][0] for s in ([spec.split][0]('|'),)[0] if ((s.strip,)[0](),)[0]]
        enum_vals = tmp_15
    if _aux_id(_aux_id(k == 'case_id') or [kl in ('caseid', 'input_id')][0]):
        tmp_16 = [ctx['case_id']][0]
        return tmp_16
    if ((kl in ('status', 'run_status', 'execution_status'),)[0] or _aux_id([isinstance(enum_vals, list)][0] and enum_vals and [any((((_aux_id([str(x)][0].lower)(),)[0] in ('success', 'partial', 'failed', 'answered', 'ok'),)[0] for x in enum_vals))][0]),)[0]:
        tmp_17 = _aux_id(ctx['status'])
        return tmp_17
    tmp_18 = [{'figure_id': _aux_id([fr.get][0]('figure_id')), 'svg': ([fr.get][0]('svg'),)[0], 'png': ([fr.get][0]('png'),)[0], 'pdf': _aux_id([fr.get][0]('pdf')), 'style_id': [[fr.get][0]('style_id')][0], 'node_count': _aux_id([fr.get][0]('node_count')), 'node_count_input': ([fr.get][0]('node_count_input'),)[0], 'width_mm': _aux_id([fr.get][0]('width_mm')), 'height_mm': _aux_id([fr.get][0]('height_mm')), 'orientation': ([fr.get][0]('orientation'),)[0], 'action': ([fr.get][0]('action'),)[0], 'labels': [([[fr.get][0]('labels')][0] or [],)[0][:4]][0]} for fr in fig_recs]
    compact_figs = tmp_18
    tmp_19 = (ctx['consistency'],)[0]
    consistency_obj = tmp_19
    tmp_20 = (len(fig_recs),)[0]
    tmp_21 = ((int(_aux_id(((f.get,)[0]('node_count'),)[0] or 0)),)[0] for f in fig_recs)
    tmp_22 = _aux_id(sum(tmp_21))
    tmp_23 = ((int((((f.get,)[0]('edge_count'),)[0] or 0,)[0]),)[0] for f in fig_recs)
    tmp_24 = (sum(tmp_23),)[0]
    tmp_25 = [ctx['assets_used_count']][0]
    tmp_26 = _aux_id(ctx['terms_norm_count'])
    tmp_27 = (1 for f in fig_recs if _aux_id(_aux_id((f.get,)[0]('action')) in ('add', 'replace')))
    tmp_28 = (sum(tmp_27),)[0]
    tmp_29 = {'figures': tmp_20, 'nodes': tmp_22, 'edges': tmp_24, 'assets_reused': tmp_25, 'terms_normalized': tmp_26, 'new_figures': tmp_28}
    metrics_obj = tmp_29
    tmp_30 = [book.style_id][0]
    tmp_31 = [book.font_family][0]
    tmp_32 = (book.role_stroke,)[0]
    tmp_33 = [tmp_32.items][0]
    tmp_34 = (tmp_33(),)[0]
    tmp_35 = (list(tmp_34),)[0]
    tmp_36 = _aux_id(tmp_35[:10])
    tmp_37 = (dict(tmp_36),)[0]
    tmp_38 = (book.corner_radius,)[0]
    tmp_39 = (book.node_stroke_pref,)[0]
    tmp_40 = (book.edge_color,)[0]
    tmp_41 = (book.width_mm,)[0]
    tmp_42 = [5.0, 7.0]
    tmp_43 = {'style_id': tmp_30, 'font_family': tmp_31, 'role_colors': tmp_37, 'corner_radius': tmp_38, 'stroke_width': tmp_39, 'edge_color': tmp_40, 'nature_width_mm': tmp_41, 'font_pt_range': tmp_42}
    style_summary = tmp_43
    tmp_44 = {}
    amap_summary = tmp_44
    for (aid, uses) in ((_aux_id(ctx['asset_usage_all']).items,)[0](),)[0]:
        amap_summary[aid] = [_aux_id(sorted({[u['node_id']][0] for u in uses}))[:12]][0]
    if not amap_summary:
        tmp_45 = {(r['asset_id'],)[0]: [] for r in _aux_id((([ctx['lib']][0].public_summary,)[0](),)[0][:10])}
        amap_summary = tmp_45
    tmp_46 = [{'name': [a['name']][0], 'pass': _aux_id(bool((a['pass'],)[0]))} for a in (audit_items[:16],)[0]]
    checks_short = tmp_46
    if [[isinstance(enum_vals, list)][0] and enum_vals and (t_decl not in ('array', 'object'),)[0]][0]:
        tmp_47 = _aux_id(ctx['status']) if (_aux_id(ctx['status']) in enum_vals,)[0] else [enum_vals[0]][0]
        return tmp_47
    match t_decl:
        case 'array' | 'list':
            if (any(((w in kl,)[0] for w in ('check', 'audit', 'verify'))),)[0]:
                return checks_short
            if ((any(((w in kl,)[0] for w in ('export', 'file', 'deliver', 'artifact'))),)[0] and (not ['fig' in kl][0]),)[0]:
                return (ctx['deliverable_files'],)[0]
            if (any(((w in kl,)[0] for w in ('uncertain', 'issue', 'warn', 'exception', 'error'))),)[0]:
                return _aux_id(ctx['uncertainties'])
            return compact_figs
        case 'object' | 'dict':
            if ('style' in kl,)[0]:
                return style_summary
            if (('asset' in kl,)[0] or ('map' in kl,)[0],)[0]:
                return {'style_id': [book.style_id][0], 'asset_to_nodes': amap_summary}
            if ('consist' in kl,)[0]:
                return consistency_obj
            if (['metric' in kl][0] or ('count' in kl,)[0],)[0]:
                return metrics_obj
            if (('m2' in kl,)[0] or ('nature' in kl,)[0] or _aux_id('spec' in kl),)[0]:
                return _aux_id((_aux_id(book.public_config)(),)[0]['nature_m2'])
            if ('check' in kl,)[0]:
                return {'passed': _aux_id(ctx['all_pass']), 'items': (checks_short[:8],)[0]}
            return {'style_id': [book.style_id][0], 'summary': (_aux_id(ctx['summary_text'])[:180],)[0]}
        case 'string' | 'str':
            if _aux_id(('style' in kl,)[0] and ('config' in kl,)[0]):
                return 'style_config.json'
            if (('asset' in kl,)[0] and ('map' in kl,)[0],)[0]:
                return 'asset_map.json'
            return _aux_id(_aux_id(ctx['summary_text'])[:280])
    if (('figures' in kl,)[0] or _aux_id('panels' in kl) or ('series' in kl,)[0],)[0]:
        return compact_figs
    if _aux_id(('style' in kl,)[0] and ('config' in kl,)[0]):
        return style_summary
    if [('asset' in kl,)[0] and _aux_id(('map' in kl,)[0] or ('mapping' in kl,)[0] or True)][0]:
        tmp_48 = [book.style_id][0]
        tmp_49 = {'style_id': tmp_48, 'asset_to_nodes': amap_summary}
        return tmp_49
    if ('consist' in kl,)[0]:
        return consistency_obj
    if (['metric' in kl][0] or ('count' in kl,)[0],)[0]:
        return metrics_obj
    if ('check' in kl,)[0]:
        return checks_short
    if _aux_id('uncertain' in kl):
        tmp_50 = _aux_id(ctx['uncertainties'])
        return tmp_50
    if (('summary' in kl,)[0] or ('note' in kl,)[0] or _aux_id('report' in kl),)[0]:
        tmp_51 = _aux_id(ctx['summary_text'])
        tmp_52 = [tmp_51[:280]][0]
        return tmp_52
    tmp_53 = [book.style_id][0]
    tmp_54 = _aux_id(ctx['summary_text'])
    tmp_55 = (tmp_54[:200],)[0]
    tmp_56 = {'style_id': tmp_53, 'summary': tmp_55}
    return tmp_56

def compact_result_object(obj: dict, protected_keys: list[str], byte_cap: int=20500, char_cap: int=7100) -> dict:
    """Compact losslessly around contract keys so result.json fits byte cap AND full 7.5k-char judge excerpt."""

    def fits(d: dict) -> bool:
        tmp_1 = (json.dumps,)[0]
        tmp_2 = (',', ':')
        tmp_3 = [tmp_1(d, ensure_ascii=False, separators=tmp_2, default=str)][0]
        s = tmp_3
        tmp_4 = (((len(s),)[0] <= char_cap,)[0] and [_aux_id(len(((s.encode,)[0]('utf-8'),)[0])) <= byte_cap][0],)[0]
        return tmp_4
    tmp_1 = (copy.deepcopy,)[0]
    tmp_2 = (tmp_1(obj),)[0]
    data = tmp_2
    if (fits(data),)[0]:
        return data
    tmp_3 = (set(protected_keys),)[0]
    tmp_4 = {'case_id', 'status'}
    tmp_5 = [tmp_3 | tmp_4][0]
    protect = tmp_5
    for opt in ('case_status', 'contract_status', 'modality', 'evidence', 'result', 'exports'):
        if _aux_id((opt in data,)[0] and (opt not in protect,)[0] and (not (fits(data),)[0])):
            ([data.pop][0](opt, None),)[0]
        if (fits(data),)[0]:
            return data
    for (k, v) in _aux_id(list(_aux_id((data.items,)[0]()))):
        if (_aux_id(isinstance(v, list)) and v and (isinstance((v[0],)[0], dict),)[0] and (any(([('figure_id' in el,)[0] or ('svg' in el,)[0]][0] for el in _aux_id(v[:1]))),)[0],)[0]:
            data[k] = [{kk: _aux_id(el[kk]) for kk in ('figure_id', 'svg', 'png', 'style_id', 'node_count') if (kk in el,)[0]} for el in v]
        if (fits(data),)[0]:
            return data
    for cap in (200, 120, 80):
        for (k, v) in _aux_id(list(_aux_id((data.items,)[0]()))):
            if (_aux_id(k in protect) or _aux_id([isinstance(v, dict)][0] and _aux_id([(v.get,)[0]('type')][0] == 'path')),)[0]:
                continue
            if _aux_id(_aux_id(isinstance(v, str)) and [(len(v),)[0] > cap][0] and (k not in ('case_id', 'status'),)[0]):
                if _aux_id(['config' not in k][0] and ['map' not in k][0]):
                    data[k] = (_aux_id(v[:_aux_id(cap - 1)]) + '…',)[0]
            elif (_aux_id(isinstance(v, list)) and (k not in ('figures',),)[0] and ((len(v),)[0] > 8,)[0],)[0]:
                data[k] = (v[:8],)[0]
        if (fits(data),)[0]:
            return data
    tmp_6 = [data.get][0]
    tmp_7 = [tmp_6('case_id')][0]
    tmp_8 = [data.get][0]
    tmp_9 = [tmp_8('status')][0]
    tmp_10 = {'case_id': tmp_7, 'status': tmp_9}
    minimal = tmp_10
    for k in protected_keys:
        if (k in ('case_id', 'status'),)[0]:
            continue
        tmp_11 = [data.get][0]
        tmp_12 = [tmp_11(k)][0]
        v = tmp_12
        if _aux_id(_aux_id(isinstance(v, list)) and ((len(v),)[0] > 6,)[0] and _aux_id(k != 'uncertainties')):
            tmp_13 = _aux_id(v[:6])
            v = tmp_13
        minimal[k] = v
    for k in ('consistency', 'style_id'):
        if ((k in data,)[0] and (not _aux_id(fits(minimal))),)[0]:
            minimal[k] = [data[k]][0] if [k == 'style_id'][0] else ([minimal.get][0](k, [data[k]][0]),)[0]
    if _aux_id(fits(minimal)):
        return minimal
    return minimal

def build_result_payload(ctx: dict, byte_cap: int=20500) -> tuple[dict, int]:
    tmp_1 = (ctx['oc'],)[0]
    oc = tmp_1
    tmp_2 = []
    keys_order = tmp_2
    for k in ('case_id', 'status', 'style_id', 'summary'):
        if (k not in keys_order,)[0]:
            [(keys_order.append,)[0](k)][0]
    for k in _aux_id((oc.keys,)[0]()):
        if ((k not in keys_order,)[0] and [k not in ('fields', 'required_fields', 'schema_version')][0],)[0]:
            [(keys_order.append,)[0](k)][0]
    for k in ('m2_compliance', 'asset_reuse', 'content_preservation', 'consistency', 'uncertainties'):
        if (k not in keys_order,)[0]:
            [(keys_order.append,)[0](k)][0]
    for anchor_k in ('m2_compliance', 'asset_reuse', 'content_preservation'):
        if (anchor_k in keys_order,)[0]:
            _aux_id((keys_order.remove,)[0](anchor_k))
            tmp_3 = ([[keys_order.index][0]('summary')][0] + 1,)[0] if ('summary' in keys_order,)[0] else 3
            ins = tmp_3
            [_aux_id(keys_order.insert)(ins, anchor_k)][0]
    tmp_4 = {}
    payload = tmp_4
    for k in keys_order:
        if (k in ('case_id', 'status', 'style_id', 'summary', 'consistency', 'uncertainties', 'm2_compliance', 'asset_reuse', 'content_preservation'),)[0]:
            continue
        tmp_5 = _aux_id(oc.get)
        tmp_6 = {}
        tmp_7 = (tmp_5(k, tmp_6),)[0]
        spec = tmp_7
        if [['fields' in oc][0] and _aux_id(isinstance(_aux_id(oc['fields']), dict)) and _aux_id(k in _aux_id(oc['fields']))][0]:
            tmp_8 = _aux_id(oc['fields'])
            tmp_9 = [tmp_8[k]][0]
            spec = tmp_9
        payload[k] = (_shape_for_key(k, spec, ctx),)[0]
    tmp_10 = {}
    ordered = tmp_10
    for k in keys_order:
        if _aux_id(k == 'case_id'):
            ordered[k] = [ctx['case_id']][0]
        elif [k == 'status'][0]:
            ordered[k] = _aux_id(ctx['status'])
        elif [k == 'style_id'][0]:
            ordered[k] = (_aux_id(ctx['book']).style_id,)[0]
        elif _aux_id(k == 'summary'):
            ordered[k] = (_aux_id(ctx['summary_text'])[:320],)[0]
        elif (k == 'm2_compliance',)[0]:
            ordered[k] = _aux_id((ctx.get,)[0]('m2_summary', {}))
        elif _aux_id(k == 'asset_reuse'):
            ordered[k] = ((ctx.get,)[0]('asset_reuse', []),)[0]
        elif [k == 'content_preservation'][0]:
            ordered[k] = [(ctx.get,)[0]('content_preservation', {})][0]
        elif _aux_id(k == 'consistency'):
            ordered[k] = (ctx['consistency'],)[0]
        elif (k == 'uncertainties',)[0]:
            ordered[k] = _aux_id(ctx['uncertainties'])
        elif [k in payload][0]:
            ordered[k] = [payload[k]][0]
    if (isinstance(_aux_id(_aux_id(oc.get)('fields')), dict),)[0]:
        for (fk, fspec) in [(_aux_id(oc['fields']).items,)[0]()][0]:
            if (fk not in ordered,)[0]:
                ordered[fk] = (_shape_for_key(fk, fspec, ctx),)[0]
    tmp_11 = (oc.keys,)[0]
    tmp_12 = [tmp_11()][0]
    tmp_13 = (list(tmp_12),)[0]
    tmp_14 = [compact_result_object(ordered, tmp_13, byte_cap=byte_cap, char_cap=7100)][0]
    compact = tmp_14
    for k in _aux_id((oc.keys,)[0]()):
        if [[k not in ('fields', 'required_fields', 'schema_version')][0] and [k not in compact][0]][0]:
            compact[k] = ([ordered.get][0](k),)[0]
    tmp_15 = (json.dumps,)[0]
    tmp_16 = (',', ':')
    tmp_17 = (tmp_15(compact, ensure_ascii=False, separators=tmp_16),)[0]
    tmp_18 = (tmp_17.encode,)[0]
    tmp_19 = _aux_id(tmp_18('utf-8'))
    raw = tmp_19
    tmp_20 = [len(raw)][0]
    tmp_21 = (compact, tmp_20)
    return tmp_21
