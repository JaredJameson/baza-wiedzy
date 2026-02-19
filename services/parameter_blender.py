"""
Parameter Blender

Blends calculated parameters with historical production data using confidence-weighted mixing.

Phase 5: Geometry Similarity System - Phase 2
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass

from argus.services.historical_validator import (
    HistoricalValidator,
    ValidationResult,
    ConfidenceLevel,
    DeviationSeverity
)

logger = logging.getLogger(__name__)


@dataclass
class BlendedParameter:
    """Result of blending calculated and historical parameters"""
    parameter_name: str

    # Input values
    calculated_value: float
    historical_value: Optional[float]

    # Blended output
    recommended_value: float
    blend_factor_alpha: float  # 0.0 = pure calculator, 1.0 = pure historical

    # Acceptable range
    min_acceptable: float
    max_acceptable: float

    # Metadata
    confidence: ConfidenceLevel
    rationale: str  # Explanation in Polish


@dataclass
class BlendingStrategy:
    """Strategy for blending parameters"""
    name: str
    description: str
    alpha_base: float  # Base blend factor (0.0-1.0)


class ParameterBlender:
    """
    Blends calculated injection parameters with historical production data.

    Formula:
        recommended = α × historical + (1-α) × calculated

    Where α (alpha) is determined by:
        - Historical data confidence (sample size, quality)
        - Similarity score to historical parts
        - Deviation severity
    """

    # Blending strategies
    STRATEGIES = {
        # High confidence, use history heavily
        'history_primary': BlendingStrategy(
            name='history_primary',
            description='Historia jako główna baza, kalkulator jako korekta',
            alpha_base=0.8  # 80% historical
        ),

        # Medium confidence, balanced blend
        'balanced': BlendingStrategy(
            name='balanced',
            description='Równowaga kalkulatora i historii',
            alpha_base=0.5  # 50/50
        ),

        # Low confidence, use calculator primarily
        'calculator_primary': BlendingStrategy(
            name='calculator_primary',
            description='Kalkulator jako podstawa, historia jako weryfikacja',
            alpha_base=0.2  # 20% historical
        ),

        # No historical data
        'calculator_only': BlendingStrategy(
            name='calculator_only',
            description='Tylko kalkulator - brak danych historycznych',
            alpha_base=0.0  # 0% historical
        )
    }

    def __init__(self):
        """Initialize blender"""
        self.logger = logging.getLogger(__name__)

    def calculate_blend_factor(
        self,
        validation_result: ValidationResult,
        similarity_score: float = 0.0
    ) -> float:
        """
        Calculate alpha blend factor based on validation and similarity.

        Args:
            validation_result: Validation result from HistoricalValidator
            similarity_score: Similarity score to historical part (0.0-1.0)

        Returns:
            Alpha blend factor (0.0 = pure calculator, 1.0 = pure historical)
        """
        # No historical data -> pure calculator
        if validation_result.historical_mean is None or validation_result.sample_count == 0:
            return 0.0

        # Start with base alpha from confidence
        if validation_result.confidence == ConfidenceLevel.HIGH:
            base_alpha = self.STRATEGIES['history_primary'].alpha_base
        elif validation_result.confidence == ConfidenceLevel.MEDIUM:
            base_alpha = self.STRATEGIES['balanced'].alpha_base
        else:
            base_alpha = self.STRATEGIES['calculator_primary'].alpha_base

        # Adjust by similarity (higher similarity -> trust history more)
        similarity_bonus = similarity_score * 0.2  # Up to +20% alpha
        alpha = base_alpha + similarity_bonus

        # Reduce alpha if calculator is more reasonable (deviation is critical)
        if validation_result.severity == DeviationSeverity.CRITICAL:
            # Critical deviation suggests calculator might be wrong
            # OR historical data might be from different conditions
            # In this case, be conservative - use more history
            alpha = min(alpha * 1.2, 1.0)  # Increase alpha by 20%

        elif validation_result.severity == DeviationSeverity.WARNING:
            # Warning - keep alpha as is
            pass

        elif validation_result.severity == DeviationSeverity.ATTENTION:
            # Attention - slightly favor calculator
            alpha = alpha * 0.9  # Reduce alpha by 10%

        else:  # NORMAL
            # Normal deviation - calculator is reasonable, reduce historical weight
            alpha = alpha * 0.7  # Reduce alpha by 30%

        # Clamp to [0.0, 1.0]
        return max(0.0, min(1.0, alpha))

    def blend_parameter(
        self,
        validation_result: ValidationResult,
        similarity_score: float = 0.0,
        safety_margin: float = 0.15  # ±15% acceptable range
    ) -> BlendedParameter:
        """
        Blend calculated and historical values for a single parameter.

        Args:
            validation_result: Validation result from HistoricalValidator
            similarity_score: Similarity to historical parts (0.0-1.0)
            safety_margin: Safety margin for acceptable range (fraction)

        Returns:
            BlendedParameter with recommended value and acceptable range
        """
        calc_value = validation_result.calculated_value
        hist_value = validation_result.historical_mean

        # Calculate blend factor
        alpha = self.calculate_blend_factor(validation_result, similarity_score)

        # Blend values
        if hist_value is not None and alpha > 0:
            recommended = alpha * hist_value + (1 - alpha) * calc_value
        else:
            recommended = calc_value
            alpha = 0.0

        # Calculate acceptable range
        # Range is centered on recommended, with margin based on confidence
        if validation_result.confidence == ConfidenceLevel.HIGH:
            margin = safety_margin * 0.8  # Tighter range for high confidence
        elif validation_result.confidence == ConfidenceLevel.MEDIUM:
            margin = safety_margin
        else:
            margin = safety_margin * 1.5  # Wider range for low confidence

        min_acceptable = recommended * (1 - margin)
        max_acceptable = recommended * (1 + margin)

        # Generate rationale
        rationale = self._generate_rationale(
            validation_result=validation_result,
            calculated_value=calc_value,
            historical_value=hist_value,
            recommended_value=recommended,
            alpha=alpha
        )

        return BlendedParameter(
            parameter_name=validation_result.parameter_name,
            calculated_value=calc_value,
            historical_value=hist_value,
            recommended_value=recommended,
            blend_factor_alpha=alpha,
            min_acceptable=min_acceptable,
            max_acceptable=max_acceptable,
            confidence=validation_result.confidence,
            rationale=rationale
        )

    def blend_parameters(
        self,
        validation_results: Dict[str, ValidationResult],
        similarity_score: float = 0.0
    ) -> Dict[str, BlendedParameter]:
        """
        Blend all parameters.

        Args:
            validation_results: Dictionary of validation results
            similarity_score: Overall similarity to historical parts

        Returns:
            Dictionary of blended parameters
        """
        blended = {}

        for param_name, validation in validation_results.items():
            blended[param_name] = self.blend_parameter(
                validation_result=validation,
                similarity_score=similarity_score
            )

        return blended

    def _generate_rationale(
        self,
        validation_result: ValidationResult,
        calculated_value: float,
        historical_value: Optional[float],
        recommended_value: float,
        alpha: float
    ) -> str:
        """
        Generate Polish explanation of blending decision.

        Args:
            validation_result: Validation result
            calculated_value: Calculated value
            historical_value: Historical mean value
            recommended_value: Blended recommended value
            alpha: Blend factor used

        Returns:
            Polish explanation string
        """
        # Map parameter names
        param_pl = {
            'cooling_time_s': 'Czas chłodzenia',
            'injection_pressure_bar': 'Ciśnienie wtrysku',
            'injection_pressure_mpa': 'Ciśnienie wtrysku',
            'clamping_force_kn': 'Siła zamykania',
            'melt_temp_c': 'Temperatura tworzywa',
            'mold_temp_c': 'Temperatura formy',
            'injection_speed_mm_s': 'Prędkość wtrysku',
            'holding_pressure_mpa': 'Ciśnienie docisku',
            'holding_time_s': 'Czas docisku',
            'cycle_time_s': 'Czas cyklu'
        }.get(validation_result.parameter_name, validation_result.parameter_name)

        if historical_value is None or alpha == 0.0:
            return (
                f"{param_pl}: {recommended_value:.1f} (kalkulator). "
                f"Brak danych historycznych - używaj wartości kalkulatora."
            )

        # Determine blending description
        if alpha >= 0.7:
            blend_desc = f"głównie historia ({int(alpha*100)}%)"
        elif alpha >= 0.4:
            blend_desc = f"mieszanka ({int(alpha*100)}% historia)"
        else:
            blend_desc = f"głównie kalkulator ({int((1-alpha)*100)}%)"

        return (
            f"{param_pl}: {recommended_value:.1f} ({blend_desc}). "
            f"Kalkulator: {calculated_value:.1f}, Historia: {historical_value:.1f}. "
            f"n={validation_result.sample_count}, {validation_result.confidence.value} confidence."
        )

    def get_blending_summary(
        self,
        blended_params: Dict[str, BlendedParameter]
    ) -> Dict[str, Any]:
        """
        Generate summary of blending decisions.

        Args:
            blended_params: Dictionary of blended parameters

        Returns:
            Summary dictionary with statistics and recommendations
        """
        if not blended_params:
            return {
                'total_parameters': 0,
                'primary_strategy': 'calculator_only',
                'summary': 'Brak parametrów do mieszania'
            }

        # Calculate average alpha
        alphas = [p.blend_factor_alpha for p in blended_params.values()]
        avg_alpha = sum(alphas) / len(alphas)

        # Determine primary strategy
        if avg_alpha >= 0.7:
            primary_strategy = 'history_primary'
        elif avg_alpha >= 0.4:
            primary_strategy = 'balanced'
        elif avg_alpha > 0:
            primary_strategy = 'calculator_primary'
        else:
            primary_strategy = 'calculator_only'

        # Count confidence levels
        high_conf = sum(1 for p in blended_params.values() if p.confidence == ConfidenceLevel.HIGH)
        med_conf = sum(1 for p in blended_params.values() if p.confidence == ConfidenceLevel.MEDIUM)
        low_conf = sum(1 for p in blended_params.values() if p.confidence == ConfidenceLevel.LOW)

        # Generate summary
        strategy_desc = self.STRATEGIES[primary_strategy].description

        summary = (
            f"Strategia: {strategy_desc}. "
            f"Średnia waga historii: {int(avg_alpha*100)}%. "
            f"Pewność: {high_conf} wysoka, {med_conf} średnia, {low_conf} niska."
        )

        return {
            'total_parameters': len(blended_params),
            'primary_strategy': primary_strategy,
            'average_alpha': avg_alpha,
            'confidence_breakdown': {
                'high': high_conf,
                'medium': med_conf,
                'low': low_conf
            },
            'summary': summary
        }


# Example usage
if __name__ == "__main__":
    from argus.services.historical_validator import HistoricalValidator

    # Initialize
    validator = HistoricalValidator()
    blender = ParameterBlender()

    # Sample production history
    production_data = [
        {
            'cooling_time_s': 25.0,
            'injection_pressure_bar': 850,
            'quality_grade': 'excellent'
        },
        {
            'cooling_time_s': 27.0,
            'injection_pressure_bar': 820,
            'quality_grade': 'good'
        },
        {
            'cooling_time_s': 26.0,
            'injection_pressure_bar': 840,
            'quality_grade': 'excellent'
        },
        {
            'cooling_time_s': 28.0,
            'injection_pressure_bar': 860,
            'quality_grade': 'good'
        },
    ]

    # Calculated parameters
    calculated = {
        'cooling_time_s': 24.0,
        'injection_pressure_bar': 900,
    }

    # Step 1: Validate
    validation_results = validator.validate_parameters(calculated, production_data)

    # Step 2: Blend (assume similarity = 0.85)
    blended_results = blender.blend_parameters(validation_results, similarity_score=0.85)

    # Print results
    print("\n=== Blending Results ===\n")
    for param, result in blended_results.items():
        print(f"{param}:")
        print(f"  Calculated: {result.calculated_value:.1f}")
        print(f"  Historical: {result.historical_value:.1f}")
        print(f"  Recommended: {result.recommended_value:.1f}")
        print(f"  Blend α: {result.blend_factor_alpha:.2f}")
        print(f"  Range: {result.min_acceptable:.1f} - {result.max_acceptable:.1f}")
        print(f"  Rationale: {result.rationale}")
        print()

    # Summary
    summary = blender.get_blending_summary(blended_results)
    print(f"Summary: {summary['summary']}")
