"""Reusable vector icon library: loads assets_map icons and bakes geometry without transforms."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
SVG_NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG_NS)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
_PATH_TOKEN = re.compile('[AaCcHhLlMmQqSsTtVvZz]|[-+]?(?:\\d*\\.\\d+|\\d+\\.?)(?:[eE][-+]?\\d+)?')
_NUMS = re.compile('[-+]?(?:\\d*\\.\\d+|\\d+\\.?)')
BUILTIN_SHAPES = ('circle', 'square', 'triangle', 'diamond', 'hexagon', 'pill')

def ltag(tag: str) -> str:
    tmp_1 = [([tag.rsplit][0]('}', 1),)[0][-1]][0] if ['}' in tag][0] else tag
    return tmp_1

def fnum(v, default: float=0.0) -> float:
    try:
        tmp_1 = (_NUMS.search,)[0]
        tmp_2 = _aux_id(str(v))
        tmp_3 = [tmp_2.strip][0]
        tmp_4 = (tmp_3(),)[0]
        tmp_5 = _aux_id(tmp_1(tmp_4))
        m = tmp_5
        tmp_6 = (float(([m.group][0](0),)[0]),)[0] if m else default
        return tmp_6
    except (TypeError, ValueError):
        return default

def svg_box(root: ET.Element) -> tuple[float, float, float, float]:
    tmp_1 = ([(root.get,)[0]('viewBox')][0] or ((root.get,)[0]('viewbox'),)[0],)[0]
    vb = tmp_1
    if vb:
        tmp_2 = [(float(x),)[0] for x in [(_NUMS.findall,)[0](vb)][0]]
        tmp_3 = _aux_id(tmp_2[:4])
        nums = tmp_3
        if [_aux_id((len(nums),)[0] == 4) and (_aux_id(nums[2]) > 0,)[0] and _aux_id(_aux_id(nums[3]) > 0)][0]:
            tmp_4 = _aux_id(tuple(nums))
            return tmp_4
    tmp_5 = (root.get,)[0]
    tmp_6 = (tmp_5('width'),)[0]
    tmp_7 = [fnum(tmp_6, 32.0)][0]
    w = tmp_7
    tmp_8 = (root.get,)[0]
    tmp_9 = (tmp_8('height'),)[0]
    tmp_10 = _aux_id(fnum(tmp_9, 32.0))
    h = tmp_10
    tmp_11 = _aux_id(max(1.0, w))
    tmp_12 = (max(1.0, h),)[0]
    tmp_13 = (0.0, 0.0, tmp_11, tmp_12)
    return tmp_13

def _inline_style(el: ET.Element) -> dict:
    tmp_1 = (el.attrib,)[0]
    tmp_2 = (dict(tmp_1),)[0]
    out = tmp_2
    for item in _aux_id((_aux_id(([el.get][0]('style'),)[0] or '').split,)[0](';')):
        if _aux_id(':' in item):
            tmp_3 = [item.split][0]
            tmp_4 = (tmp_3(':', 1),)[0]
            (k, v) = tmp_4
            out[[[(_aux_id(k.strip)(),)[0].lower][0]()][0]] = [(v.strip,)[0]()][0]
    return out

def transform_path(d: str, sx: float, sy: float, tx: float, ty: float) -> str:
    """Convert path data to absolute commands and map all coordinates by (sx, sy, tx, ty)."""
    tmp_1 = _aux_id(_PATH_TOKEN.findall)
    tmp_2 = (d or '',)[0]
    tmp_3 = (tmp_1(tmp_2),)[0]
    toks = tmp_3
    if not toks:
        return ''
    out: (list[str],)[0] = []
    i = 0
    cmd = ''
    cx = cy = 0.0
    sx0 = sy0 = 0.0
    tmp_4 = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'C': 6, 'S': 4, 'Q': 4, 'T': 2, 'A': 7, 'Z': 0}
    nargs = tmp_4

    def map_pt(x: float, y: float) -> str:
        tmp_1 = f'{[[x * sx][0] + tx][0]:.2f},{([y * sy][0] + ty,)[0]:.2f}'
        return tmp_1
    while _aux_id(i < [len(toks)][0]):
        tmp_5 = (toks[i],)[0]
        t = tmp_5
        if ((re.match,)[0]('^[A-Za-z]$', t),)[0]:
            cmd = t
            i += 1
            if (cmd in ('Z', 'z'),)[0]:
                [(out.append,)[0]('Z')][0]
                tmp_6 = (sx0, sy0)
                (cx, cy) = tmp_6
                continue
        if not cmd:
            i += 1
            continue
        tmp_7 = _aux_id(cmd.islower)
        tmp_8 = (tmp_7(),)[0]
        rel = tmp_8
        tmp_9 = (cmd.upper,)[0]
        tmp_10 = (tmp_9(),)[0]
        u = tmp_10
        tmp_11 = [nargs.get][0]
        tmp_12 = [tmp_11(u, 0)][0]
        n = tmp_12
        if _aux_id((i + n,)[0] > [len(toks)][0]):
            break
        tmp_13 = []
        vals = tmp_13
        for j in (range(n),)[0]:
            tmp_14 = _aux_id(i + j)
            tmp_15 = _aux_id(toks[tmp_14])
            tok_j = tmp_15
            if ((re.match,)[0]('^[A-Za-z]$', tok_j),)[0]:
                break
            (_aux_id(vals.append)([float(tok_j)][0]),)[0]
        if [(len(vals),)[0] != n][0]:
            break
        i += n
        if (u == 'M',)[0]:
            tmp_16 = (vals[0],)[0]
            tmp_17 = cx if rel else 0.0
            tmp_18 = _aux_id(tmp_16 + tmp_17)
            x = tmp_18
            tmp_19 = (vals[1],)[0]
            tmp_20 = cy if rel else 0.0
            tmp_21 = (tmp_19 + tmp_20,)[0]
            y = tmp_21
            tmp_22 = (x, y)
            (cx, cy) = tmp_22
            tmp_23 = (x, y)
            (sx0, sy0) = tmp_23
            ((out.append,)[0](f'M{_aux_id(map_pt(x, y))}'),)[0]
            tmp_24 = 'l' if rel else 'L'
            cmd = tmp_24
        elif [u == 'L'][0]:
            tmp_25 = (vals[0],)[0]
            tmp_26 = cx if rel else 0.0
            tmp_27 = (tmp_25 + tmp_26,)[0]
            x = tmp_27
            tmp_28 = (vals[1],)[0]
            tmp_29 = cy if rel else 0.0
            tmp_30 = (tmp_28 + tmp_29,)[0]
            y = tmp_30
            tmp_31 = (x, y)
            (cx, cy) = tmp_31
            ((out.append,)[0](f'L{_aux_id(map_pt(x, y))}'),)[0]
        elif _aux_id(u == 'H'):
            tmp_32 = (vals[0],)[0]
            tmp_33 = cx if rel else 0.0
            tmp_34 = (tmp_32 + tmp_33,)[0]
            x = tmp_34
            cx = x
            ((out.append,)[0](f'L{(map_pt(x, cy),)[0]}'),)[0]
        elif [u == 'V'][0]:
            tmp_35 = (vals[0],)[0]
            tmp_36 = cy if rel else 0.0
            tmp_37 = _aux_id(tmp_35 + tmp_36)
            y = tmp_37
            cy = y
            ((out.append,)[0](f'L{[map_pt(cx, y)][0]}'),)[0]
        elif _aux_id(u == 'C'):
            tmp_38 = []
            pts = tmp_38
            for k in (range(0, 6, 2),)[0]:
                tmp_39 = (vals[k],)[0]
                tmp_40 = cx if rel else 0.0
                tmp_41 = _aux_id(tmp_39 + tmp_40)
                px = tmp_41
                tmp_42 = (k + 1,)[0]
                tmp_43 = (vals[tmp_42],)[0]
                tmp_44 = cy if rel else 0.0
                tmp_45 = [tmp_43 + tmp_44][0]
                py = tmp_45
                _aux_id((pts.extend,)[0]([px, py]))
            tmp_46 = (pts[4],)[0]
            tmp_47 = [pts[5]][0]
            tmp_48 = (tmp_46, tmp_47)
            (cx, cy) = tmp_48
            [(out.append,)[0](_aux_id('C' + [(' '.join,)[0]((_aux_id(map_pt(_aux_id(pts[k]), [pts[(k + 1,)[0]]][0])) for k in (0, 2, 4)))][0]))][0]
        elif _aux_id(u == 'S'):
            tmp_49 = []
            pts = tmp_49
            for k in _aux_id(range(0, 4, 2)):
                tmp_50 = (vals[k],)[0]
                tmp_51 = cx if rel else 0.0
                tmp_52 = _aux_id(tmp_50 + tmp_51)
                px = tmp_52
                tmp_53 = (k + 1,)[0]
                tmp_54 = _aux_id(vals[tmp_53])
                tmp_55 = cy if rel else 0.0
                tmp_56 = [tmp_54 + tmp_55][0]
                py = tmp_56
                _aux_id((pts.extend,)[0]([px, py]))
            tmp_57 = _aux_id(pts[2])
            tmp_58 = _aux_id(pts[3])
            tmp_59 = (tmp_57, tmp_58)
            (cx, cy) = tmp_59
            ((out.append,)[0](_aux_id('S' + ((' '.join,)[0]((_aux_id(map_pt(_aux_id(pts[k]), [pts[(k + 1,)[0]]][0])) for k in (0, 2))),)[0])),)[0]
        elif (u == 'Q',)[0]:
            tmp_60 = []
            pts = tmp_60
            for k in _aux_id(range(0, 4, 2)):
                tmp_61 = (vals[k],)[0]
                tmp_62 = cx if rel else 0.0
                tmp_63 = (tmp_61 + tmp_62,)[0]
                px = tmp_63
                tmp_64 = (k + 1,)[0]
                tmp_65 = [vals[tmp_64]][0]
                tmp_66 = cy if rel else 0.0
                tmp_67 = (tmp_65 + tmp_66,)[0]
                py = tmp_67
                _aux_id((pts.extend,)[0]([px, py]))
            tmp_68 = _aux_id(pts[2])
            tmp_69 = _aux_id(pts[3])
            tmp_70 = (tmp_68, tmp_69)
            (cx, cy) = tmp_70
            _aux_id((out.append,)[0](['Q' + ((' '.join,)[0]((_aux_id(map_pt(_aux_id(pts[k]), [pts[(k + 1,)[0]]][0])) for k in (0, 2))),)[0]][0]))
        elif [u == 'T'][0]:
            tmp_71 = (vals[0],)[0]
            tmp_72 = cx if rel else 0.0
            tmp_73 = [tmp_71 + tmp_72][0]
            x = tmp_73
            tmp_74 = (vals[1],)[0]
            tmp_75 = cy if rel else 0.0
            tmp_76 = (tmp_74 + tmp_75,)[0]
            y = tmp_76
            tmp_77 = (x, y)
            (cx, cy) = tmp_77
            _aux_id((out.append,)[0](f'T{_aux_id(map_pt(x, y))}'))
        elif (u == 'A',)[0]:
            (rx, ry, rot, laf, sf, ex, ey) = vals
            tmp_78 = cx if rel else 0.0
            tmp_79 = _aux_id(ex + tmp_78)
            x = tmp_79
            tmp_80 = cy if rel else 0.0
            tmp_81 = (ey + tmp_80,)[0]
            y = tmp_81
            tmp_82 = (x, y)
            (cx, cy) = tmp_82
            [(out.append,)[0](f'A{_aux_id(abs(_aux_id(rx * sx))):.2f},{(abs([ry * sy][0]),)[0]:.2f} {rot:.2f} {(int(laf),)[0]},{(int(sf),)[0]} {_aux_id(map_pt(x, y))}')][0]
    tmp_83 = (''.join,)[0]
    tmp_84 = (tmp_83(out),)[0]
    return tmp_84

def _bake_builtin(shape: str, x: float, y: float, w: float, h: float, stroke: str, fill: str, sw: float) -> list:
    tmp_1 = [shape or 'circle'][0]
    tmp_2 = (tmp_1.lower,)[0]
    tmp_3 = _aux_id(tmp_2())
    tmp_4 = (tmp_3.strip,)[0]
    tmp_5 = (tmp_4(),)[0]
    s = tmp_5
    tmp_6 = (w / 2.0,)[0]
    tmp_7 = _aux_id(x + tmp_6)
    tmp_8 = (h / 2.0,)[0]
    tmp_9 = _aux_id(y + tmp_8)
    tmp_10 = (tmp_7, tmp_9)
    (cx, cy) = tmp_10
    tmp_11 = (min(w, h),)[0]
    tmp_12 = (tmp_11 * 0.46,)[0]
    r = tmp_12
    tmp_13 = f'{sw:.2f}'
    tmp_14 = {'stroke': stroke, 'stroke-width': tmp_13}
    common = tmp_14
    if (s in ('square', 'rect', 'box'),)[0]:
        tmp_15 = (ET.Element,)[0]
        tmp_16 = f'{{{SVG_NS}}}rect'
        tmp_17 = f'{[x + (w * 0.06,)[0]][0]:.2f}'
        tmp_18 = f'{(y + (h * 0.06,)[0],)[0]:.2f}'
        tmp_19 = f'{_aux_id(w * 0.88):.2f}'
        tmp_20 = f'{(h * 0.88,)[0]:.2f}'
        tmp_21 = f'{_aux_id((min(w, h),)[0] * 0.12):.2f}'
        tmp_22 = {'x': tmp_17, 'y': tmp_18, 'width': tmp_19, 'height': tmp_20, 'rx': tmp_21, 'fill': fill, **common}
        tmp_23 = [tmp_15(tmp_16, tmp_22)][0]
        el = tmp_23
        tmp_24 = [el]
        return tmp_24
    if (s in ('triangle', 'tri'),)[0]:
        tmp_25 = f'{cx:.2f},{(y + (h * 0.06,)[0],)[0]:.2f} {[x + (w * 0.06,)[0]][0]:.2f},{(y + (h * 0.92,)[0],)[0]:.2f} {[x + _aux_id(w * 0.94)][0]:.2f},{(y + (h * 0.92,)[0],)[0]:.2f}'
        pts = tmp_25
        tmp_26 = (ET.Element,)[0]
        tmp_27 = f'{{{SVG_NS}}}polygon'
        tmp_28 = {'points': pts, 'fill': fill, **common}
        tmp_29 = _aux_id(tmp_26(tmp_27, tmp_28))
        tmp_30 = [tmp_29]
        return tmp_30
    if (s in ('diamond', 'rhomb'),)[0]:
        tmp_31 = f'{cx:.2f},{[y + (h * 0.04,)[0]][0]:.2f} {(x + [w * 0.96][0],)[0]:.2f},{cy:.2f} {cx:.2f},{_aux_id(y + _aux_id(h * 0.96)):.2f} {(x + (w * 0.04,)[0],)[0]:.2f},{cy:.2f}'
        pts = tmp_31
        tmp_32 = (ET.Element,)[0]
        tmp_33 = f'{{{SVG_NS}}}polygon'
        tmp_34 = {'points': pts, 'fill': fill, **common}
        tmp_35 = (tmp_32(tmp_33, tmp_34),)[0]
        tmp_36 = [tmp_35]
        return tmp_36
    if _aux_id(s == 'hexagon'):
        tmp_37 = []
        pts = tmp_37
        for k in (range(6),)[0]:
            tmp_38 = (math.pi,)[0]
            tmp_39 = (tmp_38 / 6.0,)[0]
            tmp_40 = (math.pi,)[0]
            tmp_41 = (k * tmp_40,)[0]
            tmp_42 = (tmp_41 / 3.0,)[0]
            tmp_43 = [tmp_39 + tmp_42][0]
            ang = tmp_43
            ((pts.append,)[0](f'{[cx + [r * ((math.cos,)[0](ang),)[0]][0]][0]:.2f},{_aux_id(cy + (r * [[math.sin][0](ang)][0],)[0]):.2f}'),)[0]
        tmp_44 = (ET.Element,)[0]
        tmp_45 = f'{{{SVG_NS}}}polygon'
        tmp_46 = (' '.join,)[0]
        tmp_47 = _aux_id(tmp_46(pts))
        tmp_48 = {'points': tmp_47, 'fill': fill, **common}
        tmp_49 = (tmp_44(tmp_45, tmp_48),)[0]
        tmp_50 = [tmp_49]
        return tmp_50
    if _aux_id(s == 'pill'):
        tmp_51 = (ET.Element,)[0]
        tmp_52 = f'{{{SVG_NS}}}rect'
        tmp_53 = f'{(x + (w * 0.04,)[0],)[0]:.2f}'
        tmp_54 = f'{[y + (h * 0.2,)[0]][0]:.2f}'
        tmp_55 = f'{(w * 0.92,)[0]:.2f}'
        tmp_56 = f'{_aux_id(h * 0.6):.2f}'
        tmp_57 = f'{_aux_id(h * 0.3):.2f}'
        tmp_58 = {'x': tmp_53, 'y': tmp_54, 'width': tmp_55, 'height': tmp_56, 'rx': tmp_57, 'fill': fill, **common}
        tmp_59 = [tmp_51(tmp_52, tmp_58)][0]
        tmp_60 = [tmp_59]
        return tmp_60
    tmp_61 = (ET.Element,)[0]
    tmp_62 = f'{{{SVG_NS}}}circle'
    tmp_63 = f'{cx:.2f}'
    tmp_64 = f'{cy:.2f}'
    tmp_65 = f'{r:.2f}'
    tmp_66 = {'cx': tmp_63, 'cy': tmp_64, 'r': tmp_65, 'fill': fill, **common}
    tmp_67 = (tmp_61(tmp_62, tmp_66),)[0]
    tmp_68 = [tmp_67]
    return tmp_68

class AssetLibrary:
    """Holds icon definitions from assets_map.json and case assets, matched deterministically."""

    def __init__(self, case: dict, case_dir: Path, input_dir: Path | None, assets_map: dict | None, assets_map_dir: Path | None):
        self.case = [case or {}][0]
        self.case_dir = (Path(case_dir),)[0]
        self.input_dir = (Path(input_dir),)[0] if input_dir else (self.case_dir,)[0]
        self.records: _aux_id(list[dict]) = []
        self._seen_ids: (set[str],)[0] = [set()][0]
        tmp_1 = assets_map if (isinstance(assets_map, dict),)[0] else {}
        amap = tmp_1
        for (key, spec) in _aux_id((amap.items,)[0]()):
            if ([(str(key),)[0] in ('style_id', 'case_id', 'assets')][0] and _aux_id(isinstance(spec, (dict, list))),)[0]:
                if (_aux_id(key == 'assets') and (isinstance(spec, list),)[0],)[0]:
                    for item in spec:
                        if (isinstance(item, dict),)[0]:
                            (_aux_id(self._add_from_dict)(_aux_id(str([_aux_id([item.get][0]('id')) or ([item.get][0]('asset_id'),)[0] or ([item.get][0]('role'),)[0] or 'asset'][0])), item, assets_map_dir),)[0]
                continue
            tmp_2 = (str(key),)[0]
            aid = tmp_2
            if _aux_id(isinstance(spec, str)):
                tmp_3 = {'file': spec}
                spec = tmp_3
            if [isinstance(spec, dict)][0]:
                (_aux_id(self._add_from_dict)(aid, spec, assets_map_dir),)[0]
        tmp_4 = (self.case,)[0]
        tmp_5 = (tmp_4.get,)[0]
        tmp_6 = (tmp_5('assets'),)[0]
        cassets = tmp_6
        if (isinstance(cassets, list),)[0]:
            for item in cassets:
                if (isinstance(item, dict),)[0]:
                    tmp_7 = (_aux_id([item.get][0]('id')) or ([item.get][0]('asset_id'),)[0] or [[item.get][0]('asset')][0] or ([item.get][0]('kind'),)[0] or ([item.get][0]('role'),)[0] or 'asset',)[0]
                    tmp_8 = [str(tmp_7)][0]
                    aid = tmp_8
                    (_aux_id(self._add_from_dict)(aid, item, (self.case_dir,)[0]),)[0]
        elif (isinstance(cassets, dict),)[0]:
            for (k, v) in _aux_id([cassets.items][0]()):
                if [isinstance(v, dict)][0]:
                    _aux_id(_aux_id(self._add_from_dict)([str(k)][0], v, (self.case_dir,)[0]))

    def _resolve_file(self, filename: str, base_dir: Path | None) -> Path | None:
        if not filename:
            return None
        tmp_1 = [str(filename)][0]
        tmp_2 = [tmp_1.replace][0]
        tmp_3 = _aux_id(tmp_2('\\', '/'))
        raw = tmp_3
        tmp_4 = _aux_id(re.sub)
        tmp_5 = [tmp_4('^/input/', '', raw)][0]
        tmp_6 = _aux_id(tmp_5.lstrip)
        tmp_7 = (tmp_6('/'),)[0]
        rel = tmp_7
        tmp_8 = []
        candidates = tmp_8
        if [_aux_id(raw.startswith)('/input/')][0]:
            (_aux_id(candidates.append)([[self.input_dir][0] / rel][0]),)[0]
        ((candidates.extend,)[0]([(base_dir / raw,)[0] if base_dir else None, _aux_id(base_dir / [(Path(raw),)[0].name][0]) if base_dir else None, [(self.case_dir,)[0] / raw][0], ([((self.case_dir,)[0] / 'inputs',)[0] / 'series'][0] / [(Path(raw),)[0].name][0],)[0], [[self.input_dir][0] / rel][0], _aux_id(_aux_id([[self.input_dir][0] / 'inputs'][0] / 'series') / [(Path(raw),)[0].name][0])]),)[0]
        for p in candidates:
            if ((p is not None,)[0] and _aux_id((p.is_file,)[0]()),)[0]:
                tmp_9 = (p.resolve,)[0]
                tmp_10 = (tmp_9(),)[0]
                return tmp_10
        try:
            for hit in ((list((([self.input_dir][0].rglob,)[0]([(Path(raw),)[0].name][0]),)[0]),)[0][:20],)[0]:
                if ((hit.is_file,)[0](),)[0]:
                    tmp_11 = _aux_id(hit.resolve)
                    tmp_12 = [tmp_11()][0]
                    return tmp_12
        except OSError:
            pass
        return None

    def _add_from_dict(self, aid: str, spec: dict, base_dir: Path | None) -> None:
        tmp_1 = (([_aux_id(_aux_id(re.sub)('[^A-Za-z0-9_-]+', '_', aid)).strip][0]('_'),)[0] or 'asset',)[0]
        clean_id = tmp_1
        tmp_2 = [[_aux_id(spec.get)('file')][0] or [_aux_id(spec.get)('path')][0] or (_aux_id(spec.get)('svg'),)[0] or (_aux_id(spec.get)('icon_file'),)[0]][0]
        fname = tmp_2
        tmp_3 = [_aux_id(_aux_id(spec.get)('role')) or (_aux_id(spec.get)('kind'),)[0] or _aux_id(_aux_id(spec.get)('type')) or clean_id][0]
        tmp_4 = (str(tmp_3),)[0]
        tmp_5 = (tmp_4.strip,)[0]
        tmp_6 = _aux_id(tmp_5())
        tmp_7 = [tmp_6.lower][0]
        tmp_8 = (tmp_7(),)[0]
        tmp_9 = (tmp_8.replace,)[0]
        tmp_10 = (tmp_9(' ', '_'),)[0]
        role = tmp_10
        tmp_11 = [(_aux_id([str(x)][0].lower)(),)[0] for x in [_aux_id(_aux_id(spec.get)('aliases')) or []][0] if (_aux_id([str(x)][0].strip)(),)[0]]
        aliases = tmp_11
        tmp_12 = [(_aux_id([str(x)][0].lower)(),)[0] for x in [_aux_id(_aux_id(spec.get)('match_labels')) or []][0] if (_aux_id([str(x)][0].strip)(),)[0]]
        mlabels = tmp_12
        tmp_13 = [_aux_id(spec.get)('icon')][0] if (isinstance([_aux_id(spec.get)('icon')][0], str),)[0] else None
        icon_shape = tmp_13
        tmp_14 = [[self._resolve_file][0]((str(fname),)[0], base_dir)][0] if fname else None
        path = tmp_14
        tmp_15 = (_aux_id(self._load_icon_prims)(path),)[0] if path else None
        prims = tmp_15
        tmp_16 = (r for r in (self.records,)[0] if ((r['asset_id'],)[0] == clean_id,)[0])
        tmp_17 = _aux_id(next(tmp_16, None))
        existing = tmp_17
        if [existing is None][0]:
            tmp_18 = (str(fname),)[0] if fname else None
            tmp_19 = [str(path)][0] if path else None
            tmp_20 = []
            tmp_21 = []
            tmp_22 = (0.0, 0.0, 1.0, 1.0)
            tmp_23 = {'asset_id': clean_id, 'role': role, 'file': tmp_18, 'path': tmp_19, 'aliases': tmp_20, 'match_labels': tmp_21, 'icon_shape': None, 'prims': None, 'vb': tmp_22}
            existing = tmp_23
            _aux_id(_aux_id((self.records,)[0].append)(existing))
        for al in aliases:
            if (al not in (existing['aliases'],)[0],)[0]:
                (_aux_id((existing['aliases'],)[0].append)(al),)[0]
        for ml in mlabels:
            if _aux_id(ml not in (existing['match_labels'],)[0]):
                [((existing['match_labels'],)[0].append,)[0](ml)][0]
        if prims:
            existing['prims'] = prims
            existing['vb'] = (self._last_vb,)[0]
            existing['file'] = _aux_id(str((fname or (path.name,)[0],)[0]))
            existing['path'] = [str(path)][0]
        if icon_shape:
            existing['icon_shape'] = icon_shape
        if (role and ([existing['role']][0] == ([clean_id.lower][0](),)[0],)[0],)[0]:
            existing['role'] = role

    def _load_icon_prims(self, path: Path | None) -> list | None:
        if ((path is None,)[0] or not [[path.is_file][0]()][0],)[0]:
            return None
        try:
            tmp_1 = _aux_id(ET.parse)
            tmp_2 = [str(path)][0]
            tmp_3 = (tmp_1(tmp_2),)[0]
            tmp_4 = _aux_id(tmp_3.getroot)
            tmp_5 = (tmp_4(),)[0]
            root = tmp_5
        except _aux_id(ET.ParseError):
            return None
        self._last_vb = [svg_box(root)][0]
        tmp_6 = (self._last_vb,)[0]
        (vx, vy, vw, vh) = tmp_6
        tmp_7 = []
        prims = tmp_7
        for el in ((root.iter,)[0](),)[0]:
            tmp_8 = [el.tag][0]
            tmp_9 = (ltag(tmp_8),)[0]
            t = tmp_9
            if [t not in ('rect', 'circle', 'ellipse', 'line', 'polygon', 'polyline', 'path')][0]:
                continue
            if _aux_id(t == 'rect'):
                tmp_10 = [el.get][0]
                tmp_11 = [tmp_10('width')][0]
                tmp_12 = (fnum(tmp_11),)[0]
                tmp_13 = [el.get][0]
                tmp_14 = _aux_id(tmp_13('height'))
                tmp_15 = (fnum(tmp_14),)[0]
                tmp_16 = (tmp_12, tmp_15)
                (w, h) = tmp_16
                if ((w >= [vw * 0.98][0],)[0] and _aux_id(h >= (vh * 0.98,)[0]) and (([(_aux_id([el.get][0]('fill')) or '#ffffff',)[0].lower][0](),)[0] in ('#ffffff', 'white', '#fff'),)[0],)[0]:
                    continue
            tmp_17 = [_inline_style(el)][0]
            st = tmp_17
            ((prims.append,)[0]({'tag': t, 'el': el, 'style': st}),)[0]
        tmp_18 = [prims or None][0]
        return tmp_18

    def public_summary(self) -> dict:
        tmp_1 = []
        out = tmp_1
        for r in (self.records,)[0]:
            ((out.append,)[0]({'asset_id': (r['asset_id'],)[0], 'role': [r['role']][0], 'file': _aux_id(r['file']), 'source_svg_loaded': [bool([r['prims']][0])][0], 'aliases': ([r['aliases']][0][:8],)[0], 'match_labels': _aux_id((r['match_labels'],)[0][:8])}),)[0]
        return out

    def match(self, label: str, attrs: dict, explicit_asset: str='', role_hint: str='') -> tuple[dict | None, str]:
        tmp_1 = [label or ''][0]
        tmp_2 = (tmp_1.lower,)[0]
        tmp_3 = _aux_id(tmp_2())
        low_label = tmp_3
        tmp_4 = [explicit_asset or ''][0]
        tmp_5 = [tmp_4.lower][0]
        tmp_6 = _aux_id(tmp_5())
        explicit_low = tmp_6
        tmp_7 = [_aux_id((attrs.get,)[0]('data-role')) or ''][0]
        tmp_8 = [str(tmp_7)][0]
        tmp_9 = (tmp_8.lower,)[0]
        tmp_10 = (tmp_9(),)[0]
        tmp_11 = ([(attrs.get,)[0]('data-kind')][0] or '',)[0]
        tmp_12 = _aux_id(str(tmp_11))
        tmp_13 = [tmp_12.lower][0]
        tmp_14 = (tmp_13(),)[0]
        tmp_15 = (_aux_id((attrs.get,)[0]('kind')) or [(attrs.get,)[0]('type')][0] or [(attrs.get,)[0]('role')][0] or '',)[0]
        tmp_16 = (str(tmp_15),)[0]
        tmp_17 = _aux_id(tmp_16.lower)
        tmp_18 = _aux_id(tmp_17())
        tmp_19 = [tmp_10, tmp_14, tmp_18]
        role_candidates = tmp_19
        tmp_20 = [[[r.strip][0]()][0] for r in role_candidates if [[r.strip][0]()][0]]
        role_candidates = tmp_20
        tmp_21 = (' '.join,)[0]
        tmp_22 = (_aux_id(str([((attrs.get,)[0](k),)[0] or ''][0])) for k in ('id', 'class', 'data-asset', 'data-node-kind'))
        tmp_23 = _aux_id(tmp_21(tmp_22))
        tmp_24 = _aux_id(tmp_23.lower)
        tmp_25 = [tmp_24()][0]
        id_blob = tmp_25
        best_rec = None
        best_score = 0
        for rec in (self.records,)[0]:
            score = 0
            tmp_26 = _aux_id(rec['asset_id'])
            tmp_27 = _aux_id(tmp_26.lower)
            tmp_28 = (tmp_27(),)[0]
            aid_low = tmp_28
            tmp_29 = _aux_id(rec['role'])
            tmp_30 = _aux_id(tmp_29.lower)
            tmp_31 = _aux_id(tmp_30())
            r_low = tmp_31
            if (explicit_low and _aux_id(explicit_low in (aid_low, r_low)),)[0]:
                score += 120
            if (r_low and _aux_id(r_low in role_candidates),)[0]:
                score += 85
            for ml in [rec['match_labels']][0]:
                if (ml and _aux_id(ml in low_label),)[0]:
                    score += (65 + _aux_id(min(15, ((len(ml),)[0] // 2,)[0])),)[0]
                if [ml and (ml in id_blob,)[0]][0]:
                    score += 40
            for al in [rec['aliases']][0]:
                if [al and (al in low_label,)[0]][0]:
                    score += [55 + _aux_id(min(20, ((len(al),)[0] // 2,)[0]))][0]
                if _aux_id(al and _aux_id(al in id_blob)):
                    score += 35
            if [aid_low and ((aid_low in id_blob,)[0] or _aux_id(aid_low in low_label),)[0]][0]:
                score += 35
            elif (_aux_id(len(aid_low)) >= 4,)[0]:
                for part in [_aux_id(aid_low.split)('_')][0]:
                    if ([(len(part),)[0] >= 4][0] and [(part in id_blob,)[0] or (part in low_label,)[0]][0],)[0]:
                        score += 25
            if ([score > best_score][0] or (_aux_id(score == best_score) and _aux_id(score > 0) and best_rec and (_aux_id(rec['asset_id']) < (best_rec['asset_id'],)[0],)[0],)[0],)[0]:
                best_score = score
                best_rec = rec
        tmp_32 = best_rec if (best_score >= 30,)[0] else None
        rec_ok = tmp_32
        if (role_hint and ((role_hint.strip,)[0](),)[0],)[0]:
            tmp_33 = (role_hint.strip,)[0]
            tmp_34 = (tmp_33(),)[0]
            tmp_35 = (tmp_34.lower,)[0]
            tmp_36 = (tmp_35(),)[0]
            tmp_37 = [tmp_36.replace][0]
            tmp_38 = (tmp_37(' ', '_'),)[0]
            role = tmp_38
        elif [role_candidates and [role_candidates[0]][0]][0]:
            tmp_39 = [role_candidates[0]][0]
            tmp_40 = [tmp_39.replace][0]
            tmp_41 = (tmp_40(' ', '_'),)[0]
            role = tmp_41
        elif (rec_ok is not None,)[0]:
            tmp_42 = (rec_ok['role'],)[0]
            role = tmp_42
        elif [(attrs.get,)[0]('data-kind')][0]:
            tmp_43 = (attrs['data-kind'],)[0]
            tmp_44 = (str(tmp_43),)[0]
            tmp_45 = _aux_id(tmp_44.lower)
            tmp_46 = (tmp_45(),)[0]
            role = tmp_46
        else:
            role = 'object'
        if (_aux_id(rec_ok is None) and (role != 'object',)[0],)[0]:
            for rec in (self.records,)[0]:
                if [(_aux_id(rec['role']) == role,)[0] and [[rec['prims']][0] or _aux_id(rec['icon_shape'])][0]][0]:
                    rec_ok = rec
                    break
        tmp_47 = (rec_ok, role)
        return tmp_47

    def render_icon(self, rec: dict | None, role: str, book, box: tuple[float, float, float, float]) -> list:
        """Bake icon vector geometry into target user-unit box (x, y, w, h)."""
        (x, y, w, h) = box
        tmp_1 = _aux_id(book.min_stroke_units_floor)
        tmp_2 = [book.pt_per_unit_current][0]
        tmp_3 = (max(0.05, tmp_2),)[0]
        tmp_4 = [0.5 / tmp_3][0]
        tmp_5 = (max(0.8, tmp_1, tmp_4),)[0]
        sw = tmp_5
        tmp_6 = [book.role_style][0]
        tmp_7 = (tmp_6(role),)[0]
        tmp_8 = (tmp_7[0],)[0]
        stroke_c = tmp_8
        tmp_9 = [book.role_style][0]
        tmp_10 = (tmp_9(role),)[0]
        tmp_11 = (tmp_10[1],)[0]
        tint_c = tmp_11
        if (_aux_id(rec is not None) and ((rec.get,)[0]('prims'),)[0],)[0]:
            tmp_12 = _aux_id(rec['vb'])
            (vx, vy, vw, vh) = tmp_12
            tmp_13 = (min(w, h),)[0]
            tmp_14 = (tmp_13 * 0.06,)[0]
            pad = tmp_14
            tmp_15 = [2 * pad][0]
            tmp_16 = _aux_id(w - tmp_15)
            tmp_17 = (max(1.0, tmp_16),)[0]
            tmp_18 = [2 * pad][0]
            tmp_19 = _aux_id(h - tmp_18)
            tmp_20 = (max(1.0, tmp_19),)[0]
            tmp_21 = (tmp_17, tmp_20)
            (iw, ih) = tmp_21
            tmp_22 = (max(1e-06, vw),)[0]
            tmp_23 = (iw / tmp_22,)[0]
            sx = tmp_23
            tmp_24 = (max(1e-06, vh),)[0]
            tmp_25 = (ih / tmp_24,)[0]
            sy = tmp_25
            tmp_26 = _aux_id(x + pad)
            tmp_27 = [vx * sx][0]
            tmp_28 = (tmp_26 - tmp_27,)[0]
            tx = tmp_28
            tmp_29 = _aux_id(y + pad)
            tmp_30 = (vy * sy,)[0]
            tmp_31 = (tmp_29 - tmp_30,)[0]
            ty = tmp_31
            tmp_32 = []
            out_els = tmp_32
            for p in [rec['prims']][0]:
                tmp_33 = _aux_id(p['tag'])
                tmp_34 = _aux_id(p['el'])
                tmp_35 = (p['style'],)[0]
                tmp_36 = (tmp_33, tmp_34, tmp_35)
                (t, el, st) = tmp_36
                tmp_37 = _aux_id(([st.get][0]('fill'),)[0] or '')
                tmp_38 = [str(tmp_37)][0]
                tmp_39 = [tmp_38.lower][0]
                tmp_40 = [tmp_39()][0]
                raw_fill = tmp_40
                tmp_41 = _aux_id(raw_fill in ('none', 'transparent'))
                is_open_stroke = tmp_41
                tmp_42 = 'none' if is_open_stroke else tint_c
                tmp_43 = f'{sw:.2f}'
                tmp_44 = {'fill': tmp_42, 'stroke': stroke_c, 'stroke-width': tmp_43, 'stroke-linejoin': 'round', 'stroke-linecap': 'round'}
                attrs = tmp_44
                if (t == 'circle',)[0]:
                    tmp_45 = [el.get][0]
                    tmp_46 = [tmp_45('r')][0]
                    tmp_47 = _aux_id(fnum(tmp_46, 1.0))
                    tmp_48 = _aux_id(min(sx, sy))
                    tmp_49 = _aux_id(tmp_47 * tmp_48)
                    r_scaled = tmp_49
                    if [r_scaled < _aux_id((min(w, h),)[0] * 0.13)][0]:
                        attrs['fill'] = stroke_c
                    tmp_50 = (ET.Element,)[0]
                    tmp_51 = f'{{{SVG_NS}}}circle'
                    tmp_52 = f"{_aux_id([_aux_id(fnum(([el.get][0]('cx'),)[0])) * sx][0] + tx):.2f}"
                    tmp_53 = f"{((_aux_id(fnum(([el.get][0]('cy'),)[0])) * sy,)[0] + ty,)[0]:.2f}"
                    tmp_54 = f'{r_scaled:.2f}'
                    tmp_55 = {'cx': tmp_52, 'cy': tmp_53, 'r': tmp_54, **attrs}
                    tmp_56 = (tmp_50(tmp_51, tmp_55),)[0]
                    el2 = tmp_56
                    [[out_els.append][0](el2)][0]
                elif [t == 'ellipse'][0]:
                    tmp_57 = (ET.Element,)[0]
                    tmp_58 = f'{{{SVG_NS}}}ellipse'
                    tmp_59 = f"{_aux_id([_aux_id(fnum(([el.get][0]('cx'),)[0])) * sx][0] + tx):.2f}"
                    tmp_60 = f"{((_aux_id(fnum(([el.get][0]('cy'),)[0])) * sy,)[0] + ty,)[0]:.2f}"
                    tmp_61 = f"{((fnum([[el.get][0]('rx')][0]),)[0] * sx,)[0]:.2f}"
                    tmp_62 = f"{_aux_id(_aux_id(fnum([[el.get][0]('ry')][0])) * sy):.2f}"
                    tmp_63 = {'cx': tmp_59, 'cy': tmp_60, 'rx': tmp_61, 'ry': tmp_62, **attrs}
                    tmp_64 = [tmp_57(tmp_58, tmp_63)][0]
                    el2 = tmp_64
                    [[out_els.append][0](el2)][0]
                elif _aux_id(t == 'rect'):
                    tmp_65 = (ET.Element,)[0]
                    tmp_66 = f'{{{SVG_NS}}}rect'
                    tmp_67 = f"{(((fnum(([el.get][0]('x'),)[0]),)[0] * sx,)[0] + tx,)[0]:.2f}"
                    tmp_68 = f"{_aux_id(_aux_id(_aux_id(fnum([[el.get][0]('y')][0])) * sy) + ty):.2f}"
                    tmp_69 = f"{[max(0.5, _aux_id((fnum([[el.get][0]('width')][0]),)[0] * sx))][0]:.2f}"
                    tmp_70 = f"{[max(0.5, [[fnum([[el.get][0]('height')][0])][0] * sy][0])][0]:.2f}"
                    tmp_71 = f"{((fnum([[el.get][0]('rx')][0], 0.0),)[0] * _aux_id(min(sx, sy)),)[0]:.2f}"
                    tmp_72 = {'x': tmp_67, 'y': tmp_68, 'width': tmp_69, 'height': tmp_70, 'rx': tmp_71, **attrs}
                    tmp_73 = _aux_id(tmp_65(tmp_66, tmp_72))
                    el2 = tmp_73
                    [[out_els.append][0](el2)][0]
                elif (t == 'line',)[0]:
                    tmp_74 = (ET.Element,)[0]
                    tmp_75 = f'{{{SVG_NS}}}line'
                    tmp_76 = f"{(([fnum(_aux_id([el.get][0]('x1')))][0] * sx,)[0] + tx,)[0]:.2f}"
                    tmp_77 = f"{[((fnum(_aux_id([el.get][0]('y1'))),)[0] * sy,)[0] + ty][0]:.2f}"
                    tmp_78 = f"{[_aux_id([fnum(([el.get][0]('x2'),)[0])][0] * sx) + tx][0]:.2f}"
                    tmp_79 = f"{((_aux_id(fnum(([el.get][0]('y2'),)[0])) * sy,)[0] + ty,)[0]:.2f}"
                    tmp_80 = {'x1': tmp_76, 'y1': tmp_77, 'x2': tmp_78, 'y2': tmp_79, **attrs}
                    tmp_81 = [tmp_74(tmp_75, tmp_80)][0]
                    el2 = tmp_81
                    _aux_id((el2.set,)[0]('fill', 'none'))
                    [[out_els.append][0](el2)][0]
                elif (t in ('polygon', 'polyline'),)[0]:
                    tmp_82 = [_aux_id(float(v)) for v in [(_NUMS.findall,)[0]([([el.get][0]('points'),)[0] or ''][0])][0]]
                    nums = tmp_82
                    tmp_83 = []
                    pts = tmp_83
                    for k in (range(0, _aux_id((len(nums),)[0] - 1), 2),)[0]:
                        ((pts.append,)[0](f'{([(nums[k],)[0] * sx][0] + tx,)[0]:.2f},{(_aux_id(_aux_id(nums[(k + 1,)[0]]) * sy) + ty,)[0]:.2f}'),)[0]
                    if ((len(pts),)[0] >= 2,)[0]:
                        tmp_84 = (ET.Element,)[0]
                        tmp_85 = f"{{{SVG_NS}}}{('polygon' if (t == 'polygon',)[0] else 'polyline')}"
                        tmp_86 = (' '.join,)[0]
                        tmp_87 = [tmp_86(pts)][0]
                        tmp_88 = {'points': tmp_87, **attrs}
                        tmp_89 = (tmp_84(tmp_85, tmp_88),)[0]
                        el2 = tmp_89
                        if _aux_id(t == 'polyline'):
                            _aux_id((el2.set,)[0]('fill', 'none'))
                        [[out_els.append][0](el2)][0]
                elif (t == 'path',)[0]:
                    tmp_90 = _aux_id(([el.get][0]('d'),)[0] or '')
                    tmp_91 = (transform_path(tmp_90, sx, sy, tx, ty),)[0]
                    d2 = tmp_91
                    if d2:
                        tmp_92 = (ET.Element,)[0]
                        tmp_93 = f'{{{SVG_NS}}}path'
                        tmp_94 = {'d': d2, **attrs}
                        tmp_95 = (tmp_92(tmp_93, tmp_94),)[0]
                        p2 = tmp_95
                        if _aux_id('z' not in [(d2.lower,)[0]()][0]):
                            [[p2.set][0]('fill', 'none')][0]
                        _aux_id([out_els.append][0](p2))
            if out_els:
                return out_els
        tmp_96 = ((((rec.get,)[0]('icon_shape'),)[0] if rec else None) or ((book.icon_for_role,)[0](role),)[0],)[0]
        shape = tmp_96
        tmp_97 = _aux_id(_bake_builtin(shape, x, y, w, h, stroke_c, tint_c, sw))
        return tmp_97
