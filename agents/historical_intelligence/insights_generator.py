"""
Historical Insights Generator for Phase 4

Extracts insights, patterns, and lessons from similar historical projects.
"""

from typing import List, Optional, Dict
import statistics
from collections import Counter

from argus.agents.historical_intelligence.data_structures import (
    SimilarProject,
    HistoricalInsight,
    HistoricalInsights,
    InsightType,
)


class HistoricalInsightsGenerator:
    """
    Generates insights from analysis of similar historical projects.

    Insight categories:
    1. Common defects - defects that frequently occurred
    2. Success patterns - approaches that led to good results
    3. Best practices - techniques from high-quality projects
    4. Cycle time statistics - performance benchmarks
    5. Quality metrics - quality indicators
    6. Lessons learned - extracted from project notes
    """

    # Defect keywords for detection (Polish)
    DEFECT_KEYWORDS = {
        "przypalenia": ["przypalenia", "burn", "spalenie"],
        "niedolew": ["niedolew", "short shot", "niedopełnienie"],
        "wypływka": ["wypływka", "flash", "zadziory"],
        "zapadnięcia": ["zapadnięcia", "sink marks", "wgniecenia"],
        "deformacja": ["deformacja", "warpage", "wypaczenie"],
        "pęcherze": ["pęcherze", "voids", "puste przestrzenie"],
    }

    # Success pattern keywords (Polish)
    SUCCESS_KEYWORDS = [
        "sukces", "udany", "rozwiązano", "naprawiono", "poprawiono",
        "lepsze", "optymalne", "stabilne", "bez problemów",
    ]

    # Best practice keywords (Polish)
    BEST_PRACTICE_KEYWORDS = [
        "zalecane", "najlepsze", "optymalne", "sprawdzone",
        "rekomendowane", "standardowe", "dobre praktyki",
    ]

    def generate_insights(
        self,
        similar_projects: List[SimilarProject],
        min_frequency: int = 2,
        min_confidence: float = 0.5,
    ) -> HistoricalInsights:
        """
        Generate comprehensive insights from similar projects.

        Args:
            similar_projects: List of similar projects to analyze
            min_frequency: Minimum occurrences for pattern to be considered
            min_confidence: Minimum confidence for insights

        Returns:
            HistoricalInsights with all categories
        """
        if not similar_projects:
            return HistoricalInsights(
                common_defects=[],
                success_patterns=[],
                best_practices=[],
                lessons_learned=[],
                cycle_time_stats=None,
                quality_metrics=None,
                analyzed_projects_count=0,
            )

        # Extract insights by category
        common_defects = self._analyze_common_defects(
            similar_projects, min_frequency, min_confidence
        )

        success_patterns = self._extract_success_patterns(
            similar_projects, min_frequency, min_confidence
        )

        best_practices = self._identify_best_practices(
            similar_projects, min_frequency, min_confidence
        )

        lessons_learned = self._extract_lessons_learned(
            similar_projects, min_frequency
        )

        # Calculate statistics
        cycle_time_stats = self._calculate_cycle_time_stats(similar_projects)
        quality_metrics = self._calculate_quality_metrics(similar_projects)

        return HistoricalInsights(
            common_defects=common_defects,
            success_patterns=success_patterns,
            best_practices=best_practices,
            lessons_learned=lessons_learned,
            cycle_time_stats=cycle_time_stats,
            quality_metrics=quality_metrics,
            analyzed_projects_count=len(similar_projects),
        )

    def analyze_defect_solutions(
        self,
        similar_projects: List[SimilarProject],
        defect_type: str,
    ) -> HistoricalInsights:
        """
        Analyze how similar projects solved a specific defect.

        Args:
            similar_projects: Projects that had the same defect
            defect_type: Defect type to analyze

        Returns:
            Insights focused on this specific defect
        """
        if not similar_projects:
            return HistoricalInsights(
                common_defects=[],
                success_patterns=[],
                best_practices=[],
                lessons_learned=[],
                analyzed_projects_count=0,
            )

        # Count successful resolutions
        resolution_count = 0
        for project in similar_projects:
            if project.quality_status.value == "good":
                resolution_count += 1

        success_rate = resolution_count / len(similar_projects) if similar_projects else 0.0

        # Create defect insight
        defect_insight = HistoricalInsight(
            insight_type=InsightType.COMMON_DEFECT,
            title=f"Analiza defektu: {defect_type}",
            description=f"Znaleziono {len(similar_projects)} podobnych projektów z tym defektem.",
            frequency=len(similar_projects),
            success_rate=success_rate,
            related_defect=defect_type,
            confidence=min(0.9, 0.5 + (len(similar_projects) / 20)),  # More projects = higher confidence
            source_project_ids=[p.project_id for p in similar_projects],
            recommendation=self._generate_defect_recommendation(
                defect_type, similar_projects
            ),
        )

        # Extract success patterns from resolved projects
        resolved_projects = [
            p for p in similar_projects
            if p.quality_status.value == "good"
        ]

        success_patterns = self._extract_success_patterns(
            resolved_projects, min_frequency=1, min_confidence=0.5
        )

        return HistoricalInsights(
            common_defects=[defect_insight],
            success_patterns=success_patterns,
            best_practices=[],
            lessons_learned=[],
            analyzed_projects_count=len(similar_projects),
        )

    # ========== Insight Extraction Methods ==========

    def _analyze_common_defects(
        self,
        projects: List[SimilarProject],
        min_frequency: int,
        min_confidence: float,
    ) -> List[HistoricalInsight]:
        """Identify defects that frequently occur in similar projects."""
        defect_counts = Counter()

        for project in projects:
            if project.notes:
                # Search for defect keywords in notes
                notes_lower = project.notes.lower()

                for defect_type, keywords in self.DEFECT_KEYWORDS.items():
                    if any(keyword in notes_lower for keyword in keywords):
                        defect_counts[defect_type] += 1

        # Create insights for common defects
        insights = []

        for defect_type, count in defect_counts.items():
            if count >= min_frequency:
                frequency_rate = count / len(projects)
                confidence = min(0.9, 0.5 + frequency_rate)

                if confidence >= min_confidence:
                    insight = HistoricalInsight(
                        insight_type=InsightType.COMMON_DEFECT,
                        title=f"Częsty defekt: {defect_type}",
                        description=f"Wystąpił w {count} z {len(projects)} podobnych projektów ({frequency_rate:.0%}).",
                        frequency=count,
                        related_defect=defect_type,
                        confidence=confidence,
                        warning="Zwróć uwagę na ten defekt w nowym projekcie.",
                    )
                    insights.append(insight)

        return insights

    def _extract_success_patterns(
        self,
        projects: List[SimilarProject],
        min_frequency: int,
        min_confidence: float,
    ) -> List[HistoricalInsight]:
        """Extract patterns that led to successful outcomes."""
        # Filter good quality projects
        good_projects = [
            p for p in projects
            if p.quality_status.value == "good"
        ]

        if len(good_projects) < min_frequency:
            return []

        insights = []

        # Analyze cycle time patterns
        if all(p.cycle_time for p in good_projects):
            avg_cycle_time = sum(p.cycle_time for p in good_projects) / len(good_projects)

            insight = HistoricalInsight(
                insight_type=InsightType.SUCCESS_PATTERN,
                title="Optymalny czas cyklu",
                description=f"Projekty o wysokiej jakości osiągały średni czas cyklu {avg_cycle_time:.1f}s.",
                frequency=len(good_projects),
                success_rate=1.0,
                confidence=min(0.9, 0.5 + (len(good_projects) / 20)),
                recommendation=f"Celuj w czas cyklu około {avg_cycle_time:.1f}s.",
            )
            insights.append(insight)

        # Search for success keywords in notes
        success_mentions = 0
        for project in good_projects:
            if project.notes:
                notes_lower = project.notes.lower()
                if any(keyword in notes_lower for keyword in self.SUCCESS_KEYWORDS):
                    success_mentions += 1

        if success_mentions >= min_frequency:
            insight = HistoricalInsight(
                insight_type=InsightType.SUCCESS_PATTERN,
                title="Udane wdrożenia",
                description=f"{success_mentions} projektów odnotowało sukces w notatkach.",
                frequency=success_mentions,
                success_rate=success_mentions / len(good_projects),
                confidence=0.7,
            )
            insights.append(insight)

        return insights

    def _identify_best_practices(
        self,
        projects: List[SimilarProject],
        min_frequency: int,
        min_confidence: float,
    ) -> List[HistoricalInsight]:
        """Identify best practices from high-quality projects."""
        # Only analyze top 20% by similarity
        sorted_projects = sorted(
            projects, key=lambda p: p.similarity_score, reverse=True
        )

        top_projects = sorted_projects[:max(1, len(sorted_projects) // 5)]

        insights = []

        # Search for best practice keywords
        practice_count = 0
        for project in top_projects:
            if project.notes:
                notes_lower = project.notes.lower()
                if any(keyword in notes_lower for keyword in self.BEST_PRACTICE_KEYWORDS):
                    practice_count += 1

        if practice_count >= min_frequency:
            insight = HistoricalInsight(
                insight_type=InsightType.BEST_PRACTICE,
                title="Sprawdzone praktyki",
                description=f"{practice_count} projektów wspomina o najlepszych praktykach.",
                frequency=practice_count,
                confidence=0.8,
                recommendation="Przejrzyj notatki tych projektów w poszukiwaniu szczegółów.",
            )
            insights.append(insight)

        return insights

    def _extract_lessons_learned(
        self,
        projects: List[SimilarProject],
        min_frequency: int,
    ) -> List[HistoricalInsight]:
        """Extract lessons learned from project notes."""
        # Look for projects with substantial notes
        projects_with_lessons = [
            p for p in projects
            if p.notes and len(p.notes) > 50  # At least 50 characters
        ]

        if len(projects_with_lessons) < min_frequency:
            return []

        insight = HistoricalInsight(
            insight_type=InsightType.LESSONS_LEARNED,
            title="Doświadczenia z podobnych projektów",
            description=f"{len(projects_with_lessons)} projektów zawiera szczegółowe notatki.",
            frequency=len(projects_with_lessons),
            confidence=0.6,
            recommendation="Przejrzyj notatki projektów, aby poznać szczegóły implementacji.",
            source_project_ids=[p.project_id for p in projects_with_lessons],
        )

        return [insight]

    # ========== Statistics Calculation ==========

    def _calculate_cycle_time_stats(
        self,
        projects: List[SimilarProject]
    ) -> Optional[Dict[str, float]]:
        """Calculate cycle time statistics."""
        cycle_times = [
            p.cycle_time for p in projects
            if p.cycle_time is not None
        ]

        if not cycle_times:
            return None

        return {
            "avg": statistics.mean(cycle_times),
            "min": min(cycle_times),
            "max": max(cycle_times),
            "std": statistics.stdev(cycle_times) if len(cycle_times) >= 2 else 0.0,
            "median": statistics.median(cycle_times),
        }

    def _calculate_quality_metrics(
        self,
        projects: List[SimilarProject]
    ) -> Optional[Dict[str, float]]:
        """Calculate quality metrics."""
        quality_counts = Counter()

        for project in projects:
            quality_counts[project.quality_status.value] += 1

        total = len(projects)

        return {
            "good_rate": quality_counts["good"] / total if total > 0 else 0.0,
            "acceptable_rate": quality_counts["acceptable"] / total if total > 0 else 0.0,
            "poor_rate": quality_counts["poor"] / total if total > 0 else 0.0,
            "total_count": total,
        }

    # ========== Helper Methods ==========

    def _generate_defect_recommendation(
        self,
        defect_type: str,
        projects: List[SimilarProject],
    ) -> str:
        """Generate recommendation based on defect resolution success rate."""
        resolved_count = sum(
            1 for p in projects
            if p.quality_status.value == "good"
        )

        success_rate = resolved_count / len(projects) if projects else 0.0

        if success_rate >= 0.8:
            return f"Defekt {defect_type} był często rozwiązywany ({success_rate:.0%} sukcesu). Przejrzyj parametry udanych projektów."
        elif success_rate >= 0.5:
            return f"Defekt {defect_type} był czasami rozwiązywany ({success_rate:.0%} sukcesu). Wymagana może być analiza przypadku."
        else:
            return f"Defekt {defect_type} rzadko był rozwiązywany ({success_rate:.0%} sukcesu). Może wymagać konsultacji eksperta."
