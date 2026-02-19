"""
MOLD ENGINEERING KNOWLEDGE BASE
===============================

Repozytorium wzorów i obliczeń dla projektowania form wtryskowych.

Moduły:
- 01_cavity_design: Obliczenia gniazd formy
- 02_clamping_force: Obliczenia siły zwarcia
- 03_core_ejection: Sworznie rdzeniowe i wypychanie
- 04_cooling_system: System chłodzenia formy
- 05_gates_runners: Przewężki i kanały wlewowe
- 06_shrinkage_warpage: Skurcz i odkształcenia
- 07_core_pulling_mechanisms: Mechanizmy wysuwania rdzeni bocznych
- 08_cycle_time_machine: Czas cyklu i parametry wtryskarki
- 09_ejection_tolerances: Zaawansowane wypychanie i tolerancje

Przykład użycia:
    from mold_engineering_knowledge import calculate_clamping_force, PlasticMaterial
    
    result = calculate_clamping_force(
        projected_area_cm2=85,
        material=PlasticMaterial.ABS
    )
    
    from mold_engineering_knowledge import calculate_cycle_time, select_injection_machine
    
    cycle = calculate_cycle_time(
        wall_thickness_mm=2.5,
        shot_weight_g=150,
        material="ABS",
        num_cavities=4
    )
    print(f"Czas cyklu: {cycle.total_cycle_time_s}s")
    
    from mold_engineering_knowledge import calculate_tolerance, DimensionType
    
    tolerance = calculate_tolerance(
        dimension_mm=100,
        material="ABS",
        dimension_type=DimensionType.TYPE_B
    )
    print(f"Tolerancja: ±{tolerance.tolerance_band_mm/2:.3f}mm")
"""

__version__ = "1.7.0"
__author__ = "Mold Cost Estimator System"

# Importy z modułów
from importlib import import_module as _import

# Cavity Design
_cavity = _import('.01_cavity_design', __name__)
calculate_cavity_plate_deflection = _cavity.calculate_cavity_plate_deflection
calculate_minimum_plate_thickness = _cavity.calculate_minimum_plate_thickness
calculate_cavity_wall_thickness = _cavity.calculate_cavity_wall_thickness
calculate_number_of_cavities = _cavity.calculate_number_of_cavities
calculate_rectangular_cavity_strength = _cavity.calculate_rectangular_cavity_strength
calculate_cavity_working_dimension = _cavity.calculate_cavity_working_dimension
MoldSteelGrade = _cavity.MoldSteelGrade

# Clamping Force
_clamp = _import('.02_clamping_force', __name__)
calculate_clamping_force = _clamp.calculate_clamping_force
calculate_clamping_force_from_cavity_pressure = _clamp.calculate_clamping_force_from_cavity_pressure
select_machine_for_mold = _clamp.select_machine_for_mold
estimate_clamping_force_by_weight = _clamp.estimate_clamping_force_by_weight
get_machine_specification = _clamp.get_machine_specification
calculate_clamping_unit_forces = _clamp.calculate_clamping_unit_forces
PlasticMaterial = _clamp.PlasticMaterial
FILLING_PRESSURE_FACTORS = _clamp.FILLING_PRESSURE_FACTORS
MACHINE_SPECIFICATIONS = _clamp.MACHINE_SPECIFICATIONS

# Core & Ejection
_core = _import('.03_core_ejection', __name__)
calculate_core_pin_deflection_concentrated = _core.calculate_core_pin_deflection_concentrated
calculate_core_pin_deflection_distributed = _core.calculate_core_pin_deflection_distributed
calculate_ejection_force = _core.calculate_ejection_force
calculate_ejection_force_practical = _core.calculate_ejection_force_practical
calculate_draft_angle = _core.calculate_draft_angle
calculate_dimension_change_from_draft = _core.calculate_dimension_change_from_draft
calculate_core_working_dimension = _core.calculate_core_working_dimension
CorePinMaterial = _core.CorePinMaterial
FRICTION_COEFFICIENTS = _core.FRICTION_COEFFICIENTS
THERMAL_EXPANSION = _core.THERMAL_EXPANSION

