# 🏭 MOLD ENGINEERING KNOWLEDGE BASE

## Repozytorium Wzorów i Obliczeń dla Projektowania Form Wtryskowych

Dedykowana baza wiedzy inżynierskiej dla systemu automatycznej wyceny form wtryskowych.

---

## 📚 PARTIA 1: GNIAZDA, SIŁA ZWARCIA, SWORZNIE I WYPYCHANIE

### Ukończone moduły:

| Moduł | Plik | Tematy IMD |
|-------|------|------------|
| **01 Cavity Design** | `01_cavity_design/cavity_calculations.py` | 03, 04, 05, 06, 188 |
| **02 Clamping Force** | `02_clamping_force/clamping_calculations.py` | 07, 165, 180, 182 |
| **03 Core & Ejection** | `03_core_ejection/core_ejection_calculations.py` | 29, 41, 43, 44 |
| **04 Cooling System** | `04_cooling_system/cooling_calculations.py` | 12, 13, 14, 15, 16, 17, 18 |
| **05 Gates & Runners** | `05_gates_runners/gates_runners_calculations.py` | 46, 47, 48, 49, 129-139, 179 |

---

## 📐 WZORY - PRZEGLĄD

### 1. UGIĘCIE PŁYTY GNIAZDA (Cavity Plate Deflection)

**Źródło:** MISUMI #017

```
δmax = (5 × p × b × L⁴) / (32 × E × B × h³)
```

| Symbol | Znaczenie | Jednostka |
|--------|-----------|-----------|
| δmax | Maksymalne ugięcie | mm |
| p | Ciśnienie w gnieździe | kgf/cm² |
| b | Szerokość obszaru ciśnienia | cm |
| L | Odległość między podpórkami | cm |
| B | Szerokość płyty | cm |
| h | Grubość płyty | cm |
| E | Moduł Younga stali | kgf/cm² |

**Wartość E dla stali:** ~2.1 × 10⁶ kgf/cm² (210 GPa)

---

### 2. GRUBOŚĆ ŚCIANKI GNIAZDA (Cavity Wall Thickness)

**Źródło:** MISUMI #139

```
h = √((p × l × a² × b) / (E × σmax))
```

| Symbol | Znaczenie | Wartość typowa |
|--------|-----------|----------------|
| h | Grubość ścianki | wynik [mm] |
| p | Ciśnienie wewnętrzne | 200-600 kgf/cm² |
| l | Długość gniazda | - |
| a | Głębokość ścianki | - |
| b | Wysokość gniazda | - |
| σmax | Max odkształcenie | 0.01-0.02 mm |

---

### 3. SIŁA ZWARCIA (Clamping Force)

**Źródło:** KEYENCE, TEAM MFG

```
F = (Am × Pv) / 1000
```

| Symbol | Znaczenie | Jednostka |
|--------|-----------|-----------|
| F | Siła zwarcia | ton |
| Am | Powierzchnia rzutu (części + kanały) | cm² |
| Pv | Ciśnienie wypełniania | kgf/cm² |

**Typowe ciśnienia Pv:**
- PP, PE: 150-250 kgf/cm²
- ABS, PS: 250-400 kgf/cm²
- PA, PC: 400-600 kgf/cm²
- PEEK: 550-900 kgf/cm²

---

### 4. UGIĘCIE SWORZNIA RDZENIOWEGO (Core Pin Deflection)

**Źródło:** MISUMI #011

**Obciążenie skupione na końcu:**
```
δmax = (W × L³) / (3 × E × I)
```

**Obciążenie rozłożone:**
```
δmax = (w × L⁴) / (8 × E × I)
```

**Moment bezwładności (przekrój kołowy):**
```
I = (π × d⁴) / 64
```

| Symbol | Znaczenie |
|--------|-----------|
| W | Obciążenie skupione [kgf] |
| w | Obciążenie rozłożone [kgf/cm] |
| L | Długość sworznia [cm] |
| d | Średnica sworznia [cm] |
| I | Moment bezwładności [cm⁴] |

**Zalecenia:**
- L/d < 10 dla standardowych aplikacji
- L/d < 5 dla wysokich ciśnień
- δmax < 0.05 mm dla precyzyjnych części

---

### 5. SIŁA WYPYCHANIA (Ejection Force)

**Źródło:** David O. Kazmer - Injection Mold Design Engineering

```
F_eject = µ × cos(α) × E × C_therm × ΔT × A_eff
```

