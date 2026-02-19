"""
Injection Parameters Calculator for ARGUS - Adapted from INJECTWISE

PROCESS-FOCUSED CALCULATIONS (not DFM):
- Injection pressure based on L/t ratio and material properties
- Clamping force based on projected area and cavity pressure
- Cooling time based on wall thickness and thermal properties
- Cycle time estimation

Phase 4D: INJECTWISE Integration - Injection Parameters Calculator
"""

import logging
import math
from typing import Dict, Any, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class MaterialCategory(str, Enum):
    """Material categories for pressure/cooling calculations"""
    AMORPHOUS = "amorphous"  # PS, PC, PMMA, ABS
    SEMI_CRYSTALLINE = "semi_crystalline"  # PP, PE, PA, POM
    ENGINEERING = "engineering"  # PC, PA6, PA66, PBT, PET
    COMMODITY = "commodity"  # PP, PE, PS, ABS


class InjectionParametersCalculator:
    """
    Calculate injection molding process parameters from geometry and material data.
    
    ARGUS Focus: Extract PROCESS parameters for optimization
    NOT: Design recommendations or DFM analysis
    """
    
    # Material-specific base pressures (MPa) for standard L/t ratios
    BASE_PRESSURES = {
        MaterialCategory.AMORPHOUS: 60.0,  # PS, PC, PMMA, ABS
        MaterialCategory.SEMI_CRYSTALLINE: 80.0,  # PP, PE, PA, POM
        MaterialCategory.ENGINEERING: 90.0,  # PA6, PA66, PBT, PET
        MaterialCategory.COMMODITY: 70.0,  # PP, PE, PS, ABS
    }
    
    # Thermal diffusivity (mm²/s) - adjusted for injection molding cooling rates
    # Note: These are effective diffusivities accounting for mold heat transfer
    THERMAL_DIFFUSIVITY = {
        MaterialCategory.AMORPHOUS: 0.25,  # Lower diffusivity
        MaterialCategory.SEMI_CRYSTALLINE: 0.35,  # Higher diffusivity
        MaterialCategory.ENGINEERING: 0.28,
        MaterialCategory.COMMODITY: 0.30,
    }
    
    # Ejection temperature as fraction of melt temperature range
    EJECTION_TEMP_FRACTION = 0.3  # Eject at 30% of (T_melt - T_mold)
    
    def __init__(
        self,
        wall_thickness: float,  # mm
        flow_length: float,  # mm
        projected_area: float,  # cm²
        material_category: MaterialCategory = MaterialCategory.COMMODITY,
        melt_flow_rate: Optional[float] = None,  # g/10min
        melt_temp: Optional[float] = None,  # °C
        mold_temp: Optional[float] = None,  # °C
    ):
        """
        Initialize injection parameters calculator.
        
        Args:
            wall_thickness: Nominal wall thickness in mm
            flow_length: Maximum flow length in mm
            projected_area: Projected area in cm²
            material_category: Material category for property lookup
            melt_flow_rate: Material MFR (g/10min), optional for pressure adjustment
            melt_temp: Melt/injection temperature (°C), optional for cooling calc
            mold_temp: Mold temperature (°C), optional for cooling calc
        """
        self.wall_thickness = wall_thickness
        self.flow_length = flow_length
        self.projected_area = projected_area
        self.material_category = material_category
        self.melt_flow_rate = melt_flow_rate
        self.melt_temp = melt_temp
        self.mold_temp = mold_temp
        
    def calculate_all(self) -> Dict[str, Any]:
        """
        Calculate all injection parameters.
        
        Returns:
            dict: {
                'success': bool,
                'injection_pressure_mpa': float,  # MPa
                'clamping_force_tons': float,  # tons
                'cooling_time_s': float,  # seconds
                'cycle_time_s': float,  # seconds (estimated)
                'flow_to_thickness_ratio': float,  # L/t ratio
                'calculations_metadata': dict,
                'error': str or None
            }
        """
        try:
            logger.info("Calculating injection parameters...")
            
            # Calculate L/t ratio
            lt_ratio = self.flow_length / self.wall_thickness if self.wall_thickness > 0 else 0
            
            # Calculate injection pressure
            injection_pressure = self.calculate_injection_pressure()
            
            # Calculate clamping force
            clamping_force = self.calculate_clamping_force(injection_pressure)
            
            # Calculate cooling time
            cooling_time = self.calculate_cooling_time()
            
            # Estimate cycle time
            cycle_time = self.calculate_cycle_time(cooling_time)
            
            logger.info(
                f"Injection parameters calculated: "
                f"P_inj={injection_pressure:.1f}MPa, "
                f"F_clamp={clamping_force:.1f}tons, "
                f"t_cool={cooling_time:.1f}s"
            )
            
            return {
                'success': True,
                'injection_pressure_mpa': round(injection_pressure, 1),
                'clamping_force_tons': round(clamping_force, 1),
                'cooling_time_s': round(cooling_time, 1),
                'cycle_time_s': round(cycle_time, 1),
                'flow_to_thickness_ratio': round(lt_ratio, 1),
                'calculations_metadata': {
                    'material_category': self.material_category.value,
                    'wall_thickness_mm': self.wall_thickness,
                    'flow_length_mm': self.flow_length,
                    'projected_area_cm2': self.projected_area,
                    'melt_flow_rate': self.melt_flow_rate,
                    'melt_temp_c': self.melt_temp,
                    'mold_temp_c': self.mold_temp,
                },
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Injection parameters calculation failed: {e}", exc_info=True)
            return {
                'success': False,
                'injection_pressure_mpa': None,
                'clamping_force_tons': None,
                'cooling_time_s': None,
                'cycle_time_s': None,
                'flow_to_thickness_ratio': None,
                'calculations_metadata': {},
                'error': str(e)
            }
    
    def calculate_injection_pressure(self) -> float:
        """
        Calculate injection pressure based on L/t ratio and material properties.
        
        Formula: P_inj = P_base × (1 + 0.02 × (L/t - 100)) × MFR_factor
        
        Where:
        - P_base: Base pressure for material category (MPa)
        - L/t: Flow length to thickness ratio (dimensionless)
        - MFR_factor: Adjustment based on melt flow rate (higher MFR = lower pressure)
        
        Returns:
            Injection pressure in MPa
        """
        if self.wall_thickness <= 0:
            raise ValueError("Wall thickness must be positive")
        
        # Calculate L/t ratio
        lt_ratio = self.flow_length / self.wall_thickness
        
        # Get base pressure for material category
        base_pressure = self.BASE_PRESSURES.get(
            self.material_category, 
            self.BASE_PRESSURES[MaterialCategory.COMMODITY]
        )
        
        # L/t adjustment: +2% pressure per unit above 100
        # Standard L/t is ~100, higher ratios need more pressure
        lt_adjustment = 1.0 + 0.02 * (lt_ratio - 100.0)
        lt_adjustment = max(0.5, min(lt_adjustment, 2.0))  # Clamp between 0.5x and 2.0x
        
        # MFR adjustment: higher MFR = easier flow = lower pressure
        mfr_adjustment = 1.0
        if self.melt_flow_rate:
            # MFR 10 g/10min is reference (1.0x)
            # MFR 20 g/10min → 0.9x pressure
            # MFR 5 g/10min → 1.1x pressure
            mfr_adjustment = 1.0 - 0.01 * (self.melt_flow_rate - 10.0)
            mfr_adjustment = max(0.7, min(mfr_adjustment, 1.3))  # Clamp between 0.7x and 1.3x
        
        # Calculate final pressure
        injection_pressure = base_pressure * lt_adjustment * mfr_adjustment
        
        # Realistic bounds: 40-150 MPa
        injection_pressure = max(40.0, min(injection_pressure, 150.0))
        
        return injection_pressure
    
    def calculate_clamping_force(self, injection_pressure: float) -> float:
        """
        Calculate clamping force based on projected area and cavity pressure.
        
        Formula: F_clamp = P_cavity × A_projected × safety_factor / 10
        
        Where:
        - P_cavity: Cavity pressure ≈ 0.6 × injection_pressure (MPa)
        - A_projected: Projected area (cm²)
        - safety_factor: Typically 1.2 for standard parts
        - Division by 10 converts MPa·cm² to tons
        
        Returns:
            Clamping force in tons
        """
        # Cavity pressure is typically 50-70% of injection pressure
        # Use 60% as standard estimate
        cavity_pressure_mpa = injection_pressure * 0.6
        
        # Safety factor: 1.2 for standard parts, 1.3 for thin-walled
        safety_factor = 1.3 if (self.flow_length / self.wall_thickness > 150) else 1.2
        
        # F = P × A × safety_factor
        # P in MPa, A in cm² → Force in tons (divide by 10)
        clamping_force_tons = (cavity_pressure_mpa * self.projected_area * safety_factor) / 10.0
        
        # Realistic bounds: 10-5000 tons
        clamping_force_tons = max(10.0, min(clamping_force_tons, 5000.0))
        
        return clamping_force_tons
    
    def calculate_cooling_time(self) -> float:
        """
        Calculate cooling time based on wall thickness and material thermal properties.
        
        Formula: t_cool = (s²π²)/(4α) × ln((T_i - T_m)/(T_e - T_m))
        
        Where:
        - s: Wall thickness (mm)
        - α: Thermal diffusivity (mm²/s)
        - T_i: Injection/melt temperature (°C)
        - T_m: Mold temperature (°C)
        - T_e: Ejection temperature (°C)
        
        If temperatures not provided, uses empirical approximation:
        t_cool ≈ k × s² where k depends on material category
        
        Returns:
            Cooling time in seconds
        """
        # Get thermal diffusivity for material
        alpha = self.THERMAL_DIFFUSIVITY.get(
            self.material_category,
            self.THERMAL_DIFFUSIVITY[MaterialCategory.COMMODITY]
        )
        
        # If temperatures provided, use full formula
        if self.melt_temp and self.mold_temp:
            # Calculate ejection temperature
            # Typically eject when part reaches 30% of temperature range above mold temp
            temp_range = self.melt_temp - self.mold_temp
            ejection_temp = self.mold_temp + (temp_range * self.EJECTION_TEMP_FRACTION)
            
            # Cooling time formula (Fourier heat conduction)
            s_mm = self.wall_thickness
            numerator = (s_mm ** 2) * (math.pi ** 2)
            denominator = 4 * alpha
            
            temp_ratio = (self.melt_temp - self.mold_temp) / (ejection_temp - self.mold_temp)
            if temp_ratio <= 1.0:
                # Invalid ratio, use approximation
                logger.warning("Invalid temperature ratio, using approximation")
                cooling_time = self._approximate_cooling_time()
            else:
                logarithm = math.log(temp_ratio)
                cooling_time = (numerator / denominator) * logarithm
        else:
            # Use empirical approximation: t_cool ≈ k × s²
            cooling_time = self._approximate_cooling_time()
        
        # Realistic bounds: 5-90 seconds for typical parts
        cooling_time = max(5.0, min(cooling_time, 90.0))
        
        return cooling_time
    
    def _approximate_cooling_time(self) -> float:
        """
        Approximate cooling time when temperatures not available.
        
        Empirical formula: t_cool ≈ k × s²
        
        Where k depends on material category:
        - Amorphous: k ≈ 2.0 (slower cooling)
        - Semi-crystalline: k ≈ 1.5 (faster cooling due to crystallization)
        - Engineering: k ≈ 1.8
        - Commodity: k ≈ 1.7
        """
        k_factors = {
            MaterialCategory.AMORPHOUS: 2.0,
            MaterialCategory.SEMI_CRYSTALLINE: 1.5,
            MaterialCategory.ENGINEERING: 1.8,
            MaterialCategory.COMMODITY: 1.7,
        }
        
        k = k_factors.get(self.material_category, 1.7)
        cooling_time = k * (self.wall_thickness ** 2)
        
        return cooling_time
    
    def calculate_cycle_time(self, cooling_time: float) -> float:
        """
        Estimate total cycle time.
        
        Formula: t_cycle = t_injection + t_packing + t_cooling + t_ejection
        
        Where:
        - t_injection: 10-20% of cooling time (1-3s typical)
        - t_packing: 20-30% of cooling time (2-4s typical)
        - t_cooling: Calculated cooling time
        - t_ejection: 10-15% of cooling time (1-2s typical)
        
        Returns:
            Total cycle time in seconds
        """
        # Injection time: typically 1-3 seconds, scale with cooling time
        injection_time = max(1.0, cooling_time * 0.15)
        
        # Packing/holding time: typically 2-4 seconds, scale with cooling time
        packing_time = max(2.0, cooling_time * 0.25)
        
        # Ejection time: typically 1-2 seconds
        ejection_time = max(1.0, cooling_time * 0.10)
        
        # Total cycle time
        cycle_time = injection_time + packing_time + cooling_time + ejection_time
        
        return cycle_time


# Example usage
if __name__ == "__main__":
    # Test with typical part
    calculator = InjectionParametersCalculator(
        wall_thickness=3.0,  # 3mm
        flow_length=150.0,  # 150mm
        projected_area=200.0,  # 200cm²
        material_category=MaterialCategory.COMMODITY,
        melt_flow_rate=12.0,  # 12 g/10min
        melt_temp=220.0,  # 220°C
        mold_temp=40.0,  # 40°C
    )
    
    result = calculator.calculate_all()
    
    if result['success']:
        print("✅ Injection parameters calculated successfully!")
        print(f"Injection Pressure: {result['injection_pressure_mpa']} MPa")
        print(f"Clamping Force: {result['clamping_force_tons']} tons")
        print(f"Cooling Time: {result['cooling_time_s']} seconds")
        print(f"Cycle Time: {result['cycle_time_s']} seconds")
        print(f"L/t Ratio: {result['flow_to_thickness_ratio']}")
    else:
        print(f"❌ Calculation failed: {result['error']}")
