"""
Viscosity Curve Test Module

Scientific molding procedure for determining optimal injection speed.
Based on 03_profil_wolno_szybko_vs_staly.md methodology.

The Viscosity Curve Test (VCT) measures the relationship between
injection speed and peak pressure to find the optimal operating point.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ViscosityTestStatus(Enum):
    """Status of viscosity test."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    INVALID = "invalid"


@dataclass
class TestPoint:
    """Single measurement point in viscosity test."""
    point_number: int
    velocity_mm_s: float
    velocity_percent: float
    peak_pressure_bar: Optional[float] = None
    fill_time_s: Optional[float] = None
    notes: str = ""


@dataclass
class ViscosityTestSetup:
    """Setup parameters for viscosity curve test."""
    material: str
    screw_diameter_mm: float
    max_velocity_mm_s: float
    shot_volume_cm3: float
    num_points: int = 10
    velocity_start_percent: float = 10.0
    velocity_end_percent: float = 100.0


@dataclass
class ViscosityTestResult:
    """Result of viscosity curve test analysis."""
    test_setup: ViscosityTestSetup
    test_points: list[TestPoint]
    optimal_velocity_mm_s: float
    optimal_velocity_percent: float
    pressure_sensitivity_zone: str
    viscosity_curve_slope: float
    recommendations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ApparentViscosity:
    """Apparent viscosity calculation."""
    velocity_mm_s: float
    pressure_bar: float
    volumetric_flow_cm3_s: float
    apparent_viscosity_pa_s: float


# =============================================================================
# TEST PROCEDURE STEPS
# =============================================================================

VISCOSITY_TEST_PROCEDURE = [
    {
        "step": 1,
        "title": "Przygotowanie maszyny",
        "description": "Ustaw maszynę w tryb tylko wtrysk (bez docisku)",
        "details": [
            "Wyłącz docisk (holding pressure = 0)",
            "Ustaw pozycję V/P na 0 mm (brak przełączenia)",
            "Ustaw czas wtrysku na bezpieczną wartość (np. 10s)",
            "Upewnij się, że forma jest w temperaturze roboczej"
        ],
        "warning": "Forma musi być zimna lub z minimalnym chłodzeniem aby uniknąć przyklejania"
    },
    {
        "step": 2,
        "title": "Ustalenie zakresu prędkości",
        "description": "Określ zakres prędkości do testowania",
        "details": [
            "Minimalna prędkość: 10% maksymalnej",
            "Maksymalna prędkość: 100% maksymalnej",
            "Standardowo: 10 punktów pomiarowych",
            "Rozłóż punkty równomiernie lub logarytmicznie"
        ],
        "warning": None
    },
    {
        "step": 3,
        "title": "Wykonanie pomiarów",
        "description": "Dla każdej prędkości wykonaj wtrysk i zapisz ciśnienie szczytowe",
        "details": [
            "Rozpocznij od najniższej prędkości",
            "Wykonaj 3-5 wtryski dla stabilizacji",
            "Zapisz wartość ciśnienia szczytowego",
            "Opcjonalnie: zapisz czas wypełnienia",
            "Przejdź do następnej prędkości"
        ],
        "warning": "Uważaj na bardzo wysokie ciśnienia przy wysokich prędkościach"
    },
    {
        "step": 4,
        "title": "Analiza wyników",
        "description": "Narysuj krzywą ciśnienie vs prędkość",
        "details": [
            "Oś X: prędkość wtrysku (mm/s lub %)",
            "Oś Y: ciśnienie szczytowe (bar)",
            "Zidentyfikuj punkt przegięcia krzywej",
            "Optymalny punkt: tuż przed gwałtownym wzrostem ciśnienia"
        ],
        "warning": None
    },
    {
        "step": 5,
        "title": "Interpretacja",
        "description": "Określ optymalną prędkość wtrysku",
        "details": [
            "Strefa I (niska): Ciśnienie spada z prędkością - materiał się chłodzi",
            "Strefa II (optymalna): Ciśnienie stabilne - najlepsza jakość",
            "Strefa III (wysoka): Ciśnienie rośnie gwałtownie - limit ścinania",
            "Wybierz prędkość w środku Strefy II"
        ],
        "warning": "Nie pracuj w Strefie III - ryzyko degradacji materiału"
    }
]


# =============================================================================
# CALCULATION FUNCTIONS
# =============================================================================