| Symbol | Znaczenie | Wartość typowa |
|--------|-----------|----------------|
| µ | Współczynnik tarcia | 0.2-0.6 |
| α | Kąt pochylenia | 0.5-5° |
| E | Moduł sprężystości tworzywa | 1-4 GPa |
| C_therm | Współczynnik rozszerzalności | 6-12 × 10⁻⁵ /°C |
| ΔT | Różnica temperatur | 30-60°C |
| A_eff | Powierzchnia kontaktu | cm² |

**Praktyczna zasada:** ~2.5-3.0 kg/cm² powierzchni kontaktu

**Współczynniki tarcia (tworzywo-stal):**
| Materiał | µ |
|----------|---|
| POM | 0.20 |
| PA | 0.25 |
| PP | 0.35 |
| ABS | 0.45 |
| PC | 0.50 |
| TPE | 0.60 |

---

### 6. KĄT POCHYLENIA (Draft Angle)

**Zasady:**
- **Bazowy:** 1° na 25mm głębokości (1° per inch)
- **Tekstura:** +1° na każde 0.025mm głębokości tekstury
- **Rdzeń:** +0.5° więcej niż gniazdo
- **Wysoka chropowatość:** +0.5°

**Minimum:**
- Gładka powierzchnia (Ra < 0.4): 0.25-0.5°
- Standardowa (Ra 0.4-1.6): 0.5-1.5°
- Teksturowana: 3-10°

**Zmiana wymiaru od pochylenia:**
```
Δd = 2 × h × tan(α)
```

---

### 7. LICZBA GNIAZD (Number of Cavities)

**Metoda siły zwarcia:**
```
N_clamp = F_machine / (p × A_part × SF)
```

**Metoda pojemności wtrysku:**
```
N_shot = (V_shot × η) / (V_part × (1 + runner%))
```

**Metoda ekonomiczna:**
```
N_economic = (Annual_volume × Cycle_time) / (Operating_hours × 3600)
```

**Standardowe liczby gniazd:** 1, 2, 4, 8, 16, 24, 32, 48, 64, 96, 128

---

## 🌡️ PARTIA 2: SYSTEM CHŁODZENIA

### 8. CZAS CHŁODZENIA (Cooling Time)

**Źródło:** Ballman-Shusman Equation

**Dla płyty płaskiej (chłodzenie dwustronne):**
```
t_cool = (h²) / (π² × α) × ln[(4/π) × (T_melt - T_mold) / (T_eject - T_mold)]
```

| Symbol | Znaczenie | Jednostka |
|--------|-----------|-----------|
| t_cool | Czas chłodzenia | s |
| h | Połowa grubości ścianki | m |
| α | Dyfuzyjność termiczna | m²/s |
| T_melt | Temperatura stopu | °C |
| T_mold | Temperatura formy | °C |
| T_eject | Temperatura wypychania | °C |

**Dyfuzyjność termiczna:**
```
α = k / (ρ × Cp)
```

**Szacowanie empiryczne:**
- Materiały amorficzne: t ≈ 1.5 × h² (h w mm)
- Materiały krystaliczne: t ≈ 2.0 × h² (h w mm)

---

### 9. LICZBA REYNOLDSA (Reynolds Number)

**Źródło:** Burger & Brown - Scientific Cooling

```
Re = (4 × Q) / (π × D × ν) = (V × D) / ν
```

| Symbol | Znaczenie | Jednostka |
|--------|-----------|-----------|
| Re | Liczba Reynoldsa | - |
| Q | Przepływ objętościowy | m³/s |
| V | Prędkość przepływu | m/s |
| D | Średnica kanału | m |
| ν | Lepkość kinematyczna | m²/s |

**Reżimy przepływu:**
| Re | Reżim | Efektywność |
|----|-------|-------------|
| < 2300 | Laminarny | Słaby transfer ciepła |
| 2300-4000 | Przejściowy | Niestabilny |
| > 4000 | Turbulentny | Dobry transfer |
| **4000-8000** | **Optymalny** | **Zalecany** |

---

### 10. LICZBA NUSSELTA (Nusselt Number)

**Źródło:** Dittus-Boelter Equation

**Dla przepływu turbulentnego (Re > 10000):**
```
Nu = 0.023 × Re^0.8 × Pr^n
```

Gdzie n = 0.4 dla ogrzewania, n = 0.3 dla chłodzenia.

**Współczynnik przejmowania ciepła:**
```
h = Nu × k / D
```

