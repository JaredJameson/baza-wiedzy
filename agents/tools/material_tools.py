"""
Material Tools.

LangChain tools for plastic material information and selection.
Uses comprehensive Moldflow database from Appendix A.
"""

from typing import Optional, Dict, Any, List
from langchain_core.tools import tool

# Import comprehensive database
from argus.calculations.plastic_materials import (
    get_material as get_plastic_material,
    search_materials as search_plastic_materials,
    compare_materials as compare_plastic_materials,
    get_processing_parameters,
    PLASTIC_MATERIALS,
    MaterialFamily
)


# =============================================================================
# LEGACY MATERIAL DATABASE (for backward compatibility and Polish notes)
# =============================================================================

MATERIAL_DATABASE = {
    "PA66_GF30": {
        "name": "PA66-GF30",
        "family": "PA",
        "description": "Polyamid 66 z 30% włókna szklanego",
        "processing": {
            "melt_temp": {"min": 270, "recommended": 285, "max": 300},
            "mold_temp": {"min": 80, "recommended": 90, "max": 120},
            "drying": {"temp": 80, "time": 4, "max_moisture": 0.1},
            "injection_pressure": {"min": 800, "max": 1500},
            "injection_speed": "medium-fast"
        },
        "properties": {
            "density": 1.35,
            "shrinkage_parallel": 0.3,
            "shrinkage_perpendicular": 0.8,
            "hdt": 250,
            "tensile_strength": 180,
            "tensile_modulus": 9000
        },
        "notes": [
            "Materiał higroskopijny - WYMAGANE suszenie",
            "Wysoka odporność temperaturowa",
            "Stosować gorące kanały lub krótkie zimne"
        ],
        "applications": ["Części konstrukcyjne", "Elementy pod maską samochodu", "Obudowy elektroniki"]
    },
    "PP": {
        "name": "PP (Polypropylene)",
        "family": "PP",
        "description": "Polipropylen homopolimer",
        "processing": {
            "melt_temp": {"min": 200, "recommended": 230, "max": 280},
            "mold_temp": {"min": 20, "recommended": 40, "max": 80},
            "drying": None,
            "injection_pressure": {"min": 600, "max": 1200},
            "injection_speed": "fast"
        },
        "properties": {
            "density": 0.91,
            "shrinkage_parallel": 1.5,
            "shrinkage_perpendicular": 1.5,
            "hdt": 100,
            "tensile_strength": 35,
            "tensile_modulus": 1500
        },
        "notes": [
            "Nie wymaga suszenia",
            "Wysoki skurcz - uwzględnić w projekcie formy",
            "Dobra odporność chemiczna"
        ],
        "applications": ["Opakowania", "AGD", "Automotive interior"]
    },
    "ABS": {
        "name": "ABS",
        "family": "ABS",
        "description": "Akrylonitryl-butadien-styren",
        "processing": {
            "melt_temp": {"min": 220, "recommended": 240, "max": 270},
            "mold_temp": {"min": 50, "recommended": 65, "max": 85},
            "drying": {"temp": 80, "time": 3, "max_moisture": 0.1},
            "injection_pressure": {"min": 700, "max": 1400},
            "injection_speed": "medium"
        },
        "properties": {
            "density": 1.05,
            "shrinkage_parallel": 0.5,
            "shrinkage_perpendicular": 0.5,
            "hdt": 98,
            "tensile_strength": 45,
            "tensile_modulus": 2300
        },
        "notes": [
            "Materiał higroskopijny - WYMAGANE suszenie",
            "Dobra udarność w niskich temperaturach",
            "Łatwy w galwanizacji"
        ],
        "applications": ["Obudowy elektroniki", "Zabawki", "Automotive interior"]
    },
    "PC": {
        "name": "PC (Polycarbonate)",
        "family": "PC",
        "description": "Poliwęglan",
        "processing": {
            "melt_temp": {"min": 280, "recommended": 300, "max": 320},
            "mold_temp": {"min": 80, "recommended": 100, "max": 120},
            "drying": {"temp": 120, "time": 4, "max_moisture": 0.02},
            "injection_pressure": {"min": 800, "max": 1600},
            "injection_speed": "medium-slow"
        },
        "properties": {
            "density": 1.20,
            "shrinkage_parallel": 0.6,
            "shrinkage_perpendicular": 0.6,
            "hdt": 135,
            "tensile_strength": 65,
            "tensile_modulus": 2400
        },
        "notes": [
            "Materiał BARDZO higroskopijny - KRYTYCZNE suszenie",
            "Wrażliwy na naprężenia wewnętrzne",
            "Wolny wtrysk dla uniknięcia smug"
        ],
        "applications": ["Optyka", "Szyby", "Obudowy elektryczne"]
    },
    "POM": {
        "name": "POM (Acetal)",
        "family": "POM",
        "description": "Poliacetal (Delrin)",
        "processing": {
            "melt_temp": {"min": 190, "recommended": 205, "max": 220},
            "mold_temp": {"min": 60, "recommended": 90, "max": 120},
            "drying": None,
            "injection_pressure": {"min": 700, "max": 1400},
            "injection_speed": "fast"
        },
        "properties": {
            "density": 1.42,
            "shrinkage_parallel": 2.0,
            "shrinkage_perpendicular": 2.0,
            "hdt": 110,
            "tensile_strength": 70,
            "tensile_modulus": 3000
        },
        "notes": [
            "Nie wymaga suszenia (ale zalecane)",
            "UWAGA: uwalnia formaldehyd przy degradacji",
            "Wysoki skurcz - krytyczne dla wymiarów"
        ],
        "applications": ["Koła zębate", "Łożyska", "Elementy precyzyjne"]
    }
}


