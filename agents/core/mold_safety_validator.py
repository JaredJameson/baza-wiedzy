"""
Mold Safety Validator - validates parameter recommendations against safety limits.

Phase 3: Contextual Recommendation Engine
Component: Safety validation layer

This validator ensures that all parameter recommendations are within safe operating
limits for the mold and machine, preventing damage to equipment and ensuring quality.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum
import logging

from argus.db.models import ProcessSetup, Mold

logger = logging.getLogger(__name__)


class SafetyLevel(str, Enum):
    """Safety validation levels."""
    SAFE = "safe"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


@dataclass
class SafetyLimit:
    """Safety limit for a parameter."""
    parameter: str
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    recommended_min: Optional[float] = None
    recommended_max: Optional[float] = None
    unit: str = ""
    source: str = "default"  # default | mold_spec | machine_spec | material_spec


@dataclass
class SafetyValidationResult:
    """Result of safety validation for a single recommendation."""
    parameter: str
    suggested_value: float | str
    is_safe: bool
    safety_level: SafetyLevel = SafetyLevel.UNKNOWN

    limit_exceeded: Optional[str] = None  # "min" | "max" | "recommended_min" | "recommended_max"
    exceeded_value: Optional[float] = None
    warning_message: Optional[str] = None

    applied_limit: Optional[SafetyLimit] = None
    confidence: float = 1.0


class MoldSafetyValidator:
    """
    Validates parameter recommendations against mold and machine safety limits.

    Validation Sources (in priority order):
    1. Mold-specific limits from geometry_data JSONB field
    2. Machine tonnage-based limits
    3. Material-specific limits (from material_data JSONB)
    4. Industry standard defaults

    Safety Levels:
    - SAFE: Within all limits
    - WARNING: Within absolute limits but outside recommended range
    - CRITICAL: Exceeds absolute safety limits
    - UNKNOWN: No limits available for validation
    """

    def __init__(self):
        """Initialize validator with default safety limits."""
        self.default_limits: Dict[str, SafetyLimit] = self._load_default_limits()

    def _load_default_limits(self) -> Dict[str, SafetyLimit]:
        """
        Load default industry-standard safety limits.

        These are conservative limits that apply when mold-specific
        limits are not available.
        """
        return {
            # Pressure limits (bar)
            "Ciśnienie wtrysku": SafetyLimit(
                parameter="Ciśnienie wtrysku",
                min_value=300,
                max_value=2500,
                recommended_min=500,
                recommended_max=2000,
                unit="bar",
                source="default"
            ),
            "Ciśnienie docisku": SafetyLimit(
                parameter="Ciśnienie docisku",
                min_value=100,
                max_value=1500,
                recommended_min=200,
                recommended_max=1200,
                unit="bar",
                source="default"
            ),

            # Temperature limits (°C)
            "Temperatura formy": SafetyLimit(
                parameter="Temperatura formy",
                min_value=20,
                max_value=150,
                recommended_min=30,
                recommended_max=120,
                unit="°C",
                source="default"
            ),
            "Temperatura tworzywa": SafetyLimit(
                parameter="Temperatura tworzywa",
                min_value=180,
                max_value=380,
                recommended_min=200,
                recommended_max=350,
                unit="°C",
                source="default"
            ),

            # Speed limits (mm/s or cm³/s)
            "Prędkość wtrysku": SafetyLimit(
                parameter="Prędkość wtrysku",
                min_value=10,
                max_value=400,
                recommended_min=20,
                recommended_max=300,
                unit="mm/s",
                source="default"
            ),

            # Time limits (s)
            "Czas chłodzenia": SafetyLimit(
                parameter="Czas chłodzenia",
                min_value=5,
                max_value=180,
                recommended_min=10,
                recommended_max=120,
                unit="s",
                source="default"
            ),
            "Czas docisku": SafetyLimit(
                parameter="Czas docisku",
                min_value=1,
                max_value=60,
                recommended_min=3,
                recommended_max=30,
                unit="s",
                source="default"
            ),
        }

    def _extract_mold_specific_limits(self, mold: Optional[Mold]) -> Dict[str, SafetyLimit]:
        """
        Extract mold-specific safety limits from geometry_data JSONB field.

        Expected structure in geometry_data:
        {
            "safety_limits": {
                "max_injection_pressure": 2000,
                "max_holding_pressure": 1200,
                "max_mold_temp": 100,
                "max_clamp_force": 180,
                ...
            }
        }
        """
        mold_limits: Dict[str, SafetyLimit] = {}

        if not mold or not mold.geometry_data:
            return mold_limits

        safety_data = mold.geometry_data.get("safety_limits", {})

        # Map geometry_data keys to parameter names
        if "max_injection_pressure" in safety_data:
            mold_limits["Ciśnienie wtrysku"] = SafetyLimit(
                parameter="Ciśnienie wtrysku",
                max_value=safety_data["max_injection_pressure"],
                unit="bar",
                source="mold_spec"
            )

        if "max_holding_pressure" in safety_data:
            mold_limits["Ciśnienie docisku"] = SafetyLimit(
                parameter="Ciśnienie docisku",
                max_value=safety_data["max_holding_pressure"],
                unit="bar",
                source="mold_spec"
            )

        if "max_mold_temp" in safety_data:
            mold_limits["Temperatura formy"] = SafetyLimit(
                parameter="Temperatura formy",
                max_value=safety_data["max_mold_temp"],
                unit="°C",
                source="mold_spec"
            )

        if "max_melt_temp" in safety_data:
            mold_limits["Temperatura tworzywa"] = SafetyLimit(
                parameter="Temperatura tworzywa",
                max_value=safety_data["max_melt_temp"],
                unit="°C",
                source="mold_spec"
            )

        return mold_limits

    def _extract_machine_limits(self, process_setup: ProcessSetup) -> Dict[str, SafetyLimit]:
        """
        Calculate machine-based safety limits from tonnage and specifications.

        Machine tonnage affects maximum injection pressure and clamp force.
        """
        machine_limits: Dict[str, SafetyLimit] = {}

        if not process_setup.machine_tonnage:
            return machine_limits

        tonnage = process_setup.machine_tonnage

        # Calculate max injection pressure based on tonnage
        # Rule of thumb: ~100 bar per 10 tons for typical machines
        max_injection_pressure = min(tonnage * 10, 2500)
        machine_limits["Ciśnienie wtrysku"] = SafetyLimit(
            parameter="Ciśnienie wtrysku",
            max_value=max_injection_pressure,
            recommended_max=max_injection_pressure * 0.85,
            unit="bar",
            source="machine_spec"
        )

        # Holding pressure typically 50-70% of injection pressure
        machine_limits["Ciśnienie docisku"] = SafetyLimit(
            parameter="Ciśnienie docisku",
            max_value=max_injection_pressure * 0.7,
            recommended_max=max_injection_pressure * 0.6,
            unit="bar",
            source="machine_spec"
        )

        return machine_limits

    def _get_effective_limit(
        self,
        parameter: str,
        mold_limits: Dict[str, SafetyLimit],
        machine_limits: Dict[str, SafetyLimit]
    ) -> Optional[SafetyLimit]:
        """
        Get the most restrictive (safest) limit for a parameter.

        Priority: mold_spec > machine_spec > default
        For max_value: use minimum of all available
        For min_value: use maximum of all available
        """
        limits_to_merge: List[SafetyLimit] = []

        # Collect all available limits
        if parameter in mold_limits:
            limits_to_merge.append(mold_limits[parameter])
        if parameter in machine_limits:
            limits_to_merge.append(machine_limits[parameter])
        if parameter in self.default_limits:
            limits_to_merge.append(self.default_limits[parameter])

        if not limits_to_merge:
            return None

        # Merge limits (most restrictive wins)
        merged = SafetyLimit(parameter=parameter, unit=limits_to_merge[0].unit)

        # Max value: use minimum of all available
        max_values = [lim.max_value for lim in limits_to_merge if lim.max_value is not None]
        if max_values:
            merged.max_value = min(max_values)
            merged.source = next(lim.source for lim in limits_to_merge if lim.max_value == merged.max_value)

        # Min value: use maximum of all available
        min_values = [lim.min_value for lim in limits_to_merge if lim.min_value is not None]
        if min_values:
            merged.min_value = max(min_values)

        # Recommended ranges
        rec_max_values = [lim.recommended_max for lim in limits_to_merge if lim.recommended_max is not None]
        if rec_max_values:
            merged.recommended_max = min(rec_max_values)

        rec_min_values = [lim.recommended_min for lim in limits_to_merge if lim.recommended_min is not None]
        if rec_min_values:
            merged.recommended_min = max(rec_min_values)

        return merged

    def _validate_value_against_limit(
        self,
        parameter: str,
        value: float | str,
        limit: SafetyLimit
    ) -> SafetyValidationResult:
        """Validate a single value against its safety limit."""

        # Handle non-numeric values
        if not isinstance(value, (int, float)):
            return SafetyValidationResult(
                parameter=parameter,
                suggested_value=value,
                is_safe=True,
                safety_level=SafetyLevel.UNKNOWN,
                confidence=0.5
            )

        result = SafetyValidationResult(
            parameter=parameter,
            suggested_value=value,
            is_safe=True,
            safety_level=SafetyLevel.SAFE,
            applied_limit=limit
        )

        # Check absolute maximum
        if limit.max_value is not None and value > limit.max_value:
            result.is_safe = False
            result.safety_level = SafetyLevel.CRITICAL
            result.limit_exceeded = "max"
            result.exceeded_value = limit.max_value
            result.warning_message = (
                f"KRYTYCZNE: Wartość {value} {limit.unit} przekracza "
                f"maksymalny bezpieczny limit {limit.max_value} {limit.unit} "
                f"(źródło: {limit.source})"
            )
            return result

        # Check absolute minimum
        if limit.min_value is not None and value < limit.min_value:
            result.is_safe = False
            result.safety_level = SafetyLevel.CRITICAL
            result.limit_exceeded = "min"
            result.exceeded_value = limit.min_value
            result.warning_message = (
                f"KRYTYCZNE: Wartość {value} {limit.unit} poniżej "
                f"minimalnego bezpiecznego limitu {limit.min_value} {limit.unit} "
                f"(źródło: {limit.source})"
            )
            return result

        # Check recommended maximum
        if limit.recommended_max is not None and value > limit.recommended_max:
            result.is_safe = True  # Still safe but not recommended
            result.safety_level = SafetyLevel.WARNING
            result.limit_exceeded = "recommended_max"
            result.exceeded_value = limit.recommended_max
            result.warning_message = (
                f"OSTRZEŻENIE: Wartość {value} {limit.unit} przekracza "
                f"zalecane maksimum {limit.recommended_max} {limit.unit}. "
                f"Bezpieczeństwo gwarantowane do {limit.max_value} {limit.unit}."
            )

        # Check recommended minimum
        if limit.recommended_min is not None and value < limit.recommended_min:
            result.is_safe = True  # Still safe but not recommended
            result.safety_level = SafetyLevel.WARNING
            result.limit_exceeded = "recommended_min"
            result.exceeded_value = limit.recommended_min
            result.warning_message = (
                f"OSTRZEŻENIE: Wartość {value} {limit.unit} poniżej "
                f"zalecanego minimum {limit.recommended_min} {limit.unit}. "
                f"Bezpieczeństwo gwarantowane od {limit.min_value} {limit.unit}."
            )

        return result

    async def validate_recommendation(
        self,
        recommendation: Any,  # ParameterRecommendation from contextual_recommendations
        process_setup: ProcessSetup
    ) -> SafetyValidationResult:
        """
        Validate a single parameter recommendation.

        Args:
            recommendation: ParameterRecommendation object with suggested_value
            process_setup: Current ProcessSetup with mold relationship

        Returns:
            SafetyValidationResult with validation outcome
        """
        # Extract mold-specific and machine-specific limits
        mold_limits = self._extract_mold_specific_limits(process_setup.mold)
        machine_limits = self._extract_machine_limits(process_setup)

        # Get effective limit for this parameter
        limit = self._get_effective_limit(
            recommendation.parameter,
            mold_limits,
            machine_limits
        )

        # If no limit available, mark as unknown
        if not limit:
            logger.warning(f"No safety limit available for parameter: {recommendation.parameter}")
            return SafetyValidationResult(
                parameter=recommendation.parameter,
                suggested_value=recommendation.suggested_value,
                is_safe=True,
                safety_level=SafetyLevel.UNKNOWN,
                warning_message=f"Brak danych o limitach bezpieczeństwa dla {recommendation.parameter}",
                confidence=0.3
            )

        # Validate value against limit
        return self._validate_value_against_limit(
            recommendation.parameter,
            recommendation.suggested_value,
            limit
        )

    async def validate_recommendations(
        self,
        recommendations: List[Any],  # List[ParameterRecommendation]
        process_setup: ProcessSetup
    ) -> Dict[str, Any]:
        """
        Validate all recommendations in a set.

        Returns:
            {
                "all_safe": bool,
                "validation_results": List[SafetyValidationResult],
                "critical_warnings": List[str],
                "general_warnings": List[str],
                "validated_recommendations": List[ParameterRecommendation] (updated)
            }
        """
        validation_results: List[SafetyValidationResult] = []
        critical_warnings: List[str] = []
        general_warnings: List[str] = []

        # Validate each recommendation
        for rec in recommendations:
            result = await self.validate_recommendation(rec, process_setup)
            validation_results.append(result)

            # Update recommendation with validation results
            rec.safety_validated = result.is_safe and result.safety_level != SafetyLevel.CRITICAL
            rec.safety_warning = result.warning_message

            # Collect warnings by severity
            if result.safety_level == SafetyLevel.CRITICAL:
                critical_warnings.append(result.warning_message)
                # Optionally: reject critical recommendations
                rec.priority = "LOW"  # Downgrade priority for unsafe recommendations
            elif result.safety_level == SafetyLevel.WARNING and result.warning_message:
                general_warnings.append(result.warning_message)

        # Overall safety assessment
        all_safe = all(r.is_safe for r in validation_results)
        has_criticals = any(r.safety_level == SafetyLevel.CRITICAL for r in validation_results)

        return {
            "all_safe": all_safe,
            "has_critical_issues": has_criticals,
            "validation_results": validation_results,
            "critical_warnings": critical_warnings,
            "general_warnings": general_warnings,
            "validated_recommendations": recommendations,
            "validation_summary": self._create_validation_summary(validation_results)
        }

    def _create_validation_summary(
        self,
        results: List[SafetyValidationResult]
    ) -> Dict[str, Any]:
        """Create human-readable validation summary."""
        safe_count = sum(1 for r in results if r.safety_level == SafetyLevel.SAFE)
        warning_count = sum(1 for r in results if r.safety_level == SafetyLevel.WARNING)
        critical_count = sum(1 for r in results if r.safety_level == SafetyLevel.CRITICAL)
        unknown_count = sum(1 for r in results if r.safety_level == SafetyLevel.UNKNOWN)

        return {
            "total_validated": len(results),
            "safe": safe_count,
            "warnings": warning_count,
            "critical": critical_count,
            "unknown": unknown_count,
            "overall_status": (
                "CRITICAL" if critical_count > 0 else
                "WARNING" if warning_count > 0 else
                "SAFE" if safe_count > 0 else
                "UNKNOWN"
            )
        }
