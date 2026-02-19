"""
Geometry Similarity Matcher for ARGUS

Compares new injection molding parts against historical database to find
geometrically similar parts for parameter validation and recommendations.

Phase 5: Geometry Similarity System
Phase 1 Enhancement: Production history integration
"""

import logging
import math
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

# Import Mold model (will be available after full import cycle)
from argus.db.models import Mold

logger = logging.getLogger(__name__)


class SimilarityConfidence(str, Enum):
    """Confidence level for similarity-based recommendations"""
    VERY_HIGH = "very_high"  # 0.90-1.00
    HIGH = "high"            # 0.75-0.89
    MODERATE = "moderate"    # 0.60-0.74
    LOW = "low"              # 0.40-0.59
    VERY_LOW = "very_low"    # 0.00-0.39


@dataclass
class SimilarPart:
    """
    Similar part with similarity score and metadata.
    """
    mold_id: str
    part_name: str
    similarity_score: float  # 0.0-1.0

    # Geometry data
    geometry_fingerprint: Dict[str, Any]

    # Material info
    material_name: str
    material_category: str
    filler_type: Optional[str]
    filler_percentage: Optional[float]

    # Historical production data (if available)
    production_count: int = 0
    avg_clamping_force_tons: Optional[float] = None
    avg_cooling_time_s: Optional[float] = None
    avg_cycle_time_s: Optional[float] = None
    quality_grade: Optional[str] = None

    # Metric breakdown
    metric_similarities: Dict[str, float] = None


