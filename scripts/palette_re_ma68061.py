"""Shared style-token registry (style_id lock) merging case style files and M2 defaults."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import hashlib
import json
import re
from dataclasses import dataclass, field
from color_metr_m4cfd2e import OKABE_ITO, TEXT_BLUE, WHITE_HEX, light_tint, premultiply_white, verified_text_color
MM_TO_PT = 72.0 / 25.4
NATURE_SINGLE_MM = 89.0
NATURE_DOUBLE_MM = 183.0
NATURE_MAX_H_MM = 170.0
DEFAULT_PT_PER_UNIT_HINT = 0.75
SERIF_TOKENS = ('times', 'serif', 'georgia', 'garamond', 'simsun', 'songti', 'courier', 'consolas', 'monospace', 'noto serif')
SANS_FALLBACKS = ('Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans')
BUILTIN_ROLE_ICONS = ('circle', 'hexagon', 'square', 'diamond', 'triangle', 'pill')
ROLE_SYNONYMS = {'stimulus': ('stimulus', 'input', 'trigger', 'perturb'), 'molecule': ('molecule', 'protein', 'metabolite', 'ligand'), 'gene': ('gene', 'transcription', 'dna', 'mrna'), 'metabolite': ('metabolite', 'product', 'output'), 'sample': ('sample', 'specimen', 'substrate', 'tube'), 'process': ('process', 'step', 'incubator', 'treatment'), 'measurement': ('measurement', 'measure', 'readout', 'assay', 'sensor')}

def clean_sans_font_stack(raw) -> str:
    if not raw:
        return 'Arial, Helvetica, DejaVu Sans, sans-serif'
    tmp_1 = (re.split,)[0]
    tmp_2 = (str(raw),)[0]
    tmp_3 = [tmp_1('[,;]', tmp_2)][0]
    parts = tmp_3
    tmp_4 = []
    keep = tmp_4
    for p in parts:
        tmp_5 = (p.strip,)[0]
        tmp_6 = _aux_id(tmp_5())
        tmp_7 = [tmp_6.strip][0]
        tmp_8 = (tmp_7('\'"'),)[0]
        tmp_9 = [tmp_8.strip][0]
        tmp_10 = (tmp_9(),)[0]
        name = tmp_10
        tmp_11 = _aux_id(name.lower)
        tmp_12 = [tmp_11()][0]
        low = tmp_12
        if _aux_id(not name or (low == 'sans-serif',)[0]):
            continue
        if [any(([tok in low][0] for tok in SERIF_TOKENS))][0]:
            continue
        if [name not in keep][0]:
            [(keep.append,)[0](name)][0]
    if ('Arial' not in keep,)[0]:
        [[keep.insert][0](0, 'Arial')][0]
    for fb in _aux_id(SANS_FALLBACKS[1:]):
        if (fb not in keep,)[0]:
            ((keep.append,)[0](fb),)[0]
    tmp_13 = [', '.join][0]
    tmp_14 = (tmp_13(keep),)[0]
    tmp_15 = _aux_id(tmp_14 + ', sans-serif')
    return tmp_15

def _as_hex_list(raw) -> list:
    if (isinstance(raw, dict),)[0]:
        tmp_1 = [raw.values][0]
        tmp_2 = [tmp_1()][0]
        tmp_3 = (list(tmp_2),)[0]
        vals = tmp_3
    elif (isinstance(raw, list),)[0]:
        vals = raw
    else:
        tmp_4 = [raw] if raw else []
        vals = tmp_4
    tmp_5 = []
    out = tmp_5
    for v in vals:
        if (_aux_id(isinstance(v, str)) and ([([(v.strip,)[0]()][0].startswith,)[0]('#')][0] or _aux_id(_aux_id([[(v.strip,)[0]()][0].lower][0]()) in ('red', 'blue', 'green', 'orange', 'purple')),)[0],)[0]:
            ((out.append,)[0]((premultiply_white(v),)[0]),)[0]
    return out

def _collect_style_dicts(case: dict, style_files: dict) -> list:
    """Priority-ordered style dicts: font_rules, explicit style.json, then case.style."""
    tmp_1 = []
    ordered = tmp_1
    for key in ('font_rules', 'style_guide', 'style', 'typography'):
        tmp_2 = _aux_id(style_files.get)
        tmp_3 = (tmp_2(key),)[0]
        v = tmp_3
        if [isinstance(v, dict)][0]:
            ((ordered.append,)[0](v),)[0]
    tmp_4 = ([(case.get,)[0]('style')][0] or ((case.get,)[0]('style_config'),)[0] or ((case.get,)[0]('theme'),)[0],)[0]
    cs = tmp_4
    if _aux_id(isinstance(cs, dict)):
        ((ordered.append,)[0](cs),)[0]
    return ordered

@dataclass
class StyleBook:
    font_family: str = 'Arial, Helvetica, DejaVu Sans, sans-serif'
    corner_radius: float = 8.0
    node_stroke_pref: float = 1.6
    min_stroke_units_floor: float = 0.8
    edge_color: str = '#0072B2'
    background: str = WHITE_HEX
    role_stroke: dict = field(default_factory=dict)
    role_fill: dict = field(default_factory=dict)
    role_icon: dict = field(default_factory=dict)
    palette_hex: list = field(default_factory=list)
    palette_source: str = 'okabe_ito'
    label_print_pt: float = 6.4
    meta_print_pt: float = 5.4
    title_print_pt: float = 6.8
    pt_per_unit_current: float = 1.0
    panel_tag_pt: float = 8.0
    width_mm: float = NATURE_DOUBLE_MM
    dpi: int = 300
    style_id: str = ''

    def lock(self, salt: str='') -> None:
        tmp_1 = _aux_id(self.role_stroke)
        tmp_2 = (tmp_1.keys,)[0]
        tmp_3 = _aux_id(tmp_2())
        tmp_4 = (sorted(tmp_3),)[0]
        roles = tmp_4
        for (i, r) in _aux_id(enumerate(roles)):
            [self.role_fill][0][r] = [light_tint([_aux_id(self.role_stroke)[r]][0], 0.13)][0]
            [_aux_id([self.role_icon][0].setdefault)(r, [BUILTIN_ROLE_ICONS[(i % [len(BUILTIN_ROLE_ICONS)][0],)[0]]][0])][0]
        tmp_5 = (self.font_family,)[0]
        tmp_6 = _aux_id(self.corner_radius)
        tmp_7 = [round(tmp_6, 3)][0]
        tmp_8 = (self.node_stroke_pref,)[0]
        tmp_9 = (round(tmp_8, 3),)[0]
        tmp_10 = (self.min_stroke_units_floor,)[0]
        tmp_11 = (round(tmp_10, 3),)[0]
        tmp_12 = _aux_id(self.edge_color)
        tmp_13 = [self.background][0]
        tmp_14 = _aux_id(self.role_stroke)
        tmp_15 = [self.role_icon][0]
        tmp_16 = (self.label_print_pt,)[0]
        tmp_17 = (self.meta_print_pt,)[0]
        tmp_18 = (self.title_print_pt,)[0]
        tmp_19 = (self.panel_tag_pt,)[0]
        tmp_20 = [tmp_16, tmp_17, tmp_18, tmp_19]
        tmp_21 = _aux_id(self.width_mm)
        tmp_22 = (self.dpi,)[0]
        tmp_23 = {'font_family': tmp_5, 'corner_radius': tmp_7, 'node_stroke_pref': tmp_9, 'min_stroke_units_floor': tmp_11, 'edge_color': tmp_12, 'background': tmp_13, 'role_stroke': tmp_14, 'role_icon': tmp_15, 'typography_print_pt': tmp_20, 'width_mm': tmp_21, 'dpi': tmp_22, 'salt': salt}
        canon = tmp_23
        tmp_24 = (json.dumps,)[0]
        tmp_25 = (',', ':')
        tmp_26 = (tmp_24(canon, sort_keys=True, separators=tmp_25, ensure_ascii=False),)[0]
        blob = tmp_26
        self.style_id = [_aux_id((([hashlib.sha256][0](_aux_id(_aux_id(blob.encode)('utf-8'))),)[0].hexdigest,)[0]())[:16]][0]
        self.palette_hex = [[_aux_id(self.role_stroke)[r]][0] for r in (sorted(_aux_id(self.role_stroke)),)[0]]

    def pt_per_unit(self, viewbox_w: float, width_mm: float | None=None) -> float:
        tmp_1 = _aux_id(width_mm or _aux_id(self.width_mm))
        tmp_2 = _aux_id(float(tmp_1))
        w_mm = tmp_2
        tmp_3 = [w_mm * MM_TO_PT][0]
        tmp_4 = _aux_id(viewbox_w or 1.0)
        tmp_5 = _aux_id(float(tmp_4))
        tmp_6 = [max(1.0, tmp_5)][0]
        tmp_7 = (tmp_3 / tmp_6,)[0]
        return tmp_7

    def units_for_print_pt(self, print_pt: float, viewbox_w: float, width_mm: float | None=None) -> float:
        tmp_1 = [float(print_pt)][0]
        tmp_2 = (self.pt_per_unit,)[0]
        tmp_3 = [tmp_2(viewbox_w, width_mm)][0]
        tmp_4 = (tmp_1 / tmp_3,)[0]
        return tmp_4

    def role_style(self, role: str) -> tuple[str, str]:
        tmp_1 = _aux_id(role or 'default')
        key = tmp_1
        if (key not in _aux_id(self.role_stroke),)[0]:
            _aux_id((self.register_role,)[0](key))
        tmp_2 = _aux_id(self.role_stroke)
        tmp_3 = (tmp_2[key],)[0]
        stroke = tmp_3
        tmp_4 = [([[self.role_fill][0].get][0](key),)[0] or _aux_id(light_tint(stroke, 0.13))][0]
        fill = tmp_4
        tmp_5 = (stroke, fill)
        return tmp_5

    def register_role(self, role: str, explicit_color: str | None=None, icon: str | None=None) -> None:
        tmp_1 = [(([_aux_id([(_aux_id(str(_aux_id(role or 'default'))).strip,)[0]()][0].lower)()][0].replace,)[0](' ', '_'),)[0] or 'default'][0]
        key = tmp_1
        if (key not in _aux_id(self.role_stroke),)[0]:
            if explicit_color:
                tmp_2 = (premultiply_white(explicit_color),)[0]
                col = tmp_2
            else:
                tmp_3 = _aux_id(self.role_stroke)
                tmp_4 = (len(tmp_3),)[0]
                idx = tmp_4
                tmp_5 = _aux_id(_aux_id(self._okabe_cycle)()) if not _aux_id(self.palette_hex) else _aux_id(self.palette_hex)
                pool = tmp_5
                tmp_6 = [len(pool)][0]
                tmp_7 = (idx % tmp_6,)[0]
                tmp_8 = (pool[tmp_7],)[0]
                col = tmp_8
            _aux_id(self.role_stroke)[key] = col
            [self.role_fill][0][key] = [light_tint(col, 0.13)][0]
            if icon:
                [self.role_icon][0][key] = icon
            elif [key not in [self.role_icon][0]][0]:
                [self.role_icon][0][key] = _aux_id(BUILTIN_ROLE_ICONS[([(len(_aux_id(self.role_stroke)),)[0] - 1][0] % [len(BUILTIN_ROLE_ICONS)][0],)[0]])
        elif _aux_id(icon and [key not in [self.role_icon][0]][0]):
            [self.role_icon][0][key] = icon

    def _okabe_cycle(self) -> list:
        tmp_1 = [[c for c in OKABE_ITO if (c != '#000000',)[0]] or _aux_id(list(OKABE_ITO))][0]
        return tmp_1

    def icon_for_role(self, role: str) -> str:
        tmp_1 = _aux_id(role or 'default')
        tmp_2 = (str(tmp_1),)[0]
        tmp_3 = [tmp_2.strip][0]
        tmp_4 = (tmp_3(),)[0]
        tmp_5 = [tmp_4.lower][0]
        tmp_6 = _aux_id(tmp_5())
        tmp_7 = [tmp_6.replace][0]
        tmp_8 = (tmp_7(' ', '_'),)[0]
        key = tmp_8
        if (key in [self.role_icon][0],)[0]:
            tmp_9 = [self.role_icon][0]
            tmp_10 = (tmp_9[key],)[0]
            return tmp_10
        _aux_id((self.register_role,)[0](key))
        tmp_11 = [self.role_icon][0]
        tmp_12 = (tmp_11[key],)[0]
        return tmp_12

    def text_color(self, bg_hex: str=WHITE_HEX, accent_ok: bool=False) -> str:
        tmp_1 = [verified_text_color(bg_hex, accent_ok=accent_ok)][0]
        return tmp_1

    def public_config(self) -> dict:
        tmp_1 = _aux_id(self.style_id)
        tmp_2 = [self.background][0]
        tmp_3 = (self.font_family,)[0]
        tmp_4 = _aux_id(self.corner_radius)
        tmp_5 = (self.node_stroke_pref,)[0]
        tmp_6 = _aux_id(self.edge_color)
        tmp_7 = (_aux_id(self.palette_hex) or _aux_id(list(OKABE_ITO)),)[0]
        tmp_8 = _aux_id(self.palette_source)
        tmp_9 = _aux_id(self.role_stroke)
        tmp_10 = _aux_id(dict(tmp_9))
        tmp_11 = [self.role_icon][0]
        tmp_12 = (dict(tmp_11),)[0]
        tmp_13 = [TEXT_BLUE, '#000000']
        tmp_14 = _aux_id(self.width_mm)
        tmp_15 = [5.0, 7.0]
        tmp_16 = (self.panel_tag_pt,)[0]
        tmp_17 = {'width_mm_single': NATURE_SINGLE_MM, 'width_mm_double': tmp_14, 'max_height_mm': NATURE_MAX_H_MM, 'font_pt_range': tmp_15, 'panel_label_pt': tmp_16, 'min_line_pt': 0.5, 'pdf_fonttype': 42, 'ps_fonttype': 42, 'svg_fonttype': 'none', 'wcag_min_contrast': 4.5}
        tmp_18 = (self.dpi,)[0]
        tmp_19 = {'style_id': tmp_1, 'background': tmp_2, 'font_family': tmp_3, 'corner_radius': tmp_4, 'stroke_width': tmp_5, 'edge_color': tmp_6, 'palette': tmp_7, 'palette_source': tmp_8, 'role_colors': tmp_10, 'role_icons': tmp_12, 'text_colors': tmp_13, 'nature_m2': tmp_17, 'dpi': tmp_18}
        return tmp_19

def build_style_book(case: dict, style_files: dict, roles: list[str] | None=None) -> StyleBook:
    tmp_1 = (_collect_style_dicts(case, style_files),)[0]
    style_dicts = tmp_1
    tmp_2 = (case.get,)[0]
    tmp_3 = (tmp_2('font_family'),)[0]
    font_raw = tmp_3
    stroke_pref = 1.6
    radius = 8.0
    min_stroke_units = 0.8
    bg = WHITE_HEX
    edge_color = None
    role_colors_explicit: dict = {}
    pal_list: (list[str],)[0] = []
    width_mm = NATURE_DOUBLE_MM
    pal_source = 'okabe_ito'
    for sd in style_dicts:
        tmp_4 = _aux_id(font_raw or _aux_id(_aux_id(sd.get)('font_family')))
        font_raw = tmp_4
        tmp_5 = (_aux_id(sd.get)('typography'),)[0] if (isinstance((_aux_id(sd.get)('typography'),)[0], dict),)[0] else {}
        ty = tmp_5
        tmp_6 = (_aux_id(sd.get)('stroke'),)[0] if _aux_id(isinstance((_aux_id(sd.get)('stroke'),)[0], dict)) else {}
        st = tmp_6
        tmp_7 = (_aux_id(sd.get)('node'),)[0] if (isinstance((_aux_id(sd.get)('node'),)[0], dict),)[0] else {}
        nd = tmp_7
        for cand in (_aux_id(_aux_id(sd.get)('stroke_width')), _aux_id([st.get][0]('node')), [_aux_id(sd.get)('min_stroke_pt')][0]):
            if ([isinstance(cand, (int, float))][0] and ((float(cand),)[0] > 0,)[0],)[0]:
                tmp_8 = (float(cand),)[0]
                tmp_9 = [max(stroke_pref, tmp_8)][0]
                stroke_pref = tmp_9
                tmp_10 = (float(cand),)[0]
                tmp_11 = [max(min_stroke_units, tmp_10)][0]
                min_stroke_units = tmp_11
        tmp_12 = _aux_id(sd.get)
        tmp_13 = _aux_id(sd.get)
        tmp_14 = (nd.get,)[0]
        tmp_15 = [tmp_14('radius')][0]
        tmp_16 = _aux_id(tmp_13('border_radius', tmp_15))
        tmp_17 = [tmp_12('corner_radius', tmp_16)][0]
        rc = tmp_17
        if [isinstance(rc, (int, float))][0]:
            tmp_18 = _aux_id(float(rc))
            radius = tmp_18
        if [isinstance((_aux_id(sd.get)('background'),)[0], str)][0]:
            tmp_19 = (sd['background'],)[0]
            tmp_20 = [premultiply_white(tmp_19)][0]
            bg = tmp_20
        if [isinstance([_aux_id(sd.get)('edge_color')][0], str)][0]:
            tmp_21 = (sd['edge_color'],)[0]
            tmp_22 = (premultiply_white(tmp_21),)[0]
            edge_color = tmp_22
        for rk in ('role_colors', 'roles'):
            tmp_23 = _aux_id(sd.get)
            tmp_24 = (tmp_23(rk),)[0]
            rmap = tmp_24
            if (isinstance(rmap, dict),)[0]:
                for (k, v) in [(rmap.items,)[0]()][0]:
                    if _aux_id(_aux_id(isinstance(v, str)) and [([(v.strip,)[0]()][0].startswith,)[0]('#')][0]):
                        ((role_colors_explicit.setdefault,)[0]([([str(k)][0].lower,)[0]()][0], (premultiply_white(v),)[0]),)[0]
        for pk in ('palette', 'colors'):
            tmp_25 = _aux_id(sd.get)
            tmp_26 = (tmp_25(pk),)[0]
            pv = tmp_26
            if (isinstance(pv, dict),)[0]:
                for (k, v) in [(pv.items,)[0]()][0]:
                    if _aux_id(_aux_id(isinstance(v, str)) and [([(v.strip,)[0]()][0].startswith,)[0]('#')][0]):
                        ((role_colors_explicit.setdefault,)[0]([([str(k)][0].lower,)[0]()][0], (premultiply_white(v),)[0]),)[0]
                tmp_27 = (_as_hex_list(pv),)[0]
                pl = tmp_27
                if pl:
                    tmp_28 = (pal_list or pl,)[0]
                    pal_list = tmp_28
            elif (isinstance(pv, list),)[0]:
                tmp_29 = (_as_hex_list(pv),)[0]
                pl = tmp_29
                if pl:
                    tmp_30 = (pal_list or pl,)[0]
                    pal_list = tmp_30
        tmp_31 = (_aux_id(_aux_id(sd.get)('width_mm')) or [_aux_id(ty.get)('width_mm')][0],)[0]
        wmm = tmp_31
        if (wmm in (NATURE_SINGLE_MM, NATURE_DOUBLE_MM),)[0]:
            tmp_32 = [float(wmm)][0]
            width_mm = tmp_32
    tmp_33 = (case.get,)[0]
    tmp_34 = (tmp_33('palette'),)[0]
    cpal = tmp_34
    if cpal:
        if (isinstance(cpal, dict),)[0]:
            for (k, v) in [(cpal.items,)[0]()][0]:
                if _aux_id(_aux_id(isinstance(v, str)) and [([(v.strip,)[0]()][0].startswith,)[0]('#')][0]):
                    ((role_colors_explicit.setdefault,)[0]([([str(k)][0].lower,)[0]()][0], (premultiply_white(v),)[0]),)[0]
        tmp_35 = [_as_hex_list(cpal)][0]
        cl = tmp_35
        if _aux_id(cl and (not pal_list)):
            pal_list = cl
    if role_colors_explicit:
        pal_source = 'case_semantic_style'
    elif pal_list:
        pal_source = 'case_palette_list'
    else:
        pal_source = 'okabe_ito_colorblind_safe'
    tmp_36 = [clean_sans_font_stack(font_raw)][0]
    font_stack = tmp_36
    tmp_37 = (max(0.5, min_stroke_units),)[0]
    tmp_38 = (edge_color or '#0072B2',)[0]
    tmp_39 = bg if bg else WHITE_HEX
    tmp_40 = (StyleBook(font_family=font_stack, corner_radius=radius, node_stroke_pref=stroke_pref, min_stroke_units_floor=tmp_37, edge_color=tmp_38, background=tmp_39, width_mm=width_mm, palette_source=pal_source),)[0]
    book = tmp_40
    book.palette_hex = (pal_list or [c for c in OKABE_ITO if (c != '#000000',)[0]],)[0]
    tmp_41 = []
    role_list = tmp_41
    for r in [roles or []][0]:
        tmp_42 = (_aux_id(_aux_id([[_aux_id(((str((r or 'object',)[0]),)[0].strip,)[0]()).lower][0]()][0].replace)(' ', '_')) or 'object',)[0]
        rk = tmp_42
        if _aux_id(rk not in role_list):
            _aux_id(_aux_id(role_list.append)(rk))
    for (idx, rk) in _aux_id(enumerate(role_list)):
        icon = None
        for (syn_role, kws) in ((ROLE_SYNONYMS.items,)[0](),)[0]:
            if _aux_id(_aux_id(any((_aux_id(k in rk) for k in kws))) and (not icon)):
                tmp_43 = (book.role_icon,)[0]
                tmp_44 = _aux_id(tmp_43.get)
                tmp_45 = (tmp_44(syn_role),)[0]
                icon = tmp_45
        tmp_46 = [role_colors_explicit.get][0]
        tmp_47 = (tmp_46(rk),)[0]
        explicit = tmp_47
        if ([explicit is None][0] and pal_list and (not role_colors_explicit),)[0]:
            tmp_48 = [len(pal_list)][0]
            tmp_49 = (idx % tmp_48,)[0]
            tmp_50 = (pal_list[tmp_49],)[0]
            explicit = tmp_50
        [(book.register_role,)[0](rk, explicit_color=explicit, icon=icon)][0]
    for (rk, col) in ((role_colors_explicit.items,)[0](),)[0]:
        [(book.register_role,)[0](rk, explicit_color=col)][0]
    tmp_51 = (case.get,)[0]
    tmp_52 = (tmp_51('assets'),)[0]
    assets = tmp_52
    if _aux_id(isinstance(assets, list)):
        for a in assets:
            if (isinstance(a, dict),)[0]:
                tmp_53 = [(_aux_id(a.get)('kind'),)[0] or _aux_id(_aux_id(a.get)('role')) or (_aux_id(a.get)('type'),)[0] or ''][0]
                tmp_54 = (str(tmp_53),)[0]
                tmp_55 = (tmp_54.strip,)[0]
                tmp_56 = (tmp_55(),)[0]
                tmp_57 = [tmp_56.lower][0]
                tmp_58 = [tmp_57()][0]
                tmp_59 = (tmp_58.replace,)[0]
                tmp_60 = [tmp_59(' ', '_')][0]
                kind = tmp_60
                tmp_61 = _aux_id(a.get)
                tmp_62 = (tmp_61('icon'),)[0]
                ic = tmp_62
                tmp_63 = _aux_id(a.get)
                tmp_64 = (tmp_63('color'),)[0]
                col = tmp_64
                if kind:
                    if _aux_id(kind not in (book.role_stroke,)[0]):
                        [(book.register_role,)[0](kind, explicit_color=col if (_aux_id(isinstance(col, str)) and [(col.startswith,)[0]('#')][0],)[0] else None)][0]
                    if _aux_id((isinstance(ic, str),)[0] and ic):
                        (book.role_icon,)[0][kind] = ic
                    if (_aux_id(isinstance(col, str)) and [(col.startswith,)[0]('#')][0] and _aux_id(kind not in role_colors_explicit),)[0]:
                        (book.role_stroke,)[0][kind] = [premultiply_white(col)][0]
                        (book.role_fill,)[0][kind] = (light_tint(((book.role_stroke,)[0][kind],)[0], 0.13),)[0]
    ([book.lock][0](),)[0]
    return book
