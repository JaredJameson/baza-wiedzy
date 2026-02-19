"""
Historical Parameters Validator

Validates calculated injection parameters against production history from similar parts.

Phase 5: Geometry Similarity System - Phase 2
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from dataclasses import dataclass
import statistics

logger = logging.getLogger(__name__)


class ConfidenceLevel(str, Enum):
    """Confidence level for historical validation"""
    HIGH = "high"           # 80-100%: Strong historical data, use as primary guide
    MEDIUM = "medium"       # 50-79%: Moderate historical data, blend with calculator
    LOW = "low"             # 0-49%: Weak historical data, calculator is primary


class DeviationSeverity(str, Enum):
    """Severity of deviation from historical norms"""
    NORMAL = "normal"           # Within 1 sigma
    ATTENTION = "attention"     # 1-2 sigma
    WARNING = "warning"         # 2-3 sigma
    CRITICAL = "critical"       # >3 sigma


@dataclass
class ValidationResult:
    """Result of parameter validation against history"""
    parameter_name: str
    calculated_value: float
    historical_mean: Optional[float]
    historical_std: Optional[float]
    sample_count: int

    deviation_sigma: Optional[float]  # How many std deviations away
    deviation_percent: Optional[float]  # Percentage difference
    severity: DeviationSeverity

    is_outlier: bool  # True if >2 sigma
    confidence: ConfidenceLevel

    recommendation: str  # Human-readable recommendation in Polish


@dataclass
class HistoricalStats:
    """Statistical summary of historical production data"""
    parameter_name: str
    mean: float
    std: float
    min: float
    max: float
    median: float
    sample_count: int

    # Quality-weighted statistics (excellent/good only)
    quality_weighted_mean: Optional[float] = None
    quality_sample_count: Optional[int] = None


class HistoricalValidator:
    """
    Validates calculated injection parameters against historical production data.

    Uses statistical analysis to:
    1. Calculate weighted averages from similar parts
    2. Determine confidence in historical data
    3. Flag unusual predictions
    4. Generate validation recommendations
    """

    # Confidence thresholds
    MIN_SAMPLES_HIGH_CONFIDENCE = 10   # Need 10+ samples for high confidence
    MIN_SAMPLES_MEDIUM_CONFIDENCE = 3  # Need 3+ samples for medium confidence

    # Deviation thresholds (sigma)
    SIGMA_ATTENTION = 1.0    # Yellow flag
    SIGMA_WARNING = 2.0      # Orange flag
    SIGMA_CRITICAL = 3.0     # Red flag

    def __init__(self):
        """Initialize validator"""
        self.logger = logging.getLogger(__name__)

    def calculate_historical_stats(
        self,
        production_data: List[Dict[str, Any]],
        parameter_name: str,
        quality_filter: bool = True
    ) -> Optional[HistoricalStats]:
        """
        Calculate statistical summary from production history.

        Args:
            production_data: List of production records from similar parts
            parameter_name: Name of parameter to analyze (e.g., 'cooling_time_s')
            quality_filter: If True, prioritize excellent/good quality runs

        Returns:
            HistoricalStats object or None if insufficient data
        """
        # Extract values for this parameter
        values = []
        quality_values = []  # excellent/good only

        for record in production_data:
            value = record.get(parameter_name)
            if value is None or value <= 0:
                continue

            values.append(value)

            # Track quality runs separately
            quality_grade = record.get('quality_grade', '').lower()
            if quality_grade in ['excellent', 'good']:
                quality_values.append(value)

        if len(values) < 2:
            self.logger.warning(f"Insufficient data for {parameter_name}: {len(values)} samples")
            return None

        # Calculate basic statistics
        stats = HistoricalStats(
            parameter_name=parameter_name,
            mean=statistics.mean(values),
            std=statistics.stdev(values) if len(values) > 1 else 0.0,
            min=min(values),
            max=max(values),
            median=statistics.median(values),
            sample_count=len(values)
        )

        # Quality-weighted statistics if available
        if len(quality_values) >= 2:
            stats.quality_weighted_mean = statistics.mean(quality_values)
            stats.quality_sample_count = len(quality_values)

        self.logger.info(
            f"{parameter_name}: μ={stats.mean:.2f}, σ={stats.std:.2f}, "
            f"n={stats.sample_count}, quality_n={stats.quality_sample_count or 0}"
        )

        return stats

    def validate_parameter(
        self,
        parameter_name: str,
        calculated_value: float,
        historical_stats: Optional[HistoricalStats]
    ) -> ValidationResult:
        """
        Validate a single calculated parameter against historical data.

        Args:
            parameter_name: Parameter being validated
            calculated_value: Value from calculator
            historical_stats: Statistical summary from production history

        Returns:
            ValidationResult with validation outcome
        """
        # No historical data - low confidence
        if historical_stats is None or historical_stats.sample_count == 0:
            return ValidationResult(
                parameter_name=parameter_name,
                calculated_value=calculated_value,
                historical_mean=None,
                historical_std=None,
                sample_count=0,
                deviation_sigma=None,
                deviation_percent=None,
                severity=DeviationSeverity.NORMAL,
                is_outlier=False,
                confidence=ConfidenceLevel.LOW,
                recommendation=f"Brak danych historycznych - używaj kalkulatora"
            )

        # Calculate deviation
        mean = historical_stats.quality_weighted_mean or historical_stats.mean
        std = historical_stats.std

        deviation_absolute = calculated_value - mean
        deviation_percent = (deviation_absolute / mean * 100) if mean != 0 else 0
        deviation_sigma = (deviation_absolute / std) if std > 0 else 0

        # Determine severity
        abs_sigma = abs(deviation_sigma)
        if abs_sigma > self.SIGMA_CRITICAL:
            severity = DeviationSeverity.CRITICAL
        elif abs_sigma > self.SIGMA_WARNING:
            severity = DeviationSeverity.WARNING
        elif abs_sigma > self.SIGMA_ATTENTION:
            severity = DeviationSeverity.ATTENTION
        else:
            severity = DeviationSeverity.NORMAL

        is_outlier = abs_sigma > self.SIGMA_WARNING

        # Determine confidence
        if historical_stats.sample_count >= self.MIN_SAMPLES_HIGH_CONFIDENCE:
            confidence = ConfidenceLevel.HIGH
        elif historical_stats.sample_count >= self.MIN_SAMPLES_MEDIUM_CONFIDENCE:
            confidence = ConfidenceLevel.MEDIUM
        else:
            confidence = ConfidenceLevel.LOW

        # Generate recommendation
        recommendation = self._generate_recommendation(
            parameter_name=parameter_name,
            calculated_value=calculated_value,
            mean=mean,
            deviation_percent=deviation_percent,
            severity=severity,
            confidence=confidence,
            sample_count=historical_stats.sample_count
        )

        return ValidationResult(
            parameter_name=parameter_name,
            calculated_value=calculated_value,
            historical_mean=mean,
            historical_std=std,
            sample_count=historical_stats.sample_count,
            deviation_sigma=deviation_sigma,
            deviation_percent=deviation_percent,
            severity=severity,
            is_outlier=is_outlier,
            confidence=confidence,
            recommendation=recommendation
        )

    def validate_parameters(
        self,
        calculated_params: Dict[str, float],
        production_data: List[Dict[str, Any]]
    ) -> Dict[str, ValidationResult]:
        """
        Validate all calculated parameters against historical production data.

        Args:
            calculated_params: Dictionary of calculated parameters
                e.g., {'cooling_time_s': 25.5, 'injection_pressure_bar': 850, ...}
            production_data: List of production records from similar parts

        Returns:
            Dictionary mapping parameter names to ValidationResult objects
        """
        results = {}

        for param_name, calc_value in calculated_params.items():
            # Calculate historical statistics
            hist_stats = self.calculate_historical_stats(
                production_data=production_data,
                parameter_name=param_name,
                quality_filter=True
            )

            # Validate parameter
            validation = self.validate_parameter(
                parameter_name=param_name,
                calculated_value=calc_value,
                historical_stats=hist_stats
            )

            results[param_name] = validation

        return results

    def _generate_recommendation(
        self,
        parameter_name: str,
        calculated_value: float,
        mean: float,
        deviation_percent: float,
        severity: DeviationSeverity,
        confidence: ConfidenceLevel,
        sample_count: int
    ) -> str:
        """
        Generate Polish-language recommendation based on validation.

        Args:
            parameter_name: Parameter being validated
            calculated_value: Calculated value
            mean: Historical mean
            deviation_percent: Percentage deviation
            severity: Deviation severity
            confidence: Confidence in historical data
            sample_count: Number of historical samples

        Returns:
            Polish recommendation string
        """
        # Map parameter names to Polish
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
        }.get(parameter_name, parameter_name)

        # Base message with deviation
        direction = "wyższy" if calculated_value > mean else "niższy"

        if severity == DeviationSeverity.NORMAL:
            if confidence == ConfidenceLevel.HIGH:
                return (
                    f"{param_pl}: Wartość w normie (n={sample_count}). "
                    f"Kalkulator: {calculated_value:.1f}, Historia: {mean:.1f}±{abs(deviation_percent):.0f}%. "
                    f"✅ Używaj wartości kalkulatora."
                )
            elif confidence == ConfidenceLevel.MEDIUM:
                return (
                    f"{param_pl}: Wartość w normie (n={sample_count}). "
                    f"Kalkulator: {calculated_value:.1f}, Historia: {mean:.1f}. "
                    f"💡 Historia jako weryfikacja."
                )
            else:
                return (
                    f"{param_pl}: Kalkulator {calculated_value:.1f}. "
                    f"Mało danych historycznych (n={sample_count}). "
                    f"📊 Używaj kalkulatora."
                )

        elif severity == DeviationSeverity.ATTENTION:
            return (
                f"{param_pl}: Kalkulator {direction} o {abs(deviation_percent):.0f}% vs historia. "
                f"Kalkulator: {calculated_value:.1f}, Historia: {mean:.1f} (n={sample_count}). "
                f"⚠️ Rozważ wartość pośrednią."
            )

        elif severity == DeviationSeverity.WARNING:
            return (
                f"{param_pl}: ⚠️ UWAGA - Kalkulator {direction} o {abs(deviation_percent):.0f}%! "
                f"Kalkulator: {calculated_value:.1f}, Historia: {mean:.1f} (n={sample_count}). "
                f"🔍 Sprawdź dane wejściowe i rozważ wartość historyczną."
            )

        else:  # CRITICAL
            return (
                f"{param_pl}: 🚨 KRYTYCZNE - Kalkulator {direction} o {abs(deviation_percent):.0f}%! "
                f"Kalkulator: {calculated_value:.1f}, Historia: {mean:.1f} (n={sample_count}). "
                f"❌ Używaj wartości historycznej, weryfikuj kalkulator!"
            )

    def get_overall_confidence(
        self,
        validation_results: Dict[str, ValidationResult]
    ) -> Tuple[ConfidenceLevel, str]:
        """
        Calculate overall confidence in validation results.

        Args:
            validation_results: Dictionary of validation results

        Returns:
            Tuple of (overall_confidence, explanation)
        """
        if not validation_results:
            return ConfidenceLevel.LOW, "Brak danych do walidacji"

        # Count confidence levels
        high_count = sum(1 for v in validation_results.values() if v.confidence == ConfidenceLevel.HIGH)
        medium_count = sum(1 for v in validation_results.values() if v.confidence == ConfidenceLevel.MEDIUM)

        total = len(validation_results)

        # Overall confidence based on majority
        if high_count / total >= 0.7:
            return (
                ConfidenceLevel.HIGH,
                f"Wysokie zaufanie: {high_count}/{total} parametrów z mocnymi danymi historycznymi"
            )
        elif (high_count + medium_count) / total >= 0.5:
            return (
                ConfidenceLevel.MEDIUM,
                f"Średnie zaufanie: {high_count} wysokie, {medium_count} średnie z {total}"
            )
        else:
            return (
                ConfidenceLevel.LOW,
                f"Niskie zaufanie: tylko {high_count + medium_count}/{total} parametrów z danymi"
            )


# Example usage
if __name__ == "__main__":
    # Test validator with sample data
    validator = HistoricalValidator()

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
        'cooling_time_s': 24.0,  # Slightly below historical
        'injection_pressure_bar': 900,  # Higher than historical
    }

    # Validate
    results = validator.validate_parameters(calculated, production_data)

    # Print results
    print("\n=== Validation Results ===\n")
    for param, result in results.items():
        print(f"{param}:")
        print(f"  Calculated: {result.calculated_value:.1f}")
        print(f"  Historical: {result.historical_mean:.1f} ± {result.historical_std:.1f}")
        print(f"  Deviation: {result.deviation_sigma:.2f}σ ({result.deviation_percent:.1f}%)")
        print(f"  Severity: {result.severity.value}")
        print(f"  Confidence: {result.confidence.value}")
        print(f"  Recommendation: {result.recommendation}")
        print()

    # Overall confidence
    overall, explanation = validator.get_overall_confidence(results)
    print(f"Overall: {overall.value} - {explanation}")
