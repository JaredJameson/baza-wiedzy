"""
Wall Thickness Analyzer for ARGUS - Adapted from INJECTWISE

PROCESS-FOCUSED ANALYSIS (not DFM):
- Extracts min/max/avg wall thickness from CAD mesh
- Uses ray-casting for precise measurements
- Returns numerical values only (no design recommendations)

Phase 4D: INJECTWISE Integration - Wall Thickness Analysis
"""

import logging
from typing import Dict, Any, Optional, List
import numpy as np
import trimesh
from trimesh.ray.ray_triangle import RayMeshIntersector

logger = logging.getLogger(__name__)


class WallThicknessAnalyzer:
    """
    Analyze wall thickness using ray-casting method.

    ARGUS Focus: Extract PROCESS parameters (min/max/avg thickness)
    NOT: Design recommendations or DFM analysis
    """

    def __init__(
        self,
        mesh: trimesh.Trimesh,
        num_samples: int = 500,
        max_ray_distance: float = 100.0
    ):
        """
        Initialize wall thickness analyzer.

        Args:
            mesh: Trimesh object to analyze
            num_samples: Number of surface points to sample for thickness measurement
            max_ray_distance: Maximum distance to cast rays (mm)
        """
        self.mesh = mesh
        self.num_samples = num_samples
        self.max_ray_distance = max_ray_distance

        # Results storage
        self.thickness_measurements = []
        self.mesh_intersector = None
        self.adaptive_offset = 0.001  # Will be calculated based on mesh scale

    def analyze(self) -> Dict[str, Any]:
        """
        Perform wall thickness analysis.

        Returns:
            dict: {
                'success': bool,
                'min_thickness': float,  # mm
                'max_thickness': float,  # mm
                'avg_thickness': float,  # mm
                'median_thickness': float,  # mm
                'std_thickness': float,  # mm
                'percentiles': dict,  # P10, P25, P50, P75, P90
                'sample_count': int,
                'error': str or None
            }
        """
        try:
            logger.info(f"Starting wall thickness analysis with {self.num_samples} samples")

            # Fix mesh normals
            self.mesh.fix_normals()

            # Calculate adaptive offset based on mesh scale
            self._calculate_adaptive_offset()

            # Sample points on surface
            logger.info("Sampling surface points...")
            sample_points, face_indices = self.mesh.sample(self.num_samples, return_index=True)
            normals = self.mesh.face_normals[face_indices]

            # Perform ray casting
            logger.info("Performing ray casting...")
            self.mesh_intersector = RayMeshIntersector(self.mesh)
            self.thickness_measurements = self._cast_rays_batch(sample_points, normals)

            # Calculate statistics
            logger.info("Calculating statistics...")
            statistics = self._calculate_statistics()

            logger.info(
                f"Wall thickness analysis complete: "
                f"min={statistics['min_thickness']:.3f}mm, "
                f"max={statistics['max_thickness']:.3f}mm, "
                f"avg={statistics['avg_thickness']:.3f}mm"
            )

            return {
                'success': True,
                **statistics,
                'error': None
            }

        except Exception as e:
            logger.error(f"Wall thickness analysis failed: {e}", exc_info=True)
            return {
                'success': False,
                'min_thickness': None,
                'max_thickness': None,
                'avg_thickness': None,
                'median_thickness': None,
                'std_thickness': None,
                'percentiles': {},
                'sample_count': 0,
                'error': str(e)
            }

    def _calculate_adaptive_offset(self):
        """
        Calculate adaptive offset based on mesh geometry.

        Offset must be smaller than smallest features to prevent self-intersection.
        Uses 1% of minimum edge length, bounded between 1-50 microns.
        """
        edge_lengths = self.mesh.edges_unique_length
        min_edge = np.percentile(edge_lengths, 5)  # 5th percentile to avoid outliers

        # Calculate offset as 1% of minimum edge length
        mesh_based_offset = min_edge * 0.01
        self.adaptive_offset = np.clip(
            mesh_based_offset,
            0.001,   # Min: 1 micron (0.001mm)
            0.05     # Max: 50 microns (0.05mm)
        )

        logger.info(
            f"Adaptive offset: {self.adaptive_offset:.6f}mm "
            f"({self.adaptive_offset*1000:.3f} microns)"
        )

    def _cast_rays_batch(self, points: np.ndarray, normals: np.ndarray) -> List[float]:
        """
        Cast rays for a batch of points and measure wall thickness.

        Args:
            points: Surface points to measure from
            normals: Surface normals at each point

        Returns:
            List of thickness measurements (mm)
        """
        thickness_values = []

        for point, normal in zip(points, normals):
            # Cast ray in both directions
            thickness_forward = self._cast_single_ray(point, normal)
            thickness_backward = self._cast_single_ray(point, -normal)

            # Determine actual thickness (take minimum of both directions)
            if thickness_forward is not None and thickness_backward is not None:
                thickness = min(thickness_forward, thickness_backward)
            elif thickness_forward is not None:
                thickness = thickness_forward
            elif thickness_backward is not None:
                thickness = thickness_backward
            else:
                thickness = None

            if thickness is not None:
                thickness_values.append(thickness)

        return thickness_values

    def _cast_single_ray(self, origin: np.ndarray, direction: np.ndarray) -> Optional[float]:
        """
        Cast a single ray and return distance to closest valid hit.

        Args:
            origin: Ray origin point
            direction: Ray direction vector

        Returns:
            Distance to closest hit (mm) or None if no valid intersection
        """
        # Offset origin slightly to avoid self-intersection
        offset_origin = origin + direction * self.adaptive_offset

        # Cast ray - returns ALL intersections
        locations, index_ray, index_tri = self.mesh_intersector.intersects_location(
            ray_origins=[offset_origin],
            ray_directions=[direction]
        )

        if len(locations) == 0:
            return None

        # Find CLOSEST valid intersection
        distances = np.array([np.linalg.norm(loc - origin) for loc in locations])

        # Filter out invalid distances
        # Min threshold: 2x offset to avoid numerical issues
        # Max threshold: max_ray_distance
        min_threshold = self.adaptive_offset * 2.0
        max_threshold = self.max_ray_distance

        valid_mask = (distances > min_threshold) & (distances < max_threshold)

        if not np.any(valid_mask):
            return None

        # Return closest valid distance
        valid_distances = distances[valid_mask]
        closest_distance = np.min(valid_distances)

        return float(closest_distance)

    def _calculate_statistics(self) -> Dict[str, Any]:
        """
        Calculate thickness statistics.

        Returns:
            dict: Statistical summary of thickness measurements
        """
        if not self.thickness_measurements:
            return {
                'min_thickness': 0.0,
                'max_thickness': 0.0,
                'avg_thickness': 0.0,
                'median_thickness': 0.0,
                'std_thickness': 0.0,
                'percentiles': {},
                'sample_count': 0
            }

        thicknesses = np.array(self.thickness_measurements)

        return {
            'min_thickness': float(np.min(thicknesses)),
            'max_thickness': float(np.max(thicknesses)),
            'avg_thickness': float(np.mean(thicknesses)),
            'median_thickness': float(np.median(thicknesses)),
            'std_thickness': float(np.std(thicknesses)),
            'percentiles': {
                'p10': float(np.percentile(thicknesses, 10)),
                'p25': float(np.percentile(thicknesses, 25)),
                'p50': float(np.percentile(thicknesses, 50)),
                'p75': float(np.percentile(thicknesses, 75)),
                'p90': float(np.percentile(thicknesses, 90))
            },
            'sample_count': len(thicknesses)
        }


# Example usage
if __name__ == "__main__":
    # Test with a sample mesh
    import trimesh

    # Load mesh from file
    mesh = trimesh.load("path/to/mesh.stl")

    # Analyze wall thickness
    analyzer = WallThicknessAnalyzer(mesh, num_samples=500)
    result = analyzer.analyze()

    if result['success']:
        print("✅ Wall thickness analysis successful!")
        print(f"Min: {result['min_thickness']:.3f}mm")
        print(f"Max: {result['max_thickness']:.3f}mm")
        print(f"Avg: {result['avg_thickness']:.3f}mm")
        print(f"Median: {result['median_thickness']:.3f}mm")
        print(f"Std: {result['std_thickness']:.3f}mm")
        print(f"Samples: {result['sample_count']}")
    else:
        print(f"❌ Analysis failed: {result['error']}")