| Symbol | Znaczenie | Typowe wartości |
|--------|-----------|-----------------|
| Nu | Liczba Nusselta | 30-150 |
| h | Współczynnik konwekcji | 2000-10000 W/m²·K |
| Pr | Liczba Prandtla | 3-10 (dla wody) |

---

### 11. CIEPŁO DO USUNIĘCIA (Heat Removal)

```
Q = m × Cp × (T_melt - T_eject) / t_cycle
```

| Symbol | Znaczenie |
|--------|-----------|
| Q | Moc cieplna [W] |
| m | Masa wtrysku [kg] |
| Cp | Ciepło właściwe [J/kg·K] |
| t_cycle | Czas cyklu [s] |

**Wzrost temperatury chłodziwa:**
```
ΔT = Q / (ṁ × Cp_water)
```

**Zalecenie:** ΔT < 3-5°C dla równomiernego chłodzenia

---

### 12. PROJEKTOWANIE KANAŁÓW CHŁODZĄCYCH

**Zasady (MISUMI/Menges):**
- Średnica kanału D: 8-12 mm (typowo 10mm)
- Głębokość od powierzchni: 1.5D - 2.5D
- Rozstaw kanałów: 3D - 5D
- Minimalna odległość od gniazda: 1D

**Wymagana długość kanału:**
```
L = Q / (h × π × D × LMTD)
```

Gdzie LMTD = logarytmiczna średnia różnica temperatur

**Właściwości termiczne tworzyw (typowe):**

| Materiał | k [W/m·K] | α [m²/s] | T_melt [°C] | T_mold [°C] |
|----------|-----------|----------|-------------|-------------|
| PP | 0.15 | 9.2e-8 | 230 | 40 |
| ABS | 0.17 | 1.2e-7 | 240 | 60 |
| PC | 0.20 | 1.4e-7 | 300 | 90 |
| PA66 | 0.25 | 1.3e-7 | 280 | 80 |
| PEEK | 0.25 | 1.4e-7 | 380 | 160 |

---

## 🚪 PARTIA 4: PRZEWĘŻKI I KANAŁY WLEWOWE

### 13. WYMIARY PRZEWĘŻKI KRAWĘDZIOWEJ (Edge Gate)

**Źródła:** Jim Fattori (Plastics Technology), TORAY Technical Manual

**Głębokość przewężki:**
```
h_gate = wall_thickness × depth_factor
```

| Materiał | depth_factor |
|----------|--------------|
| PE, PP, PA | 0.40 - 0.60 |
| PS, ABS, SAN, POM | 0.60 - 0.80 |
| PC, PMMA | 0.80 - 0.95 |

**Szerokość przewężki:**
```
W = n × √A / 30
```

| Materiał | n |
|----------|---|
| PE, PS (easy flow) | 0.6 |
| PP, POM (medium) | 0.7 |
| ABS, SAN | 0.8 |
| PC, PMMA (high viscosity) | 0.9 |

**Land length:** `L_land = 0.5 × h_gate` (max 0.76mm)

---

### 14. ŚREDNICA KANAŁU WLEWOWEGO (Runner Diameter)

**Źródło:** Jim Fattori, Beaumont Technologies

**Bazowa średnica:**
```
D_runner = wall_thickness × 1.5
```

**Z korektami:**
```
D = wall × 1.5 × fill_time_factor × length_factor × viscosity_factor
```

| Korekta | Wartość |
|---------|---------|
| Fill time | +19% pola/sekundę > 1s |
| Length > 100mm | +10-30% |
| Viscosity (amorphous) | +5-10% |

**Średnica rozgałęzień:**
```
D_branch = D_feed / N^(1/3)
```

---

### 15. SZYBKOŚĆ ŚCINANIA (Shear Rate)

**Dla kanału okrągłego:**
```
γ = 32Q / (π × d³)
```

**Dla kanału prostokątnego:**
```
γ = 6Q / (W × H²)
```

**Maksymalne dopuszczalne szybkości ścinania:**

| Materiał | Max γ [1/s] |
|----------|-------------|
| POM | 20,000 |
| PC, PMMA | 40,000 |
| ABS, PS | 50,000 |
| PA | 60,000 |
| PP, PE | 100,000 |

---

### 16. WSPÓŁCZYNNIK L/T (Flow Length / Thickness)

**Źródło:** MISUMI #007, FirstMold Guidelines

```
L/T = (L_runner/D_runner) + (L_part/wall_thickness)
```

| Materiał | Max L/T |
|----------|---------|
| PP | 250 |
| ABS | 190 |
| PA | 170 |
| POM | 150 |
| PC | 90 |

