# MOLD ENGINEERING KNOWLEDGE BASE
# ================================
# Repozytorium wzorów i obliczeń dla projektowania form wtryskowych
#
# Struktura:
# - 01_cavity_design/     - Obliczenia gniazd
# - 02_clamping_force/    - Siła zwarcia
# - 03_core_ejection/     - Sworznie i wypychanie
#
# Źródła:
# - MISUMI Technical Tutorial
# - Injection Mold Design Formula & Calculations (Madan Mohan, 2022)
# - KEYENCE Machining Formula Collection
# - David O. Kazmer - Injection Mold Design Engineering
# - RJG Inc. - Molding Guidelines

__version__ = "1.0.0"
__author__ = "Mold Cost Estimator System"

from .cavity_calculations import (
    calculate_cavity_plate_deflection,
    calculate_minimum_plate_thickness,
    calculate_cavity_wall_thickness,
    calculate_number_of_cavities,
    calculate_rectangular_cavity_strength,
    calculate_cavity_working_dimension,
    MoldSteelGrade,
    CavityDeflectionResult,
    CavityWallThicknessResult,
    CavityCountResult,
    CavityStrengthResult,
)
