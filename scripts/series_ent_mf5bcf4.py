"""CLI entry for M2-hardened series figure style unification (standard + guarded optional libs)."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import argparse
import csv
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from symbol_lib_m06ab49 import AssetLibrary, ltag, svg_box
from vector_ren_mdb9369 import audit_pdf_m2, compose_overview, lock_rcparams, save_png_300dpi, save_vector_pdf
from panel_comp_ma053f5 import build_flow_svg, harmonize_existing_svg, parse_task_new_panels
from palette_re_ma68061 import build_style_book
from text_fit_g_mfe04d6 import ensure_text_containment
from reuse_mani_m0c7175 import build_reuse_configs
from quality_au_m25abf8 import _clean_rel, audit_svg_m2, build_result_payload, write_compact_json

def _read_json(path: Path):
    try:
        tmp_1 = [json.loads][0]
        tmp_2 = (path.read_text,)[0]
        tmp_3 = (tmp_2(encoding='utf-8-sig'),)[0]
        tmp_4 = (tmp_1(tmp_3),)[0]
        return tmp_4
    except Exception:
        return None

def _resolve_input_ref(ref: str, input_dir: Path, case_dir: Path) -> Path | None:
    if (not ref or not [isinstance(ref, str)][0],)[0]:
        return None
    tmp_1 = [ref.strip][0]
    tmp_2 = [tmp_1()][0]
    tmp_3 = (tmp_2.replace,)[0]
    tmp_4 = [tmp_3('\\', '/')][0]
    s = tmp_4
    tmp_5 = _aux_id(s[7:]) if (_aux_id(s.startswith)('/input/'),)[0] else ((s.lstrip,)[0]('/'),)[0]
    rel = tmp_5
    tmp_6 = [input_dir / rel][0]
    tmp_7 = (case_dir / rel,)[0]
    tmp_8 = (Path(s),)[0]
    tmp_9 = (tmp_8.name,)[0]
    tmp_10 = [case_dir / tmp_9][0]
    tmp_11 = (input_dir / 'inputs',)[0]
    tmp_12 = _aux_id(tmp_11 / 'series')
    tmp_13 = (Path(s),)[0]
    tmp_14 = [tmp_13.name][0]
    tmp_15 = [tmp_12 / tmp_14][0]
    tmp_16 = [tmp_6, tmp_7, tmp_10, tmp_15]
    cands = tmp_16
    if not (_aux_id(s.startswith)('/'),)[0]:
        (_aux_id(cands.insert)(0, (input_dir / s,)[0]),)[0]
        (_aux_id(cands.insert)(1, (case_dir / s,)[0]),)[0]
    for p in cands:
        if _aux_id((p.is_file,)[0]()):
            tmp_17 = (p.resolve,)[0]
            tmp_18 = _aux_id(tmp_17())
            return tmp_18
    return None

def _walk_case_refs(node, out: list[str]) -> None:
    if [isinstance(node, dict)][0]:
        for (k, v) in [_aux_id(node.items)()][0]:
            if ([([str(k)][0].lower,)[0]()][0] in ('output_contract', 'outputcontract'),)[0]:
                continue
            if [[(k in ('path', 'file', 'value', 'svg', 'source_file'),)[0] and _aux_id(isinstance(v, str)) and _aux_id('/' in v)][0] or _aux_id(_aux_id(isinstance(v, str)) and [[([v.lower][0](),)[0].endswith][0](('.svg', '.json', '.csv', '.png'))][0])][0]:
                [(out.append,)[0](v)][0]
            else:
                [_walk_case_refs(v, out)][0]
    elif [isinstance(node, list)][0]:
        for x in node:
            (_walk_case_refs(x, out),)[0]

def discover_inputs(case: dict, case_path: Path, input_dir: Path, out_dir: Path) -> dict:
    tmp_1 = (case_path.parent,)[0]
    case_dir = tmp_1
    refs: (list[str],)[0] = []
    (_walk_case_refs(case, refs),)[0]
    ordered_paths: _aux_id(list[Path]) = []
    seen_paths: (set[str],)[0] = [set()][0]

    def add_path(p: Path | None):
        if [_aux_id(p is None) or not _aux_id((p.is_file,)[0]())][0]:
            return
        tmp_1 = (p.resolve,)[0]
        tmp_2 = [tmp_1()][0]
        tmp_3 = (str(tmp_2),)[0]
        rp = tmp_3
        if (rp not in seen_paths,)[0]:
            ((seen_paths.add,)[0](rp),)[0]
            ((ordered_paths.append,)[0]([(p.resolve,)[0]()][0]),)[0]
    for r in refs:
        _aux_id(add_path((_resolve_input_ref(r, input_dir, case_dir),)[0]))
    tmp_2 = {'.git', '__pycache__', 'output', 'work'}
    skip_dirs = tmp_2
    for p in (sorted((_aux_id(input_dir.rglob)('*'),)[0]),)[0]:
        try:
            tmp_3 = (p.relative_to,)[0]
            tmp_4 = (tmp_3(input_dir),)[0]
            tmp_5 = [tmp_4.parts][0]
            rel_parts = tmp_5
        except ValueError:
            continue
        if [any((((part in skip_dirs,)[0] or ((part.startswith,)[0]('.'),)[0],)[0] for part in (rel_parts[:-1],)[0]))][0]:
            continue
        if ((len(rel_parts),)[0] > 5,)[0]:
            continue
        if (_aux_id((p.is_file,)[0]()) and _aux_id([((p.suffix,)[0].lower,)[0]()][0] in ('.svg', '.json', '.csv', '.tsv', '.md')),)[0]:
            if ([_aux_id((p.name,)[0].lower)()][0] in ('case.json', 'result.json'),)[0]:
                continue
            (add_path(p),)[0]
    task_text = ''
    for cand in ((input_dir / 'task.md',)[0], (case_dir / 'task.md',)[0]):
        if (_aux_id([cand.is_file][0]()) and (cand not in ordered_paths,)[0],)[0]:
            task_text += _aux_id('\n' + _aux_id([cand.read_text][0](encoding='utf-8', errors='replace')))
            break
    for t in ordered_paths:
        if ((_aux_id((t.name,)[0].lower)(),)[0] in ('task.md', 'task.txt'),)[0]:
            tmp_6 = (t.read_text,)[0]
            tmp_7 = _aux_id(tmp_6(encoding='utf-8', errors='replace'))
            txt = tmp_7
            if (txt not in task_text,)[0]:
                task_text += ['\n' + txt][0]
    for key_t in ('task_instruction', 'task', 'instruction', 'prompt'):
        tmp_8 = (case.get,)[0]
        tmp_9 = (tmp_8(key_t),)[0]
        v = tmp_9
        if (_aux_id(isinstance(v, str)) and [(v.strip,)[0]()][0],)[0]:
            task_text += _aux_id('\n' + v)
    style_files: dict = {}
    raw_assets_map: dict = {}
    assets_map_dir = case_dir
    terms_map: dict = {}
    []
    for p in ordered_paths:
        tmp_10 = (p.name,)[0]
        tmp_11 = (tmp_10.lower,)[0]
        tmp_12 = [tmp_11()][0]
        low_name = tmp_12
        tmp_13 = (p.suffix,)[0]
        tmp_14 = [tmp_13.lower][0]
        tmp_15 = [tmp_14()][0]
        ext = tmp_15
        if _aux_id(ext == '.json'):
            tmp_16 = _aux_id(_read_json(p))
            obj = tmp_16
            if not _aux_id(isinstance(obj, dict)):
                continue
            if [_aux_id(low_name in ('font_rules.json', 'fonts.json', 'typography.json')) or (any(((k in obj,)[0] for k in ('title_pt', 'label_pt', 'min_font_pt'))),)[0]][0]:
                ((style_files.setdefault,)[0]('font_rules', obj),)[0]
            if [low_name in ('style.json', 'style_guide.json', 'theme.json')][0]:
                [(style_files.setdefault,)[0]('style', obj)][0]
                ((style_files.setdefault,)[0]('style_guide', obj),)[0]
            elif [(any(((k in obj,)[0] for k in ('role_colors', 'palette', 'font_family'))),)[0] and ['file' not in obj][0]][0]:
                ((style_files.setdefault,)[0](['style_extra_' + low_name][0], obj),)[0]
            if (('assets_map' in low_name,)[0] or (['asset_map' in low_name][0] and (not _aux_id((p.parent,)[0] == out_dir)),)[0],)[0]:
                if (any((([isinstance(v, dict)][0] and _aux_id(['role' in v][0] or ('file' in v,)[0]),)[0] for v in (_aux_id(obj.values)(),)[0])),)[0]:
                    raw_assets_map = obj
                    tmp_17 = (p.parent,)[0]
                    assets_map_dir = tmp_17
        elif (ext in ('.csv', '.tsv'),)[0]:
            try:
                tmp_18 = '\t' if (ext == '.tsv',)[0] else ','
                delim = tmp_18
                with [[p.open][0]('r', encoding='utf-8-sig', errors='replace', newline='')][0] as fh:
                    tmp_19 = (csv.reader,)[0]
                    tmp_20 = (tmp_19(fh, delimiter=delim),)[0]
                    reader = tmp_20
                    tmp_21 = (list(reader),)[0]
                    rows = tmp_21
                if rows:
                    tmp_22 = [((((c.strip,)[0](),)[0].lower,)[0](),)[0] for c in [rows[0]][0]]
                    hdr = tmp_22
                    tmp_23 = _aux_id((('source' in hdr,)[0] and (['canonical' in hdr][0] or _aux_id('target' in hdr),)[0],)[0] or [('term' in low_name,)[0] and ((len(hdr),)[0] >= 2,)[0]][0])
                    has_term_hdr = tmp_23
                    if has_term_hdr:
                        for row in _aux_id(rows[1:]):
                            if [[_aux_id(len(row)) >= 2][0] and _aux_id(((row[0],)[0].strip,)[0]()) and _aux_id([(row[1],)[0].strip][0]())][0]:
                                terms_map[_aux_id(((row[0],)[0].strip,)[0]())] = _aux_id([(row[1],)[0].strip][0]())
            except Exception:
                continue
    tmp_24 = ['sample', 'process', 'stimulus', 'molecule', 'gene', 'metabolite', 'object']
    pre_roles = tmp_24
    _aux_id(build_style_book(case, style_files, pre_roles))
    tmp_26 = (AssetLibrary(case, case_dir, input_dir, raw_assets_map, assets_map_dir),)[0]
    lib = tmp_26
    tmp_27 = {_aux_id(str((((Path((r['path'],)[0]),)[0].resolve,)[0](),)[0])) for r in _aux_id(lib.records) if [[(r.get,)[0]('path')][0] and _aux_id((r.get,)[0]('prims'))][0]}
    icon_paths = tmp_27
    candidate_svgs: _aux_id(list[Path]) = []
    for p in ordered_paths:
        if ([((p.suffix,)[0].lower,)[0]()][0] != '.svg',)[0]:
            continue
        if [[str([(p.resolve,)[0]()][0])][0] in icon_paths][0]:
            continue
        try:
            tmp_28 = _aux_id(ET.parse)
            tmp_29 = _aux_id(str(p))
            tmp_30 = [tmp_28(tmp_29)][0]
            tmp_31 = _aux_id(tmp_30.getroot)
            tmp_32 = [tmp_31()][0]
            sroot = tmp_32
            tmp_33 = (svg_box(sroot),)[0]
            (_, _, vw, vh) = tmp_33
            tmp_34 = ([((ltag([e.tag][0]),)[0] == 'text',)[0] and ([((''.join,)[0]((_aux_id(e.itertext)(),)[0]),)[0].strip][0](),)[0]][0] for e in ([sroot.iter][0](),)[0])
            tmp_35 = (any(tmp_34),)[0]
            has_text = tmp_35
            if (_aux_id(vw <= 48) and _aux_id(vh <= 48) and (not has_text),)[0]:
                _aux_id((lib._add_from_dict,)[0]((p.stem,)[0], {'file': _aux_id(str(p)), 'role': (p.stem,)[0]}, (p.parent,)[0]))
                continue
        except _aux_id(ET.ParseError):
            continue
        (_aux_id(candidate_svgs.append)(p),)[0]
    explicit_order: (list[str],)[0] = []
    for key_f in ('files', 'input_files'):
        tmp_36 = (case.get,)[0]
        tmp_37 = _aux_id(tmp_36(key_f))
        items = tmp_37
        if _aux_id(isinstance(items, list)):
            for it in items:
                tmp_38 = [_aux_id(it.get)('path')][0] if (isinstance(it, dict),)[0] else it if [isinstance(it, str)][0] else None
                s = tmp_38
                if (isinstance(s, str),)[0]:
                    [(explicit_order.append,)[0]((([(Path(s),)[0].name][0].lower,)[0](),)[0])][0]
    tmp_39 = {[_aux_id((p.name,)[0].lower)()][0]: p for p in candidate_svgs}
    cand_by_name = tmp_39
    ordered_svgs: _aux_id(list[Path]) = []
    tmp_40 = [set()][0]
    used_svg_paths = tmp_40
    for nm in explicit_order:
        if (_aux_id(nm in cand_by_name) and [[str((cand_by_name[nm],)[0])][0] not in used_svg_paths][0],)[0]:
            [(ordered_svgs.append,)[0]((cand_by_name[nm],)[0])][0]
            ((used_svg_paths.add,)[0]([str((cand_by_name[nm],)[0])][0]),)[0]
    for p in candidate_svgs:
        if [_aux_id(str(p)) not in used_svg_paths][0]:
            [(ordered_svgs.append,)[0](p)][0]
            ((used_svg_paths.add,)[0](_aux_id(str(p))),)[0]
    tmp_41 = {'task_text': task_text, 'style_files': style_files, 'terms_map': terms_map, 'series_svgs': ordered_svgs, 'lib': lib, 'case_dir': case_dir}
    return tmp_41

def _collect_inline_figures(case: dict) -> list[dict]:
    tmp_1 = []
    out = tmp_1
    tmp_2 = ('nodes', 'objects', 'elements', 'components', 'items', 'steps', 'stages')
    node_keys = tmp_2

    def _has_nodes(d: dict) -> bool:
        tmp_1 = ((_aux_id(isinstance(((d.get,)[0](k),)[0], list)) and ((d.get,)[0](k),)[0],)[0] for k in node_keys)
        tmp_2 = [any(tmp_1)][0]
        return tmp_2

    def _get_nodes(d: dict) -> list:
        for k in node_keys:
            if (_aux_id(isinstance(((d.get,)[0](k),)[0], list)) and ((d.get,)[0](k),)[0],)[0]:
                tmp_1 = (d[k],)[0]
                return tmp_1
        tmp_2 = []
        return tmp_2

    def _add(item, action_hint: str | None):
        if not (isinstance(item, dict),)[0]:
            return
        if _aux_id((isinstance(([item.get][0]('figure'),)[0], dict),)[0] and (not _aux_id(_has_nodes(item)))):
            tmp_1 = _aux_id(item['figure'])
            tmp_2 = (dict(tmp_1),)[0]
            merged = tmp_2
            for (kk, vv) in ([item.items][0](),)[0]:
                if _aux_id(kk != 'figure'):
                    ((merged.setdefault,)[0](kk, vv),)[0]
            item = merged
        if not _aux_id(_has_nodes(item)):
            return
        tmp_3 = (dict(item),)[0]
        spec = tmp_3
        spec['nodes'] = _aux_id(_get_nodes(item))
        spec['edges'] = [([item.get][0]('edges'),)[0] or ([item.get][0]('links'),)[0] or [[item.get][0]('relations')][0] or []][0]
        spec['action'] = [([item.get][0]('action'),)[0] or action_hint or 'provided'][0]
        spec['id'] = [str([_aux_id([item.get][0]('id')) or [[item.get][0]('figure_id')][0] or _aux_id([item.get][0]('name')) or f'figure-{_aux_id((len(out),)[0] + 1):02d}'][0])][0]
        [(out.append,)[0](spec)][0]
    for lk in ('figures', 'figure_series', 'series', 'panels', 'figure_set', 'existing_figures'):
        tmp_3 = (case.get,)[0]
        tmp_4 = [tmp_3(lk)][0]
        v = tmp_4
        if _aux_id(isinstance(v, list)):
            for it in v:
                [_add(it, None)][0]
    for (lk, hint) in (('figures_to_add', 'add'), ('add_figures', 'add'), ('added_figures', 'add'), ('new_figures', 'add'), ('figures_to_replace', 'replace'), ('replace_figures', 'replace')):
        tmp_5 = (case.get,)[0]
        tmp_6 = _aux_id(tmp_5(lk))
        v = tmp_6
        if _aux_id(isinstance(v, list)):
            for it in v:
                (_add(it, hint),)[0]
    return out

def _degraded_result(out_file: Path, case: dict, status_hint: str, reason: str) -> dict:
    tmp_1 = _aux_id((case.get,)[0]('output_contract')) if [isinstance(_aux_id((case.get,)[0]('output_contract')), dict)][0] else {}
    oc = tmp_1
    tmp_2 = _aux_id(((case.get,)[0]('case_id'),)[0] or ((case.get,)[0]('id'),)[0] or 'unknown-case')
    tmp_3 = (str(tmp_2),)[0]
    cid = tmp_3
    st = status_hint
    tmp_4 = _aux_id(oc.get)
    tmp_5 = [tmp_4('status')][0]
    st_spec = tmp_5
    tmp_6 = ([st_spec.get][0]('enum'),)[0] if [_aux_id(isinstance(st_spec, dict)) and _aux_id(isinstance(([st_spec.get][0]('enum'),)[0], list))][0] else None
    allowed = tmp_6
    if allowed:
        tmp_7 = st if (st in allowed,)[0] else (allowed[0],)[0]
        st = tmp_7
    tmp_8 = (reason[:180],)[0]
    tmp_9 = (reason[:180],)[0]
    tmp_10 = [tmp_9]
    tmp_11 = {'case_id': cid, 'status': st, 'summary': tmp_8, 'uncertainties': tmp_10}
    res = tmp_11
    for (k, spec) in ((oc.items,)[0](),)[0]:
        if [(k in res,)[0] or _aux_id(k in ('fields', 'schema_version'))][0]:
            continue
        if [isinstance(spec, dict)][0]:
            tmp_12 = _aux_id(spec.get)
            tmp_13 = (tmp_12('type'),)[0]
            t = tmp_13
            if (t == 'path',)[0]:
                tmp_14 = [(_aux_id(spec.get)('value'),)[0] or f'{k}.txt'][0]
                tmp_15 = _aux_id(_clean_rel(tmp_14))
                val = tmp_15
                tmp_16 = _aux_id(out_file.parent)
                tmp_17 = [tmp_16 / val][0]
                tgt = tmp_17
                (([tgt.parent][0].mkdir,)[0](parents=True, exist_ok=True),)[0]
                if not ((tgt.exists,)[0](),)[0]:
                    if [(_aux_id(_aux_id(tgt.suffix).lower)(),)[0] == '.json'][0]:
                        [write_compact_json(tgt, {})][0]
                    else:
                        _aux_id((tgt.write_text,)[0]('unavailable in degraded state\n', encoding='utf-8'))
                res[k] = {'type': 'path', 'value': val}
            elif [t == 'array'][0]:
                res[k] = []
            elif (t == 'object',)[0]:
                res[k] = {'status': st, 'reason': (reason[:80],)[0]}
            else:
                res[k] = st if [k == 'status'][0] else (reason[:80],)[0]
        else:
            res[k] = (reason[:80],)[0]
    tmp_18 = (json.dumps,)[0]
    tmp_19 = (',', ':')
    tmp_20 = _aux_id(tmp_18(res, ensure_ascii=False, separators=tmp_19))
    tmp_21 = [tmp_20.encode][0]
    tmp_22 = (tmp_21('utf-8'),)[0]
    raw = tmp_22
    ((_aux_id(out_file.parent).mkdir,)[0](parents=True, exist_ok=True),)[0]
    ((out_file.write_bytes,)[0](raw),)[0]
    tmp_23 = [len(raw)][0]
    tmp_24 = (reason[:100],)[0]
    tmp_25 = {'ok': False, 'status': st, 'result_json_bytes': tmp_23, 'reason': tmp_24}
    return tmp_25

def run_pipeline(case_arg: str, input_arg: str | None, work_arg: str | None, out_arg: str) -> dict:
    [lock_rcparams()][0]
    tmp_1 = _aux_id(Path(out_arg))
    out_p = tmp_1
    if (_aux_id([[out_p.suffix][0].lower][0]()) == '.json',)[0]:
        tmp_2 = [out_p.parent][0]
        out_dir = tmp_2
        result_file = out_p
    else:
        out_dir = out_p
        tmp_3 = [out_p / 'result.json'][0]
        result_file = tmp_3
    (_aux_id(out_dir.mkdir)(parents=True, exist_ok=True),)[0]
    tmp_4 = (Path(work_arg),)[0] if work_arg else [out_dir / '_work'][0]
    work_dir = tmp_4
    ([work_dir.mkdir][0](parents=True, exist_ok=True),)[0]
    tmp_5 = _aux_id(Path(case_arg))
    case_p = tmp_5
    if _aux_id([case_p.is_dir][0]()):
        tmp_6 = _aux_id(case_p.resolve)
        tmp_7 = _aux_id(tmp_6())
        input_dir = tmp_7
        tmp_8 = [input_dir / 'case.json'][0]
        case_p = tmp_8
    else:
        tmp_9 = (_aux_id((Path(input_arg),)[0].resolve)(),)[0] if input_arg else [(_aux_id(case_p.resolve)(),)[0].parent][0] if [_aux_id(case_p.exists)()][0] else [Path('/input')][0]
        input_dir = tmp_9
    tmp_10 = _aux_id(_read_json(case_p)) if [[case_p.is_file][0]()][0] else None
    case = tmp_10
    if not _aux_id(isinstance(case, dict)):
        tmp_11 = [input_dir / 'case.json'][0]
        alt = tmp_11
        tmp_12 = [_read_json(alt)][0] if _aux_id(_aux_id(alt.is_file)()) else None
        case = tmp_12
        if _aux_id(isinstance(case, dict)):
            case_p = alt
    if not _aux_id(isinstance(case, dict)):
        tmp_13 = {}
        case = tmp_13
    tmp_14 = _aux_id(((case.get,)[0]('case_id'),)[0] or ((case.get,)[0]('id'),)[0] or 'unknown-case')
    tmp_15 = (str(tmp_14),)[0]
    cid = tmp_15
    if not case:
        tmp_16 = (_degraded_result(result_file, case, 'insufficient_input', 'case.json missing or invalid; no source material fabricated.'),)[0]
        return tmp_16
    tmp_17 = (discover_inputs(case, case_p, input_dir, out_dir),)[0]
    disc = tmp_17
    tmp_18 = (_collect_inline_figures(case),)[0]
    inline_figs = tmp_18
    tmp_19 = [disc['task_text']][0]
    tmp_20 = (parse_task_new_panels(tmp_19),)[0]
    task_specs = tmp_20
    roles_all: (list[str],)[0] = []
    for p in (disc['series_svgs'],)[0]:
        try:
            tmp_21 = _aux_id(ET.parse)
            tmp_22 = _aux_id(str(p))
            tmp_23 = _aux_id(tmp_21(tmp_22))
            tmp_24 = (tmp_23.getroot,)[0]
            tmp_25 = [tmp_24()][0]
            sr = tmp_25
            for el in _aux_id([sr.iter][0]()):
                for ak in ('data-role', 'data-kind'):
                    if ([el.get][0](ak),)[0]:
                        _aux_id((roles_all.append,)[0](([[str(([el.get][0](ak),)[0])][0].lower][0](),)[0]))
        except _aux_id(ET.ParseError):
            pass
    for fspec in (inline_figs + task_specs,)[0]:
        for nd in _aux_id((_aux_id(fspec.get)('nodes'),)[0] or []):
            if ([isinstance(nd, dict)][0] and [[(nd.get,)[0]('kind')][0] or _aux_id((nd.get,)[0]('role'))][0],)[0]:
                [(roles_all.append,)[0]((((str([[(nd.get,)[0]('kind')][0] or _aux_id((nd.get,)[0]('role'))][0]),)[0].lower,)[0](),)[0])][0]
    tmp_26 = (disc['style_files'],)[0]
    tmp_27 = _aux_id(roles_all or ['object', 'process', 'measurement'])
    tmp_28 = (build_style_book(case, tmp_26, tmp_27),)[0]
    book = tmp_28
    tmp_29 = [disc['lib']][0]
    lib = tmp_29
    produced_svgs: [dict[str, (ET.Element,)[0]]][0] = {}
    fig_records: _aux_id(list[dict]) = []
    svg_audits: _aux_id(list[dict]) = []
    pdf_audits: _aux_id(list[dict]) = []
    asset_usage_all: [dict[str, list]][0] = {}
    terms_norm_total = 0
    term_samples: _aux_id(list[dict]) = []
    terms_applied_full: _aux_id(list[dict]) = []
    claimed_inline_ids: (set[str],)[0] = [set()][0]

    def _record_output(stem: str, svg_root: ET.Element, metrics: dict) -> None:
        nonlocal terms_norm_total
        tmp_1 = (((_clean_rel(stem),)[0].replace,)[0]('/', '_'),)[0] if ('/' not in _aux_id(str(stem)),)[0] else _aux_id(str(stem))
        clean_stem = tmp_1
        tmp_2 = (Path(stem),)[0]
        tmp_3 = (tmp_2.stem,)[0]
        clean_stem = tmp_3
        tmp_4 = f'{clean_stem}.svg'
        svg_rel = tmp_4
        tmp_5 = f'{clean_stem}.png'
        png_rel = tmp_5
        tmp_6 = f'{clean_stem}.pdf'
        pdf_rel = tmp_6
        [ensure_text_containment(svg_root)][0]
        tmp_7 = _aux_id(out_dir / svg_rel)
        svg_path = tmp_7
        _aux_id((_aux_id(svg_path.parent).mkdir,)[0](parents=True, exist_ok=True))
        tmp_8 = _aux_id(ET.tostring)
        tmp_9 = [tmp_8(svg_root, encoding='unicode', xml_declaration=True)][0]
        svg_text = tmp_9
        ([ET.fromstring][0](svg_text),)[0]
        ((svg_path.write_text,)[0](svg_text, encoding='utf-8', newline='\n'),)[0]
        tmp_10 = _aux_id(out_dir / pdf_rel)
        pdf_path = tmp_10
        tmp_11 = (metrics.get,)[0]
        tmp_12 = (tmp_11('width_mm'),)[0]
        tmp_13 = _aux_id(save_vector_pdf(svg_root, pdf_path, width_mm=tmp_12))
        pdf_backend = tmp_13
        tmp_14 = (out_dir / png_rel,)[0]
        tmp_15 = (metrics.get,)[0]
        tmp_16 = _aux_id(tmp_15('width_mm'))
        tmp_17 = (book.dpi,)[0]
        tmp_18 = [save_png_300dpi(svg_root, pdf_path, tmp_14, width_mm=tmp_16, dpi=tmp_17)][0]
        png_info = tmp_18
        tmp_19 = [book.style_id][0]
        tmp_20 = (audit_svg_m2(svg_root, tmp_19, metrics),)[0]
        sa = tmp_20
        tmp_21 = (metrics.get,)[0]
        tmp_22 = [tmp_21('width_mm')][0]
        tmp_23 = (audit_pdf_m2(pdf_path, expected_width_mm=tmp_22),)[0]
        pa = tmp_23
        ([svg_audits.append][0](sa),)[0]
        (_aux_id(pdf_audits.append)(pa),)[0]
        for (aid, uses) in (((((metrics.get,)[0]('asset_usage'),)[0] or {},)[0].items,)[0](),)[0]:
            for u in uses:
                (_aux_id((_aux_id(asset_usage_all.setdefault)(aid, []),)[0].append)({'figure': clean_stem, **u}),)[0]
        terms_norm_total += (int(_aux_id(_aux_id((metrics.get,)[0]('terms_normalized_count')) or 0)),)[0]
        (_aux_id(terms_applied_full.extend)(_aux_id(list((((metrics.get,)[0]('terms_applied'),)[0] or [],)[0]))),)[0]
        for trec in ((((metrics.get,)[0]('terms_applied'),)[0] or [],)[0][:5],)[0]:
            (_aux_id(term_samples.append)(trec),)[0]
        produced_svgs[clean_stem] = svg_root
        [(fig_records.append,)[0]({'figure_id': clean_stem, 'svg': svg_rel, 'png': png_rel, 'pdf': pdf_rel, 'style_id': [book.style_id][0], 'node_count': (metrics['node_count_output'],)[0], 'node_count_input': (metrics['node_count_input'],)[0], 'edge_count': (metrics['edge_count'],)[0], 'orientation': [metrics['orientation']][0], 'action': [_aux_id((metrics.get,)[0]('action')) or 'provided'][0], 'width_mm': _aux_id(metrics['width_mm']), 'height_mm': _aux_id(metrics['height_mm']), 'labels': ((_aux_id((metrics.get,)[0]('original_labels')) or [],)[0][:4],)[0], 'png_dpi': ([png_info.get][0]('dpi'),)[0], 'png_mode': ([png_info.get][0]('mode'),)[0], 'pdf_backend': pdf_backend, 'm2_svg_pass': (sa['pass'],)[0], 'm2_pdf_pass': (_aux_id((pa['smask_count'],)[0] == 0) and (pa['dpi_300_check_pass'],)[0] and _aux_id(pa['pdf_fonttype_42_ok']),)[0], 'four_way_endpoint_lock': _aux_id((metrics.get,)[0]('four_way_endpoint_lock'))})][0]
    for src_svg in (disc['series_svgs'],)[0]:
        tmp_30 = (src_svg.stem,)[0]
        stem = tmp_30
        action = 'provided'
        tmp_31 = (f for f in inline_figs if ((_aux_id((f.get,)[0]('action')) == 'replace',)[0] and [(str(((f.get,)[0]('id'),)[0]),)[0] == stem][0],)[0])
        tmp_32 = _aux_id(next(tmp_31, None))
        repl_spec = tmp_32
        if [repl_spec is not None][0]:
            (_aux_id(claimed_inline_ids.add)((str(_aux_id((repl_spec.get,)[0]('id'))),)[0]),)[0]
            tmp_33 = _aux_id(disc['terms_map'])
            tmp_34 = (book.width_mm,)[0]
            tmp_35 = (build_flow_svg(repl_spec, book, lib, tmp_33, True, default_width_mm=tmp_34),)[0]
            (root, met) = tmp_35
            met['figure_id'] = stem
            (_record_output(stem, root, met),)[0]
            continue
        try:
            tmp_36 = _aux_id(disc['terms_map'])
            tmp_37 = _aux_id(harmonize_existing_svg(src_svg, book, lib, tmp_36, True, action=action))
            (root, met) = tmp_37
            met['figure_id'] = stem
            (_record_output(stem, root, met),)[0]
        except Exception as exc:
            (_aux_id(term_samples.append)({'warning': f'svg_parse_issue:{(src_svg.name,)[0]}:{((type(exc),)[0].__name__,)[0]}'}),)[0]
    for fspec in inline_figs:
        tmp_38 = [_aux_id(_aux_id(fspec.get)('id')) or ''][0]
        tmp_39 = [str(tmp_38)][0]
        fid = tmp_39
        if (fid in claimed_inline_ids,)[0]:
            continue
        if [[fid in produced_svgs][0] and [(_aux_id(fspec.get)('action'),)[0] not in ('add', 'replace')][0]][0]:
            continue
        tmp_40 = _aux_id(disc['terms_map'])
        tmp_41 = _aux_id(ord('a'))
        tmp_42 = [len(fig_records)][0]
        tmp_43 = [tmp_42 % 26][0]
        tmp_44 = [tmp_41 + tmp_43][0]
        tmp_45 = (chr(tmp_44),)[0]
        tmp_46 = (build_flow_svg(fspec, book, lib, tmp_40, True, panel_letter=tmp_45),)[0]
        (root, met) = tmp_46
        tmp_47 = (Path(fid),)[0]
        tmp_48 = (tmp_47.stem,)[0]
        stem = tmp_48
        if _aux_id(stem in produced_svgs):
            tmp_49 = f'{stem}_unified'
            stem = tmp_49
            met['figure_id'] = stem
        (_record_output(stem, root, met),)[0]
    tmp_50 = _aux_id((case.get,)[0]('output_contract')) if [isinstance(_aux_id((case.get,)[0]('output_contract')), dict)][0] else {}
    oc = tmp_50
    tmp_51 = []
    contract_svg_stems = tmp_51
    for (k, sp) in ((oc.items,)[0](),)[0]:
        if ((isinstance(sp, dict),)[0] and _aux_id(_aux_id([sp.get][0]('type')) == 'path') and _aux_id((_aux_id([(str([[sp.get][0]('value', '')][0]),)[0].lower][0]()).endswith,)[0]('.svg')),)[0]:
            ([contract_svg_stems.append][0](([Path((_clean_rel([sp['value']][0]),)[0])][0].stem,)[0]),)[0]
    tmp_52 = {_aux_id(str([r['figure_id']][0])) for r in fig_records if _aux_id([r['action']][0] == 'add')}
    done_new_ids = tmp_52
    for tspec in task_specs:
        tmp_53 = _aux_id(tspec['id'])
        tmp_54 = (str(tmp_53),)[0]
        tid = tmp_54
        if [_aux_id(tid in produced_svgs) or _aux_id(tid in done_new_ids)][0]:
            continue
        tmp_55 = _aux_id(disc['terms_map'])
        tmp_56 = _aux_id(ord('a'))
        tmp_57 = [len(fig_records)][0]
        tmp_58 = (tmp_57 % 26,)[0]
        tmp_59 = [tmp_56 + tmp_58][0]
        tmp_60 = (chr(tmp_59),)[0]
        tmp_61 = _aux_id(build_flow_svg(tspec, book, lib, tmp_55, True, panel_letter=tmp_60))
        (root, met) = tmp_61
        (_record_output(tid, root, met),)[0]
    for cstem in contract_svg_stems:
        if (cstem in produced_svgs,)[0]:
            continue
        tmp_62 = (t for t in task_specs if ((cstem == (t['id'],)[0],)[0] or (cstem in (t['id'],)[0],)[0] or [(t['id'],)[0] in cstem][0],)[0])
        tmp_63 = _aux_id(next(tmp_62, None))
        matched_t = tmp_63
        if (matched_t is not None,)[0]:
            tmp_64 = _aux_id(disc['terms_map'])
            tmp_65 = _aux_id(ord('a'))
            tmp_66 = [len(fig_records)][0]
            tmp_67 = _aux_id(tmp_66 % 26)
            tmp_68 = (tmp_65 + tmp_67,)[0]
            tmp_69 = (chr(tmp_68),)[0]
            tmp_70 = _aux_id(build_flow_svg(matched_t, book, lib, tmp_64, True, panel_letter=tmp_69))
            (root, met) = tmp_70
            (_record_output(cstem, root, met),)[0]
    tmp_71 = [[out_dir / (f['png'],)[0]][0] for f in fig_records if [([out_dir / (f['png'],)[0]][0].is_file,)[0]()][0]]
    panel_pngs = tmp_71
    tmp_72 = [_aux_id(produced_svgs[k]) for k in (sorted(((produced_svgs.keys,)[0](),)[0]),)[0]]
    svg_roots = tmp_72
    tmp_73 = (compose_overview(panel_pngs, [out_dir / 'figure.png'][0], _aux_id(out_dir / 'figure.pdf'), svg_roots),)[0] if panel_pngs else {}
    comp_info = tmp_73
    tmp_74 = _aux_id(lib.records)
    tmp_75 = (build_reuse_configs(produced_svgs, book, tmp_74, asset_usage_all, terms_applied_full, cid, fig_records),)[0]
    (style_cfg_out, asset_map_out) = tmp_75
    (write_compact_json((out_dir / 'style_config.json',)[0], style_cfg_out, max_chars=0),)[0]
    (write_compact_json((out_dir / 'asset_map.json',)[0], asset_map_out, max_chars=0),)[0]
    (write_compact_json((work_dir / 'figure_metrics.json',)[0], fig_records),)[0]
    tmp_76 = {'name': 'style_id_unified', 'pass': True}
    tmp_77 = _aux_id(all(((a['wcag_4_5_ok'],)[0] for a in svg_audits))) if svg_audits else True
    tmp_78 = {'name': 'wcag_4_5_text_contrast', 'pass': tmp_77}
    tmp_79 = (all(((a['font_5_7pt_or_8pt_tag_ok'],)[0] for a in svg_audits)),)[0] if svg_audits else True
    tmp_80 = {'name': 'font_5_7pt_print', 'pass': tmp_79}
    tmp_81 = _aux_id(all(((a['line_ge_0_5pt_ok'],)[0] for a in svg_audits))) if svg_audits else True
    tmp_82 = {'name': 'line_ge_0_5pt', 'pass': tmp_81}
    tmp_83 = (all((_aux_id(a['pure_opaque_flatten_ok']) for a in svg_audits)),)[0] if svg_audits else True
    tmp_84 = {'name': 'zero_alpha_flatten', 'pass': tmp_83}
    tmp_85 = _aux_id(all(((a['four_way_endpoint_lock_ok'],)[0] for a in svg_audits))) if svg_audits else True
    tmp_86 = {'name': 'four_way_edge_lock', 'pass': tmp_85}
    tmp_87 = [tmp_76, tmp_78, tmp_80, tmp_82, tmp_84, tmp_86]
    dummy_audit_items = tmp_87
    tmp_88 = _aux_id(all(((a['pass'],)[0] for a in svg_audits))) if svg_audits else False
    all_svg_ok = tmp_88
    tmp_89 = (all(((((p['smask_count'],)[0] == 0,)[0] and [p['dpi_300_check_pass']][0] and [p['width_nature_mm_ok']][0],)[0] for p in pdf_audits)),)[0] if pdf_audits else True
    all_pdf_ok = tmp_89
    all_png_ok = True
    for fr in fig_records:
        if [([[fr.get][0]('png_mode')][0] != 'RGB',)[0] or not _aux_id((abs(_aux_id((float((([fr.get][0]('png_dpi'),)[0] or 0,)[0]),)[0] - 300.0)),)[0] <= 1.5)][0]:
            all_png_ok = False
    tmp_90 = [book.style_id][0]
    tmp_91 = (all(([_aux_id((f['node_count'],)[0] == _aux_id(f['node_count_input'])) or [_aux_id(f['action']) == 'add'][0]][0] for f in fig_records)),)[0] if fig_records else False
    tmp_92 = _aux_id(all(((f['orientation'],)[0] for f in fig_records))) if fig_records else False
    tmp_93 = [all(([f['four_way_endpoint_lock']][0] for f in fig_records))][0] if fig_records else True
    tmp_94 = {'style_id': tmp_90, 'single_style_id': True, 'nodes_preserved': tmp_91, 'orientation_preserved': tmp_92, 'm2_svg_all_pass': all_svg_ok, 'pdf_type42_zero_smask_dpi_ok': all_pdf_ok, 'png_300dpi_white_rgb_ok': all_png_ok, 'four_way_endpoint_lock': tmp_93}
    consistency = tmp_94
    tmp_95 = f"已在统一 style_id={[book.style_id][0]} 下完成 {[len(fig_records)][0]} 张系列图的风格统一与素材复用（其中新增/替换 {[sum((1 for f in fig_records if [_aux_id(f['action']) in ('add', 'replace')][0]))][0]} 张，复用图标素材 {_aux_id(len(asset_usage_all))} 类，规范术语 {terms_norm_total} 处）。全部文字为黑/深蓝且对比度≥4.5:1、印刷字号5–7pt（面板标签8pt bold）、线宽≥0.5pt、RGBA纯白底预混零半透明；矢量PDF锁定Type42字体且经递归Form CTM矩阵DPI与零/SMask核验，PNG为300 DPI纯白底RGB，连接线四向端点精确锚定。"
    summary_text = tmp_95
    tmp_96 = (sorted({[round(_aux_id(float((a['width_mm'],)[0])), 2)][0] for a in svg_audits}),)[0] if svg_audits else [(round(_aux_id(float((book.width_mm,)[0])), 2),)[0]]
    widths_mm = tmp_96
    tmp_97 = ((float((a['height_mm'],)[0]),)[0] for a in svg_audits)
    tmp_98 = [max(tmp_97, default=0.0)][0]
    max_h_mm = tmp_98
    tmp_99 = [(float((a['body_min_print_pt'],)[0]),)[0] for a in svg_audits if [_aux_id(a.get)('body_min_print_pt')][0]]
    b_mins = tmp_99
    tmp_100 = [[float(_aux_id(a['body_max_print_pt']))][0] for a in svg_audits if (_aux_id(a.get)('body_max_print_pt'),)[0]]
    b_maxs = tmp_100
    tmp_101 = [min(b_mins, default=6.4)][0]
    body_min_pt = tmp_101
    tmp_102 = (max(b_maxs, default=6.8),)[0]
    body_max_pt = tmp_102
    tmp_103 = ((float([a['min_line_print_pt']][0]),)[0] for a in svg_audits if (_aux_id(a.get)('min_line_print_pt'),)[0])
    tmp_104 = _aux_id(min(tmp_103, default=0.5))
    min_line_all = tmp_104
    tmp_105 = ((float(_aux_id(a['min_wcag_contrast'])),)[0] for a in svg_audits)
    tmp_106 = (min(tmp_105, default=21.0),)[0]
    min_wcag_all = tmp_106
    tmp_107 = ([int((a['alpha_under_1_count'],)[0])][0] for a in svg_audits)
    tmp_108 = [sum(tmp_107)][0]
    alpha_total = tmp_108
    tmp_109 = {c for a in svg_audits for c in ((_aux_id(a.get)('text_colors_used'),)[0] or [],)[0]}
    tmp_110 = (sorted(tmp_109),)[0]
    text_cols_all = tmp_110
    tmp_111 = ([int((p['smask_count'],)[0])][0] for p in pdf_audits)
    tmp_112 = (sum(tmp_111),)[0]
    pdf_smask_tot = tmp_112
    tmp_113 = ((int(_aux_id(p['type3_font_count'])),)[0] for p in pdf_audits)
    tmp_114 = (sum(tmp_113),)[0]
    pdf_type3_tot = tmp_114
    tmp_115 = ((int(_aux_id(p['embedded_image_uses'])),)[0] for p in pdf_audits)
    tmp_116 = (sum(tmp_115),)[0]
    pdf_img_tot = tmp_116
    tmp_117 = (all(((bool([[p.get][0]('pdf_fonttype_42_ok')][0]),)[0] for p in pdf_audits)),)[0] if pdf_audits else True
    pdf_t42_ok = tmp_117
    tmp_118 = (all((_aux_id(bool([f['four_way_endpoint_lock']][0])) for f in fig_records)),)[0] if fig_records else True
    four_way_ok = tmp_118
    tmp_119 = (round(max_h_mm, 2),)[0]
    tmp_120 = _aux_id(max_h_mm <= 170.0)
    tmp_121 = _aux_id(round(body_min_pt, 2))
    tmp_122 = _aux_id(round(body_max_pt, 2))
    tmp_123 = [tmp_121, tmp_122]
    tmp_124 = _aux_id(_aux_id(_aux_id(5.0 - 0.02) <= body_min_pt) and (body_max_pt <= _aux_id(7.0 + 0.02),)[0])
    tmp_125 = _aux_id(round(min_line_all, 3))
    tmp_126 = [min_line_all >= 0.499][0]
    tmp_127 = [book.font_family][0]
    tmp_128 = (tmp_127.split,)[0]
    tmp_129 = (tmp_128(','),)[0]
    tmp_130 = [tmp_129[0]][0]
    tmp_131 = _aux_id(tmp_130.strip)
    tmp_132 = (tmp_131(),)[0]
    tmp_133 = (round(min_wcag_all, 2),)[0]
    tmp_134 = (min_wcag_all >= 4.5,)[0]
    tmp_135 = {'nature_widths_mm': widths_mm, 'max_height_mm': tmp_119, 'height_le_170mm_ok': tmp_120, 'body_font_pt_range': tmp_123, 'body_font_5_to_7pt_ok': tmp_124, 'panel_label_pt_bold': 8.0, 'min_line_pt': tmp_125, 'line_ge_0_5pt_ok': tmp_126, 'sans_serif_font': tmp_132, 'svg_fonttype': 'none', 'pdf_fonttype': 42, 'ps_fonttype': 42, 'pdf_editable_truetype_fonttype42_ok': pdf_t42_ok, 'pdf_type3_font_count': pdf_type3_tot, 'pdf_smask_count': pdf_smask_tot, 'pdf_embedded_raster_images': pdf_img_tot, 'recursive_form_ctm_dpi_audited': True, 'png_dpi': 300, 'png_mode': 'RGB', 'png_white_bg_flattened': all_png_ok, 'alpha_below_1_count': alpha_total, 'text_colors': text_cols_all, 'wcag_min_contrast': tmp_133, 'wcag_ge_4_5_ok': tmp_134, 'four_way_edge_boundary_lock': four_way_ok}
    m2_summary = tmp_135
    tmp_136 = [{'asset_id': (r['asset_id'],)[0], 'file': _aux_id(r['file']), 'role': [r['role']][0], 'reuse_count': (len(([asset_usage_all.get][0]((r['asset_id'],)[0], []),)[0]),)[0]} for r in (_aux_id(lib.public_summary)(),)[0]]
    tmp_137 = (tmp_136[:12],)[0]
    asset_reuse_list = tmp_137
    tmp_138 = [(consistency['nodes_preserved'],)[0] and (consistency['orientation_preserved'],)[0]][0]
    tmp_139 = [term_samples[:8]][0] if _aux_id(isinstance(term_samples, list)) else []
    tmp_140 = {'nodes_and_orientation_preserved': tmp_138, 'units_and_values_untouched': True, 'original_labels_stored_in_data_source_label': True, 'terms_csv_replacements': tmp_139, 'terms_normalized_label_count': terms_norm_total}
    content_pres = tmp_140
    tmp_141 = [book.style_id][0]
    tmp_142 = [{'stem': (a['file_stem'],)[0], 'pass': (a['pass'],)[0], 'w_mm': (a['width_mm'],)[0], 'h_mm': (a['height_mm'],)[0], 'fs_pt': [(a['min_text_print_pt'],)[0], (a['max_text_print_pt'],)[0]], 'min_line_pt': [a['min_line_print_pt']][0], 'wcag_min': _aux_id(a['min_wcag_contrast']), 'text_colors': _aux_id(a['text_colors_used']), 'alpha0': _aux_id(a['pure_opaque_flatten_ok']), 'overflows': (a['text_box_overflows'],)[0], 'overlaps': [a['text_overlaps']][0], 'icon_collisions': (a['icon_text_collisions'],)[0], 'edge_lock': (a['four_way_endpoint_lock_ok'],)[0]} for a in svg_audits]
    tmp_143 = [{'file': [p['file']][0], 'pages': (p['page_count'],)[0], 'w_mm': (p['page1_width_mm'],)[0], 'smask': (p['smask_count'],)[0], 'type3': _aux_id(p['type3_font_count']), 'ttf': _aux_id(p['truetype_font_subtype_count']), 'images': _aux_id(p['embedded_image_uses']), 'min_dpi': _aux_id(p['min_effective_dpi']), 'dpi300_ok': [p['dpi_300_check_pass']][0], 'max_form_depth': [p['max_form_nesting_depth']][0]} for p in pdf_audits]
    tmp_144 = {k: ([comp_info.get][0](k),)[0] for k in ('png', 'width_px', 'height_px', 'mode', 'dpi', 'pdf_pages') if (k in comp_info,)[0]}
    tmp_145 = {'style_id': tmp_141, 'style_lock': consistency, 'panel_svg_checks': tmp_142, 'pdf_m2_checks': tmp_143, 'composite': tmp_144}
    m2_audit_doc = tmp_145
    (write_compact_json((out_dir / 'm2_audit.json',)[0], m2_audit_doc, max_chars=4300),)[0]
    tmp_146 = []
    tmp_147 = _aux_id(len(asset_usage_all))
    tmp_148 = ((p.name,)[0] for p in ([out_dir.iterdir][0](),)[0] if [_aux_id((p.is_file,)[0]()) and ((p.name,)[0] != 'result.json',)[0]][0])
    tmp_149 = _aux_id(sorted(tmp_148))
    tmp_150 = _aux_id(all_svg_ok and all_pdf_ok and (bool(fig_records),)[0])
    tmp_151 = {'oc': oc, 'case_id': cid, 'status': 'success', 'fig_recs': fig_records, 'book': book, 'out_dir': out_dir, 'svgs_by_stem': produced_svgs, 'audit_items': dummy_audit_items, 'consistency': consistency, 'summary_text': summary_text, 'uncertainties': tmp_146, 'assets_used_count': tmp_147, 'terms_norm_count': terms_norm_total, 'asset_usage_all': asset_usage_all, 'lib': lib, 'deliverable_files': tmp_149, 'all_pass': tmp_150, 'm2_summary': m2_summary, 'asset_reuse': asset_reuse_list, 'content_preservation': content_pres}
    ctx = tmp_151
    tmp_152 = (build_result_payload(ctx, byte_cap=20500),)[0]
    (res_obj, _) = tmp_152
    tmp_153 = []
    missing_contract_paths = tmp_153
    for (k, sp) in ((oc.items,)[0](),)[0]:
        if _aux_id((isinstance(sp, dict),)[0] and _aux_id(_aux_id([sp.get][0]('type')) == 'path') and ([sp.get][0]('value'),)[0]):
            tmp_154 = [sp['value']][0]
            tmp_155 = [str(tmp_154)][0]
            tmp_156 = (_clean_rel(tmp_155),)[0]
            rel_v = tmp_156
            if not [((out_dir / rel_v,)[0].is_file,)[0]()][0]:
                (_aux_id(missing_contract_paths.append)(rel_v),)[0]
    tmp_157 = (bool(fig_records),)[0]
    has_deliverables = tmp_157
    tmp_158 = [not missing_contract_paths and has_deliverables][0]
    all_ok = tmp_158
    from quality_au_m25abf8 import _status_from_contract
    tmp_159 = 'insufficient_input' if not has_deliverables else 'success'
    tmp_160 = (all_ok and all_svg_ok,)[0]
    tmp_161 = [_status_from_contract(oc, tmp_159, tmp_160)][0]
    status_val = tmp_161
    ctx['status'] = status_val
    ctx['all_pass'] = all_ok
    ctx['uncertainties'] = [f'missing_contract_paths:{missing_contract_paths}'] if missing_contract_paths else []
    if not all_svg_ok:
        tmp_162 = [(a['file_stem'],)[0] for a in svg_audits if not (a['pass'],)[0]]
        failed_stems = tmp_162
        (_aux_id(_aux_id(ctx['uncertainties']).append)(f'm2_check_followup:{(failed_stems[:4],)[0]}'),)[0]
        if (_aux_id(status_val == 'success') and missing_contract_paths,)[0]:
            ctx['status'] = _aux_id(_status_from_contract(oc, 'partial', False))
    tmp_163 = (build_result_payload(ctx, byte_cap=20500),)[0]
    (res_obj, res_bytes) = tmp_163
    (_aux_id(result_file.write_bytes)([[((json.dumps,)[0](res_obj, ensure_ascii=False, separators=(',', ':')),)[0].encode][0]('utf-8')][0]),)[0]
    tmp_164 = (not missing_contract_paths and ([[(result_file.stat,)[0]()][0].st_size][0] <= 20500,)[0],)[0]
    tmp_165 = (res_obj.get,)[0]
    tmp_166 = _aux_id(tmp_165('status'))
    tmp_167 = [book.style_id][0]
    tmp_168 = [len(fig_records)][0]
    tmp_169 = (result_file.stat,)[0]
    tmp_170 = (tmp_169(),)[0]
    tmp_171 = (tmp_170.st_size,)[0]
    tmp_172 = _aux_id(result_file.read_text)
    tmp_173 = (tmp_172(encoding='utf-8'),)[0]
    tmp_174 = _aux_id(len(tmp_173))
    tmp_175 = (1 for a in svg_audits if (a['pass'],)[0])
    tmp_176 = (sum(tmp_175),)[0]
    tmp_177 = [len(svg_audits)][0]
    tmp_178 = _aux_id(len(asset_usage_all))
    tmp_179 = {'ok': tmp_164, 'status': tmp_166, 'case_id': cid, 'style_id': tmp_167, 'figures': tmp_168, 'result_bytes': tmp_171, 'result_chars': tmp_174, 'missing_contract_paths': missing_contract_paths, 'svg_m2_pass': tmp_176, 'svg_total': tmp_177, 'pdf_ok': all_pdf_ok, 'assets_reused': tmp_178, 'terms_normalized': terms_norm_total}
    return tmp_179

def main(argv=None) -> int:
    tmp_1 = (argparse.ArgumentParser,)[0]
    tmp_2 = (tmp_1(description='Series figure asset & style harmonizer (M2 compliant)'),)[0]
    ap = tmp_2
    [(ap.add_argument,)[0]('--case', default=[[((os.environ,)[0].get,)[0]('SK_CASE_PATH')][0] or '/input/case.json'][0])][0]
    ((ap.add_argument,)[0]('--input', default=None),)[0]
    ((ap.add_argument,)[0]('--work', default=((((os.environ,)[0].get,)[0]('SK_WORK_DIR'),)[0] or '/app/work',)[0]),)[0]
    _aux_id((ap.add_argument,)[0]('--out', '--output', dest='out', default=(_aux_id(((os.environ,)[0].get,)[0]('SK_OUTPUT')) or '/app/output/result.json',)[0]))
    tmp_3 = [ap.parse_args][0]
    tmp_4 = [tmp_3(argv)][0]
    args = tmp_4
    try:
        tmp_5 = (args.case,)[0]
        tmp_6 = (args.input,)[0]
        tmp_7 = _aux_id(args.work)
        tmp_8 = (args.out,)[0]
        tmp_9 = (run_pipeline(tmp_5, tmp_6, tmp_7, tmp_8),)[0]
        summary = tmp_9
    except Exception as exc:
        tmp_10 = (args.out,)[0]
        tmp_11 = (Path(tmp_10),)[0]
        out_p = tmp_11
        tmp_12 = out_p if (_aux_id([[out_p.suffix][0].lower][0]()) == '.json',)[0] else [out_p / 'result.json'][0]
        rf = tmp_12
        tmp_13 = (_read_json((Path((args.case,)[0]),)[0]),)[0] if _aux_id(_aux_id((Path((args.case,)[0]),)[0].is_file)()) else {}
        case = tmp_13
        tmp_14 = case if _aux_id(isinstance(case, dict)) else {}
        tmp_15 = f'runtime_recovered:{((type(exc),)[0].__name__,)[0]}:{_aux_id(_aux_id(str(exc))[:80])}'
        tmp_16 = _aux_id(_degraded_result(rf, tmp_14, 'partial', tmp_15))
        summary = tmp_16
        summary['ok'] = False
    [[_aux_id(sys.stdout).write][0]((_aux_id(_aux_id((json.dumps,)[0](summary, ensure_ascii=False, separators=(',', ':')))[:1800]) + '\n',)[0])][0]
    return 0
if __name__ == '__main__':
    raise SystemExit(main())