class GeometrySimilarityMatcher:
    """
    Calculate similarity between injection molding parts based on geometry.

    Multi-criteria weighted similarity algorithm optimized for process parameter matching.
    """

    # Similarity weights - sum to 1.0
    # Higher weight = more important for process parameter similarity
    WEIGHTS = {
        'volume': 0.15,                    # Size matters for machine selection
        'wall_thickness_avg': 0.25,        # CRITICAL for cooling time
        'flow_thickness_ratio': 0.20,      # CRITICAL for injection pressure
        'projected_area': 0.15,            # Important for clamping force
        'shape_complexity': 0.10,          # Affects flow behavior
        'aspect_ratio': 0.08,              # Affects flow paths
        'surface_to_volume': 0.07,         # Affects cooling efficiency
    }

    # Material compatibility thresholds
    FILLER_TOLERANCE_PERCENT = 10.0  # ±10% filler content acceptable

    def __init__(self, db_session: AsyncSession):
        """
        Initialize GeometrySimilarityMatcher.

        Args:
            db_session: Async database session for querying molds and updating fingerprints
        """
        self.db_session = db_session

    async def analyze_cad_geometry(
        self,
        cad_file_path: str,
        mold_id: UUID,
        material_density: float = 1.0
    ) -> Dict[str, Any]:
        """
        Process CAD file and extract geometry fingerprint.

        Integrates CADProcessor to extract 17+ geometry metrics from STEP/IGES files
        and stores the fingerprint in the database.

        Args:
            cad_file_path: Path to STEP/IGES CAD file
            mold_id: Mold ID to associate fingerprint with
            material_density: Material density in g/cm³ (default: 1.0)

        Returns:
            Geometry fingerprint dict with 17+ metrics including:
            - volume_mm3, mass_g, density_g_cm3
            - length_mm, width_mm, height_mm, diagonal_mm
            - wall_thickness_min/avg/max/std_mm
            - surface_area_mm2, projected_area_cm2, surface_to_volume_ratio
            - flow_length_mm, flow_thickness_ratio
            - shape_factor, aspect_ratio, slenderness, compactness, complexity
            - is_thin_wall, is_shell, mesh_vertices, mesh_faces

        Raises:
            ValueError: If CAD processing fails
            ImportError: If pythonocc-core is not installed
        """
        import asyncio
        from argus.services.cad_processor import CADProcessor

        logger.info(f"Processing CAD file: {cad_file_path} for mold {mold_id}")

        # process_cad_file is CPU-intensive synchronous code (PythonOCC + ray casting).
        # Run in thread pool so it doesn't block the asyncio event loop —
        # this is required for asyncio.wait_for() timeout to work correctly.
        processor = CADProcessor()
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, processor.process_cad_file, cad_file_path)

        if not result['success']:
            raise ValueError(f"CAD processing failed: {result['error']}")

        logger.info(
            f"CAD processing successful: {result['geometry_params']['mesh_vertices']} vertices, "
            f"{result['geometry_params']['mesh_faces']} faces"
        )

        # Calculate comprehensive fingerprint
        fingerprint = processor.calculate_geometry_fingerprint(
            geometry_params=result['geometry_params'],
            wall_thickness_analysis=result['wall_thickness_analysis'],
            material_density=material_density
        )

        logger.info(
            f"Geometry fingerprint extracted: "
            f"volume={fingerprint['volume_mm3']:.1f} mm³, "
            f"wall_avg={fingerprint['wall_thickness_avg_mm']:.2f} mm, "
            f"flow_length={fingerprint['flow_length_mm']:.1f} mm"
        )

        # Update Mold record with fingerprint
        try:
            await self.db_session.execute(
                update(Mold)
                .where(Mold.id == mold_id)
                .values(
                    geometry_fingerprint=fingerprint,
                    geometry_data=result['geometry_params'],
                    geometry_analysis_result=result['wall_thickness_analysis']
                )
            )
            await self.db_session.commit()
            logger.info(f"Mold {mold_id} updated with geometry fingerprint")
        except Exception as e:
            logger.warning(f"Failed to update mold {mold_id} with fingerprint: {e}")
            # Continue anyway - fingerprint is still valid for analysis

        return fingerprint

    def calculate_similarity(
        self,
        part_new: Dict[str, Any],
        part_historical: Dict[str, Any],
        material_info_new: Optional[Dict] = None,
        material_info_historical: Optional[Dict] = None
    ) -> Tuple[float, Dict[str, float]]:
        """
        Calculate similarity score (0.0-1.0) between two parts.

        Args:
            part_new: Geometry fingerprint of new part
            part_historical: Geometry fingerprint of historical part
            material_info_new: Material info for new part (optional)
            material_info_historical: Material info for historical part (optional)

        Returns:
            Tuple of (overall_similarity, metric_similarities)
        """

        # Check material compatibility first (GATE)
        if material_info_new and material_info_historical:
            if not self._materials_compatible(material_info_new, material_info_historical):
                logger.debug("Materials incompatible - returning 0.0 similarity")
                return 0.0, {}

        # Calculate metric-by-metric similarities
        metric_similarities = {}
        total_similarity = 0.0

        for metric, weight in self.WEIGHTS.items():
            # Get values
            val_new = self._get_metric_value(part_new, metric)
            val_hist = self._get_metric_value(part_historical, metric)

            if val_new is None or val_hist is None:
                logger.warning(f"Missing metric {metric} in fingerprint")
                continue

            # Calculate similarity for this metric
            metric_sim = self._calculate_metric_similarity(val_new, val_hist)
            metric_similarities[metric] = metric_sim

            # Add weighted contribution
            total_similarity += weight * metric_sim

        return total_similarity, metric_similarities

    def _get_metric_value(self, fingerprint: Dict, metric: str) -> Optional[float]:
        """Extract metric value from fingerprint, handling different naming conventions."""

        # Direct match
        if metric in fingerprint:
            return fingerprint[metric]

        # Try alternative names
        alternatives = {
            'shape_complexity': ['complexity'],
            'flow_thickness_ratio': ['flow_to_thickness_ratio'],
        }

        if metric in alternatives:
            for alt_name in alternatives[metric]:
                if alt_name in fingerprint:
                    return fingerprint[alt_name]

        return None

    def _calculate_metric_similarity(self, val_new: float, val_hist: float) -> float:
        """
        Calculate similarity for a single metric using exponential decay.

        Similarity curve:
        - 0% difference → 1.0 similarity
        - 10% difference → 0.90 similarity
        - 30% difference → 0.74 similarity
        - 50% difference → 0.61 similarity
        - 100% difference → 0.37 similarity

        Formula: similarity = exp(-2 × relative_difference)
        """

        # Avoid division by zero
        max_val = max(abs(val_new), abs(val_hist), 1e-6)

        # Calculate relative difference (0.0-1.0+)
        diff_ratio = abs(val_new - val_hist) / max_val

        # Exponential decay similarity
        similarity = math.exp(-2.0 * diff_ratio)

        return similarity

    def _materials_compatible(
        self,
        material_new: Dict,
        material_historical: Dict
    ) -> bool:
        """
        Check if materials are compatible for parameter comparison.

        Compatibility rules:
        1. Same base polymer category (PP, PE, PA, etc.)
        2. Same filler type (glass, talc, mineral, none)
        3. Filler % within ±10 percentage points

        Args:
            material_new: {'category': str, 'filler_type': str, 'filler_percentage': float}
            material_historical: Same structure

        Returns:
            True if materials are compatible for comparison
        """

        # Must have same polymer family
        cat_new = material_new.get('category', '').lower()
        cat_hist = material_historical.get('category', '').lower()

        if cat_new != cat_hist:
            logger.debug(f"Material category mismatch: {cat_new} vs {cat_hist}")
            return False

        # Must have same filler type
        filler_new = material_new.get('filler_type', 'none').lower()
        filler_hist = material_historical.get('filler_type', 'none').lower()

        if filler_new != filler_hist:
            logger.debug(f"Filler type mismatch: {filler_new} vs {filler_hist}")
            return False

        # Filler content must be within tolerance
        filler_pct_new = material_new.get('filler_percentage', 0.0)
        filler_pct_hist = material_historical.get('filler_percentage', 0.0)

        filler_diff = abs(filler_pct_new - filler_pct_hist)
        if filler_diff > self.FILLER_TOLERANCE_PERCENT:
            logger.debug(
                f"Filler percentage difference too large: {filler_diff:.1f}% "
                f"(threshold: {self.FILLER_TOLERANCE_PERCENT}%)"
            )
            return False

        return True

    def interpret_similarity(self, score: float) -> SimilarityConfidence:
        """
        Interpret similarity score into confidence level.

        Args:
            score: Similarity score (0.0-1.0)

        Returns:
            SimilarityConfidence enum
        """
        if score >= 0.90:
            return SimilarityConfidence.VERY_HIGH
        elif score >= 0.75:
            return SimilarityConfidence.HIGH
        elif score >= 0.60:
            return SimilarityConfidence.MODERATE
        elif score >= 0.40:
            return SimilarityConfidence.LOW
        else:
            return SimilarityConfidence.VERY_LOW

    def get_recommendation_strategy(self, confidence: SimilarityConfidence) -> str:
        """
        Get recommendation strategy based on similarity confidence.

        Returns:
            Strategy description in Polish
        """
        strategies = {
            SimilarityConfidence.VERY_HIGH: (
                "Bardzo wysokie podobieństwo - użyj parametrów historycznych "
                "jako mocnej bazowej wartości"
            ),
            SimilarityConfidence.HIGH: (
                "Wysokie podobieństwo - parametry historyczne są dobrą referencją, "
                "wymagane mogą być drobne korekty"
            ),
            SimilarityConfidence.MODERATE: (
                "Umiarkowane podobieństwo - użyj danych historycznych jako wskazówki, "
                "kalkulator jako podstawa"
            ),
            SimilarityConfidence.LOW: (
                "Niskie podobieństwo - kalkulator jako podstawa, "
                "historia tylko do walidacji"
            ),
            SimilarityConfidence.VERY_LOW: (
                "Bardzo niskie/brak podobieństwa - używaj tylko kalkulatora, "
                "historia nie jest relewantna"
            ),
        }

        return strategies.get(confidence, "Nieznana strategia")

    def rank_similar_parts(
        self,
        new_part_fingerprint: Dict,
        candidate_parts: List[Dict],
        material_info_new: Optional[Dict] = None,
        top_n: int = 10
    ) -> List[SimilarPart]:
        """
        Rank candidate parts by similarity to new part.

        Args:
            new_part_fingerprint: Geometry fingerprint of new part
            candidate_parts: List of candidate parts with fingerprints and metadata
            material_info_new: Material info for new part
            top_n: Number of top matches to return

        Returns:
            List of SimilarPart objects, sorted by similarity (descending)
        """

        results = []

        for candidate in candidate_parts:
            # Extract material info for compatibility check
            material_info_historical = None
            if 'material' in candidate:
                material_info_historical = {
                    'category': candidate['material'].get('category'),
                    'filler_type': candidate['material'].get('filler_type'),
                    'filler_percentage': candidate['material'].get('filler_percentage'),
                }

            # Calculate similarity
            similarity, metric_sims = self.calculate_similarity(
                new_part_fingerprint,
                candidate['geometry_fingerprint'],
                material_info_new,
                material_info_historical
            )

            if similarity > 0.0:  # Only include compatible parts
                similar_part = SimilarPart(
                    mold_id=candidate['mold_id'],
                    part_name=candidate.get('part_name', 'Unknown'),
                    similarity_score=similarity,
                    geometry_fingerprint=candidate['geometry_fingerprint'],
                    material_name=candidate.get('material', {}).get('name', 'Unknown'),
                    material_category=candidate.get('material', {}).get('category', 'Unknown'),
                    filler_type=candidate.get('material', {}).get('filler_type'),
                    filler_percentage=candidate.get('material', {}).get('filler_percentage'),
                    production_count=candidate.get('production_count', 0),
                    avg_clamping_force_tons=candidate.get('avg_clamping_force_tons'),
                    avg_cooling_time_s=candidate.get('avg_cooling_time_s'),
                    avg_cycle_time_s=candidate.get('avg_cycle_time_s'),
                    quality_grade=candidate.get('quality_grade'),
                    metric_similarities=metric_sims
                )

                results.append(similar_part)

        # Sort by similarity (descending)
        results.sort(key=lambda x: x.similarity_score, reverse=True)

        # Return top N
        return results[:top_n]

    async def rank_similar_parts_with_history(
        self,
        db: AsyncSession,
        new_part_fingerprint: Dict,
        candidate_parts: List[Dict],
        material_info_new: Optional[Dict] = None,
        company_id: Optional[UUID] = None,
        top_n: int = 10,
        quality_weight: float = 0.3
    ) -> List[SimilarPart]:
        """
        Rank candidate parts by similarity AND production history quality.

        Enhanced version that integrates HistoricalDataService to fetch
        production metrics and quality grades for each similar part.

        Ranking formula:
            final_score = (1 - quality_weight) × similarity + quality_weight × quality_score

        Where quality_score is based on:
        - Rejection rate (lower is better)
        - Quality grade (A=1.0, B=0.75, C=0.5, D=0.25, None=0.0)
        - Production count (more runs = more reliable data)

        Args:
            db: Database session for querying production history
            new_part_fingerprint: Geometry fingerprint of new part
            candidate_parts: List of candidate parts with fingerprints and metadata
            material_info_new: Material info for new part
            company_id: Optional company filter for multi-tenancy
            top_n: Number of top matches to return
            quality_weight: Weight for quality score (0.0-1.0, default: 0.3)

        Returns:
            List of SimilarPart objects with production data, sorted by combined score
        """

        # Import here to avoid circular dependency
        from argus.services.historical_data_service import HistoricalDataService

        # Step 1: Get geometric similarity ranking
        similar_parts = self.rank_similar_parts(
            new_part_fingerprint,
            candidate_parts,
            material_info_new,
            top_n=top_n * 3  # Get more candidates for re-ranking
        )

        if not similar_parts:
            return []

        # Step 2: Fetch production history for each similar part
        historical_service = HistoricalDataService()

        enhanced_parts = []
        for part in similar_parts:
            try:
                # Convert string mold_id to UUID
                mold_uuid = UUID(part.mold_id) if isinstance(part.mold_id, str) else part.mold_id

                # Fetch production stats
                prod_stats = await historical_service.get_production_stats(
                    db, mold_uuid, company_id
                )

                if prod_stats:
                    # Update part with production data
                    part.production_count = prod_stats.total_runs
                    part.avg_clamping_force_tons = prod_stats.avg_clamping_force_tons
                    part.avg_cooling_time_s = prod_stats.avg_cooling_time_s
                    part.avg_cycle_time_s = prod_stats.avg_cycle_time_s

                    # Determine dominant quality grade
                    if prod_stats.quality_grade_distribution:
                        dominant_grade = max(
                            prod_stats.quality_grade_distribution.items(),
                            key=lambda x: x[1]
                        )[0]
                        part.quality_grade = dominant_grade
                    else:
                        part.quality_grade = None

                    # Calculate quality score
                    quality_score = self._calculate_quality_score(
                        rejection_rate=prod_stats.overall_rejection_rate,
                        quality_grade=part.quality_grade,
                        production_count=prod_stats.total_runs
                    )
                else:
                    # No production history - use default quality_score = 0.0
                    quality_score = 0.0

            except Exception as e:
                logger.warning(f"Failed to fetch history for mold {part.mold_id}: {e}")
                quality_score = 0.0

            # Calculate combined score
            combined_score = (
                (1 - quality_weight) * part.similarity_score +
                quality_weight * quality_score
            )

            # Store original similarity for reference
            part.metric_similarities = part.metric_similarities or {}
            part.metric_similarities['geometric_similarity'] = part.similarity_score
            part.metric_similarities['quality_score'] = quality_score
            part.metric_similarities['combined_score'] = combined_score

            # Update similarity_score to be the combined score
            part.similarity_score = combined_score

            enhanced_parts.append(part)

        # Step 3: Re-sort by combined score
        enhanced_parts.sort(key=lambda x: x.similarity_score, reverse=True)

        # Return top N
        return enhanced_parts[:top_n]

    def _calculate_quality_score(
        self,
        rejection_rate: float,
        quality_grade: Optional[str],
        production_count: int
    ) -> float:
        """
        Calculate quality score (0.0-1.0) from production history metrics.

        Args:
            rejection_rate: Rejection rate percentage (0-100)
            quality_grade: Quality grade (A/B/C/D)
            production_count: Number of production runs

        Returns:
            Quality score (0.0-1.0, higher is better)
        """

        # Component 1: Rejection rate score (50% weight)
        # Lower rejection rate = higher score
        # 0% rejection = 1.0, 10% = 0.5, 20%+ = 0.0
        rejection_score = max(0.0, 1.0 - rejection_rate / 20.0)

        # Component 2: Quality grade score (30% weight)
        grade_scores = {"A": 1.0, "B": 0.75, "C": 0.5, "D": 0.25}
        grade_score = grade_scores.get(quality_grade, 0.0)

        # Component 3: Production count reliability score (20% weight)
        # More runs = more reliable data
        # 1 run = 0.3, 5 runs = 0.7, 10+ runs = 1.0
        reliability_score = min(1.0, 0.3 + (production_count - 1) * 0.1)

        # Combined quality score
        quality_score = (
            0.5 * rejection_score +
            0.3 * grade_score +
            0.2 * reliability_score
        )

        return quality_score


