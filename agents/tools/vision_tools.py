"""
Vision Tools.

LangChain tools for image analysis using Claude Vision.
"""

import base64
from typing import Dict, Any, Optional
from langchain_core.tools import tool


@tool
async def analyze_machine_screen(
    image_base64: str,
    mime_type: str = "image/jpeg",
    material: Optional[str] = None,
    mold_context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Analyze injection molding machine screen image.
    
    Extracts process parameters from machine display screens.
    Supports: ENGEL, ARBURG, KraussMaffei, Haitian, Sumitomo, etc.
    
    Args:
        image_base64: Base64 encoded image
        mime_type: Image MIME type (image/jpeg, image/png)
        material: Material being processed (for comparison)
        mold_context: Mold information for context
    
    Returns:
        Detected parameters, issues, and recommendations.
    """
    
    from argus.services.vision import get_vision_service
    
    vision_service = get_vision_service()
    
    # Build context
    context = {}
    if material:
        context["material"] = material
    if mold_context:
        context.update(mold_context)
    
    # Decode image
    image_bytes = base64.b64decode(image_base64)
    
    # Analyze
    result = await vision_service.analyze_image(
        image_data=image_bytes,
        mime_type=mime_type,
        context=context if context else None,
        analysis_type="machine_screen"
    )
    
    return {
        "image_type": result.image_type.value,
        "machine_brand": result.machine_brand,
        "parameters_detected": result.parameters_detected,
        "parameter_issues": result.parameter_issues,
        "recommendations": result.recommendations,
        "confidence": result.confidence
    }


@tool
async def analyze_defect_photo(
    image_base64: str,
    mime_type: str = "image/jpeg",
    defect_description: Optional[str] = None
) -> Dict[str, Any]:
    """
    Analyze photo of injection molding defect.
    
    Identifies defect type, location, and severity.
    Provides troubleshooting recommendations.
    
    Args:
        image_base64: Base64 encoded image
        mime_type: Image MIME type
        defect_description: Optional user description of the defect
    
    Returns:
        Defect identification and troubleshooting steps.
    """
    
    from argus.services.vision import get_vision_service
    
    vision_service = get_vision_service()
    
    context = None
    if defect_description:
        context = {"known_issues": defect_description}
    
    image_bytes = base64.b64decode(image_base64)
    
    result = await vision_service.analyze_image(
        image_data=image_bytes,
        mime_type=mime_type,
        context=context,
        analysis_type="defect"
    )
    
    response = {
        "image_type": result.image_type.value,
        "defect_detected": result.defect_detected,
        "recommendations": result.recommendations,
        "confidence": result.confidence
    }
    
    # Add troubleshooting if defect detected
    if result.defect_detected and result.defect_detected.get("type"):
        from argus.agents.tools.troubleshoot_tools import troubleshoot
        
        defect_type = result.defect_detected["type"]
        troubleshooting = troubleshoot.invoke(defect_type)
        
        if "error" not in troubleshooting:
            response["troubleshooting"] = troubleshooting
    
    return response


@tool
async def compare_parameters(
    detected_params: Dict[str, Any],
    material: str,
    wall_thickness: Optional[float] = None
) -> Dict[str, Any]:
    """
    Compare detected parameters with material recommendations.
    
    Args:
        detected_params: Parameters detected from image
        material: Material grade (e.g., PA66-GF30)
        wall_thickness: Wall thickness for cooling calculation
    
    Returns:
        Comparison with issues and recommendations.
    """
    
    from argus.services.vision import get_vision_service
    from argus.agents.tools.material_tools import material_get
    from argus.guard_rails import validate_parameters
    
    # Get material recommendations
    mat_data = material_get.invoke(material)
    
    if "error" in mat_data:
        return {"error": mat_data["error"]}
    
    # Validate with guard rails
    validation = validate_parameters(
        parameters=detected_params,
        material=material
    )
    
    # Build comparison
    comparison = {
        "material": material,
        "parameters_analyzed": len(detected_params),
        "issues_found": len(validation.issues),
        "issues": [],
        "passed": validation.passed,
        "blocked": validation.blocked
    }
    
    # Format issues
    for issue in validation.issues:
        comparison["issues"].append({
            "parameter": issue.parameter,
            "current_value": issue.current_value,
            "recommended": issue.limit_description,
            "severity": issue.severity.value,
            "message": issue.message,
            "action": issue.action
        })
    
    # Add material recommendations for reference
    processing = mat_data.get("processing", {})
    comparison["material_recommendations"] = {
        "melt_temp": processing.get("melt_temp"),
        "mold_temp": processing.get("mold_temp"),
        "drying": processing.get("drying")
    }
    
    # Calculate cooling time if wall thickness provided
    if wall_thickness:
        from argus.agents.tools.calculation_tools import calculate_cooling_time
        
        cooling_result = calculate_cooling_time.invoke({
            "wall_thickness": wall_thickness,
            "material": material
        })
        
        if "cooling_time_with_safety" in cooling_result:
            comparison["calculated_cooling_time"] = cooling_result["cooling_time_with_safety"]
            
            # Compare with detected
            if detected_params.get("cooling_time"):
                detected_cooling = detected_params["cooling_time"]
                recommended = cooling_result["cooling_time_with_safety"]
                
                if detected_cooling < recommended * 0.8:
                    comparison["issues"].append({
                        "parameter": "cooling_time",
                        "current_value": detected_cooling,
                        "recommended": f">= {recommended}s",
                        "severity": "high",
                        "message": f"Czas chłodzenia {detected_cooling}s za krótki",
                        "action": f"Zwiększ do min. {recommended}s"
                    })
    
    return comparison


@tool
async def extract_material_datasheet(
    image_base64: str,
    mime_type: str = "image/jpeg"
) -> Dict[str, Any]:
    """
    Extract data from material technical datasheet image.
    
    Uses OCR to extract processing parameters and properties
    from material datasheets.
    
    Args:
        image_base64: Base64 encoded image of datasheet
        mime_type: Image MIME type
    
    Returns:
        Extracted material data.
    """
    
    from argus.services.vision import get_vision_service
    
    vision_service = get_vision_service()
    
    image_bytes = base64.b64decode(image_base64)
    
    result = await vision_service.analyze_image(
        image_data=image_bytes,
        mime_type=mime_type,
        analysis_type="material_datasheet"
    )
    
    return {
        "image_type": result.image_type.value,
        "extracted_data": result.parameters_detected,
        "confidence": result.confidence,
        "raw_analysis": result.raw_response[:500] if result.raw_response else None
    }


@tool
def prepare_image_for_analysis(
    image_path: str
) -> Dict[str, Any]:
    """
    Prepare image file for analysis (resize, encode).
    
    Args:
        image_path: Path to image file
    
    Returns:
        Base64 encoded image ready for analysis.
    """
    
    import os
    from pathlib import Path
    
    path = Path(image_path)
    
    if not path.exists():
        return {"error": f"File not found: {image_path}"}
    
    # Read file
    with open(path, "rb") as f:
        image_bytes = f.read()
    
    # Detect mime type
    mime_type = "image/jpeg"
    suffix = path.suffix.lower()
    if suffix == ".png":
        mime_type = "image/png"
    elif suffix == ".gif":
        mime_type = "image/gif"
    elif suffix == ".webp":
        mime_type = "image/webp"
    
    # Check size
    size_mb = len(image_bytes) / (1024 * 1024)
    
    if size_mb > 4:
        # Need to resize
        from argus.services.vision import get_vision_service
        
        vision_service = get_vision_service()
        image_bytes, mime_type = vision_service.preprocess_image(
            image_bytes, mime_type
        )
    
    # Encode
    image_base64 = base64.b64encode(image_bytes).decode("utf-8")
    
    return {
        "base64": image_base64,
        "mime_type": mime_type,
        "original_size_mb": round(size_mb, 2),
        "encoded_length": len(image_base64),
        "ready_for_analysis": True
    }
