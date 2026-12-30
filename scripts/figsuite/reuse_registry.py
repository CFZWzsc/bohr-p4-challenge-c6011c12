"""DOM-verified reusable style_config.json and asset_map.json registry builder."""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .manifest_loader import CaseBundle
from .vector_engine import ColorEngine, HarmonizedPanel

VECTOR_PRIMITIVE_TAGS = frozenset({"rect", "circle", "ellipse", "line", "path", "polygon", "polyline"})


def sanitize_rel_ref(raw: str) -> str:
    """Strips absolute host/temp path prefixes so written JSON artifacts never leak host paths."""
    cleaned = str(raw or "").strip().replace("\\", "/")
    if not cleaned:
        return ""
    if re.match(r"^[A-Za-z]:/", cleaned) or cleaned.startswith(
        ("/tmp/", "/var/", "/Users/", "/home/", "/root/", "/mnt/")
    ):
        return Path(cleaned).name
    if cleaned.startswith("/input/"):
        return cleaned[len("/input/") :]
    if cleaned.startswith("/app/output/"):
        return cleaned[len("/app/output/") :]
    return cleaned.lstrip("/")


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _sha256_file(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


@dataclass
class ReuseBundle:
    style_config: dict[str, Any]
    asset_map: dict[str, Any]
    asset_reuse_summary: list[dict[str, Any]]
    all_term_mappings: list[dict[str, str]]
    nodes_total: int
    nodes_with_source: int
    nodes_with_builtin: int


class ReuseRegistryBuilder:
    """Reads harmonized SVGs from disk and produces reusable style and asset provenance registries."""

    def __init__(self, bundle: CaseBundle) -> None:
        self.bundle = bundle

    def build(self, panels: list[HarmonizedPanel]) -> ReuseBundle:
        role_dom_prims: dict[str, int] = {}
        dom_term_pairs: dict[tuple[str, str], int] = {}

        # Read back written SVG files to measure exact baked icon primitives & source labels
        for p in panels:
            if not p.svg_path.is_file():
                continue
            try:
                root = ET.fromstring(p.svg_path.read_text(encoding="utf-8-sig"))
            except Exception:
                continue
            for elem in root.iter():
                if _strip_ns(elem.tag).lower() != "g":
                    continue
                role = elem.attrib.get("data-role")
                if not role or elem.attrib.get("id", "").startswith("layer-"):
                    continue
                for child in list(elem):
                    ctag = _strip_ns(child.tag).lower()
                    if ctag == "g" and (
                        child.attrib.get("data-icon-slot") == "true" or child.attrib.get("data-icon-role") is not None
                    ):
                        p_count = sum(
                            1 for sub in child.iter() if _strip_ns(sub.tag).lower() in VECTOR_PRIMITIVE_TAGS
                        )
                        role_dom_prims[role] = role_dom_prims.get(role, 0) + p_count
                    elif ctag == "text" and child.attrib.get("data-text-role") == "node_label":
                        src_lbl = (child.attrib.get("data-source-label") or "").strip()
                        disp_lbl = " ".join("".join(child.itertext()).split()).strip()
                        if src_lbl and disp_lbl and " ".join(src_lbl.split()) != disp_lbl:
                            key = (src_lbl, disp_lbl)
                            dom_term_pairs[key] = dom_term_pairs.get(key, 0) + 1

        all_bindings: dict[str, list[dict[str, Any]]] = {p.stem: p.node_asset_bindings for p in panels}
        all_terms: list[dict[str, str]] = []
        for p in panels:
            all_terms.extend(p.term_mappings)

        active_role_colors: dict[str, str] = dict(self.bundle.style.role_colors)
        role_icons: dict[str, dict[str, Any]] = {}
        role_to_icon: dict[str, str] = {}
        role_to_asset_id: dict[str, str] = {}
        role_to_asset: dict[str, dict[str, Any]] = {}
        asset_usage_counts: dict[str, int] = {aid: 0 for aid in self.bundle.assets}
        asset_used_panels: dict[str, list[str]] = {aid: [] for aid in self.bundle.assets}

        nodes_total = 0
        nodes_with_source = 0
        nodes_with_builtin = 0

        for p in panels:
            for b in p.node_asset_bindings:
                nodes_total += 1
                role = str(b.get("role") or "workflow_stage")
                aid = str(b.get("asset_id") or "")
                mode = str(b.get("mode") or ("source_svg" if aid in self.bundle.assets else "builtin_shape"))
                stroke_hex = str(b.get("stroke") or self.bundle.style.palette[0])
                fill_hex = str(b.get("fill") or ColorEngine.make_tint(stroke_hex, white_fraction=0.89))

                if role not in active_role_colors:
                    active_role_colors[role] = stroke_hex

                if mode == "source_svg":
                    nodes_with_source += 1
                else:
                    nodes_with_builtin += 1

                if aid in asset_usage_counts:
                    asset_usage_counts[aid] += 1
                    if p.stem not in asset_used_panels[aid]:
                        asset_used_panels[aid].append(p.stem)

                if role not in role_to_asset:
                    desc = self.bundle.assets.get(aid)
                    src_file = Path(sanitize_rel_ref(desc.source_ref)).name if desc is not None else None
                    role_to_asset[role] = {
                        "asset_id": aid,
                        "mode": mode,
                        "source_file": src_file,
                        "stroke_hex": stroke_hex,
                        "fill_hex": fill_hex,
                        "node_count": 1,
                        "baked_primitive_elements": role_dom_prims.get(role, 0),
                        "fallback_glyph": aid if mode == "builtin_shape" else None,
                    }
                else:
                    role_to_asset[role]["node_count"] += 1

                if role not in role_icons:
                    role_icons[role] = {
                        "asset_id": aid,
                        "mode": mode,
                        "stroke_hex": stroke_hex,
                        "fill_hex": fill_hex,
                    }
                    role_to_asset_id[role] = aid
                    role_to_icon[role] = aid

        panel_sizes_mm: dict[str, dict[str, Any]] = {
            p.stem: {
                "width_mm": p.phys_w_mm,
                "height_mm": p.phys_h_mm,
                "orientation": p.orientation,
            }
            for p in panels
        }

        layout_and_export_rules: dict[str, Any] = {
            "nature_widths_mm": {"landscape": self.bundle.style.default_width_mm, "portrait": 89.0},
            "max_height_mm": 170.0,
            "body_font_pt_range": [5.0, 7.0],
            "panel_tag_pt": self.bundle.style.panel_tag_pt,
            "min_stroke_pt": self.bundle.style.min_stroke_pt,
            "alpha_policy": "premultiplied_opaque_white",
            "curve_commands_resolved": ["C", "S", "Q", "T", "A"],
            "pdf_fonttype": 42,
            "ps_fonttype": 42,
            "svg_fonttype": "none",
            "png_dpi": self.bundle.style.dpi,
            "png_mode": "RGB",
            "png_white_bg_flattened": True,
            "four_way_edge_boundary_lock": True,
            "svg_box_overflow_audit_tol_vu": 0.5,
        }

        style_cfg = self.bundle.style.to_export_dict()
        style_cfg["role_colors"] = active_role_colors
        style_cfg["role_icons"] = role_icons
        style_cfg["role_to_asset_id"] = role_to_asset_id
        style_cfg["role_builtin_shape_fallback"] = dict(self.bundle.style.role_icon_hints)
        style_cfg["typography_print_pt_measured"] = {
            "label_pt": self.bundle.style.body_pt,
            "meta_pt": self.bundle.style.annotation_pt,
            "title_pt": self.bundle.style.title_pt,
            "panel_tag_pt": self.bundle.style.panel_tag_pt,
            "line_height_factor": 1.26,
        }
        style_cfg["nature_m2"] = {
            "width_mm_single": 89.0,
            "width_mm_double": self.bundle.style.default_width_mm,
            "max_height_mm": 170.0,
            "font_pt_range": [5.0, 7.0],
            "panel_label_pt": self.bundle.style.panel_tag_pt,
            "min_line_pt": self.bundle.style.min_stroke_pt,
            "pdf_fonttype": 42,
            "ps_fonttype": 42,
            "svg_fonttype": "none",
            "wcag_min_contrast": 4.5,
        }
        style_cfg["panel_sizes_mm"] = panel_sizes_mm
        style_cfg["layout_and_export_rules"] = layout_and_export_rules
        style_cfg["panels_covered"] = [p.stem for p in panels]
        style_cfg["reusable"] = True

        registered_assets: dict[str, dict[str, Any]] = {}
        asset_reuse_summary: list[dict[str, Any]] = []
        for aid, desc in self.bundle.assets.items():
            src_sha = _sha256_file(desc.file_path)
            clean_ref = sanitize_rel_ref(desc.source_ref)
            rcount = asset_usage_counts.get(aid, 0)
            used_in = asset_used_panels.get(aid, [])
            registered_assets[aid] = {
                "role": desc.role,
                "source_ref": clean_ref,
                "file": Path(clean_ref).name if clean_ref else f"{aid}.svg",
                "source_sha256": src_sha,
                "aliases": list(desc.aliases),
                "reuse_count": rcount,
                "used_in": used_in,
            }
            asset_reuse_summary.append(
                {
                    "asset_id": aid,
                    "file": Path(clean_ref).name if clean_ref else f"{aid}.svg",
                    "role": desc.role,
                    "reuse_count": rcount,
                }
            )

        term_counts: dict[tuple[str, str], int] = {}
        for tm in all_terms:
            src_t = str(tm.get("source") or "").strip()
            can_t = str(tm.get("canonical") or "").strip()
            if src_t and can_t and src_t != can_t:
                term_counts[(src_t, can_t)] = term_counts.get((src_t, can_t), 0) + 1
        for pair, cnt in dom_term_pairs.items():
            term_counts.setdefault(pair, cnt)
        terminology_map = [
            {"source": k[0], "canonical": k[1], "node_uses": v}
            for k, v in sorted(term_counts.items())
        ][:24]

        roles_with_source = sum(1 for rinfo in role_to_asset.values() if rinfo["mode"] == "source_svg")
        asset_coverage = {
            "roles_total": len(role_to_asset),
            "roles_with_source_asset": roles_with_source,
            "roles_with_builtin_fallback_only": len(role_to_asset) - roles_with_source,
            "nodes_total": nodes_total,
            "nodes_with_source_asset": nodes_with_source,
            "nodes_with_builtin_fallback": nodes_with_builtin,
        }
        reuse_protocol = {
            "style_id": self.bundle.style.style_id,
            "config_files": {"style": "style_config.json", "assets": "asset_map.json"},
            "matching_priority": [
                "explicit_node_asset_id",
                "node_role_to_asset_role",
                "longest_alias_phrase_original_then_normalized",
                "builtin_semantic_vector_glyph",
            ],
            "vector_baking_policy": "direct_coordinate_baked_svg_zero_transform_zero_raster_image",
            "terminology_rule": "apply terms.csv/tsv longest phrase first; archive original in data-source-label",
            "added_or_replaced_panel_inheritance": (
                "Added or replaced panels inherit locked style_id, role_colors, role_to_asset, "
                "and terms.csv normalization identically."
            ),
        }

        asset_map = {
            "case_id": self.bundle.case_id,
            "style_id": self.bundle.style.style_id,
            "registered_assets": registered_assets,
            "role_to_icon": role_to_icon,
            "role_to_asset": role_to_asset,
            "asset_coverage": asset_coverage,
            "terminology_map": terminology_map,
            "reuse_protocol": reuse_protocol,
            "panel_node_bindings": all_bindings,
            "terminology_mappings": all_terms,
        }

        return ReuseBundle(
            style_config=style_cfg,
            asset_map=asset_map,
            asset_reuse_summary=asset_reuse_summary,
            all_term_mappings=all_terms,
            nodes_total=nodes_total,
            nodes_with_source=nodes_with_source,
            nodes_with_builtin=nodes_with_builtin,
        )
