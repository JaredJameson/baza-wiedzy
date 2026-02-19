# Rozdział 7: Scenariusze i Przykłady Użycia

## 🎯 Cel rozdziału

Ten rozdział przedstawia **praktyczne scenariusze użycia** systemu Asystent Technologa Wtrysku. Każdy scenariusz zawiera pełny flow od zapytania użytkownika przez przetwarzanie RAG do wygenerowanej odpowiedzi.

---

## 📋 Katalog scenariuszy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          SCENARIOS CATALOG v3.0                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  SCENARIUSZE PARAMETRÓW (Parameters)                                        │
│  ├── S01: Parametry wtrysku dla nowego materiału                           │
│  ├── S02: Optymalizacja suszenia PA66-GF30                                 │
│  └── S03: Porównanie materiałów PC vs PMMA                                 │
│                                                                             │
│  SCENARIUSZE DIAGNOSTYCZNE (Troubleshooting)                               │
│  ├── S04: Srebrne smugi na PA66 - pełna diagnoza                          │
│  ├── S05: Wypaczenia części z PP-GF30                                      │
│  └── S06: Niedolewy w thin-wall PC                                         │
│                                                                             │
│  SCENARIUSZE OBLICZENIOWE (Calculations)                                   │
│  ├── S07: Dobór wtryskarki dla nowego projektu                            │
│  ├── S08: Optymalizacja czasu cyklu                                        │
│  └── S09: Tolerancje dla precyzyjnej części                                │
│                                                                             │
│  SCENARIUSZE ZŁOŻONE (Multi-agent)                                         │
│  ├── S10: Kompletna analiza nowego projektu                                │
│  └── S11: Optymalizacja istniejącej produkcji                              │
│                                                                             │
│  SCENARIUSZE CAD/GEOMETRY (NEW) ⭐                                          │
│  ├── S12: Upload STEP i automatyczna analiza DFM                          │
│  └── S13: Dobór wtryskarki na podstawie geometrii 3D                      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🔹 Scenariusz 01: Parametry wtrysku dla nowego materiału

### Zapytanie użytkownika

```
"Jakie parametry wtrysku dla PA66-GF30? Będziemy robić obudowę sterownika 
pod maskę samochodu."
```

### Analiza zapytania

```python
# Query Analyzer output
{
    "intent": "PARAMETERS",
    "entities": {
        "material": "PA66-GF30",
        "application": "obudowa sterownika",
        "environment": "pod maskę samochodu"
    },
    "confidence": 0.95,
    "requires_retrieval": True,
    "suggested_agent": "parameters_agent"
}
```

### Retrieval

```python
# Chunks retrieved (top 5 of 10)
[
    {
        "id": "PA66_GF30_processing",
        "content": "PA66-GF30: temp. stopu 275-300°C (opt 290°C), temp. formy 80-120°C...",
        "score": 0.94
    },
    {
        "id": "PA66_GF30_drying",
        "content": "PA66-GF30 wymaga suszenia 80°C przez 4h, max wilgotność 0.15%...",
        "score": 0.91
    },
    {
        "id": "PA66_GF30_shrinkage",
        "content": "Skurcz PA66-GF30: wzdłuż 0.2-0.6% (typ 0.4%), w poprzek 0.6-1.2%...",
        "score": 0.88
    },
    {
        "id": "PA66_GF30_warpage",
        "content": "WYSOKA ANIZOTROPIA skurczu (2.25×) - główna przyczyna wypaczeń...",
        "score": 0.85
    },
    {
        "id": "underhood_applications",
        "content": "Dla elementów pod maską: HDT min 200°C, PA66-GF30 HDT=250°C OK...",
        "score": 0.82
    }
]
```

### ISREL Check

```python
# ISREL verification
{
    "is_relevant": True,
    "relevance_score": 0.91,
    "missing_information": [],
    "explanation": "Kontekst zawiera pełne parametry przetwórstwa, suszenie, 
                   skurcz i specyfikę aplikacji pod maską"
}
```

### Wygenerowana odpowiedź

```markdown
## Parametry wtrysku PA66-GF30 dla obudowy sterownika pod maską

### Temperatura
| Parametr | Zakres | Optimum | Uwagi |
|----------|--------|---------|-------|
| Temp. stopu | 275-300°C | **290°C** | Nie przekraczać 300°C |
| Temp. formy | 80-120°C | **100°C** | Wysoka dla krystaliczności |
| Temp. wyjęcia | ~120°C | - | Sztywność wystarczająca |

### Ciśnienie i prędkość
- **Ciśnienie wtrysku:** 1000-1800 bar
- **Prędkość wtrysku:** Średnia (dla ochrony włókien)
- **Przeciwciśnienie:** 30 bar (niższe chroni włókna)

### ⚠️ SUSZENIE - OBOWIĄZKOWE
| Parametr | Wartość |
|----------|---------|
| Temperatura | **80°C** |
| Czas | **4 godziny** |
| Max wilgotność | **0.15%** |
| Typ suszarki | Z osuszaczem |

### ⚠️ KRYTYCZNE dla tej aplikacji

1. **HDT = 250°C** - idealny dla elementów pod maską (wymóg ~200°C)
2. **ANIZOTROPIA SKURCZU 2.25×** - skurcz w poprzek włókien 2× większy!
   - Wyrównaj temp. obu połówek formy (max różnica 3°C)
   - Rozważ wiele przewężek dla równomiernej orientacji
   - Użyj fixture do chłodzenia po wyjęciu

### Skurcz do kompensacji w formie
- Wzdłuż przepływu: **0.4%** (0.2-0.6%)
- W poprzek: **0.9%** (0.6-1.2%)
- Dla wymiarów krytycznych uwzględnij kierunek włókien!

### Dodatkowe zalecenia dla motoryzacji
- Forma z hartowanej stali (min 50 HRC) - włókno szklane ściera
- Sprawdź odporność chemiczną na oleje silnikowe
- Certyfikacja OEM może wymagać konkretnego gatunku (np. Ultramid A3WG6)

---
**Confidence: 91%** | Źródła: PA66_GF30_datasheet, automotive_guidelines
```

