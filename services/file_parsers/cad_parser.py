"""
CAD file parser for extracting geometry data.

Reuses existing CADProcessor from geometry similarity system (Phase 1).
"""

from pathlib import Path
from typing import Dict, Optional

from argus.services.cad_processor import CADProcessor


class CADParser:
    """
    Parse CAD files to extract geometry fingerprint.

    Wraps existing CADProcessor from Phase 1 Geometry Similarity.
    """

    def __init__(self):
        self.processor = CADProcessor()

    async def parse_cad_file(self, file_path: str) -> Dict:
        """
        Extract geometry data from CAD file.

        Uses existing CADProcessor (Phase 1 Geometry Similarity).

        Args:
            file_path: Absolute path to CAD file (STEP, IGES, STL, NX PRT)

        Returns:
            {
                "volume_mm3": float,
                "surface_area_mm2": float,
                "wall_thickness_mm": float,
                "flow_length_mm": float,
                "aspect_ratio": float,
                "surface_to_volume_ratio": float,
                "bounding_box": {
                    "length_mm": float,
                    "width_mm": float,
                    "height_mm": float
                },
                "complexity_score": float,
                "has_undercuts": bool,
                "estimated_cavities": int,
                # ... more geometry metrics from CADProcessor
            }

        Raises:
            FileNotFoundError: If CAD file doesn't exist
            ValueError: If CAD file format is unsupported or corrupt
        """
        # Validate file exists
        cad_path = Path(file_path)
        if not cad_path.exists():
            raise FileNotFoundError(f"CAD file not found: {file_path}")

        # Process CAD file with existing processor
        try:
            geometry_data = await self.processor.process_cad_file(file_path)
            return geometry_data

        except Exception as e:
            raise ValueError(f"Failed to parse CAD file: {str(e)}")

    def get_supported_formats(self) -> list:
        """
        Get list of supported CAD formats.

        Returns:
            List of supported extensions: ['.step', '.stp', '.iges', '.igs', '.stl', '.prt']
        """
        return ['.step', '.stp', '.iges', '.igs', '.stl', '.prt']
