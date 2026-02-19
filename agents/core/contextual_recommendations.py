"""
Contextual Recommendation Generator for ARGUS Demo
Generates specific, justifiable recommendations for defect troubleshooting.

Integrates:
1. Decision trees (FC01-FC22) for priority solutions
2. RAG system for theoretical knowledge
3. Current process parameters for context
4. Mold safety constraints for validation
5. Historical project intelligence (Phase 4) - OPTIONAL

Phase 3 implementation for Demo Scenario 1 Step 2.
Phase 4 integration: Enhanced with historical data when available.
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from argus.calculations.defect_decision_trees import (
    ExtendedDefectType,
    get_defect_info,
    get_priority_solutions_for_defect,
    PrioritySolution,
    DefectInfo,
    NAME_PL_TO_DEFECT,
)
from argus.rag.agentic_rag import AgenticRAGPipeline, AgentResult
from argus.db.models import ProcessSetup
from argus.agents.mold_safety_validator import MoldSafetyValidator

# Phase 4 imports (optional)
try:
    from argus.agents.historical_intelligence import (
        HistoricalProjectSearcher,
        HistoricalInsightsGenerator,
        HistoricalInsights,
    )
    PHASE4_AVAILABLE = True
except ImportError:
    PHASE4_AVAILABLE = False
    HistoricalProjectSearcher = None
    HistoricalInsightsGenerator = None
    HistoricalInsights = None

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMS
# =============================================================================

class RecommendationPriority(str, Enum):
    """Priority level for recommendations."""
    CRITICAL = "critical"  # Must fix immediately
    HIGH = "high"          # Should fix soon
    MEDIUM = "medium"      # Consider fixing
    LOW = "low"            # Optional improvement


class ParameterAction(str, Enum):
    """Type of parameter change."""
    INCREASE = "increase"
    DECREASE = "decrease"
    OPTIMIZE = "optimize"
    MAINTAIN = "maintain"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class ParameterRecommendation:
    """Single parameter recommendation."""
    parameter: str                     # e.g., "Ciśnienie docisku"
    current_value: float | str         # Current setting
    suggested_value: float | str       # Suggested setting
    unit: Optional[str] = None         # e.g., "bar", "°C", "mm/s"

    action: ParameterAction = ParameterAction.OPTIMIZE
    priority: RecommendationPriority = RecommendationPriority.MEDIUM

    # Justification
    justification: str = ""            # Why this change helps
    source: str = ""                   # decision_tree | rag | hybrid

    # Validation
    safety_validated: bool = False     # Passed safety check
    safety_warning: Optional[str] = None

    # Confidence
    confidence: float = 0.7            # 0.0-1.0

    # Additional context
    expected_impact: Optional[str] = None
    side_effects: Optional[str] = None


@dataclass
class RecommendationSet:
    """Complete set of recommendations for a defect."""
    defect_type: ExtendedDefectType
    defect_name_pl: str
    defect_info: DefectInfo

    # Analysis summary
    analysis_summary: str = ""

    # Recommendations
    recommendations: List[ParameterRecommendation] = field(default_factory=list)

    # Sources used
    sources: Dict[str, Any] = field(default_factory=dict)

    # Safety warnings
    safety_warnings: List[str] = field(default_factory=list)

    # Additional notes
    additional_notes: List[str] = field(default_factory=list)

    # Overall confidence
    overall_confidence: float = 0.0


# =============================================================================
# MAIN GENERATOR
# =============================================================================

class ContextualRecommendationGenerator:
    """
    Generates contextual recommendations for injection molding defects.

    Workflow:
    1. Identify defect type from Polish name
    2. Get priority solutions from decision tree
    3. Query RAG for theoretical knowledge
    4. Extract current parameters from ProcessSetup
    4.5. Query historical projects (Phase 4 - optional)
    5. Generate specific recommendations with justification
    6. Validate against mold safety limits
    7. Return structured recommendations

    Phase 4 Enhancement:
    - When historical_searcher is provided, searches for similar projects with same defect
    - Extracts insights and success patterns
    - Boosts confidence based on historical evidence
    - Enriches justifications with case counts and success rates
    """

    def __init__(
        self,
        rag_pipeline: Optional[AgenticRAGPipeline] = None,
        historical_searcher: Optional['HistoricalProjectSearcher'] = None,
        insights_generator: Optional['HistoricalInsightsGenerator'] = None,
    ):
        """
        Initialize generator with optional components.

        Args:
            rag_pipeline: Optional RAG pipeline for theoretical knowledge
            historical_searcher: Optional Phase 4 historical project searcher
            insights_generator: Optional Phase 4 insights generator

        Note:
            Phase 3 works fully without Phase 4 components (backward compatible).
            When Phase 4 components provided, recommendations are enhanced with
            historical evidence.
        """
        self.rag_pipeline = rag_pipeline
        self.historical_searcher = historical_searcher
        self.insights_generator = insights_generator
        self.safety_validator = MoldSafetyValidator()

        phase4_status = "with Phase 4" if historical_searcher else "Phase 3 only"
        logger.info(f"ContextualRecommendationGenerator initialized ({phase4_status})")

    async def generate_recommendations(
        self,
        defect_name_pl: str,
        current_card: ProcessSetup,
        max_recommendations: int = 5
    ) -> RecommendationSet:
        """
        Generate contextual recommendations for a defect.

        Args:
            defect_name_pl: Polish defect name (e.g., "przypalenia")
            current_card: Current process card with parameters
            max_recommendations: Maximum number of recommendations

        Returns:
            RecommendationSet with prioritized recommendations
        """
        logger.info(f"Generating recommendations for defect: {defect_name_pl}")

        # 1. Identify defect type
        defect_type = self._identify_defect_type(defect_name_pl)
        if not defect_type:
            logger.warning(f"Unknown defect type: {defect_name_pl}")
            return self._create_empty_result(defect_name_pl)

        # 2. Get defect info
        defect_info = get_defect_info(defect_type)
        if not defect_info:
            logger.warning(f"No defect info for: {defect_type}")
            return self._create_empty_result(defect_name_pl)

        # 3. Get priority solutions from decision tree
        priority_solutions = get_priority_solutions_for_defect(defect_type)

        # 4. Query RAG for knowledge (if available)
        rag_knowledge = None
        if self.rag_pipeline:
            rag_knowledge = await self._query_rag_knowledge(
                defect_type, defect_info, current_card
            )

        # 4.5. Query historical projects (Phase 4 - if available)
        historical_insights = None
        similar_projects_count = 0

        if self.historical_searcher and self.insights_generator:
            try:
                historical_insights, similar_projects_count = await self._query_historical_projects(
                    defect_type=defect_type,
                    current_card=current_card,
                )
                logger.info(f"Phase 4: Found {similar_projects_count} similar projects with defect")
            except Exception as e:
                logger.warning(f"Phase 4 historical query failed: {e}")
                historical_insights = None
                similar_projects_count = 0

        # 5. Extract current parameters
        current_params = self._extract_current_parameters(current_card)

        # 6. Generate specific recommendations
        recommendations = self._generate_specific_recommendations(
            defect_type,
            defect_info,
            priority_solutions,
            current_params,
            rag_knowledge,
            historical_insights,  # NEW: Phase 4 insights
            max_recommendations
        )

        # 6.5. Validate recommendations against safety limits
        validation_result = await self.safety_validator.validate_recommendations(
            recommendations,
            current_card
        )

        # Update recommendations with validation results
        validated_recommendations = validation_result["validated_recommendations"]
        safety_warnings = validation_result["critical_warnings"] + validation_result["general_warnings"]

        # Log validation summary
        summary = validation_result["validation_summary"]
        logger.info(
            f"Safety validation: {summary['safe']}/{summary['total_validated']} safe, "
            f"{summary['warnings']} warnings, {summary['critical']} critical"
        )

        # 7. Calculate historical confidence boost (Phase 4)
        historical_boost = 0.0
        if historical_insights and historical_insights.has_useful_insights:
            historical_boost = self._calculate_historical_confidence_boost(
                validated_recommendations,
                historical_insights
            )
            logger.info(f"Phase 4: Historical confidence boost = +{historical_boost:.1%}")

        # 8. Create result
        result = RecommendationSet(
            defect_type=defect_type,
            defect_name_pl=defect_name_pl,
            defect_info=defect_info,
            analysis_summary=self._create_analysis_summary(
                defect_info, priority_solutions, rag_knowledge, historical_insights
            ),
            recommendations=validated_recommendations,
            sources={
                "rag_used": rag_knowledge is not None,
                "decision_tree_id": defect_info.flowchart_id,
                "similar_cases": similar_projects_count,  # PHASE 4: Actual count
                "historical_confidence_boost": historical_boost,  # PHASE 4: Boost value
                "safety_validation": validation_result["validation_summary"]
            },
            safety_warnings=safety_warnings,
            overall_confidence=self._calculate_overall_confidence(validated_recommendations)
        )

        logger.info(f"Generated {len(recommendations)} recommendations")
        return result

    def _identify_defect_type(self, defect_name_pl: str) -> Optional[ExtendedDefectType]:
        """Identify defect type from Polish name."""
        defect_name_lower = defect_name_pl.lower().strip()

        # Direct lookup
        if defect_name_lower in NAME_PL_TO_DEFECT:
            return NAME_PL_TO_DEFECT[defect_name_lower]

        # Fuzzy matching (contains)
        for key, defect_type in NAME_PL_TO_DEFECT.items():
            if key in defect_name_lower or defect_name_lower in key:
                return defect_type

        return None

    async def _query_rag_knowledge(
        self,
        defect_type: ExtendedDefectType,
        defect_info: DefectInfo,
        current_card: ProcessSetup
    ) -> Optional[AgentResult]:
        """Query RAG for theoretical knowledge about defect."""
        try:
            query = f"Jak rozwiązać problem {defect_info.name_pl} w procesie wtryskiwania? "
            query += f"Materiał: {current_card.material}, "
            query += f"maszyna: {current_card.machine}."

            result = await self.rag_pipeline.process(
                query=query,
                intent="troubleshooting",
                max_iterations=3,
                min_confidence=0.5
            )

            return result
        except Exception as e:
            logger.error(f"RAG query failed: {e}")
            return None

    async def _query_historical_projects(
        self,
        defect_type: ExtendedDefectType,
        current_card: ProcessSetup,
    ) -> Tuple[Optional['HistoricalInsights'], int]:
        """
        Query historical projects with same defect (Phase 4).

        Args:
            defect_type: Defect type to search for
            current_card: Current process card

        Returns:
            Tuple of (HistoricalInsights, similar_projects_count)
        """
        if not self.historical_searcher or not self.insights_generator:
            return None, 0

        try:
            # Extract features from current card
            target_features = self.historical_searcher.scorer.extract_features(
                current_card.mold,
                current_card
            )

            # Search for similar projects with this defect
            similar_projects = await self.historical_searcher.find_similar_with_defect(
                target_features=target_features,
                defect_type=defect_type.value,  # Convert enum to string
                min_similarity=0.6,
                limit=10,
            )

            if not similar_projects:
                logger.info("Phase 4: No similar projects found with this defect")
                return None, 0

            # Generate insights from similar projects
            insights = self.insights_generator.analyze_defect_solutions(
                similar_projects=similar_projects,
                defect_type=defect_type.value,
            )

            return insights, len(similar_projects)

        except Exception as e:
            logger.error(f"Phase 4 historical query failed: {e}", exc_info=True)
            return None, 0

    def _calculate_historical_confidence_boost(
        self,
        recommendations: List[ParameterRecommendation],
        insights: 'HistoricalInsights',
    ) -> float:
        """
        Calculate confidence boost from historical evidence (Phase 4).

        Boost range: 0.0-0.2 based on:
        - Number of similar cases (0-0.10)
        - Success rate of resolutions (0-0.10)

        Args:
            recommendations: Current recommendations
            insights: Historical insights

        Returns:
            Boost value from 0.0 to 0.2
        """
        if not insights or not insights.has_useful_insights:
            return 0.0

        boost = 0.0

        # Bonus for number of cases
        case_count = insights.analyzed_projects_count
        if case_count >= 10:
            boost += 0.10
        elif case_count >= 5:
            boost += 0.07
        elif case_count >= 3:
            boost += 0.05
        elif case_count >= 1:
            boost += 0.02

        # Bonus for success rate
        if insights.common_defects:
            defect_insight = insights.common_defects[0]
            if defect_insight.success_rate is not None:
                if defect_insight.success_rate >= 0.8:
                    boost += 0.10
                elif defect_insight.success_rate >= 0.6:
                    boost += 0.07
                elif defect_insight.success_rate >= 0.4:
                    boost += 0.05
                else:
                    boost += 0.02

        return min(0.2, boost)  # Cap at 0.2

    def _extract_current_parameters(self, card: ProcessSetup) -> Dict[str, Any]:
        """Extract current parameters from process card."""
        params = {}

        # Injection parameters
        if card.injection_pressure is not None:
            params["injection_pressure"] = card.injection_pressure
        if card.injection_speed is not None:
            params["injection_speed"] = card.injection_speed
        if card.injection_time is not None:
            params["injection_time"] = card.injection_time

        # Holding parameters
        if card.holding_pressure is not None:
            params["holding_pressure"] = card.holding_pressure
        if card.holding_time is not None:
            params["holding_time"] = card.holding_time

        # Temperature parameters
        if card.mold_temp is not None:
            params["mold_temp"] = card.mold_temp
        if card.melt_temp is not None:
            params["melt_temp"] = card.melt_temp
        if card.barrel_temps:
            params["barrel_temps"] = card.barrel_temps

        # Cooling and cycle
        if card.cooling_time is not None:
            params["cooling_time"] = card.cooling_time
        if card.cycle_time is not None:
            params["cycle_time"] = card.cycle_time

        # Machine info
        if card.machine_brand:
            params["machine_brand"] = card.machine_brand
        if card.machine_model:
            params["machine_model"] = card.machine_model
        if card.machine_tonnage:
            params["machine_tonnage"] = card.machine_tonnage

        return params

    def _generate_specific_recommendations(
        self,
        defect_type: ExtendedDefectType,
        defect_info: DefectInfo,
        priority_solutions: List[PrioritySolution],
        current_params: Dict[str, Any],
        rag_knowledge: Optional[AgentResult],
        historical_insights: Optional['HistoricalInsights'],
        max_recommendations: int
    ) -> List[ParameterRecommendation]:
        """
        Generate specific parameter recommendations.

        Phase 4 Enhancement:
        - When historical_insights provided, enriches justifications with evidence
        - Boosts confidence based on historical success rate
        - Updates source to indicate hybrid+historical
        """
        recommendations = []

        # Map priority solutions to specific parameters
        for solution in priority_solutions[:max_recommendations]:
            rec = self._solution_to_recommendation(
                solution, current_params, defect_info, rag_knowledge
            )
            if rec:
                recommendations.append(rec)

        # Phase 4: Enrich with historical evidence
        if historical_insights and historical_insights.has_useful_insights:
            recommendations = self._enrich_with_historical_evidence(
                recommendations, historical_insights
            )

        return recommendations

    def _solution_to_recommendation(
        self,
        solution: PrioritySolution,
        current_params: Dict[str, Any],
        defect_info: DefectInfo,
        rag_knowledge: Optional[AgentResult]
    ) -> Optional[ParameterRecommendation]:
        """Convert PrioritySolution to specific ParameterRecommendation."""

        # Parse action to extract parameter and direction
        action_lower = solution.action.lower()

        # Example mapping for common actions
        if "ciśnienie docisku" in action_lower or "holding pressure" in action_lower:
            return self._create_holding_pressure_recommendation(
                solution, current_params, defect_info, rag_knowledge
            )

        elif "temp" in action_lower and "forma" in action_lower:
            return self._create_mold_temp_recommendation(
                solution, current_params, defect_info, rag_knowledge
            )

        elif "prędkość wtrysku" in action_lower or "injection speed" in action_lower:
            return self._create_injection_speed_recommendation(
                solution, current_params, defect_info, rag_knowledge
            )

        elif "czas chłodzenia" in action_lower or "cooling time" in action_lower:
            return self._create_cooling_time_recommendation(
                solution, current_params, defect_info, rag_knowledge
            )

        # Fallback: Generic recommendation
        return self._create_generic_recommendation(solution, current_params)

    def _create_holding_pressure_recommendation(
        self,
        solution: PrioritySolution,
        current_params: Dict[str, Any],
        defect_info: DefectInfo,
        rag_knowledge: Optional[AgentResult]
    ) -> ParameterRecommendation:
        """Create specific holding pressure recommendation."""
        current_value = current_params.get("holding_pressure", 0)

        # Determine action from solution
        if "zwiększ" in solution.action.lower():
            action = ParameterAction.INCREASE
            suggested_value = current_value * 1.1  # +10%
        elif "zmniejsz" in solution.action.lower():
            action = ParameterAction.DECREASE
            suggested_value = current_value * 0.9  # -10%
        else:
            action = ParameterAction.OPTIMIZE
            suggested_value = current_value * 1.05  # +5%

        # Build justification
        justification = f"{solution.action}. "
        if rag_knowledge and rag_knowledge.answer:
            justification += f"Baza wiedzy potwierdza: {rag_knowledge.answer[:200]}... "
        justification += f"Obszar: {solution.area}. Skuteczność: {solution.effectiveness}/3."

        return ParameterRecommendation(
            parameter="Ciśnienie docisku",
            current_value=current_value,
            suggested_value=round(suggested_value, 1),
            unit="bar",
            action=action,
            priority=self._priority_to_enum(solution.priority),
            justification=justification,
            source="hybrid" if rag_knowledge else "decision_tree",
            confidence=0.85 if rag_knowledge else 0.75,
            expected_impact=f"Zmniejszenie wady {defect_info.name_pl}",
            side_effects=solution.side_effects if solution.side_effects != "-" else None
        )

    def _create_mold_temp_recommendation(
        self,
        solution: PrioritySolution,
        current_params: Dict[str, Any],
        defect_info: DefectInfo,
        rag_knowledge: Optional[AgentResult]
    ) -> ParameterRecommendation:
        """Create mold temperature recommendation."""
        current_value = current_params.get("mold_temp", 80)

        if "zwiększ" in solution.action.lower():
            action = ParameterAction.INCREASE
            suggested_value = current_value + 5  # +5°C
        elif "zmniejsz" in solution.action.lower():
            action = ParameterAction.DECREASE
            suggested_value = current_value - 5  # -5°C
        else:
            action = ParameterAction.OPTIMIZE
            suggested_value = current_value + 3  # +3°C

        justification = f"{solution.action}. Obszar: {solution.area}."

        return ParameterRecommendation(
            parameter="Temperatura formy",
            current_value=current_value,
            suggested_value=suggested_value,
            unit="°C",
            action=action,
            priority=self._priority_to_enum(solution.priority),
            justification=justification,
            source="decision_tree",
            confidence=0.8,
        )

    def _create_injection_speed_recommendation(
        self,
        solution: PrioritySolution,
        current_params: Dict[str, Any],
        defect_info: DefectInfo,
        rag_knowledge: Optional[AgentResult]
    ) -> ParameterRecommendation:
        """Create injection speed recommendation."""
        current_value = current_params.get("injection_speed", 50)

        if "zwiększ" in solution.action.lower():
            suggested_value = current_value * 1.15
        elif "zmniejsz" in solution.action.lower():
            suggested_value = current_value * 0.85
        else:
            suggested_value = current_value * 1.05

        return ParameterRecommendation(
            parameter="Prędkość wtrysku",
            current_value=current_value,
            suggested_value=round(suggested_value, 1),
            unit="mm/s",
            action=ParameterAction.OPTIMIZE,
            priority=self._priority_to_enum(solution.priority),
            justification=solution.action,
            source="decision_tree",
            confidence=0.75,
        )

    def _create_cooling_time_recommendation(
        self,
        solution: PrioritySolution,
        current_params: Dict[str, Any],
        defect_info: DefectInfo,
        rag_knowledge: Optional[AgentResult]
    ) -> ParameterRecommendation:
        """Create cooling time recommendation."""
        current_value = current_params.get("cooling_time", 20)

        if "zwiększ" in solution.action.lower():
            suggested_value = current_value + 2
        elif "zmniejsz" in solution.action.lower():
            suggested_value = current_value - 2
        else:
            suggested_value = current_value + 1

        return ParameterRecommendation(
            parameter="Czas chłodzenia",
            current_value=current_value,
            suggested_value=suggested_value,
            unit="s",
            action=ParameterAction.OPTIMIZE,
            priority=self._priority_to_enum(solution.priority),
            justification=solution.action,
            source="decision_tree",
            confidence=0.8,
        )

    def _create_generic_recommendation(
        self,
        solution: PrioritySolution,
        current_params: Dict[str, Any]
    ) -> ParameterRecommendation:
        """Create generic recommendation when specific mapping not available."""
        return ParameterRecommendation(
            parameter=solution.area,
            current_value="Current",
            suggested_value="Adjust as recommended",
            action=ParameterAction.OPTIMIZE,
            priority=self._priority_to_enum(solution.priority),
            justification=solution.action,
            source="decision_tree",
            confidence=0.6,
            expected_impact=f"Skuteczność: {solution.effectiveness}/3"
        )

    def _priority_to_enum(self, priority: int) -> RecommendationPriority:
        """Convert priority number to enum."""
        if priority == 1:
            return RecommendationPriority.CRITICAL
        elif priority == 2:
            return RecommendationPriority.HIGH
        elif priority == 3:
            return RecommendationPriority.MEDIUM
        else:
            return RecommendationPriority.LOW

    def _enrich_with_historical_evidence(
        self,
        recommendations: List[ParameterRecommendation],
        insights: 'HistoricalInsights'
    ) -> List[ParameterRecommendation]:
        """
        Enrich recommendations with historical evidence (Phase 4).

        Adds:
        - Historical evidence to justifications
        - Confidence boost based on success rates
        - Source update to "hybrid+historical"

        Args:
            recommendations: Current recommendations
            insights: Historical insights from similar projects

        Returns:
            Enriched recommendations
        """
        if not insights or not insights.has_useful_insights:
            return recommendations

        enriched = []

        for rec in recommendations:
            # Start with copy of recommendation
            enriched_rec = rec

            # Check if we have relevant historical evidence
            relevant_evidence = []

            # Evidence from common defects
            for defect_insight in insights.common_defects:
                if defect_insight.success_rate is not None and defect_insight.success_rate > 0.5:
                    relevant_evidence.append(
                        f"Podobne projekty (n={defect_insight.frequency}) "
                        f"rozwiązały ten defekt w {defect_insight.success_rate:.0%} przypadków."
                    )

            # Evidence from success patterns
            for pattern in insights.success_patterns:
                if pattern.recommendation:
                    relevant_evidence.append(
                        f"{pattern.title}: {pattern.recommendation}"
                    )

            # If we have evidence, enrich the recommendation
            if relevant_evidence:
                # Append historical evidence to justification
                evidence_text = " ".join(relevant_evidence)
                new_justification = f"{rec.justification} {evidence_text}"

                # Calculate confidence boost from success rate
                confidence_boost = 0.0
                if insights.common_defects:
                    defect_insight = insights.common_defects[0]
                    if defect_insight.success_rate is not None:
                        if defect_insight.success_rate >= 0.8:
                            confidence_boost = 0.10
                        elif defect_insight.success_rate >= 0.6:
                            confidence_boost = 0.05

                # Create enriched recommendation
                enriched_rec = ParameterRecommendation(
                    parameter=rec.parameter,
                    current_value=rec.current_value,
                    suggested_value=rec.suggested_value,
                    unit=rec.unit,
                    action=rec.action,
                    priority=rec.priority,
                    justification=new_justification,
                    source="hybrid+historical",  # Updated source
                    confidence=min(1.0, rec.confidence + confidence_boost),  # Boosted confidence
                    expected_impact=rec.expected_impact,
                    side_effects=rec.side_effects,
                )

            enriched.append(enriched_rec)

        logger.info(f"Phase 4: Enriched {len(enriched)} recommendations with historical evidence")
        return enriched

    def _create_analysis_summary(
        self,
        defect_info: DefectInfo,
        priority_solutions: List[PrioritySolution],
        rag_knowledge: Optional[AgentResult],
        historical_insights: Optional['HistoricalInsights'] = None
    ) -> str:
        """
        Create analysis summary text.

        Phase 4 Enhancement:
        - Includes historical evidence when available
        - Shows count of similar cases and success rates
        """
        summary = f"Analiza wady: {defect_info.name_pl}. "
        summary += f"Przyczyna fizyczna: {defect_info.physical_cause}. "
        summary += f"Znaleziono {len(priority_solutions)} priorytetowych rozwiązań z drzewa decyzyjnego {defect_info.flowchart_id}."

        if rag_knowledge and rag_knowledge.confidence_score > 0.5:
            summary += f" Baza wiedzy potwierdza zalecenia (pewność: {int(rag_knowledge.confidence_score * 100)}%)."

        # Phase 4: Add historical evidence summary
        if historical_insights and historical_insights.has_useful_insights:
            summary += f" Analiza {historical_insights.analyzed_projects_count} podobnych projektów: "

            # Add defect insights
            if historical_insights.common_defects:
                defect_insight = historical_insights.common_defects[0]
                if defect_insight.success_rate is not None:
                    summary += f"wskaźnik rozwiązania {defect_insight.success_rate:.0%}."
                if defect_insight.recommendation:
                    summary += f" {defect_insight.recommendation}"

            # Add success patterns count
            if historical_insights.success_patterns:
                summary += f" Wykryto {len(historical_insights.success_patterns)} wzorców sukcesu."

        return summary

    def _calculate_overall_confidence(self, recommendations: List[ParameterRecommendation]) -> float:
        """Calculate overall confidence from recommendations."""
        if not recommendations:
            return 0.0

        total = sum(r.confidence for r in recommendations)
        return total / len(recommendations)

    def _create_empty_result(self, defect_name_pl: str) -> RecommendationSet:
        """Create empty result for unknown defect."""
        return RecommendationSet(
            defect_type=ExtendedDefectType.BURNT_STREAKS,  # Fallback
            defect_name_pl=defect_name_pl,
            defect_info=None,
            analysis_summary="Nie rozpoznano typu wady.",
            recommendations=[],
            sources={"rag_used": False, "decision_tree_id": None},
            overall_confidence=0.0
        )