def generate_test_points(setup: ViscosityTestSetup) -> list[TestPoint]:
    """
    Generate test points for viscosity curve test.

    Creates evenly spaced velocity points between start and end percentages.
    """
    points = []
    step = (setup.velocity_end_percent - setup.velocity_start_percent) / (setup.num_points - 1)

    for i in range(setup.num_points):
        percent = setup.velocity_start_percent + (i * step)
        velocity = setup.max_velocity_mm_s * (percent / 100)

        points.append(TestPoint(
            point_number=i + 1,
            velocity_mm_s=round(velocity, 1),
            velocity_percent=round(percent, 1),
            peak_pressure_bar=None,
            fill_time_s=None,
            notes=""
        ))

    return points


def generate_logarithmic_test_points(setup: ViscosityTestSetup) -> list[TestPoint]:
    """
    Generate logarithmically spaced test points.

    Better resolution at low speeds where viscosity changes are more significant.
    """
    points = []
    log_start = math.log10(setup.velocity_start_percent)
    log_end = math.log10(setup.velocity_end_percent)
    step = (log_end - log_start) / (setup.num_points - 1)

    for i in range(setup.num_points):
        percent = 10 ** (log_start + (i * step))
        velocity = setup.max_velocity_mm_s * (percent / 100)

        points.append(TestPoint(
            point_number=i + 1,
            velocity_mm_s=round(velocity, 1),
            velocity_percent=round(percent, 1),
            peak_pressure_bar=None,
            fill_time_s=None,
            notes=""
        ))

    return points


def calculate_apparent_viscosity(
    screw_diameter_mm: float,
    velocity_mm_s: float,
    pressure_bar: float
) -> ApparentViscosity:
    """
    Calculate apparent viscosity from test data.

    Simplified formula: η_apparent ≈ ΔP / Q

    Note: This is a simplified calculation. True viscosity requires
    full rheological analysis with shear rate and shear stress.
    """
    # Calculate volumetric flow rate
    radius_mm = screw_diameter_mm / 2
    area_mm2 = math.pi * radius_mm ** 2
    flow_mm3_s = area_mm2 * velocity_mm_s
    flow_cm3_s = flow_mm3_s / 1000

    # Simplified apparent viscosity (Pa·s)
    # ΔP in Pa, Q in m³/s
    pressure_pa = pressure_bar * 100000
    flow_m3_s = flow_cm3_s / 1000000
    apparent_viscosity = pressure_pa / flow_m3_s if flow_m3_s > 0 else 0

    return ApparentViscosity(
        velocity_mm_s=velocity_mm_s,
        pressure_bar=pressure_bar,
        volumetric_flow_cm3_s=round(flow_cm3_s, 2),
        apparent_viscosity_pa_s=round(apparent_viscosity, 0)
    )


