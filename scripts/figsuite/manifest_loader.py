"""Case bundle, manifest, style token, icon registry, and task directive loader."""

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
)

RASTER_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".bmp"}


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
            "dpi": self.dpi,
            "palette": list(self.palette),
            "palette_source": self.palette_source,
            "role_colors": dict(self.role_colors),
            "inks": {"body": self.body_ink, "accent": self.accent_ink},
            "physical_widths_mm": {"landscape": 183.0, "portrait": 89.0, "max_height": 170.0},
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
    return fallback


def sanitize_sans_family(raw_family: str | None) -> str:
    if not raw_family or not isinstance(raw_family, str):
        return DEFAULT_SANS_STACK
    parts: list[str] = []
    for piece in raw_family.split(","):
        cleaned = piece.strip().strip("'\"")
        low = cleaned.lower()
        if not cleaned:
            continue
        if low == "sans-serif":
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
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def _parse_float(value: Any, default: float) -> float:
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"[-+]?\d*\.?\d+", str(value))
    return float(match.group(0)) if match else default


class CaseLoader:
    """Discovers and normalizes all case inputs, style files, icons, and directives."""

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
            or manifest_data.get("case_id")
            or (resolved_case.parent.name if resolved_case else effective_root.name)
            or "unknown-case"
        ).strip()
        title = str(raw_case.get("title") or f"Figure Series {case_id}").strip()
        task_text = self._load_task_text(effective_root, resolved_case, raw_case)

        candidate_files = self._collect_input_files(effective_root, resolved_case, raw_case, manifest_data)
        contract = self._parse_contract(raw_case)

        assets = self._load_assets(effective_root, resolved_case, raw_case, candidate_files)
        terms = self._load_terms(effective_root, resolved_case, candidate_files)
        style = self._build_style_tokens(effective_root, resolved_case, raw_case, candidate_files)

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
        for key in ("task_instruction", "instructions", "prompt", "task", "description", "notes"):
            val = raw_case.get(key)
            if isinstance(val, str) and val.strip():
                chunks.append(val.strip())
        task_md = self._find_aux_file(root, case_path, "task.md")
        if task_md is not None:
            try:
                content = task_md.read_text(encoding="utf-8-sig").strip()
                if content:
                    chunks.append(content)
            except Exception as exc:
                self.warnings.append(f"unreadable_task_md:{type(exc).__name__}")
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
            bases.append(case_path.parent)
            bases.append(case_path.parent / "inputs")
            bases.append(case_path.parent / "inputs" / "series")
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
            for hit in sorted(root.rglob(target_name)):
                if hit.is_file():
                    return hit.resolve()
        return None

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
                            for path_key in ("path", "file", "src", "value"):
                                if isinstance(item.get(path_key), str):
                                    _add(self._resolve_ref(item[path_key], root, case_path))
            for single_key in ("style_file", "style_config", "font_rules", "assets_map", "terms_file"):
                val = container.get(single_key)
                if isinstance(val, str):
                    _add(self._resolve_ref(val, root, case_path))

        # Scan root and case folder recursively up to reasonable depth
        scan_roots: list[Path] = []
        if case_path is not None:
            scan_roots.append(case_path.parent)
        if root.exists() and root not in scan_roots:
            scan_roots.append(root)

        allowed_ext = {".svg", ".json", ".csv", ".md", ".txt"} | RASTER_EXTENSIONS
        for sroot in scan_roots:
            if not sroot.exists():
                continue
            for item in sorted(sroot.rglob("*")):
                if not item.is_file():
                    continue
                if any(part.startswith(".") or part == "__pycache__" for part in item.parts):
                    continue
                if self.out_dir.exists():
                    try:
                        item.resolve().relative_to(self.out_dir.resolve())
                        continue
                    except ValueError:
                        pass
                if item.suffix.lower() in allowed_ext:
                    _add(item)

        return discovered

    def _parse_contract(self, raw_case: dict[str, Any]) -> dict[str, ContractField]:
        raw_contract = raw_case.get("output_contract")
        fields: dict[str, ContractField] = {}
        if isinstance(raw_contract, dict) and raw_contract:
            for key, spec in raw_contract.items():
                if isinstance(spec, str):
                    fields[key] = ContractField(name=key, kind=spec.lower(), raw={"type": spec})
                elif isinstance(spec, dict):
                    kind = str(spec.get("type") or "string").lower()
                    val = spec.get("value")
                    val_str = str(val) if isinstance(val, str) and val.strip() else None
                    enum_raw = spec.get("enum") or spec.get("allowed") or ()
                    enum_vals = tuple(str(x) for x in enum_raw) if isinstance(enum_raw, list) else ()
                    fields[key] = ContractField(
                        name=key,
                        kind=kind,
                        value=val_str,
                        enum_values=enum_vals,
                        raw=dict(spec),
                    )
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

        def _register_entry(aid: str, info: Any) -> None:
            clean_id = re.sub(r"[^a-zA-Z0-9_\-]+", "_", str(aid).strip()).strip("_")
            if not clean_id:
                return
            if isinstance(info, str):
                fpath = self._resolve_ref(info, root, case_path)
                registry[clean_id] = AssetDescriptor(
                    asset_id=clean_id,
                    role=clean_id,
                    file_path=fpath,
                    aliases=(clean_id, clean_id.replace("_", " ")),
                    source_ref=info,
                )
            elif isinstance(info, dict):
                ref = str(info.get("file") or info.get("path") or info.get("svg") or "").strip()
                fpath = self._resolve_ref(ref, root, case_path) if ref else None
                role = str(info.get("role") or info.get("kind") or clean_id).strip()
                alias_bag: list[str] = []
                for k in ("aliases", "match_labels", "labels", "keywords", "names"):
                    raw_aliases = info.get(k)
                    if isinstance(raw_aliases, list):
                        for a in raw_aliases:
                            if isinstance(a, str) and a.strip():
                                alias_bag.append(a.strip())
                for extra in (clean_id, clean_id.replace("_", " "), role.replace("_", " ")):
                    if extra and extra not in alias_bag:
                        alias_bag.append(extra)
                registry[clean_id] = AssetDescriptor(
                    asset_id=clean_id,
                    role=role,
                    file_path=fpath,
                    aliases=tuple(alias_bag),
                    source_ref=ref or (fpath.name if fpath else clean_id),
                )

        # 1. Explicit assets_map.json files
        for path in candidate_files:
            if path.suffix.lower() == ".json" and "asset" in path.stem.lower():
                data = self._read_json_safe(path, path.name)
                if isinstance(data.get("assets"), dict):
                    for k, v in data["assets"].items():
                        _register_entry(k, v)
                elif isinstance(data.get("assets"), list):
                    for idx, item in enumerate(data["assets"]):
                        if isinstance(item, dict):
                            aid = str(item.get("id") or item.get("asset_id") or item.get("name") or f"asset_{idx}")
                            _register_entry(aid, item)
                else:
                    for k, v in data.items():
                        if k not in ("version", "schema", "notes", "style_id"):
                            _register_entry(k, v)

        # 2. Inline case.json assets
        case_assets = raw_case.get("assets") or raw_case.get("asset_map")
        if isinstance(case_assets, dict):
            for k, v in case_assets.items():
                _register_entry(k, v)
        elif isinstance(case_assets, list):
            for idx, item in enumerate(case_assets):
                if isinstance(item, dict):
                    aid = str(item.get("id") or item.get("asset_id") or item.get("name") or f"asset_{idx}")
                    _register_entry(aid, item)

        return registry

    def _load_terms(
        self,
        root: Path,
        case_path: Path | None,
        candidate_files: list[Path],
    ) -> list[TermRule]:
        rules_map: dict[str, str] = {}
        csv_paths = [p for p in candidate_files if p.suffix.lower() == ".csv" and "term" in p.stem.lower()]
        if not csv_paths:
            csv_paths = [p for p in candidate_files if p.suffix.lower() == ".csv"]

        for csv_path in csv_paths:
            try:
                raw_text = csv_path.read_text(encoding="utf-8-sig")
                if not raw_text.strip():
                    continue
                lines = [ln for ln in raw_text.splitlines() if ln.strip()]
                reader = csv.reader(lines)
                rows = list(reader)
                if not rows:
                    continue
                header = [c.strip().lower() for c in rows[0]]
                src_idx, dst_idx = 0, 1
                start_row = 0
                src_keys = {"source", "from", "original", "raw", "term", "variant", "alias"}
                dst_keys = {"canonical", "to", "normalized", "standard", "preferred", "target"}
                if len(header) >= 2 and (any(h in src_keys for h in header) or any(h in dst_keys for h in header)):
                    start_row = 1
                    for idx, h in enumerate(header):
                        if h in src_keys:
                            src_idx = idx
                        if h in dst_keys:
                            dst_idx = idx
                for row in rows[start_row:]:
                    if len(row) <= max(src_idx, dst_idx):
                        continue
                    src = row[src_idx].strip()
                    dst = row[dst_idx].strip()
                    if src and dst and src != dst:
                        rules_map[src] = dst
            except Exception as exc:
                self.warnings.append(f"malformed_terms_csv:{csv_path.name}:{type(exc).__name__}")

        ordered = [TermRule(s, c) for s, c in rules_map.items()]
        ordered.sort(key=lambda r: (-len(r.source), r.source.lower(), r.canonical))
        return ordered

    def _build_style_tokens(
        self,
        root: Path,
        case_path: Path | None,
        raw_case: dict[str, Any],
        candidate_files: list[Path],
    ) -> StyleTokenSet:
        merged: dict[str, Any] = {}
        style_files = [
            p
            for p in candidate_files
            if p.suffix.lower() == ".json"
            and p != case_path
            and any(k in p.stem.lower() for k in ("style", "font", "theme", "palette"))
        ]
        # Font rules first, then style files, then case overrides
        style_files.sort(key=lambda p: (0 if "font" in p.stem.lower() else 1, p.name))

        for sp in style_files:
            data = self._read_json_safe(sp, sp.name)
            for k, v in data.items():
                if k == "palette" and isinstance(v, dict) and isinstance(merged.get("palette"), dict):
                    merged["palette"].update(v)
                else:
                    merged[k] = v

        for case_key in ("style", "style_rules", "style_config", "font_rules"):
            section = raw_case.get(case_key)
            if isinstance(section, dict):
                merged.update(section)

        font_family = sanitize_sans_family(str(merged.get("font_family") or DEFAULT_SANS_STACK))

        # Clamp print typography strictly to M2 Publication Invariants:
        # body/title/annotations in [5.0, 7.0] pt, panel tag letters at 8.0 pt bold.
        raw_body = _parse_float(merged.get("body_pt") or merged.get("label_pt"), 6.0)
        if raw_body > 7.0 or raw_body < 5.0:
            body_pt = 6.0
        else:
            body_pt = round(raw_body, 2)
        title_pt = min(7.0, max(6.4, round(body_pt + 0.7, 2)))
        annotation_pt = max(5.8, min(body_pt, round(body_pt - 0.2, 2)))
        panel_tag_pt = 8.0

        min_stroke_pt = max(0.5, min(1.2, _parse_float(merged.get("min_stroke_pt"), 0.5)))
        raw_sw = _parse_float(merged.get("stroke_width"), 1.0)
        node_stroke_pt = max(min_stroke_pt, min(1.5, raw_sw if raw_sw <= 1.5 else 0.95))
        connector_stroke_pt = max(min_stroke_pt, min(1.2, round(node_stroke_pt * 0.9, 2)))
        corner_radius_vu = max(2.0, min(16.0, _parse_float(merged.get("corner_radius"), 8.0)))
        dpi = max(300, int(_parse_float(merged.get("dpi"), 300)))
        bg_hex = "#FFFFFF"

        role_colors: dict[str, str] = {}
        palette_list: list[str] = []

        raw_pal = merged.get("palette")
        if isinstance(raw_pal, dict):
            for rk, rv in raw_pal.items():
                hx = _normalize_hex(rv)
                role_colors[str(rk).strip()] = hx
                if hx not in palette_list:
                    palette_list.append(hx)
        elif isinstance(raw_pal, list):
            for rv in raw_pal:
                hx = _normalize_hex(rv)
                if hx not in palette_list:
                    palette_list.append(hx)

        raw_roles = merged.get("role_colors") or merged.get("roles")
        if isinstance(raw_roles, dict):
            for rk, rv in raw_roles.items():
                hx = _normalize_hex(rv)
                role_colors[str(rk).strip()] = hx
                if hx not in palette_list:
                    palette_list.append(hx)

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
                txt = "".join(elem.itertext()).strip()
                if txt:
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
                p in stem_low for p in ("series", "fig", "panel", "workflow", "pipeline", "diagram")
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

        # Preserve order declared in case.json input_files if possible
        declared_order: list[str] = []
        for k in ("input_files", "files", "series_files"):
            arr = raw_case.get(k)
            if isinstance(arr, list):
                for item in arr:
                    if isinstance(item, str):
                        declared_order.append(Path(item).name.lower())
        panel_svgs.sort(
            key=lambda p: (
                declared_order.index(p.name.lower()) if p.name.lower() in declared_order else 9999,
                p.name.lower(),
            )
        )

        panels: list[PanelInput] = []
        used_stems: set[str] = set()
        for sp in panel_svgs:
            stem = sp.stem
            if stem in used_stems:
                continue
            used_stems.add(stem)
            idx = len(panels)
            letter = chr(ord("a") + (idx % 26))
            panels.append(PanelInput(stem=stem, index=idx, panel_letter=letter, svg_path=sp, is_added=False))

        # Structured panels declared directly in case.json
        for directive in self._extract_structured_directives(raw_case, contract, task_text, used_stems):
            if directive.stem in used_stems:
                continue
            used_stems.add(directive.stem)
            idx = len(panels)
            letter = chr(ord("a") + (idx % 26))
            panels.append(
                PanelInput(
                    stem=directive.stem,
                    index=idx,
                    panel_letter=letter,
                    svg_path=None,
                    directive=directive,
                    is_added=True,
                )
            )

        return panels, raster_inputs

    def _extract_structured_directives(
        self,
        raw_case: dict[str, Any],
        contract: dict[str, ContractField],
        task_text: str,
        existing_stems: set[str],
    ) -> list[AddedPanelDirective]:
        directives: list[AddedPanelDirective] = []
        seen: set[str] = set(existing_stems)

        # 1. Explicit structured figure/panel definitions inside case.json
        for key in ("added_panels", "new_panels", "figures", "panels"):
            items = raw_case.get(key)
            if not isinstance(items, list):
                continue
            for idx, item in enumerate(items):
                if not isinstance(item, dict):
                    continue
                if not item.get("nodes") and not item.get("stages") and not item.get("steps"):
                    continue
                stem = Path(str(item.get("file") or item.get("stem") or item.get("id") or f"series_added_{idx + 1}")).stem
                if stem in seen:
                    continue
                seen.add(stem)
                raw_nodes = item.get("nodes") or item.get("stages") or item.get("steps") or []
                norm_nodes: list[dict[str, Any]] = []
                for n_idx, n in enumerate(raw_nodes):
                    if isinstance(n, str):
                        norm_nodes.append({"id": f"node-{n_idx + 1}", "label": n.strip()})
                    elif isinstance(n, dict):
                        norm_nodes.append(
                            {
                                "id": str(n.get("id") or f"node-{n_idx + 1}"),
                                "label": str(n.get("label") or n.get("title") or n.get("name") or f"Stage {n_idx + 1}"),
                                "role": str(n.get("role") or n.get("kind") or ""),
                                "asset": str(n.get("asset") or n.get("asset_id") or ""),
                            }
                        )
                raw_edges = item.get("edges") or item.get("links") or []
                norm_edges: list[dict[str, Any]] = []
                for e in raw_edges:
                    if isinstance(e, dict):
                        norm_edges.append(
                            {
                                "source": str(e.get("source") or e.get("from") or ""),
                                "target": str(e.get("target") or e.get("to") or ""),
                                "label": str(e.get("label") or ""),
                            }
                        )
                directives.append(
                    AddedPanelDirective(
                        stem=stem,
                        title=str(item.get("title") or stem.replace("_", " ").title()),
                        orientation=str(item.get("orientation") or "landscape").lower(),
                        nodes=norm_nodes,
                        edges=norm_edges,
                        source_hint=f"case.{key}",
                    )
                )

        # 2. Parse task.md for requested added/new SVG panels
        requested_stems: list[str] = []
        if task_text:
            # Find explicit JSON fenced blocks describing added panels
            for block in re.findall(r"```json\s*(\{.*?\}|\[.*?\])\s*```", task_text, flags=re.DOTALL | re.IGNORECASE):
                try:
                    parsed = json.loads(block)
                    candidates = parsed if isinstance(parsed, list) else [parsed]
                    for obj in candidates:
                        if isinstance(obj, dict) and (obj.get("nodes") or obj.get("stages")):
                            stem = Path(str(obj.get("stem") or obj.get("file") or obj.get("id") or "series_c")).stem
                            if stem not in seen:
                                seen.add(stem)
                                raw_nodes = obj.get("nodes") or obj.get("stages") or []
                                norm_nodes = [
                                    (
                                        {"id": f"node-{i + 1}", "label": x}
                                        if isinstance(x, str)
                                        else {
                                            "id": str(x.get("id") or f"node-{i + 1}"),
                                            "label": str(x.get("label") or x.get("name") or f"Stage {i + 1}"),
                                            "role": str(x.get("role") or ""),
                                            "asset": str(x.get("asset") or x.get("asset_id") or ""),
                                        }
                                    )
                                    for i, x in enumerate(raw_nodes)
                                ]
                                directives.append(
                                    AddedPanelDirective(
                                        stem=stem,
                                        title=str(obj.get("title") or stem.replace("_", " ").title()),
                                        orientation=str(obj.get("orientation") or "landscape").lower(),
                                        nodes=norm_nodes,
                                        edges=list(obj.get("edges") or []),
                                        source_hint="task_json_block",
                                    )
                                )
                except Exception:
                    pass

            # Find prose mentions like "add series_c.svg" or "新增 series_c.svg"
            add_svg_pattern = re.compile(
                r"(?:add|create|new|append|generate|synthesize|replace|新增|补充|增补|生成|替换)"
                r"[^\n.;]{0,80}?([A-Za-z0-9_\-]+\.svg)",
                flags=re.IGNORECASE,
            )
            for m in add_svg_pattern.finditer(task_text):
                st = Path(m.group(1)).stem
                if st not in seen and st not in requested_stems:
                    requested_stems.append(st)

            # Find extensionless backticked/quoted panel stems after action verb + panel/figure noun
            extless_pattern = re.compile(
                r"(?:add|create|new|append|generate|synthesize|replace|新增|补充|增补|生成|替换)"
                r"[^\n.;]{0,65}?"
                r"(?:panel|figure|diagram|chart|图稿|面板)"
                r"[^\n`\"']{0,24}?[`\"']([A-Za-z][A-Za-z0-9_\-]{2,63})[`\"']",
                flags=re.IGNORECASE,
            )
            skip_tokens = {"style_id", "case_id", "result", "style_config", "asset_map", "figure", "output_contract"}
            for m in extless_pattern.finditer(task_text):
                raw_tok = m.group(1).strip()
                if "." in raw_tok and not raw_tok.lower().endswith(".svg"):
                    continue
                st = Path(raw_tok).stem
                if st.lower() in skip_tokens:
                    continue
                if st not in seen and st not in requested_stems:
                    requested_stems.append(st)

        # 3. Check output_contract path fields requesting an .svg not in input panels
        for cf in contract.values():
            if cf.kind == "path" and cf.value and cf.value.lower().endswith(".svg"):
                st = Path(cf.value).stem
                if st not in seen and st not in requested_stems and st.lower() != "figure":
                    requested_stems.append(st)

        # Build directives for requested stems by extracting bullet specs or arrow chains from task_text
        for st in requested_stems:
            if st in seen:
                continue
            seen.add(st)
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
        """Parses directed edge specs like `C1 -> C2` (`align`), `C2 -> C3` (`record`)."""
        edges: list[dict[str, str]] = []
        edge_pat = re.compile(
            r"[`\"']?([A-Za-z0-9_\-]+)\s*(?:--\[([^\]]+)\]-->|->|→)\s*([A-Za-z0-9_\-]+)[`\"']?"
            r"(?:\s*\(\s*[`\"']?([^)`\"']+)[`\"']?\s*\))?"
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
            # Extract title from header line (e.g. titled `Panel C: ...` or title="...")
            m_title = re.search(
                r"(?:titled|title\s*=|标题[：:])\s*[`\"']([^`\"'\n]+)[`\"']",
                header_ln,
                flags=re.IGNORECASE,
            )
            if m_title:
                title = m_title.group(1).strip()
            if re.search(r"\b(?:vertical|portrait)\b|纵向|竖向", header_ln, flags=re.IGNORECASE):
                orientation = "portrait"

            # Collect subsequent bullet/indented specification lines belonging to this added panel
            for follow in lines[anchor_idx + 1 : min(len(lines), anchor_idx + 28)]:
                stripped = follow.strip()
                if not stripped:
                    if block_lines and len(block_lines) > 1:
                        break
                    continue
                # Stop when a new top-level numbered step or markdown heading starts
                if re.match(r"^(?:#{1,6}\s|\d+\.\s+\S)", follow):
                    break
                block_lines.append(follow)
        else:
            for idx, ln in enumerate(lines):
                if "qc" in ln.lower() or "->" in ln or "→" in ln:
                    block_lines.extend(lines[idx : min(len(lines), idx + 8)])

        # 1. Priority parser: Markdown bullet-node + `- Edges:` specification
        bullet_nodes: list[dict[str, Any]] = []
        bullet_edges: list[dict[str, Any]] = []
        non_node_keys = {"edges", "edge", "links", "link", "title", "orientation", "note", "notes", "style", "layout"}
        bullet_pat = re.compile(r"^\s*[-*•]\s*[`\"']?([A-Za-z0-9_\-]{1,28})[`\"']?\s*[:：]\s*(.+?)\s*$")

        for ln in block_lines[1:] if anchor_idx is not None else block_lines:
            # Check explicit Edges / Links bullet first (never parse as a node!)
            m_edge_line = re.match(r"^\s*[-*•]\s*(?:edges?|links?|连线|边)\s*[:：]\s*(.+)$", ln, flags=re.IGNORECASE)
            if m_edge_line:
                bullet_edges.extend(self._parse_edges_clause(m_edge_line.group(1)))
                continue

            m_node = bullet_pat.match(ln)
            if not m_node:
                continue
            key_tok = m_node.group(1).strip()
            rest = m_node.group(2).strip()
            if key_tok.lower() in non_node_keys:
                if key_tok.lower() == "title":
                    title = rest.strip().strip("`\"'")
                elif key_tok.lower() == "orientation" and re.search(r"vertical|portrait", rest, flags=re.IGNORECASE):
                    orientation = "portrait"
                continue

            role_val = ""
            asset_val = ""
            meta_m = re.search(
                r"\(([^()]*(?:\b(?:role|asset|asset_id|kind)\s*=)[^()]*)\)\s*[.;]?\s*$",
                rest,
                flags=re.IGNORECASE,
            )
            if meta_m:
                meta_str = meta_m.group(1)
                rm = re.search(r"\b(?:role|kind)\s*=\s*[`\"']?([^,)`\"']+)[`\"']?", meta_str, flags=re.IGNORECASE)
                am = re.search(r"\b(?:asset_id|asset)\s*=\s*[`\"']?([^,)`\"']+)[`\"']?", meta_str, flags=re.IGNORECASE)
                if rm:
                    role_val = rm.group(1).strip()
                if am:
                    asset_val = am.group(1).strip()
                label_raw = rest[: meta_m.start()].strip()
            else:
                label_raw = rest

            clean_label = label_raw.strip().rstrip(".;").strip().strip("`\"'").strip()
            if clean_label:
                bullet_nodes.append(
                    {
                        "id": key_tok,
                        "label": clean_label,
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

        # 2. Secondary parser: inline arrow chain (`Node A --[edge]--> Node B -> Node C`), skipping `- Edges:` lines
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
                        nodes.append({"id": f"{stem}-node-{n_idx + 1}", "label": lbl})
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
                nodes.append({"id": f"{stem}-node-{n_idx + 1}", "label": lbl})
            for e_idx in range(len(nodes) - 1):
                edges.append(
                    {
                        "source": nodes[e_idx]["id"],
                        "target": nodes[e_idx + 1]["id"],
                        "label": "",
                    }
                )
            self.warnings.append(f"synthesized_default_nodes_for:{stem}")

        return nodes, edges, title, orientation