### ISSUP Check

```python
# ISSUP verification
{
    "is_supported": True,
    "support_score": 0.89,
    "supported_claims": [
        "Temp. stopu 275-300°C (opt 290°C)",
        "Suszenie 80°C/4h",
        "Max wilgotność 0.15%",
        "HDT 250°C",
        "Anizotropia 2.25×",
        "Skurcz wzdłuż 0.4%, poprzek 0.9%"
    ],
    "unsupported_claims": [
        "Fixture do chłodzenia - wiedza ekspercka"
    ],
    "hallucination_risk": "low"
}
```

---

## 🔹 Scenariusz 04: Srebrne smugi na PA66 - pełna diagnoza

### Zapytanie użytkownika

```
"Mamy problem ze srebrnymi smugami na części z PA66. Smugi pojawiły się 
nagle po weekendzie. Co sprawdzić?"
```

### Analiza zapytania

```python
{
    "intent": "TROUBLESHOOTING",
    "entities": {
        "defect": "srebrne_smugi",
        "material": "PA66",
        "timing": "po weekendzie"
    },
    "confidence": 0.97,
    "suggested_agent": "troubleshooting_agent"
}
```

### Retrieval - rozszerzony dla troubleshooting

```python
# Retrieval z focus na PA66 + silver streaks
[
    {
        "id": "D001_silver_streaks_main",
        "content": "Srebrne smugi - najczęstsza przyczyna: WILGOĆ (50%+)...",
        "score": 0.96
    },
    {
        "id": "PA66_moisture_sensitivity",
        "content": "PA66 jest silnie higroskopijny, absorbuje do 2.5% wilgoci...",
        "score": 0.93
    },
    {
        "id": "D001_C001_moisture_cause",
        "content": "Jak zidentyfikować wilgoć: smugi od początku produkcji...",
        "score": 0.90
    },
    {
        "id": "PA66_drying_requirements",
        "content": "PA66 suszenie: 80°C/4h, max 0.2%, suszarka z osuszaczem...",
        "score": 0.88
    },
    {
        "id": "D001_diagnostic_tree",
        "content": "Drzewo diagnostyczne: S1→Czy materiał był suszony?...",
        "score": 0.85
    }
]
```

### Wygenerowana odpowiedź

```markdown
## 🔍 Diagnoza: Srebrne smugi na PA66

### ⚠️ NAJBARDZIEJ PRAWDOPODOBNA PRZYCZYNA: WILGOĆ

**Wskazówka kluczowa:** "Po weekendzie" = materiał stał i nasiąkł wilgocią!

PA66 jest **silnie higroskopijny** - absorbuje ~1.2% wilgoci w 24h.
Weekend = 48-72h = materiał prawie na pewno za mokry.

---

### 🔬 DRZEWO DIAGNOSTYCZNE

```
START
  │
  ▼
┌─────────────────────────────────────────────────┐
│ Q1: Czy materiał był suszony przed produkcją?   │
├─────────────────────────────────────────────────┤
│ NIE → STOP! To prawie na pewno wilgoć.         │
│       Wysusz 80°C / 4h i wznów produkcję.      │
│                                                 │
│ TAK → Przejdź do Q2                            │
└─────────────────────────────────────────────────┘
  │ TAK
  ▼
┌─────────────────────────────────────────────────┐
│ Q2: Czy suszarka działała cały weekend?         │
├─────────────────────────────────────────────────┤
│ NIE → Materiał w leju nasiąkł! Opróżnij lej,   │
│       wysusz na nowo.                          │
│                                                 │
│ TAK → Przejdź do Q3                            │
└─────────────────────────────────────────────────┘
  │ TAK
  ▼
┌─────────────────────────────────────────────────┐
│ Q3: Zmierz wilgotność materiału (<0.2%?)        │
├─────────────────────────────────────────────────┤
│ >0.2% → Wydłuż suszenie lub sprawdź punkt rosy │
│                                                 │
│ <0.2% → Przejdź do Q4 (inne przyczyny)         │
└─────────────────────────────────────────────────┘
```

---

### 📋 QUICK WINS - sprawdź TERAZ

1. ✅ **Zmierz wilgotność granulatu** (powinna być <0.2%)
2. ✅ **Sprawdź czy suszarka działała** (punkt rosy <-30°C)
3. ✅ **Opróżnij lej** i zasusz świeży materiał
4. ✅ **Quick test:** Podgrzej granulat na 120°C - jeśli paruje = mokry

---

### 📊 PRZYCZYNY WG PRAWDOPODOBIEŃSTWA (dla PA66)

| Przyczyna | Prob. | Jak sprawdzić |
|-----------|-------|---------------|
| 🥇 **Wilgoć w materiale** | **85%** | Wilgotnościomierz <0.2% |
| 🥈 Degradacja termiczna | 10% | Żółknięcie, dym z dyszy |
| 🥉 Uwięzione powietrze | 3% | Smugi przy przewężce |
| Zanieczyszczenie | 2% | Zmiana partii materiału |

---

### ✅ ROZWIĄZANIE DLA WILGOCI

```
PROTOKÓŁ SUSZENIA PA66
═══════════════════════
Temperatura:  80°C
Czas:         4 godziny (minimum!)
Max wilgoć:   0.2%
Suszarka:     Z OSUSZACZEM (nie gorącym powietrzem!)
Punkt rosy:   <-30°C
Ilość w leju: Max na 2h produkcji
```

**Po wysuszeniu:** Pierwsze 10 wtrysków do odrzucenia (przepłukanie).

---

### 🔄 PREWENCJA NA PRZYSZŁOŚĆ

1. Suszarka z timerem - włącza się automatycznie 4h przed produkcją
2. Izolowany/podgrzewany lej
3. Max 2h materiału w leju
4. Szczelne opakowania (Big Bag z wkładką PE)
5. Monitoring punktu rosy suszarki

---
**Confidence: 95%** | Priorytet: WYSOKI | Źródła: D001, PA66_datasheet
```