Przekroczenie → więcej przewężek lub grubsze ścianki.

---

## 🔧 UŻYCIE

```python
from mold_engineering_knowledge.01_cavity_design.cavity_calculations import (
    calculate_cavity_plate_deflection,
    calculate_number_of_cavities,
    MoldSteelGrade
)

from mold_engineering_knowledge.02_clamping_force.clamping_calculations import (
    calculate_clamping_force,
    PlasticMaterial
)

from mold_engineering_knowledge.03_core_ejection.core_ejection_calculations import (
    calculate_core_pin_deflection_concentrated,
    calculate_ejection_force,
    calculate_draft_angle
)

from mold_engineering_knowledge.04_cooling_system.cooling_calculations import (
    calculate_cooling_time,
    calculate_reynolds_number,
    calculate_convective_heat_transfer_coeff,
    calculate_heat_to_remove,
    design_cooling_channels
)

# Przykład: Oblicz siłę zwarcia
result = calculate_clamping_force(
    projected_area_cm2=85,
    material=PlasticMaterial.ABS,
    runner_area_cm2=12
)
print(f"Wymagana siła: {result.required_force_ton} ton")
print(f"Rekomendowana maszyna: {result.recommended_machine_ton}T")

# Przykład: Oblicz czas chłodzenia
cooling = calculate_cooling_time(2.5, "ABS")
print(f"Czas chłodzenia: {cooling.cooling_time:.1f} s")

# Przykład: Sprawdź liczbę Reynoldsa
re_result = calculate_reynolds_number(4.0, 10.0, 25)
print(f"Re = {re_result.reynolds_number:.0f}, {re_result.flow_regime.value}")

# Przykład: Projektowanie przewężki
from mold_engineering_knowledge import calculate_edge_gate_dimensions

gate = calculate_edge_gate_dimensions(
    wall_thickness_mm=2.5,
    cavity_surface_area_mm2=10000,
    material="ABS"
)
print(f"Gate: {gate.width_mm}×{gate.height_mm}mm")

# Przykład: Sprawdź L/T ratio
from mold_engineering_knowledge import calculate_lt_ratio

lt = calculate_lt_ratio(
    flow_length_mm=150,
    wall_thickness_mm=2.0,
    material="PC"
)
print(f"L/T = {lt.lt_ratio}, Feasible: {lt.is_feasible}")

# Przykład: Oblicz skurcz i wymiar gniazda
from mold_engineering_knowledge import get_material_shrinkage, calculate_cavity_dimension

shrink = get_material_shrinkage("PP")
print(f"Skurcz PP: {shrink.shrinkage_percent}% (zakres: {shrink.shrinkage_range})")

cavity = calculate_cavity_dimension(100.0, 1.5, 0.1, False, "PP")
print(f"Wymiar gniazda: {cavity.cavity_dimension_mm}mm")

# Przykład: Analiza sink marks
from mold_engineering_knowledge import analyze_sink_mark_risk

sink = analyze_sink_mark_risk(2.5, 1.5, 0.5, "ABS")
print(f"Ryzyko sink: {sink.sink_risk.value}")
```

---

## 📐 PARTIA 5: SKURCZ I ODKSZTAŁCENIA

### 17. SKURCZ FORMOWANIA (Mold Shrinkage)

**Źródła:** KEYENCE, Covestro, ICOMold

**Wzór podstawowy:**
```
S (%) = ((Dm - Dp) / Dm) × 100
```

| Symbol | Znaczenie |
|--------|-----------|
| S | Współczynnik skurczu [%] |
| Dm | Wymiar gniazda (mold) [mm] |
| Dp | Wymiar części (part) [mm] |

**Wymiar gniazda z kompensacją:**
```
Dm = Dp × (1 + S/100)
```

**Konwersja liniowy → objętościowy:**
```
Sv = 1 - (1 - SL)³ ≈ 3 × SL (dla małych wartości)
```

---

### 18. TYPY SKURCZU MATERIAŁÓW

| Materiał | Typ | Skurcz typowy | Anizotropia TD/MD |
|----------|-----|---------------|-------------------|
| ABS | Amorficzny | 0.4-0.7% | 1.0 |
| PS | Amorficzny | 0.2-0.6% | 1.1 |
| PC | Amorficzny | 0.5-0.7% | 1.0 |
| PVC rigid | Amorficzny | 0.2-0.5% | 1.0 |
| PP | Semi-krystaliczny | 1.0-2.5% | 1.25 |
| HDPE | Krystaliczny | 1.5-4.0% | 1.15 |
| LDPE | Semi-krystaliczny | 1.5-5.0% | 1.25 |
| PA66 | Semi-krystaliczny | 0.8-2.5% | 1.25 |
| POM | Krystaliczny | 1.8-3.5% | 1.2 |
| PP-GF30 | Wzmocniony | 0.3-0.8% | **2.4** |
| PA66-GF30 | Wzmocniony | 0.2-0.8% | **3.0** |

