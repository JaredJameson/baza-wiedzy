"""
CAD Processor for ARGUS - Adapted from INJECTWISE
Processes STEP/IGES files to extract geometry parameters for injection molding

Phase 4D: INJECTWISE Integration - CAD Upload & Auto-Extraction
"""

import logging
from typing import Dict, Any, Optional
import numpy as np
import trimesh

# Import wall thickness analyzer
from argus.services.wall_thickness_analyzer import WallThicknessAnalyzer

logger = logging.getLogger(__name__)

# Try to import PythonOCC (pythonocc-core)
try:
    from OCC.Core.STEPControl import STEPControl_Reader
    from OCC.Core.IGESControl import IGESControl_Reader
    from OCC.Core.IFSelect import IFSelect_RetDone
    from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh
    from OCC.Core.BRep import BRep_Tool
    from OCC.Core.TopExp import TopExp_Explorer
    from OCC.Core.TopAbs import TopAbs_FACE
    from OCC.Core.TopoDS import Face as topods_Face
    from OCC.Core.BRepGProp import brepgprop_VolumeProperties, brepgprop_SurfaceProperties
    from OCC.Core.GProp import GProp_GProps
    from OCC.Core.Bnd import Bnd_Box
    from OCC.Core.BRepBndLib import brepbndlib_Add
    PYTHONOCC_AVAILABLE = True
except ImportError:
    PYTHONOCC_AVAILABLE = False
    logger.warning(
        "PythonOCC not available - STEP/IGES import disabled. "
        "Install via conda: conda install -c conda-forge pythonocc-core"
    )