---

## 🔹 Scenariusz 07: Dobór wtryskarki dla nowego projektu

### Zapytanie użytkownika

```
"Potrzebuję dobrać wtryskarkę do produkcji obudowy z ABS. 
Wymiary: 200x150x40mm, grubość ścianki 2.5mm, forma 4-gniazdowa.
Jaka siła zwarcia i jaki model?"
```

### Przetwarzanie przez Calculation Agent

```python
# Krok 1: Oblicz powierzchnię rzutu
projected_area_cm2 = 20 * 15  # 300 cm² per gniazdo

# Krok 2: Oblicz siłę zwarcia
from mold_engineering_knowledge import calculate_clamping_force

result = calculate_clamping_force(
    projected_area_cm2=300,
    cavity_pressure_bar=400,  # ABS - typowe
    safety_factor=1.1,
    num_cavities=4,
    include_runner_area=True,
    runner_percent=10
)

# Wynik: 580 kN = 59 ton × 4 gniazda × 1.1 × 1.1 = ~290 ton
```

```python
# Krok 3: Oblicz objętość wtrysku
part_volume_cm3 = 20 * 15 * 4 * 0.25 * 0.8  # Przybliżenie: 240 cm³
# + runner 10%: 264 cm³
# × 4 gniazda: ~1060 cm³
# Wykorzystanie 70%: potrzeba ślimaka na ~1500 cm³

# Krok 4: Dobór maszyny
from machines_kb import select_machine

machines = select_machine(
    required_clamping_force_ton=290,
    required_shot_volume_cm3=1060
)
```

### Wygenerowana odpowiedź

```markdown
## 🏭 Dobór wtryskarki dla obudowy ABS 4-gniazdowej

### Dane wejściowe
| Parametr | Wartość |
|----------|---------|
| Wymiary części | 200 × 150 × 40 mm |
| Grubość ścianki | 2.5 mm |
| Materiał | ABS |
| Liczba gniazd | 4 |

### 📐 Obliczenia

#### Powierzchnia rzutu
```
A_part = 200 × 150 = 30,000 mm² = 300 cm² (per gniazdo)
A_total = 300 × 4 × 1.1 (runner) = 1,320 cm²
```

#### Siła zwarcia
```
Ciśnienie w gnieździe (ABS): ~400 bar
F = 1,320 cm² × 400 bar × 0.1 × 1.1 (SF)
F = 5,808 kN = 592 ton

Rekomendacja: 650 ton (z zapasem)
```

#### Objętość wtrysku
```
Objętość części: ~240 cm³ × 4 = 960 cm³
+ Runner 10%: 1,056 cm³
Ślimak: min 1,500 cm³ (70% wykorzystania)
```

### 🏆 REKOMENDOWANE MASZYNY

| Rank | Model | Siła | Shot | Cena | Score |
|------|-------|------|------|------|-------|
| 🥇 | **ENGEL victory 650** | 650 t | 1,890 cm³ | 380-520k€ | 95 |
| 🥈 | KraussMaffei CX 650 | 650 t | 1,750 cm³ | 360-500k€ | 92 |
| 🥉 | Haitian MA6500 | 650 t | 2,100 cm³ | 180-250k€ | 88 |

### 📊 Szczegóły ENGEL victory 650

```
Siła zwarcia:      650 ton (6,500 kN)
Objętość wtrysku:  1,890 cm³ (ślimak Ø80)
Rozstaw kolumn:    920 × 820 mm ✓
Wymiary płyty:     1,150 × 1,050 mm ✓
Min/max wys. formy: 350-900 mm ✓
Suchy cykl:        2.8 s
Sterowanie:        CC300

Cena orientacyjna: 380,000-520,000 EUR
```

### ⚠️ UWAGI

1. **Zapas siły:** 650 ton daje 10% zapasu vs obliczone 592t - OK
2. **Wykorzystanie cylindra:** 1056/1890 = 56% - OPTYMALNIE
3. **Rozstaw kolumn:** Sprawdź czy forma 4-gniazdowa zmieści się
4. **Alternatywa budżetowa:** Haitian MA6500 - 50% taniej, podobne parametry

### 💰 PORÓWNANIE KOSZTÓW

| Marka | Cena | Serwis | Energia | TCO 5 lat |
|-------|------|--------|---------|-----------|
| ENGEL | 450k€ | ++ | + | ~550k€ |
| KraussMaffei | 430k€ | ++ | + | ~530k€ |
| Haitian | 210k€ | + | + | ~280k€ |

---
**Confidence: 92%** | Obliczenia: F004, shot_volume
```

---

## 🔹 Scenariusz 09: Tolerancje dla precyzyjnej części

### Zapytanie użytkownika

```
"Jaka tolerancja dla wymiaru 85mm na części z POM? To element mechanizmu 
zegarkowego, wymiar krytyczny przez płaszczyznę podziału."
```

### Przetwarzanie przez Tolerance Agent

```python
from mold_engineering_knowledge import calculate_tolerance

result = calculate_tolerance(
    dimension_mm=85,
    material="POM",
    dimension_type="A",  # Przez płaszczyznę podziału
    series=2  # Accurate - dla zegarków
)
```

### Wygenerowana odpowiedź

