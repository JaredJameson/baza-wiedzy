"""
Parameter Synthesizer for Phase 4

Synthesizes process parameters from similar historical projects using weighted averaging,
outlier filtering, and confidence scoring.
"""

from typing import List, Optional, Tuple
import statistics
from argus.agents.historical_intelligence.data_structures import (
    SimilarProject,
    SynthesizedParameter,
    SynthesizedParameters,
    ProjectFeatures,
)
from argus.agents.mold_safety_validator import MoldSafetyValidator
from argus.db.models import Mold, ProcessSetup


class ParameterSynthesizer:
    """
    Synthesizes process parameters from similar historical projects.

    Algorithm:
    1. Weighted average: Σ(value × similarity × quality) / Σ(weights)
    2. Outlier filtering: IQR-based removal
    3. Machine compatibility adjustments
    4. Confidence scoring: base 0.5 + bonuses
    5. Safety validation

    Confidence bonuses:
    - +0.2 if sources >5
    - +0.2 if avg similarity >0.7
    - +0.2 if low variance (CV < 15%)
    - +0.2 if all good quality sources
    - +0.2 if same machine brand
    """

    def __init__(self, safety_validator: Optional[MoldSafetyValidator] = None):
        """
        Initialize synthesizer.

        Args:
            safety_validator: Optional safety validator for parameter validation
        """
        self.safety_validator = safety_validator

    def synthesize_parameters(
        self,
        similar_projects: List[SimilarProject],
        target_features: ProjectFeatures,
        parameter_names: List[str],
    ) -> SynthesizedParameters:
        """
        Synthesize multiple parameters from similar projects.

        Args:
            similar_projects: List of similar projects with parameters
            target_features: Target project features (for machine compatibility)
            parameter_names: List of parameter names to synthesize

        Returns:
            SynthesizedParameters with all requested parameters
        """
        if not similar_projects:
            return SynthesizedParameters(
                parameters=[],
                overall_confidence=0.0,
                total_sources=0,
                target_features=target_features,
                similar_projects_count=0,
            )

        # Synthesize each parameter
        synthesized_params = []

        for param_name in parameter_names:
            param = self.synthesize_single_parameter(
                similar_projects=similar_projects,
                parameter_name=param_name,
                target_machine_tonnage=target_features.machine_tonnage,
                target_machine_brand=target_features.machine_brand,
            )

            if param:
                synthesized_params.append(param)

        # Calculate overall metrics
        if synthesized_params:
            overall_confidence = sum(p.confidence for p in synthesized_params) / len(synthesized_params)
            all_safe = all(p.safety_validated for p in synthesized_params)
            avg_variance = sum(p.variance_ratio for p in synthesized_params) / len(synthesized_params)
        else:
            overall_confidence = 0.0
            all_safe = False
            avg_variance = 1.0

        return SynthesizedParameters(
            parameters=synthesized_params,
            overall_confidence=overall_confidence,
            total_sources=len(similar_projects),
            target_features=target_features,
            similar_projects_count=len(similar_projects),
            all_safety_validated=all_safe,
            average_variance_ratio=avg_variance,
        )

    def synthesize_single_parameter(
        self,
        similar_projects: List[SimilarProject],
        parameter_name: str,
        target_machine_tonnage: Optional[float] = None,
        target_machine_brand: Optional[str] = None,
    ) -> Optional[SynthesizedParameter]:
        """
        Synthesize a single parameter value from similar projects.

        Args:
            similar_projects: List of similar projects
            parameter_name: Parameter to synthesize
            target_machine_tonnage: Target machine tonnage for compatibility adjustment
            target_machine_brand: Target machine brand

        Returns:
            SynthesizedParameter or None if not enough data
        """
        # Extract values and weights from similar projects
        value_weight_pairs = []

        for project in similar_projects:
            if parameter_name in project.parameters:
                value = project.parameters[parameter_name]
                weight = project.weighted_score  # similarity × quality

                value_weight_pairs.append((value, weight))

        if not value_weight_pairs:
            return None  # No data for this parameter

        if len(value_weight_pairs) < 2:
            # Need at least 2 sources for statistics
            value, weight = value_weight_pairs[0]
            return SynthesizedParameter(
                parameter_name=parameter_name,
                parameter_category=self._get_parameter_category(parameter_name),
                synthesized_value=value,
                unit=self._get_parameter_unit(parameter_name),
                confidence=0.5,  # Low confidence with single source
                source_count=1,
                value_range=(value, value),
                weighted_std=0.0,
                source_values=value_weight_pairs,
            )

        # Step 1: Filter outliers (IQR method)
        filtered_pairs = self._filter_outliers(value_weight_pairs)

        if not filtered_pairs:
            filtered_pairs = value_weight_pairs  # Fallback if all filtered

        # Step 2: Calculate weighted average
        synthesized_value = self._calculate_weighted_average(filtered_pairs)

        # Step 3: Machine compatibility adjustment
        if target_machine_tonnage:
            synthesized_value = self._adjust_for_machine_compatibility(
                value=synthesized_value,
                parameter_name=parameter_name,
                source_projects=similar_projects,
                target_tonnage=target_machine_tonnage,
            )

        # Step 4: Calculate statistics
        values = [v for v, w in filtered_pairs]
        weights = [w for v, w in filtered_pairs]

        weighted_std = self._calculate_weighted_std(filtered_pairs, synthesized_value)
        value_range = (min(values), max(values))

        # Step 5: Calculate confidence
        avg_similarity = sum(p.similarity_score for p in similar_projects) / len(similar_projects)
        all_good_quality = all(p.quality_status.value == "good" for p in similar_projects)
        same_brand = self._check_same_machine_brand(similar_projects, target_machine_brand)

        confidence = self._calculate_confidence(
            source_count=len(filtered_pairs),
            avg_similarity=avg_similarity,
            variance_ratio=weighted_std / abs(synthesized_value) if synthesized_value != 0 else 1.0,
            all_good_quality=all_good_quality,
            same_machine_brand=same_brand,
        )

        # Step 6: Determine parameter category and unit
        category = self._get_parameter_category(parameter_name)
        unit = self._get_parameter_unit(parameter_name)

        # Step 7: Safety validation
        safety_validated = False
        safety_limits = None

        if self.safety_validator:
            # Would validate against mold/machine limits
            # For now, mark as not validated (need actual mold/machine objects)
            safety_validated = False

        # Step 8: Generate justification
        justification = self._generate_justification(
            parameter_name=parameter_name,
            source_count=len(filtered_pairs),
            avg_similarity=avg_similarity,
            value_range=value_range,
        )

        return SynthesizedParameter(
            parameter_name=parameter_name,
            parameter_category=category,
            synthesized_value=synthesized_value,
            unit=unit,
            confidence=confidence,
            source_count=len(filtered_pairs),
            value_range=value_range,
            weighted_std=weighted_std,
            source_values=filtered_pairs,
            safety_validated=safety_validated,
            safety_limits=safety_limits,
            justification=justification,
        )

    # ========== Statistical Methods ==========

    def _filter_outliers(self, value_weight_pairs: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """
        Filter outliers using IQR method.

        Args:
            value_weight_pairs: List of (value, weight) tuples

        Returns:
            Filtered list without outliers
        """
        if len(value_weight_pairs) < 4:
            return value_weight_pairs  # Need at least 4 points for IQR

        values = [v for v, w in value_weight_pairs]

        # Calculate quartiles
        q1 = statistics.quantiles(values, n=4)[0]  # 25th percentile
        q3 = statistics.quantiles(values, n=4)[2]  # 75th percentile
        iqr = q3 - q1

        # Define outlier bounds (1.5 × IQR)
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        # Filter
        filtered = [
            (v, w) for v, w in value_weight_pairs
            if lower_bound <= v <= upper_bound
        ]

        return filtered if filtered else value_weight_pairs  # Fallback

    def _calculate_weighted_average(self, value_weight_pairs: List[Tuple[float, float]]) -> float:
        """
        Calculate weighted average.

        Formula: Σ(value × weight) / Σ(weight)
        """
        total_weighted = sum(v * w for v, w in value_weight_pairs)
        total_weight = sum(w for v, w in value_weight_pairs)

        if total_weight == 0:
            return sum(v for v, w in value_weight_pairs) / len(value_weight_pairs)

        return total_weighted / total_weight

    def _calculate_weighted_std(
        self,
        value_weight_pairs: List[Tuple[float, float]],
        mean: float
    ) -> float:
        """
        Calculate weighted standard deviation.

        Formula: sqrt(Σ(weight × (value - mean)²) / Σ(weight))
        """
        if len(value_weight_pairs) < 2:
            return 0.0

        total_weight = sum(w for v, w in value_weight_pairs)
        if total_weight == 0:
            values = [v for v, w in value_weight_pairs]
            return statistics.stdev(values) if len(values) >= 2 else 0.0

        weighted_variance = sum(
            w * (v - mean) ** 2
            for v, w in value_weight_pairs
        ) / total_weight

        return weighted_variance ** 0.5

    # ========== Machine Compatibility ==========

    def _adjust_for_machine_compatibility(
        self,
        value: float,
        parameter_name: str,
        source_projects: List[SimilarProject],
        target_tonnage: float,
    ) -> float:
        """
        Adjust parameter for machine tonnage differences.

        Applies scaling for pressure-related parameters based on tonnage ratio.

        Args:
            value: Synthesized value
            parameter_name: Parameter name
            source_projects: Source projects (for avg tonnage)
            target_tonnage: Target machine tonnage

        Returns:
            Adjusted value
        """
        # Only adjust pressure-related parameters
        pressure_params = ["injection_pressure", "holding_pressure", "clamping_force"]

        if parameter_name not in pressure_params:
            return value

        if target_tonnage <= 0:
            return value

        # Calculate average source tonnage
        source_tonnages = []
        for project in source_projects:
            if "machine_tonnage" in project.parameters:
                source_tonnages.append(project.parameters["machine_tonnage"])

        if not source_tonnages:
            return value

        avg_source_tonnage = sum(source_tonnages) / len(source_tonnages)

        if avg_source_tonnage <= 0:
            return value

        # Scale by tonnage ratio (conservative adjustment)
        tonnage_ratio = target_tonnage / avg_source_tonnage

        # Limit adjustment to ±20%
        if 0.8 <= tonnage_ratio <= 1.2:
            adjusted_value = value * tonnage_ratio
            return adjusted_value
        else:
            # Too different, don't adjust
            return value

    def _check_same_machine_brand(
        self,
        similar_projects: List[SimilarProject],
        target_brand: Optional[str]
    ) -> bool:
        """Check if most source projects use the same machine brand."""
        if not target_brand:
            return False

        matching_count = 0
        for project in similar_projects:
            if "machine_brand" in project.parameters:
                if project.parameters["machine_brand"] == target_brand:
                    matching_count += 1

        return matching_count / len(similar_projects) >= 0.7  # 70% match

    # ========== Confidence Scoring ==========

    def _calculate_confidence(
        self,
        source_count: int,
        avg_similarity: float,
        variance_ratio: float,
        all_good_quality: bool,
        same_machine_brand: bool,
    ) -> float:
        """
        Calculate confidence score with bonuses.

        Base: 0.5
        Bonuses (each +0.2):
        - sources >5
        - avg similarity >0.7
        - low variance (CV < 15%)
        - all good quality
        - same machine brand

        Returns:
            Confidence from 0.0 to 1.0
        """
        confidence = 0.5  # Base

        if source_count > 5:
            confidence += 0.2

        if avg_similarity > 0.7:
            confidence += 0.2

        if variance_ratio < 0.15:  # CV < 15%
            confidence += 0.2

        if all_good_quality:
            confidence += 0.2

        if same_machine_brand:
            confidence += 0.2

        return min(1.0, confidence)  # Cap at 1.0

    # ========== Helper Methods ==========

    def _get_parameter_category(self, parameter_name: str) -> str:
        """Determine parameter category."""
        process_params = [
            "injection_pressure", "injection_speed", "injection_time",
            "holding_pressure", "holding_time",
            "cooling_time", "cycle_time",
        ]

        temperature_params = ["mold_temp", "melt_temp", "barrel_temp"]

        if parameter_name in process_params:
            return "process"
        elif parameter_name in temperature_params:
            return "temperature"
        elif "temp" in parameter_name:
            return "temperature"
        else:
            return "process"

    def _get_parameter_unit(self, parameter_name: str) -> str:
        """Get parameter unit."""
        units = {
            "injection_pressure": "bar",
            "holding_pressure": "bar",
            "clamping_force": "kN",
            "injection_speed": "mm/s",
            "injection_time": "s",
            "holding_time": "s",
            "cooling_time": "s",
            "cycle_time": "s",
            "mold_temp": "°C",
            "melt_temp": "°C",
            "barrel_temp": "°C",
        }

        return units.get(parameter_name, "")

    def _generate_justification(
        self,
        parameter_name: str,
        source_count: int,
        avg_similarity: float,
        value_range: Tuple[float, float],
    ) -> str:
        """Generate justification text for synthesized parameter."""
        return (
            f"Syntezowane z {source_count} podobnych projektów "
            f"(średnia podobieństwo: {avg_similarity:.0%}). "
            f"Zakres wartości: {value_range[0]:.1f}-{value_range[1]:.1f}."
        )