class CADProcessor:
    """
    Process STEP/IGES files to extract geometry for injection molding analysis

    Adapted from INJECTWISE step_processor.py - simplified for ARGUS process focus
    """

    def __init__(self):
        if not PYTHONOCC_AVAILABLE:
            raise ImportError(
                "PythonOCC is required for CAD processing. "
                "Install via conda:\n"
                "  conda install -c conda-forge pythonocc-core"
            )

    def process_cad_file(self, file_path: str) -> Dict[str, Any]:
        """
        Process STEP or IGES file and extract geometry parameters

        Args:
            file_path: Path to CAD file (.step, .stp, .iges, .igs)

        Returns:
            dict: {
                'success': bool,
                'mesh': trimesh.Trimesh or None,
                'geometry_params': dict or None,
                'error': str or None
            }
        """
        try:
            # Determine file type
            file_path_lower = file_path.lower()
            is_step = file_path_lower.endswith(('.step', '.stp'))
            is_iges = file_path_lower.endswith(('.iges', '.igs'))

            if not (is_step or is_iges):
                return {
                    'success': False,
                    'mesh': None,
                    'geometry_params': None,
                    'wall_thickness_analysis': None,
                    'error': 'Unsupported file format. Supported: .step, .stp, .iges, .igs'
                }

            # Read CAD file
            logger.info(f"Reading CAD file: {file_path}")
            shape = self._read_step(file_path) if is_step else self._read_iges(file_path)

            if shape is None:
                return {
                    'success': False,
                    'mesh': None,
                    'geometry_params': None,
                    'error': 'Failed to read CAD file. File may be corrupted or incompatible.'
                }

            # Validate shape
            validation = self._validate_shape(shape)
            if not validation['valid']:
                error_msg = '; '.join(validation['errors'])
                return {
                    'success': False,
                    'mesh': None,
                    'geometry_params': None,
                    'error': f"Invalid CAD shape: {error_msg}"
                }

            # Extract mesh (tesselation)
            logger.info("Extracting mesh from CAD shape...")
            mesh = self._extract_trimesh(shape)

            if mesh is None or len(mesh.vertices) == 0:
                return {
                    'success': False,
                    'mesh': None,
                    'geometry_params': None,
                    'error': 'Failed to extract mesh from CAD shape'
                }

            # Calculate geometry parameters
            logger.info("Calculating geometry parameters...")
            geometry_params = self._calculate_geometry_params(shape, mesh)

            # Perform wall thickness analysis (ray-casting method)
            logger.info("Analyzing wall thickness from geometry...")
            wall_thickness_result = None
            try:
                analyzer = WallThicknessAnalyzer(mesh, num_samples=100)
                wall_thickness_result = analyzer.analyze()
                if wall_thickness_result['success']:
                    logger.info(
                        f"Wall thickness extracted: "
                        f"min={wall_thickness_result['min_thickness']:.3f}mm, "
                        f"avg={wall_thickness_result['avg_thickness']:.3f}mm, "
                        f"max={wall_thickness_result['max_thickness']:.3f}mm"
                    )
            except Exception as e:
                logger.warning(f"Wall thickness analysis failed: {e}")
                wall_thickness_result = None

            logger.info(
                f"CAD processing successful: {len(mesh.vertices)} vertices, "
                f"{len(mesh.faces)} faces"
            )

            return {
                'success': True,
                'mesh': mesh,
                'geometry_params': geometry_params,
                'wall_thickness_analysis': wall_thickness_result,
                'error': None
            }

        except Exception as e:
            logger.error(f"Error processing CAD file: {e}", exc_info=True)
            return {
                'success': False,
                'mesh': None,
                'geometry_params': None,
                'wall_thickness_analysis': None,
                'error': str(e)
            }

    def _read_step(self, file_path: str):
        """Read STEP file and return OpenCASCADE shape"""
        reader = STEPControl_Reader()
        status = reader.ReadFile(file_path)

        if status == IFSelect_RetDone:
            reader.TransferRoots()
            shape = reader.OneShape()
            return shape
        return None

    def _read_iges(self, file_path: str):
        """Read IGES file and return OpenCASCADE shape"""
        reader = IGESControl_Reader()
        status = reader.ReadFile(file_path)

        if status == IFSelect_RetDone:
            reader.TransferRoots()
            shape = reader.OneShape()
            return shape
        return None

    def _extract_trimesh(self, shape) -> Optional[trimesh.Trimesh]:
        """
        Extract trimesh from OpenCASCADE shape

        Uses coarse tesselation (0.1mm deflection) for fast processing.
        Sufficient for injection molding geometry metrics (volume, area, thickness).
        """
        try:
            # Coarse tesselation: 0.1mm deflection is plenty for molding metrics
            # 0.01mm was 10x slower with no meaningful gain for our use case
            mesh = BRepMesh_IncrementalMesh(shape, 0.1)
            mesh.Perform()

            vertices = []
            faces = []
            vertex_map = {}
            vertex_count = 0

            # Explore faces and extract triangulation
            explorer = TopExp_Explorer(shape, TopAbs_FACE)
            while explorer.More():
                face = topods_Face(explorer.Current())
                location = face.Location()
                facing = BRep_Tool.Triangulation(face, location)

                if facing:
                    # Extract vertices
                    for i in range(1, facing.NbNodes() + 1):
                        pt = facing.Node(i)
                        vertex = [pt.X(), pt.Y(), pt.Z()]
                        vertex_key = tuple(vertex)

                        if vertex_key not in vertex_map:
                            vertex_map[vertex_key] = vertex_count
                            vertices.append(vertex)
                            vertex_count += 1

                    # Extract triangles
                    for i in range(1, facing.NbTriangles() + 1):
                        triangle = facing.Triangle(i)
                        n1, n2, n3 = triangle.Get()

                        v1 = facing.Node(n1)
                        v2 = facing.Node(n2)
                        v3 = facing.Node(n3)

                        idx1 = vertex_map[tuple([v1.X(), v1.Y(), v1.Z()])]
                        idx2 = vertex_map[tuple([v2.X(), v2.Y(), v2.Z()])]
                        idx3 = vertex_map[tuple([v3.X(), v3.Y(), v3.Z()])]

                        faces.append([idx1, idx2, idx3])

                explorer.Next()

            # Create trimesh
            if len(vertices) > 0 and len(faces) > 0:
                return trimesh.Trimesh(vertices=vertices, faces=faces)
            return None

        except Exception as e:
            logger.error(f"Error extracting trimesh: {e}", exc_info=True)
            return None

    def _calculate_geometry_params(self, shape, mesh: trimesh.Trimesh) -> Dict[str, Any]:
        """
        Calculate geometry parameters for injection molding

        ARGUS needs: wall_thickness, flow_length, projected_area

        Returns:
            dict: {
                'wall_thickness_nominal': float,  # mm (characteristic thickness)
                'flow_length': float,  # mm (longest dimension)
                'projected_area': float,  # cm²
                'volume': float,  # mm³
                'surface_area': float,  # mm²
                'dimensions': [float, float, float],  # [length, width, height] mm
                'mesh_vertices': int,
                'mesh_faces': int
            }
        """
        # Volume and surface area from OpenCASCADE (exact B-Rep calculations)
        props = GProp_GProps()
        brepgprop_VolumeProperties(shape, props)
        volume_mm3 = props.Mass()  # mm³

        surf_props = GProp_GProps()
        brepgprop_SurfaceProperties(shape, surf_props)
        surface_area_mm2 = surf_props.Mass()  # mm²

        # Bounding box
        bbox = Bnd_Box()
        brepbndlib_Add(shape, bbox)
        xmin, ymin, zmin, xmax, ymax, zmax = bbox.Get()

        dimensions = [xmax - xmin, ymax - ymin, zmax - zmin]

        # Wall thickness estimation (characteristic thickness = volume / surface_area)
        # This is a simplified approach - Phase 2 will add ray-casting for precise analysis
        characteristic_thickness = (volume_mm3 / surface_area_mm2) if surface_area_mm2 > 0 else 0

        # Flow length estimation: longest dimension (conservative)
        flow_length_mm = max(dimensions)

        # Projected area: maximum of XY, XZ, YZ projections (for clamping force)
        projected_area_cm2 = self._calculate_projected_area(dimensions)

        return {
            'wall_thickness_nominal': round(characteristic_thickness, 2),  # mm
            'flow_length': round(flow_length_mm, 2),  # mm
            'projected_area': round(projected_area_cm2, 2),  # cm²
            'volume': round(volume_mm3, 2),  # mm³
            'surface_area': round(surface_area_mm2, 2),  # mm²
            'dimensions': [round(d, 2) for d in dimensions],  # [length, width, height] mm
            'mesh_vertices': len(mesh.vertices),
            'mesh_faces': len(mesh.faces)
        }

    def _calculate_projected_area(self, dimensions: list) -> float:
        """
        Calculate maximum projected area in cm²

        For clamping force calculation: F = P × A_projected
        """
        l, w, h = dimensions
        xy_area = l * w
        xz_area = l * h
        yz_area = w * h
        max_area_mm2 = max(xy_area, xz_area, yz_area)
        return max_area_mm2 / 100  # Convert mm² to cm²

    def calculate_geometry_fingerprint(
        self,
        geometry_params: Dict[str, Any],
        wall_thickness_analysis: Optional[Dict[str, Any]] = None,
        material_density: float = 1.0
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive geometry fingerprint for similarity matching.

        Phase 5: Geometry Similarity System

        Args:
            geometry_params: Output from _calculate_geometry_params
            wall_thickness_analysis: Optional output from WallThicknessAnalyzer
            material_density: Material density in g/cm³ (default: 1.0)

        Returns:
            dict: Comprehensive geometry fingerprint with 17+ metrics
        """
        # Extract basic dimensions
        dims = geometry_params['dimensions']
        length = max(dims)
        width = sorted(dims)[1]
        height = min(dims)

        volume_mm3 = geometry_params['volume']
        surface_area_mm2 = geometry_params['surface_area']

        # Wall thickness - prefer ray-casting analysis if available
        if wall_thickness_analysis and wall_thickness_analysis.get('success'):
            wall_min = wall_thickness_analysis['min_thickness']
            wall_avg = wall_thickness_analysis['avg_thickness']
            wall_max = wall_thickness_analysis['max_thickness']
            wall_std = wall_thickness_analysis.get('std_thickness', 0.0)
        else:
            # Fallback to characteristic thickness
            wall_avg = geometry_params['wall_thickness_nominal']
            wall_min = wall_avg * 0.8  # Estimate
            wall_max = wall_avg * 1.2  # Estimate
            wall_std = wall_avg * 0.1  # Estimate

        # Derived metrics
        flow_length = geometry_params['flow_length']
        projected_area_cm2 = geometry_params['projected_area']

        # Shape complexity indicators
        bounding_box_volume = length * width * height
        shape_factor = volume_mm3 / bounding_box_volume if bounding_box_volume > 0 else 0

        aspect_ratio = length / min(width, height) if min(width, height) > 0 else 0
        slenderness = length / (width * height) ** 0.5 if (width * height) > 0 else 0

        surface_to_volume_ratio = surface_area_mm2 / volume_mm3 if volume_mm3 > 0 else 0

        flow_thickness_ratio = flow_length / wall_avg if wall_avg > 0 else 0

        # Calculate 3D diagonal
        diagonal = (length**2 + width**2 + height**2) ** 0.5

        # Mass calculation
        volume_cm3 = volume_mm3 / 1000
        mass_g = volume_cm3 * material_density

        # Compactness (sphericity)
        compactness = min(dims) / max(dims) if max(dims) > 0 else 0

        # Complexity score (0-1, higher = more complex)
        complexity = 1.0 - shape_factor

        # Thin-wall indicator
        is_thin_wall = (wall_avg < 2.0) and (flow_thickness_ratio > 100)

        # Shell-like indicator
        is_shell = surface_to_volume_ratio > 2.0

        fingerprint = {
            # Volume and Mass
            'volume_mm3': round(volume_mm3, 2),
            'mass_g': round(mass_g, 2),
            'density_g_cm3': material_density,

            # Dimensions
            'length_mm': round(length, 2),
            'width_mm': round(width, 2),
            'height_mm': round(height, 2),
            'diagonal_mm': round(diagonal, 2),

            # Wall Thickness (CRITICAL for matching)
            'wall_thickness_min_mm': round(wall_min, 3),
            'wall_thickness_avg_mm': round(wall_avg, 3),
            'wall_thickness_max_mm': round(wall_max, 3),
            'wall_thickness_std_mm': round(wall_std, 3),

            # Surface and Area
            'surface_area_mm2': round(surface_area_mm2, 2),
            'projected_area_cm2': round(projected_area_cm2, 2),
            'surface_to_volume_ratio': round(surface_to_volume_ratio, 4),

            # Flow Characteristics (CRITICAL for matching)
            'flow_length_mm': round(flow_length, 2),
            'flow_thickness_ratio': round(flow_thickness_ratio, 2),

            # Shape Complexity
            'shape_factor': round(shape_factor, 3),
            'aspect_ratio': round(aspect_ratio, 2),
            'slenderness': round(slenderness, 3),
            'compactness': round(compactness, 3),
            'complexity': round(complexity, 3),

            # Indicators
            'is_thin_wall': is_thin_wall,
            'is_shell': is_shell,

            # Mesh info
            'mesh_vertices': geometry_params['mesh_vertices'],
            'mesh_faces': geometry_params['mesh_faces'],
        }

        logger.info(f"Geometry fingerprint calculated: L/t={flow_thickness_ratio:.1f}, "
                   f"complexity={complexity:.2f}")

        return fingerprint

    def _validate_shape(self, shape) -> Dict[str, Any]:
        """Validate CAD shape integrity"""
        errors = []
        warnings = []

        if shape.IsNull():
            errors.append("Shape is null")

        # Count faces
        face_count = 0
        explorer = TopExp_Explorer(shape, TopAbs_FACE)
        while explorer.More():
            face_count += 1
            explorer.Next()

        if face_count == 0:
            errors.append("No faces found in shape")

        if face_count > 100000:
            warnings.append(
                f"Very complex model ({face_count} faces) - processing may be slow"
            )

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
            'face_count': face_count
        }


# Example usage (for testing)
if __name__ == "__main__":
    # Test with a STEP file
    processor = CADProcessor()
    result = processor.process_cad_file("/path/to/test.step")

    if result['success']:
        print("✅ CAD processing successful!")
        print(f"Geometry parameters: {result['geometry_params']}")
        print(f"Mesh: {len(result['mesh'].vertices)} vertices")
    else:
        print(f"❌ CAD processing failed: {result['error']}")