# Cooling System
_cool = _import('.04_cooling_system', __name__)
calculate_cooling_time = _cool.calculate_cooling_time
calculate_cooling_time_cylinder = _cool.calculate_cooling_time_cylinder
estimate_cooling_time_empirical = _cool.estimate_cooling_time_empirical
calculate_reynolds_number = _cool.calculate_reynolds_number
calculate_required_flow_rate = _cool.calculate_required_flow_rate
calculate_nusselt_number = _cool.calculate_nusselt_number
calculate_convective_heat_transfer_coeff = _cool.calculate_convective_heat_transfer_coeff
calculate_heat_to_remove = _cool.calculate_heat_to_remove
calculate_coolant_temperature_rise = _cool.calculate_coolant_temperature_rise
calculate_required_flow_for_delta_T = _cool.calculate_required_flow_for_delta_T
design_cooling_channels = _cool.design_cooling_channels
calculate_cooling_channel_length = _cool.calculate_cooling_channel_length
FlowRegime = _cool.FlowRegime
CoolingTimeResult = _cool.CoolingTimeResult
ReynoldsResult = _cool.ReynoldsResult
HeatTransferResult = _cool.HeatTransferResult
CoolingChannelResult = _cool.CoolingChannelResult
PLASTIC_THERMAL_PROPERTIES = _cool.PLASTIC_THERMAL_PROPERTIES
WATER_PROPERTIES = _cool.WATER_PROPERTIES
STEEL_THERMAL_CONDUCTIVITY = _cool.STEEL_THERMAL_CONDUCTIVITY

# Gates & Runners
_gates = _import('.05_gates_runners', __name__)
# Enumy
GateType = _gates.GateType
RunnerShape = _gates.RunnerShape
RunnerLayout = _gates.RunnerLayout
MaterialFlowGroup = _gates.MaterialFlowGroup
SubmarineGateShape = _gates.SubmarineGateShape
# Dataclasses
GateDesignResult = _gates.GateDesignResult
RunnerDesignResult = _gates.RunnerDesignResult
FeedSystemResult = _gates.FeedSystemResult
ShearRateResult = _gates.ShearRateResult
LTRatioResult = _gates.LTRatioResult
# Gates functions
calculate_edge_gate_dimensions = _gates.calculate_edge_gate_dimensions
calculate_pin_point_gate_dimensions = _gates.calculate_pin_point_gate_dimensions
calculate_submarine_gate_dimensions = _gates.calculate_submarine_gate_dimensions
calculate_fan_gate_dimensions = _gates.calculate_fan_gate_dimensions
calculate_valve_gate_dimensions = _gates.calculate_valve_gate_dimensions
calculate_direct_sprue_gate_dimensions = _gates.calculate_direct_sprue_gate_dimensions
convert_edge_gate_to_submarine = _gates.convert_edge_gate_to_submarine
# Runners functions
calculate_runner_diameter = _gates.calculate_runner_diameter
calculate_branch_runner_diameter = _gates.calculate_branch_runner_diameter
calculate_graduated_runner_system = _gates.calculate_graduated_runner_system
calculate_hydraulic_diameter = _gates.calculate_hydraulic_diameter
calculate_runner_volume = _gates.calculate_runner_volume
# Shear rate functions
calculate_shear_rate_circular = _gates.calculate_shear_rate_circular
calculate_shear_rate_rectangular = _gates.calculate_shear_rate_rectangular
check_shear_rate_limit = _gates.check_shear_rate_limit
calculate_volumetric_flow_rate = _gates.calculate_volumetric_flow_rate
# L/T ratio functions
calculate_lt_ratio = _gates.calculate_lt_ratio
estimate_number_of_gates = _gates.estimate_number_of_gates
# Pressure drop functions
calculate_pressure_drop_runner = _gates.calculate_pressure_drop_runner
calculate_pressure_drop_gate = _gates.calculate_pressure_drop_gate
# Design helpers
get_gate_type_recommendation = _gates.get_gate_type_recommendation
validate_gate_design = _gates.validate_gate_design
design_complete_feed_system = _gates.design_complete_feed_system
# Databases
GATE_DEPTH_FACTORS = _gates.GATE_DEPTH_FACTORS
GATE_WIDTH_FACTORS = _gates.GATE_WIDTH_FACTORS
MAX_SHEAR_RATES = _gates.MAX_SHEAR_RATES
LT_RATIOS = _gates.LT_RATIOS
VISCOSITY_CORRECTION_FACTORS = _gates.VISCOSITY_CORRECTION_FACTORS
RUNNER_SHAPE_EFFICIENCY = _gates.RUNNER_SHAPE_EFFICIENCY
GATE_DIMENSION_RANGES = _gates.GATE_DIMENSION_RANGES