**Zasady:**
- Amorficzne: niski, izotropowy skurcz (0.3-0.8%)
- Semi-krystaliczne: wysoki, anizotropowy skurcz (1.0-3.0%)
- Wzmocnione GF: niski MD, wysoki TD, bardzo anizotropowy

---

### 19. SINK MARKS (Zapadnięcia)

**Zasady projektowe żeber:**
```
Grubość żebra: 40-60% grubości ścianki (optymalnie)
Promień nasady: 0.25-0.5× grubość ścianki
Średnica nasady: max 125% grubości ścianki
Wysokość żebra: max 3× grubość ścianki
```

| Stosunek żebro/ścianka | Ryzyko sink | Zalecenie |
|------------------------|-------------|-----------|
| < 40% | Brak | Niska wytrzymałość |
| 40-60% | Niskie | **OPTYMALNIE** |
| 60-80% | Średnie | Powierzchnie techniczne |
| 80-100% | Wysokie | Unikać na kosmetycznych |
| > 100% | Bardzo wysokie | Konieczna korekta |

---

### 20. WARPAGE (Odkształcenia)

**Główne przyczyny:**
1. **Differential Shrinkage** - różny skurcz MD vs TD (głównie GF)
2. **Differential Cooling** - różna temp. cavity vs core
3. **Fiber Orientation** - orientacja włókien GF
4. **Residual Stress** - naprężenia resztkowe

**Kryteria ryzyka:**
- Anizotropia > 1.3 → średnie ryzyko warpage
- Materiał GF (anizotropia > 2.0) → wysokie ryzyko
- Różnica temp. chłodzenia > 10°C → differential cooling
- Długość/szerokość > 3:1 → zwiększone ryzyko

**Redukcja warpage:**
- Zmiana lokalizacji przewężki
- Wyrównanie chłodzenia cavity/core
- Optymalizacja ciśnienia docisku
- Wolniejsze chłodzenie (dla krystalicznych)

---

## 📅 PLAN DALSZYCH PARTII

| Partia | Zakres | Status |
|--------|--------|--------|
| **1** | Cavity + Clamping + Core basics | ✅ UKOŃCZONA |
| **2** | Cooling System | ✅ UKOŃCZONA |
| **3** | Materials Database (97 tworzyw) | ✅ UKOŃCZONA |
| **4** | Gates + Runners | ✅ UKOŃCZONA |
| **5** | Shrinkage + Warpage | ✅ UKOŃCZONA |
| **6** | Core Pulling Mechanisms | ✅ UKOŃCZONA |
| **7** | Cycle Time + Machine Parameters | ✅ UKOŃCZONA |
| **8** | Ejection Advanced, Tolerances | 🔲 Następna |

---

## ⏱️ PARTIA 7: CZAS CYKLU I PARAMETRY MASZYNY

### 27. CZAS CYKLU (Cycle Time)

**Wzór podstawowy (TORAY):**
```
t = td + ti + tc
```

| Symbol | Znaczenie |
|--------|-----------|
| t | Całkowity czas cyklu [s] |
| td | Czas pośredni (dry cycle) [s] |
| ti | Czas wtrysku [s] |
| tc | Czas chłodzenia [s] |

**Składniki cyklu:**
- Zamknięcie formy: 2-5s
- Wtrysk: 1-3s
- Docisk: 1-5s
- Chłodzenie: 5-60s (dominujące!)
- Otwarcie formy: 2-5s
- Wypychanie: 0.5-3s

---

### 28. CZAS CHŁODZENIA

**Wzór analityczny:**
```
tc = (h²/π²α) × ln[(8/π²) × (Tm-Tw)/(Te-Tw)]
```

| Symbol | Znaczenie |
|--------|-----------|
| h | Grubość ścianki [m] |
| α | Dyfuzyjność temperaturowa [m²/s] |
| Tm | Temperatura wtrysku [°C] |
| Tw | Temperatura formy [°C] |
| Te | Temperatura wypychania [°C] |

**Reguła kciuka:**
```
tc ≈ grubość² × 2.5 [s]
```