```markdown
## 📏 Tolerancja dla POM Ø85mm (mechanizm zegarkowy)

### Dane wejściowe
| Parametr | Wartość |
|----------|---------|
| Wymiar nominalny | 85 mm |
| Materiał | POM |
| Typ wymiaru | A (przez płaszczyznę podziału) |
| Seria | 2 (Accurate) |
| Aplikacja | Mechanizm zegarkowy |

### 📐 Obliczenie wg DIN 16742 / ISO 20457

```
Krok 1: Grupa tolerancji
  POM + Seria 2 (Accurate) → TG5

Krok 2: Tolerancja bazowa dla TG5, 85mm
  Zakres 80-120mm → T_base = 0.72 mm

Krok 3: Mnożnik dla Type A
  Type A (przez PL) → k = 1.5
  
Krok 4: Tolerancja końcowa
  T = 0.72 × 1.5 = 1.08 mm
  
Wynik: 85 ±0.54 mm
```

### 📋 WYNIK

| Parametr | Wartość |
|----------|---------|
| **Tolerancja** | **±0.54 mm** |
| Wymiar min | 84.46 mm |
| Wymiar max | 85.54 mm |
| Pasmo | 1.08 mm |
| Grupa tolerancji | TG5 |
| Norma | DIN 16742:2013 |

### ⚠️ ANALIZA DLA MECHANIZMU ZEGARKOWEGO

**Problem:** ±0.54 mm może być ZA DUŻO dla precyzyjnego mechanizmu!

### 🔧 OPCJE POPRAWY

| Opcja | Tolerancja | Koszt | Uwagi |
|-------|------------|-------|-------|
| Seria 3 (Precision) | ±0.40 mm | +30% | Wymaga ścisłej kontroli procesu |
| Typ B (bez PL) | ±0.36 mm | Zmiana formy | Jeśli możliwe konstrukcyjnie |
| Seria 3 + Typ B | ±0.27 mm | +50% | Najlepsza opcja |
| Obróbka wykańczająca | ±0.05 mm | +znaczny | Toczenie/frezowanie po wtrysku |

### 💡 REKOMENDACJE

1. **Dla mechanizmu zegarkowego** rozważ:
   - Zmianę konstrukcji formy na Type B (wymiar w jednej połówce)
   - Seria 3 (Precision) z kontrolą SPC
   
2. **Alternatywnie:**
   - POM można precyzyjnie obrabiać skrawaniem
   - Koszt: +0.5-2€/szt ale tolerancja ±0.02mm

3. **POM jako materiał:**
   - ✅ Doskonała stabilność wymiarowa
   - ✅ Niski skurcz izotropowy (~2%)
   - ✅ Nie wymaga suszenia
   - ✅ Idealny do elementów precyzyjnych

### 📊 Porównanie z Type B (jeśli możliwe)

| Konfiguracja | Tolerancja | Poprawa |
|--------------|------------|---------|
| Type A, Seria 2 | ±0.54 mm | bazowa |
| **Type B, Seria 2** | **±0.36 mm** | **33% lepiej** |
| Type B, Seria 3 | ±0.27 mm | 50% lepiej |

---
**Confidence: 95%** | Norma: DIN 16742:2013 / ISO 20457:2018
```

---

## 🔹 Scenariusz 10: Kompletna analiza nowego projektu

### Zapytanie użytkownika

```
"Mam nowy projekt - obudowa kontrolera IoT z PC, wymiary 120x80x25mm, 
ścianka 1.8mm, soczewka LED zintegrowana, produkcja 50k/rok. 
Potrzebuję kompletnej analizy: materiał, parametry, forma, maszyna."
```

### Multi-agent orchestration

```python
# Orchestrator uruchamia sekwencję agentów

# 1. Query Analyzer
analysis = {
    "intent": "COMPREHENSIVE_ANALYSIS",
    "entities": {
        "material": "PC",
        "dimensions": "120x80x25mm",
        "wall_thickness": 1.8,
        "feature": "soczewka LED",
        "volume": "50k/rok"
    },
    "required_agents": [
        "material_agent",
        "parameters_agent", 
        "calculation_agent",
        "machine_agent"
    ]
}

# 2. Material Agent
# Weryfikuje PC dla optyki, sugeruje alternatywy

# 3. Parameters Agent  
# Parametry PC z uwzględnieniem optyki

# 4. Calculation Agent
# Siła zwarcia, czas cyklu, tolerancje

# 5. Machine Agent
# Dobór maszyny dla 50k/rok
```

### Wygenerowana odpowiedź