# Shrinkage & Warpage (NEW in Batch 5)
_shrink = _import('.06_shrinkage_warpage', __name__)
# Enumy
PolymerType = _shrink.PolymerType
ShrinkagePhase = _shrink.ShrinkagePhase
ShrinkageDirection = _shrink.ShrinkageDirection
WarpageType = _shrink.WarpageType
SinkMarkRisk = _shrink.SinkMarkRisk
# Dataclasses
ShrinkageResult = _shrink.ShrinkageResult
CavityDimensionResult = _shrink.CavityDimensionResult
VolumetricShrinkageResult = _shrink.VolumetricShrinkageResult
SinkMarkResult = _shrink.SinkMarkResult
WarpageAnalysisResult = _shrink.WarpageAnalysisResult
ProcessShrinkageEffect = _shrink.ProcessShrinkageEffect
PVTAnalysisResult = _shrink.PVTAnalysisResult
# Core Functions - Shrinkage
get_material_shrinkage = _shrink.get_material_shrinkage
calculate_shrinkage_rate = _shrink.calculate_shrinkage_rate
calculate_cavity_dimension = _shrink.calculate_cavity_dimension
calculate_volumetric_from_linear_shrinkage = _shrink.calculate_volumetric_from_linear_shrinkage
# Sink Mark Functions
analyze_sink_mark_risk = _shrink.analyze_sink_mark_risk
calculate_boss_sink_risk = _shrink.calculate_boss_sink_risk
# Warpage Functions
analyze_warpage_risk = _shrink.analyze_warpage_risk
# Process Effects
get_process_shrinkage_effects = _shrink.get_process_shrinkage_effects
estimate_shrinkage_with_process = _shrink.estimate_shrinkage_with_process
# PVT Analysis
estimate_pvt_shrinkage = _shrink.estimate_pvt_shrinkage
# Utility Functions
get_all_shrinkage_materials = _shrink.get_all_materials
get_materials_by_shrinkage_range = _shrink.get_materials_by_shrinkage_range
get_isotropic_materials = _shrink.get_isotropic_materials
compare_materials_shrinkage = _shrink.compare_materials_shrinkage
# Database
MATERIAL_SHRINKAGE_DATA = _shrink.MATERIAL_SHRINKAGE_DATA