def analyze_viscosity_curve(
    setup: ViscosityTestSetup,
    test_points: list[TestPoint]
) -> ViscosityTestResult:
    """
    Analyze viscosity curve test results and find optimal velocity.

    Algorithm:
    1. Calculate pressure change rate between points
    2. Identify zones (decreasing, stable, increasing)
    3. Find optimal point in stable zone
    """
    # Filter points with measurements
    measured_points = [p for p in test_points if p.peak_pressure_bar is not None]

    if len(measured_points) < 3:
        return ViscosityTestResult(
            test_setup=setup,
            test_points=test_points,
            optimal_velocity_mm_s=0,
            optimal_velocity_percent=0,
            pressure_sensitivity_zone="unknown",
            viscosity_curve_slope=0,
            recommendations=["Za mało punktów pomiarowych - minimum 3"],
            warnings=["Test nieważny - wykonaj więcej pomiarów"]
        )

    # Calculate pressure gradients
    gradients = []
    for i in range(1, len(measured_points)):
        p1 = measured_points[i - 1]
        p2 = measured_points[i]
        dp = p2.peak_pressure_bar - p1.peak_pressure_bar
        dv = p2.velocity_mm_s - p1.velocity_mm_s
        gradient = dp / dv if dv != 0 else 0
        gradients.append({
            "point": i,
            "velocity": p2.velocity_mm_s,
            "gradient": gradient
        })

    # Find zones
    # Zone I: gradient < -0.1 (pressure decreasing with speed)
    # Zone II: -0.1 <= gradient <= 0.5 (stable)
    # Zone III: gradient > 0.5 (pressure increasing sharply)

    zones = []
    for g in gradients:
        if g["gradient"] < -0.1:
            zone = "I_decreasing"
        elif g["gradient"] <= 0.5:
            zone = "II_stable"
        else:
            zone = "III_increasing"
        zones.append({**g, "zone": zone})

    # Find optimal point (middle of Zone II)
    zone_ii_points = [z for z in zones if z["zone"] == "II_stable"]

    if zone_ii_points:
        # Take middle point of stable zone
        mid_idx = len(zone_ii_points) // 2
        optimal_velocity = zone_ii_points[mid_idx]["velocity"]
        optimal_percent = (optimal_velocity / setup.max_velocity_mm_s) * 100
        sensitivity_zone = "stable"
    else:
        # Fallback: use point with lowest gradient
        min_gradient_point = min(zones, key=lambda x: abs(x["gradient"]))
        optimal_velocity = min_gradient_point["velocity"]
        optimal_percent = (optimal_velocity / setup.max_velocity_mm_s) * 100
        sensitivity_zone = "transitional"

    # Calculate overall slope
    first_point = measured_points[0]
    last_point = measured_points[-1]
    overall_slope = (
        (last_point.peak_pressure_bar - first_point.peak_pressure_bar) /
        (last_point.velocity_mm_s - first_point.velocity_mm_s)
    ) if (last_point.velocity_mm_s - first_point.velocity_mm_s) != 0 else 0

    # Generate recommendations
    recommendations = []
    warnings = []

    if sensitivity_zone == "stable":
        recommendations.append(
            f"Optymalna prędkość: {optimal_velocity:.1f} mm/s ({optimal_percent:.1f}%)"
        )
        recommendations.append("Proces w stabilnej strefie lepkości")
    else:
        recommendations.append(
            f"Sugerowana prędkość: {optimal_velocity:.1f} mm/s ({optimal_percent:.1f}%)"
        )
        warnings.append("Brak wyraźnej stabilnej strefy - rozważ zmianę temperatury")

    if overall_slope > 1.0:
        warnings.append("Wysoki wzrost ciśnienia z prędkością - materiał wrażliwy na ścinanie")
    elif overall_slope < -0.5:
        warnings.append("Ciśnienie spada z prędkością - możliwe chłodzenie materiału")

    # Add zone-specific recommendations
    if any(z["zone"] == "III_increasing" for z in zones):
        max_safe_velocity = max(
            z["velocity"] for z in zones if z["zone"] != "III_increasing"
        )
        warnings.append(
            f"Nie przekraczaj {max_safe_velocity:.1f} mm/s - ryzyko degradacji"
        )

    return ViscosityTestResult(
        test_setup=setup,
        test_points=test_points,
        optimal_velocity_mm_s=round(optimal_velocity, 1),
        optimal_velocity_percent=round(optimal_percent, 1),
        pressure_sensitivity_zone=sensitivity_zone,
        viscosity_curve_slope=round(overall_slope, 3),
        recommendations=recommendations,
        warnings=warnings
    )


def calculate_viscosity_index(
    low_velocity_pressure: float,
    high_velocity_pressure: float,
    velocity_ratio: float = 10
) -> float:
    """
    Calculate viscosity index (VI) - sensitivity of material to velocity changes.

    VI = (P_high - P_low) / P_low * 100

    Low VI (<20%): Material insensitive to velocity
    Medium VI (20-50%): Normal sensitivity
    High VI (>50%): Very sensitive - use narrow velocity range
    """
    if low_velocity_pressure <= 0:
        return 0

    vi = ((high_velocity_pressure - low_velocity_pressure) / low_velocity_pressure) * 100
    return round(vi, 1)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_test_procedure() -> list[dict]:
    """Get the complete viscosity test procedure."""
    return VISCOSITY_TEST_PROCEDURE


def get_test_setup_template(
    material: str,
    screw_diameter_mm: float,
    max_velocity_mm_s: float,
    shot_volume_cm3: float
) -> ViscosityTestSetup:
    """Create a test setup template with sensible defaults."""
    return ViscosityTestSetup(
        material=material,
        screw_diameter_mm=screw_diameter_mm,
        max_velocity_mm_s=max_velocity_mm_s,
        shot_volume_cm3=shot_volume_cm3,
        num_points=10,
        velocity_start_percent=10.0,
        velocity_end_percent=100.0
    )


