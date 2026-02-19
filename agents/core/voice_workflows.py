"""
Voice Command Workflows - Specialized handlers for demo scenarios

Each workflow handles a specific voice command intent and generates
appropriate responses with artifacts for the demo interface.
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from argus.db.models import ProcessSetup, Mold, Company
from argus.agents.voice_command_classifier import VoiceCommand, CommandIntent
from argus.agents.contextual_recommendations import (
    ContextualRecommendationGenerator,
    RecommendationSet,
    ParameterRecommendation,
    RecommendationPriority,
    ParameterAction
)
from argus.rag.agentic_rag import AgenticRAGPipeline

# Phase 4 imports (optional)
try:
    from argus.agents.historical_intelligence import (
        HistoricalProjectSearcher,
        HistoricalInsightsGenerator,
        ParameterSynthesizer,
        ProjectFeatures,
        SynthesizedParameters,
    )
    PHASE4_AVAILABLE = True
except ImportError:
    PHASE4_AVAILABLE = False
    HistoricalProjectSearcher = None
    HistoricalInsightsGenerator = None
    ParameterSynthesizer = None
    ProjectFeatures = None
    SynthesizedParameters = None

# Fallback to theoretical calculations
from argus.calculations.startup_parameters import (
    get_startup_parameters,
    StartupParameters,
    SurfaceRequirement,
    PartComplexity,
)


@dataclass
class WorkflowResult:
    """Result from voice command workflow execution"""
    text_response: str
    artifact: Optional[Dict[str, Any]] = None
    follow_up_questions: List[str] = None
    tool_calls: List[Dict[str, Any]] = None
    success: bool = True
    error: Optional[str] = None

    def __post_init__(self):
        if self.follow_up_questions is None:
            self.follow_up_questions = []
        if self.tool_calls is None:
            self.tool_calls = []


class DisplayProcessSetupWorkflow:
    """
    Workflow: Display process card for a project

    Demo Scenario 1 - Step 1:
    User: "wyświetl mi kartę parametrów dla projektu GRAFORM"
    → Query process card from database
    → Convert to SetupCardArtifact format
    → Return with artifact for display
    """

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def execute(
        self,
        command: VoiceCommand,
        user_id: str,
        company_id: str
    ) -> WorkflowResult:
        """
        Execute display card workflow

        Args:
            command: Classified voice command with project_name entity
            user_id: Current user ID
            company_id: User's company ID

        Returns:
            WorkflowResult with process card artifact
        """
        project_name = command.project_name

        if not project_name:
            return WorkflowResult(
                text_response="Nie zrozumiałem nazwy projektu. Podaj nazwę projektu.",
                follow_up_questions=["Jakiego projektu kartę chcesz zobaczyć?"],
                success=False
            )

        # Query process card
        try:
            card = await self._find_process_card(project_name, company_id)

            if not card:
                return WorkflowResult(
                    text_response=f"Nie znalazłem karty procesu dla projektu {project_name}.",
                    follow_up_questions=[
                        f"Czy nazwa projektu to dokładnie '{project_name}'?",
                        "Możesz podać numer detalu lub nazwę formy?"
                    ],
                    success=False
                )

            # Convert to artifact
            artifact = self._convert_to_artifact(card)

            # Generate response text
            response_text = self._generate_response(card)

            return WorkflowResult(
                text_response=response_text,
                artifact=artifact,
                tool_calls=[{
                    "tool": "process_card_retrieval",
                    "card_id": str(card.id),
                    "project": card.project
                }],
                success=True
            )

        except Exception as e:
            return WorkflowResult(
                text_response=f"Wystąpił błąd podczas pobierania karty: {str(e)}",
                success=False,
                error=str(e)
            )

    async def _find_process_card(
        self,
        project_name: str,
        company_id: str
    ) -> Optional[ProcessSetup]:
        """
        Find process card by project name

        Search strategy:
        1. Exact match on project field
        2. Partial match on project field
        3. Match on part_number
        """
        # Exact match first
        stmt = (
            select(ProcessSetup)
            .where(ProcessSetup.company_id == company_id)
            .where(ProcessSetup.project.ilike(project_name))
            .where(ProcessSetup.status == "APPROVED")
            .order_by(ProcessSetup.updated_at.desc())
        )
        result = await self.db.execute(stmt)
        card = result.scalar_one_or_none()

        if card:
            return card

        # Partial match
        stmt = (
            select(ProcessSetup)
            .where(ProcessSetup.company_id == company_id)
            .where(ProcessSetup.project.ilike(f"%{project_name}%"))
            .where(ProcessSetup.status == "APPROVED")
            .order_by(ProcessSetup.updated_at.desc())
        )
        result = await self.db.execute(stmt)
        card = result.scalar_one_or_none()

        if card:
            return card

        # Part number match
        stmt = (
            select(ProcessSetup)
            .where(ProcessSetup.company_id == company_id)
            .where(ProcessSetup.part_number.ilike(f"%{project_name}%"))
            .where(ProcessSetup.status == "APPROVED")
            .order_by(ProcessSetup.updated_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    def _convert_to_artifact(self, card: ProcessSetup) -> Dict[str, Any]:
        """
        Convert ProcessSetup to SetupCardArtifact format

        Frontend expects:
        {
          type: 'setup_card',
          data: {
            project_name, part_number, material, machine,
            barrel_temps, mold_temp_fixed_c,
            injection_profile, holding_profile,
            cooling_time_s, cycle_time_s, part_weight_g,
            notes, warnings
          }
        }
        """
        # Extract barrel temperatures
        barrel_temps = []
        if card.barrel_temperatures:
            zones = [
                ("Strefa 1 (Zasypowa)", "zone1_hopper_c"),
                ("Strefa 2", "zone2_c"),
                ("Strefa 3", "zone3_c"),
                ("Dysza", "nozzle_c"),
            ]
            for zone_name, key in zones:
                if key in card.barrel_temperatures:
                    barrel_temps.append({
                        "zone": zone_name,
                        "temp_c": card.barrel_temperatures[key]
                    })

        # Extract injection profile
        injection_profile = []
        if card.injection_parameters and "filling_phases" in card.injection_parameters:
            for phase in card.injection_parameters["filling_phases"]:
                injection_profile.append({
                    "position_mm": phase.get("position_mm", 0),
                    "speed_mm_s": phase.get("speed_mm_s", 0)
                })

        # Extract holding profile
        holding_profile = []
        if card.injection_parameters and "holding_phases" in card.injection_parameters:
            for phase in card.injection_parameters["holding_phases"]:
                holding_profile.append({
                    "time_s": phase.get("time_s", 0),
                    "pressure_bar": phase.get("pressure_bar", 0)
                })

        # Extract cycle times
        cooling_time_s = 0
        cycle_time_s = 0
        if card.cycle_times:
            cooling_time_s = card.cycle_times.get("cooling_s", 0)
            cycle_time_s = card.cycle_times.get("total_cycle_s", 0)

        # Extract mold temp
        mold_temp = 0
        if card.mold_temperatures:
            # Try to get fixed/moving half average
            fixed = card.mold_temperatures.get("mold_fixed_half_c", 0)
            moving = card.mold_temperatures.get("mold_moving_half_c", 0)
            mold_temp = (fixed + moving) / 2 if (fixed or moving) else 0

        # Generate notes and warnings
        notes = []
        warnings = []

        if card.notes:
            notes.append(card.notes)

        # Check for critical parameters
        if card.injection_parameters:
            shot_size = card.injection_parameters.get("shot_size_mm", 0)
            cushion = card.injection_parameters.get("cushion_mm", 0)
            if cushion < 3:
                warnings.append(f"⚠ Poduszka materiału mała ({cushion}mm)")

        if card.clamping_force_kn:
            warnings.append(f"Siła zwarcia: {card.clamping_force_kn} kN")

        return {
            "type": "setup_card",
            "data": {
                "project_name": card.project or "",
                "part_number": card.part_number or "",
                "material": card.material or "",
                "machine": card.machine or "",
                "barrel_temps": barrel_temps,
                "mold_temp_fixed_c": mold_temp,
                "injection_profile": injection_profile,
                "holding_profile": holding_profile,
                "cooling_time_s": cooling_time_s,
                "cycle_time_s": cycle_time_s,
                "part_weight_g": card.part_weight_g or 0,
                "notes": notes,
                "warnings": warnings,
            }
        }

    def _generate_response(self, card: ProcessSetup) -> str:
        """Generate natural language response"""
        project = card.project or card.part_number

        response_parts = [
            f"Wyświetlam kartę procesu dla projektu {project}."
        ]

        # Add key info
        if card.material:
            response_parts.append(f"Materiał: {card.material}.")

        if card.machine:
            response_parts.append(f"Maszyna: {card.machine}.")

        if card.cycle_times:
            cycle = card.cycle_times.get("total_cycle_s", 0)
            if cycle:
                response_parts.append(f"Czas cyklu: {cycle} sekund.")

        response_parts.append(
            "Możesz teraz zgłosić problem lub zapytać o szczegóły."
        )

        return " ".join(response_parts)


class TroubleshootingWorkflow:
    """
    Workflow: Report defect and get contextual recommendations

    Demo Scenario 1 - Step 2:
    User: "mam problem z przypaleniami"
    → Analyze current process card parameters
    → Query RAG for defect knowledge
    → Query decision trees (FC06 for burn marks)
    → Generate SPECIFIC recommendations with justification
    → Include safety checks
    """

    def __init__(
        self,
        db_session: AsyncSession,
        rag_pipeline: Optional[AgenticRAGPipeline] = None
    ):
        self.db = db_session
        self.recommendation_generator = ContextualRecommendationGenerator(rag_pipeline)

    async def execute(
        self,
        command: VoiceCommand,
        user_id: str,
        company_id: str,
        current_card: Optional[ProcessSetup] = None
    ) -> WorkflowResult:
        """
        Execute troubleshooting workflow

        Args:
            command: Classified voice command with defect_type entity
            user_id: Current user ID
            company_id: User's company ID
            current_card: Currently displayed process card (for context)

        Returns:
            WorkflowResult with recommendations artifact
        """
        defect_type = command.defect_type

        if not defect_type:
            return WorkflowResult(
                text_response="Jaki dokładnie problem występuje na detalu?",
                follow_up_questions=[
                    "Opisz wadę - przypalenia, nacieki, wgłębienia?",
                    "Gdzie na detalu występuje problem?"
                ],
                success=False
            )

        if not current_card:
            return WorkflowResult(
                text_response="Najpierw wyświetl kartę procesu projektu, aby otrzymać kontekstowe rekomendacje.",
                follow_up_questions=["Jakiego projektu dotyczy problem?"],
                success=False
            )

        # Generate contextual recommendations using Phase 3 system
        try:
            recommendation_set = await self.recommendation_generator.generate_recommendations(
                defect_name_pl=defect_type,
                current_card=current_card,
                max_recommendations=5
            )

            return WorkflowResult(
                text_response=self._generate_response_from_recommendations(
                    recommendation_set,
                    current_card
                ),
                artifact=self._create_recommendations_artifact(
                    recommendation_set,
                    current_card
                ),
                tool_calls=[{
                    "tool": "contextual_recommendations",
                    "defect_type": defect_type,
                    "defect_code": recommendation_set.defect_type.value,
                    "card_id": str(current_card.id),
                    "recommendations_count": len(recommendation_set.recommendations)
                }],
                success=True
            )

        except Exception as e:
            return WorkflowResult(
                text_response=f"Wystąpił problem podczas analizy wady: {str(e)}",
                error=str(e),
                success=False
            )

    def _generate_response_from_recommendations(
        self,
        recommendation_set: RecommendationSet,
        card: ProcessSetup
    ) -> str:
        """Generate natural language response from recommendations."""
        defect_name = recommendation_set.defect_name_pl
        rec_count = len(recommendation_set.recommendations)
        
        # Count critical vs normal recommendations
        critical_count = sum(
            1 for r in recommendation_set.recommendations 
            if r.priority == RecommendationPriority.CRITICAL
        )
        
        # Build response
        response_parts = [
            f"Przeanalizowałem problem z {defect_name}."
        ]
        
        if rec_count > 0:
            response_parts.append(
                f"Znalazłem {rec_count} konkretne rekomendacje, "
                f"w tym {critical_count} priorytetowe."
            )
        
        # Add top recommendation preview
        if recommendation_set.recommendations:
            top_rec = recommendation_set.recommendations[0]
            response_parts.append(
                f"Najważniejsza zmiana: {top_rec.parameter} "
                f"z {top_rec.current_value} na {top_rec.suggested_value} {top_rec.unit or ''}."
            )
        
        # Add safety warnings if any
        if recommendation_set.safety_warnings:
            response_parts.append(
                f"Uwaga: {len(recommendation_set.safety_warnings)} ostrzeżenia bezpieczeństwa."
            )
        
        return " ".join(response_parts)

    def _create_recommendations_artifact(
        self,
        recommendation_set: RecommendationSet,
        card: ProcessSetup
    ) -> Dict[str, Any]:
        """Create artifact for RecommendationsArtifact frontend component."""

        # Convert recommendations to frontend format
        recommendations_data = []
        for rec in recommendation_set.recommendations:
            recommendations_data.append({
                "parameter": rec.parameter,
                "current_value": rec.current_value,
                "suggested_value": rec.suggested_value,
                "unit": rec.unit,
                "action": rec.action.value,
                "priority": rec.priority.value,
                "justification": rec.justification,
                "source": rec.source,
                "safety_validated": rec.safety_validated,
                "safety_warning": rec.safety_warning,
                "confidence": rec.confidence,
                "expected_impact": rec.expected_impact,
                "side_effects": rec.side_effects
            })

        return {
            "type": "recommendations",
            "data": {
                "defect_type": recommendation_set.defect_type.value,
                "defect_name_pl": recommendation_set.defect_name_pl,
                "defect_info": {
                    "name_pl": recommendation_set.defect_info.name_pl,
                    "name_en": recommendation_set.defect_info.name_en,
                    "flowchart_id": recommendation_set.defect_info.flowchart_id,
                    "category": recommendation_set.defect_info.category,
                    "symptoms": recommendation_set.defect_info.symptoms,
                    "physical_cause": recommendation_set.defect_info.physical_cause
                },
                "analysis_summary": recommendation_set.analysis_summary,
                "recommendations": recommendations_data,
                "safety_warnings": recommendation_set.safety_warnings,
                "additional_notes": recommendation_set.additional_notes,
                "overall_confidence": recommendation_set.overall_confidence,
                "sources": recommendation_set.sources,
                "card_context": {
                    "card_id": str(card.id),
                    "card_name": card.name,
                    "mold_name": card.mold.name if card.mold else "Unknown"
                }
            }
        }


class NewProjectStartupWorkflow:
    """
    Workflow: Generate startup parameters for new project using historical intelligence

    Demo Scenario 3 - New Project Setup:
    User: "potrzebuję parametrów startowych dla nowej formy"
    → Extract project specifications (material, weight, thickness)
    → Search similar historical projects (Phase 4)
    → Synthesize parameters from historical data
    → Fallback to theoretical calculations if insufficient data
    → Validate safety
    → Return startup parameters artifact
    """

    def __init__(
        self,
        db_session: AsyncSession,
        historical_searcher: Optional['HistoricalProjectSearcher'] = None,
        parameter_synthesizer: Optional['ParameterSynthesizer'] = None,
        insights_generator: Optional['HistoricalInsightsGenerator'] = None,
    ):
        """
        Initialize new project startup workflow.

        Args:
            db_session: Async database session
            historical_searcher: Optional Phase 4 historical searcher
            parameter_synthesizer: Optional Phase 4 parameter synthesizer
            insights_generator: Optional Phase 4 insights generator

        Note:
            Works without Phase 4 components - falls back to theoretical calculations.
        """
        self.db = db_session
        self.historical_searcher = historical_searcher
        self.parameter_synthesizer = parameter_synthesizer
        self.insights_generator = insights_generator

        phase4_status = "with Phase 4" if historical_searcher else "theoretical only"
        import logging
        logging.info(f"NewProjectStartupWorkflow initialized ({phase4_status})")

    async def execute(
        self,
        command: VoiceCommand,
        user_id: str,
        company_id: str,
        project_specs: Optional[Dict[str, Any]] = None
    ) -> WorkflowResult:
        """
        Execute new project startup workflow.

        Args:
            command: Classified voice command for startup parameters
            user_id: Current user ID
            company_id: User's company ID
            project_specs: Optional project specifications dict with:
                - material_family: str (e.g., "PP", "ABS")
                - part_weight: float (grams)
                - wall_thickness_nominal: float (mm)
                - num_cavities: int (optional)
                - flow_length: float (mm, optional)

        Returns:
            WorkflowResult with startup parameters artifact
        """
        # Extract specs from command or project_specs dict
        if not project_specs:
            return WorkflowResult(
                text_response="Potrzebuję specyfikacji projektu. Podaj materiał, wagę detalu i grubość ścianki.",
                follow_up_questions=[
                    "Jaki materiał?",
                    "Jaka waga detalu (w gramach)?",
                    "Jaka grubość ścianki (w mm)?"
                ],
                success=False
            )

        # Validate required specs
        required_fields = ["material_family", "part_weight", "wall_thickness_nominal"]
        missing = [f for f in required_fields if f not in project_specs]

        if missing:
            return WorkflowResult(
                text_response=f"Brakuje informacji: {', '.join(missing)}",
                follow_up_questions=[f"Podaj {f}?" for f in missing],
                success=False
            )

        try:
            # Try Phase 4 historical approach first
            if self.historical_searcher and self.parameter_synthesizer:
                result = await self._generate_from_historical(
                    project_specs, company_id
                )

                # If we got good historical results, use them
                if result and result.get("source") == "historical":
                    return result

            # Fallback to theoretical calculations
            return await self._generate_from_theoretical(project_specs)

        except Exception as e:
            import logging
            logging.error(f"Error in NewProjectStartupWorkflow: {e}", exc_info=True)
            return WorkflowResult(
                text_response=f"Wystąpił błąd podczas generowania parametrów: {str(e)}",
                error=str(e),
                success=False
            )

    async def _generate_from_historical(
        self,
        project_specs: Dict[str, Any],
        company_id: str
    ) -> Optional[WorkflowResult]:
        """
        Generate startup parameters from historical similar projects (Phase 4).

        Returns:
            WorkflowResult if successful, None if insufficient historical data
        """
        # Create target features for similarity search
        target_features = ProjectFeatures(
            material_family=project_specs["material_family"],
            part_weight=project_specs["part_weight"],
            wall_thickness_nominal=project_specs["wall_thickness_nominal"],
            cavity_count=project_specs.get("num_cavities", 1),
            machine_tonnage=0.0,  # Unknown for new project
            machine_brand=None,
            runner_type="cold",  # Assume cold runner by default
        )

        # Search for similar projects with good quality
        similar_projects = await self.historical_searcher.find_similar_projects(
            target_features=target_features,
            min_similarity=0.6,
            quality_filter="good",  # Only good quality projects
            limit=10,
        )

        # Need at least 3 similar projects for reliable synthesis
        if len(similar_projects) < 3:
            import logging
            logging.info(
                f"Phase 4: Only {len(similar_projects)} similar projects found. "
                f"Falling back to theoretical calculations."
            )
            return None  # Signal to use theoretical fallback

        # Synthesize parameters from similar projects
        parameter_names = [
            "injection_pressure",
            "injection_speed",
            "injection_time",
            "holding_pressure",
            "holding_time",
            "cooling_time",
            "mold_temp",
            "melt_temp",
            "cycle_time",
        ]

        synthesized = self.parameter_synthesizer.synthesize_parameters(
            similar_projects=similar_projects,
            target_features=target_features,
            parameter_names=parameter_names,
        )

        # Generate insights
        insights = None
        if self.insights_generator:
            insights = self.insights_generator.generate_insights(
                similar_projects=similar_projects,
                min_frequency=2,
                min_confidence=0.5,
            )

        # Create response text
        response_text = self._generate_historical_response(
            synthesized, insights, len(similar_projects)
        )

        # Create artifact
        artifact = self._create_startup_parameters_artifact(
            synthesized, source="historical", insights=insights
        )

        return WorkflowResult(
            text_response=response_text,
            artifact=artifact,
            tool_calls=[{
                "tool": "historical_parameter_synthesis",
                "similar_projects_count": len(similar_projects),
                "overall_confidence": synthesized.overall_confidence,
                "parameters_count": len(synthesized.parameters),
            }],
            success=True
        )

    async def _generate_from_theoretical(
        self,
        project_specs: Dict[str, Any]
    ) -> WorkflowResult:
        """
        Generate startup parameters using theoretical calculations (fallback).

        Uses argus.calculations.startup_parameters module.
        """
        # Map material_family to material_id format
        material_family = project_specs["material_family"]
        material_id = material_family  # Simple mapping for now

        # Get theoretical parameters
        startup_params = get_startup_parameters(
            material_id=material_id,
            wall_thickness_mm=project_specs["wall_thickness_nominal"],
            flow_length_mm=project_specs.get("flow_length", 100.0),
            surface_requirement=SurfaceRequirement.STANDARD,
            part_complexity=PartComplexity.MODERATE,
        )

        # Create response text
        response_text = (
            f"Wygenerowałem parametry startowe dla {material_family} "
            f"(grubość {project_specs['wall_thickness_nominal']}mm, "
            f"waga {project_specs['part_weight']}g) "
            f"na podstawie obliczeń teoretycznych. "
            f"Zalecam monitorowanie pierwszych cykli i dostosowanie parametrów."
        )

        # Create artifact
        artifact = self._create_theoretical_parameters_artifact(
            startup_params, project_specs
        )

        return WorkflowResult(
            text_response=response_text,
            artifact=artifact,
            tool_calls=[{
                "tool": "theoretical_parameter_calculation",
                "material": material_id,
                "wall_thickness": project_specs["wall_thickness_nominal"],
            }],
            success=True
        )

    def _generate_historical_response(
        self,
        synthesized: 'SynthesizedParameters',
        insights: Optional[Any],
        similar_count: int
    ) -> str:
        """Generate natural language response for historical synthesis."""
        parts = [
            f"Przeanalizowałem {similar_count} podobnych projektów "
            f"i wysyntetyzowałem parametry startowe."
        ]

        if synthesized.overall_confidence >= 0.8:
            parts.append(
                f"Wysoka pewność parametrów ({synthesized.overall_confidence:.0%}) "
                f"- dane oparte na udanych projektach."
            )
        elif synthesized.overall_confidence >= 0.6:
            parts.append(
                f"Średnia pewność ({synthesized.overall_confidence:.0%}) "
                f"- zalecam monitorowanie pierwszych cykli."
            )
        else:
            parts.append(
                f"Niska pewność ({synthesized.overall_confidence:.0%}) "
                f"- traktuj jako punkt startowy do optymalizacji."
            )

        if insights and insights.has_useful_insights:
            if insights.cycle_time_stats:
                avg_cycle = insights.cycle_time_stats["avg"]
                parts.append(
                    f"Podobne projekty osiągały średni czas cyklu {avg_cycle:.1f}s."
                )

        return " ".join(parts)

    def _create_startup_parameters_artifact(
        self,
        synthesized: 'SynthesizedParameters',
        source: str,
        insights: Optional[Any] = None
    ) -> Dict[str, Any]:
        """Create artifact for startup parameters (Phase 4 historical)."""
        parameters_data = []

        for param in synthesized.parameters:
            parameters_data.append({
                "parameter": param.parameter_name,
                "value": param.synthesized_value,
                "unit": param.unit,
                "confidence": param.confidence,
                "range": {
                    "min": param.value_range[0],
                    "max": param.value_range[1],
                },
                "justification": param.justification,
                "safety_validated": param.safety_validated,
            })

        return {
            "type": "startup_parameters",
            "data": {
                "source": source,
                "overall_confidence": synthesized.overall_confidence,
                "similar_projects_count": synthesized.similar_projects_count,
                "all_safety_validated": synthesized.all_safety_validated,
                "parameters": parameters_data,
                "insights_summary": self._format_insights_summary(insights) if insights else None,
            }
        }

    def _create_theoretical_parameters_artifact(
        self,
        startup_params: StartupParameters,
        project_specs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create artifact for theoretical startup parameters."""
        parameters_data = [
            {
                "parameter": "Temperatura stopu",
                "value": startup_params.melt_temp_c,
                "unit": "°C",
                "confidence": 0.7,
                "justification": "Obliczenia teoretyczne dla materiału"
            },
            {
                "parameter": "Temperatura formy",
                "value": startup_params.mold_temp_c,
                "unit": "°C",
                "confidence": 0.7,
                "justification": "Obliczenia teoretyczne"
            },
            {
                "parameter": "Ciśnienie wtrysku",
                "value": startup_params.injection_pressure_bar,
                "unit": "bar",
                "confidence": 0.6,
                "justification": "Estymacja na podstawie grubości ścianki"
            },
            {
                "parameter": "Prędkość wtrysku",
                "value": startup_params.injection_speed_mm_s,
                "unit": "mm/s",
                "confidence": 0.6,
                "justification": "Obliczenia teoretyczne"
            },
            {
                "parameter": "Czas wtrysku",
                "value": startup_params.injection_time_s,
                "unit": "s",
                "confidence": 0.6,
                "justification": "Estymacja"
            },
            {
                "parameter": "Ciśnienie docisku",
                "value": startup_params.holding_pressure_bar,
                "unit": "bar",
                "confidence": 0.6,
                "justification": "60-70% ciśnienia wtrysku"
            },
            {
                "parameter": "Czas docisku",
                "value": startup_params.holding_time_s,
                "unit": "s",
                "confidence": 0.6,
                "justification": "Obliczenia teoretyczne"
            },
            {
                "parameter": "Czas chłodzenia",
                "value": startup_params.cooling_time_s,
                "unit": "s",
                "confidence": 0.7,
                "justification": "Na podstawie grubości ścianki"
            },
            {
                "parameter": "Czas cyklu",
                "value": startup_params.cycle_time_s,
                "unit": "s",
                "confidence": 0.7,
                "justification": "Suma czasów faz procesu"
            },
        ]

        return {
            "type": "startup_parameters",
            "data": {
                "source": "theoretical",
                "overall_confidence": 0.65,
                "similar_projects_count": 0,
                "all_safety_validated": False,
                "parameters": parameters_data,
                "material": project_specs["material_family"],
                "wall_thickness": project_specs["wall_thickness_nominal"],
                "part_weight": project_specs["part_weight"],
                "notes": [
                    "Parametry wygenerowane na podstawie obliczeń teoretycznych.",
                    "Zalecane jest monitorowanie pierwszych cykli i dostosowanie.",
                    "W przypadku problemów, skonsultuj się z ekspertem technologiem."
                ]
            }
        }

    def _format_insights_summary(self, insights: Any) -> Dict[str, Any]:
        """Format historical insights for artifact."""
        summary = {
            "analyzed_projects": insights.analyzed_projects_count,
            "cycle_time_avg": None,
            "quality_metrics": None,
            "common_defects": [],
            "success_patterns": [],
        }

        if insights.cycle_time_stats:
            summary["cycle_time_avg"] = insights.cycle_time_stats["avg"]

        if insights.quality_metrics:
            summary["quality_metrics"] = {
                "good_rate": insights.quality_metrics["good_rate"],
                "acceptable_rate": insights.quality_metrics["acceptable_rate"],
            }

        for defect in insights.common_defects[:3]:  # Top 3
            summary["common_defects"].append({
                "type": defect.title,
                "frequency": defect.frequency,
            })

        for pattern in insights.success_patterns[:3]:  # Top 3
            summary["success_patterns"].append({
                "title": pattern.title,
                "description": pattern.description,
            })

        return summary