# Core Pulling Mechanisms (NEW in Batch 6)
_cpull = _import('.07_core_pulling_mechanisms', __name__)
# Enumy
CorePullType = _cpull.CorePullType
SliderPosition = _cpull.SliderPosition
UnderCutType = _cpull.UnderCutType
CylinderMountStyle = _cpull.CylinderMountStyle
# Dataclasses
CorePullStrokeResult = _cpull.CorePullStrokeResult
AnglePinResult = _cpull.AnglePinResult
LifterResult = _cpull.LifterResult
CorePullForceResult = _cpull.CorePullForceResult
HydraulicCylinderResult = _cpull.HydraulicCylinderResult
UnscrewingResult = _cpull.UnscrewingResult
SliderDesignResult = _cpull.SliderDesignResult
# Core pulling functions
calculate_core_pull_stroke = _cpull.calculate_core_pull_stroke
calculate_angle_pin = _cpull.calculate_angle_pin
calculate_angle_pin_from_stroke = _cpull.calculate_angle_pin_from_stroke
calculate_lifter = _cpull.calculate_lifter
calculate_core_pull_force = _cpull.calculate_core_pull_force
estimate_core_pull_force_simple = _cpull.estimate_core_pull_force_simple
calculate_hydraulic_cylinder = _cpull.calculate_hydraulic_cylinder
calculate_injection_force_on_core = _cpull.calculate_injection_force_on_core
calculate_unscrewing_mechanism = _cpull.calculate_unscrewing_mechanism
calculate_slider_design = _cpull.calculate_slider_design
recommend_core_pull_type = _cpull.recommend_core_pull_type
get_core_pull_mechanisms_comparison = _cpull.get_core_pull_mechanisms_comparison
# Constants
ANGLE_PIN_ANGLES = _cpull.ANGLE_PIN_ANGLES
LIFTER_ANGLES = _cpull.LIFTER_ANGLES
FRICTION_COEFFICIENTS_CORE = _cpull.FRICTION_COEFFICIENTS_CORE
HYDRAULIC_PRESSURES = _cpull.HYDRAULIC_PRESSURES

# Cycle Time & Machine Parameters (NEW in Batch 7)
_cycle = _import('.08_cycle_time_machine', __name__)
# Enumy
MachineType = _cycle.MachineType
ClampType = _cycle.ClampType
RunnerType = _cycle.RunnerType
EjectionMethod = _cycle.EjectionMethod
MaterialCategory = _cycle.MaterialCategory
# Dataclasses
CycleTimeResult = _cycle.CycleTimeResult
CoolingTimeResult = _cycle.CoolingTimeResult
InjectionTimeResult = _cycle.InjectionTimeResult
ShotSizeResult = _cycle.ShotSizeResult
MachineSelectionResult = _cycle.MachineSelectionResult
PlasticizingResult = _cycle.PlasticizingResult
ResidenceTimeResult = _cycle.ResidenceTimeResult
# Cooling time
calculate_cooling_time_cycle = _cycle.calculate_cooling_time
estimate_cooling_time_quick = _cycle.estimate_cooling_time_quick
# Injection time
calculate_injection_time = _cycle.calculate_injection_time
# Cycle time
calculate_cycle_time = _cycle.calculate_cycle_time
estimate_cycle_time_quick = _cycle.estimate_cycle_time_quick
# Shot size
calculate_shot_size = _cycle.calculate_shot_size
convert_shot_capacity_for_material = _cycle.convert_shot_capacity_for_material
# Machine selection
select_injection_machine = _cycle.select_injection_machine
get_machine_specifications = _cycle.get_machine_specifications
# Plasticizing
calculate_plasticizing_time = _cycle.calculate_plasticizing_time
# Residence time
calculate_residence_time = _cycle.calculate_residence_time
# Production output
calculate_production_output = _cycle.calculate_production_output
# Constants
THERMAL_DIFFUSIVITY = _cycle.THERMAL_DIFFUSIVITY
MATERIAL_TEMPERATURES = _cycle.MATERIAL_TEMPERATURES
MELT_DENSITY = _cycle.MELT_DENSITY
SOLID_DENSITY = _cycle.SOLID_DENSITY
MACHINE_DRY_CYCLE = _cycle.MACHINE_DRY_CYCLE
INJECTION_SPEED_BY_TONNAGE = _cycle.INJECTION_SPEED_BY_TONNAGE
PLASTICIZING_CAPACITY = _cycle.PLASTICIZING_CAPACITY