# =============================================================================
# TOOLS
# =============================================================================

@tool
def material_get(material_name: str) -> Dict[str, Any]:
    """
    Get complete material properties from database.
    
    Args:
        material_name: Material grade name (e.g., "PA66-GF30", "PP", "ABS")
    
    Returns:
        Dictionary with processing parameters, thermal properties, shrinkage, etc.
        Returns error message if material not found.
    """
    
    # Normalize name
    key = material_name.upper().replace("-", "_").replace(" ", "_")
    
    # Direct lookup
    if key in MATERIAL_DATABASE:
        return MATERIAL_DATABASE[key]
    
    # Try partial match
    for db_key, data in MATERIAL_DATABASE.items():
        if key in db_key or db_key in key:
            return data
        if data.get("name", "").upper().replace("-", "_").replace(" ", "_") == key:
            return data
    
    # Family lookup
    for db_key, data in MATERIAL_DATABASE.items():
        if data.get("family") == key:
            return data
    
    return {
        "error": f"Material '{material_name}' not found in database",
        "available_materials": list(MATERIAL_DATABASE.keys()),
        "suggestion": "Try searching by family (PA, PP, ABS, PC, POM) or full name"
    }


@tool
def material_search(query: str, family: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Search materials by query string or properties.
    
    Args:
        query: Search query (name, property, application)
        family: Optional filter by material family (PA, PP, ABS, etc.)
    
    Returns:
        List of matching materials with key properties.
    """
    
    query_lower = query.lower()
    results = []
    
    for key, data in MATERIAL_DATABASE.items():
        # Filter by family if specified
        if family and data.get("family") != family.upper():
            continue
        
        # Search in name
        if query_lower in data.get("name", "").lower():
            results.append(_material_summary(key, data))
            continue
        
        # Search in description
        if query_lower in data.get("description", "").lower():
            results.append(_material_summary(key, data))
            continue
        
        # Search in applications
        for app in data.get("applications", []):
            if query_lower in app.lower():
                results.append(_material_summary(key, data))
                break
        
        # Search in notes
        for note in data.get("notes", []):
            if query_lower in note.lower():
                results.append(_material_summary(key, data))
                break
    
    if not results:
        return [{
            "message": f"No materials found for query: '{query}'",
            "suggestion": "Try broader terms or search by family"
        }]
    
    return results


@tool
def material_compare(material1: str, material2: str) -> Dict[str, Any]:
    """
    Compare two materials side by side.
    
    Args:
        material1: First material name
        material2: Second material name
    
    Returns:
        Comparison table with properties of both materials.
    """
    
    mat1 = material_get.invoke(material1)
    mat2 = material_get.invoke(material2)
    
    if "error" in mat1:
        return {"error": f"Material 1: {mat1['error']}"}
    if "error" in mat2:
        return {"error": f"Material 2: {mat2['error']}"}
    
    comparison = {
        "materials": [mat1.get("name"), mat2.get("name")],
        "processing": {
            "melt_temp": [
                mat1.get("processing", {}).get("melt_temp", {}),
                mat2.get("processing", {}).get("melt_temp", {})
            ],
            "mold_temp": [
                mat1.get("processing", {}).get("mold_temp", {}),
                mat2.get("processing", {}).get("mold_temp", {})
            ],
            "requires_drying": [
                mat1.get("processing", {}).get("drying") is not None,
                mat2.get("processing", {}).get("drying") is not None
            ]
        },
        "properties": {
            "density": [
                mat1.get("properties", {}).get("density"),
                mat2.get("properties", {}).get("density")
            ],
            "shrinkage": [
                mat1.get("properties", {}).get("shrinkage_parallel"),
                mat2.get("properties", {}).get("shrinkage_parallel")
            ],
            "hdt": [
                mat1.get("properties", {}).get("hdt"),
                mat2.get("properties", {}).get("hdt")
            ],
            "tensile_strength": [
                mat1.get("properties", {}).get("tensile_strength"),
                mat2.get("properties", {}).get("tensile_strength")
            ]
        },
        "recommendation": _generate_recommendation(mat1, mat2)
    }
    
    return comparison


@tool
def material_get_drying_params(material_name: str) -> Dict[str, Any]:
    """
    Get drying parameters for a material.
    
    Args:
        material_name: Material name
    
    Returns:
        Drying requirements or indication that drying is not required.
    """
    
    mat = material_get.invoke(material_name)
    
    if "error" in mat:
        return mat
    
    drying = mat.get("processing", {}).get("drying")
    
    if drying is None:
        return {
            "material": mat.get("name"),
            "requires_drying": False,
            "message": "Ten materiał nie wymaga suszenia przed przetwórstwem"
        }
    
    return {
        "material": mat.get("name"),
        "requires_drying": True,
        "drying_temperature": f"{drying['temp']}°C",
        "drying_time": f"{drying['time']} godzin(y)",
        "max_moisture": f"{drying['max_moisture']}%",
        "message": f"WYMAGANE suszenie: {drying['temp']}°C przez {drying['time']}h do wilgotności <{drying['max_moisture']}%"
    }


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def _material_summary(key: str, data: Dict) -> Dict[str, Any]:
    """Create a summary of material for search results."""
    
    return {
        "id": key,
        "name": data.get("name"),
        "family": data.get("family"),
        "melt_temp": data.get("processing", {}).get("melt_temp", {}).get("recommended"),
        "mold_temp": data.get("processing", {}).get("mold_temp", {}).get("recommended"),
        "requires_drying": data.get("processing", {}).get("drying") is not None,
        "shrinkage": data.get("properties", {}).get("shrinkage_parallel"),
        "applications": data.get("applications", [])[:2]
    }


def _generate_recommendation(mat1: Dict, mat2: Dict) -> str:
    """Generate recommendation comparing two materials."""
    
    name1 = mat1.get("name", "Material 1")
    name2 = mat2.get("name", "Material 2")
    
    advantages_1 = []
    advantages_2 = []
    
    # Compare HDT
    hdt1 = mat1.get("properties", {}).get("hdt", 0)
    hdt2 = mat2.get("properties", {}).get("hdt", 0)
    if hdt1 > hdt2:
        advantages_1.append("wyższa odporność temperaturowa")
    elif hdt2 > hdt1:
        advantages_2.append("wyższa odporność temperaturowa")
    
    # Compare shrinkage (lower is better)
    shrink1 = mat1.get("properties", {}).get("shrinkage_parallel", 0)
    shrink2 = mat2.get("properties", {}).get("shrinkage_parallel", 0)
    if shrink1 < shrink2:
        advantages_1.append("niższy skurcz")
    elif shrink2 < shrink1:
        advantages_2.append("niższy skurcz")
    
    # Compare drying requirement
    dry1 = mat1.get("processing", {}).get("drying") is not None
    dry2 = mat2.get("processing", {}).get("drying") is not None
    if not dry1 and dry2:
        advantages_1.append("nie wymaga suszenia")
    elif not dry2 and dry1:
        advantages_2.append("nie wymaga suszenia")
    
    parts = []
    if advantages_1:
        parts.append(f"{name1}: {', '.join(advantages_1)}")
    if advantages_2:
        parts.append(f"{name2}: {', '.join(advantages_2)}")
    
    if not parts:
        return "Materiały mają podobne właściwości. Wybór zależy od specyficznych wymagań aplikacji."
    
    return ". ".join(parts) + "."


# =============================================================================
# ENHANCED TOOLS (using full Moldflow database)
# =============================================================================

@tool
def material_get_full(material_name: str) -> Dict[str, Any]:
    """
    Get complete material properties from Moldflow database.
    
    Includes: thermal, mechanical, processing, and shrinkage properties.
    
    Args:
        material_name: Material name (ABS, PA66, PA66-GF30, PP, PC, etc.)
    
    Returns:
        Complete material datasheet with all properties.
    """
    
    mat = get_plastic_material(material_name)
    
    if not mat:
        return {
            "error": f"Material '{material_name}' not found",
            "available": list(PLASTIC_MATERIALS.keys())
        }
    
    return {
        "material": mat.material_name,
        "grade": f"{mat.trade_name} {mat.grade}",
        "supplier": mat.supplier,
        "description": mat.description,
        "family": mat.family.value,
        "cost": {
            "per_kg_usd": mat.cost_per_kg,
            "per_m3_usd": mat.cost_per_m3
        },
        "mechanical": {
            "modulus_mpa": mat.modulus,
            "yield_strength_mpa": mat.yield_strength,
            "strain_to_yield_pct": mat.strain_to_yield
        },
        "thermal": {
            "hdt_c": mat.dtul,
            "melt_temp_min_c": mat.melt_temp_min,
            "melt_temp_max_c": mat.melt_temp_max,
            "melt_temp_typical_c": mat.melt_temp_typical,
            "mold_temp_min_c": mat.coolant_temp_min,
            "mold_temp_max_c": mat.coolant_temp_max,
            "mold_temp_typical_c": mat.mold_temp_typical,
            "thermal_conductivity": mat.thermal_conductivity,
            "thermal_diffusivity": mat.thermal_diffusivity,
            "specific_heat": mat.specific_heat
        },
        "physical": {
            "density_solid": mat.density_solid,
            "density_melt": mat.density_melt,
            "thermal_expansion": mat.thermal_expansion
        },
        "shrinkage": {
            "min_pct": mat.shrinkage_min,
            "max_pct": mat.shrinkage_max,
            "typical_pct": mat.shrinkage_typical,
            "parallel_pct": mat.shrinkage_parallel,
            "perpendicular_pct": mat.shrinkage_perpendicular,
            "is_anisotropic": mat.is_anisotropic
        },
        "processing": {
            "max_shear_rate": mat.max_shear_rate,
            "is_hygroscopic": mat.is_hygroscopic,
            "drying_temp_c": mat.drying_temp,
            "drying_time_h": mat.drying_time
        }
    }


@tool
def material_search_advanced(
    max_cost: Optional[float] = None,
    min_hdt: Optional[float] = None,
    max_shrinkage: Optional[float] = None,
    family: Optional[str] = None,
    hygroscopic_only: Optional[bool] = None
) -> List[Dict[str, Any]]:
    """
    Search materials by properties and constraints.
    
    Args:
        max_cost: Maximum cost in USD/kg
        min_hdt: Minimum heat deflection temperature (°C)
        max_shrinkage: Maximum typical shrinkage (%)
        family: Material family (amorphous, semicrystalline, glass_filled)
        hygroscopic_only: Filter hygroscopic materials only
    
    Returns:
        List of matching materials sorted by cost.
    """
    
    family_enum = None
    if family:
        family_map = {
            "amorphous": MaterialFamily.AMORPHOUS,
            "semicrystalline": MaterialFamily.SEMICRYSTALLINE,
            "glass_filled": MaterialFamily.GLASS_FILLED,
            "glass-filled": MaterialFamily.GLASS_FILLED,
            "gf": MaterialFamily.GLASS_FILLED
        }
        family_enum = family_map.get(family.lower())
    
    return search_plastic_materials(
        max_cost_per_kg=max_cost,
        min_dtul=min_hdt,
        max_shrinkage=max_shrinkage,
        family=family_enum,
        is_hygroscopic=hygroscopic_only
    )


@tool
def material_compare_detailed(material1: str, material2: str) -> Dict[str, Any]:
    """
    Detailed comparison of two materials from Moldflow database.
    
    Args:
        material1: First material name
        material2: Second material name
    
    Returns:
        Detailed side-by-side comparison with recommendations.
    """
    
    return compare_plastic_materials(material1, material2)


@tool
def material_get_processing(material_name: str) -> Dict[str, Any]:
    """
    Get recommended processing parameters for a material.
    
    Args:
        material_name: Material name
    
    Returns:
        Complete processing parameters including temperatures,
        shrinkage, and drying requirements.
    """
    
    return get_processing_parameters(material_name)


@tool
def material_list_all() -> List[Dict[str, Any]]:
    """
    List all available materials in database.
    
    Returns:
        List of all materials with key properties.
    """
    
    results = []
    
    for key, mat in PLASTIC_MATERIALS.items():
        results.append({
            "material": mat.material_name,
            "family": mat.family.value,
            "cost_per_kg": mat.cost_per_kg,
            "hdt": mat.dtul,
            "shrinkage": mat.shrinkage_typical,
            "melt_temp": f"{mat.melt_temp_min}-{mat.melt_temp_max}°C",
            "hygroscopic": mat.is_hygroscopic
        })
    
    # Sort by family, then name
    results.sort(key=lambda x: (x["family"], x["material"]))
    
    return results
