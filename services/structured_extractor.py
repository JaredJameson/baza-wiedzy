"""
Structured Data Extractor

Parses Vision API responses and extracts structured data:
- Mathematical formulas (LaTeX)
- Data tables (structured rows/columns)
- Diagrams (descriptions, components)
- Process parameters (values, ranges, units)

Works as extension to multimodal_book_importer.py

Author: ARGUS Team
Date: 2026-02-05
Phase: 3.4 - Structured Extraction
"""

import re
import json
import logging
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from argus.db.models import (
    ExtractedFormula, ExtractedTable, ExtractedDiagram, ExtractedParameter
)


logger = logging.getLogger(__name__)


@dataclass
class StructuredPageData:
    """Structured data extracted from a single page."""
    formulas: List[Dict[str, Any]]
    tables: List[Dict[str, Any]]
    diagrams: List[Dict[str, Any]]
    parameters: List[Dict[str, Any]]


class StructuredExtractor:
    """
    Extract structured data from Vision API responses.

    Converts raw text/JSON from Claude Vision into structured database records.
    """

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    def build_structured_prompt(
        self,
        page_num: int,
        has_images: bool,
        has_tables: bool,
        has_formulas: bool,
        book_title: str,
        category: str
    ) -> str:
        """
        Build Vision API prompt for structured extraction.

        Returns prompt that requests JSON output with specific structure.
        """
        prompt_parts = [
            f"You are extracting STRUCTURED DATA from page {page_num} of '{book_title}'.",
            f"Category: {category}",
            "",
            "Extract data in the following JSON format:",
            "```json",
            "{",
            '  "section": {"number": "5.2.3", "name": "Chapter 5: Cooling"},',
            '  "formulas": [',
            "    {",
            '      "number": "Eq. 7-12",',
            '      "name": "Shear Rate Calculation",',
            '      "latex": "\\\\dot{\\\\gamma} = \\\\frac{4Q}{\\\\pi R^3}",',
            '      "variables": {',
            '        "gamma_dot": {"name": "Shear rate", "unit": "1/s"},',
            '        "Q": {"name": "Flow rate", "unit": "cm³/s"},',
            '        "R": {"name": "Channel radius", "unit": "mm"}',
            "      },",
            '      "application": "Calculate shear rate in circular channel",',
            '      "constraints": "Assumes Newtonian fluid"',
            "    }",
            "  ],",
            '  "tables": [',
            "    {",
            '      "number": "Table 5-3",',
            '      "title": "Processing Temperatures for Common Materials",',
            '      "columns": ["Material", "Melt Temp (°C)", "Mold Temp (°C)"],',
            '      "rows": [',
            '        {"Material": "PA66", "Melt Temp (°C)": 280, "Mold Temp (°C)": 80},',
            '        {"Material": "PC", "Melt Temp (°C)": 300, "Mold Temp (°C)": 90}',
            "      ],",
            '      "notes": "Values are typical ranges"',
            "    }",
            "  ],",
            '  "diagrams": [',
            "    {",
            '      "number": "Fig. 4-50",',
            '      "title": "Hot manifold for 96-cavity stack mold",',
            '      "type": "schematic",',
            '      "description": "Manifold plate with groove pattern delivering melt...",',
            '      "components": ["manifold plate", "melt channels", "nozzles"],',
            '      "data": null',
            "    }",
            "  ],",
            '  "parameters": [',
            "    {",
            '      "name": "Injection Pressure",',
            '      "value": "150-180 MPa",',
            '      "min": 150,',
            '      "max": 180,',
            '      "typical": 165,',
            '      "unit": "MPa",',
            '      "material": "PA66",',
            '      "process_stage": "injection",',
            '      "conditions": "For thick-walled parts (>3mm)"',
            "    }",
            "  ],",
            '  "text": "Full text content of the page..."',
            "}",
            "```",
            ""
        ]

        if has_formulas:
            prompt_parts.extend([
                "FORMULAS:",
                "- Extract ALL mathematical equations",
                "- Convert to LaTeX notation (use proper escaping: \\\\frac, \\\\dot, etc.)",
                "- Define ALL variables with names and units",
                "- Include equation number if present",
                "- Note application and constraints",
                ""
            ])

        if has_tables:
            prompt_parts.extend([
                "TABLES:",
                "- Extract ALL data tables",
                "- Preserve column headers exactly",
                "- Convert all rows to structured JSON objects",
                "- Keep numeric values as numbers (not strings)",
                "- Include table number and title",
                "- Note footer/asterisk annotations",
                ""
            ])

        if has_images:
            prompt_parts.extend([
                "DIAGRAMS:",
                "- Describe each figure/diagram in detail",
                "- Identify type (schematic, photo, graph, flowchart)",
                "- List all visible components and labels",
                "- If graph/chart: extract data points as JSON",
                "- Include figure number and caption",
                ""
            ])

        prompt_parts.extend([
            "PARAMETERS:",
            "- Extract ALL process parameters mentioned",
            "- Include: name, value/range, unit",
            "- Note applicable material and process stage",
            "- Include conditions or special notes",
            "",
            "TEXT:",
            "- Include full text content for RAG embeddings",
            "",
            "CRITICAL:",
            "- Output VALID JSON only",
            "- Use null for missing data",
            "- Escape special characters properly",
            "- Be thorough - don't skip any formulas, tables, or parameters"
        ])

        return "\n".join(prompt_parts)

    def parse_vision_response(
        self,
        response_text: str,
        page_num: int
    ) -> Tuple[str, StructuredPageData]:
        """
        Parse Vision API JSON response into structured data.

        Returns:
            (text_content, structured_data)
        """
        # Try to extract JSON from response
        json_match = re.search(r'```json\s*(\{.*?\})\s*```', response_text, re.DOTALL)

        if not json_match:
            # Fallback: try to parse entire response as JSON
            try:
                data = json.loads(response_text)
            except json.JSONDecodeError:
                logger.warning(f"Page {page_num}: Failed to parse JSON, using text only")
                return response_text, StructuredPageData(
                    formulas=[],
                    tables=[],
                    diagrams=[],
                    parameters=[]
                )
        else:
            try:
                data = json.loads(json_match.group(1))
            except json.JSONDecodeError:
                logger.warning(f"Page {page_num}: Invalid JSON in response")
                return response_text, StructuredPageData(
                    formulas=[],
                    tables=[],
                    diagrams=[],
                    parameters=[]
                )

        # Extract text content
        text = data.get('text', response_text)

        # Extract structured data
        structured = StructuredPageData(
            formulas=data.get('formulas', []),
            tables=data.get('tables', []),
            diagrams=data.get('diagrams', []),
            parameters=data.get('parameters', [])
        )

        logger.info(
            f"Page {page_num}: Extracted {len(structured.formulas)} formulas, "
            f"{len(structured.tables)} tables, {len(structured.diagrams)} diagrams, "
            f"{len(structured.parameters)} parameters"
        )

        return text, structured

    async def save_structured_data(
        self,
        book_id: UUID,
        page_id: UUID,
        page_num: int,
        section_name: Optional[str],
        structured_data: StructuredPageData
    ) -> Dict[str, int]:
        """
        Save structured data to database.

        Returns:
            Counts of saved records by type
        """
        counts = {
            "formulas": 0,
            "tables": 0,
            "diagrams": 0,
            "parameters": 0
        }

        # Save formulas
        for formula_data in structured_data.formulas:
            formula = ExtractedFormula(
                book_id=book_id,
                page_id=page_id,
                formula_number=formula_data.get('number'),
                name=formula_data.get('name', 'Unnamed Formula'),
                category=self._categorize_formula(formula_data.get('name', '')),
                latex=formula_data.get('latex', ''),
                plain_text=formula_data.get('plain_text'),
                variables=formula_data.get('variables', {}),
                section_name=section_name,
                page_number=page_num,
                application=formula_data.get('application'),
                constraints=formula_data.get('constraints'),
                extraction_confidence=0.95
            )
            self.db.add(formula)
            counts["formulas"] += 1

        # Save tables
        for table_data in structured_data.tables:
            table = ExtractedTable(
                book_id=book_id,
                page_id=page_id,
                table_number=table_data.get('number'),
                title=table_data.get('title', 'Unnamed Table'),
                category=self._categorize_table(table_data.get('title', '')),
                columns=table_data.get('columns', []),
                rows=table_data.get('rows', []),
                section_name=section_name,
                page_number=page_num,
                caption=table_data.get('caption'),
                notes=table_data.get('notes'),
                row_count=len(table_data.get('rows', [])),
                extraction_confidence=0.95
            )
            self.db.add(table)
            counts["tables"] += 1

        # Save diagrams
        for diagram_data in structured_data.diagrams:
            diagram = ExtractedDiagram(
                book_id=book_id,
                page_id=page_id,
                figure_number=diagram_data.get('number'),
                title=diagram_data.get('title', 'Unnamed Diagram'),
                category=self._categorize_diagram(diagram_data.get('title', '')),
                description=diagram_data.get('description', ''),
                components=diagram_data.get('components', []),
                data_points=diagram_data.get('data'),
                section_name=section_name,
                page_number=page_num,
                caption=diagram_data.get('caption'),
                diagram_type=diagram_data.get('type', 'unknown'),
                extraction_confidence=0.95
            )
            self.db.add(diagram)
            counts["diagrams"] += 1

        # Save parameters
        for param_data in structured_data.parameters:
            param = ExtractedParameter(
                book_id=book_id,
                page_id=page_id,
                name=param_data.get('name', 'Unnamed Parameter'),
                standard_name=self._normalize_parameter_name(param_data.get('name', '')),
                category=self._categorize_parameter(param_data.get('name', '')),
                value=param_data.get('value'),
                min_value=param_data.get('min'),
                max_value=param_data.get('max'),
                typical_value=param_data.get('typical'),
                unit=param_data.get('unit'),
                material=param_data.get('material'),
                process_stage=param_data.get('process_stage'),
                conditions=param_data.get('conditions'),
                section_name=section_name,
                page_number=page_num,
                extraction_confidence=0.95
            )
            self.db.add(param)
            counts["parameters"] += 1

        await self.db.commit()

        return counts

    # Helper methods for categorization

    def _categorize_formula(self, name: str) -> Optional[str]:
        """Categorize formula based on name."""
        name_lower = name.lower()
        if any(word in name_lower for word in ['flow', 'shear', 'viscosity']):
            return 'flow'
        elif any(word in name_lower for word in ['cool', 'heat', 'temperature']):
            return 'cooling'
        elif any(word in name_lower for word in ['pressure', 'force', 'clamp']):
            return 'pressure'
        elif any(word in name_lower for word in ['shrink', 'warpage', 'dimension']):
            return 'shrinkage'
        return 'other'

    def _categorize_table(self, title: str) -> Optional[str]:
        """Categorize table based on title."""
        title_lower = title.lower()
        if any(word in title_lower for word in ['material', 'property', 'polymer']):
            return 'materials'
        elif any(word in title_lower for word in ['parameter', 'setting', 'processing']):
            return 'parameters'
        elif any(word in title_lower for word in ['defect', 'problem', 'troubleshoot']):
            return 'defects'
        elif any(word in title_lower for word in ['machine', 'equipment']):
            return 'machines'
        return 'other'

    def _categorize_diagram(self, title: str) -> Optional[str]:
        """Categorize diagram based on title."""
        title_lower = title.lower()
        if any(word in title_lower for word in ['mold', 'cavity', 'gate', 'runner']):
            return 'mold_design'
        elif any(word in title_lower for word in ['machine', 'screw', 'barrel']):
            return 'machine'
        elif any(word in title_lower for word in ['flow', 'fill', 'weld']):
            return 'process_flow'
        elif any(word in title_lower for word in ['defect', 'problem']):
            return 'defects'
        return 'other'

    def _categorize_parameter(self, name: str) -> str:
        """Categorize parameter based on name."""
        name_lower = name.lower()
        if 'temp' in name_lower or 'heat' in name_lower:
            return 'temperature'
        elif 'pressure' in name_lower or 'force' in name_lower:
            return 'pressure'
        elif 'time' in name_lower or 'cycle' in name_lower:
            return 'time'
        elif 'speed' in name_lower or 'rate' in name_lower:
            return 'speed'
        elif 'distance' in name_lower or 'position' in name_lower:
            return 'distance'
        return 'other'

    def _normalize_parameter_name(self, name: str) -> str:
        """Normalize parameter name for searching."""
        # Convert to lowercase
        normalized = name.lower()

        # Common replacements
        replacements = {
            'temperature': 'temp',
            'injection': 'inj',
            'pressure': 'press',
            'holding': 'hold',
            'cooling': 'cool'
        }

        for old, new in replacements.items():
            normalized = normalized.replace(old, new)

        # Remove special characters
        normalized = re.sub(r'[^a-z0-9_]', '_', normalized)

        return normalized