---

### 29. WIELKOŚĆ WTRYSKU (Shot Size)

**Wzór:**
```
Shot = n × masa_części + masa_wlewka
```

**Wykorzystanie cylindra:**
| Typ materiału | Zalecane | 
|---------------|----------|
| GP (PP, PE, PS) | 20-80% |
| Engineering (ABS, PC) | 30-50% |

---

### 30. DOBÓR WTRYSKARKI

**Siła zwarcia:**
```
F = A × P × SF / 1000 [ton]
```

| Symbol | Znaczenie |
|--------|-----------|
| A | Powierzchnia rzutowana [cm²] |
| P | Ciśnienie w gnieździe [kg/cm²] |
| SF | Współczynnik bezpieczeństwa |

**Typowe ciśnienia:**
| Materiał | P [kg/cm²] |
|----------|------------|
| PE, PP | 200-250 |
| PS, ABS | 300-350 |
| PC, POM | 350-400 |

---

### 31. CZAS MASZYNOWY (Dry Cycle)

| Tonaż [T] | Otwarcie/zamknięcie [s] | Napęd śruby [s] |
|-----------|-------------------------|-----------------|
| 80-200 | 4-8 | 1-2 |
| 200-500 | 6-10 | 2-3 |
| 500-1000 | 8-15 | 3-4 |

---

### 32. CZAS PRZEBYWANIA (Residence Time)

**Wzór:**
```
t_residence = (pojemność_cylindra / masa_wtrysku) × czas_cyklu
```

**Zalecenia:**
- Max 5-8 min dla typowych tworzyw
- Max 3-4 min dla wrażliwych (PVC, POM)

---

## 🏭 BAZA DANYCH WTRYSKAREK

### 110+ modeli od 6 producentów

| Producent | Kraj | Serie | Tonaż | Napędy |
|-----------|------|-------|-------|--------|
| **ENGEL** | Austria | e-mac, victory, duo | 28-5500T | Electric, Servo-Hydraulic, Hybrid |
| **KraussMaffei** | Niemcy | PX, CX, GX | 50-1450T | Electric, Servo-Hydraulic |
| **Haitian** | Chiny | Mars III, Jupiter III | 60-6600T | Servo-Hydraulic |
| **Zhafir** | Niemcy/Chiny | Venus III | 40-400T | Electric |
| **Toyo** | Japonia | Si-6S | 50-1450T | Electric |
| **Sumitomo Demag** | Japonia/Niemcy | IntElect, El-Exis SP | 50-1000T | Electric, Hybrid |

### Porównanie technologii napędów

| Technologia | Maszyn | Energia | Precyzja | Dry Cycle |
|-------------|--------|---------|----------|-----------|
| All-Electric | 45 | 0.38-0.45 kWh/kg | ±0.01-0.03mm | 1.0-2.1s |
| Servo-Hydraulic | 49 | 0.38-0.60 kWh/kg | ±0.05-0.10mm | 1.3-6.0s |
| Hybrid | 16 | 0.52-0.65 kWh/kg | ±0.03-0.08mm | 1.1-12.0s |

### Funkcje wyszukiwania

```python
from mold_engineering_knowledge import (
    search_machines, find_best_machine, 
    DriveType, ApplicationSegment
)

# Wyszukaj maszyny elektryczne 100-200T
machines = search_machines(
    min_clamping_ton=100,
    max_clamping_ton=200,
    drive_type=DriveType.ALL_ELECTRIC
)

# Dobierz najlepszą maszynę dla aplikacji
results = find_best_machine(
    required_clamping_ton=150,
    required_shot_weight_g=200,
    application=ApplicationSegment.PRECISION,
    prefer_electric=True
)
```

---

## 🔧 PARTIA 6: MECHANIZMY WYSUWANIA RDZENI

### 21. SKOK WYSUWANIA RDZENIA

**Wzór podstawowy:**
```
S = H + δ + c
```

| Symbol | Znaczenie |
|--------|-----------|
| S | Całkowity skok [mm] |
| H | Głębokość podcięcia [mm] |
| δ | Naddatek na skurcz [mm] |
| c | Luz bezpieczeństwa (2-5mm) |

---

### 22. SWORZEŃ SKOŚNY (Angle Pin)

**Geometria:**
```
tan(α) = S / H_mold
L_eff = S / sin(α)
```

| Symbol | Znaczenie |
|--------|-----------|
| α | Kąt sworznia [°] |
| S | Skok boczny [mm] |
| H_mold | Otwarcie formy [mm] |
| L_eff | Długość efektywna [mm] |

