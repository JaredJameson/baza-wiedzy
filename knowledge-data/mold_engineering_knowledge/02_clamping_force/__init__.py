# CLAMPING FORCE MODULE
# =====================
# Obliczenia siły zwarcia formy wtryskowej

from .clamping_calculations import (
    calculate_clamping_force,
    calculate_clamping_force_from_cavity_pressure,
    select_machine_for_mold,
    estimate_clamping_force_by_weight,
    get_machine_specification,
    calculate_clamping_unit_forces,
    PlasticMaterial,
    ClampingForceResult,
    MachineClampingSpec,
    ClampingUnitForces,
    FILLING_PRESSURE_FACTORS,
    MACHINE_SPECIFICATIONS,
)