```markdown
## 📋 KOMPLETNA ANALIZA PROJEKTU: Obudowa kontrolera IoT

---

### 1️⃣ MATERIAŁ: PC (Poliwęglan)

#### ✅ Ocena wyboru
| Kryterium | Ocena | Komentarz |
|-----------|-------|-----------|
| Przezroczystość | ⭐⭐⭐⭐⭐ | Idealny dla soczewki LED |
| Wytrzymałość | ⭐⭐⭐⭐⭐ | Odporność na uderzenia |
| Przetwarzalność | ⭐⭐⭐ | Wymaga uwagi (suszenie!) |
| Koszt | ⭐⭐⭐ | Średni (~3-4€/kg) |

#### 📊 Właściwości kluczowe
- HDT: 125°C - OK dla elektroniki
- Skurcz: 0.5-0.8% - przewidywalny, izotropowy
- Przezroczystość: 88-90%

#### ⚠️ KRYTYCZNE WYMAGANIA
```
🔴 SUSZENIE OBOWIĄZKOWE: 120°C / 4h / max 0.02%
🔴 NIE używać środków antyadhezyjnych (ESC!)
🔴 Forma dla optyki: polerowana do lustra
```

#### 🔄 Alternatywy do rozważenia
| Materiał | Zalety | Wady |
|----------|--------|------|
| **PMMA** | Lepsza optyka, tańszy | Kruchy |
| **COC** | Świetna optyka, łatwy | Droższy |
| **PC/PMMA blend** | Kompromis | Ograniczona dostępność |

---

### 2️⃣ PARAMETRY PRZETWÓRSTWA

```
╔═══════════════════════════════════════════════════════╗
║              PARAMETRY WTRYSKU PC                      ║
╠═══════════════════════════════════════════════════════╣
║ TEMPERATURY                                            ║
║ ├── Strefa 1 (lej):     250°C                         ║
║ ├── Strefa 2:           280°C                         ║
║ ├── Strefa 3:           300°C                         ║
║ ├── Strefa 4 (dysza):   290°C                         ║
║ └── Forma:              100-110°C ⭐ (dla optyki!)    ║
║                                                        ║
║ WTRYSK                                                 ║
║ ├── Ciśnienie:          900-1200 bar                  ║
║ ├── Prędkość:           WOLNA przy przewężce!         ║
║ ├── Profil:             Slow → Medium → Slow          ║
║ └── Punkt przełączenia: 95% wypełnienia               ║
║                                                        ║
║ DOCISK                                                 ║
║ ├── Ciśnienie:          60-70% wtrysku                ║
║ └── Czas:               8-12s (zależy od grubości)    ║
║                                                        ║
║ CHŁODZENIE                                             ║
║ └── Czas:               ~15s (obliczony poniżej)      ║
╚═══════════════════════════════════════════════════════╝
```

#### 💡 Wskazówki dla optyki
1. **Wolny wtrysk przy przewężce** - unikaj jettingu
2. **Wysoka temp. formy (110°C)** - lepsza jakość powierzchni
3. **Długi docisk** - kompensacja skurczu przy soczewce
4. **Forma wypolerowana** - VDI 0 lub lepiej

---

### 3️⃣ OBLICZENIA

#### Siła zwarcia
```python
# Dane
A_projected = 120 × 80 = 9,600 mm² = 96 cm²
P_cavity = 500 bar  # PC, optyka
SF = 1.15  # dla optyki wyższy
Runner = 10%

# Obliczenie
F = 96 × 1.1 × 500 × 0.1 × 1.15
F = 607 kN = 62 ton

Rekomendacja: 80 ton (z zapasem)
```

#### Czas chłodzenia (Menges)
```python
# Dane
s = 1.8 mm
α = 0.11 mm²/s (PC)
T_m = 300°C
T_w = 110°C
T_e = 130°C (Tg PC = 150°C)

# Obliczenie
t_cool = (1.8² / (π² × 0.11)) × ln((4/π) × (300-110)/(130-110))
t_cool = (3.24 / 1.086) × ln(12.1)
t_cool = 2.98 × 2.49 = 7.4s

+ 100% margines dla optyki = 15s
```

#### Czas cyklu
```
t_dry = 2.5s (80 ton, mała maszyna)
t_inj = 1.5s
t_hold = 10s
t_cool = 15s

TOTAL = 2.5 + 1.5 + 10 + 15 = 29s
```

#### Wydajność
```
Cykli/h = 3600 / 29 = 124
Części/h = 124
Części/zmianę (8h) = 992
Dni do 50k = 50,000 / 992 ≈ 51 dni roboczych
```

---

### 4️⃣ DOBÓR MASZYNY

#### Wymagania
| Parametr | Wymagane | Uwagi |
|----------|----------|-------|
| Siła zwarcia | 62 ton | Min 80 ton z zapasem |
| Objętość wtrysku | ~45 cm³ | Ślimak Ø30-35 OK |
| Typ | Elektryczna | Precyzja dla optyki |

#### 🏆 REKOMENDACJA: ENGEL e-motion 80

```
Model:           ENGEL e-motion 80 TL
Siła zwarcia:    80 ton ✓
Ślimak:          Ø30 (71 cm³) ✓
Typ:             Elektryczna ✓
Precyzja:        ±0.01mm ✓
Suchy cykl:      1.4s ✓
Cena:            ~120-150k EUR
```

**Dlaczego elektryczna?**
- Precyzja dla optyki
- Powtarzalność dla soczewki LED
- Energooszczędna (50k/rok to dużo)
- Cleanroom-ready

#### Alternatywy
| Model | Siła | Typ | Cena |
|-------|------|-----|------|
| KraussMaffei PX 80 | 80t | Electric | 110-140k€ |
| Haitian Venus 80 | 80t | Electric | 60-80k€ |
| Arburg 470 A | 80t | Electric | 100-130k€ |

---

### 5️⃣ FORMA - REKOMENDACJE

```
╔═══════════════════════════════════════════════════════╗
║              SPECYFIKACJA FORMY                        ║
╠═══════════════════════════════════════════════════════╣
║ Typ:            1-gniazdowa (optyka!)                 ║
║ Stal:           420SS lub NAK80 (polerowana)          ║
║ Wykończenie:    VDI 0 (lustro) przy soczewce          ║
║ Hot runner:     TAK (valve gate zalecany)             ║
║ Odpowietrzenie: Precyzyjne, szczególnie przy soczewce ║
║ Chłodzenie:     Conformal przy soczewce               ║
╚═══════════════════════════════════════════════════════╝
```

---

### 📊 PODSUMOWANIE PROJEKTU

| Aspekt | Wartość/Decyzja |
|--------|-----------------|
| **Materiał** | PC (Makrolon, Lexan) |
| **Maszyna** | ENGEL e-motion 80 TL |
| **Forma** | 1-gniazdowa, hot runner |
| **Czas cyklu** | ~29s |
| **Wydajność** | ~125 szt/h |
| **Koszt maszyny** | ~130k EUR |
| **Koszt formy (szac.)** | ~35-50k EUR |

### ✅ NEXT STEPS

1. [ ] Potwierdzić gatunek PC z dostawcą (optyczny)
2. [ ] Symulacja Moldflow dla soczewki
3. [ ] Specyfikacja formy dla narzędziowni
4. [ ] Próbki materiału do testów optycznych
5. [ ] RFQ na formę (min. 3 oferty)

---
**Confidence: 89%** | Agents: material, parameters, calculation, machine
**Czas generacji: 4.2s** | Retrieval iterations: 2
```