**Zalecane kąty:**
| Zakres | Zastosowanie |
|--------|--------------|
| 15° | Krótki skok |
| 20° | **Standardowy** |
| 25° | Długi skok |
| >30° | Nie zalecany |

---

### 23. WYPYCHACZ SKOŚNY (Lifter)

**Geometria:**
```
tan(α) = S_lateral / H_ejector
```

**Maksymalny bezpieczny kąt:**
```
θ_max < arctan(1/μ) - margines
```

| Kąt | Zastosowanie |
|-----|--------------|
| 3-5° | Małe podcięcia |
| 5-15° | Standardowy zakres |
| >15° | Wymaga ostrożności |
| >30° | Nie zalecany (zacięcie) |

---

### 24. SIŁA WYSUWANIA RDZENIA

**Wzór Kazmera:**
```
F = μ × cos(draft) × E × α × ΔT × A_contact
```

**Reguła empiryczna:**
```
F ≈ 2.5-3.5 kg/cm² × powierzchnia kontaktu
```

---

### 25. CYLINDER HYDRAULICZNY

**Siła tłoka:**
```
F_push = P × (π × B²) / 4
F_pull = P × (π × B² - π × R²) / 4
```

**Dobór średnicy:**
```
B = √(4 × F / (π × P))
```

| Symbol | Znaczenie |
|--------|-----------|
| P | Ciśnienie [bar] |
| B | Średnica tłoka [mm] |
| R | Średnica tłoczyska [mm] |

---

### 26. ODKRĘCANIE GWINTÓW

**Parametry:**
```
Liczba obrotów = L_gwint / P_skok
Kąt obrotu = n × 360°
Moment = F × r × μ
```

| Typ | Zastosowanie |
|-----|--------------|
| Servo | Precyzyjne, szybkie |
| Hydrauliczny | Duży moment |
| Rack & Pinion | Średni zakres |

---

## 📐 BATCH 8: ZAAWANSOWANE WYPYCHANIE I TOLERANCJE

### Moduł 09: ejection_tolerances

Kompleksowy moduł pokrywający:
- Zaawansowane obliczenia siły wypychania
- Projektowanie lifterów
- Standardy tolerancji dla części wtryskowych
- GD&T dla plastiku

### 27. SIŁA WYPYCHANIA (Ejection Force)

**Metoda Kazmera (termomechaniczna):**
```
F = μ × cos(α) × E × β × ΔT × A
```

| Symbol | Znaczenie | Jednostka |
|--------|-----------|-----------|
| F | Siła wypychania | N |
| μ | Współczynnik tarcia | - |
| α | Kąt pochylenia | ° |
| E | Moduł Younga | Pa |
| β | Współczynnik rozszerzalności | 1/K |
| ΔT | Różnica temperatur | K |
| A | Powierzchnia kontaktu | m² |

**Reguła kciuka:**
```
F = 2.5-3.0 kg/cm² × A
```

**Współczynniki systemowe:**
- System sprężynowy: ×1.5
- System bez sprężyn: ×1.25

### 28. PROJEKTOWANIE LIFTERA

**Obliczenie kąta:**
```
θ = arctan(travel / stroke)
```

**Reguła 1°:**
```
1° ≈ 0.017" na 1" skoku (0.43mm na 25.4mm)
```

| Kąt | Status |
|-----|--------|
| 0-11° | Standard |
| 11-15° | Dopuszczalny z weryfikacją |
| 15-18° | Ostrzeżenie - blisko limitu tarcia |
| >18° | Nie zalecany - ryzyko zakleszczenia |

**Minimalne wymagania:**
- Min. 3° shut-off
- Max. 11° bez specjalnych rozwiązań
- Min. 3° różnica między angle pin a back wedge

### 29. STANDARDY TOLERANCJI

**DIN 16742 / ISO 20457:**

| Grupa | Bazowa tolerancja | Materiały |
|-------|-------------------|-----------|
| TG1 | 0.10 mm | Napełnione nisko kurczliwe |
| TG2 | 0.14 mm | Napełnione średnio kurczliwe |
| TG3 | 0.20 mm | Napełnione engineering |
| TG4 | 0.28 mm | ABS-GF, PC-GF |
| TG5 | 0.40 mm | ABS, PC, PS (nienanapełnione) |
| TG6 | 0.56 mm | PA, POM (nienanapełnione) |
| TG7 | 0.80 mm | PP, PE (nienanapełnione) |
| TG8 | 1.10 mm | Wysokoskurczliwe |

