"""
Historical Project Intelligence Module

Implements learning from past similar projects to provide:
- Data-driven startup parameters
- Enhanced contextual recommendations
- Similar project analysis
- Parameter synthesis from historical data
"""

from .data_structures import (
    ProjectFeatures,
    SimilarProject,
    SynthesizedParameter,
    SynthesizedParameters,
    HistoricalInsight,
    HistoricalInsights,
    QualityStatus,
    InsightType,
)
from .similarity_scorer import SimilarityScorer
from .historical_searcher import HistoricalProjectSearcher
from .parameter_synthesizer import ParameterSynthesizer
from .insights_generator import HistoricalInsightsGenerator

__all__ = [
    # Data structures
    "ProjectFeatures",
    "SimilarProject",
    "SynthesizedParameter",
    "SynthesizedParameters",
    "HistoricalInsight",
    "HistoricalInsights",
    "QualityStatus",
    "InsightType",
    # Core components
    "SimilarityScorer",
    "HistoricalProjectSearcher",
    "ParameterSynthesizer",
    "HistoricalInsightsGenerator",
]