class NewProjectWorkflow:
    """
    Workflow: Voice-driven new project setup with streaming status (Phase 4.5)

    Demo Scenario - Voice WOW Effect:
    User: "uruchamiamy pierwsze próby dla detalu XYZ, wyszukaj podobne projekty"
    → Stream: "Przeszukuję bazę podobnych projektów..."
    → Agent uses find_similar_parts_with_history tool
    → Stream: "Znalazłem X podobnych projektów, analizuję najlepszy..."
    → Agent uses synthesize_startup_parameters tool
    → Stream: "Generuję parametry startowe..."
    → Return artifact with startup parameters + comparison table
    """

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def execute(
        self,
        command: VoiceCommand,
        user_id: str,
        company_id: str,
        status_callback: Optional[Any] = None
    ) -> WorkflowResult:
        """
        Execute new project workflow with streaming status updates.

        Args:
            command: Voice command with extracted entities
            user_id: Current user ID
            company_id: Company ID for multi-tenancy
            status_callback: Optional callback for streaming status (thinking, searching, etc.)

        Returns:
            WorkflowResult with startup parameters artifact
        """
        # Import agent tools here to avoid circular imports
        from argus.agents.historical_intelligence.agent_tools import (
            find_similar_parts_with_history,
            synthesize_startup_parameters,
        )

        # Extract project specs from command
        # Expected entities: part_description, volume_mm3, wall_thickness_mm, material_family
        part_description = command.entities.get("part_description", "nowy detal")
        volume_mm3 = command.entities.get("volume_mm3")
        wall_thickness_mm = command.entities.get("wall_thickness_mm")
        material_family = command.entities.get("material_family")

        # Validate required parameters
        if not all([volume_mm3, wall_thickness_mm, material_family]):
            return WorkflowResult(
                text_response="Potrzebuję więcej informacji. Podaj objętość detalu, grubość ścianki i rodzaj tworzywa.",
                follow_up_questions=[
                    "Jaka jest objętość detalu (w cm³)?",
                    "Jaka jest grubość ścianki (w mm)?",
                    "Jaki materiał (PP, PA, ABS, PC)?"
                ],
                success=False
            )

        try:
            # Step 1: Search for similar parts
            if status_callback:
                await status_callback("searching", "Przeszukuję bazę podobnych projektów...")

            similar_parts = await find_similar_parts_with_history(
                part_description=part_description,
                volume_mm3=volume_mm3,
                wall_thickness_mm=wall_thickness_mm,
                material_family=material_family,
                company_id=company_id,
                db_session=self.db,
                top_n=3,
                quality_weight=0.3
            )

            if not similar_parts:
                # No similar projects found - fallback to theoretical
                if status_callback:
                    await status_callback("analyzing", "Brak podobnych projektów. Obliczam parametry teoretycznie...")

                return await self._generate_theoretical_fallback(
                    material_family=material_family,
                    wall_thickness_mm=wall_thickness_mm,
                    volume_mm3=volume_mm3,
                    part_description=part_description
                )

            # Step 2: Synthesize parameters from best similar project
            if status_callback:
                await status_callback(
                    "analyzing",
                    f"Znalazłem {len(similar_parts)} podobnych projektów. Analizuję najlepszy..."
                )

            best_similar = similar_parts[0]  # Top similarity + quality

            synthesized = await synthesize_startup_parameters(
                new_part_volume_mm3=volume_mm3,
                new_part_wall_thickness_mm=wall_thickness_mm,
                new_part_material_family=material_family,
                similar_project_mold_id=best_similar["mold_id"],
                company_id=company_id,
                db_session=self.db
            )

            # Step 3: Generate artifact
            if status_callback:
                await status_callback("generating", "Generuję parametry startowe i podsumowanie...")

            artifact = self._create_artifact_with_comparison(
                synthesized_params=synthesized,
                similar_parts=similar_parts,
                new_part_specs={
                    "description": part_description,
                    "volume_mm3": volume_mm3,
                    "wall_thickness_mm": wall_thickness_mm,
                    "material_family": material_family
                }
            )

            # Generate Polish response text
            response_text = self._generate_response_text(synthesized, similar_parts)

            return WorkflowResult(
                text_response=response_text,
                artifact=artifact,
                tool_calls=[{
                    "tool": "new_project_setup",
                    "similar_projects_found": len(similar_parts),
                    "best_project": best_similar["part_name"],
                    "confidence": synthesized["confidence"]
                }],
                success=True
            )

        except Exception as e:
            import logging
            logging.error(f"Error in NewProjectWorkflow: {e}", exc_info=True)

            return WorkflowResult(
                text_response=f"Wystąpił błąd podczas wyszukiwania podobnych projektów: {str(e)}",
                error=str(e),
                success=False
            )

    async def _generate_theoretical_fallback(
        self,
        material_family: str,
        wall_thickness_mm: float,
        volume_mm3: float,
        part_description: str
    ) -> WorkflowResult:
        """Fallback to theoretical calculations when no similar projects found."""

        startup_params = get_startup_parameters(
            material_family=material_family,
            wall_thickness=wall_thickness_mm,
            surface_requirement=SurfaceRequirement.STANDARD,
            part_complexity=PartComplexity.MEDIUM
        )

        artifact = {
            "type": "startup_parameters",
            "data": {
                "source": "theoretical",
                "confidence": "moderate",
                "part_description": part_description,
                "material": material_family,
                "parameters": {
                    "injection_pressure_bar": startup_params.injection_pressure_bar,
                    "injection_speed_mm_s": startup_params.injection_speed_mm_s,
                    "holding_pressure_bar": startup_params.holding_pressure_bar,
                    "holding_time_s": startup_params.holding_time_s,
                    "cooling_time_s": startup_params.cooling_time_s,
                    "mold_temp_c": startup_params.mold_temp_c,
                    "melt_temp_c": startup_params.melt_temp_c,
                },
                "recommendation": (
                    f"Brak podobnych projektów w bazie. Parametry obliczone teoretycznie "
                    f"dla {material_family} o grubości {wall_thickness_mm}mm. "
                    f"Zalecam monitorowanie pierwszych prób i optymalizację."
                ),
                "similar_projects": []
            }
        }

        response_text = (
            f"Nie znalazłem podobnych projektów w bazie dla {part_description}. "
            f"Wygenerowałem parametry teoretyczne dla {material_family}. "
            f"Zalecam dokładne monitorowanie pierwszych cykli."
        )

        return WorkflowResult(
            text_response=response_text,
            artifact=artifact,
            tool_calls=[{"tool": "theoretical_calculation"}],
            success=True
        )

    def _create_artifact_with_comparison(
        self,
        synthesized_params: Dict[str, Any],
        similar_parts: List[Dict[str, Any]],
        new_part_specs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create artifact with startup parameters + comparison table."""

        return {
            "type": "startup_parameters",
            "data": {
                "source": synthesized_params["source_type"],
                "confidence": synthesized_params["confidence"],
                "part_description": new_part_specs["description"],
                "material": new_part_specs["material_family"],

                # Synthesized parameters
                "parameters": synthesized_params["parameters"],

                # Adjustments applied
                "adjustments": synthesized_params.get("adjustments_applied", {}),

                # Recommendation text
                "recommendation": synthesized_params["recommendation"],

                # Source project info
                "source_project": {
                    "name": synthesized_params.get("source_project_name"),
                    "quality_grade": synthesized_params.get("source_quality_grade"),
                    "rejection_rate": synthesized_params.get("source_rejection_rate"),
                },

                # Comparison table with similar projects
                "similar_projects": [
                    {
                        "name": part["part_name"],
                        "similarity_score": part["similarity_score"],
                        "quality_grade": part["quality_grade"],
                        "rejection_rate": part["rejection_rate"],
                        "volume_similarity": part["volume_similarity"],
                        "wall_thickness_similarity": part["wall_thickness_similarity"],
                        "total_production_runs": part["total_production_runs"]
                    }
                    for part in similar_parts[:5]  # Top 5 for comparison
                ]
            }
        }

    def _generate_response_text(
        self,
        synthesized_params: Dict[str, Any],
        similar_parts: List[Dict[str, Any]]
    ) -> str:
        """Generate natural language Polish response."""

        parts = [
            f"Przeszukałem bazę i znalazłem {len(similar_parts)} podobnych projektów."
        ]

        if synthesized_params["source_type"] == "similar_project":
            source_name = synthesized_params.get("source_project_name", "projekt")
            rejection_rate = synthesized_params.get("source_rejection_rate", 0)

            parts.append(
                f"Parametry bazują na projekcie '{source_name}' "
                f"z odrzutem {rejection_rate:.1f}%."
            )

        confidence = synthesized_params["confidence"]
        if confidence == "very_high":
            parts.append("Wysoka pewność parametrów - bazuję na doskonałych wynikach produkcyjnych.")
        elif confidence == "high":
            parts.append("Dobra pewność parametrów - zalecam weryfikację podczas pierwszych prób.")
        else:
            parts.append("Średnia pewność - traktuj jako punkt startowy do optymalizacji.")

        return " ".join(parts)


# Export workflow classes
__all__ = [
    "WorkflowResult",
    "DisplayProcessSetupWorkflow",
    "TroubleshootingWorkflow",
    "NewProjectStartupWorkflow",
    "NewProjectWorkflow",  # New voice-driven workflow with streaming
]
