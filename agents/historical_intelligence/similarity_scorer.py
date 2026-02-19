"""
Similarity Scorer for Historical Project Intelligence

Implements a 7-feature weighted similarity algorithm to find projects
with similar characteristics for parameter synthesis and insights.
"""

from typing import Dict, Optional
from argus.agents.historical_intelligence.data_structures import (
    ProjectFeatures,
    SimilarProject,
    QualityStatus,
)
from argus.db.models import Mold, ProcessSetup


class SimilarityScorer:
    """
    Calculates similarity scores between projects using 7-feature weighted algorithm.

    Features and weights:
    - Material family: 30%
    - Part weight: 15%
    - Wall thickness: 15%
    - Cavity count: 10%
    - Machine tonnage: 10%
    - Runner type: 10%
    - Industry: 10%

    Quality adjustment multipliers:
    - good: ×1.0
    - acceptable: ×0.9
    - poor: ×0.7
    """

    # Feature weights (must sum to 1.0)
    WEIGHTS = {
        "material": 0.30,
        "weight": 0.15,
        "thickness": 0.15,
        "cavity": 0.10,
        "machine": 0.10,
        "runner": 0.10,
        "industry": 0.10,
    }

    # Material compatibility matrix (polymer families)
    MATERIAL_COMPATIBILITY = {
        "PP": ["PP", "PP-H", "PP-R", "PPCP"],  # Polypropylene family
        "PE": ["PE", "HDPE", "LDPE", "LLDPE"],  # Polyethylene family
        "PS": ["PS", "HIPS", "GPPS"],  # Polystyrene family
        "ABS": ["ABS", "ABS+PC"],  # ABS family
        "PC": ["PC", "ABS+PC", "PC+PBT"],  # Polycarbonate family
        "PA": ["PA6", "PA66", "PA12", "PA"],  # Polyamide (nylon) family
        "POM": ["POM", "POM-C", "POM-H"],  # Polyoxymethylene (acetal)
        "PBT": ["PBT", "PC+PBT"],  # Polybutylene terephthalate
        "PET": ["PET", "PETG"],  # Polyethylene terephthalate
    }

    # Industry relationships
    INDUSTRY_RELATIONSHIPS = {
        "automotive": ["automotive", "industrial"],
        "medical": ["medical", "pharmaceutical"],
        "consumer": ["consumer", "packaging"],
        "electronics": ["electronics", "industrial"],
        "industrial": ["industrial", "automotive", "electronics"],
    }

    def extract_features(self, mold: Mold, process_setup: Optional[ProcessSetup] = None) -> ProjectFeatures:
        """
        Extract comparable features from a mold and process setup.

        Args:
            mold: Mold database model
            process_setup: Optional process setup for machine info

        Returns:
            ProjectFeatures dataclass with extracted values
        """
        return ProjectFeatures(
            material_family=self._normalize_material(mold.material_family or ""),
            material_grade=mold.material_grade,
            part_weight=mold.part_weight or 0.0,
            wall_thickness_nominal=mold.wall_thickness_nominal or 0.0,
            cavity_count=mold.num_cavities or 1,
            runner_type=mold.runner_type or "cold",
            gate_type=mold.gate_type,
            machine_tonnage=process_setup.machine_tonnage if process_setup else 0.0,
            machine_brand=process_setup.machine_brand if process_setup else None,
            industry=None,  # Mold model doesn't have industry field
        )

    def calculate_similarity(
        self,
        target: ProjectFeatures,
        candidate: ProjectFeatures,
        candidate_quality: QualityStatus = QualityStatus.UNKNOWN,
    ) -> float:
        """
        Calculate composite similarity score between two projects.

        Args:
            target: Target project features
            candidate: Candidate project features
            candidate_quality: Quality status for adjustment

        Returns:
            Similarity score from 0.0 to 1.0
        """
        # Calculate individual feature similarities
        feature_scores = {
            "material": self._material_similarity(target.material_family, candidate.material_family),
            "weight": self._weight_similarity(target.part_weight, candidate.part_weight),
            "thickness": self._thickness_similarity(
                target.wall_thickness_nominal, candidate.wall_thickness_nominal
            ),
            "cavity": self._cavity_similarity(target.cavity_count, candidate.cavity_count),
            "machine": self._machine_similarity(target.machine_tonnage, candidate.machine_tonnage),
            "runner": self._runner_similarity(target.runner_type, candidate.runner_type),
            "industry": self._industry_similarity(target.industry, candidate.industry),
        }

        # Calculate weighted composite score
        composite_score = sum(
            score * self.WEIGHTS[feature]
            for feature, score in feature_scores.items()
        )

        # Apply quality adjustment
        quality_multiplier = self._get_quality_multiplier(candidate_quality)
        final_score = composite_score * quality_multiplier

        return max(0.0, min(1.0, final_score))  # Clamp to [0.0, 1.0]

    def calculate_detailed_similarity(
        self,
        target: ProjectFeatures,
        candidate: ProjectFeatures,
        candidate_quality: QualityStatus = QualityStatus.UNKNOWN,
    ) -> Dict[str, float]:
        """
        Calculate similarity with detailed feature breakdown.

        Returns:
            Dictionary with 'composite', 'quality_adjusted', and individual feature scores
        """
        feature_scores = {
            "material": self._material_similarity(target.material_family, candidate.material_family),
            "weight": self._weight_similarity(target.part_weight, candidate.part_weight),
            "thickness": self._thickness_similarity(
                target.wall_thickness_nominal, candidate.wall_thickness_nominal
            ),
            "cavity": self._cavity_similarity(target.cavity_count, candidate.cavity_count),
            "machine": self._machine_similarity(target.machine_tonnage, candidate.machine_tonnage),
            "runner": self._runner_similarity(target.runner_type, candidate.runner_type),
            "industry": self._industry_similarity(target.industry, candidate.industry),
        }

        composite_score = sum(
            score * self.WEIGHTS[feature]
            for feature, score in feature_scores.items()
        )

        quality_multiplier = self._get_quality_multiplier(candidate_quality)
        final_score = composite_score * quality_multiplier

        return {
            "composite": composite_score,
            "quality_adjusted": final_score,
            "quality_multiplier": quality_multiplier,
            **feature_scores,
        }

    # ========== Feature Similarity Functions ==========

    def _material_similarity(self, target: str, candidate: str) -> float:
        """
        Material family similarity (30% weight).

        Returns:
            1.0 = exact match
            0.7-0.8 = compatible/same polymer class
            0.5 = different thermoplastic
            0.0 = incompatible
        """
        if not target or not candidate:
            return 0.5  # Unknown, neutral

        target_norm = self._normalize_material(target)
        candidate_norm = self._normalize_material(candidate)

        # Exact match
        if target_norm == candidate_norm:
            return 1.0

        # Check compatibility matrix
        target_family = self._get_material_family(target_norm)
        candidate_family = self._get_material_family(candidate_norm)

        if target_family and candidate_family:
            if target_family == candidate_family:
                return 0.8  # Same polymer family

            # Check if in compatibility list
            compatible_materials = self.MATERIAL_COMPATIBILITY.get(target_family, [])
            if candidate_norm in compatible_materials:
                return 0.7

        # Different but both thermoplastics
        return 0.5

    def _weight_similarity(self, target: float, candidate: float) -> float:
        """
        Part weight similarity (15% weight).

        Returns:
            1.0 = within ±10%
            0.8 = within ±20%
            0.5 = within ±50%
            0.2 = >50% difference
        """
        if target <= 0 or candidate <= 0:
            return 0.5  # Unknown, neutral

        diff_pct = abs(target - candidate) / target

        if diff_pct <= 0.10:
            return 1.0
        elif diff_pct <= 0.20:
            return 0.8
        elif diff_pct <= 0.50:
            return 0.5
        else:
            return 0.2

    def _thickness_similarity(self, target: float, candidate: float) -> float:
        """
        Wall thickness similarity (15% weight).

        Returns:
            1.0 = within ±0.2mm
            0.8 = within ±0.5mm
            0.5 = within ±1.0mm
            0.2 = >1.0mm difference
        """
        if target <= 0 or candidate <= 0:
            return 0.5  # Unknown, neutral

        diff_abs = abs(target - candidate)

        if diff_abs <= 0.2:
            return 1.0
        elif diff_abs <= 0.5:
            return 0.8
        elif diff_abs <= 1.0:
            return 0.5
        else:
            return 0.2

    def _cavity_similarity(self, target: int, candidate: int) -> float:
        """
        Cavity count similarity (10% weight).

        Returns:
            1.0 = exact match
            0.7 = ±1 cavity
            0.4 = ±2 cavities
            0.2 = >2 difference
        """
        if target <= 0 or candidate <= 0:
            return 0.5  # Unknown, neutral

        diff_abs = abs(target - candidate)

        if diff_abs == 0:
            return 1.0
        elif diff_abs == 1:
            return 0.7
        elif diff_abs == 2:
            return 0.4
        else:
            return 0.2

    def _machine_similarity(self, target: float, candidate: float) -> float:
        """
        Machine tonnage similarity (10% weight).

        Returns:
            1.0 = within ±10%
            0.8 = within ±20%
            0.5 = within ±50%
            0.2 = >50% difference
        """
        if target <= 0 or candidate <= 0:
            return 0.5  # Unknown, neutral

        diff_pct = abs(target - candidate) / target

        if diff_pct <= 0.10:
            return 1.0
        elif diff_pct <= 0.20:
            return 0.8
        elif diff_pct <= 0.50:
            return 0.5
        else:
            return 0.2

    def _runner_similarity(self, target: str, candidate: str) -> float:
        """
        Runner type similarity (10% weight).

        Returns:
            1.0 = same type (cold==cold, hot==hot)
            0.3 = different type
        """
        if not target or not candidate:
            return 0.5  # Unknown, neutral

        target_norm = target.lower().strip()
        candidate_norm = candidate.lower().strip()

        if target_norm == candidate_norm:
            return 1.0
        else:
            return 0.3  # Different runner systems have different thermal behavior

    def _industry_similarity(self, target: Optional[str], candidate: Optional[str]) -> float:
        """
        Industry sector similarity (10% weight).

        Returns:
            1.0 = exact match
            0.7 = related industry
            0.5 = different industry or unknown
        """
        if not target or not candidate:
            return 0.5  # Unknown, neutral

        target_norm = target.lower().strip()
        candidate_norm = candidate.lower().strip()

        # Exact match
        if target_norm == candidate_norm:
            return 1.0

        # Check relationships
        related_industries = self.INDUSTRY_RELATIONSHIPS.get(target_norm, [])
        if candidate_norm in related_industries:
            return 0.7

        # Different industries
        return 0.5

    # ========== Helper Functions ==========

    def _normalize_material(self, material: str) -> str:
        """Normalize material name to base polymer."""
        if not material:
            return ""

        material_upper = material.upper().strip()

        # Extract base polymer (PP from PP-H, ABS from ABS+PC, etc.)
        for base in ["PP", "PE", "PS", "ABS", "PC", "PA", "POM", "PBT", "PET"]:
            if material_upper.startswith(base):
                return base

        return material_upper

    def _get_material_family(self, material: str) -> Optional[str]:
        """Get material family key from normalized material."""
        for family, members in self.MATERIAL_COMPATIBILITY.items():
            if material in members or material == family:
                return family
        return None

    def _get_quality_multiplier(self, quality: QualityStatus) -> float:
        """Get quality adjustment multiplier."""
        multipliers = {
            QualityStatus.GOOD: 1.0,
            QualityStatus.ACCEPTABLE: 0.9,
            QualityStatus.POOR: 0.7,
            QualityStatus.UNKNOWN: 0.8,
        }
        return multipliers[quality]