**Typy wymiarów:**
- Typ A: Przez linię podziału (×1.5)
- Typ B: W tej samej połowie formy (bazowy)

### 30. TOLERANCJE DLA WYMIARU 100mm (ABS)

| Seria | Typ B | Typ A |
|-------|-------|-------|
| Series 1 (Standard) | ±0.57 mm | ±0.86 mm |
| Series 2 (Dokładna) | ±0.40 mm | ±0.60 mm |
| Series 3 (Precyzyjna) | ±0.28 mm | ±0.42 mm |

### 31. STANDARDY SWORZNI WYPYCHAJĄCYCH

**DIN 1530:**
- A: Głowica cylindryczna, hartowany na wskroś
- AH: Głowica cylindryczna, azotowany
- C: Sworzeń z kołnierzem, hartowany
- CH: Sworzeń z kołnierzem, azotowany (ISO 8694)

**Materiały:**
| Materiał | Twardość | Max. temp. |
|----------|----------|------------|
| SKD61 (H13) | HRC 58-62 | 200°C |
| SKH51 (M2) | HRC 62-65 | 300°C |
| Azotowany H13 | HV 950+ | 600°C |
| Black Coated | HV 950+ | 1000°C |

**Standardowe średnice [mm]:**
```
0.8, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0...
```

### 32. GD&T DLA CZĘŚCI Z PLASTIKU

**ISO 10135 - Symbole dla części formowanych:**

| Tolerancja | Symbol | Typowa wartość (precyzyjna) |
|------------|--------|----------------------------|
| Płaskość | ⏥ | 0.05 mm |
| Równoległość | // | 0.075 mm |
| Prostopadłość | ⊥ | 0.10 mm |
| Pozycja | ⌖ | 0.15 mm |
| Profil powierzchni | ⌓ | 0.125 mm |

### 33. WYMIAR GNIAZDA Z UWZGLĘDNIENIEM SKURCZU

```
Cavity = Part / (1 - Shrinkage%)
```

**Przykład (100mm, 1.8% skurcz):**
- Gniazdo nominalne: 101.833 mm
- Naddatek skurczu: 1.833 mm
- Tolerancja gniazda: ±0.204 mm

### Przykład użycia:

```python
from mold_engineering_knowledge import (
    calculate_tolerance,
    calculate_lifter_angle,
    design_ejection_system,
    DimensionType,
    ToleranceSeries
)

# Tolerancja
tol = calculate_tolerance(
    dimension_mm=100,
    material="ABS",
    dimension_type=DimensionType.TYPE_B,
    series=ToleranceSeries.SERIES_1
)
print(f"Tolerancja: ±{tol.tolerance_band_mm/2:.3f}mm")
# Output: Tolerancja: ±0.570mm

# Projektowanie liftera
lifter = calculate_lifter_angle(
    undercut_depth_mm=5.0,
    ejector_stroke_mm=80
)
print(f"Kąt liftera: {lifter.lifter_angle_deg}°")
# Output: Kąt liftera: 5.11°

# Kompletny system wypychania
system = design_ejection_system(
    part_contact_area_cm2=30,
    material="PA66_GF30",
    draft_angle_deg=1.0,
    wall_thickness_mm=2.5,
    mold_temp_C=80,
    has_undercuts=True,
    undercut_depth_mm=3.0,
    ejector_stroke_mm=60,
    num_cavities=4
)
```

---

## 📖 ŹRÓDŁA

1. **MISUMI Technical Tutorial** - https://www.misumi-techcentral.com/tt/en/mold/
2. **Injection Mold Design Formula & Calculations** - Madan Mohan (2022), 188 stron
3. **KEYENCE Machining Formula Collection** - https://www.keyence.com/ss/products/measure-sys/machining/formula/
4. **Injection Mold Design Engineering** - David O. Kazmer
5. **RJG Inc.** - Clamp Force Guidelines
6. **TEAM MFG** - Injection Molding Formulas
7. **Protolabs** - Design Guidelines
8. **DIN 16742:2013** - Tolerances for plastic moulded parts
9. **ISO 20457** - Plastics molded parts - Tolerances and acceptance conditions
10. **DIN 1530** - Ejector pins for injection moulds and die casting dies
11. **ISO 10135** - GPS - Drawing indications for moulded parts
12. **Walsh's Plastic Consulting** - Ejection Force Calculations

---

## 📝 LICENCJA

Wewnętrzne użycie dla systemu wyceny form wtryskowych.
