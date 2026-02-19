# Metodyka Troubleshootingu Wtrysku - Kompletna Dokumentacja

**Źródło:** Arburg Troubleshooting Injection Moulding Guide (Rapra Technology)
**Autorzy:** Vannessa Goodship (Warwick Manufacturing Group), Steve Barnfield (Arburg)
**Wersja adaptacji:** 3.0 dla systemu Injection Molding Assistant

---

## Spis treści

1. [Wprowadzenie i metodyka](#1-wprowadzenie-i-metodyka)
2. [Klasyfikacja wad](#2-klasyfikacja-wad)
3. [Katalog wad z drzewami decyzyjnymi](#3-katalog-wad)
4. [Quick Reference - Szybka diagnostyka](#4-quick-reference)
5. [Parametry maszyny i formy](#5-parametry-maszyny-i-formy)
6. [Case studies](#6-case-studies)

---

## 1. Wprowadzenie i metodyka

### 1.1 Zasada troubleshootingu

Skuteczny troubleshooting wtrysku zaczyna się **NIE gdy wada pojawia się na hali produkcyjnej**, ale **na etapie projektowania**. Prawidłowe zaprojektowanie formy i detalu z uwzględnieniem materiału eliminuje większość potencjalnych problemów.

### 1.2 Hierarchia przyczyn

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    HIERARCHIA PRZYCZYN WAD WTRYSKOWYCH                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  POZIOM 1: PROJEKTOWANIE (60% problemów można wyeliminować)                 │
│  ├── Konstrukcja detalu (grubości ścianek, żebra, podcięcia)               │
│  ├── Projekt formy (kanały, chłodzenie, odpowietrzenie)                    │
│  └── Dobór materiału (właściwości vs wymagania)                            │
│                                                                             │
│  POZIOM 2: MASZYNA I WYPOSAŻENIE (25% problemów)                           │
│  ├── Dobór wtryskarki (siła zwarcia, objętość wtrysku)                     │
│  ├── Konfiguracja ślimaka (L/D, stopień sprężania)                         │
│  └── System regulacji temperatury formy                                     │
│                                                                             │
│  POZIOM 3: PARAMETRY PROCESU (15% problemów)                               │
│  ├── Temperatury (cylinder, dysza, forma)                                  │
│  ├── Ciśnienia (wtrysk, docisku, przeciwciśnienie)                         │
│  ├── Czasy (wtrysk, docisk, chłodzenie)                                    │
│  └── Prędkości (wtrysk, obroty ślimaka)                                    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 1.3 Algorytm diagnostyczny

```
START: Wykryto wadę
    │
    ▼
┌─────────────────────────────────────┐
│ 1. IDENTYFIKACJA WADY               │
│    • Zdjęcie/opis wady              │
│    • Lokalizacja na detalu          │
│    • Częstotliwość występowania     │
│    • Kiedy zaczęła się pojawiać?    │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 2. KLASYFIKACJA WADY                │
│    • Porównaj z katalogiem 17 wad   │
│    • Sprawdź objawy charakterystyczne│
│    • Określ prawdopodobną przyczynę │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 3. FLOW CHART DLA WADY              │
│    • Postępuj według drzewa         │
│    • Zmieniaj JEDEN parametr        │
│    • Obserwuj efekt przez 5-10 cykli│
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 4. WERYFIKACJA ROZWIĄZANIA          │
│    • Wada ustąpiła? → Zapisz zmiany │
│    • Wada pozostaje? → Kolejny krok │
│    • Nowa wada? → Cofnij i analizuj │
└─────────────────────────────────────┘
```

---

## 2. Klasyfikacja wad

### 2.1 Pełna lista 17 typów wad

| # | Wada (EN) | Wada (PL) | Sekcja | Priorytet |
|---|-----------|-----------|--------|-----------|
| 1 | Sink Marks | Zapadnięcia | 2.3 | ⭐⭐⭐ |
| 2 | Burnt Streaks | Smugi przypalenia | 2.4.1 | ⭐⭐⭐ |
| 3 | Moisture Streaks | Smugi wilgoci | 2.4.2 | ⭐⭐⭐ |
| 4 | Colour Streaks | Smugi koloru | 2.4.3 | ⭐⭐ |
| 5 | Air Streaks/Air Hooks | Smugi powietrza | 2.4.4 | ⭐⭐ |
| 6 | Glass Fibre Streaks | Smugi włókna szklanego | 2.4.5 | ⭐⭐ |
| 7 | Gloss/Gloss Differences | Różnice połysku | 2.5 | ⭐⭐ |
| 8 | Weld Lines | Linie łączenia | 2.6 | ⭐⭐⭐ |
| 9 | Jetting | Jetting (smugi strumienia) | 2.7 | ⭐⭐ |
| 10 | Diesel Effect (Burns) | Efekt diesla (przypalenia) | 2.8 | ⭐⭐⭐ |
| 11 | Record Grooves Effect | Efekt płyty gramofonowej | 2.9 | ⭐⭐ |
| 12 | Stress Whitening/Cracks | Bielenie/pęknięcia naprężeniowe | 2.10 | ⭐⭐⭐ |
| 13 | Incompletely Filled Parts | Niedolewy (short shots) | 2.11 | ⭐⭐⭐ |
| 14 | Oversprayed Parts (Flashes) | Wypływki (flash) | 2.12 | ⭐⭐⭐ |
| 15 | Visible Ejector Marks | Widoczne ślady wypychaczy | 2.13 | ⭐⭐ |
| 16 | Deformation During Demoulding | Deformacje przy rozformowaniu | 2.14 | ⭐⭐ |
| 17 | Flaking of Surface Layer | Łuszczenie warstwy powierzchniowej | 2.15 | ⭐⭐ |
| 18 | Cold Slugs/Cold Flow Lines | Zimne zatory/linie | 2.16 | ⭐⭐ |
| 19 | Entrapped Air (Blisters) | Pęcherze powietrza | 2.17 | ⭐⭐ |
| 20 | Dark Spots | Ciemne plamy | 2.18 | ⭐⭐ |
| 21 | Dull Spots Near Sprue | Matowe plamy przy wlewie | 2.19 | ⭐ |

### 2.2 Matryca szybkiej identyfikacji

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     MATRYCA SZYBKIEJ IDENTYFIKACJI                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  WYGLĄD WADY                           PRAWDOPODOBNA PRZYCZYNA              │
│  ─────────────────────────────────────────────────────────────────────────  │
│                                                                             │
│  Wgłębienia przy żebrach/grubych      → SINK MARKS (wilgoć/ciśnienie)      │
│  sekcjach                                                                   │
│                                                                             │
│  Srebrne/brązowe smugi                → WILGOĆ (90%) lub PRZYPALENIE (10%)│
│                                                                             │
│  Linia widoczna gdzie łączą się       → WELD LINE (temp formy/prędkość)    │
│  strumienie stopu                                                          │
│                                                                             │
│  Przypalenia na końcach               → EFEKT DIESLA (odpowietrzenie!)     │
│  przepływu lub przy żebrach                                                 │
│                                                                             │
│  Niepełny detal                       → SHORT SHOT (ciśnienie/temp/vent)   │
│                                                                             │
│  Cienka błonka na linii podziału      → FLASH (siła zwarcia/viscosity)     │
│                                                                             │
│  Wężyk/fałdy na powierzchni           → JETTING (prędkość/gate design)     │
│                                                                             │
│  Koncentryczne pierścienie            → RECORD GROOVES (prędkość wtrysku)  │
│                                                                             │
│  Białe plamy/pęknięcia                → STRESS (demoulding/design)         │
│                                                                             │
│  Matowe/błyszczące strefy             → GLOSS DIFF (temp formy/cooling)    │
│                                                                             │
│  Łuszczenie powierzchni               → FLAKING (kontaminacja/degradacja)  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Katalog wad z drzewami decyzyjnymi

---

### 3.1 SINK MARKS (Zapadnięcia)

#### Przyczyna fizyczna

Zapadnięcia powstają podczas chłodzenia, gdy skurcz termiczny tworzywa nie może zostać skompensowany w pewnych obszarach. Jeśli zewnętrzne ścianki detalu nie są wystarczająco stabilne z powodu niewystarczającego chłodzenia, warstwa zewnętrzna jest wciągana do wewnątrz przez naprężenia chłodzenia.

**Trzy fundamentalne przypadki:**
1. Zbyt wolna krystalizacja/zestalenie
2. Zbyt krótki efektywny czas docisku
3. Niewystarczający transfer ciśnienia docisku (zbyt duże opory przepływu w formie)

#### Objawy charakterystyczne

- Wgłębienia przy akumulacjach materiału
- Widoczne przy grubych sekcjach, żebrach, bossach
- Przeciwna strona do grubej sekcji

#### Drzewo decyzyjne (Flow Chart 1)

```
                        START: SINK MARKS
                              │
                              ▼
                   ┌─────────────────────┐
                   │ Czy poduszka stopu  │
                   │ wynosi 2-5mm?       │
                   └─────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌──────────────────┐
                        │    │ Zwiększ dozowanie │
                        │    │ (poduszka 2-5mm)  │
                        │    └──────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────┐
                   │ Czy zapadnięcia są  │
                   │ przy grubych        │
                   │ sekcjach?           │
                   └─────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           ▼
              ┌─────────────────┐  ┌─────────────────────┐
              │ ZWIĘKSZ ciśnie- │  │ Czy zapadnięcia są  │
              │ nie docisku     │  │ przy cienkich       │
              └─────────────────┘  │ ściankach?          │
                        │          └─────────────────────┘
                        │               │           │
                        │              TAK         NIE
                        │               │           │
                        │               ▼           ▼
                        │      ┌─────────────┐  ┌─────────────────────┐
                        │      │ ZWIĘKSZ     │  │ Czy są problemy     │
                        │      │ czas docisku│  │ z rozformowaniem?   │
                        │      └─────────────┘  └─────────────────────┘
                        │               │           │           │
                        │               │          TAK         NIE
                        │               │           │           │
                        │               │           ▼           ▼
                        │               │   ┌───────────────────────────┐
                        │               │   │ SPRAWDŹ:                  │
                        │               │   │ (1) Odpowietrzenie        │
                        │               │   │ (2) Wymiary wlewu/kanałów │
                        │               │   │ (3) Stan granulatu        │
                        │               │   │ (4) Temp. formy           │
                        │               │   │ (5) Usuń akumulacje mat.  │
                        │               │   │ (6) Stosunek ścianka/żebro│
                        │               │   │ (7) Środek spieniający    │
                        │               │   │ (8) Materiał o niższym    │
                        │               │   │     skurczu               │
                        │               │   └───────────────────────────┘
                        │               │
                        ▼               ▼
                   ┌─────────────────────────────────────┐
                   │ WAŻNE! Po usunięciu zapadnięć      │
                   │ sprawdź czy nie ma pustych przestrzeni│
                   │ (voids) wewnątrz detalu            │
                   └─────────────────────────────────────┘
```

#### Rozwiązania priorytetowe

| Priorytet | Działanie | Efekt |
|-----------|-----------|-------|
| 1 | Zwiększ ciśnienie docisku | +++ |
| 2 | Wydłuż czas docisku | ++ |
| 3 | Obniż temperaturę formy w obszarze wady | ++ |
| 4 | Powiększ przekrój wlewu | ++ |
| 5 | Przeprojektuj - usuń akumulacje materiału | +++ (long term) |
| 6 | Stosunek żebro/ścianka max 2/3 | +++ (long term) |

---

### 3.2 BURNT STREAKS (Smugi przypalenia - brązowe lub srebrne)

#### Przyczyna fizyczna

Smugi przypalenia są powodowane przez **degradację termiczną stopu**. Rezultatem może być skrócenie łańcucha molekularnego (srebrne przebarwienie) lub zmiana makromolekuł (brązowe przebarwienie).

**Możliwe przyczyny degradacji termicznej:**
- Zbyt wysoka temperatura lub zbyt długi czas w cylindrze
- Temperatura stopu zbyt wysoka
- Zbyt wysoka temperatura lub zbyt długi czas suszenia
- Wysoki udział regranulatu
- Ścinanie w jednostce plastyfikującej zbyt wysokie
- Ścinanie w formie zbyt wysokie

#### Objawy charakterystyczne

- Smugi pojawiają się **periodycznie**
- Smugi za wąskimi przekrojami (punkty ścinania) lub ostrymi krawędziami
- Temperatura stopu blisko górnej granicy przetwórstwa
- Obniżenie prędkości wtrysku poprawia wadę
- Obniżenie temperatury stopu poprawia wadę
- Forma wyposażona w gorący kanał lub dysza zamykana

#### Drzewo decyzyjne (Flow Chart 2)

```
                        START: BURNT STREAKS
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy temp. stopu jest    │
                   │ w zakresie przetwórstwa?│
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ OBNIŻ temperaturę │
                        │    │ cylindra          │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy materiał zawiera    │
                   │ regranulat w zakresie   │
                   │ krytycznym?             │
                   └─────────────────────────┘
                        │           │
                       NIE         TAK
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ UŻYJ maszyny      │
                        │    │ o wyższej         │
                        │    │ wydajności        │
                        │    │ plastyfikacji     │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy smugi znikają przy  │
                   │ wtrysku "w powietrze"?  │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ Problem w FORMIE │  │
              │ (1) Obniż prędk. │  │
              │     wtrysku      │  │
              │ (2) Sprawdź hot  │  │
              │     runner       │  │
              │ (3) Unikaj ostr. │  │
              │     krawędzi     │  │
              │ (4) Projekt      │  │
              │     reologiczny  │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌──────────────────────────┐
                        │   │ Problem w PLASTYFIKACJI  │
                        │   │ (1) Sprawdź suszenie**   │
                        │   │ (2) Sprawdź czas         │
                        │   │     przebywania          │
                        │   │ (3) Obniż obroty ślimaka │
                        │   │ (4) Obniż przeciwciśn.   │
                        │   │ (5) Użyj barwnika o      │
                        │   │     wyższej stabilności  │
                        │   │     termicznej           │
                        │   └──────────────────────────┘
                        │
                        ▼
              ┌───────────────────────────────┐
              │ ** UWAGA: Degradacja termiczna│
              │ możliwa przez zbyt długie lub │
              │ zbyt gorące suszenie          │
              └───────────────────────────────┘
```

#### Test diagnostyczny: "Wtrysk w powietrze"

1. Wycofaj jednostkę wtryskową
2. Wtryśnij materiał "w powietrze"
3. Zmierz temperaturę stopu igłowym termometrem
4. Jeśli smugi są widoczne w strużce → problem w plastyfikacji
5. Jeśli strużka czysta → problem w formie

---

### 3.3 MOISTURE STREAKS (Smugi wilgoci)

#### Przyczyna fizyczna

Podczas magazynowania lub przetwórstwa, **wilgoć jest absorbowana przez granulat**, tworząc parę wodną w stopie. Ze względu na profil prędkości na froncie przepływu, pęcherzyki gazu są wypychane na powierzchnię stopu, deformowane przez poruszający się front i zamrażane na ścianie formy.

**Możliwe przyczyny smugów wilgoci:**

**(1) Wilgoć na powierzchni formy:**
- Nieszczelny system regulacji temperatury
- Kondensacja na ściankach formy

**(2) Wilgoć w/na granulacie:**
- Niewystarczające suszenie
- Niewłaściwe przechowywanie materiału

#### Objawy charakterystyczne

- Materiał ma tendencję do absorpcji wilgoci (PA, ABS, CA, PBT, PC, PMMA, SAN)
- Przy powolnym wtrysku "w powietrze" widoczne pęcherzyki i/lub para
- Zestalony front przepływu częściowego wypełnienia pokazuje struktury kraterowe

#### Materiały wymagające suszenia

| Materiał | Temp. suszenia | Czas min. | Max wilgotność |
|----------|---------------|-----------|----------------|
| PA6 | 80°C | 4h | 0.10% |
| PA66 | 80°C | 4h | 0.10% |
| PA66-GF | 80°C | 4h | 0.15% |
| PC | 120°C | 4h | 0.02% |
| PBT | 120°C | 4h | 0.04% |
| PMMA | 80°C | 4h | 0.05% |
| ABS | 80°C | 3h | 0.10% |
| PET | 140°C | 4h | 0.02% |

#### Drzewo decyzyjne (Flow Chart 3)

```
                        START: MOISTURE STREAKS
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy forma jest          │
                   │ odpowiednio sucha?      │
                   │ (brak kondensacji)      │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ Zastosuj izolację*│
                        │    │ lub usuń nieszcz. │
                        │    │ układu chłodzenia │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy materiał został     │
                   │ odpowiednio wysuszony?**│
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ WYSUSZ materiał   │
                        │    │ wg zaleceń        │
                        │    │ producenta        │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy materiał jest       │
                   │ prawidłowo              │
                   │ przechowywany?          │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ Podawaj bezpośred.│
                        │    │ z suszarni***     │
                        │    │ w zamkniętym      │
                        │    │ systemie          │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
              ┌──────────────────────────────────┐
              │ Zmień opakowanie materiału       │
              │ (worki aluminizowane z osuszaczem)│
              └──────────────────────────────────┘

* Izolacja odpowiednia jeśli:
  - Krótsze czasy chłodzenia przez niższą temp. medium
  - Optymalna temp. medium nie może być utrzymana przez kondensację

** Zwróć uwagę na instrukcje suszenia od producenta surowca

*** Jeśli to możliwe, podawaj bezpośrednio z suszarni
```

---

### 3.4 WELD LINES (Linie łączenia)

#### Przyczyna fizyczna

Linie łączenia powstają, gdy **dwa lub więcej strumieni stopu się spotykają**. Zaokrąglone fronty przepływu są spłaszczane i łączone przy kontakcie. Proces ten wymaga rozciągania już wysoko lepkich frontów przepływu.

Jeśli **temperatura i ciśnienie nie są wystarczająco wysokie**, narożniki frontów nie rozwiną się w pełni, tworząc karb. Ponadto fronty nie łączą się jednorodnie, potencjalnie tworząc optyczne i mechaniczne słabe punkty.

#### Czynniki wpływające

- Karby szczególnie widoczne na ciemnych lub transparentnych częściach z gładkimi, wysoko wypolerowanymi powierzchniami
- Zmiany koloru widoczne na częściach z metalicznymi pigmentami
- **Znaczące poprawy tylko przez wysokie temperatury ścianki formy**
- Zwiększenie temp. formy wydłuża czas cyklu o ~2%/°C

#### Drzewo decyzyjne (Flow Chart 9)

```
                        START: WELD LINE
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy temperatura formy   │
                   │ jest MAKSYMALNA dla     │
                   │ danego materiału?*      │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ ZWIĘKSZ temp.     │
                        │    │ formy (znaczący   │
                        │    │ wpływ!)           │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy jest możliwość      │
                   │ zmiany pozycji wlewu?   │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ PRZENIEŚ wlew    │  │
              │ aby linia była   │  │
              │ w mniej          │  │
              │ widocznym miejscu│  │
              └──────────────────┘  │
                        │          │
                        ▼          ▼
                   ┌─────────────────────────┐
                   │ Czy można zwiększyć     │
                   │ przekrój wlewu?         │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ POWIĘKSZ wlew    │  │
              │ (lepsza kompens.)│  │
              └──────────────────┘  │
                        │          │
                        ▼          ▼
              ┌──────────────────────────────────┐
              │ Działania o MAŁYM wpływie:       │
              │ (1) Popraw odpowietrzenie        │
              │ (2) Zwiększ prędkość wtrysku     │
              │ (3) Zwiększ ciśnienie wtrysku    │
              │ (4) Zwiększ temp. stopu          │
              └──────────────────────────────────┘

* Wysokie temp. formy mogą znacznie zredukować wadę,
  ale wymagają DŁUŻSZEGO czasu cyklu (~2% na °C).
  Punkty (2)-(4) mają tylko niewielki wpływ.
```

---

### 3.5 DIESEL EFFECT / BURNS (Efekt diesla / Przypalenia)

#### Przyczyna fizyczna

Efekt diesla to **czysty problem odpowietrzania**. Może występować przy ślepych otworach, zaokrągleniach, końcach ścieżek przepływu i punktach gdzie kilka frontów przepływu się łączy.

Dzieje się zawsze, gdy **powietrze nie może uciec** lub nie wystarczająco szybko przez szczeliny, kanały odpowietrzające lub pasowania wypychaczy.

Pod koniec wtrysku powietrze jest **sprężane i silnie podgrzewane**. Rezultatem są bardzo wysokie temperatury powodujące przypalenia na tworzywie. Z powodu spalania tworzywa mogą powstać agresywne produkty rozkładu, które często atakują powierzchnię formy.

#### Objawy charakterystyczne

- Przypalenia na końcach przepływu
- Przypalenia przy ślepych kieszeniach
- Przypalenia gdzie łączą się fronty przepływu
- Uszkodzenia powierzchni formy (korozja)

#### Drzewo decyzyjne (Flow Chart 11)

```
                        START: DIESEL EFFECT (BURNS)
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy wada występuje      │
                   │ w sposób ciągły w       │
                   │ produkcji seryjnej?     │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ SPRAWDŹ odpowietrz.│
                        │    │ i wyczyść kanały  │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy obniżenie siły      │
                   │ zwarcia* pomaga?        │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ UTRZYMAJ niższą  │  │
              │ siłę zwarcia     │  │
              │ (SF min 1.2)     │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌──────────────────────────┐
                        │   │ KONIECZNE działania:     │
                        │   │ (1) Obniż prędkość       │
                        │   │     wtrysku              │
                        │   │ (2) Dodaj/pogłęb kanały  │
                        │   │     odpowietrzające      │
                        │   │ (3) Użyj odpowietrzających│
                        │   │     wkładek (spiek/pory) │
                        │   │ (4) Przenieś wlew        │
                        │   │ (5) Przesuń linię        │
                        │   │     podziału             │
                        │   └──────────────────────────┘

* Siła zwarcia maszyny powinna być obniżona tylko
  do współczynnika bezpieczeństwa 1.2 dla wypływek
```

#### Głębokość kanałów odpowietrzających

| Materiał | Głębokość [mm] | Szerokość [mm] |
|----------|---------------|----------------|
| PE, PP | 0.02-0.03 | 5-10 |
| PS, ABS | 0.02-0.03 | 5-10 |
| PA | 0.01-0.02 | 5-10 |
| PC | 0.02-0.03 | 5-10 |
| POM | 0.01-0.02 | 5-10 |
| TPE | 0.01-0.02 | 5-10 |

---

### 3.6 INCOMPLETELY FILLED PARTS / SHORT SHOTS (Niedolewy)

#### Przyczyna fizyczna

Detale z niekompletnie rozwiniętymi profilami zewnętrznymi. Często pojawia się daleko od wlewu przy długich drogach przepływu lub na cienkich ściankach (np. żebra).

**Przyczyny fizyczne niedolewów:**
1. Zbyt mała objętość wtryskiwanego tworzywa (np. za mały shot)
2. Przepływ stopu utrudniony przez problemy z odpowietrzaniem
3. Ciśnienie wtrysku niewystarczające
4. Przedwczesne zamrożenie przekroju kanału (np. niska prędkość wtrysku lub niewłaściwa regulacja temp. formy)

#### WAŻNE

Niedolew z powodu problemów z odpowietrzaniem **niekoniecznie powoduje efekt diesla** (patrz 3.5). Dlatego przyczyna wady jest często trudna do określenia.

#### Drzewo decyzyjne (Flow Chart 14)

```
                        START: SHORT SHOT
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy objętość            │
                   │ dozowania jest          │
                   │ wystarczająca?          │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ ZWIĘKSZ dozowanie │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy ciśnienie wtrysku   │
                   │ jest wystarczające?     │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ ZWIĘKSZ ciśnienie │
                        │    │ wtrysku           │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy zmiana prędkości    │
                   │ wtrysku pomaga?         │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ DOSTOSUJ profil  │  │
              │ prędkości        │  │
              │ (wolno-szybko)   │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌──────────────────────────┐
                        │   │ SPRAWDŹ i ZMIEŃ:         │
                        │   │ (1) Odpowietrzenie formy │
                        │   │ (2) Przekrój wlewu       │
                        │   │ (3) Temp. stopu ↑        │
                        │   │ (4) Temp. formy ↑        │
                        │   │ (5) Punkt przełączenia   │
                        │   │     (zwiększ czas)       │
                        │   │ (6) Tworzywo o wyższym   │
                        │   │     MFI                  │
                        │   └──────────────────────────┘
```

---

### 3.7 OVERSPRAYED PARTS / FLASH (Wypływki)

#### Przyczyna fizyczna

Wypływki często tworzą się przy szczelinach, powierzchniach uszczelniających, kanałach odpowietrzających lub przy wypychaczach. Wyglądają jak mniej lub bardziej rozwinięta błonka plastiku.

**Cztery główne grupy przyczyn:**

1. **Dopuszczalne szczeliny przekroczone** (niedostateczna szczelność formy, tolerancje produkcyjne zbyt duże, uszkodzone powierzchnie uszczelniające)

2. **Siła zwarcia maszyny niewystarczająca** (siła otwarcia formy większa niż siła zwarcia, siła zwarcia deformuje płyty i formę)

3. **Ciśnienia wewnętrzne formy zbyt wysokie** (ciśnienie kształtowania przy szczelinie tak wysokie, że stop jest wciskany nawet w bardzo małe szczeliny)

4. **Lepkość tworzywa zbyt niska** (wysokie ciśnienia wewnętrzne i niskie opory przepływu sprzyjają tworzeniu wypływek)

#### UWAGA

Tworzenie się wypływek może następować bardzo szybko (kilka cykli) i uszkadzać powierzchnie uszczelniające (linia podziału).

#### Drzewo decyzyjne (Flow Chart 15)

```
                        START: FLASH (WYPŁYWKI)
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy siła zwarcia        │
                   │ jest wystarczająca?     │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ ZWIĘKSZ siłę      │
                        │    │ zwarcia           │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy forma wymaga        │
                   │ naprawy powierzchni     │
                   │ uszczelniających?       │
                   └─────────────────────────┘
                        │           │
                       NIE         TAK
                        │           │
                        │           ▼
                        │    ┌───────────────────┐
                        │    │ NAPRAW formę      │
                        │    │ (wyszlifuj pow.   │
                        │    │ uszczelniające)   │
                        │    └───────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy zmiana prędkości    │
                   │ wtrysku pomaga?         │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ UŻYJ profilu:    │  │
              │ wolno-szybko lub │  │
              │ wolno-szybko-    │  │
              │ wolno            │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌──────────────────────────┐
                        │   │ DOSTOSUJ parametry:      │
                        │   │ (1) Obniż ciśnienie docisku│
                        │   │ (2) Obniż temp. stopu    │
                        │   │ (3) Wcześniejsze         │
                        │   │     przełączenie na docisk│
                        │   │ (4) Tworzywo o niższym   │
                        │   │     MFI                  │
                        │   └──────────────────────────┘
```

---

## 4. Quick Reference - Szybka diagnostyka

### 4.1 Tabela szybkiej diagnozy

| WADA | NAJCZĘSTSZA PRZYCZYNA | PIERWSZE DZIAŁANIE |
|------|----------------------|-------------------|
| **Sink marks** | Niedostateczny docisk | ↑ Ciśnienie docisku |
| **Srebrne smugi (PA, PC, ABS)** | WILGOĆ 90% | Sprawdź suszenie! |
| **Brązowe smugi** | Degradacja termiczna | ↓ Temp. stopu, ↓ czas cyklu |
| **Weld lines** | Niska temp. formy | ↑ Temp. formy (duży efekt) |
| **Przypalenia końców** | Brak odpowietrzenia | Dodaj/pogłęb venty |
| **Short shot** | Niedostateczne ciśnienie | ↑ Ciśnienie wtrysku |
| **Flash** | Za duże ciśnienie | ↓ Ciśnienie, ↑ siła zwarcia |
| **Jetting** | Za szybki wtrysk przez mały wlew | ↓ Prędkość, powiększ wlew |
| **Record grooves** | Zimny front | ↑ Prędkość wtrysku |
| **Stress whitening** | Rozformowanie pod ciśnieniem | ↑ Czas chłodzenia |

### 4.2 Materiały higroskopijne - ZAWSZE SPRAWDŹ SUSZENIE

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ ⚠️ MATERIAŁY HIGROSKOPIJNE - SMUGI SREBRNE = SPRAWDŹ SUSZENIE NAJPIERW!   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  PA6, PA66, PA66-GF     →  80°C / 4h / max 0.10-0.15%                      │
│  PC, PC-ABS             →  120°C / 4h / max 0.02%                          │
│  PBT, PET               →  120-140°C / 4h / max 0.02-0.04%                 │
│  PMMA                   →  80°C / 4h / max 0.05%                           │
│  ABS, SAN               →  80°C / 3h / max 0.10%                           │
│  POM                    →  80°C / 2h / max 0.10% (zalecane, nie wymagane)  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Parametry maszyny i formy

### 5.1 Ciśnienie wewnętrzne formy

Ciśnienie wewnętrzne formy jest **decydującym czynnikiem** dla wszystkich cech jakościowych związanych z wymiarami i wagą. Stałe utrzymanie krzywej ciśnienia w każdym cyklu gwarantuje jednorodność jakości detali.

**Parametry wpływające na ciśnienie wewnętrzne:**

*Faza wtrysku:*
- Prędkość wtrysku
- Opór przepływu (zależny od typu tworzywa)
- Temperatura stopu
- Temperatura ścianki formy

*Faza docisku:*
- Temperatura stopu
- Temperatura formy
- Poziom ciśnienia docisku
- Czas docisku

### 5.2 Czas wtrysku i docisku

- Czas wtrysku (wtrysk + docisk) musi być dobrany tak, aby wystarczył do zestalenia (zasklepienia) wlewu
- **Za krótki czas**: materiał może wypływać z gniazda → zapadnięcia, większe odchyłki tolerancji
- **Za długi czas**: nieekonomiczny, zwiększa naprężenia wewnętrzne przy wlewie

**Metoda określenia prawidłowego czasu:**
1. Mierz wagę detali
2. Przy czasach ≥ czasu zasklepienia → waga praktycznie stała
3. Przy czasach < czasu zasklepienia → waga maleje
4. Pojawienie się zapadnięć = pewny znak za krótkiego czasu

### 5.3 Prędkość napełniania

**Zasada ogólna:**
- Prędkość wtrysku powinna być **tak wysoka jak to możliwe**
- Forma napełniana szybko tworzywem o jednolitej temperaturze
- Małe różnice temperatury i ciśnienia w formie
- Uzyskujemy detale o niskich naprężeniach

**Ograniczenia wysokiej prędkości:**
1. **Jetting** (wolna-szybka-wolna dla uniknięcia)
2. **Efekt diesla** przy niewystarczającym odpowietrzeniu
3. **Degradacja przez ścinanie** (szczególnie PTFE, PMMA, PC)

### 5.4 Temperatura formy

Temperatura formy jest **jednym z najważniejszych parametrów procesu**.

**Wpływ temperatury formy:**
- Skurcz i wymiarowanie
- Wykończenie powierzchni
- Orientacja w detalu
- Czas cyklu

**Wysokie temperatury formy:**
✅ Lepsza jakość powierzchni
✅ Mniejsze orientacje
✅ Wymagane dla materiałów częściowo krystalicznych
❌ Dłuższe czasy chłodzenia
❌ Dłuższe czasy cyklu

**Różnice temperatury w formie:**
- Różnica inlet/outlet medium max **5°C**
- Większe różnice → wypaczenia
- Niejednorodne chłodzenie → różny skurcz

---

## 6. Case Studies

### Case Study 1: Bąbel powietrza w obudowie licznika

**Problem:** Bąbel powietrza w pobliżu wlewu na obudowie z prowadnicami jaskółczego ogona.

**Próby rozwiązania:**
1. Redukcja prędkości wtrysku → dziura pojawiła się w nowym miejscu
2. Podniesienie temp. stopu → początkowo sukces, ale później wypaczenia

**Rozwiązanie:** Obniżenie siły zwarcia (która była ustawiona zbyt wysoko) do poziomu zapewniającego lepsze odpowietrzenie przez płaszczyznę podziału.

**Wniosek:** Siła zwarcia nie za wysoka, nie za niska → optymalna dla odpowietrzenia.

### Case Study 2: Szkiełko zegarka - linie łączenia

**Problem:** Punkty zbieżności (widoczne linie łączenia) naprzeciwko kanału na szkiełku zegarka.

**Diagnoza:** Sekwencja napełniania pokazała nierównomierny front przepływu. Pomiary wykazały wahania grubości ścianki 0.1-0.15mm.

**Rozwiązanie:** Dodatkowa obróbka rdzenia w celu wyrównania grubości ścianki → równomierny front przepływu, brak widocznych linii łączenia.

### Case Study 3: Płytki wtykowe z pinami

**Problem:** Pustki wewnątrz detalu mimo wszystkich technik wtrysku.

**Diagnoza:** Elementy były bezpośrednio połączone z rozdzielaczem → wlew zbyt szybko zamarzał, ciśnienie docisku nie działało wystarczająco długo.

**Rozwiązanie:** Wlew powinien zawsze wychodzić ze środka kanału/systemu kanałów, aby przepływ plastyczny mógł się prawidłowo uformować od wlewu na zewnątrz. Bezpośrednie połączenia z kanałem są bardzo niekorzystne.

---

*Dokument wygenerowany na podstawie: Troubleshooting Injection Moulding - An Arburg Guide, Rapra Technology*
