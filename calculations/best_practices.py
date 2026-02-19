"""
Best Practices for Injection Molding Process Optimization.

Comprehensive framework for technologists and setters covering:
- Cycle time reduction
- Waste minimization
- Surface quality improvement
- Energy optimization
- Process stability
- Setup optimization
- Scientific molding approach
- Quality assurance integration
- Troubleshooting methodology
- Operator training

Source: Industry best practices, Scientific Molding methodology
Version: 1.0 (2026)
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


# =============================================================================
# ENUMS & TYPES
# =============================================================================

class PracticeCategory(str, Enum):
    """Best practice categories."""
    CYCLE_TIME = "cycle_time_reduction"
    WASTE = "waste_minimization"
    SURFACE_QUALITY = "surface_quality"
    ENERGY = "energy_optimization"
    STABILITY = "process_stability"
    SETUP = "setup_optimization"
    SCIENTIFIC = "scientific_molding"
    QA = "quality_assurance"
    TROUBLESHOOTING = "troubleshooting_methodology"
    TRAINING = "operator_training"


class Priority(str, Enum):
    """Practice priority levels."""
    VERY_HIGH = "very_high"
    HIGH = "high"
    MEDIUM_HIGH = "medium_high"
    MEDIUM = "medium"
    LOW = "low"


class ImplementationPhase(str, Enum):
    """Implementation roadmap phases."""
    QUICK_WINS = "phase_1_quick_wins"
    OPTIMIZATION = "phase_2_process_optimization"
    ADVANCED = "phase_3_advanced_systems"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class Practice:
    """Single best practice with methodology and validation."""
    name: str
    description: str
    methodology: List[str]
    typical_savings: str
    validation: str


@dataclass
class BestPracticeCategory:
    """Category of best practices."""
    category: PracticeCategory
    priority: Priority
    impact: str
    practices: List[Practice]
    kpis: List[str] = field(default_factory=list)
    case_study: Optional[Dict[str, str]] = None


@dataclass
class ImplementationPhaseData:
    """Implementation roadmap phase."""
    phase: ImplementationPhase
    duration: str
    actions: List[str]
    expected_roi: str


# =============================================================================
# COOLING TIME FACTORS BY MATERIAL
# =============================================================================

COOLING_TIME_FACTORS: Dict[str, Dict[str, Any]] = {
    # Material -> K factor for cooling time formula: t = K * (wall_thickness_mm)^2
    "PP": {"k_factor": 0.75, "range": [0.7, 0.8], "notes": "Fast cooling, crystalline"},
    "PE": {"k_factor": 0.70, "range": [0.65, 0.75], "notes": "Fast cooling"},
    "HDPE": {"k_factor": 0.72, "range": [0.68, 0.76], "notes": "Similar to PE"},
    "LDPE": {"k_factor": 0.68, "range": [0.65, 0.72], "notes": "Fastest cooling PE"},
    "PS": {"k_factor": 0.95, "range": [0.9, 1.0], "notes": "Amorphous, moderate"},
    "ABS": {"k_factor": 1.0, "range": [0.95, 1.05], "notes": "Standard reference"},
    "PC": {"k_factor": 1.5, "range": [1.4, 1.6], "notes": "Slow cooling, high temp"},
    "PC_ABS": {"k_factor": 1.3, "range": [1.2, 1.4], "notes": "Blend properties"},
    "PA6": {"k_factor": 1.2, "range": [1.1, 1.3], "notes": "Crystalline, needs time"},
    "PA66": {"k_factor": 1.25, "range": [1.15, 1.35], "notes": "Higher temp than PA6"},
    "PA6_GF30": {"k_factor": 1.0, "range": [0.9, 1.1], "notes": "GF reduces time"},
    "PA66_GF30": {"k_factor": 1.05, "range": [0.95, 1.15], "notes": "GF reduces time"},
    "POM": {"k_factor": 1.1, "range": [1.0, 1.2], "notes": "Crystalline"},
    "PBT": {"k_factor": 1.15, "range": [1.05, 1.25], "notes": "Semi-crystalline"},
    "PET": {"k_factor": 1.3, "range": [1.2, 1.4], "notes": "Crystallization dependent"},
    "PMMA": {"k_factor": 1.1, "range": [1.0, 1.2], "notes": "Amorphous, moderate"},
    "SAN": {"k_factor": 0.98, "range": [0.93, 1.03], "notes": "Similar to PS"},
    "TPE": {"k_factor": 0.85, "range": [0.8, 0.9], "notes": "Soft, fast cooling"},
    "TPU": {"k_factor": 0.9, "range": [0.85, 0.95], "notes": "Flexible material"},
    "PEI": {"k_factor": 1.6, "range": [1.5, 1.7], "notes": "High-temp engineering"},
    "PES": {"k_factor": 1.55, "range": [1.45, 1.65], "notes": "High-temp engineering"},
    "ASA": {"k_factor": 1.02, "range": [0.97, 1.07], "notes": "UV stable ABS-like"},
}


def calculate_cooling_time(
    material_id: str,
    wall_thickness_mm: float,
    use_min: bool = False
) -> Dict[str, Any]:
    """
    Calculate cooling time using formula: t = K * (wall_thickness)^2

    Args:
        material_id: Material identifier
        wall_thickness_mm: Wall thickness in mm
        use_min: Use minimum K factor (aggressive optimization)

    Returns:
        Cooling time calculation with range
    """
    mat = material_id.upper().replace("-", "_")

    if mat not in COOLING_TIME_FACTORS:
        # Default to ABS
        mat = "ABS"

    data = COOLING_TIME_FACTORS[mat]
    k_min, k_max = data["range"]
    k_typical = data["k_factor"]

    k = k_min if use_min else k_typical

    t_min = k_min * (wall_thickness_mm ** 2)
    t_typical = k_typical * (wall_thickness_mm ** 2)
    t_max = k_max * (wall_thickness_mm ** 2)

    return {
        "material": mat,
        "wall_thickness_mm": wall_thickness_mm,
        "k_factor_used": k,
        "cooling_time_s": round(k * (wall_thickness_mm ** 2), 1),
        "range_s": {
            "min": round(t_min, 1),
            "typical": round(t_typical, 1),
            "max": round(t_max, 1)
        },
        "notes": data["notes"],
        "formula": f"t = {k} × {wall_thickness_mm}² = {round(k * wall_thickness_mm**2, 1)}s"
    }


# =============================================================================
# BEST PRACTICES DATABASE
# =============================================================================

BEST_PRACTICES: Dict[str, BestPracticeCategory] = {
    # -------------------------------------------------------------------------
    # 1. CYCLE TIME REDUCTION
    # -------------------------------------------------------------------------
    PracticeCategory.CYCLE_TIME.value: BestPracticeCategory(
        category=PracticeCategory.CYCLE_TIME,
        priority=Priority.HIGH,
        impact="Direct impact on production costs and throughput",
        practices=[
            Practice(
                name="Optimize cooling time",
                description="Cooling time is typically 50-70% of total cycle",
                methodology=[
                    "Use formula: t_cooling = K × (wall_thickness)²",
                    "For PP: K=0.7-0.8, for ABS: K=1.0, for PA6: K=1.2, for PC: K=1.5",
                    "Test gradually: reduce by 1-2s, check dimensions and stability",
                    "Goal: Part must be rigid enough for ejection without deformation"
                ],
                typical_savings="20-40% of cycle time",
                validation="Check dimensions after 10 cycles, monitor warpage"
            ),
            Practice(
                name="Optimize injection parameters",
                description="Fast filling while maintaining quality",
                methodology=[
                    "Use multi-stage injection: slow (anti-jetting) → fast (fill) → slow (pack)",
                    "Increase injection speed by 10-20% and test quality",
                    "Lower mold temperature to acceptable minimum",
                    "Use higher injection pressure for faster filling"
                ],
                typical_savings="5-15% of cycle time",
                validation="No surface defects, complete fill"
            ),
            Practice(
                name="Minimize auxiliary times",
                description="Machine movements and peripheral times",
                methodology=[
                    "Increase clamp open/close speeds (to safe level)",
                    "Shorten delay after mold open",
                    "Optimize stop positions",
                    "Use quick-mold-change systems if available"
                ],
                typical_savings="2-5% of cycle time",
                validation="Operator safety, no collisions"
            ),
            Practice(
                name="Parallel plasticizing",
                description="Plasticize during part cooling",
                methodology=[
                    "Ensure plasticizing time < cooling time",
                    "If plasticizing longer: increase screw speed or shot size %",
                    "Monitor back pressure for uniform melt quality"
                ],
                typical_savings="Eliminates dead time",
                validation="Consistent cushion, melt quality OK"
            )
        ],
        case_study={
            "before": "Cycle time 45s (PP, 2mm wall, 150g part)",
            "optimization": "Cooling 30s→22s, injection speed +20%, mold temp 50°C→40°C",
            "after": "Cycle time 35s (-22%)",
            "annual_savings": "20% more parts = significant savings"
        }
    ),

    # -------------------------------------------------------------------------
    # 2. WASTE MINIMIZATION
    # -------------------------------------------------------------------------
    PracticeCategory.WASTE.value: BestPracticeCategory(
        category=PracticeCategory.WASTE,
        priority=Priority.HIGH,
        impact="Material cost reduction and waste disposal savings",
        practices=[
            Practice(
                name="Shot size optimization",
                description="Minimum cushion with maximum quality",
                methodology=[
                    "Cushion should be 2-5mm (not more!)",
                    "Too large cushion = material degradation in barrel",
                    "Too small cushion = risk of short shots",
                    "Test: Gradually reduce shot size until sink marks appear, then +2mm"
                ],
                typical_savings="1-3% material",
                validation="Consistent part weight ±0.5%"
            ),
            Practice(
                name="Cold runner waste reduction",
                description="Minimize sprues and runners",
                methodology=[
                    "Consider hot runner system (long-term investment)",
                    "Optimize runner size: minimum for proper flow",
                    "Regrind runners: max 20-30% depending on material",
                    "Monitor regrind quality (impact test, melt flow)"
                ],
                typical_savings="5-15% material (for cold runner)",
                validation="Regrind doesn't reduce mechanical properties"
            ),
            Practice(
                name="Scrap rate control",
                description="Minimize defects and rejects",
                methodology=[
                    "Target: <1% scrap rate in stable production",
                    "Root cause analysis for each defect",
                    "Process validation after each setup change",
                    "Statistical process control (SPC) for key dimensions"
                ],
                typical_savings="Depends on baseline scrap rate",
                validation="Document each reject, look for patterns"
            ),
            Practice(
                name="Proper purging procedures",
                description="Minimize waste during changeover",
                methodology=[
                    "Use commercial purge compounds for difficult changes",
                    "Transition: light→dark easier than reverse",
                    "High temp purge (max safe temp) for better cleaning",
                    "Collect purge material for potential recycling"
                ],
                typical_savings="20-40% shorter changeover",
                validation="No color streaks in first parts"
            )
        ],
        kpis=[
            "Scrap rate % (target: <1%)",
            "Runner weight / part weight ratio",
            "Material cost per part",
            "Regrind usage % (target: <25%)"
        ]
    ),

    # -------------------------------------------------------------------------
    # 3. SURFACE QUALITY
    # -------------------------------------------------------------------------
    PracticeCategory.SURFACE_QUALITY.value: BestPracticeCategory(
        category=PracticeCategory.SURFACE_QUALITY,
        priority=Priority.MEDIUM_HIGH,
        impact="Product aesthetic value, customer satisfaction",
        practices=[
            Practice(
                name="Mold temperature optimization",
                description="Higher mold temp = better gloss and surface replica",
                methodology=[
                    "For high-gloss: mold temperature at upper material range",
                    "ABS/PS: 70-80°C for high gloss",
                    "PC: 90-110°C for optical quality",
                    "Trade-off: higher temp = longer cycle"
                ],
                typical_savings="Significant gloss and replica improvement",
                validation="Gloss meter measurements, visual inspection"
            ),
            Practice(
                name="Weld line control",
                description="Minimize weld line visibility",
                methodology=[
                    "Raise temperatures (melt +20°C, mold +10°C)",
                    "Increase injection speed (+30-50%)",
                    "Add vents at weld line locations",
                    "Design: relocate gates if possible"
                ],
                typical_savings="50-70% visibility reduction",
                validation="Visual assessment, strength testing if critical"
            ),
            Practice(
                name="Surface defect elimination",
                description="Flow marks, sink marks, jetting",
                methodology=[
                    "Flow marks: Raise mold temp, lower injection speed",
                    "Sink marks: Increase packing, extend hold time",
                    "Jetting: Multi-stage injection profile",
                    "Burn marks: Improve venting, lower temp"
                ],
                typical_savings="Class A surface quality achievable",
                validation="Customer approval, cosmetic standards"
            ),
            Practice(
                name="Mold maintenance",
                description="Regular cleaning and maintenance",
                methodology=[
                    "Clean every 5000-10000 shots (material dependent)",
                    "Lubricate sliding surfaces every maintenance cycle",
                    "Check vents (often clog)",
                    "Polish for high-gloss applications"
                ],
                typical_savings="50%+ mold life extension",
                validation="Consistent part quality over time"
            )
        ]
    ),

    # -------------------------------------------------------------------------
    # 4. ENERGY OPTIMIZATION
    # -------------------------------------------------------------------------
    PracticeCategory.ENERGY.value: BestPracticeCategory(
        category=PracticeCategory.ENERGY,
        priority=Priority.MEDIUM,
        impact="Operating cost reduction, sustainability",
        practices=[
            Practice(
                name="Lower process temperatures",
                description="Minimum temperatures for acceptable quality",
                methodology=[
                    "Test gradual barrel temp reduction by 5-10°C",
                    "Monitor fill pattern and part quality",
                    "Lower temp = less barrel heater energy",
                    "Trade-off: may require higher speed or pressure"
                ],
                typical_savings="5-10% heating energy",
                validation="Part quality without degradation"
            ),
            Practice(
                name="Mold cooling optimization",
                description="Efficient heat removal",
                methodology=[
                    "Use cooling water 10-15°C below desired mold temp",
                    "Check flow rate (turbulent flow for better heat transfer)",
                    "Insulate hot half for hot runner systems",
                    "Proper machine insulation = less heat loss"
                ],
                typical_savings="10-15% cooling energy",
                validation="Stable mold temperature ±2°C"
            ),
            Practice(
                name="Electric vs hydraulic machines",
                description="Long-term equipment decisions",
                methodology=[
                    "Electric: 30-50% less energy than hydraulic",
                    "Better for clean room environments",
                    "Higher parameter repeatability",
                    "ROI typically 2-4 years"
                ],
                typical_savings="30-50% total energy",
                validation="kWh tracking per part"
            ),
            Practice(
                name="Shutdown protocols",
                description="Energy-efficient shutdown procedures",
                methodology=[
                    "Auto-shutdown after 15-30 min idle",
                    "Lower barrel temp by 30-50°C during breaks",
                    "Turn off hydraulics when not used",
                    "Night mode for longer shutdowns"
                ],
                typical_savings="Variable, significant for shift gaps",
                validation="Energy monitoring systems"
            )
        ],
        kpis=[
            "kWh per part produced",
            "kWh per kg material processed",
            "Peak demand charges",
            "Carbon footprint per part"
        ]
    ),

    # -------------------------------------------------------------------------
    # 5. PROCESS STABILITY
    # -------------------------------------------------------------------------
    PracticeCategory.STABILITY.value: BestPracticeCategory(
        category=PracticeCategory.STABILITY,
        priority=Priority.VERY_HIGH,
        impact="Consistent quality, reduced monitoring, lower scrap",
        practices=[
            Practice(
                name="Process validation",
                description="Documented, repeatable process",
                methodology=[
                    "30-shot validation run after each setup",
                    "Measure key dimensions every 10 shots",
                    "Record all machine parameters (screenshot or export)",
                    "SPC control charts for long-term monitoring",
                    "Cpk ≥ 1.33 for critical dimensions"
                ],
                typical_savings="50-70% scrap reduction",
                validation="Statistical process capability study"
            ),
            Practice(
                name="Temperature control",
                description="Stable temperatures = stable process",
                methodology=[
                    "Mold temperature variation < ±2°C",
                    "Barrel zones < ±3°C",
                    "Monitor coolant temperature (often forgotten!)",
                    "Check thermocouples every 6 months",
                    "Ambient temp control in production hall if possible"
                ],
                typical_savings="Part weight variation ±0.3% or less",
                validation="Temperature logging systems"
            ),
            Practice(
                name="Material consistency",
                description="Uniform material = uniform parts",
                methodology=[
                    "Use same lot number for validation and production",
                    "Melt flow index (MFI) testing for incoming material",
                    "Proper drying for hygroscopic materials (PA, PC, ABS, PET)",
                    "Regrind max 20-25%, well mixed with virgin",
                    "First-in-first-out (FIFO) material rotation"
                ],
                typical_savings="Significantly better part-to-part consistency",
                validation="Material certificates, MFI testing"
            ),
            Practice(
                name="Machine maintenance",
                description="Preventive maintenance schedule",
                methodology=[
                    "Screw and barrel wear check every 6-12 months",
                    "Nozzle tip cleaning/replacement when needed",
                    "Check valve inspection every 50,000-100,000 shots",
                    "Hydraulic fluid/oil changes on schedule",
                    "Electrical connections check (loose connections = variability)"
                ],
                typical_savings="Eliminate unexpected downtime",
                validation="Maintenance logs, MTBF tracking"
            )
        ],
        kpis=[
            "Injection pressure (±5%)",
            "Part weight (±0.5%)",
            "Cycle time (±1s)",
            "Cushion (±1mm)",
            "Peak injection pressure (±50 bar)"
        ]
    ),

    # -------------------------------------------------------------------------
    # 6. SETUP OPTIMIZATION
    # -------------------------------------------------------------------------
    PracticeCategory.SETUP.value: BestPracticeCategory(
        category=PracticeCategory.SETUP,
        priority=Priority.MEDIUM_HIGH,
        impact="Faster changeovers, reduced downtime",
        practices=[
            Practice(
                name="Standardized setup procedures",
                description="Documented, repeatable mold changes",
                methodology=[
                    "Checklist for each mold: bolt locations, connections, setpoints",
                    "Photos/videos from previous setups as reference",
                    "Color-coded hose connections",
                    "Quick-connect fittings for water/hydraulics",
                    "Pre-heat mold during changeover if possible"
                ],
                typical_savings="30-50% changeover time",
                validation="Time tracking per setup"
            ),
            Practice(
                name="Parameter storage and recall",
                description="Save optimal parameters for each mold",
                methodology=[
                    "Use machine memory (job files) for parameters",
                    "Backup parameters externally (USB, cloud)",
                    "Notes on special procedures or quirks",
                    "Version control if parameters change"
                ],
                typical_savings="Eliminates trial-and-error at restart",
                validation="First-shot quality improved"
            ),
            Practice(
                name="Pre-job preparation",
                description="Everything ready before previous mold shutdown",
                methodology=[
                    "Material dried and ready",
                    "Tools and auxiliaries prepared",
                    "Next mold pre-heated if possible",
                    "Purge compound ready for color/material change",
                    "Operator briefed on next job requirements"
                ],
                typical_savings="20-30% downtime reduction",
                validation="Total changeover time"
            )
        ]
    ),

    # -------------------------------------------------------------------------
    # 7. SCIENTIFIC MOLDING
    # -------------------------------------------------------------------------
    PracticeCategory.SCIENTIFIC.value: BestPracticeCategory(
        category=PracticeCategory.SCIENTIFIC,
        priority=Priority.MEDIUM,
        impact="Robust process development, reduced variability",
        practices=[
            Practice(
                name="Cavity pressure monitoring",
                description="Direct measurement = direct knowledge",
                methodology=[
                    "Cavity pressure sensors for critical parts",
                    "Monitor pack pressure vs time",
                    "Control based on cavity pressure (not just position/time)",
                    "Compensate for material lot variations automatically"
                ],
                typical_savings="Cpk improvement from 1.0 → 1.67+",
                validation="In-cavity sensors, data logging"
            ),
            Practice(
                name="Design of Experiments (DOE)",
                description="Systematic parameter optimization",
                methodology=[
                    "Identify 3-5 key parameters (temp, speed, pressure, etc.)",
                    "Fractional factorial design for efficiency",
                    "Measure response variables (dimensions, weight, properties)",
                    "Analyze parameter interactions",
                    "Find optimal window for robust process"
                ],
                typical_savings="Optimal parameters in 10-15 runs instead of 100+",
                validation="Statistical software (Minitab, JMP)"
            ),
            Practice(
                name="Viscosity curve analysis",
                description="Understand material behavior",
                methodology=[
                    "Injection pressure vs flow rate study",
                    "Determine freeze-off time (gate seal)",
                    "Optimize fill-to-pack switchover point",
                    "Material lot-to-lot comparison"
                ],
                typical_savings="Robust process across material lots",
                validation="Rheology testing, process studies"
            )
        ],
        kpis=[
            "Moldflow simulation for flow analysis",
            "In-mold sensors (pressure, temp)",
            "Real-time process monitoring systems",
            "Closed-loop control based on cavity pressure"
        ]
    ),

    # -------------------------------------------------------------------------
    # 8. QUALITY ASSURANCE INTEGRATION
    # -------------------------------------------------------------------------
    PracticeCategory.QA.value: BestPracticeCategory(
        category=PracticeCategory.QA,
        priority=Priority.HIGH,
        impact="Early defect detection, reduced scrap",
        practices=[
            Practice(
                name="In-process inspection",
                description="Catch defects early, don't make bad parts",
                methodology=[
                    "First article inspection after each setup (10 parts minimum)",
                    "Visual inspection every 30 min during production",
                    "Dimensional checks every hour (gauges, CMM)",
                    "Weight checks every 2 hours (±2% tolerance)",
                    "End-of-shift full inspection (10 parts)"
                ],
                typical_savings="Scrap detection before large batch made",
                validation="Inspection records, control charts"
            ),
            Practice(
                name="Automated quality gates",
                description="Machine monitors and rejects automatically",
                methodology=[
                    "Part weight monitoring (in-mold scale or post-eject)",
                    "Vision systems for surface defects",
                    "Ejection monitoring (force/position for stuck parts)",
                    "Auto-reject for out-of-spec parts"
                ],
                typical_savings="100% inspection for some features",
                validation="Automated systems, data logging"
            ),
            Practice(
                name="Traceability",
                description="Track material, parameters, inspector for each part",
                methodology=[
                    "Part marking (date code, cavity number, shift)",
                    "Material lot number tracking",
                    "Parameter logging (machine data export)",
                    "Inspector initials on inspection sheets",
                    "Database linking part serial → all data"
                ],
                typical_savings="Recall capability, root cause analysis",
                validation="MES/ERP system integration"
            )
        ],
        kpis=[
            "First pass yield (FPY) - target >98%",
            "Defects per million opportunities (DPMO)",
            "Process capability (Cpk ≥ 1.33)",
            "Customer returns/complaints"
        ]
    ),

    # -------------------------------------------------------------------------
    # 9. TROUBLESHOOTING METHODOLOGY
    # -------------------------------------------------------------------------
    PracticeCategory.TROUBLESHOOTING.value: BestPracticeCategory(
        category=PracticeCategory.TROUBLESHOOTING,
        priority=Priority.HIGH,
        impact="Faster problem resolution, less downtime",
        practices=[
            Practice(
                name="Systematic approach",
                description="Don't guess - test systematically",
                methodology=[
                    "1. Define problem clearly (what, where, when, how often)",
                    "2. Gather data (measurements, photos, parameters)",
                    "3. List possible causes (brainstorm all)",
                    "4. Test hypotheses ONE AT A TIME",
                    "5. Change ONE parameter per test",
                    "6. Document results of each change",
                    "7. Confirm solution stability (30+ parts)"
                ],
                typical_savings="Problem solved in 30-60 min instead of hours",
                validation="Problem-solving log book"
            ),
            Practice(
                name="Change hierarchy",
                description="Easier changes first",
                methodology=[
                    "Tier 1 (seconds): Cleaning, material check, visual inspection",
                    "Tier 2 (minutes): Process parameters (temp, pressure, speed)",
                    "Tier 3 (hours): Mold adjustments, material change, purging",
                    "Tier 4 (days): Mold repair/modification, equipment replacement"
                ],
                typical_savings="80% of problems solved in Tier 1-2",
                validation="Downtime tracking by category"
            ),
            Practice(
                name="Root cause analysis",
                description="Fix problem permanently, not just symptom",
                methodology=[
                    "Use '5 Whys' technique",
                    "Fishbone diagram for complex issues",
                    "Distinguish between root cause and contributing factors",
                    "Implement permanent corrective action",
                    "Verify solution long-term"
                ],
                typical_savings="Problem doesn't return",
                validation="CAPA (Corrective Action Preventive Action) system"
            )
        ],
        kpis=[
            "❌ Don't change multiple parameters at once",
            "❌ Don't skip documenting changes",
            "❌ Don't assume without verification",
            "❌ Don't fix symptom instead of root cause",
            "❌ Don't skip solution stability verification"
        ]
    ),

    # -------------------------------------------------------------------------
    # 10. OPERATOR TRAINING
    # -------------------------------------------------------------------------
    PracticeCategory.TRAINING.value: BestPracticeCategory(
        category=PracticeCategory.TRAINING,
        priority=Priority.MEDIUM_HIGH,
        impact="Consistent quality across shifts, knowledge retention",
        practices=[
            Practice(
                name="Standard work instructions",
                description="Visual, clear, step-by-step guides",
                methodology=[
                    "One-page setup sheet for each mold",
                    "Photos of key steps",
                    "Critical parameters clearly highlighted",
                    "Common problems and solutions listed",
                    "Quality requirements and inspection points"
                ],
                typical_savings="New operator productive in days instead of weeks",
                validation="Trainer sign-off, competency assessment"
            ),
            Practice(
                name="Cross-training program",
                description="Multiple operators can run each mold",
                methodology=[
                    "Skill matrix for team (who knows which molds)",
                    "Buddy system for training new operators",
                    "Hands-on practice with supervision",
                    "Written test + practical exam before certification",
                    "Re-certification every year"
                ],
                typical_savings="Scheduling flexibility, reduced dependence on single operator",
                validation="Training records, certifications"
            ),
            Practice(
                name="Knowledge capture",
                description="Tribal knowledge → documented knowledge",
                methodology=[
                    "Document workarounds and tricks from experienced operators",
                    "Video recording setup procedures",
                    "Lessons learned database",
                    "Regular knowledge sharing meetings",
                    "Exit interviews when operators leave"
                ],
                typical_savings="Knowledge preserved even with turnover",
                validation="Documentation library, intranet access"
            )
        ]
    ),
}


# =============================================================================
# IMPLEMENTATION ROADMAP
# =============================================================================

IMPLEMENTATION_ROADMAP: Dict[str, ImplementationPhaseData] = {
    ImplementationPhase.QUICK_WINS.value: ImplementationPhaseData(
        phase=ImplementationPhase.QUICK_WINS,
        duration="1-2 weeks",
        actions=[
            "Setup SPC charts for key dimensions",
            "Optimize cooling time for 2-3 high-volume parts",
            "Document current parameters for all molds",
            "Implement first article inspection procedure"
        ],
        expected_roi="5-10% quality/efficiency improvement"
    ),
    ImplementationPhase.OPTIMIZATION.value: ImplementationPhaseData(
        phase=ImplementationPhase.OPTIMIZATION,
        duration="1-2 months",
        actions=[
            "Scientific molding study for top 5 parts",
            "DOE for problematic parts",
            "Energy usage baseline and reduction plan",
            "Standardize setup procedures"
        ],
        expected_roi="15-25% improvement"
    ),
    ImplementationPhase.ADVANCED.value: ImplementationPhaseData(
        phase=ImplementationPhase.ADVANCED,
        duration="3-6 months",
        actions=[
            "In-mold sensors for critical parts",
            "Vision inspection systems",
            "MES/data logging integration",
            "Predictive maintenance program"
        ],
        expected_roi="30-50% long-term improvement"
    ),
}


# =============================================================================
# SUCCESS METRICS
# =============================================================================

SUCCESS_METRICS: Dict[str, Dict[str, str]] = {
    "operational": {
        "scrap_rate": "Target: <1%",
        "first_pass_yield": "Target: >98%",
        "cpk": "Target: ≥1.33 for critical dimensions",
        "oee": "Target: >85% (Overall Equipment Effectiveness)"
    },
    "financial": {
        "cost_per_part": "Track trend reduction",
        "energy_per_part": "Track kWh/part",
        "material_utilization": "Target: >95%",
        "labor_productivity": "Parts per labor hour"
    },
    "quality": {
        "customer_complaints": "Target: <10 PPM",
        "internal_defects": "Trend reduction",
        "process_capability": "Cpk trending",
        "warranty_returns": "Track and analyze"
    }
}


# =============================================================================
# API FUNCTIONS
# =============================================================================

def get_all_categories() -> List[Dict[str, Any]]:
    """Get list of all best practice categories."""
    return [
        {
            "id": cat.value,
            "name": cat.name.replace("_", " ").title(),
            "priority": BEST_PRACTICES[cat.value].priority.value,
            "impact": BEST_PRACTICES[cat.value].impact,
            "practice_count": len(BEST_PRACTICES[cat.value].practices)
        }
        for cat in PracticeCategory
    ]


def get_category_practices(category: str) -> Dict[str, Any]:
    """
    Get all practices for a specific category.

    Args:
        category: Category ID (e.g., 'cycle_time_reduction')

    Returns:
        Category with all practices and metadata
    """
    key = category.lower().replace("-", "_")

    if key not in BEST_PRACTICES:
        return {"error": f"Category '{category}' not found"}

    cat_data = BEST_PRACTICES[key]

    return {
        "category": cat_data.category.value,
        "priority": cat_data.priority.value,
        "impact": cat_data.impact,
        "practices": [
            {
                "name": p.name,
                "description": p.description,
                "methodology": p.methodology,
                "typical_savings": p.typical_savings,
                "validation": p.validation
            }
            for p in cat_data.practices
        ],
        "kpis": cat_data.kpis,
        "case_study": cat_data.case_study
    }


def get_implementation_roadmap() -> Dict[str, Any]:
    """Get implementation roadmap with all phases."""
    return {
        "phases": [
            {
                "phase": phase_data.phase.value,
                "duration": phase_data.duration,
                "actions": phase_data.actions,
                "expected_roi": phase_data.expected_roi
            }
            for phase_data in IMPLEMENTATION_ROADMAP.values()
        ],
        "success_metrics": SUCCESS_METRICS
    }


def get_practices_by_priority(priority: str) -> List[Dict[str, Any]]:
    """
    Get all practices filtered by priority.

    Args:
        priority: Priority level (very_high, high, medium_high, medium, low)

    Returns:
        List of categories matching priority
    """
    priority_lower = priority.lower().replace("-", "_")

    results = []
    for key, cat_data in BEST_PRACTICES.items():
        if cat_data.priority.value == priority_lower:
            results.append({
                "category": cat_data.category.value,
                "priority": cat_data.priority.value,
                "impact": cat_data.impact,
                "practices": [p.name for p in cat_data.practices]
            })

    return results


def search_practices(query: str) -> List[Dict[str, Any]]:
    """
    Search practices by keyword.

    Args:
        query: Search term

    Returns:
        List of matching practices with category context
    """
    query_lower = query.lower()
    results = []

    for key, cat_data in BEST_PRACTICES.items():
        for practice in cat_data.practices:
            # Search in name, description, and methodology
            searchable = (
                practice.name.lower() + " " +
                practice.description.lower() + " " +
                " ".join(practice.methodology).lower()
            )

            if query_lower in searchable:
                results.append({
                    "category": cat_data.category.value,
                    "practice": practice.name,
                    "description": practice.description,
                    "typical_savings": practice.typical_savings,
                    "relevance": "high" if query_lower in practice.name.lower() else "medium"
                })

    # Sort by relevance
    results.sort(key=lambda x: 0 if x["relevance"] == "high" else 1)

    return results


def get_quick_wins() -> Dict[str, Any]:
    """Get quick-win practices that can be implemented immediately."""
    quick_wins = []

    for key, cat_data in BEST_PRACTICES.items():
        for practice in cat_data.practices:
            # Filter for practices with immediate impact
            if any(term in practice.typical_savings.lower()
                   for term in ["20-", "30-", "40-", "50-"]):
                quick_wins.append({
                    "category": cat_data.category.value,
                    "practice": practice.name,
                    "savings": practice.typical_savings,
                    "validation": practice.validation
                })

    return {
        "quick_wins": quick_wins[:10],  # Top 10
        "implementation_phase": IMPLEMENTATION_ROADMAP[ImplementationPhase.QUICK_WINS.value].__dict__
    }


# =============================================================================
# KAIZEN / CONTINUOUS IMPROVEMENT
# =============================================================================

CONTINUOUS_IMPROVEMENT: Dict[str, List[str]] = {
    "kaizen_approach": [
        "Small, incremental improvements every day",
        "Operator involvement in problem-solving",
        "Visual management (boards with metrics)",
        "Celebrate successes and learn from failures",
        "Standard work as baseline for improvement"
    ],
    "measurement_mindset": [
        "Data-driven decisions always",
        "Baseline → change → measure → verify",
        "No assumptions - verify everything",
        "Share results transparently",
        "Learn from both successes AND failures"
    ]
}


def get_continuous_improvement_culture() -> Dict[str, Any]:
    """Get continuous improvement culture guidelines."""
    return {
        "approach": CONTINUOUS_IMPROVEMENT,
        "key_principle": "Small daily improvements compound into significant gains",
        "success_factors": [
            "Management commitment",
            "Operator empowerment",
            "Data visibility",
            "Recognition and rewards",
            "Learning from failures"
        ]
    }
