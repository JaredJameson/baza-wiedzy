"""
ARGUS Drawing Analysis Module.

Provides technical drawing analysis capabilities:
- PDF to image conversion with adaptive DPI
- Dimension extraction using Claude Vision
- Title block (tabliczka rysunkowa) extraction
- Drawing context aggregation for agent

Ported and adapted from GRAFORM_OCR project.
"""

from argus.services.drawing_analysis.pdf_converter import (
    PDFConverter,
    get_pdf_converter,
)
from argus.services.drawing_analysis.dimension_extractor import (
    DimensionExtractor,
    get_dimension_extractor,
    ExtractedDimension,
)
from argus.services.drawing_analysis.title_block_extractor import (
    TitleBlockExtractor,
    get_title_block_extractor,
    TitleBlockInfo,
)
from argus.services.drawing_analysis.drawing_context import (
    DrawingContextBuilder,
    get_drawing_context_builder,
    DrawingContext,
)

__all__ = [
    # PDF Converter
    "PDFConverter",
    "get_pdf_converter",
    # Dimension Extractor
    "DimensionExtractor",
    "get_dimension_extractor",
    "ExtractedDimension",
    # Title Block Extractor
    "TitleBlockExtractor",
    "get_title_block_extractor",
    "TitleBlockInfo",
    # Drawing Context
    "DrawingContextBuilder",
    "get_drawing_context_builder",
    "DrawingContext",
]
