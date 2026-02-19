"""
04_cooling_system - Moduł obliczeniowy systemu chłodzenia
=========================================================

Tematy IMD:
- IMD-12: Cooling Time Calculation
- IMD-13: Heat Transfer in Cooling System
- IMD-14: Reynolds Number and Flow Regime
- IMD-15: Nusselt Number and Convective Heat Transfer
- IMD-16: Cooling Channel Layout Design
- IMD-17: Required Coolant Flow Rate
- IMD-18: Heat Removal Calculations

Moduły:
- cooling_calculations.py - Funkcje obliczeniowe
- material_database.py - Baza 97 materiałów termoplastycznych

Wersja: 2.0.0 - Zintegrowana baza materiałów
"""

from .cooling_calculations import (
    # Klasy danych
    FlowRegime,
    CoolingTimeResult,
    ReynoldsResult,
    HeatTransferResult,
    CoolingChannelResult,
    
    # Czas chłodzenia
    calculate_cooling_time,
    calculate_cooling_time_cylinder,
    estimate_cooling_time_empirical,
    
    # Przepływ chłodziwa
    calculate_reynolds_number,
    calculate_required_flow_rate,
    
    # Transfer ciepła
    calculate_nusselt_number,
    calculate_convective_heat_transfer_coeff,
    
    # Ciepło do usunięcia
    calculate_heat_to_remove,
    calculate_coolant_temperature_rise,
    calculate_required_flow_for_delta_T,
    
    # Projektowanie kanałów
    design_cooling_channels,
    calculate_cooling_channel_length,
    
    # Funkcje pomocnicze
    get_water_properties,
    get_plastic_thermal_properties,
    list_available_materials,
    calculate_thermal_diffusivity,
    get_material_info,
    
    # Bazy danych
    PLASTIC_THERMAL_PROPERTIES,
    WATER_PROPERTIES,
    STEEL_THERMAL_CONDUCTIVITY,
)

# Eksporty z material_database
from .material_database import (
    # Baza danych
    MATERIAL_DATABASE,
    MATERIAL_ALIASES,
    
    # Enumy
    MaterialCategory,
    Morphology,
    
    # Dataclasses
    ThermalProperties,
    ProcessingTemperatures,
    DryingParameters,
    InjectionParameters,
    
    # Funkcje pobierania danych
    get_material,
    get_thermal_properties,
    get_processing_parameters,
    get_shrinkage,
    get_drying_parameters,
    
    # Funkcje wyszukiwania
    search_materials,
    list_all_materials,
    get_materials_by_category,
    compare_materials,
    suggest_alternatives,
    
    # Funkcje obliczeniowe
    calculate_thermal_diffusivity as calc_alpha,
    validate_thermal_data,
    get_recommended_cooling_time,
    
    # Funkcje konwersji
    get_material_for_cooling_calculation,
    export_to_cooling_calculations_format,
    resolve_material_alias,
    
    # Funkcje raportowania
    print_material_datasheet,
    get_database_stats,
)

__all__ = [
    # === COOLING CALCULATIONS ===
    # Klasy
    'FlowRegime',
    'CoolingTimeResult',
    'ReynoldsResult',
    'HeatTransferResult',
    'CoolingChannelResult',
    
    # Funkcje - czas chłodzenia
    'calculate_cooling_time',
    'calculate_cooling_time_cylinder',
    'estimate_cooling_time_empirical',
    
    # Funkcje - przepływ
    'calculate_reynolds_number',
    'calculate_required_flow_rate',
    
    # Funkcje - transfer ciepła
    'calculate_nusselt_number',
    'calculate_convective_heat_transfer_coeff',
    
    # Funkcje - ciepło
    'calculate_heat_to_remove',
    'calculate_coolant_temperature_rise',
    'calculate_required_flow_for_delta_T',
    
    # Funkcje - projektowanie
    'design_cooling_channels',
    'calculate_cooling_channel_length',
    
    # Funkcje pomocnicze
    'get_water_properties',
    'get_plastic_thermal_properties',
    'list_available_materials',
    'calculate_thermal_diffusivity',
    'get_material_info',
    
    # Bazy danych (cooling)
    'PLASTIC_THERMAL_PROPERTIES',
    'WATER_PROPERTIES',
    'STEEL_THERMAL_CONDUCTIVITY',
    
    # === MATERIAL DATABASE ===
    # Baza danych
    'MATERIAL_DATABASE',
    'MATERIAL_ALIASES',
    
    # Enumy
    'MaterialCategory',
    'Morphology',
    
    # Dataclasses
    'ThermalProperties',
    'ProcessingTemperatures',
    'DryingParameters',
    'InjectionParameters',
    
    # Funkcje pobierania
    'get_material',
    'get_thermal_properties',
    'get_processing_parameters',
    'get_shrinkage',
    'get_drying_parameters',
    
    # Funkcje wyszukiwania
    'search_materials',
    'list_all_materials',
    'get_materials_by_category',
    'compare_materials',
    'suggest_alternatives',
    
    # Funkcje obliczeniowe
    'calc_alpha',
    'validate_thermal_data',
    'get_recommended_cooling_time',
    
    # Funkcje konwersji
    'get_material_for_cooling_calculation',
    'export_to_cooling_calculations_format',
    'resolve_material_alias',
    
    # Funkcje raportowania
    'print_material_datasheet',
    'get_database_stats',
]
