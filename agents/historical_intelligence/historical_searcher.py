"""
Historical Project Searcher for Phase 4

Searches database for similar projects using pre-filtering and similarity scoring.
Performance target: <500ms for 100 projects.
"""

from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from argus.db.models import ProcessSetup, Mold, Project
from argus.agents.historical_intelligence.data_structures import (
    ProjectFeatures,
    SimilarProject,
    QualityStatus,
)
from argus.agents.historical_intelligence.similarity_scorer import SimilarityScorer


class HistoricalProjectSearcher:
    """
    Searches for similar historical projects using database queries and similarity scoring.

    Two-phase approach:
    1. Pre-filtering: Fast database query to get candidates (material, weight, thickness ranges)
    2. Similarity scoring: Calculate detailed scores for candidates and rank

    Performance optimizations:
    - Database indexes on material_family, part_weight, wall_thickness_nominal
    - Pre-filtering reduces candidates from 1000s to 50-100
    - Similarity scoring only on pre-filtered candidates
    - Target: <500ms total for 100 projects
    """

    def __init__(self, session: AsyncSession, company_id: UUID):
        """
        Initialize searcher for a specific company.

        Args:
            session: Async database session
            company_id: Company ID to scope searches
        """
        self.session = session
        self.company_id = company_id
        self.scorer = SimilarityScorer()

    async def find_similar_projects(
        self,
        target_features: ProjectFeatures,
        min_similarity: float = 0.6,
        quality_filter: Optional[str] = None,  # "good", "acceptable", None (all)
        limit: int = 10,
    ) -> List[SimilarProject]:
        """
        Find similar projects based on general similarity.

        Args:
            target_features: Target project features to match against
            min_similarity: Minimum similarity score (0.0-1.0)
            quality_filter: Optional quality filter ("good", "acceptable")
            limit: Maximum number of results

        Returns:
            List of similar projects sorted by similarity (highest first)
        """
        # Phase 1: Pre-filter candidates from database
        candidates = await self._prefilter_candidates(
            target_features=target_features,
            quality_filter=quality_filter,
            max_candidates=100,  # Performance limit
        )

        if not candidates:
            return []

        # Phase 2: Calculate similarity scores
        similar_projects = []

        for mold, process_setup, project in candidates:
            # Extract features
            candidate_features = self.scorer.extract_features(mold, process_setup)

            # Get quality status
            quality_status = self._map_quality_status(process_setup.quality_status)

            # Calculate similarity with detailed breakdown
            scores = self.scorer.calculate_detailed_similarity(
                target=target_features,
                candidate=candidate_features,
                candidate_quality=quality_status,
            )

            # Filter by minimum similarity
            if scores["quality_adjusted"] < min_similarity:
                continue

            # Extract process parameters
            parameters = self._extract_parameters(process_setup)

            # Create SimilarProject
            similar_project = SimilarProject(
                project_id=project.id,
                project_name=project.name,
                mold_id=mold.id,
                mold_name=mold.name,
                similarity_score=scores["quality_adjusted"],
                feature_scores={
                    "material": scores["material"],
                    "weight": scores["weight"],
                    "thickness": scores["thickness"],
                    "cavity": scores["cavity"],
                    "machine": scores["machine"],
                    "runner": scores["runner"],
                    "industry": scores["industry"],
                    "composite": scores["composite"],
                    "quality_multiplier": scores["quality_multiplier"],
                },
                quality_status=quality_status,
                cycle_time=process_setup.cycle_time,
                parameters=parameters,
                created_at=process_setup.created_at,
                last_modified=process_setup.created_at,  # ProcessSetup doesn't have updated_at
                notes=process_setup.notes,
            )

            similar_projects.append(similar_project)

        # Sort by similarity (highest first) and limit
        similar_projects.sort(key=lambda p: p.similarity_score, reverse=True)
        return similar_projects[:limit]

    async def find_similar_with_defect(
        self,
        target_features: ProjectFeatures,
        defect_type: str,
        min_similarity: float = 0.6,
        limit: int = 10,
    ) -> List[SimilarProject]:
        """
        Find similar projects that had the same defect (for troubleshooting).

        This searches for projects that:
        1. Are similar in features
        2. Had the same defect mentioned in notes/history
        3. Ideally were resolved (quality=good now)

        Args:
            target_features: Target project features
            defect_type: Defect type to search for (e.g., "burn_marks")
            min_similarity: Minimum similarity score
            limit: Maximum results

        Returns:
            List of similar projects that experienced the same defect
        """
        # Phase 1: Pre-filter with defect keyword search
        candidates = await self._prefilter_candidates_with_defect(
            target_features=target_features,
            defect_keyword=defect_type,
            max_candidates=100,
        )

        if not candidates:
            return []

        # Phase 2: Same as general search
        similar_projects = []

        for mold, process_setup, project in candidates:
            candidate_features = self.scorer.extract_features(mold, process_setup)
            quality_status = self._map_quality_status(process_setup.quality_status)

            scores = self.scorer.calculate_detailed_similarity(
                target=target_features,
                candidate=candidate_features,
                candidate_quality=quality_status,
            )

            if scores["quality_adjusted"] < min_similarity:
                continue

            parameters = self._extract_parameters(process_setup)

            similar_project = SimilarProject(
                project_id=project.id,
                project_name=project.name,
                mold_id=mold.id,
                mold_name=mold.name,
                similarity_score=scores["quality_adjusted"],
                feature_scores={
                    "material": scores["material"],
                    "weight": scores["weight"],
                    "thickness": scores["thickness"],
                    "cavity": scores["cavity"],
                    "machine": scores["machine"],
                    "runner": scores["runner"],
                    "industry": scores["industry"],
                },
                quality_status=quality_status,
                cycle_time=process_setup.cycle_time,
                parameters=parameters,
                notes=process_setup.notes,
            )

            similar_projects.append(similar_project)

        similar_projects.sort(key=lambda p: p.similarity_score, reverse=True)
        return similar_projects[:limit]

    # ========== Database Query Methods ==========

    async def _prefilter_candidates(
        self,
        target_features: ProjectFeatures,
        quality_filter: Optional[str],
        max_candidates: int,
    ) -> List[tuple]:
        """
        Pre-filter projects from database using fast range queries.

        Filters:
        - Material: exact match on family
        - Weight: ±50% range
        - Thickness: ±1mm range
        - Quality: optional filter
        - Company: scope to company_id
        - Active: only active process setups

        Returns:
            List of (Mold, ProcessSetup, Project) tuples
        """
        # Build query with joins
        query = (
            select(Mold, ProcessSetup, Project)
            .join(ProcessSetup, Mold.id == ProcessSetup.mold_id)
            .join(Project, Mold.project_id == Project.id)
            .options(
                joinedload(ProcessSetup.mold),
            )
        )

        # Company scope
        filters = [
            Mold.company_id == self.company_id,
            ProcessSetup.is_active == True,
        ]

        # Material exact match
        if target_features.material_family:
            filters.append(Mold.material_family == target_features.material_family)

        # Weight range (±50%)
        if target_features.part_weight > 0:
            weight_min = target_features.part_weight * 0.5
            weight_max = target_features.part_weight * 1.5
            filters.append(Mold.part_weight >= weight_min)
            filters.append(Mold.part_weight <= weight_max)

        # Thickness range (±1mm)
        if target_features.wall_thickness_nominal > 0:
            thickness_min = target_features.wall_thickness_nominal - 1.0
            thickness_max = target_features.wall_thickness_nominal + 1.0
            filters.append(Mold.wall_thickness_nominal >= thickness_min)
            filters.append(Mold.wall_thickness_nominal <= thickness_max)

        # Quality filter
        if quality_filter:
            filters.append(ProcessSetup.quality_status == quality_filter)

        # Apply filters
        query = query.where(and_(*filters))

        # Limit for performance
        query = query.limit(max_candidates)

        # Execute
        result = await self.session.execute(query)
        candidates = result.all()

        return candidates

    async def _prefilter_candidates_with_defect(
        self,
        target_features: ProjectFeatures,
        defect_keyword: str,
        max_candidates: int,
    ) -> List[tuple]:
        """
        Pre-filter projects that mention a specific defect in notes.

        Uses same range filters as general search, plus text search in notes.
        """
        # Build query
        query = (
            select(Mold, ProcessSetup, Project)
            .join(ProcessSetup, Mold.id == ProcessSetup.mold_id)
            .join(Project, Mold.project_id == Project.id)
            .options(
                joinedload(ProcessSetup.mold),
            )
        )

        # Base filters
        filters = [
            Mold.company_id == self.company_id,
            ProcessSetup.is_active == True,
        ]

        # Material exact match
        if target_features.material_family:
            filters.append(Mold.material_family == target_features.material_family)

        # Weight range (±50%)
        if target_features.part_weight > 0:
            weight_min = target_features.part_weight * 0.5
            weight_max = target_features.part_weight * 1.5
            filters.append(Mold.part_weight >= weight_min)
            filters.append(Mold.part_weight <= weight_max)

        # Defect keyword search in notes (case-insensitive)
        if defect_keyword:
            # Search for defect in notes or process setup description
            defect_filters = [
                ProcessSetup.notes.ilike(f"%{defect_keyword}%"),
            ]
            filters.append(or_(*defect_filters))

        # Apply filters
        query = query.where(and_(*filters))
        query = query.limit(max_candidates)

        # Execute
        result = await self.session.execute(query)
        candidates = result.all()

        return candidates

    # ========== Helper Methods ==========

    def _map_quality_status(self, db_status: Optional[str]) -> QualityStatus:
        """Map database quality status to QualityStatus enum."""
        if not db_status:
            return QualityStatus.UNKNOWN

        status_lower = db_status.lower()

        if status_lower == "good":
            return QualityStatus.GOOD
        elif status_lower == "acceptable":
            return QualityStatus.ACCEPTABLE
        elif status_lower == "poor":
            return QualityStatus.POOR
        else:
            return QualityStatus.UNKNOWN

    def _extract_parameters(self, process_setup: ProcessSetup) -> dict:
        """Extract process parameters from ProcessSetup as a dictionary."""
        parameters = {}

        # Process parameters
        if process_setup.injection_pressure:
            parameters["injection_pressure"] = process_setup.injection_pressure
        if process_setup.injection_speed:
            parameters["injection_speed"] = process_setup.injection_speed
        if process_setup.injection_time:
            parameters["injection_time"] = process_setup.injection_time

        if process_setup.holding_pressure:
            parameters["holding_pressure"] = process_setup.holding_pressure
        if process_setup.holding_time:
            parameters["holding_time"] = process_setup.holding_time

        if process_setup.cooling_time:
            parameters["cooling_time"] = process_setup.cooling_time

        # Temperatures
        if process_setup.mold_temp:
            parameters["mold_temp"] = process_setup.mold_temp
        if process_setup.melt_temp:
            parameters["melt_temp"] = process_setup.melt_temp

        # Cycle
        if process_setup.cycle_time:
            parameters["cycle_time"] = process_setup.cycle_time

        return parameters
