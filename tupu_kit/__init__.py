"""Declarative scene-graph engine for scientific figure-series harmonization."""

from .ingest import CaseLoader
from .layout_engine import SeriesComposer
from .palette import ThemeResolver
from .render_io import RasterPipeline
from .scene_nodes import SceneDocument
from .verifier import DeliveryGate, RESULT_BYTE_LIMIT, scrub_path

__all__ = [
    "CaseLoader",
    "DeliveryGate",
    "RESULT_BYTE_LIMIT",
    "RasterPipeline",
    "SceneDocument",
    "SeriesComposer",
    "ThemeResolver",
    "scrub_path",
]