---

## 🔷 Scenariusze CAD/Geometry (NEW)

Nowa kategoria scenariuszy wykorzystująca integrację CAD Viewer z systemem RAG.

---

## 🔹 Scenariusz 12: Upload STEP i automatyczna analiza DFM

### Kontekst

Użytkownik uploaduje plik STEP nowego detalu i chce szybko sprawdzić czy geometria jest odpowiednia do wtrysku.

### Zapytanie użytkownika

```
[Użytkownik uploaduje: housing_v3.step]

"Sprawdź czy ta obudowa nadaje się do wtrysku z PA66-GF30. 
Zaznacz problemy na modelu."
```

### Flow systemu

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       S12: UPLOAD STEP + DFM ANALYSIS                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  STEP 1: FILE UPLOAD & CONVERSION                                           │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  POST /api/models/upload                                            │    │
│  │  housing_v3.step (2.3 MB)                                           │    │
│  │  ↓                                                                  │    │
│  │  Celery Worker: pythonocc → tessellate → glTF (LOD: low/med/high)  │    │
│  │  Status: COMPLETED (8.2s)                                           │    │
│  │  model_id: "mdl_abc123"                                             │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                   ↓                                         │
│  STEP 2: AUTOMATIC GEOMETRY ANALYSIS                                        │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  POST /api/geometry/mdl_abc123/analyze                              │    │
│  │  material_id: "PA66_GF30"                                           │    │
│  │  analyses: [wall_thickness, draft_angles, undercuts, projected_area]│    │
│  │  ↓                                                                  │    │
│  │  WallThicknessAnalyzer  → min: 1.2mm, max: 3.8mm, ratio: 3.17x     │    │
│  │  DraftAngleAnalyzer     → 3 faces < 1°, min: 0.5°                  │    │
│  │  UndercutDetector       → 2 undercuts detected (side snaps)        │    │
│  │  ProjectedAreaCalc      → XY: 96.5cm², optimal: X (38.7cm²)        │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                   ↓                                         │
│  STEP 3: QUERY ANALYSIS                                                     │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  Intent: GEOMETRY                                                   │    │
│  │  Entities:                                                          │    │
│  │    material: "PA66-GF30"                                            │    │
│  │    cad_model_id: "mdl_abc123"                                       │    │
│  │    analysis_type: "dfm_check"                                       │    │
│  │  Confidence: 0.97                                                   │    │
│  │  Agent: geometry_agent                                              │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                   ↓                                         │
│  STEP 4: GEOMETRY AGENT PROCESSING                                          │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  Tools called:                                                      │    │
│  │  1. assess_wall_thickness(wall_analysis, material="PA66_GF30")     │    │
│  │     → WARNING: variation 3.17x (max 2.0x for GF)                   │    │
│  │  2. check_draft_angles(draft_analysis, is_textured=False)          │    │
│  │     → ERROR: 3 faces with insufficient draft                       │    │
│  │  3. detect_undercuts(undercut_analysis)                            │    │
│  │     → WARNING: 2 undercuts, require 2 slides                       │    │
│  │  4. calculate_projected_area(area_analysis)                        │    │
│  │     → optimal X direction, ~55 ton for PA66-GF30                   │    │
│  │                                                                     │    │
│  │  Moldability Score: 68/100                                          │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                   ↓                                         │
│  STEP 5: SELF-RAG VERIFICATION                                              │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  ISREL: 0.91 (geometry data + PA66-GF30 DFM guidelines)            │    │
│  │  ISSUP: 0.88 (recommendations based on material-specific rules)    │    │
│  │  Overall confidence: 0.89                                           │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Wygenerowana odpowiedź

```markdown
## 🔍 Analiza DFM: housing_v3.step dla PA66-GF30

### Moldability Score: 68/100 ⚠️

Detal wymaga modyfikacji przed produkcją.

---

### ❌ PROBLEMY KRYTYCZNE (1)

**1. Niewystarczające kąty pochylenia**
- 3 ściany mają kąt < 1° (minimum dla PA66-GF30: 1°)
- Minimum wykryte: 0.5°
- **Lokalizacja:** ściany ID 23, 24, 25 (podświetlone na czerwono)
- **Rozwiązanie:** Dodaj min. 1.5° pochylenia na zaznaczonych ścianach

---

### ⚠️ OSTRZEŻENIA (2)

**1. Zmienność grubości ścianek**
- Min: 1.2mm | Max: 3.8mm | Średnia: 2.1mm
- Variation ratio: 3.17x (max dla GF: 2.0x)
- **Ryzyko:** sink marks, warpage, differential shrinkage
- **Lokalizacja:** gruba sekcja w narożniku (podświetlona na żółto)
- **Rozwiązanie:** 
  - Coring sekcji 3.8mm do ~2.5mm
  - Lub dodanie żeber zamiast grubej sekcji

**2. Podcięcia wymagające suwaków**
- Wykryto: 2 podcięcia (zatrzaski boczne)
- Szacowany koszt formy: +35% (2 suwaki)
- **Rozwiązanie alternatywne:** Rozważ montaż zatrzasków jako osobne komponenty

---

### ✅ PARAMETRY POZYTYWNE

| Parametr | Wartość | Status |
|----------|---------|--------|
| Volume | 125 cm³ | OK |
| Projected area (opt.) | 38.7 cm² | OK |
| Estimated clamping | 55 ton | OK |
| Wall avg (dla GF) | 2.1 mm | OK |

---

### 📐 REKOMENDOWANA WTRYSKARKA

Dla PA66-GF30 z polem rzutu 38.7 cm²:
- **Siła zwarcia:** min. 55 ton (z SF 1.1)
- **Sugerowana maszyna:** 80 ton (ENGEL, Arburg)
- **Shot volume:** ~140 cm³ (z poduszką)

---

### 🎯 NASTĘPNE KROKI

1. [ ] Popraw kąty pochylenia na zaznaczonych ścianach
2. [ ] Rozważ coring grubej sekcji
3. [ ] Decyzja: suwaki vs osobne zatrzaski
4. [ ] Po modyfikacjach: re-upload i ponowna analiza

---
**Confidence: 89%** | Agent: geometry_agent
**Geometry highlights: 5** (3 red, 2 yellow)
```