def interpret_viscosity_index(vi: float) -> dict:
    """Interpret viscosity index value."""
    if vi < 20:
        return {
            "category": "low",
            "description": "Materiał mało wrażliwy na prędkość",
            "recommendation": "Szeroki zakres prędkości akceptowalny",
            "velocity_window": "±30%"
        }
    elif vi < 50:
        return {
            "category": "medium",
            "description": "Normalna wrażliwość na prędkość",
            "recommendation": "Utrzymuj prędkość w zakresie optymalnym",
            "velocity_window": "±15%"
        }
    else:
        return {
            "category": "high",
            "description": "Materiał bardzo wrażliwy na prędkość",
            "recommendation": "Ścisła kontrola prędkości wymagana",
            "velocity_window": "±5%"
        }


def result_to_dict(result: ViscosityTestResult) -> dict:
    """Convert result to dictionary for API response."""
    return {
        "test_setup": {
            "material": result.test_setup.material,
            "screw_diameter_mm": result.test_setup.screw_diameter_mm,
            "max_velocity_mm_s": result.test_setup.max_velocity_mm_s,
            "shot_volume_cm3": result.test_setup.shot_volume_cm3,
            "num_points": result.test_setup.num_points
        },
        "test_points": [
            {
                "point_number": p.point_number,
                "velocity_mm_s": p.velocity_mm_s,
                "velocity_percent": p.velocity_percent,
                "peak_pressure_bar": p.peak_pressure_bar,
                "fill_time_s": p.fill_time_s,
                "notes": p.notes
            }
            for p in result.test_points
        ],
        "analysis": {
            "optimal_velocity_mm_s": result.optimal_velocity_mm_s,
            "optimal_velocity_percent": result.optimal_velocity_percent,
            "pressure_sensitivity_zone": result.pressure_sensitivity_zone,
            "viscosity_curve_slope": result.viscosity_curve_slope
        },
        "recommendations": result.recommendations,
        "warnings": result.warnings
    }


# =============================================================================
# QUICK FUNCTIONS FOR API
# =============================================================================

def quick_viscosity_test_setup(
    material: str,
    screw_diameter_mm: float,
    max_velocity_mm_s: float,
    shot_volume_cm3: float
) -> dict:
    """
    Quick setup for viscosity curve test.

    Returns test setup with 10 velocity points to measure.
    """
    setup = get_test_setup_template(
        material=material,
        screw_diameter_mm=screw_diameter_mm,
        max_velocity_mm_s=max_velocity_mm_s,
        shot_volume_cm3=shot_volume_cm3
    )

    points = generate_test_points(setup)

    return {
        "procedure": VISCOSITY_TEST_PROCEDURE,
        "test_points": [
            {
                "point": p.point_number,
                "velocity_mm_s": p.velocity_mm_s,
                "velocity_percent": p.velocity_percent,
                "measure": "peak_pressure_bar"
            }
            for p in points
        ],
        "expected_outcome": {
            "chart": "Pressure vs Velocity",
            "find": "Optimal velocity in stable zone (Zone II)",
            "avoid": "Zone III (steep pressure increase)"
        }
    }


def quick_analyze_results(
    material: str,
    screw_diameter_mm: float,
    max_velocity_mm_s: float,
    shot_volume_cm3: float,
    measurements: list[dict]
) -> dict:
    """
    Quick analysis of viscosity test measurements.

    Args:
        measurements: List of {"velocity_mm_s": float, "pressure_bar": float}

    Returns:
        Analysis with optimal velocity and recommendations.
    """
    setup = ViscosityTestSetup(
        material=material,
        screw_diameter_mm=screw_diameter_mm,
        max_velocity_mm_s=max_velocity_mm_s,
        shot_volume_cm3=shot_volume_cm3,
        num_points=len(measurements)
    )

    test_points = [
        TestPoint(
            point_number=i + 1,
            velocity_mm_s=m["velocity_mm_s"],
            velocity_percent=(m["velocity_mm_s"] / max_velocity_mm_s) * 100,
            peak_pressure_bar=m.get("pressure_bar"),
            fill_time_s=m.get("fill_time_s")
        )
        for i, m in enumerate(measurements)
    ]

    result = analyze_viscosity_curve(setup, test_points)
    return result_to_dict(result)
