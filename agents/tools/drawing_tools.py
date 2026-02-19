"""
Technical Drawing Analysis Tools.

LangChain tools for analyzing technical drawings (PDF) using Claude Vision.
Extracts dimensions, tolerances, title block info, and material specifications.
"""

from typing import Dict, Any, Optional, List
from pathlib import Path
from langchain_core.tools import tool


@tool
async def analyze_drawing(
    drawing_path: str,
    mold_id: Optional[str] = None,
    project_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Analyze a technical drawing (PDF) and extract all relevant information.

    This tool processes technical drawings of injection molded parts and extracts:
    - Title block information (part number, material, revision, etc.)
    - All dimensions with tolerances
    - Critical dimensions (marked with ▼ or ◆)
    - GD&T symbols and specifications
    - Wall thickness and draft angle callouts
    - Material specifications mapped to ARGUS material IDs

    The analysis generates context that helps with:
    - Process parameter recommendations
    - Tolerance analysis for quality planning
    - Material identification for processing

    Args:
        drawing_path: Path to PDF drawing file
        mold_id: Optional mold ID to associate with drawing
        project_id: Optional project ID to associate with drawing

    Returns:
        Drawing analysis results including dimensions, title block info,
        material mapping, tolerance warnings, and AI-ready context.
    """

    from argus.services.drawing_analysis import get_drawing_context_builder

    pdf_path = Path(drawing_path)

    if not pdf_path.exists():
        return {"error": f"Drawing file not found: {drawing_path}"}

    if pdf_path.suffix.lower() != ".pdf":
        return {"error": f"Unsupported file format. Expected PDF, got: {pdf_path.suffix}"}

    try:
        builder = get_drawing_context_builder()

        # Create output directory for page images
        output_dir = pdf_path.parent / f"{pdf_path.stem}_analysis"

        # Build full context
        context = await builder.build_context(
            pdf_path=pdf_path,
            output_dir=output_dir
        )

        # Format result
        result = {
            "success": True,
            "drawing_path": str(pdf_path),
            "page_count": len(context.page_images),

            # Title block info
            "title_block": None,
            "material": {
                "from_drawing": None,
                "argus_id": context.material_argus_id
            },

            # Dimensions summary
            "dimensions": {
                "total": context.total_dimensions,
                "critical_count": context.critical_dimensions,
                "items": []
            },

            # Analysis results
            "tolerance_warnings": [
                {
                    "dimension": w.dimension_value,
                    "issue": w.issue,
                    "recommendation": w.recommendation
                }
                for w in context.tolerance_warnings
            ],

            "process_recommendations": [
                {
                    "category": r.category,
                    "recommendation": r.recommendation,
                    "priority": r.priority
                }
                for r in context.process_recommendations
            ],

            # AI context (markdown)
            "ai_context": context.generate_agent_context(),

            # Tokens used
            "tokens_used": context.tokens_used
        }

        # Add title block if available
        if context.title_block:
            tb = context.title_block
            result["title_block"] = {
                "part_number": tb.identification.part_number,
                "part_name": tb.identification.part_name,
                "revision": tb.identification.revision,
                "drawing_number": tb.identification.drawing_number,
                "scale": tb.identification.scale
            }

            if tb.material:
                result["material"]["from_drawing"] = tb.material.material_standard
                result["title_block"]["material_standard"] = tb.material.material_standard
                result["title_block"]["material_color"] = tb.material.color

            if tb.geometry:
                result["title_block"]["wall_thickness_mm"] = tb.geometry.wall_thickness_mm
                result["title_block"]["flow_length_mm"] = tb.geometry.flow_length_mm
                result["title_block"]["mass_g"] = tb.geometry.mass_g

            if tb.documentation:
                result["title_block"]["tolerance_class"] = tb.documentation.tolerance_class
                result["title_block"]["customer"] = tb.documentation.customer

        # Add dimension list
        for dim in context.dimensions:
            result["dimensions"]["items"].append({
                "number": dim.number,
                "value": dim.value,
                "tolerance": dim.tolerance,
                "type": dim.dimension_type.value if hasattr(dim.dimension_type, 'value') else str(dim.dimension_type),
                "is_critical": dim.is_critical,
                "section": dim.section
            })

        return result

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "drawing_path": str(pdf_path)
        }


@tool
async def get_drawing_dimensions(
    drawing_path: str,
    critical_only: bool = False,
    dimension_type: Optional[str] = None
) -> Dict[str, Any]:
    """
    Extract dimensions from a technical drawing.

    Parses drawing and returns list of all dimensions with their values,
    tolerances, and types. Can filter to show only critical dimensions
    or specific dimension types.

    Args:
        drawing_path: Path to PDF drawing file
        critical_only: If True, return only critical dimensions (marked ▼ or ◆)
        dimension_type: Filter by type: linear, diameter, radius, angle, thread,
                       surface, gdt, wall_thickness, draft_angle

    Returns:
        List of extracted dimensions with details.
    """

    from argus.services.drawing_analysis import get_drawing_context_builder

    pdf_path = Path(drawing_path)

    if not pdf_path.exists():
        return {"error": f"Drawing file not found: {drawing_path}"}

    try:
        builder = get_drawing_context_builder()

        # Create output directory
        output_dir = pdf_path.parent / f"{pdf_path.stem}_dims"

        # Build context
        context = await builder.build_context(
            pdf_path=pdf_path,
            output_dir=output_dir
        )

        # Filter dimensions
        dimensions = context.dimensions

        if critical_only:
            dimensions = [d for d in dimensions if d.is_critical]

        if dimension_type:
            dimension_type = dimension_type.lower()
            dimensions = [
                d for d in dimensions
                if (hasattr(d.dimension_type, 'value') and d.dimension_type.value == dimension_type)
                or str(d.dimension_type).lower() == dimension_type
            ]

        return {
            "success": True,
            "drawing_path": str(pdf_path),
            "total_found": len(dimensions),
            "filter_applied": {
                "critical_only": critical_only,
                "dimension_type": dimension_type
            },
            "dimensions": [
                {
                    "number": d.number,
                    "value": d.value,
                    "tolerance": d.tolerance,
                    "unit": d.unit,
                    "type": d.dimension_type.value if hasattr(d.dimension_type, 'value') else str(d.dimension_type),
                    "is_critical": d.is_critical,
                    "section": d.section,
                    "note": d.note,
                    "confidence": d.confidence
                }
                for d in dimensions
            ]
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "drawing_path": str(pdf_path)
        }


@tool
async def get_drawing_title_block(
    drawing_path: str
) -> Dict[str, Any]:
    """
    Extract title block information from a technical drawing.

    Parses the title block (tabliczka rysunkowa) to extract:
    - Part identification (number, name, revision)
    - Material specification
    - Geometry information (weight, dimensions)
    - Documentation info (customer, tolerance class, dates)
    - Mold-specific info (cavities, gate type)

    Args:
        drawing_path: Path to PDF drawing file

    Returns:
        Title block information in structured format.
    """

    from argus.services.drawing_analysis import get_title_block_extractor
    from argus.services.drawing_analysis import get_pdf_converter

    pdf_path = Path(drawing_path)

    if not pdf_path.exists():
        return {"error": f"Drawing file not found: {drawing_path}"}

    try:
        # Convert first page
        converter = get_pdf_converter()
        output_dir = pdf_path.parent / f"{pdf_path.stem}_tb"
        output_dir.mkdir(parents=True, exist_ok=True)

        first_page = output_dir / "page_001.png"
        await converter.get_page_image(
            pdf_path=pdf_path,
            page_number=1,
            output_path=first_page,
            dpi=300
        )

        # Extract title block
        extractor = get_title_block_extractor()
        tb_info = await extractor.extract_from_image(first_page)

        if not tb_info:
            return {
                "success": False,
                "error": "Could not extract title block information",
                "drawing_path": str(pdf_path)
            }

        # Format result
        result = {
            "success": True,
            "drawing_path": str(pdf_path),
            "title_block": {
                "identification": {
                    "part_number": tb_info.identification.part_number,
                    "part_name": tb_info.identification.part_name,
                    "revision": tb_info.identification.revision,
                    "drawing_number": tb_info.identification.drawing_number,
                    "scale": tb_info.identification.scale
                }
            },
            "tokens_used": tb_info.tokens_used
        }

        if tb_info.material:
            result["title_block"]["material"] = {
                "standard": tb_info.material.material_standard,
                "color": tb_info.material.color,
                "supplier": tb_info.material.supplier,
                "filler": tb_info.material.filler_percentage
            }

        if tb_info.geometry:
            result["title_block"]["geometry"] = {
                "wall_thickness_mm": tb_info.geometry.wall_thickness_mm,
                "flow_length_mm": tb_info.geometry.flow_length_mm,
                "projected_area_cm2": tb_info.geometry.projected_area_cm2,
                "mass_g": tb_info.geometry.mass_g
            }

        if tb_info.documentation:
            result["title_block"]["documentation"] = {
                "tolerance_class": tb_info.documentation.tolerance_class,
                "customer": tb_info.documentation.customer,
                "project": tb_info.documentation.project,
                "date": tb_info.documentation.date
            }

        if tb_info.mold_specific:
            result["title_block"]["mold"] = {
                "num_cavities": tb_info.mold_specific.num_cavities,
                "mold_number": tb_info.mold_specific.mold_number,
                "gate_type": tb_info.mold_specific.gate_type,
                "runner_type": tb_info.mold_specific.runner_type
            }

        # Add markdown summary
        result["summary_markdown"] = tb_info.generate_markdown()

        return result

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "drawing_path": str(pdf_path)
        }


@tool
async def get_material_from_drawing(
    drawing_path: str
) -> Dict[str, Any]:
    """
    Extract and map material specification from technical drawing.

    Reads material designation from drawing title block and maps it
    to ARGUS material ID for process parameter lookup.

    Supports common injection molding materials:
    - Polyamides: PA6, PA66, PA66-GF30, etc.
    - Polycarbonates: PC, PC/ABS
    - Polyolefins: PP, PE-HD, PE-LD
    - Engineering plastics: POM, PBT, PET, PMMA
    - Elastomers: TPE, TPU

    Args:
        drawing_path: Path to PDF drawing file

    Returns:
        Material specification with ARGUS mapping and processing info.
    """

    from argus.services.drawing_analysis import get_drawing_context_builder

    pdf_path = Path(drawing_path)

    if not pdf_path.exists():
        return {"error": f"Drawing file not found: {drawing_path}"}

    try:
        builder = get_drawing_context_builder()

        # Create output directory
        output_dir = pdf_path.parent / f"{pdf_path.stem}_mat"

        # Build context (will extract title block)
        context = await builder.build_context(
            pdf_path=pdf_path,
            output_dir=output_dir
        )

        result = {
            "success": True,
            "drawing_path": str(pdf_path),
            "material_from_drawing": None,
            "argus_material_id": context.material_argus_id,
            "mapping_confidence": None,
            "processing_info": None
        }

        if context.title_block and context.title_block.material:
            result["material_from_drawing"] = {
                "standard": context.title_block.material.material_standard,
                "color": context.title_block.material.color,
                "supplier": context.title_block.material.supplier,
                "filler": context.title_block.material.filler_percentage
            }
            result["mapping_confidence"] = "high" if context.material_argus_id else "unmapped"

        # Get processing info if material mapped
        if context.material_argus_id:
            try:
                from argus.agents.tools.material_tools import material_get_processing

                processing = await material_get_processing.ainvoke(context.material_argus_id)

                if "error" not in processing:
                    result["processing_info"] = processing
            except Exception:
                pass  # Processing info is optional

        return result

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "drawing_path": str(pdf_path)
        }


@tool
async def validate_drawing_tolerances(
    drawing_path: str,
    material_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Validate tolerances from drawing against material capabilities.

    Analyzes dimension tolerances and checks if they are achievable
    with injection molding process for the specified material.

    Checks:
    - Tolerance achievability based on material shrinkage
    - Standard tolerance class compliance (DIN 16901)
    - Critical dimension identification
    - Process capability requirements

    Args:
        drawing_path: Path to PDF drawing file
        material_id: Optional ARGUS material ID (auto-detected if not provided)

    Returns:
        Tolerance validation results with warnings and recommendations.
    """

    from argus.services.drawing_analysis import get_drawing_context_builder

    pdf_path = Path(drawing_path)

    if not pdf_path.exists():
        return {"error": f"Drawing file not found: {drawing_path}"}

    try:
        builder = get_drawing_context_builder()

        # Create output directory
        output_dir = pdf_path.parent / f"{pdf_path.stem}_tol"

        # Build context
        context = await builder.build_context(
            pdf_path=pdf_path,
            output_dir=output_dir
        )

        # Use provided material or auto-detected
        mat_id = material_id or context.material_argus_id

        result = {
            "success": True,
            "drawing_path": str(pdf_path),
            "material_id": mat_id,
            "total_dimensions": context.total_dimensions,
            "critical_dimensions": context.critical_dimensions,
            "tolerance_warnings": [
                {
                    "dimension": w.dimension_value,
                    "issue": w.issue,
                    "recommendation": w.recommendation,
                    "severity": w.severity
                }
                for w in context.tolerance_warnings
            ],
            "process_recommendations": [
                {
                    "category": r.category,
                    "recommendation": r.recommendation,
                    "priority": r.priority
                }
                for r in context.process_recommendations
            ],
            "validation_summary": {
                "warnings_count": len(context.tolerance_warnings),
                "critical_issues": sum(1 for w in context.tolerance_warnings if w.severity == "high"),
                "recommendations_count": len(context.process_recommendations)
            }
        }

        # Add tolerance class info if available
        if context.title_block and context.title_block.documentation:
            result["tolerance_class"] = context.title_block.documentation.tolerance_class

        return result

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "drawing_path": str(pdf_path)
        }


# Tool list for export
DRAWING_TOOLS = [
    analyze_drawing,
    get_drawing_dimensions,
    get_drawing_title_block,
    get_material_from_drawing,
    validate_drawing_tolerances
]