### Geometry Highlights (dla frontendu)

```json
{
  "geometry_highlights": [
    {
      "type": "error",
      "issue_type": "insufficient_draft",
      "message": "Kąt pochylenia 0.5° < wymagane 1°",
      "affected_faces": [23, 24, 25],
      "color": "#ef4444"
    },
    {
      "type": "warning",
      "issue_type": "wall_variation",
      "message": "Grubość 3.8mm - ryzyko sink marks",
      "coordinates": [45.2, 30.1, 12.5],
      "radius": 8.0,
      "color": "#f59e0b"
    },
    {
      "type": "warning",
      "issue_type": "undercut",
      "message": "Podcięcie - wymaga suwaka",
      "coordinates": [12.0, -25.3, 8.7],
      "radius": 5.0,
      "color": "#f59e0b"
    },
    {
      "type": "warning",
      "issue_type": "undercut",
      "message": "Podcięcie - wymaga suwaka",
      "coordinates": [12.0, 25.3, 8.7],
      "radius": 5.0,
      "color": "#f59e0b"
    }
  ]
}
```

---

## 🔹 Scenariusz 13: Dobór wtryskarki na podstawie geometrii 3D

### Kontekst

Użytkownik ma już załadowany model CAD i wybrany materiał. Chce dobrać odpowiednią wtryskarkę uwzględniając geometrię detalu.

### Zapytanie użytkownika

```
[Model CAD: housing_v3.step już załadowany]
[Materiał: PA66-GF30 wybrany w kontekście]

"Dobierz wtryskarkę. Produkcja seryjna 500k szt/rok, 
preferowane maszyny ENGEL lub Arburg, max budget 150k EUR."
```

### Flow systemu

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                   S13: MACHINE SELECTION FROM GEOMETRY                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  CONTEXT FROM SESSION:                                                       │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  material_id: "PA66_GF30"                                           │    │
│  │  cad_model_id: "mdl_abc123"                                         │    │
│  │  geometry_analysis: {                                               │    │
│  │    volume_mm3: 125000,                                              │    │
│  │    projected_area: {xy: 96.5, xz: 45.2, yz: 38.7},                 │    │
│  │    optimal_direction: "X",                                          │    │
│  │    wall_avg_mm: 2.1                                                 │    │
│  │  }                                                                  │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                   ↓                                         │
│  STEP 1: QUERY ANALYSIS                                                     │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  Intent: MACHINE                                                    │    │
│  │  Entities:                                                          │    │
│  │    volume_per_year: 500000                                          │    │
│  │    manufacturers: ["ENGEL", "Arburg"]                               │    │
│  │    max_budget_eur: 150000                                           │    │
│  │  Context enriched with:                                             │    │
│  │    projected_area_cm2: 38.7 (from CAD)                              │    │
│  │    volume_cm3: 125 (from CAD)                                       │    │
│  │    material_pressure: 500 bar (PA66-GF30)                           │    │
│  │  Agent: machine_agent + geometry_agent (collaboration)              │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                   ↓                                         │
│  STEP 2: GEOMETRY-BASED CALCULATIONS                                        │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  Tool: suggest_machine_from_geometry                                │    │
│  │  ↓                                                                  │    │
│  │  F_clamp = 38.7 cm² × 500 bar × 1.1 / 9.81 = 55 ton                │    │
│  │  Suggested machine: 80 ton (with 10% safety margin)                │    │
│  │  Shot volume: 125 × 1.1 = 137.5 cm³                                │    │
│  │  Screw diameter: 40mm (for 100-200 cm³)                            │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                   ↓                                         │
│  STEP 3: CYCLE TIME ESTIMATION                                              │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  Tool: calculate_cooling_time_menges                                │    │
│  │  ↓                                                                  │    │
│  │  s = 2.1mm (avg wall)                                              │    │
│  │  Tm = 290°C (PA66-GF30 melt)                                       │    │
│  │  Tw = 100°C (mold)                                                 │    │
│  │  Te = 200°C (ejection PA66)                                        │    │
│  │  α = 0.12 mm²/s (thermal diffusivity)                              │    │
│  │  ↓                                                                  │    │
│  │  t_cool = 8.2s                                                     │    │
│  │  t_cycle = 2.5 (dry) + 2.0 (inject) + 3.0 (hold) + 8.2 + 1.5 = 17.2s│    │
│  │  Parts/hour = 3600 / 17.2 = 209 pcs                                │    │
│  │  Hours/year for 500k = 500000 / 209 = 2392h                        │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                   ↓                                         │
│  STEP 4: MACHINE RETRIEVAL & MATCHING                                       │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  Vector search: "ENGEL Arburg 80 ton PA66"                         │    │
│  │  Filters: clamping >= 80 ton, shot >= 140 cm³                      │    │
│  │  Budget: <= 150k EUR                                               │    │
│  │  ↓                                                                  │    │
│  │  Matched machines (top 3):                                          │    │
│  │  1. ENGEL e-motion 80 TL (score: 0.94)                             │    │
│  │  2. Arburg ALLROUNDER 470 A (score: 0.91)                          │    │
│  │  3. ENGEL victory 80 (score: 0.87)                                 │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                   ↓                                         │
│  STEP 5: SELF-RAG VERIFICATION                                              │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  ISREL: 0.93 (geometry + machine specs + material data)            │    │
│  │  ISSUP: 0.91 (calculations verified against formulas)              │    │
│  │  Overall confidence: 0.92                                           │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Wygenerowana odpowiedź

