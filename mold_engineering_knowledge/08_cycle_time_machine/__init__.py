"""
08_CYCLE_TIME_MACHINE
=====================

Moduł obliczeń dla czasu cyklu wtrysku i parametrów wtryskarki.

Zawiera:
1. Obliczenia czasu cyklu (cooling, injection, total)
2. Dobór maszyny (shot size, clamping, plasticizing)
3. BAZA DANYCH WTRYSKAREK - 110+ modeli od 6 producentów:
   - ENGEL (Austria): e-mac, victory, duo
   - KraussMaffei (Niemcy): PX, CX, GX
   - Haitian (Chiny): Mars, Jupiter
   - Zhafir (Niemcy/Chiny): Venus
   - Toyo (Japonia): Si series
   - Sumitomo Demag (Japonia/Niemcy): IntElect, El-Exis SP

Przykład użycia:
    from mold_engineering_knowledge import (
        calculate_cycle_time, 
        find_best_machine,
        search_machines,
        DriveType, 
        ApplicationSegment
    )
    
    # Czas cyklu
    cycle = calculate_cycle_time(
        wall_thickness_mm=2.5,
        shot_weight_g=150,
        material="ABS",
        num_cavities=4
    )
    print(f"Czas cyklu: {cycle.total_cycle_time_s}s")
    
    # Wyszukiwanie maszyn elektrycznych 100-200T
    machines = search_machines(
        min_clamping_ton=100,
        max_clamping_ton=200,
        drive_type=DriveType.ALL_ELECTRIC
    )
    
    # Dobór najlepszej maszyny
    results = find_best_machine(
        required_clamping_ton=150,
        required_shot_weight_g=200,
        application=ApplicationSegment.PRECISION,
        prefer_electric=True
    )
    for r in results[:3]:
        print(f"{r.machine.manufacturer.value} {r.machine.model}: {r.match_score}%")
"""

from .cycle_time_calculations import (
    # Enumerations
    MachineType,
    ClampType,
    RunnerType,
    EjectionMethod,
    MaterialCategory,
    
    # Data classes
    CycleTimeResult,
    CoolingTimeResult,
    InjectionTimeResult,
    ShotSizeResult,
    MachineSelectionResult,
    PlasticizingResult,
    ResidenceTimeResult,
    
    # Cooling time
    calculate_cooling_time,
    estimate_cooling_time_quick,
    
    # Injection time
    calculate_injection_time,
    
    # Total cycle time
    calculate_cycle_time,
    estimate_cycle_time_quick,
    
    # Shot size
    calculate_shot_size,
    convert_shot_capacity_for_material,
    
    # Machine selection
    select_injection_machine,
    get_machine_specifications,
    
    # Plasticizing
    calculate_plasticizing_time,
    
    # Residence time
    calculate_residence_time,
    
    # Production output
    calculate_production_output,
    
    # Constants
    THERMAL_DIFFUSIVITY,
    MATERIAL_TEMPERATURES,
    MELT_DENSITY,
    SOLID_DENSITY,
    MACHINE_DRY_CYCLE,
    INJECTION_SPEED_BY_TONNAGE,
    PLASTICIZING_CAPACITY,
)

from .machine_database import (
    # Enumerations
    Manufacturer,
    DriveType,
    ClampingType,
    ApplicationSegment,
    EnergyClass,
    
    # Data classes
    InjectionUnit,
    ClampingUnit,
    MachinePerformance,
    MachineModel,
    MachineSearchResult,
    
    # Database
    MACHINE_DATABASE,
    build_machine_database,
    
    # Search functions
    search_machines,
    find_best_machine,
    get_manufacturer_summary,
    compare_technologies,
)

__all__ = [
    # === Cycle Time Calculations ===
    # Enumerations
    "MachineType",
    "ClampType",
    "RunnerType",
    "EjectionMethod",
    "MaterialCategory",
    
    # Data classes
    "CycleTimeResult",
    "CoolingTimeResult",
    "InjectionTimeResult",
    "ShotSizeResult",
    "MachineSelectionResult",
    "PlasticizingResult",
    "ResidenceTimeResult",
    
    # Functions
    "calculate_cooling_time",
    "estimate_cooling_time_quick",
    "calculate_injection_time",
    "calculate_cycle_time",
    "estimate_cycle_time_quick",
    "calculate_shot_size",
    "convert_shot_capacity_for_material",
    "select_injection_machine",
    "get_machine_specifications",
    "calculate_plasticizing_time",
    "calculate_residence_time",
    "calculate_production_output",
    
    # Constants
    "THERMAL_DIFFUSIVITY",
    "MATERIAL_TEMPERATURES",
    "MELT_DENSITY",
    "SOLID_DENSITY",
    "MACHINE_DRY_CYCLE",
    "INJECTION_SPEED_BY_TONNAGE",
    "PLASTICIZING_CAPACITY",
    
    # === Machine Database ===
    # Enumerations
    "Manufacturer",
    "DriveType",
    "ClampingType",
    "ApplicationSegment",
    "EnergyClass",
    
    # Data classes
    "InjectionUnit",
    "ClampingUnit",
    "MachinePerformance",
    "MachineModel",
    "MachineSearchResult",
    
    # Database
    "MACHINE_DATABASE",
    "build_machine_database",
    
    # Search functions
    "search_machines",
    "find_best_machine",
    "get_manufacturer_summary",
    "compare_technologies",
]