# Example usage
if __name__ == "__main__":
    # Test similarity calculation
    matcher = GeometrySimilarityMatcher()

    # Example fingerprints
    part_new = {
        'volume_mm3': 180000,
        'wall_thickness_avg_mm': 3.0,
        'flow_thickness_ratio': 46.0,
        'projected_area_cm2': 138.0,
        'complexity': 0.42,
        'aspect_ratio': 1.84,
        'surface_to_volume_ratio': 0.89,
    }

    part_hist = {
        'volume_mm3': 175000,
        'wall_thickness_avg_mm': 3.15,
        'flow_thickness_ratio': 44.0,
        'projected_area_cm2': 130.0,
        'complexity': 0.45,
        'aspect_ratio': 1.90,
        'surface_to_volume_ratio': 0.92,
    }

    material_new = {
        'category': 'semi_crystalline',
        'filler_type': 'glass',
        'filler_percentage': 35.0,
    }

    material_hist = {
        'category': 'semi_crystalline',
        'filler_type': 'glass',
        'filler_percentage': 35.0,
    }

    similarity, metrics = matcher.calculate_similarity(
        part_new, part_hist, material_new, material_hist
    )

    confidence = matcher.interpret_similarity(similarity)

    print(f"Similarity: {similarity:.3f}")
    print(f"Confidence: {confidence.value}")
    print(f"Strategy: {matcher.get_recommendation_strategy(confidence)}")
    print(f"\nMetric breakdown:")
    for metric, score in metrics.items():
        print(f"  {metric}: {score:.3f}")