```markdown
## 🏭 Dobór wtryskarki dla housing_v3 (PA66-GF30)

### Obliczenia z geometrii 3D

| Parametr | Wartość | Źródło |
|----------|---------|--------|
| **Volume** | 125 cm³ | CAD model |
| **Projected area** | 38.7 cm² | Analiza (kierunek X) |
| **Wall thickness avg** | 2.1 mm | CAD analysis |
| **Material pressure** | 500 bar | PA66-GF30 datasheet |

**Wymagana siła zwarcia:**
```
F = A × P × SF = 38.7 × 500 × 1.1 / 9.81 = 55 ton
```
Z 10% marginesem: **min. 60 ton**, sugerowane **80 ton**

---

### 🥇 REKOMENDACJA #1: ENGEL e-motion 80 TL

| Spec | Wartość | Status |
|------|---------|--------|
| Siła zwarcia | 80 ton | ✅ +45% zapas |
| Max shot (40mm) | 166 cm³ | ✅ +20% zapas |
| Rozstaw kolumn | 370 × 320 mm | ✅ |
| Max ciśnienie | 2400 bar | ✅ |
| Cena orientacyjna | ~130k EUR | ✅ w budżecie |

**Zalety dla PA66-GF30:**
- Pełny elektryczny = precyzja ±0.01mm
- Regeneracja energii = niższe koszty
- Idealne dla 500k szt/rok (2 zmiany)

---

### 🥈 ALTERNATYWA: Arburg ALLROUNDER 470 A

| Spec | Wartość | Status |
|------|---------|--------|
| Siła zwarcia | 80 ton | ✅ |
| Max shot (40mm) | 149 cm³ | ✅ |
| Cena orientacyjna | ~115k EUR | ✅ |

**Uwaga:** Mniejszy shot volume - mniejszy margines na poduszkę.

---

### ⏱️ Szacowany czas cyklu

```
Dry cycle:      2.5s
Injection:      2.0s  
Holding:        3.0s
Cooling:        8.2s  (Menges, s=2.1mm)
Ejection:       1.5s
─────────────────────
TOTAL:          17.2s
```

**Wydajność:**
- Parts/hour: **209 szt**
- Hours for 500k: **2,392 h** (~1.4 zmian/rok przy 2500h)
- Machine utilization: ~60% przy 1 zmianie

---

### 💰 Kalkulacja ROI

| Pozycja | Wartość |
|---------|---------|
| Cena maszyny | ~130k EUR |
| Koszt formy (szac.) | ~45k EUR (2 suwaki) |
| CAPEX total | ~175k EUR |
| Parts/year @ 60% util. | ~315k szt |
| Break-even | ~1.6 roku przy 500k planie |

---

### ✅ REKOMENDACJA KOŃCOWA

**ENGEL e-motion 80 TL** - najlepszy wybór dla:
- ✅ PA66-GF30 (precyzja, szybkie cykle)
- ✅ 500k szt/rok (capacity ok)
- ✅ Budget 150k EUR

**Następne kroki:**
1. [ ] RFQ do ENGEL Polska
2. [ ] Specyfikacja formy z 2 suwakami
3. [ ] Weryfikacja rozstawu kolumn vs wymiary formy

---
**Confidence: 92%** | Agents: geometry_agent, machine_agent, calculation_agent
**Geometry data used:** projected_area, volume, wall_thickness
```

---

## 📊 Statystyki scenariuszy

| Metryka | Wartość |
|---------|---------|
| **Liczba scenariuszy** | 13 |
| **Scenariusze CAD/Geometry** | 2 (S12, S13) |
| **Średni czas odpowiedzi** | 2-5s |
| **Średni confidence** | 89% |
| **Średnia liczba agentów** | 1.8 |
| **Średnia retrieval iterations** | 1.3 |

---

## 🎓 Zakończenie tutoriala

Gratulacje! Ukończyłeś tutorial budowy **Asystenta Technologa Wtrysku** z architekturą Self-RAG i integracją CAD.

### Co zbudowałeś:
- ✅ System RAG z weryfikacją ISREL/ISSUP
- ✅ 7 wyspecjalizowanych agentów Pydantic AI (w tym GeometryAgent)
- ✅ Bazę wiedzy 50+ materiałów, 33+ formuł, 110+ maszyn
- ✅ Diagnostykę 14+ typów wad
- ✅ **CAD Viewer z analizą DFM** (STEP/IGES/STL)
- ✅ **Geometry Analyzers** (wall thickness, draft angles, undercuts)
- ✅ Integrację z pakietem mold_engineering_knowledge

### Nowe możliwości CAD/Geometry:
- Upload i konwersja plików STEP/IGES/STL
- Automatyczna analiza Design for Moldability
- Wykrywanie problemów geometrycznych (grubość, pochylenia, podcięcia)
- Dobór wtryskarki na podstawie geometrii 3D
- Podświetlanie problemów w viewerze 3D

### Następne kroki:
1. Rozbudowa bazy materiałów o kolejne gatunki
2. Dodanie agenta dla hot runner
3. **Integracja z Moldflow dla symulacji wypełniania**
4. **Export do FEM (Nastran, Abaqus) dla analiz wytrzymałościowych**
5. Integracja z systemami MES/ERP
6. Fine-tuning na własnych danych produkcyjnych
7. Wdrożenie w środowisku produkcyjnym

---

**Dziękuję za przejście przez tutorial!**

*Autor: Artech Consult | Wersja: 3.0 (z CAD Integration) | Ostatnia aktualizacja: 2025*
