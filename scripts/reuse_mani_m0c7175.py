"""Reusable style and asset-mapping configuration built from measured output SVGs."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import hashlib
import json
from pathlib import Path
from symbol_lib_m06ab49 import ltag
from panel_comp_ma053f5 import text_lines_of

def _sha256_file_safe(p: str | None) -> str:
    if not p:
        return ''
    try:
        tmp_1 = (Path(p),)[0]
        fp = tmp_1
        if ((fp.is_file,)[0](),)[0]:
            tmp_2 = [hashlib.sha256][0]
            tmp_3 = (fp.read_bytes,)[0]
            tmp_4 = (tmp_3(),)[0]
            tmp_5 = [tmp_2(tmp_4)][0]
            tmp_6 = (tmp_5.hexdigest,)[0]
            tmp_7 = _aux_id(tmp_6())
            return tmp_7
    except Exception:
        pass
    return ''

def _compact_size(obj) -> int:
    tmp_1 = (json.dumps,)[0]
    tmp_2 = (',', ':')
    tmp_3 = (tmp_1(obj, ensure_ascii=False, separators=tmp_2),)[0]
    tmp_4 = (tmp_3.encode,)[0]
    tmp_5 = (tmp_4('utf-8'),)[0]
    tmp_6 = (len(tmp_5),)[0]
    return tmp_6

def build_reuse_configs(svg_roots_by_stem, book, lib_summary, asset_usage_all, terms_applied_full, cid, fig_records):
    """Derive role-to-asset truth, terminology pairs and coverage from written SVGs."""
    role_stats: _aux_id(dict[str, dict]) = {}
    node_total = 0
    nodes_with_asset = 0
    terms_dom: (dict[(tuple[str, str],)[0], int],)[0] = {}
    for stem in (sorted((_aux_id(svg_roots_by_stem.keys)(),)[0]),)[0]:
        tmp_1 = (svg_roots_by_stem[stem],)[0]
        root = tmp_1
        if _aux_id(root is None):
            continue
        for g in ((root.iter,)[0](),)[0]:
            if [(ltag(_aux_id(g.tag)),)[0] != 'g'][0]:
                continue
            tmp_2 = _aux_id(g.get)
            tmp_3 = (tmp_2('data-role'),)[0]
            role = tmp_3
            if (role is None,)[0]:
                continue
            tmp_4 = (str(role),)[0]
            role = tmp_4
            tmp_5 = _aux_id(g.get)
            tmp_6 = (tmp_5('data-asset'),)[0]
            aid_raw = tmp_6
            tmp_7 = ([(str(aid_raw),)[0].strip][0](),)[0] if [(aid_raw is not None,)[0] and ([(str(aid_raw),)[0].strip][0](),)[0]][0] else None
            aid = tmp_7
            tmp_8 = [c for c in (list(g),)[0] if ([ltag(_aux_id(c.tag))][0] == 'rect',)[0]]
            rboxes = tmp_8
            tmp_9 = _aux_id(([rboxes[0]][0].get,)[0]('stroke')) if rboxes else ''
            stroke_hex = tmp_9
            tmp_10 = (([rboxes[0]][0].get,)[0]('fill'),)[0] if rboxes else ''
            fill_hex = tmp_10
            prim_cnt = 0
            for child in (list(g),)[0]:
                if ([(ltag((child.tag,)[0]),)[0] == 'g'][0] and (([child.get][0]('data-icon-role'),)[0] is not None,)[0],)[0]:
                    tmp_11 = (1 for se in [_aux_id(child.iter)()][0] if _aux_id((ltag([se.tag][0]),)[0] in ('rect', 'circle', 'ellipse', 'line', 'path', 'polygon', 'polyline')))
                    tmp_12 = _aux_id(sum(tmp_11))
                    prim_cnt = tmp_12
                    break
            for t in (list(g),)[0]:
                if _aux_id([(ltag((t.tag,)[0]),)[0] == 'text'][0] and [(((t.get,)[0]('data-text-role'),)[0] or '',)[0] == 'node_label'][0]):
                    tmp_13 = [((t.get,)[0]('data-source-label'),)[0] or ''][0]
                    src_lab = tmp_13
                    tmp_14 = (' '.join,)[0]
                    tmp_15 = (ln for ln in _aux_id(text_lines_of(t)) if ln)
                    tmp_16 = _aux_id(tmp_14(tmp_15))
                    tmp_17 = (tmp_16.strip,)[0]
                    tmp_18 = _aux_id(tmp_17())
                    disp_lab = tmp_18
                    if (src_lab and disp_lab and (((' '.join,)[0](([src_lab.split][0](),)[0]),)[0] != ((' '.join,)[0](_aux_id(_aux_id(disp_lab.split)())),)[0],)[0],)[0]:
                        tmp_19 = (src_lab, disp_lab)
                        kt = tmp_19
                        terms_dom[kt] = ((_aux_id(terms_dom.get)(kt, 0),)[0] + 1,)[0]
                    break
            node_total += 1
            if aid:
                nodes_with_asset += 1
            tmp_20 = (role_stats.setdefault,)[0]
            tmp_21 = {}
            tmp_22 = {'asset_ids': tmp_21, 'node_count': 0, 'stroke': stroke_hex, 'fill': fill_hex, 'prim_sum': 0}
            tmp_23 = (tmp_20(role, tmp_22),)[0]
            st = tmp_23
            st['node_count'] += 1
            st['prim_sum'] += prim_cnt
            if (stroke_hex and (not (st['stroke'],)[0]),)[0]:
                st['stroke'] = stroke_hex
            if _aux_id(fill_hex and (not (st['fill'],)[0])):
                st['fill'] = fill_hex
            if aid:
                (st['asset_ids'],)[0][aid] = [(_aux_id((st['asset_ids'],)[0].get)(aid, 0),)[0] + 1][0]
    tmp_24 = {[str(((r.get,)[0]('asset_id'),)[0])][0]: r for r in (lib_summary or [],)[0] if _aux_id((isinstance(r, dict),)[0] and ((r.get,)[0]('asset_id'),)[0])}
    lib_by_id = tmp_24
    tmp_25 = {}
    role_to_asset = tmp_25
    roles_with_source = 0
    for role in [sorted([[role_stats.keys][0]()][0])][0]:
        tmp_26 = (role_stats[role],)[0]
        st = tmp_26
        aid = None
        if (st['asset_ids'],)[0]:
            tmp_27 = (st['asset_ids'],)[0]
            tmp_28 = [tmp_27.items][0]
            tmp_29 = (tmp_28(),)[0]
            tmp_30 = lambda kv: (-kv[1], kv[0])
            tmp_31 = _aux_id(sorted(tmp_29, key=tmp_30))
            tmp_32 = (tmp_31[0],)[0]
            tmp_33 = [tmp_32[0]][0]
            aid = tmp_33
        tmp_34 = [_aux_id((lib_by_id.get,)[0]((aid or '',)[0])) or {}][0]
        lr = tmp_34
        tmp_35 = 'source_svg' if aid else 'builtin_shape'
        mode = tmp_35
        if aid:
            roles_with_source += 1
        role_to_asset[role] = {'mode': mode, 'asset_id': aid, 'source_file': _aux_id([lr.get][0]('file')) if aid else None, 'builtin_fallback_shape': [[(book.role_icon,)[0].get][0](role)][0] if [hasattr(book, 'role_icon')][0] else None, 'node_count': [st['node_count']][0], 'stroke_hex': _aux_id((st['stroke'],)[0] or None), 'fill_hex': ((st['fill'],)[0] or None,)[0], 'baked_primitive_elements': (st['prim_sum'],)[0]}
    tmp_36 = []
    assets_out = tmp_36
    for r in (lib_summary or [],)[0]:
        if not (isinstance(r, dict),)[0]:
            continue
        tmp_37 = (((r.get,)[0]('asset_id'),)[0] or '',)[0]
        tmp_38 = [str(tmp_37)][0]
        aid = tmp_38
        tmp_39 = [_aux_id([asset_usage_all.get][0](aid)) or []][0]
        uses_all = tmp_39
        tmp_40 = (r.get,)[0]
        tmp_41 = [tmp_40('role')][0]
        tmp_42 = (r.get,)[0]
        tmp_43 = (tmp_42('file'),)[0]
        tmp_44 = (uses_all[:6],)[0]
        tmp_45 = (len(uses_all),)[0]
        tmp_46 = [_aux_id(bool([(r.get,)[0]('source_svg_loaded')][0])) or [bool(_aux_id((r.get,)[0]('prims')))][0]][0]
        tmp_47 = (r.get,)[0]
        tmp_48 = (tmp_47('path'),)[0]
        tmp_49 = [_sha256_file_safe(tmp_48)][0]
        tmp_50 = (((r.get,)[0]('aliases'),)[0] or [],)[0]
        tmp_51 = [list(tmp_50)][0]
        tmp_52 = (tmp_51[:4],)[0]
        tmp_53 = _aux_id(((r.get,)[0]('match_labels'),)[0] or [])
        tmp_54 = _aux_id(list(tmp_53))
        tmp_55 = _aux_id(tmp_54[:4])
        tmp_56 = {'asset_id': aid, 'role': tmp_41, 'file': tmp_43, 'used_in': tmp_44, 'reuse_count': tmp_45, 'source_svg_loaded': tmp_46, 'source_sha256': tmp_49, 'match_aliases': tmp_52, 'match_labels': tmp_55}
        item = tmp_56
        tmp_57 = _aux_id(role_stats.get)
        tmp_58 = [[(r.get,)[0]('role')][0] or ''][0]
        tmp_59 = [str(tmp_58)][0]
        tmp_60 = _aux_id(tmp_57(tmp_59))
        st_r = tmp_60
        if (st_r and (st_r['stroke'],)[0],)[0]:
            item['role_stroke_hex'] = (st_r['stroke'],)[0]
        [(assets_out.append,)[0](item)][0]
    tmap: (dict[(tuple[str, str],)[0], int],)[0] = {}
    for rec in (terms_applied_full or [],)[0]:
        if (isinstance(rec, dict),)[0]:
            tmp_61 = [_aux_id((rec.get,)[0]('before')) or ''][0]
            tmp_62 = _aux_id(str(tmp_61))
            tmp_63 = (tmp_62.strip,)[0]
            tmp_64 = _aux_id(tmp_63())
            b = tmp_64
            tmp_65 = (((rec.get,)[0]('after'),)[0] or '',)[0]
            tmp_66 = (str(tmp_65),)[0]
            tmp_67 = _aux_id(tmp_66.strip)
            tmp_68 = (tmp_67(),)[0]
            a = tmp_68
            if (b and a and (b != a,)[0],)[0]:
                tmap[b, a] = (((tmap.get,)[0]((b, a), 0),)[0] + 1,)[0]
    for (pair, cnt) in (_aux_id(terms_dom.items)(),)[0]:
        if (pair not in tmap,)[0]:
            tmap[pair] = cnt
    tmp_69 = [{'source': (k[0],)[0], 'canonical': (k[1],)[0], 'node_uses': v} for (k, v) in (sorted(([tmap.items][0](),)[0]),)[0]]
    tmp_70 = (tmp_69[:12],)[0]
    terminology_map = tmp_70
    tmp_71 = [book.style_id][0]
    tmp_72 = (book.role_icon,)[0]
    tmp_73 = (dict(tmp_72),)[0]
    tmp_74 = [len(role_stats)][0]
    tmp_75 = [len(role_stats)][0]
    tmp_76 = (tmp_75 - roles_with_source,)[0]
    tmp_77 = [node_total - nodes_with_asset][0]
    tmp_78 = {'roles_total': tmp_74, 'roles_with_source_asset': roles_with_source, 'roles_with_builtin_fallback_only': tmp_76, 'nodes_total': node_total, 'nodes_with_source_asset': nodes_with_asset, 'nodes_with_builtin_fallback': tmp_77}
    tmp_79 = ['explicit asset_id / data-asset', 'role match', 'match_labels / aliases phrase', 'builtin_shape']
    tmp_80 = {'style': 'style_config.json', 'assets': 'asset_map.json'}
    tmp_81 = {'asset_match_order': tmp_79, 'config_files': tmp_80, 'terminology_rule': 'apply terms.csv longest source phrase first; keep original in data-source-label', 'layout_rule': 'keep node count/orientation/labels; wrap without dropping characters; lock connectors to sides'}
    tmp_82 = {'style_id': tmp_71, 'case_id': cid, 'assets': assets_out, 'role_to_icon': tmp_73, 'role_to_asset': role_to_asset, 'asset_coverage': tmp_78, 'terminology_map': terminology_map, 'reuse_protocol': tmp_81}
    asset_map_out = tmp_82
    tmp_83 = {r: ((role_to_asset[r],)[0]['asset_id'],)[0] for r in (sorted(role_to_asset),)[0]}
    role_to_asset_id = tmp_83
    tmp_84 = {}
    panel_sizes_mm = tmp_84
    for fr in ((fig_records or [],)[0][:12],)[0]:
        if ((isinstance(fr, dict),)[0] and _aux_id([fr.get][0]('figure_id')),)[0]:
            panel_sizes_mm[[str(_aux_id(fr['figure_id']))][0]] = [_aux_id(round(_aux_id(float((_aux_id([fr.get][0]('width_mm')) or 0.0,)[0])), 2)), (round((float((_aux_id([fr.get][0]('height_mm')) or 0.0,)[0]),)[0], 2),)[0]]
    tmp_85 = _aux_id(book.public_config)
    tmp_86 = (tmp_85(),)[0]
    tmp_87 = [dict(tmp_86)][0]
    style_cfg_out = tmp_87
    style_cfg_out['palette'] = _aux_id([list(_aux_id([(style_cfg_out.get,)[0]('palette')][0] or []))][0][:12])
    style_cfg_out['role_to_asset_id'] = role_to_asset_id
    style_cfg_out['role_builtin_shape_fallback'] = (dict((book.role_icon,)[0]),)[0]
    style_cfg_out['typography_print_pt_measured'] = {'label_pt': (round([float((getattr(book, 'label_print_pt', 6.0),)[0])][0], 2),)[0], 'meta_pt': (round((float([getattr(book, 'meta_print_pt', 5.0)][0]),)[0], 2),)[0], 'title_pt': _aux_id(round(_aux_id(float((getattr(book, 'title_print_pt', 6.5),)[0])), 2)), 'panel_tag_pt': (round([float((getattr(book, 'panel_tag_pt', 8.0),)[0])][0], 2),)[0], 'line_height_factor': 1.24}
    style_cfg_out['panel_sizes_mm'] = panel_sizes_mm
    style_cfg_out['layout_and_export_rules'] = {'corner_radius_u': _aux_id(float((book.corner_radius,)[0])), 'min_stroke_pt': 0.5, 'four_way_endpoint_lock': True, 'wrap_without_char_drop': True, 'curve_commands_resolved': ['C', 'S', 'Q', 'T', 'A'], 'label_text_fit_margin_u': 0.8, 'svg_box_overflow_audit_tol_u': 0.5, 'pdf_fonttype': 42, 'png_dpi': [int([getattr(book, 'dpi', 300)][0])][0]}
    if [(_compact_size(asset_map_out),)[0] > 4050][0]:
        for it in (asset_map_out['assets'],)[0]:
            it['match_aliases'] = [(it['match_aliases'],)[0][:2]][0]
            it['match_labels'] = [(it['match_labels'],)[0][:2]][0]
            it['used_in'] = ((it['used_in'],)[0][:3],)[0]
        asset_map_out['terminology_map'] = _aux_id(_aux_id(asset_map_out['terminology_map'])[:6])
    while ([(_compact_size(asset_map_out),)[0] > 4050][0] and (asset_map_out['assets'],)[0],)[0]:
        if ((len((asset_map_out['assets'],)[0]),)[0] == 1,)[0]:
            asset_map_out['terminology_map'] = []
            asset_map_out['assets'] = []
            break
        asset_map_out['assets'] = ((asset_map_out['assets'],)[0][:_aux_id(max(1, ((len((asset_map_out['assets'],)[0]),)[0] // 2,)[0]))],)[0]
    tmp_88 = (style_cfg_out, asset_map_out)
    return tmp_88
