"""
Machine parameters CSV parser.

Parses CSV files with injection molding machine parameters.
"""

import csv
from pathlib import Path
from typing import Dict, List, Optional


class MachineParamsParser:
    """
    Parse machine parameter CSV files.

    Supports various CSV formats with flexible column mapping.
    """

    # Standard parameter mappings (CSV column → internal name)
    PARAMETER_MAPPINGS = {
        # Injection parameters
        "Injection Pressure (bar)": "injection_pressure_bar",
        "Injection Pressure": "injection_pressure_bar",
        "Ciśnienie wtrysku (bar)": "injection_pressure_bar",
        "Injection Speed (mm/s)": "injection_speed_mm_s",
        "Injection Speed": "injection_speed_mm_s",
        "Prędkość wtrysku (mm/s)": "injection_speed_mm_s",
        "Injection Time (s)": "injection_time_s",
        "Czas wtrysku (s)": "injection_time_s",

        # Holding parameters
        "Holding Pressure (bar)": "holding_pressure_bar",
        "Holding Pressure": "holding_pressure_bar",
        "Ciśnienie docisku (bar)": "holding_pressure_bar",
        "Holding Time (s)": "holding_time_s",
        "Czas docisku (s)": "holding_time_s",

        # Cooling
        "Cooling Time (s)": "cooling_time_s",
        "Czas chłodzenia (s)": "cooling_time_s",

        # Temperatures - Cylinder zones
        "Cylinder Temp Zone 1 (°C)": "cylinder_temp_zone1_c",
        "Temperatura cylindra Strefa 1 (°C)": "cylinder_temp_zone1_c",
        "Zone 1 Temp": "cylinder_temp_zone1_c",
        "Cylinder Temp Zone 2 (°C)": "cylinder_temp_zone2_c",
        "Temperatura cylindra Strefa 2 (°C)": "cylinder_temp_zone2_c",
        "Zone 2 Temp": "cylinder_temp_zone2_c",
        "Cylinder Temp Zone 3 (°C)": "cylinder_temp_zone3_c",
        "Cylinder Temp Zone 4 (°C)": "cylinder_temp_zone4_c",
        "Cylinder Temp Zone 5 (°C)": "cylinder_temp_zone5_c",
        "Cylinder Temp Zone 6 (°C)": "cylinder_temp_zone6_c",

        # Nozzle temperature
        "Nozzle Temp (°C)": "nozzle_temp_c",
        "Temperatura dyszy (°C)": "nozzle_temp_c",

        # Mold temperature
        "Mold Temp (°C)": "mold_temp_c",
        "Temperatura formy (°C)": "mold_temp_c",

        # Screw parameters
        "Back Pressure (bar)": "back_pressure_bar",
        "Ciśnienie odsysania (bar)": "back_pressure_bar",
        "Screw Speed (rpm)": "screw_speed_rpm",
        "Prędkość ślimaka (rpm)": "screw_speed_rpm",

        # Dosing
        "Shot Size (mm)": "shot_size_mm",
        "Wielkość zastrzyku (mm)": "shot_size_mm",
        "Cushion (mm)": "cushion_mm",
        "Poduszka (mm)": "cushion_mm",
    }

    def parse_params_csv(self, csv_path: str) -> Dict:
        """
        Parse machine parameters from CSV file.

        Supports flexible CSV formats with automatic column detection.

        Args:
            csv_path: Absolute path to CSV file

        Returns:
            {
                "injection_pressure_bar": 900,
                "injection_speed_mm_s": 150,
                "injection_time_s": 2.5,
                "holding_pressure_bar": 700,
                "holding_time_s": 8.0,
                "cooling_time_s": 24.0,
                "cylinder_temp_zone1_c": 220,
                "cylinder_temp_zone2_c": 230,
                "cylinder_temp_zone3_c": 240,
                "cylinder_temp_zone4_c": 245,
                "cylinder_temp_zone5_c": 240,
                "cylinder_temp_zone6_c": 230,
                "nozzle_temp_c": 250,
                "mold_temp_c": 60,
                "back_pressure_bar": 30,
                "screw_speed_rpm": 80,
                "shot_size_mm": 45,
                "cushion_mm": 5,
                "_raw_columns": List[str],  # Original CSV columns
                "_unmapped_columns": List[str],  # Columns not recognized
                "_row_count": int
            }

        Raises:
            FileNotFoundError: If CSV doesn't exist
            ValueError: If CSV is malformed or empty
        """
        # Validate file exists
        csv_file = Path(csv_path)
        if not csv_file.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_path}")

        # Parse CSV
        params = {}
        raw_columns = []
        unmapped_columns = []

        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                raw_columns = reader.fieldnames or []

                # Read all rows
                rows = list(reader)

                if not rows:
                    raise ValueError("CSV file has no data rows")

                # Use first data row for parameter values
                # (Assumption: CSV has single row with all parameters)
                # Alternative: CSV has parameter-value pairs in columns
                data_row = rows[0]

                # Map CSV columns to internal parameter names
                for csv_col, value_str in data_row.items():
                    if csv_col in self.PARAMETER_MAPPINGS:
                        internal_name = self.PARAMETER_MAPPINGS[csv_col]
                        params[internal_name] = self._parse_value(value_str)
                    else:
                        unmapped_columns.append(csv_col)

        except UnicodeDecodeError:
            raise ValueError("CSV file must be UTF-8 encoded")
        except csv.Error as e:
            raise ValueError(f"CSV parsing error: {str(e)}")

        # Add metadata
        params["_raw_columns"] = raw_columns
        params["_unmapped_columns"] = unmapped_columns
        params["_row_count"] = len(rows)

        return params

    def parse_params_csv_vertical(self, csv_path: str) -> Dict:
        """
        Parse CSV with parameter-value pairs in rows (vertical format).

        CSV format:
        Parameter,Value,Unit
        Injection Pressure,900,bar
        Cooling Time,24,s
        ...

        Args:
            csv_path: Absolute path to CSV file

        Returns:
            Same format as parse_params_csv()
        """
        csv_file = Path(csv_path)
        if not csv_file.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_path}")

        params = {}
        raw_columns = []
        unmapped_params = []

        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                raw_columns = reader.fieldnames or []

                # Expected columns: parameter, value, (optional) unit
                param_col = self._find_column(raw_columns, ['parameter', 'param', 'name', 'parametr'])
                value_col = self._find_column(raw_columns, ['value', 'val', 'wartość'])

                if not param_col or not value_col:
                    raise ValueError("CSV must have 'parameter' and 'value' columns")

                rows = list(reader)

                for row in rows:
                    param_name = row[param_col].strip()
                    value_str = row[value_col].strip()

                    # Try to map to internal name
                    if param_name in self.PARAMETER_MAPPINGS:
                        internal_name = self.PARAMETER_MAPPINGS[param_name]
                        params[internal_name] = self._parse_value(value_str)
                    else:
                        # Try fuzzy matching (lowercase, remove spaces)
                        matched = False
                        for csv_name, internal_name in self.PARAMETER_MAPPINGS.items():
                            if self._fuzzy_match(param_name, csv_name):
                                params[internal_name] = self._parse_value(value_str)
                                matched = True
                                break

                        if not matched:
                            unmapped_params.append(param_name)

        except UnicodeDecodeError:
            raise ValueError("CSV file must be UTF-8 encoded")
        except csv.Error as e:
            raise ValueError(f"CSV parsing error: {str(e)}")

        params["_raw_columns"] = raw_columns
        params["_unmapped_parameters"] = unmapped_params
        params["_row_count"] = len(rows)

        return params

    @staticmethod
    def _parse_value(value: str) -> float:
        """
        Parse numeric value from CSV string.

        Handles:
        - Decimal separators (. or ,)
        - Units in parentheses: "900 (bar)" → 900
        - Ranges: "220-240" → 230 (midpoint)

        Args:
            value: String value from CSV

        Returns:
            Parsed float value
        """
        value = value.strip()

        # Remove units in parentheses
        if '(' in value:
            value = value[:value.index('(')].strip()

        # Handle ranges (take midpoint)
        if '-' in value:
            parts = value.split('-')
            if len(parts) == 2:
                try:
                    low = float(parts[0].strip().replace(',', '.'))
                    high = float(parts[1].strip().replace(',', '.'))
                    return (low + high) / 2
                except ValueError:
                    pass

        # Handle decimal comma (European format)
        value = value.replace(',', '.')

        # Remove any remaining non-numeric characters except . and -
        cleaned = ''.join(c for c in value if c.isdigit() or c in '.-')

        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    @staticmethod
    def _find_column(columns: List[str], candidates: List[str]) -> Optional[str]:
        """Find column name from list of candidates (case-insensitive)"""
        columns_lower = {col.lower(): col for col in columns}

        for candidate in candidates:
            if candidate.lower() in columns_lower:
                return columns_lower[candidate.lower()]

        return None

    @staticmethod
    def _fuzzy_match(str1: str, str2: str) -> bool:
        """
        Fuzzy string matching (case-insensitive, ignores spaces and special chars).

        Args:
            str1: First string
            str2: Second string

        Returns:
            True if strings match after normalization
        """
        def normalize(s: str) -> str:
            return ''.join(c.lower() for c in s if c.isalnum())

        return normalize(str1) == normalize(str2)

    def get_supported_parameters(self) -> List[str]:
        """
        Get list of supported parameter names (internal names).

        Returns:
            List of internal parameter names
        """
        return sorted(set(self.PARAMETER_MAPPINGS.values()))
