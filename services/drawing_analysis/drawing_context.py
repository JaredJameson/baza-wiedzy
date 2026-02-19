"""
Drawing Context Builder.

Aggregates dimension extraction and title block analysis into a unified
drawing context for the ARGUS agent system.

Provides material mapping to ARGUS database and process recommendations.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from enum import Enum

from argus.services.drawing_analysis.pdf_converter import (
    PDFConverter,
    get_pdf_converter,
    ConversionResult
)
from argus.services.drawing_analysis.dimension_extractor import (
    DimensionExtractor,
    get_dimension_extractor,
    ExtractedDimension,
    ExtractionResult,
    DimensionType
)
from argus.services.drawing_analysis.title_block_extractor import (
    TitleBlockExtractor,
    get_title_block_extractor,
    TitleBlockInfo
)

logger = logging.getLogger(__name__)


# =============================================================================
# MATERIAL MAPPING
# =============================================================================

# Map drawing material specifications to ARGUS material IDs
MATERIAL_MAPPING: Dict[str, str] = {
    # ==========================================================================
    # POLYAMIDE PA66 with Glass Fiber (GF)
    # ==========================================================================
    # PA66-GF35 (35% glass fiber) - common automotive grade
    "PA66-GF35": "PA66_GF30",  # Map to closest ARGUS material
    "PA66 GF35": "PA66_GF30",
    "PA66,GF35": "PA66_GF30",
    "PA66-GF35HSL": "PA66_GF30",
    "ZYTEL XT70G35HSL": "PA66_GF30",  # DuPont - from GRAFORM data
    "ZYTEL XT70G35HSL BK044A": "PA66_GF30",  # Full grade name
    "ZYTEL 70G35HSL": "PA66_GF30",

    # PA66-GF30 (30% glass fiber)
    "PA66-GF30": "PA66_GF30",
    "PA66 GF30": "PA66_GF30",
    "PA 66 GF30": "PA66_GF30",
    "PA66-GF": "PA66_GF30",
    "ZYTEL 70G30HSL": "PA66_GF30",  # DuPont
    "ZYTEL 70G30HSLR": "PA66_GF30",
    "ULTRAMID A3WG6": "PA66_GF30",  # BASF
    "ULTRAMID A3EG6": "PA66_GF30",  # BASF easy-flow

    # PA66-GF25/GF15
    "PA66-GF25": "PA66_GF30",
    "PA66-GF15": "PA66_GF30",
    "ZYTEL 70G25": "PA66_GF30",

    # ==========================================================================
    # POLYAMIDE PA6 with Glass Fiber (GF)
    # ==========================================================================
    "PA6-GF30": "PA6_GF30",
    "PA6 GF30": "PA6_GF30",
    "PA6,GF30": "PA6_GF30",
    "PA6-GF35": "PA6_GF30",
    "PA6 GF35": "PA6_GF30",
    "ULTRAMID B3WG6": "PA6_GF30",  # BASF
    "ULTRAMID B3EG6": "PA6_GF30",  # BASF easy-flow
    "AKULON K224-HG6": "PA6_GF30",  # DSM
    "DURETHAN BKV30": "PA6_GF30",  # LANXESS

    # ==========================================================================
    # POLYAMIDE UNFILLED
    # ==========================================================================
    "PA66": "PA66",
    "PA 66": "PA66",
    "NYLON 66": "PA66",
    "ZYTEL 101": "PA66",  # DuPont unfilled
    "ULTRAMID A3K": "PA66",  # BASF unfilled

    "PA6": "PA6",
    "PA 6": "PA6",
    "NYLON 6": "PA6",
    "ULTRAMID B3K": "PA6",  # BASF unfilled
    "AKULON K222-D": "PA6",  # DSM

    # ==========================================================================
    # ABS
    # ==========================================================================
    "ABS": "ABS",
    "TERLURAN": "ABS",  # BASF
    "CYCOLAC": "ABS",   # SABIC
    "LUSTRAN": "ABS",   # INEOS
    "NOVODUR": "ABS",   # LANXESS

    # ==========================================================================
    # POLYCARBONATE
    # ==========================================================================
    "PC": "PC",
    "POLYCARBONATE": "PC",
    "MAKROLON": "PC",   # Covestro
    "LEXAN": "PC",      # SABIC
    "CALIBRE": "PC",    # Trinseo

    "PC-ABS": "PC_ABS",
    "PC/ABS": "PC_ABS",
    "PC+ABS": "PC_ABS",
    "BAYBLEND": "PC_ABS",  # Covestro
    "CYCOLOY": "PC_ABS",   # SABIC

    # ==========================================================================
    # POLYPROPYLENE
    # ==========================================================================
    "PP": "PP",
    "POLYPROPYLENE": "PP",
    "MOPLEN": "PP",     # LyondellBasell
    "DAPLEN": "PP",     # Borealis
    "PP-GF30": "PP",    # Glass-filled PP
    "PP GF30": "PP",
    "HOSTACOM": "PP",   # LyondellBasell

    # ==========================================================================
    # POLYETHYLENE
    # ==========================================================================
    "PE-HD": "PE_HD",
    "HDPE": "PE_HD",
    "PE HD": "PE_HD",
    "HOSTALEN GD": "PE_HD",  # LyondellBasell

    "PE-LD": "PE_LD",
    "LDPE": "PE_LD",
    "PE LD": "PE_LD",

    # ==========================================================================
    # POM (ACETAL)
    # ==========================================================================
    "POM": "POM",
    "POM-C": "POM",
    "POM-H": "POM",
    "ACETAL": "POM",
    "DELRIN": "POM",    # DuPont
    "HOSTAFORM": "POM", # Celanese
    "ULTRAFORM": "POM", # BASF
    "KEPITAL": "POM",   # KEP

    # ==========================================================================
    # PBT
    # ==========================================================================
    "PBT": "PBT",
    "PBT-GF30": "PBT",
    "PBT GF30": "PBT",
    "CRASTIN": "PBT",   # DuPont
    "ULTRADUR": "PBT",  # BASF
    "CELANEX": "PBT",   # Celanese
    "VALOX": "PBT",     # SABIC

    # ==========================================================================
    # OTHER ENGINEERING PLASTICS
    # ==========================================================================
    "PET": "PBT",  # Similar processing to PBT
    "PMMA": "PMMA",
    "ACRYLIC": "PMMA",
    "PLEXIGLAS": "PMMA",
    "ALTUGLAS": "PMMA",

    "PS": "PS",
    "POLYSTYRENE": "PS",
    "STYRON": "PS",

    "SAN": "ABS",  # Similar to ABS

    # ==========================================================================
    # TPE/TPU
    # ==========================================================================
    "TPE": "TPE",
    "TPE-V": "TPE",
    "TPE-S": "TPE",
    "SANTOPRENE": "TPE",  # ExxonMobil

    "TPU": "TPU",
    "ELASTOLLAN": "TPU",  # BASF
    "DESMOPAN": "TPU",    # Covestro
}


def map_material(drawing_material: str) -> Tuple[Optional[str], float]:
    """
    Map material from drawing to ARGUS material ID.

    Handles various formats:
    - Trade names: "Zytel XT70G35HSL BK044A"
    - ISO codes: "PA66-GF35", "16396-PA66,GF35,M1CGHR,S14-110"
    - Generic: "PA66 GF30"

    Args:
        drawing_material: Material string from drawing

    Returns:
        Tuple of (argus_material_id, confidence)
    """
    import re

    if not drawing_material:
        return None, 0.0

    # Normalize: uppercase, strip whitespace
    normalized = drawing_material.upper().strip()

    # Direct match (highest confidence)
    if normalized in MATERIAL_MAPPING:
        return MATERIAL_MAPPING[normalized], 1.0

    # Check for known trade names (case-insensitive partial match)
    trade_names = [
        ("ZYTEL", "PA66"),
        ("ULTRAMID A", "PA66"),
        ("ULTRAMID B", "PA6"),
        ("AKULON", "PA6"),
        ("DURETHAN", "PA6"),
        ("MAKROLON", "PC"),
        ("LEXAN", "PC"),
        ("BAYBLEND", "PC_ABS"),
        ("CYCOLOY", "PC_ABS"),
        ("DELRIN", "POM"),
        ("HOSTAFORM", "POM"),
        ("CRASTIN", "PBT"),
        ("ULTRADUR", "PBT"),
        ("ELASTOLLAN", "TPU"),
        ("DESMOPAN", "TPU"),
        ("SANTOPRENE", "TPE"),
    ]

    for trade_name, base_mat in trade_names:
        if trade_name in normalized:
            # Check for GF percentage in trade name
            gf_match = re.search(r'G(\d{2})', normalized)
            if gf_match:
                gf_percent = int(gf_match.group(1))
                if gf_percent >= 15:
                    return f"{base_mat}_GF30", 0.95
            return base_mat, 0.9

    # ISO designation pattern: 16396-PA66,GF35,... or PA66-GF35
    iso_pattern = re.search(r'PA(\d{1,2}).*?GF(\d{2})', normalized)
    if iso_pattern:
        pa_type = iso_pattern.group(1)
        gf_percent = int(iso_pattern.group(2))
        if pa_type == "66" or pa_type == "6":
            base = f"PA{pa_type}"
            if gf_percent >= 15:
                return f"{base}_GF30", 0.95
            return base, 0.9

    # Partial match in mapping
    for pattern, argus_id in MATERIAL_MAPPING.items():
        if pattern in normalized or normalized in pattern:
            return argus_id, 0.8

    # Fuzzy match on base material types
    base_materials = [
        ("PA66", "PA66"),
        ("PA6", "PA6"),
        ("PC/ABS", "PC_ABS"),
        ("PC-ABS", "PC_ABS"),
        ("PC+ABS", "PC_ABS"),
        ("ABS", "ABS"),
        ("PC", "PC"),
        ("PP", "PP"),
        ("PE-HD", "PE_HD"),
        ("HDPE", "PE_HD"),
        ("PE-LD", "PE_LD"),
        ("LDPE", "PE_LD"),
        ("POM", "POM"),
        ("PBT", "PBT"),
        ("PET", "PBT"),
        ("PMMA", "PMMA"),
        ("PS", "PS"),
        ("TPE", "TPE"),
        ("TPU", "TPU"),
    ]

    for pattern, argus_id in base_materials:
        if pattern in normalized:
            # Check for glass fiber modifier
            if "GF" in normalized:
                gf_match = re.search(r'GF\s*(\d{2})', normalized)
                if gf_match:
                    return f"{argus_id}_GF30", 0.7
                return f"{argus_id}_GF30", 0.6
            return argus_id, 0.7

    return None, 0.0


# =============================================================================
# DRAWING CONTEXT
# =============================================================================

@dataclass
class ToleranceWarning:
    """Warning about a difficult tolerance."""
    dimension_value: str
    tolerance: str
    reason: str
    recommendation: str


@dataclass
class ProcessRecommendation:
    """Process recommendation based on drawing analysis."""
    category: str  # "material", "cooling", "pressure", "quality"
    recommendation: str
    reason: str
    priority: str  # "high", "medium", "low"


@dataclass
class DrawingContext:
    """
    Complete drawing context for agent consumption.

    Aggregates all extracted information and provides
    process recommendations.
    """
    # Source info
    drawing_file: str
    pages_analyzed: int
    total_tokens_used: int

    # Title block info
    drawing_number: Optional[str] = None
    part_name: Optional[str] = None
    revision: Optional[str] = None

    # Material
    material_from_drawing: Optional[str] = None
    matched_argus_material: Optional[str] = None
    material_confidence: float = 0.0

    # Dimensions summary
    total_dimensions: int = 0
    critical_dimensions: List[ExtractedDimension] = field(default_factory=list)
    wall_thickness_dims: List[ExtractedDimension] = field(default_factory=list)
    tolerance_classes: List[str] = field(default_factory=list)

    # Mold specific
    cavity_count: Optional[int] = None
    part_weight: Optional[str] = None
    cycle_time_target: Optional[str] = None

    # Analysis results
    tolerance_warnings: List[ToleranceWarning] = field(default_factory=list)
    process_recommendations: List[ProcessRecommendation] = field(default_factory=list)

    # Raw data for detailed access
    title_block_info: Optional[TitleBlockInfo] = None
    all_dimensions: List[ExtractedDimension] = field(default_factory=list)

    # Status
    success: bool = True
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "drawing_file": self.drawing_file,
            "pages_analyzed": self.pages_analyzed,
            "total_tokens_used": self.total_tokens_used,
            "drawing_number": self.drawing_number,
            "part_name": self.part_name,
            "revision": self.revision,
            "material_from_drawing": self.material_from_drawing,
            "matched_argus_material": self.matched_argus_material,
            "material_confidence": self.material_confidence,
            "total_dimensions": self.total_dimensions,
            "critical_dimensions": [d.to_dict() for d in self.critical_dimensions],
            "wall_thickness_dims": [d.to_dict() for d in self.wall_thickness_dims],
            "tolerance_classes": self.tolerance_classes,
            "cavity_count": self.cavity_count,
            "part_weight": self.part_weight,
            "cycle_time_target": self.cycle_time_target,
            "tolerance_warnings": [
                {"dimension": w.dimension_value, "tolerance": w.tolerance,
                 "reason": w.reason, "recommendation": w.recommendation}
                for w in self.tolerance_warnings
            ],
            "process_recommendations": [
                {"category": r.category, "recommendation": r.recommendation,
                 "reason": r.reason, "priority": r.priority}
                for r in self.process_recommendations
            ],
            "success": self.success,
            "errors": self.errors,
        }

    def get_summary(self) -> str:
        """Get human-readable summary for agent."""
        lines = []

        lines.append(f"## Analiza rysunku: {self.drawing_file}")
        lines.append("")

        if self.drawing_number:
            lines.append(f"**Numer rysunku:** {self.drawing_number}")
        if self.part_name:
            lines.append(f"**Nazwa detalu:** {self.part_name}")

        lines.append("")

        if self.material_from_drawing:
            lines.append(f"**Materiał z rysunku:** {self.material_from_drawing}")
            if self.matched_argus_material:
                lines.append(f"**Zmapowany na ARGUS:** {self.matched_argus_material} (pewność: {self.material_confidence:.0%})")

        lines.append("")
        lines.append(f"**Wymiary:** {self.total_dimensions} (krytycznych: {len(self.critical_dimensions)})")

        if self.tolerance_classes:
            lines.append(f"**Klasy tolerancji:** {', '.join(self.tolerance_classes[:5])}")

        if self.wall_thickness_dims:
            thicknesses = [d.value for d in self.wall_thickness_dims[:3]]
            lines.append(f"**Grubości ścianek:** {', '.join(thicknesses)}")

        if self.tolerance_warnings:
            lines.append("")
            lines.append("### Ostrzeżenia tolerancji:")
            for w in self.tolerance_warnings[:3]:
                lines.append(f"- {w.dimension_value} {w.tolerance}: {w.reason}")

        if self.process_recommendations:
            lines.append("")
            lines.append("### Rekomendacje procesowe:")
            for r in self.process_recommendations[:5]:
                lines.append(f"- [{r.priority.upper()}] {r.recommendation}")

        return "\n".join(lines)


# =============================================================================
# CONTEXT BUILDER
# =============================================================================

class DrawingContextBuilder:
    """
    Build complete drawing context from PDF file.

    Orchestrates PDF conversion, dimension extraction, and title block
    extraction into a unified context for the agent.
    """

    # Tight tolerances that need special attention
    TIGHT_TOLERANCE_THRESHOLD = 0.05  # mm

    def __init__(self):
        """Initialize with service instances."""
        self.pdf_converter = get_pdf_converter()
        self.dimension_extractor = get_dimension_extractor()
        self.title_block_extractor = get_title_block_extractor()

    async def build_context(
        self,
        pdf_path: Path,
        output_dir: Optional[Path] = None,
        analyze_all_pages: bool = False
    ) -> DrawingContext:
        """
        Build complete drawing context from PDF.

        Args:
            pdf_path: Path to PDF file
            output_dir: Where to save converted images (temp if None)
            analyze_all_pages: If True, extract dimensions from all pages

        Returns:
            DrawingContext with all extracted information
        """
        import tempfile

        logger.info(f"Building drawing context for: {pdf_path.name}")

        context = DrawingContext(
            drawing_file=pdf_path.name,
            pages_analyzed=0,
            total_tokens_used=0
        )

        # Use temp dir if not specified
        if output_dir is None:
            output_dir = Path(tempfile.mkdtemp(prefix="argus_drawing_"))

        try:
            # Step 1: Convert PDF to images
            logger.info("Step 1: Converting PDF to images...")
            conversion = await self.pdf_converter.convert_pdf(pdf_path, output_dir)

            if not conversion.image_paths:
                context.success = False
                context.errors.append("PDF conversion failed - no pages")
                return context

            # Step 2: Extract title block from first page
            logger.info("Step 2: Extracting title block...")
            title_block = await self.title_block_extractor.extract(
                conversion.image_paths[0],
                page_number=1
            )
            context.title_block_info = title_block
            context.total_tokens_used += title_block.tokens_used

            if title_block.success:
                # Populate from title block
                context.drawing_number = title_block.identification.drawing_number
                context.part_name = title_block.identification.part_name
                context.revision = title_block.identification.revision
                context.cavity_count = title_block.mold.cavity_count
                context.part_weight = title_block.mold.part_weight
                context.cycle_time_target = title_block.mold.cycle_time_target

                # Map material
                if title_block.material.specification:
                    context.material_from_drawing = title_block.material.specification
                    argus_mat, confidence = map_material(title_block.material.specification)
                    context.matched_argus_material = argus_mat
                    context.material_confidence = confidence

            # Step 3: Extract dimensions
            logger.info("Step 3: Extracting dimensions...")
            pages_to_analyze = conversion.image_paths if analyze_all_pages else conversion.image_paths[:1]

            all_dimensions = []
            for i, img_path in enumerate(pages_to_analyze, 1):
                result = await self.dimension_extractor.extract_from_image(
                    img_path,
                    page_number=i
                )
                context.total_tokens_used += result.tokens_used
                context.pages_analyzed += 1

                if result.success:
                    all_dimensions.extend(result.dimensions)
                else:
                    context.errors.append(f"Page {i}: {result.error}")

            context.all_dimensions = all_dimensions
            context.total_dimensions = len(all_dimensions)

            # Categorize dimensions
            context.critical_dimensions = [d for d in all_dimensions if d.is_critical]
            context.wall_thickness_dims = [
                d for d in all_dimensions
                if d.dimension_type == DimensionType.WALL_THICKNESS
            ]

            # Collect tolerance classes
            tolerances = set()
            for d in all_dimensions:
                if d.tolerance:
                    tolerances.add(d.tolerance)
            context.tolerance_classes = sorted(list(tolerances))

            # Step 4: Analyze and generate recommendations
            logger.info("Step 4: Generating recommendations...")
            self._analyze_tolerances(context)
            self._generate_recommendations(context)

            logger.info(
                f"Context built: {context.total_dimensions} dimensions, "
                f"{len(context.critical_dimensions)} critical, "
                f"{context.total_tokens_used} tokens"
            )

        except Exception as e:
            logger.error(f"Error building context: {e}", exc_info=True)
            context.success = False
            context.errors.append(str(e))

        return context

    def _analyze_tolerances(self, context: DrawingContext):
        """Analyze tolerances and generate warnings."""
        for dim in context.all_dimensions:
            if not dim.tolerance:
                continue

            # Parse tolerance value
            tol_value = self._parse_tolerance_value(dim.tolerance)
            if tol_value is None:
                continue

            # Check if tight
            if tol_value <= self.TIGHT_TOLERANCE_THRESHOLD:
                warning = ToleranceWarning(
                    dimension_value=dim.value,
                    tolerance=dim.tolerance,
                    reason=f"Bardzo wąska tolerancja ({tol_value}mm)",
                    recommendation="Wymaga precyzyjnej kontroli procesu, rozważ dłuższy czas chłodzenia"
                )
                context.tolerance_warnings.append(warning)

            # Check specific tolerance classes
            if "h6" in dim.tolerance.lower() or "h7" in dim.tolerance.lower():
                warning = ToleranceWarning(
                    dimension_value=dim.value,
                    tolerance=dim.tolerance,
                    reason=f"Klasa tolerancji {dim.tolerance} - wysoka precyzja",
                    recommendation="Upewnij się, że forma jest odpowiednio dopasowana"
                )
                context.tolerance_warnings.append(warning)

    def _parse_tolerance_value(self, tolerance: str) -> Optional[float]:
        """Parse numeric tolerance value from string."""
        import re

        # Handle ±X.XX format
        match = re.search(r'±\s*(\d+\.?\d*)', tolerance)
        if match:
            return float(match.group(1))

        # Handle +X/-Y format
        match = re.search(r'\+(\d+\.?\d*)\s*/\s*-(\d+\.?\d*)', tolerance)
        if match:
            plus = float(match.group(1))
            minus = float(match.group(2))
            return max(plus, minus)

        return None

    def _generate_recommendations(self, context: DrawingContext):
        """Generate process recommendations based on analysis."""
        recommendations = []

        # Material-based recommendations
        if context.matched_argus_material:
            mat = context.matched_argus_material

            if "GF" in mat:
                recommendations.append(ProcessRecommendation(
                    category="material",
                    recommendation="Materiał z włóknem szklanym - sprawdź orientację włókien i skurcz kierunkowy",
                    reason=f"Wykryto materiał z wypełniaczem: {context.material_from_drawing}",
                    priority="high"
                ))

            if mat.startswith("PA"):
                recommendations.append(ProcessRecommendation(
                    category="material",
                    recommendation="Poliamid wymaga suszenia przed przetwórstwem",
                    reason="Materiał higroskopijny",
                    priority="high"
                ))

        # Tolerance-based recommendations
        if len(context.tolerance_warnings) > 3:
            recommendations.append(ProcessRecommendation(
                category="quality",
                recommendation="Wiele wymiarów z wąskimi tolerancjami - rozważ dłuższy czas chłodzenia",
                reason=f"{len(context.tolerance_warnings)} wymiarów z wymagającymi tolerancjami",
                priority="high"
            ))

        # Critical dimensions
        if len(context.critical_dimensions) > 5:
            recommendations.append(ProcessRecommendation(
                category="quality",
                recommendation="Dużo wymiarów krytycznych - zalecana pełna kontrola pierwszych detali",
                reason=f"{len(context.critical_dimensions)} wymiarów krytycznych",
                priority="medium"
            ))

        # Wall thickness
        if context.wall_thickness_dims:
            recommendations.append(ProcessRecommendation(
                category="cooling",
                recommendation="Zidentyfikowano wymiary grubości ścianek - dostosuj czas chłodzenia",
                reason="Wykryto specyfikacje grubości ścianek na rysunku",
                priority="medium"
            ))

        # Cavity count
        if context.cavity_count and context.cavity_count > 1:
            recommendations.append(ProcessRecommendation(
                category="process",
                recommendation=f"Forma {context.cavity_count}-gniazdowa - sprawdź balans wypełniania",
                reason=f"Wykryto {context.cavity_count} gniazd w tabliczce rysunkowej",
                priority="medium"
            ))

        context.process_recommendations = recommendations


# Singleton instance
_drawing_context_builder: Optional[DrawingContextBuilder] = None


def get_drawing_context_builder() -> DrawingContextBuilder:
    """Get singleton drawing context builder instance."""
    global _drawing_context_builder
    if _drawing_context_builder is None:
        _drawing_context_builder = DrawingContextBuilder()
    return _drawing_context_builder
