"""
Data structures for Historical Project Intelligence (Phase 4)

This module defines all core data structures for learning from historical projects
and synthesizing recommendations based on similar past experiences.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from uuid import UUID
from datetime import datetime
from enum import Enum


class QualityStatus(str, Enum):
    """Project quality status classification."""
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    POOR = "poor"
    UNKNOWN = "unknown"


class InsightType(str, Enum):
    """Types of historical insights."""
    COMMON_DEFECT = "common_defect"
    SUCCESS_PATTERN = "success_pattern"
    BEST_PRACTICE = "best_practice"
    CYCLE_TIME_STATS = "cycle_time_stats"
    QUALITY_METRICS = "quality_metrics"
    LESSONS_LEARNED = "lessons_learned"


@dataclass
class ProjectFeatures:
    """
    Extracted features from a mold/process setup for similarity comparison.

    These features are used by the SimilarityScorer to find projects with
    similar characteristics. Each feature contributes to the overall
    similarity score with specific weights.
    """
    # Material characteristics (30% weight)
    material_family: str  # PP, ABS, PC, etc.
    material_grade: Optional[str] = None  # Specific grade like PP-H

    # Part geometry (30% weight combined)
    part_weight: float = 0.0  # grams
    wall_thickness_nominal: float = 0.0  # mm

    # Mold configuration (20% weight combined)
    cavity_count: int = 1
    runner_type: str = "cold"  # cold, hot
    gate_type: Optional[str] = None  # edge, pin, etc.

    # Machine characteristics (10% weight)
    machine_tonnage: float = 0.0  # tons
    machine_brand: Optional[str] = None

    # Application context (10% weight)
    industry: Optional[str] = None  # automotive, medical, consumer

    def __post_init__(self):
        """Validate feature values."""
        if self.part_weight < 0:
            raise ValueError("Part weight must be non-negative")
        if self.wall_thickness_nominal < 0:
            raise ValueError("Wall thickness must be non-negative")
        if self.cavity_count < 1:
            raise ValueError("Cavity count must be at least 1")
        if self.machine_tonnage < 0:
            raise ValueError("Machine tonnage must be non-negative")


@dataclass
class SimilarProject:
    """
    A similar project found by historical search with similarity score.

    Represents a past project that shares characteristics with the target
    project. The similarity_score indicates how closely it matches, and
    feature_scores break down the match by individual features.
    """
    # Identification
    project_id: UUID
    project_name: str
    mold_id: UUID
    mold_name: str

    # Similarity metrics
    similarity_score: float  # 0.0-1.0, composite weighted score
    feature_scores: Dict[str, float] = field(default_factory=dict)  # Individual feature scores

    # Project quality and performance
    quality_status: QualityStatus = QualityStatus.UNKNOWN
    cycle_time: Optional[float] = None  # seconds
    quality_score: Optional[float] = None  # 0-100

    # Process parameters (for synthesis)
    parameters: Dict[str, float] = field(default_factory=dict)

    # Metadata
    created_at: Optional[datetime] = None
    last_modified: Optional[datetime] = None
    notes: Optional[str] = None

    def __post_init__(self):
        """Validate similarity score."""
        if not 0.0 <= self.similarity_score <= 1.0:
            raise ValueError("Similarity score must be between 0.0 and 1.0")

    @property
    def quality_multiplier(self) -> float:
        """Get quality adjustment multiplier for parameter synthesis."""
        multipliers = {
            QualityStatus.GOOD: 1.0,
            QualityStatus.ACCEPTABLE: 0.9,
            QualityStatus.POOR: 0.7,
            QualityStatus.UNKNOWN: 0.8,
        }
        return multipliers[self.quality_status]

    @property
    def weighted_score(self) -> float:
        """Get similarity score adjusted for quality."""
        return self.similarity_score * self.quality_multiplier


@dataclass
class SynthesizedParameter:
    """
    A single process parameter synthesized from similar historical projects.

    Represents a recommended parameter value calculated as a weighted average
    of values from similar projects, with confidence scoring based on
    source agreement and data quality.
    """
    # Parameter identification
    parameter_name: str  # e.g., "injection_pressure"
    parameter_category: str  # process, mould, material, machine

    # Synthesized value
    synthesized_value: float
    unit: str  # bar, mm/s, °C, etc.

    # Confidence and quality metrics
    confidence: float  # 0.0-1.0
    source_count: int  # Number of similar projects used

    # Statistical properties
    value_range: Tuple[float, float]  # (min, max) from sources
    weighted_std: float  # Weighted standard deviation
    source_values: List[Tuple[float, float]] = field(default_factory=list)  # (value, weight) pairs

    # Safety validation
    safety_validated: bool = False
    safety_limits: Optional[Tuple[float, float]] = None  # (min_safe, max_safe)

    # Justification
    justification: str = ""

    def __post_init__(self):
        """Validate synthesized parameter."""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Confidence must be between 0.0 and 1.0")
        if self.source_count < 1:
            raise ValueError("Source count must be at least 1")
        if self.weighted_std < 0:
            raise ValueError("Standard deviation must be non-negative")

    @property
    def variance_ratio(self) -> float:
        """Calculate coefficient of variation (std/mean)."""
        if self.synthesized_value == 0:
            return 0.0
        return self.weighted_std / abs(self.synthesized_value)

    @property
    def is_consistent(self) -> bool:
        """Check if sources show low variance (CV < 15%)."""
        return self.variance_ratio < 0.15


@dataclass
class SynthesizedParameters:
    """
    Complete set of synthesized parameters for a new project.

    Contains all recommended startup parameters calculated from similar
    historical projects, with overall confidence and quality metrics.
    """
    # Synthesized parameters by category
    parameters: List[SynthesizedParameter] = field(default_factory=list)

    # Overall metrics
    overall_confidence: float = 0.0  # Weighted average of individual confidences
    total_sources: int = 0  # Total number of similar projects used

    # Target project context
    target_features: Optional[ProjectFeatures] = None
    similar_projects_count: int = 0

    # Quality indicators
    all_safety_validated: bool = False
    average_variance_ratio: float = 0.0

    # Metadata
    generated_at: datetime = field(default_factory=datetime.utcnow)

    def get_parameter(self, name: str) -> Optional[SynthesizedParameter]:
        """Get synthesized parameter by name."""
        for param in self.parameters:
            if param.parameter_name == name:
                return param
        return None

    def get_by_category(self, category: str) -> List[SynthesizedParameter]:
        """Get all parameters in a category."""
        return [p for p in self.parameters if p.parameter_category == category]

    @property
    def high_confidence_parameters(self) -> List[SynthesizedParameter]:
        """Get parameters with confidence >= 0.7."""
        return [p for p in self.parameters if p.confidence >= 0.7]

    @property
    def needs_review(self) -> bool:
        """Check if any parameters need manual review."""
        return (
            not self.all_safety_validated
            or self.overall_confidence < 0.6
            or self.similar_projects_count < 3
        )


@dataclass
class HistoricalInsight:
    """
    A single insight extracted from historical project analysis.

    Represents a pattern, trend, or lesson learned from analyzing
    similar past projects. Can be used to enhance recommendations
    with evidence-based guidance.
    """
    # Insight identification
    insight_type: InsightType
    title: str
    description: str

    # Supporting evidence
    frequency: int  # How many projects show this pattern
    success_rate: Optional[float] = None  # 0.0-1.0 for patterns with measurable outcomes

    # Context
    related_defect: Optional[str] = None  # Defect type if applicable
    related_parameter: Optional[str] = None  # Parameter if applicable

    # Quality indicators
    confidence: float = 0.5  # How confident we are in this insight
    source_project_ids: List[UUID] = field(default_factory=list)

    # Actionable guidance
    recommendation: Optional[str] = None
    warning: Optional[str] = None

    def __post_init__(self):
        """Validate insight."""
        if self.frequency < 1:
            raise ValueError("Frequency must be at least 1")
        if self.success_rate is not None and not 0.0 <= self.success_rate <= 1.0:
            raise ValueError("Success rate must be between 0.0 and 1.0")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Confidence must be between 0.0 and 1.0")


@dataclass
class HistoricalInsights:
    """
    Collection of insights from historical project analysis.

    Aggregates multiple insights extracted from similar projects,
    organized by type for easy access and presentation.
    """
    # Insight collections by type
    common_defects: List[HistoricalInsight] = field(default_factory=list)
    success_patterns: List[HistoricalInsight] = field(default_factory=list)
    best_practices: List[HistoricalInsight] = field(default_factory=list)
    lessons_learned: List[HistoricalInsight] = field(default_factory=list)

    # Statistical summaries
    cycle_time_stats: Optional[Dict[str, float]] = None  # avg, min, max, std
    quality_metrics: Optional[Dict[str, float]] = None  # avg_score, success_rate, etc.

    # Source information
    analyzed_projects_count: int = 0
    analysis_timestamp: datetime = field(default_factory=datetime.utcnow)

    @property
    def all_insights(self) -> List[HistoricalInsight]:
        """Get all insights across all categories."""
        return (
            self.common_defects
            + self.success_patterns
            + self.best_practices
            + self.lessons_learned
        )

    @property
    def high_confidence_insights(self) -> List[HistoricalInsight]:
        """Get insights with confidence >= 0.7."""
        return [insight for insight in self.all_insights if insight.confidence >= 0.7]

    def get_insights_for_defect(self, defect_type: str) -> List[HistoricalInsight]:
        """Get all insights related to a specific defect type."""
        return [
            insight for insight in self.all_insights
            if insight.related_defect == defect_type
        ]

    def get_insights_for_parameter(self, parameter_name: str) -> List[HistoricalInsight]:
        """Get all insights related to a specific parameter."""
        return [
            insight for insight in self.all_insights
            if insight.related_parameter == parameter_name
        ]

    @property
    def has_useful_insights(self) -> bool:
        """Check if there are any actionable insights."""
        return len(self.all_insights) > 0