# Machine Database (NEW - 110+ models from 6 manufacturers)
Manufacturer = _cycle.Manufacturer
DriveType = _cycle.DriveType
ClampingType = _cycle.ClampingType
ApplicationSegment = _cycle.ApplicationSegment
EnergyClass = _cycle.EnergyClass
# Dataclasses
InjectionUnit = _cycle.InjectionUnit
ClampingUnit = _cycle.ClampingUnit
MachinePerformance = _cycle.MachinePerformance
MachineModel = _cycle.MachineModel
MachineSearchResult = _cycle.MachineSearchResult
# Database and functions
MACHINE_DATABASE = _cycle.MACHINE_DATABASE
build_machine_database = _cycle.build_machine_database
search_machines = _cycle.search_machines
find_best_machine = _cycle.find_best_machine
get_manufacturer_summary = _cycle.get_manufacturer_summary
compare_technologies = _cycle.compare_technologies

# Ejection Advanced & Tolerances (NEW in Batch 8)
_eject = _import('.09_ejection_tolerances', __name__)
# Enumy
EjectionSystemType = _eject.EjectionSystemType
EjectorPinStandard = _eject.EjectorPinStandard
EjectorPinMaterial = _eject.EjectorPinMaterial
ToleranceStandard = _eject.ToleranceStandard
ToleranceSeries = _eject.ToleranceSeries
ToleranceGroup = _eject.ToleranceGroup
DimensionType = _eject.DimensionType
GDTSymbol = _eject.GDTSymbol
# Dataclasses
EjectorPinSpec = _eject.EjectorPinSpec
EjectionForceResult = _eject.EjectionForceResult
LifterDesignResult = _eject.LifterDesignResult
ToleranceResult = _eject.ToleranceResult
StripperPlateDesign = _eject.StripperPlateDesign
# Ejection force functions
calculate_ejection_force_kazmer = _eject.calculate_ejection_force_kazmer
calculate_ejection_force_walsh = _eject.calculate_ejection_force_walsh
calculate_ejection_force_rule_of_thumb = _eject.calculate_ejection_force_rule_of_thumb
# Lifter design functions
calculate_lifter_angle = _eject.calculate_lifter_angle
calculate_lifter_travel_per_degree = _eject.calculate_lifter_travel_per_degree
# Stripper plate design
design_stripper_plate = _eject.design_stripper_plate
# Tolerance functions
calculate_tolerance = _eject.calculate_tolerance
calculate_tolerance_percentage = _eject.calculate_tolerance_percentage
get_recommended_tolerances = _eject.get_recommended_tolerances
estimate_mold_cavity_dimension = _eject.estimate_mold_cavity_dimension
# Ejector pin functions
select_ejector_pin = _eject.select_ejector_pin
get_standard_pin_sizes = _eject.get_standard_pin_sizes
# GD&T functions
get_gdt_recommendations = _eject.get_gdt_recommendations
# Complete system design
design_ejection_system = _eject.design_ejection_system
# Utility functions
print_tolerance_table = _eject.print_tolerance_table
print_lifter_travel_table = _eject.print_lifter_travel_table
# Databases
FRICTION_COEFFICIENTS_EJECTION = _eject.FRICTION_COEFFICIENTS
MATERIAL_EJECTION_PROPERTIES = _eject.MATERIAL_EJECTION_PROPERTIES
MATERIAL_TOLERANCE_GROUPS = _eject.MATERIAL_TOLERANCE_GROUPS
TOLERANCE_VALUES_TYPE_B = _eject.TOLERANCE_VALUES_TYPE_B
STANDARD_PIN_DIAMETERS_MM = _eject.STANDARD_PIN_DIAMETERS_MM
STANDARD_PIN_LENGTHS_MM = _eject.STANDARD_PIN_LENGTHS_MM
