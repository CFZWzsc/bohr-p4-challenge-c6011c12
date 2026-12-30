"""Case bundle, manifest, style token, icon registry, and bilingual task directive loader."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

OKABE_ITO_PALETTE: tuple[str, ...] = (
    "#0072B2",
    "#009E73",
    "#D55E00",
    "#CC79A7",
    "#E69F00",
    "#56B4E9",
    "#004488",
    "#882255",
)

DEFAULT_SANS_STACK = "Arial, Helvetica, DejaVu Sans, sans-serif"

BANNED_FONT_TOKENS = (
    "times",
    "georgia",
    "garamond",
    "palatino",
    "cambria",
    "courier",
    "consolas",
    "monaco",
    "menlo",
    "comic",
    "simsun",
    "songti",
    "serif",
    "monospace",
    "fantasy",
    "cursive",
)

ICON_STEM_HINTS = (
    "icon",
    "symbol",
    "glyph",
    "tube",
    "grid",
    "laser",
    "detector",
    "sensor",
    "incubator",
    "reader",
    "mono",
    "prism",
    "pipette",
    "vial",
    "beaker",
    "cell",
    "microscope",
    "chip",
    "lens",
    "mirror",
    "filter",
    "sample",
    "pump",
    "potentiostat",
    "electrode",
)

RASTER_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".bmp"}

CSS_BASIC_HEX: dict[str, str] = {
    "black": "#000000",
    "white": "#FFFFFF",
    "red": "#CC0000",
    "green": "#008000",
    "blue": "#0000CC",
    "navy": "#000080",
    "teal": "#008080",
    "orange": "#E68A00",
    "purple": "#800080",
    "gray": "#666666",
    "grey": "#666666",
}


@dataclass(frozen=True)
class ContractField:
    name: str
    kind: str
    value: str | None = None
    enum_values: tuple[str, ...] = ()
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AssetDescriptor:
    asset_id: str
    role: str
    file_path: Path | None
    aliases: tuple[str, ...]
    source_ref: str
    icon_shape: str | None = None


@dataclass(frozen=True)
class TermRule:
    source: str
    canonical: str


@dataclass
class AddedPanelDirective:
    stem: str
    title: str
    orientation: str = "landscape"
    nodes: list[dict[str, Any]] = field(default_factory=list)
    edges: list[dict[str, Any]] = field(default_factory=list)
    source_hint: str = "task"
    action: str = "add"


@dataclass(frozen=True)
class StyleTokenSet:
    style_id: str
    font_family: str
    body_pt: float
    title_pt: float
    annotation_pt: float
    panel_tag_pt: float
    min_stroke_pt: float
    node_stroke_pt: float
    connector_stroke_pt: float
    corner_radius_vu: float
    background_hex: str
    dpi: int
    palette: tuple[str, ...]
    role_colors: dict[str, str]
    palette_source: str = "okabe_ito_default"
    body_ink: str = "#000000"
    accent_ink: str = "#002855"
    edge_color: str = "#222222"
    default_width_mm: float = 183.0
    role_icon_hints: dict[str, str] = field(default_factory=dict)

    def to_export_dict(self) -> dict[str, Any]:
        return {
            "style_id": self.style_id,
            "font_family": self.font_family,
            "typography_pt": {
                "body": self.body_pt,
                "title": self.title_pt,
                "annotation": self.annotation_pt,
                "panel_tag": self.panel_tag_pt,
            },
            "strokes_pt": {
                "min_floor": self.min_stroke_pt,
                "node_border": self.node_stroke_pt,
                "connector": self.connector_stroke_pt,
            },
            "corner_radius_vu": self.corner_radius_vu,
            "background": self.background_hex,
            "edge_color": self.edge_color,
            "dpi": self.dpi,
            "palette": list(self.palette),
            "palette_source": self.palette_source,
            "role_colors": dict(self.role_colors),
            "inks": {"body": self.body_ink, "accent": self.accent_ink},
            "physical_widths_mm": {
                "landscape": self.default_width_mm,
                "portrait": 89.0,
                "max_height": 170.0,
            },
            "alpha_policy": "premultiplied_opaque_white",
        }


@dataclass
class PanelInput:
    stem: str
    index: int
    panel_letter: str
    svg_path: Path | None = None
    directive: AddedPanelDirective | None = None
    is_added: bool = False


@dataclass
class CaseBundle:
    case_id: str
    title: str
    task_text: str
    case_path: Path | None
    input_root: Path
    work_dir: Path
    out_dir: Path
    result_path: Path
    contract: dict[str, ContractField]
    style: StyleTokenSet
    assets: dict[str, AssetDescriptor]
    terms: list[TermRule]
    panels: list[PanelInput]
    raster_inputs: list[Path]
    warnings: list[str]
    raw_case: dict[str, Any]


def _normalize_hex(raw: Any, fallback: str = "#0072B2") -> str:
    if not isinstance(raw, str):
        return fallback
    token = raw.strip()
    low = token.lower()
    if low in CSS_BASIC_HEX:
        return CSS_BASIC_HEX[low]
    if re.fullmatch(r"#[0-9a-fA-F]{6}", token):
        return token.upper()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", token):
        r, g, b = token[1], token[2], token[3]
        return f"#{r}{r}{g}{g}{b}{b}".upper()
    if re.fullmatch(r"#[0-9a-fA-F]{8}", token):
        r = int(token[1:3], 16)
        g = int(token[3:5], 16)
        b = int(token[5:7], 16)
        a = int(token[7:9], 16) / 255.0
        pr = round(r * a + 255 * (1.0 - a))
        pg = round(g * a + 255 * (1.0 - a))
        pb = round(b * a + 255 * (1.0 - a))
        return f"#{pr:02X}{pg:02X}{pb:02X}"
    m_rgba = re.fullmatch(r"rgba?\s*\(\s*([^)]+)\s*\)", low)
    if m_rgba:
        parts = [p.strip() for p in re.split(r"[,\s/]+", m_rgba.group(1)) if p.strip()]
        if len(parts) >= 3:
            try:
                rgb = [
                    max(0, min(255, int(round(float(p.rstrip("%")) * (2.55 if p.endswith("%") else 1.0)))))
                    for p in parts[:3]
                ]
                a = 1.0
                if len(parts) >= 4:
                    a = float(parts[3].rstrip("%")) / (100.0 if parts[3].endswith("%") else 1.0)
                a = max(0.0, min(1.0, a))
                pr = round(rgb[0] * a + 255 * (1.0 - a))
                pg = round(rgb[1] * a + 255 * (1.0 - a))
                pb = round(rgb[2] * a + 255 * (1.0 - a))
                return f"#{pr:02X}{pg:02X}{pb:02X}"
            except ValueError:
                return fallback
    return fallback


def _is_color_like(val: Any) -> bool:
    if not isinstance(val, str):
        return False
    low = val.strip().lower()
    return low.startswith("#") or low.startswith("rgb") or low in CSS_BASIC_HEX


def sanitize_sans_family(raw_family: str | None) -> str:
    if not raw_family or not isinstance(raw_family, str):
        return DEFAULT_SANS_STACK
    parts: list[str] = []
    for piece in re.split(r"[,;]", raw_family):
        cleaned = piece.strip().strip("'\"")
        low = cleaned.lower()
        if not cleaned or low == "sans-serif":
            continue
        if any(bad in low for bad in BANNED_FONT_TOKENS):
            continue
        if cleaned not in parts:
            parts.append(cleaned)
    for core in ("Arial", "Helvetica", "DejaVu Sans"):
        if not any(p.lower() == core.lower() for p in parts):
            parts.append(core)
    parts.append("sans-serif")
    return ", ".join(parts)


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _parse_float(value: Any, default: float) -> float:
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"[-+]?\d*\.?\d+", str(value))
    return float(match.group(0)) if match else default


def _normalize_orientation(raw: Any) -> str:
    low = str(raw or "").strip().lower()
    if any(k in low for k in ("portrait", "vert", "top-to-bottom", "down", "纵向", "竖")):
        return "portrait"
    if any(k in low for k in ("grid", "matrix", "网格")):
        return "grid"
    return "landscape"


class CaseLoader:
    """Discovers and normalizes all case inputs, style files, icons, and bilingual directives."""

    def __init__(
        self,
        case_path: Path | None,
        input_root: Path | None,
        work_dir: Path,
        result_path: Path,
    ) -> None:
        self.case_path = case_path
        self.input_root = input_root
        self.work_dir = work_dir
        self.result_path = result_path
        self.out_dir = result_path.parent
        self.warnings: list[str] = []

    def load(self) -> CaseBundle:
        resolved_case, effective_root = self._locate_case_and_root()
        raw_case = self._read_json_safe(resolved_case, "case.json") if resolved_case else {}
        manifest_path = self._find_aux_file(effective_root, resolved_case, "input_manifest.json")
        manifest_data = self._read_json_safe(manifest_path, "input_manifest.json") if manifest_path else {}

        case_id = str(
            raw_case.get("case_id")
            or raw_case.get("id")
            or manifest_data.get("case_id")
            or (resolved_case.parent.name if resolved_case else effective_root.name)
            or "unknown-case"
        ).strip()
        title = str(raw_case.get("title") or f"Figure Series {case_id}").strip()
        task_text = self._load_task_text(effective_root, resolved_case, raw_case)

        candidate_files = self._collect_input_files(effective_root, resolved_case, raw_case, manifest_data)
        contract = self._parse_contract(raw_case)

        assets = self._load_assets(effective_root, resolved_case, raw_case, candidate_files)
        terms = self._load_terms(candidate_files)
        style = self._build_style_tokens(resolved_case, raw_case, candidate_files)

        panels, raster_inputs = self._classify_media(candidate_files, assets, raw_case, contract, task_text)

        return CaseBundle(
            case_id=case_id,
            title=title,
            task_text=task_text,
            case_path=resolved_case,
            input_root=effective_root,
            work_dir=self.work_dir,
            out_dir=self.out_dir,
            result_path=self.result_path,
            contract=contract,
            style=style,
            assets=assets,
            terms=terms,
            panels=panels,
            raster_inputs=raster_inputs,
            warnings=list(self.warnings),
            raw_case=raw_case,
        )

    def _locate_case_and_root(self) -> tuple[Path | None, Path]:
        resolved_case: Path | None = None
        if self.case_path is not None:
            if self.case_path.is_file():
                resolved_case = self.case_path.resolve()
            elif self.case_path.is_dir() and (self.case_path / "case.json").is_file():
                resolved_case = (self.case_path / "case.json").resolve()
            else:
                self.warnings.append(f"case_file_missing:{self.case_path.name}")

        if self.input_root is not None and self.input_root.exists():
            root = self.input_root.resolve()
        elif resolved_case is not None:
            root = resolved_case.parent
        elif self.case_path is not None and self.case_path.is_dir():
            root = self.case_path.resolve()
        elif self.case_path is not None:
            root = self.case_path.parent
        else:
            root = Path.cwd()

        if resolved_case is None and root.exists():
            direct = root / "case.json"
            if direct.is_file():
                resolved_case = direct.resolve()
            else:
                for sub in sorted(root.rglob("case.json")):
                    if sub.is_file():
                        resolved_case = sub.resolve()
                        break

        return resolved_case, root

    def _read_json_safe(self, path: Path | None, label: str) -> dict[str, Any]:
        if path is None or not path.is_file():
            return {}
        try:
            text = path.read_text(encoding="utf-8-sig")
            if not text.strip():
                self.warnings.append(f"empty_json:{label}")
                return {}
            data = json.loads(text)
            if isinstance(data, dict):
                return data
            self.warnings.append(f"non_object_json:{label}")
            return {}
        except Exception as exc:
            self.warnings.append(f"malformed_json:{label}:{type(exc).__name__}")
            return {}

    def _find_aux_file(self, root: Path, case_path: Path | None, filename: str) -> Path | None:
        search_dirs: list[Path] = []
        if case_path is not None:
            search_dirs.append(case_path.parent)
        if root not in search_dirs:
            search_dirs.append(root)
        for base in search_dirs:
            direct = base / filename
            if direct.is_file():
                return direct
        if root.exists():
            for hit in sorted(root.rglob(filename)):
                if hit.is_file():
                    return hit
        return None

    def _load_task_text(self, root: Path, case_path: Path | None, raw_case: dict[str, Any]) -> str:
        chunks: list[str] = []
        for key in ("task_instruction", "instructions", "instruction", "prompt", "task", "description", "notes"):
            val = raw_case.get(key)
            if isinstance(val, str) and val.strip():
                chunks.append(val.strip())
        for fname in ("task.md", "task.txt"):
            task_f = self._find_aux_file(root, case_path, fname)
            if task_f is not None:
                try:
                    content = task_f.read_text(encoding="utf-8-sig").strip()
                    if content and content not in chunks:
                        chunks.append(content)
                except Exception as exc:
                    self.warnings.append(f"unreadable_{fname}:{type(exc).__name__}")
        return "\n\n".join(chunks)

    def _resolve_ref(self, ref: str, root: Path, case_path: Path | None) -> Path | None:
        raw = str(ref).strip().replace("\\", "/")
        if not raw:
            return None
        candidate_direct = Path(raw)
        if candidate_direct.is_file():
            return candidate_direct.resolve()

        trimmed = raw
        if trimmed.startswith("/input/"):
            trimmed = trimmed[len("/input/") :]
        elif trimmed.startswith("input/"):
            trimmed = trimmed[len("input/") :]
        trimmed = trimmed.lstrip("/")

        bases: list[Path] = []
        if case_path is not None:
            bases.extend([case_path.parent, case_path.parent / "inputs", case_path.parent / "inputs" / "series"])
        bases.extend([root, root / "inputs", root / "inputs" / "series", root.parent])

        seen: set[Path] = set()
        for base in bases:
            if base in seen or not base.exists():
                continue
            seen.add(base)
            for rel in (trimmed, Path(trimmed).name):
                probe = base / rel
                if probe.is_file():
                    return probe.resolve()
        if root.exists():
            target_name = Path(trimmed).name
            if target_name:
                for hit in sorted(root.rglob(target_name)):
                    if hit.is_file():
                        return hit.resolve()
        return None

    @classmethod
    def _walk_nested_refs(cls, node: Any, out: list[str]) -> None:
        """Recursively discovers file path strings inside case.json while ignoring output_contract."""
        if isinstance(node, dict):
            for k, v in node.items():
                if str(k).lower() in ("output_contract", "outputcontract"):
                    continue
                if isinstance(v, str):
                    low = v.strip().lower()
                    if (
                        (k in ("path", "file", "src", "value", "svg", "source_file", "icon_file") and ("/" in v or "." in v))
                        or low.endswith((".svg", ".json", ".csv", ".tsv", ".png", ".jpg", ".jpeg"))
                    ):
                        out.append(v)
                else:
                    cls._walk_nested_refs(v, out)
        elif isinstance(node, list):
            for item in node:
                cls._walk_nested_refs(item, out)

    def _collect_input_files(
        self,
        root: Path,
        case_path: Path | None,
        raw_case: dict[str, Any],
        manifest_data: dict[str, Any],
    ) -> list[Path]:
        discovered: list[Path] = []
        seen: set[Path] = set()

        def _add(path: Path | None) -> None:
            if path is None or not path.is_file():
                return
            rp = path.resolve()
            if rp not in seen:
                seen.add(rp)
                discovered.append(rp)

        for container in (raw_case, manifest_data):
            for list_key in ("input_files", "files", "inputs", "series_files"):
                items = container.get(list_key)
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, str):
                            _add(self._resolve_ref(item, root, case_path))
                        elif isinstance(item, dict):
                            for path_key in ("path", "file", "src", "value", "source_file"):
                                if isinstance(item.get(path_key), str):
                                    _add(self._resolve_ref(item[path_key], root, case_path))
            for single_key in ("style_file", "style_config", "font_rules", "assets_map", "terms_file"):
                val = container.get(single_key)
                if isinstance(val, str):
                    _add(self._resolve_ref(val, root, case_path))

        # Recursively harvest any deeply nested file references
        nested_refs: list[str] = []
        self._walk_nested_refs(raw_case, nested_refs)
        for ref in nested_refs:
            _add(self._resolve_ref(ref, root, case_path))

        # Scan root and case folder recursively up to bounded depth
        scan_roots: list[Path] = []
        if case_path is not None:
            scan_roots.append(case_path.parent)
        if root.exists() and root not in scan_roots:
            scan_roots.append(root)

        allowed_ext = {".svg", ".json", ".csv", ".tsv", ".md", ".txt"} | RASTER_EXTENSIONS
        skip_dirs = {".git", "__pycache__", "output", "work"}
        for sroot in scan_roots:
            if not sroot.exists():
                continue
            for item in sorted(sroot.rglob("*")):
                if not item.is_file():
                    continue
                try:
                    rel_parts = item.relative_to(sroot).parts
                except ValueError:
                    continue
                if len(rel_parts) > 6 or any(part.startswith(".") or part in skip_dirs for part in rel_parts[:-1]):
                    continue
                if self.out_dir.exists():
                    try:
                        item.resolve().relative_to(self.out_dir.resolve())
                        continue
                    except ValueError:
                        pass
                if item.name.lower() in ("case.json", "result.json"):
                    continue
                if item.suffix.lower() in allowed_ext:
                    _add(item)

        return discovered

    @staticmethod
    def _parse_contract_spec(key: str, spec: Any) -> ContractField:
        if isinstance(spec, str):
            if "|" in spec:
                enum_vals = tuple(
                    s.strip().strip("`\"'()（）[]. ").split()[0]
                    for s in spec.split("|")
                    if s.strip().strip("`\"'()（）[]. ")
                )
                return ContractField(name=key, kind="string", enum_values=enum_vals, raw={"type": "string", "enum": list(enum_vals)})
            return ContractField(name=key, kind=spec.strip().lower(), raw={"type": spec})
        if isinstance(spec, dict):
            kind = str(spec.get("type") or "string").lower()
            val = spec.get("value")
            val_str = str(val).strip() if isinstance(val, str) and val.strip() else None
            # Honor string specs whose explicit value carries a file extension as path targets
            if kind == "string" and val_str and re.search(r"\.[A-Za-z0-9]{2,5}$", val_str):
                kind = "path"
            enum_vals: tuple[str, ...] = ()
            for ek in ("enum", "allowed", "values", "options"):
                eraw = spec.get(ek)
                if isinstance(eraw, list) and eraw:
                    enum_vals = tuple(str(x) for x in eraw)
                    break
            return ContractField(name=key, kind=kind, value=val_str, enum_values=enum_vals, raw=dict(spec))
        return ContractField(name=key, kind="string", raw={})

    def _parse_contract(self, raw_case: dict[str, Any]) -> dict[str, ContractField]:
        raw_contract = raw_case.get("output_contract")
        fields: dict[str, ContractField] = {}
        meta_keys = {"fields", "required_fields", "schema_version"}
        if isinstance(raw_contract, dict) and raw_contract:
            for key, spec in raw_contract.items():
                if key in meta_keys:
                    continue
                fields[key] = self._parse_contract_spec(key, spec)
            nested_fields = raw_contract.get("fields")
            if isinstance(nested_fields, dict):
                for fk, fspec in nested_fields.items():
                    if fk not in fields:
                        fields[fk] = self._parse_contract_spec(fk, fspec)
        if not fields:
            fields = {
                "case_id": ContractField("case_id", "string"),
                "status": ContractField("status", "string"),
                "figures": ContractField("figures", "array"),
                "style_config": ContractField("style_config", "string"),
                "asset_map": ContractField("asset_map", "string"),
            }
        return fields

    def _load_assets(
        self,
        root: Path,
        case_path: Path | None,
        raw_case: dict[str, Any],
        candidate_files: list[Path],
    ) -> dict[str, AssetDescriptor]:
        registry: dict[str, AssetDescriptor] = {}

        def _register_entry(aid: str, info: Any, base_dir: Path | None = None) -> None:
            clean_id = re.sub(r"[^a-zA-Z0-9_\-]+", "_", str(aid).strip()).strip("_")
            if not clean_id:
                return
            if isinstance(info, str):
                fpath = self._resolve_ref(info, base_dir or root, case_path)
                registry[clean_id] = AssetDescriptor(
                    asset_id=clean_id,
                    role=clean_id,
                    file_path=fpath,
                    aliases=(clean_id, clean_id.replace("_", " ")),
                    source_ref=info,
                )
            elif isinstance(info, dict):
                ref = str(info.get("file") or info.get("path") or info.get("svg") or info.get("icon_file") or "").strip()
                fpath = self._resolve_ref(ref, base_dir or root, case_path) if ref else None
                role = str(info.get("role") or info.get("kind") or info.get("type") or clean_id).strip()
                icon_shape = str(info.get("icon")).strip().lower() if isinstance(info.get("icon"), str) and info.get("icon").strip() else None
                alias_bag: list[str] = []
                for k in ("aliases", "match_labels", "labels", "keywords", "names"):
                    raw_aliases = info.get(k)
                    if isinstance(raw_aliases, list):
                        for a in raw_aliases:
                            if isinstance(a, str) and a.strip() and a.strip() not in alias_bag:
                                alias_bag.append(a.strip())
                for extra in (clean_id, clean_id.replace("_", " "), role.replace("_", " ")):
                    if extra and extra not in alias_bag:
                        alias_bag.append(extra)
                prev = registry.get(clean_id)
                if prev is not None:
                    merged_aliases = list(prev.aliases)
                    for a in alias_bag:
                        if a not in merged_aliases:
                            merged_aliases.append(a)
                    registry[clean_id] = AssetDescriptor(
                        asset_id=clean_id,
                        role=role if role != clean_id else prev.role,
                        file_path=fpath or prev.file_path,
                        aliases=tuple(merged_aliases),
                        source_ref=ref or prev.source_ref,
                        icon_shape=icon_shape or prev.icon_shape,
                    )
                else:
                    registry[clean_id] = AssetDescriptor(
                        asset_id=clean_id,
                        role=role,
                        file_path=fpath,
                        aliases=tuple(alias_bag),
                        source_ref=ref or (fpath.name if fpath else clean_id),
                        icon_shape=icon_shape,
                    )

        # 1. Explicit assets_map.json / asset_map.json files
        for path in candidate_files:
            if path.suffix.lower() == ".json" and "asset" in path.stem.lower():
                data = self._read_json_safe(path, path.name)
                if isinstance(data.get("assets"), dict):
                    for k, v in data["assets"].items():
                        _register_entry(k, v, base_dir=path.parent)
                elif isinstance(data.get("assets"), list):
                    for idx, item in enumerate(data["assets"]):
                        if isinstance(item, dict):
                            aid = str(item.get("id") or item.get("asset_id") or item.get("name") or item.get("role") or f"asset_{idx}")
                            _register_entry(aid, item, base_dir=path.parent)
                else:
                    for k, v in data.items():
                        if k not in ("version", "schema", "notes", "style_id", "case_id"):
                            _register_entry(k, v, base_dir=path.parent)

        # 2. Inline case.json assets
        case_assets = raw_case.get("assets") or raw_case.get("asset_map")
        if isinstance(case_assets, dict):
            for k, v in case_assets.items():
                _register_entry(k, v)
        elif isinstance(case_assets, list):
            for idx, item in enumerate(case_assets):
                if isinstance(item, dict):
                    aid = str(
                        item.get("id")
                        or item.get("asset_id")
                        or item.get("asset")
                        or item.get("kind")
                        or item.get("role")
                        or item.get("name")
                        or f"asset_{idx}"
                    )
                    _register_entry(aid, item)

        return registry

    def _load_terms(self, candidate_files: list[Path]) -> list[TermRule]:
        rules_map: dict[str, str] = {}
        tabular_paths = [
            p for p in candidate_files if p.suffix.lower() in (".csv", ".tsv") and "term" in p.stem.lower()
        ]
        if not tabular_paths:
            tabular_paths = [p for p in candidate_files if p.suffix.lower() in (".csv", ".tsv")]

        for tab_path in tabular_paths:
            try:
                raw_text = tab_path.read_text(encoding="utf-8-sig")
                if not raw_text.strip():
                    continue
                delim = "\t" if tab_path.suffix.lower() == ".tsv" else ","
                lines = [ln for ln in raw_text.splitlines() if ln.strip()]
                rows = list(csv.reader(lines, delimiter=delim))
                if not rows:
                    continue
                header = [c.strip().lower() for c in rows[0]]
                src_idx, dst_idx = 0, 1
                start_row = 0
                src_keys = {"source", "from", "original", "raw", "term", "variant", "alias"}
                dst_keys = {"canonical", "to", "normalized", "standard", "preferred", "target"}
                has_hdr = len(header) >= 2 and (any(h in src_keys for h in header) or any(h in dst_keys for h in header))
                if has_hdr:
                    start_row = 1
                    for idx, h in enumerate(header):
                        if h in src_keys:
                            src_idx = idx
                        if h in dst_keys:
                            dst_idx = idx
                elif "term" not in tab_path.stem.lower():
                    # Ignore unrelated non-terminology CSV/TSV tables
                    continue
                for row in rows[start_row:]:
                    if len(row) <= max(src_idx, dst_idx):
                        continue
                    src = row[src_idx].strip()
                    dst = row[dst_idx].strip()
                    if src and dst and src != dst:
                        rules_map[src] = dst
            except Exception as exc:
                self.warnings.append(f"malformed_terms_table:{tab_path.name}:{type(exc).__name__}")

        ordered = [TermRule(s, c) for s, c in rules_map.items()]
        ordered.sort(key=lambda r: (-len(r.source), r.source.lower(), r.canonical))
        return ordered

    def _build_style_tokens(
        self,
        case_path: Path | None,
        raw_case: dict[str, Any],
        candidate_files: list[Path],
    ) -> StyleTokenSet:
        style_dicts: list[dict[str, Any]] = []
        json_candidates = [p for p in candidate_files if p.suffix.lower() == ".json" and p != case_path]

        def _style_priority(p: Path) -> tuple[int, str]:
            low = p.name.lower()
            if low in ("font_rules.json", "fonts.json", "typography.json"):
                return (0, low)
            if low in ("style.json", "style_guide.json", "theme.json"):
                return (1, low)
            return (2, low)

        for sp in sorted(json_candidates, key=_style_priority):
            low = sp.name.lower()
            if "asset" in low or low in ("input_manifest.json", "result.json", "m2_audit.json"):
                continue
            data = self._read_json_safe(sp, sp.name)
            if not data:
                continue
            is_named_style = any(k in sp.stem.lower() for k in ("style", "font", "theme", "palette", "typography"))
            has_style_keys = any(
                k in data for k in ("role_colors", "palette", "font_family", "title_pt", "label_pt", "min_font_pt")
            ) and "file" not in data
            if is_named_style or has_style_keys:
                style_dicts.append(data)

        for case_key in ("font_rules", "style_guide", "style_rules", "style_config", "theme", "style"):
            section = raw_case.get(case_key)
            if isinstance(section, dict):
                style_dicts.append(section)

        font_raw: str | None = raw_case.get("font_family") if isinstance(raw_case.get("font_family"), str) else None
        raw_body_pt: float | None = None
        min_stroke_pt = 0.5
        raw_node_sw: float | None = None
        corner_radius_vu = 8.0
        dpi = 300
        edge_color = "#222222"
        default_width_mm = 183.0
        role_colors: dict[str, str] = {}
        palette_list: list[str] = []
        role_icon_hints: dict[str, str] = {}

        for sd in style_dicts:
            if not font_raw and isinstance(sd.get("font_family"), str) and sd["font_family"].strip():
                font_raw = sd["font_family"]
            ty = sd.get("typography") if isinstance(sd.get("typography"), dict) else {}
            st = sd.get("stroke") if isinstance(sd.get("stroke"), dict) else {}
            nd = sd.get("node") if isinstance(sd.get("node"), dict) else {}

            for bkey in ("body_pt", "label_pt"):
                if sd.get(bkey) is not None and raw_body_pt is None:
                    raw_body_pt = _parse_float(sd.get(bkey), 6.0)
            if ty.get("body_pt") is not None and raw_body_pt is None:
                raw_body_pt = _parse_float(ty.get("body_pt"), 6.0)

            if sd.get("min_stroke_pt") is not None:
                min_stroke_pt = max(0.5, min(1.2, _parse_float(sd.get("min_stroke_pt"), 0.5)))
            for sw_cand in (sd.get("stroke_width"), st.get("node")):
                if isinstance(sw_cand, (int, float)) and float(sw_cand) > 0:
                    raw_node_sw = float(sw_cand)

            rc = sd.get("corner_radius", sd.get("border_radius", nd.get("radius")))
            if isinstance(rc, (int, float)):
                corner_radius_vu = max(2.0, min(16.0, float(rc)))
            if isinstance(sd.get("dpi"), (int, float)):
                dpi = max(300, int(sd["dpi"]))
            if isinstance(sd.get("edge_color"), str) and _is_color_like(sd["edge_color"]):
                edge_color = _normalize_hex(sd["edge_color"], fallback="#222222")
            wmm = sd.get("width_mm") or ty.get("width_mm")
            if wmm in (89, 89.0, 183, 183.0):
                default_width_mm = float(wmm)

            for rk in ("role_colors", "roles"):
                rmap = sd.get(rk)
                if isinstance(rmap, dict):
                    for k, v in rmap.items():
                        if _is_color_like(v):
                            hx = _normalize_hex(v)
                            role_colors[str(k).strip()] = hx
                            if hx not in palette_list:
                                palette_list.append(hx)

            for pk in ("palette", "colors"):
                pv = sd.get(pk)
                if isinstance(pv, dict):
                    for k, v in pv.items():
                        if _is_color_like(v):
                            hx = _normalize_hex(v)
                            role_colors[str(k).strip()] = hx
                            if hx not in palette_list:
                                palette_list.append(hx)
                elif isinstance(pv, list):
                    for v in pv:
                        if _is_color_like(v):
                            hx = _normalize_hex(v)
                            if hx not in palette_list:
                                palette_list.append(hx)

        # Honor top-level case.palette and case.assets[] color/icon hints
        cpal = raw_case.get("palette")
        if isinstance(cpal, dict):
            for k, v in cpal.items():
                if _is_color_like(v):
                    hx = _normalize_hex(v)
                    role_colors.setdefault(str(k).strip(), hx)
                    if hx not in palette_list:
                        palette_list.append(hx)
        elif isinstance(cpal, list):
            for v in cpal:
                if _is_color_like(v):
                    hx = _normalize_hex(v)
                    if hx not in palette_list:
                        palette_list.append(hx)

        case_assets = raw_case.get("assets")
        if isinstance(case_assets, list):
            for item in case_assets:
                if not isinstance(item, dict):
                    continue
                kind = str(item.get("kind") or item.get("role") or item.get("type") or "").strip().lower().replace(" ", "_")
                if not kind:
                    continue
                if isinstance(item.get("icon"), str) and item["icon"].strip():
                    role_icon_hints[kind] = item["icon"].strip().lower()
                if _is_color_like(item.get("color")):
                    hx = _normalize_hex(item["color"])
                    role_colors.setdefault(kind, hx)
                    if hx not in palette_list:
                        palette_list.append(hx)

        font_family = sanitize_sans_family(font_raw or DEFAULT_SANS_STACK)
        body_pt = round(raw_body_pt, 2) if (raw_body_pt is not None and 5.0 <= raw_body_pt <= 7.0) else 6.0
        title_pt = min(7.0, max(6.4, round(body_pt + 0.7, 2)))
        annotation_pt = max(5.4, min(body_pt, round(body_pt - 0.3, 2)))
        panel_tag_pt = 8.0

        node_stroke_pt = max(min_stroke_pt, min(1.5, raw_node_sw if (raw_node_sw and raw_node_sw <= 1.5) else 0.95))
        connector_stroke_pt = max(min_stroke_pt, min(1.2, round(node_stroke_pt * 0.9, 2)))
        bg_hex = "#FFFFFF"

        if palette_list:
            palette_source = "case_style_config"
            final_palette = tuple(palette_list)
        else:
            palette_source = "okabe_ito_default"
            final_palette = OKABE_ITO_PALETTE

        canonical_payload = {
            "font_family": font_family,
            "body_pt": body_pt,
            "title_pt": title_pt,
            "annotation_pt": annotation_pt,
            "panel_tag_pt": panel_tag_pt,
            "min_stroke_pt": min_stroke_pt,
            "node_stroke_pt": node_stroke_pt,
            "connector_stroke_pt": connector_stroke_pt,
            "corner_radius_vu": corner_radius_vu,
            "background": bg_hex,
            "edge_color": edge_color,
            "default_width_mm": default_width_mm,
            "palette": list(final_palette),
            "palette_source": palette_source,
            "role_colors": dict(sorted(role_colors.items())),
        }
        digest = hashlib.sha256(
            json.dumps(canonical_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:12]
        style_id = f"sty-{digest}"

        return StyleTokenSet(
            style_id=style_id,
            font_family=font_family,
            body_pt=body_pt,
            title_pt=title_pt,
            annotation_pt=annotation_pt,
            panel_tag_pt=panel_tag_pt,
            min_stroke_pt=min_stroke_pt,
            node_stroke_pt=node_stroke_pt,
            connector_stroke_pt=connector_stroke_pt,
            corner_radius_vu=corner_radius_vu,
            background_hex=bg_hex,
            dpi=dpi,
            palette=final_palette,
            role_colors=role_colors,
            palette_source=palette_source,
            edge_color=edge_color,
            default_width_mm=default_width_mm,
            role_icon_hints=role_icon_hints,
        )

    def _inspect_svg_metrics(self, svg_path: Path) -> tuple[bool, float, float, int, int]:
        """Returns (is_valid, vb_w, vb_h, text_count, node_group_count)."""
        try:
            raw = svg_path.read_text(encoding="utf-8-sig")
            if not raw.strip():
                self.warnings.append(f"empty_svg:{svg_path.name}")
                return False, 0.0, 0.0, 0, 0
            root = ET.fromstring(raw)
        except Exception as exc:
            self.warnings.append(f"corrupt_svg:{svg_path.name}:{type(exc).__name__}")
            return False, 0.0, 0.0, 0, 0

        if _strip_ns(root.tag).lower() != "svg":
            self.warnings.append(f"non_svg_root:{svg_path.name}")
            return False, 0.0, 0.0, 0, 0

        vb_w, vb_h = 0.0, 0.0
        vb = root.attrib.get("viewBox") or root.attrib.get("viewbox")
        if vb:
            nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", vb)]
            if len(nums) >= 4:
                vb_w, vb_h = abs(nums[2]), abs(nums[3])
        if vb_w <= 0 or vb_h <= 0:
            vb_w = _parse_float(root.attrib.get("width"), 64.0)
            vb_h = _parse_float(root.attrib.get("height"), 64.0)

        text_count = 0
        node_groups = 0
        for elem in root.iter():
            tag = _strip_ns(elem.tag).lower()
            if tag == "text":
                if "".join(elem.itertext()).strip():
                    text_count += 1
            elif tag == "g":
                has_shape = any(
                    _strip_ns(c.tag).lower() in ("rect", "circle", "ellipse", "polygon")
                    for c in list(elem)
                )
                has_txt = any(_strip_ns(c.tag).lower() == "text" for c in list(elem))
                if has_shape and has_txt:
                    node_groups += 1
        return True, vb_w, vb_h, text_count, node_groups

    def _classify_media(
        self,
        candidate_files: list[Path],
        assets: dict[str, AssetDescriptor],
        raw_case: dict[str, Any],
        contract: dict[str, ContractField],
        task_text: str,
    ) -> tuple[list[PanelInput], list[Path]]:
        explicit_icon_paths: set[Path] = {
            a.file_path.resolve() for a in assets.values() if a.file_path is not None and a.file_path.exists()
        }
        svg_files = [p for p in candidate_files if p.suffix.lower() == ".svg"]
        raster_inputs = [p for p in candidate_files if p.suffix.lower() in RASTER_EXTENSIONS]

        panel_svgs: list[Path] = []
        fallback_svgs: list[Path] = []

        for sp in svg_files:
            rp = sp.resolve()
            if rp in explicit_icon_paths:
                continue
            valid, vb_w, vb_h, text_count, node_groups = self._inspect_svg_metrics(rp)
            if not valid:
                continue
            stem_low = rp.stem.lower()
            is_small = max(vb_w, vb_h) <= 128.0
            looks_icon_name = any(h in stem_low for h in ICON_STEM_HINTS) and not any(
                p in stem_low for p in ("series", "fig", "panel", "workflow", "pipeline", "diagram", "ecat")
            )
            if (is_small and text_count == 0 and node_groups == 0) or (looks_icon_name and node_groups <= 1 and text_count <= 1):
                aid = re.sub(r"[^a-zA-Z0-9_\-]+", "_", rp.stem).strip("_")
                if aid and aid not in assets:
                    assets[aid] = AssetDescriptor(
                        asset_id=aid,
                        role=aid,
                        file_path=rp,
                        aliases=(aid, aid.replace("_", " ")),
                        source_ref=rp.name,
                    )
                explicit_icon_paths.add(rp)
                continue
            if node_groups >= 1 or text_count >= 1 or max(vb_w, vb_h) > 128.0:
                panel_svgs.append(rp)
            else:
                fallback_svgs.append(rp)

        if not panel_svgs and fallback_svgs:
            panel_svgs.extend(fallback_svgs)

        declared_order: list[str] = []
        for k in ("input_files", "files", "series_files"):
            arr = raw_case.get(k)
            if isinstance(arr, list):
                for item in arr:
                    s = item.get("path") if isinstance(item, dict) else (item if isinstance(item, str) else None)
                    if isinstance(s, str):
                        declared_order.append(Path(s).name.lower())
        panel_svgs.sort(
            key=lambda p: (
                declared_order.index(p.name.lower()) if p.name.lower() in declared_order else 9999,
                p.name.lower(),
            )
        )

        panels: list[PanelInput] = []
        panel_by_stem: dict[str, int] = {}
        for sp in panel_svgs:
            stem = sp.stem
            if stem in panel_by_stem:
                continue
            idx = len(panels)
            letter = chr(ord("a") + (idx % 26))
            panel_by_stem[stem] = idx
            panels.append(PanelInput(stem=stem, index=idx, panel_letter=letter, svg_path=sp, is_added=False))

        # Apply structured inline figures and bilingual task/contract directives (including true in-place replacements!)
        directives = self._extract_structured_directives(raw_case, contract, task_text, set(panel_by_stem.keys()))
        for directive in directives:
            if directive.stem in panel_by_stem:
                if directive.action == "replace":
                    slot_idx = panel_by_stem[directive.stem]
                    prev = panels[slot_idx]
                    panels[slot_idx] = PanelInput(
                        stem=directive.stem,
                        index=prev.index,
                        panel_letter=prev.panel_letter,
                        svg_path=None,
                        directive=directive,
                        is_added=True,
                    )
                continue
            idx = len(panels)
            letter = chr(ord("a") + (idx % 26))
            panel_by_stem[directive.stem] = idx
            panels.append(
                PanelInput(
                    stem=directive.stem,
                    index=idx,
                    panel_letter=letter,
                    svg_path=None,
                    directive=directive,
                    is_added=(directive.action in ("add", "replace")),
                )
            )

        return panels, raster_inputs

    @staticmethod
    def _normalize_inline_nodes_and_edges(item: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        node_keys = ("nodes", "objects", "elements", "components", "items", "steps", "stages")
        raw_nodes: list[Any] = []
        for nk in node_keys:
            cand = item.get(nk)
            if isinstance(cand, list) and cand:
                raw_nodes = cand
                break

        norm_nodes: list[dict[str, Any]] = []
        for n_idx, n in enumerate(raw_nodes):
            if isinstance(n, str):
                norm_nodes.append({"id": f"N{n_idx + 1}", "label": n.strip(), "detail": "", "role": "", "asset": ""})
            elif isinstance(n, dict):
                nid = str(n.get("id") or n.get("node_id") or f"N{n_idx + 1}")
                lbl = str(n.get("label") or n.get("title") or n.get("text") or n.get("name") or nid).strip()
                det = str(n.get("detail") or n.get("note") or "").strip()
                role = str(n.get("role") or n.get("kind") or n.get("type") or "").strip()
                asset = str(n.get("asset") or n.get("asset_id") or "").strip()
                norm_nodes.append({"id": nid, "label": lbl, "detail": det, "role": role, "asset": asset})

        id_list = [nd["id"] for nd in norm_nodes]
        id_set = set(id_list)

        def _resolve_ref_id(ref: Any) -> str:
            s = str(ref or "").strip()
            if s in id_set:
                return s
            if s.isdigit():
                pos = int(s) - 1
                if 0 <= pos < len(id_list):
                    return id_list[pos]
            return s

        raw_edges = item.get("edges") or item.get("links") or item.get("relations")
        norm_edges: list[dict[str, Any]] = []
        if isinstance(raw_edges, list):
            for e in raw_edges:
                if isinstance(e, dict):
                    src = _resolve_ref_id(e.get("source") or e.get("from") or e.get("src"))
                    dst = _resolve_ref_id(e.get("target") or e.get("to") or e.get("dst"))
                    lbl = str(e.get("label") or "").strip()
                    if src and dst and src != dst:
                        norm_edges.append({"source": src, "target": dst, "label": lbl})
                elif isinstance(e, (list, tuple)) and len(e) >= 2:
                    src = _resolve_ref_id(e[0])
                    dst = _resolve_ref_id(e[1])
                    lbl = str(e[2]).strip() if len(e) > 2 else ""
                    if src and dst and src != dst:
                        norm_edges.append({"source": src, "target": dst, "label": lbl})
        return norm_nodes, norm_edges

    def _extract_structured_directives(
        self,
        raw_case: dict[str, Any],
        contract: dict[str, ContractField],
        task_text: str,
        existing_stems: set[str],
    ) -> list[AddedPanelDirective]:
        directives: list[AddedPanelDirective] = []
        seen_new: set[str] = set()
        seen_replace: set[str] = set()

        # 1. Explicit structured figure/panel definitions inside case.json (all schema aliases!)
        inline_groups: list[tuple[str, str]] = [
            ("figures", "provided"),
            ("figure_series", "provided"),
            ("series", "provided"),
            ("panels", "provided"),
            ("figure_set", "provided"),
            ("existing_figures", "provided"),
            ("added_panels", "add"),
            ("new_panels", "add"),
            ("figures_to_add", "add"),
            ("add_figures", "add"),
            ("added_figures", "add"),
            ("new_figures", "add"),
            ("figures_to_replace", "replace"),
            ("replace_figures", "replace"),
        ]
        for key, default_action in inline_groups:
            items = raw_case.get(key)
            if not isinstance(items, list):
                continue
            for idx, raw_item in enumerate(items):
                if not isinstance(raw_item, dict):
                    continue
                item = dict(raw_item)
                if isinstance(item.get("figure"), dict) and not any(
                    isinstance(item.get(nk), list) and item.get(nk)
                    for nk in ("nodes", "objects", "elements", "components", "items", "steps", "stages")
                ):
                    merged = dict(item["figure"])
                    for kk, vv in item.items():
                        if kk != "figure":
                            merged.setdefault(kk, vv)
                    item = merged

                norm_nodes, norm_edges = self._normalize_inline_nodes_and_edges(item)
                if not norm_nodes:
                    continue
                stem = Path(
                    str(item.get("file") or item.get("stem") or item.get("id") or item.get("figure_id") or item.get("name") or f"figure-{idx + 1:02d}")
                ).stem
                action = str(item.get("action") or default_action).strip().lower()
                if action == "replace":
                    if stem in seen_replace:
                        continue
                    seen_replace.add(stem)
                else:
                    if stem in existing_stems or stem in seen_new:
                        continue
                    seen_new.add(stem)

                directives.append(
                    AddedPanelDirective(
                        stem=stem,
                        title=str(item.get("title") or stem.replace("_", " ").title()),
                        orientation=_normalize_orientation(item.get("orientation") or item.get("direction")),
                        nodes=norm_nodes,
                        edges=norm_edges,
                        source_hint=f"case.{key}",
                        action=action,
                    )
                )

        claimed_stems = set(existing_stems) | seen_new | seen_replace

        # 2. Parse task.md for requested added/new/replaced panels (JSON blocks, Chinese & English specs)
        requested_stems: list[str] = []
        if task_text:
            for block in re.findall(r"```json\s*(\{.*?\}|\[.*?\])\s*```", task_text, flags=re.DOTALL | re.IGNORECASE):
                try:
                    parsed = json.loads(block)
                    candidates = parsed if isinstance(parsed, list) else [parsed]
                    for obj in candidates:
                        if not isinstance(obj, dict):
                            continue
                        norm_nodes, norm_edges = self._normalize_inline_nodes_and_edges(obj)
                        if not norm_nodes:
                            continue
                        stem = Path(str(obj.get("stem") or obj.get("file") or obj.get("id") or "series_c")).stem
                        if stem in claimed_stems:
                            continue
                        claimed_stems.add(stem)
                        directives.append(
                            AddedPanelDirective(
                                stem=stem,
                                title=str(obj.get("title") or stem.replace("_", " ").title()),
                                orientation=_normalize_orientation(obj.get("orientation") or obj.get("direction")),
                                nodes=norm_nodes,
                                edges=norm_edges,
                                source_hint="task_json_block",
                                action=str(obj.get("action") or "add").lower(),
                            )
                        )
                except Exception:
                    pass

            # Pattern A: explicit .svg filename after add/new/replace verb
            add_svg_pattern = re.compile(
                r"(?:add|create|new|append|generate|synthesize|replace|新增|添加|补充|增补|生成|替换)"
                r"[^\n.;]{0,80}?([A-Za-z0-9_\-]+\.svg)",
                flags=re.IGNORECASE,
            )
            for m in add_svg_pattern.finditer(task_text):
                st = Path(m.group(1)).stem
                if st not in claimed_stems and st not in requested_stems:
                    requested_stems.append(st)

            # Pattern B: Chinese/English action verb + backticked stem (with or without panel/figure noun)
            skip_tokens = {
                "style_id", "case_id", "result", "style_config", "asset_map", "figure",
                "output_contract", "m2_audit", "assets_map", "terms", "style",
            }
            verb_backtick_pattern = re.compile(
                r"(?:(?:add|create|new|append|generate|synthesize|replace)[^\n.;]{0,65}?(?:panel|figure|diagram|chart)[^\n`\"']{0,24}?|"
                r"(?:新增|添加|补充|增补|生成|替换)[^\n.;]{0,45}?)"
                r"[`\"']([A-Za-z][A-Za-z0-9_\-]{2,63})(?:\.svg)?[`\"']",
                flags=re.IGNORECASE,
            )
            for m in verb_backtick_pattern.finditer(task_text):
                raw_tok = m.group(1).strip()
                st = Path(raw_tok).stem
                if st.lower() in skip_tokens:
                    continue
                if st not in claimed_stems and st not in requested_stems:
                    requested_stems.append(st)

            # Pattern C: Chinese fallback when "新增" and "节点清单" both appear
            if not requested_stems and "新增" in task_text and "节点清单" in task_text:
                tail = task_text[task_text.index("新增") :]
                m_any = re.search(r"`([A-Za-z][A-Za-z0-9_\-]{2,60})(?:\.svg)?`", tail)
                if m_any:
                    st = Path(m_any.group(1)).stem
                    if st.lower() not in skip_tokens and st not in claimed_stems:
                        requested_stems.append(st)

        # 3. Check output_contract path fields requesting an .svg not yet scheduled
        for cf in contract.values():
            if cf.kind == "path" and cf.value and cf.value.lower().endswith(".svg"):
                st = Path(cf.value).stem
                if st not in claimed_stems and st not in requested_stems and st.lower() != "figure":
                    requested_stems.append(st)

        # Build directives for requested stems by parsing Chinese/English bullets or arrow chains
        for st in requested_stems:
            if st in claimed_stems:
                continue
            claimed_stems.add(st)
            extracted_nodes, extracted_edges, extracted_title, extracted_orient = self._parse_prose_panel_spec(
                task_text, st
            )
            is_replace = bool(
                re.search(rf"(?:replace|替换)[^\n.;]{{0,40}}{re.escape(st)}", task_text, flags=re.IGNORECASE)
            )
            directives.append(
                AddedPanelDirective(
                    stem=st,
                    title=extracted_title,
                    orientation=extracted_orient,
                    nodes=extracted_nodes,
                    edges=extracted_edges,
                    source_hint="task_or_contract",
                    action="replace" if is_replace else "add",
                )
            )

        return directives

    @staticmethod
    def _parse_edges_clause(body: str) -> list[dict[str, str]]:
        """Parses English and Chinese directed edge specs (`C1 -> C2` (`align`), `N1 -> N2`（标签 `flow`）)."""
        edges: list[dict[str, str]] = []
        edge_pat = re.compile(
            r"[`\"']?([A-Za-z0-9_\-]+)\s*(?:--\[([^\]]+)\]-->|->|→)\s*([A-Za-z0-9_\-]+)[`\"']?"
            r"(?:\s*[（(]\s*(?:标签\s*)?[`\"']?([^)）`\"']+)[`\"']?\s*[)）])?"
        )
        for m in edge_pat.finditer(body):
            src, bracket_lbl, dst, paren_lbl = m.group(1), m.group(2), m.group(3), m.group(4)
            lbl = (bracket_lbl or paren_lbl or "").strip().strip("`\"'")
            edges.append({"source": src.strip(), "target": dst.strip(), "label": lbl})
        return edges

    def _parse_prose_panel_spec(
        self, task_text: str, stem: str
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str, str]:
        title = f"Panel {stem.replace('_', ' ').title()}"
        orientation = "landscape"
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []

        lines = task_text.splitlines()
        block_lines: list[str] = []
        anchor_idx: int | None = None
        for idx, ln in enumerate(lines):
            if stem.lower() in ln.lower():
                anchor_idx = idx
                break

        if anchor_idx is not None:
            header_ln = lines[anchor_idx]
            block_lines.append(header_ln)
            m_title = re.search(
                r"(?:titled|title\s*[=：:]|标题\s*[：:])\s*[`\"']([^`\"'\n]+)[`\"']",
                header_ln,
                flags=re.IGNORECASE,
            )
            if m_title:
                title = m_title.group(1).strip()
            if re.search(r"\b(?:vertical|portrait)\b|纵向|竖向", header_ln, flags=re.IGNORECASE):
                orientation = "portrait"
            elif re.search(r"\b(?:grid|matrix)\b|网格", header_ln, flags=re.IGNORECASE):
                orientation = "grid"

            for follow in lines[anchor_idx + 1 : min(len(lines), anchor_idx + 45)]:
                stripped = follow.strip()
                if not stripped:
                    if len(block_lines) > 1:
                        break
                    continue
                if re.search(r"(?:新增|添加|补充|add|new).{0,45}?`[A-Za-z0-9_\-]{2,60}`", follow, flags=re.IGNORECASE):
                    break
                if re.match(r"^(?:#{1,6}\s|\d+[.、)]\s+\S)", follow) and "节点" not in follow and "连线" not in follow:
                    break
                block_lines.append(follow)
        else:
            for idx, ln in enumerate(lines):
                if "qc" in ln.lower() or "->" in ln or "→" in ln:
                    block_lines.extend(lines[idx : min(len(lines), idx + 10)])

        block_text = "\n".join(block_lines)
        # Check body lines for Chinese/English title and orientation declarations too
        m_body_title = re.search(
            r"(?:标题|title)\s*[：:=]\s*[`\"']([^`\"'\n]+)[`\"']",
            block_text,
            flags=re.IGNORECASE,
        )
        if m_body_title:
            title = m_body_title.group(1).strip()
        m_body_orient = re.search(
            r"(?:布局方向|方向|orientation)\s*[：:=]\s*[`\"']?([A-Za-z_\-]+|横向|纵向|竖向|网格)",
            block_text,
            flags=re.IGNORECASE,
        )
        if m_body_orient:
            orientation = _normalize_orientation(m_body_orient.group(1))

        # 1. Priority parser: Markdown bullet/backticked node specs (both English and Chinese metadata!)
        bullet_nodes: list[dict[str, Any]] = []
        bullet_edges: list[dict[str, Any]] = []
        non_node_keys = {
            "edges", "edge", "links", "link", "title", "orientation", "note", "notes", "style", "layout",
            "标题", "布局方向", "连线", "节点清单",
        }
        bullet_pat = re.compile(r"^\s*(?:[-*•]|\d+[.)、])?\s*[`\"']([A-Za-z0-9_\-]{1,28})[`\"']\s*[:：]\s*(.+?)\s*$")
        plain_bullet_pat = re.compile(r"^\s*[-*•]\s*([A-Za-z0-9_\-]{1,28})\s*[:：]\s*(.+?)\s*$")

        for ln in block_lines[1:] if anchor_idx is not None else block_lines:
            # Extract explicit Edges / 连线 lines first
            m_edge_line = re.match(r"^\s*(?:[-*•]|\d+[.)、])?\s*(?:edges?|links?|连线|边)\s*[:：]\s*(.+)$", ln, flags=re.IGNORECASE)
            if m_edge_line:
                bullet_edges.extend(self._parse_edges_clause(m_edge_line.group(1)))
                continue
            # Also catch standalone backticked arrow edge lines (`N1 -> N2`（标签 `flow`）)
            if re.search(r"`[A-Za-z0-9_\-]+\s*(?:->|→)\s*[A-Za-z0-9_\-]+`", ln):
                bullet_edges.extend(self._parse_edges_clause(ln))
                continue

            m_node = bullet_pat.match(ln) or plain_bullet_pat.match(ln)
            if not m_node:
                continue
            key_tok = m_node.group(1).strip()
            rest = m_node.group(2).strip()
            if key_tok.lower() in non_node_keys:
                continue

            role_val = ""
            asset_val = ""
            label_raw = rest

            # Case 1a: Chinese backticked label + Chinese metadata: `Label`（角色 `r`，素材 `a`）
            m_bt_lbl = re.match(r"^`([^`]+)`(.*)$", rest)
            if m_bt_lbl:
                label_raw = m_bt_lbl.group(1).strip()
                tail_meta = m_bt_lbl.group(2)
                mr_zh = re.search(r"角色\s*[=：:]?\s*`([^`]+)`", tail_meta)
                ma_zh = re.search(r"素材\s*[=：:]?\s*`([^`]+)`", tail_meta)
                mr_en = re.search(r"\b(?:role|kind)\s*=\s*[`\"']?([^,)`\"']+)[`\"']?", tail_meta, flags=re.IGNORECASE)
                ma_en = re.search(r"\b(?:asset_id|asset)\s*=\s*[`\"']?([^,)`\"']+)[`\"']?", tail_meta, flags=re.IGNORECASE)
                if mr_zh:
                    role_val = mr_zh.group(1).strip()
                elif mr_en:
                    role_val = mr_en.group(1).strip()
                if ma_zh:
                    asset_val = ma_zh.group(1).strip()
                elif ma_en:
                    asset_val = ma_en.group(1).strip()
            else:
                meta_m = re.search(
                    r"[（(]([^()（）]*(?:(?:\b(?:role|asset|asset_id|kind)\s*=)|角色|素材)[^()（）]*)[)）]\s*[.;。]?\s*$",
                    rest,
                    flags=re.IGNORECASE,
                )
                if meta_m:
                    meta_str = meta_m.group(1)
                    rm = re.search(r"(?:\b(?:role|kind)\s*=|角色\s*[=：:]?)\s*[`\"']?([^,，)`\"'）]+)[`\"']?", meta_str, flags=re.IGNORECASE)
                    am = re.search(r"(?:\b(?:asset_id|asset)\s*=|素材\s*[=：:]?)\s*[`\"']?([^,，)`\"'）]+)[`\"']?", meta_str, flags=re.IGNORECASE)
                    if rm:
                        role_val = rm.group(1).strip()
                    if am:
                        asset_val = am.group(1).strip()
                    label_raw = rest[: meta_m.start()].strip()

            clean_label = label_raw.strip().rstrip(".;。").strip().strip("`\"'").strip()
            if clean_label:
                bullet_nodes.append(
                    {
                        "id": key_tok,
                        "label": clean_label,
                        "detail": "",
                        "role": role_val,
                        "asset": asset_val,
                    }
                )

        if bullet_nodes:
            nodes = bullet_nodes
            if bullet_edges:
                valid_ids = {n["id"] for n in nodes}
                edges = [e for e in bullet_edges if e["source"] in valid_ids and e["target"] in valid_ids]
            if not edges and len(nodes) >= 2:
                for e_idx in range(len(nodes) - 1):
                    edges.append({"source": nodes[e_idx]["id"], "target": nodes[e_idx + 1]["id"], "label": ""})
            return nodes, edges, title, orientation

        # 2. Secondary parser: inline arrow chain (`Node A --[edge]--> Node B -> Node C`)
        for ln in block_lines:
            if re.match(r"^\s*[-*•]?\s*(?:edges?|links?|连线|边)\s*[:：]", ln, flags=re.IGNORECASE):
                continue
            cleaned = re.sub(r"^[\-\*\d\.\)\s]+", "", ln).strip()
            if "->" in cleaned or "→" in cleaned:
                parts = re.split(r"\s*(?:--\[([^\]]+)\]-->|->|→)\s*", cleaned)
                step_labels: list[str] = []
                edge_labels: list[str] = []
                i = 0
                while i < len(parts):
                    token = (parts[i] or "").strip().strip("`\"'.,;:")
                    if ":" in token and i == 0:
                        prefix, rest = token.rsplit(":", 1)
                        if rest.strip() and (
                            len(prefix) <= 36
                            or ".svg" in prefix.lower()
                            or any(w in prefix.lower() for w in ("add", "panel", "harmonize", "workflow", "新增", "补充"))
                        ):
                            token = rest.strip()
                    if token:
                        step_labels.append(token)
                    if i + 1 < len(parts):
                        edge_labels.append((parts[i + 1] or "").strip())
                    i += 2
                if len(step_labels) >= 2:
                    for n_idx, lbl in enumerate(step_labels[:8]):
                        nodes.append({"id": f"{stem}-node-{n_idx + 1}", "label": lbl, "detail": ""})
                    for e_idx in range(len(nodes) - 1):
                        elbl = edge_labels[e_idx] if e_idx < len(edge_labels) else ""
                        edges.append(
                            {
                                "source": nodes[e_idx]["id"],
                                "target": nodes[e_idx + 1]["id"],
                                "label": elbl,
                            }
                        )
                    break

        if not nodes:
            if "qc" in stem.lower() or "check" in stem.lower() or "series_c" in stem.lower():
                title = f"{stem.replace('_', ' ').title()}: Quality Control Workflow"
                default_labels = [
                    "Sample Input Verification",
                    "Instrument Calibration Check",
                    "Output Quality Assurance",
                ]
            else:
                default_labels = [
                    "Input Preparation",
                    "Primary Processing",
                    "Validated Output",
                ]
            for n_idx, lbl in enumerate(default_labels):
                nodes.append({"id": f"{stem}-node-{n_idx + 1}", "label": lbl, "detail": ""})
            for e_idx in range(len(nodes) - 1):
                edges.append({"source": nodes[e_idx]["id"], "target": nodes[e_idx + 1]["id"], "label": ""})
            self.warnings.append(f"synthesized_default_nodes_for:{stem}")

        return nodes, edges, title, orientation
