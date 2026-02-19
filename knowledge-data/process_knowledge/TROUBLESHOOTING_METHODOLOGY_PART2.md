# Metodyka Troubleshootingu - Część 2: Pozostałe wady

---

## 3.8 AIR STREAKS / AIR HOOKS (Smugi powietrza / Haki powietrzne)

### Przyczyna fizyczna

Powietrze, które nie może uciec na czas podczas napełniania formy, jest wciągane na powierzchnię i rozciągane w kierunku przepływu. Szczególnie przy napisach, żebrach, kopułkach i zagłębieniach, powietrze może być przewalane i zamykane przez stop.

Jeśli powietrze jest zasysane do przestrzeni przed ślimakiem podczas dekompresji, smugi powietrza pojawią się blisko wlewu.

### Objawy charakterystyczne

- Wysoka wilgotność środowiska (szczególnie z zimnymi formami i zimnym granulatem)
- Wada zmniejsza się przy mniejszej dekompresji
- Wada zmniejsza się przy niższej prędkości wtrysku
- Pęcherzyki widoczne w wtryśniętym materiale
- Zestalony front przepływu częściowego pokazuje struktury kraterowe

### Drzewo decyzyjne (Flow Chart 5)

```
                        START: AIR STREAKS
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy dekompresja jest    │
                   │ zbyt wysoka?            │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ ZMNIEJSZ lub     │  │
              │ ZLIKWIDUJ        │  │
              │ dekompresję      │  │
              └──────────────────┘  │
                        │          │
                        ▼          ▼
                   ┌─────────────────────────┐
                   │ Czy smugi występują     │
                   │ przy wlewie?            │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ Problem z        │  │
              │ dekompresją -    │  │
              │ ZREDUKUJ lub     │  │
              │ ZWOLNIJ          │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌──────────────────────────┐
                        │   │ Problem z odpowietrzeniem │
                        │   │ formy:                   │
                        │   │ (1) Popraw odpowietrzenie│
                        │   │     przy żebrach/bossach │
                        │   │ (2) Obniż prędkość       │
                        │   │     wtrysku              │
                        │   │ (3) Zmień pozycję wlewu  │
                        │   │ (4) Zaokrąglij krawędzie │
                        │   └──────────────────────────┘
```

---

## 3.9 GLASS FIBRE STREAKS (Smugi włókna szklanego)

### Przyczyna fizyczna

Ze względu na swoją długość, **włókna szklane orientują się w kierunku przepływu** podczas wtrysku. Jeśli stop nagle zamarza przy kontakcie ze ścianką formy, włókna szklane mogą nie być jeszcze wystarczająco otoczone stopem.

Dodatkowo, powierzchnia może stać się szorstka z powodu dużych różnic w skurczu (włókno szklane : tworzywo = 1:200). Włókna szklane utrudniają skurcz chłodzonego tworzywa, szczególnie w kierunku podłużnym włókna, tworząc nierówną powierzchnię.

### Drzewo decyzyjne (Flow Chart 6)

```
                        START: GLASS FIBRE STREAKS
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy zwiększenie temp.   │
                   │ formy pomaga?*          │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ ZWIĘKSZ temp.    │  │
              │ formy do max     │  │
              │ (znaczne wydłuż. │  │
              │ cyklu!)          │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy możliwa zmiana      │
                        │   │ pozycji wlewu?          │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           │
                        │   ┌──────────────────┐
                        │   │ PRZENIEŚ wlew    │
                        │   │ w niewidoczne    │
                        │   │ miejsce          │
                        │   └──────────────────┘
                        │        │           │
                        ▼        ▼           ▼
              ┌─────────────────────────────────────┐
              │ ROZWAŻ zmianę materiału na typ     │
              │ o krótszych włóknach lub wypełniacz│
              │ sferyczny (kulki szklane)          │
              └─────────────────────────────────────┘

* Znaczna poprawa możliwa, ale wyraźny negatywny 
  wpływ na czas cyklu
```

---

## 3.10 GLOSS / GLOSS DIFFERENCES (Połysk / Różnice połysku)

### Przyczyna fizyczna

Połysk detalu to wygląd powierzchni pod wpływem światła. Gdy promień światła uderza w powierzchnię, jego kierunek się zmienia (załamanie światła). Część światła odbija się od powierzchni, inna część odbija się wewnątrz detalu lub przechodzi przez niego z różną intensywnością.

**Wrażenie połysku jest optymalne, im mniejsza jest chropowatość powierzchni.**

Różnice połysku są powodowane przez:
- Różne zachowanie projekcji tworzywa na ściankę formy
- Różne warunki chłodzenia
- Różnice skurczu
- Rozciąganie już schłodzonych obszarów (np. przez wypaczenie)

### Drzewa decyzyjne (Flow Charts 7 & 8)

```
                    START: GLOSS DIFFERENCES (Part 1)
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy różnice połysku     │
                   │ występują na CAŁYM      │
                   │ detalu?                 │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    [Przejdź do Part 2]
                        │
                        ▼
                   ┌─────────────────────────┐
                   │ Czy powierzchnia jest   │
                   │ teksturowana?           │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ Dla tekstury:    │  │
              │ ↑ temp. formy    │  │
              │ ↑ temp. stopu    │  │
              │ ↑ prędkość wtrysku│  │
              │ ↑ obroty ślimaka │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy powierzchnia       │
                        │   │ jest polerowana?       │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           │
                        │   ┌──────────────────┐
                        │   │ ↑ ciśnienie wtrysku│
                        │   │ ↑ prędkość wtrysku │
                        │   │ ↑ temp. formy     │
                        │   └──────────────────┘
                        │        │           │
                        ▼        ▼           ▼
              ┌─────────────────────────────────────┐
              │ SPRAWDŹ jakość polerowania formy   │
              └─────────────────────────────────────┘
```

```
                    START: GLOSS DIFFERENCES (Part 2)
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy różnice są przy     │
                   │ WLEWIE?                 │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ Powiększ wlew    │  │
              │ Zaokrąglij       │  │
              │ krawędzie wlewu  │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy różnice przy       │
                        │   │ liniach łączenia?      │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           ▼
                        │   ┌──────────────────┐   ┌─────────────────┐
                        │   │ ↑ temp. formy    │   │ Czy przy zmianach│
                        │   │ Przenieś wlew    │   │ grubości ścianki?│
                        │   └──────────────────┘   └─────────────────┘
                        │        │                   │           │
                        │        │                  TAK         NIE
                        │        │                   │           │
                        │        │                   ▼           ▼
                        │        │           ┌──────────────────────────┐
                        │        │           │ Wyrównaj grubości ścianek│
                        │        │           │ Dostosuj chłodzenie formy│
                        │        │           └──────────────────────────┘
                        │        │
                        ▼        ▼
              ┌─────────────────────────────────────────┐
              │ Dodatkowe działania:                    │
              │ • Sprawdź jednorodność temp. formy      │
              │ • Dostosuj regulację temp. (inlet/outlet)│
              └─────────────────────────────────────────┘
```

---

## 3.11 JETTING (Smugi strumienia)

### Przyczyna fizyczna

Jetting jest powodowany przez **nierozwinięty frontalny przepływ stopu** w gnieździe. Strumień stopu rozwija się, który, zaczynając od wlewu, wchodzi do gniazda z niekontrolowanymi ruchami.

Podczas tej fazy strumień stopu schładza się do takiego stopnia, że nie może być jednorodnie połączony z resztą tworzywa. Często zdarza się to przy **nieciągle zwiększających się przekrojach** detalu w połączeniu z wysokimi prędkościami wtrysku.

Jetting często powoduje różnice koloru i połysku. W niektórych przypadkach są podobieństwa do efektu płyty gramofonowej.

### Drzewo decyzyjne (Flow Chart 10)

```
                        START: JETTING
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy obniżenie prędkości │
                   │ wtrysku (profil wolno-  │
                   │ szybko) pomaga?         │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ UŻYJ profilu     │  │
              │ prędkości:       │  │
              │ WOLNO na początku│  │
              │ (przez wlew)     │  │
              │ SZYBKO potem     │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy możliwa zmiana      │
                        │   │ konstrukcji wlewu?      │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           │
                        │   ┌──────────────────────────┐
                        │   │ ZMIEŃ typ wlewu:         │
                        │   │ • Wlew ukośny (na ściankę)│
                        │   │ • Wlew wachlarzowy       │
                        │   │ • Wlew filmowy           │
                        │   │ Lub powiększ przekrój    │
                        │   │ wlewu                    │
                        │   └──────────────────────────┘
                        │        │           │
                        │        │           ▼
                        │        │    ┌───────────────────────┐
                        │        │    │ DOSTOSUJ położenie    │
                        │        │    │ formy (nie napełniać  │
                        │        │    │ od góry do dołu)      │
                        │        │    └───────────────────────┘
                        │        │
                        ▼        ▼
              ┌─────────────────────────────────────────┐
              │ Dodatkowo:                             │
              │ • Zwiększ temp. stopu                   │
              │ • Zwiększ temp. formy                   │
              │ • Zastosuj "pin point" lub przeszkodę  │
              │   przy wlewie                          │
              └─────────────────────────────────────────┘
```

---

## 3.12 RECORD GROOVES EFFECT (Efekt płyty gramofonowej)

### Przyczyna fizyczna

Bardzo drobne rowki pokazują się na detalu, bardzo podobne do rowków na płycie gramofonowej. Koncentryczne pierścienie pojawiają się przy wlewach punktowych, natomiast równoległe znaczenia występują na końcu ścieżki przepływu i/lub za wlewem.

**Przyczyny:**
- Wysoka prędkość chłodzenia
- Temperatura stopu zbyt niska
- Prędkość wtrysku zbyt niska
- Temperatura ścianki formy zbyt niska

Podczas wtrysku do zimnej formy, **zestalona warstwa obwodowa** tworzy się za frontem przepływu z powodu wysokiej szybkości chłodzenia. Chłodzenie warstwy obwodowej powoduje również chłodzenie obszarów frontu przepływu blisko ścianki formy.

Jeśli to chłodzenie jest bardzo wysokie (szczególnie przy niskich prędkościach wtrysku), te bardzo lepkie lub zamrożone obszary frontu przepływu mogą utrudniać bezpośredni przepływ czołowy stopu do ścianki.

### Drzewo decyzyjne (Flow Chart 12)

```
                        START: RECORD GROOVES
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy zwiększenie         │
                   │ prędkości wtrysku       │
                   │ pomaga?                 │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ ZWIĘKSZ prędkość │  │
              │ wtrysku          │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy max temp. stopu     │
                        │   │ została osiągnięta?     │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        │           ▼
                        │        │    ┌───────────────────────┐
                        │        │    │ ZWIĘKSZ temp. stopu   │
                        │        │    └───────────────────────┘
                        │        │           │
                        │        ▼           ▼
                        │   ┌─────────────────────────────────┐
                        │   │ ZWIĘKSZ temp. formy             │
                        │   │ Powiększ przekrój wlewu         │
                        │   │ Użyj materiału o wyższym MFI    │
                        │   └─────────────────────────────────┘
```

---

## 3.13 STRESS WHITENING / STRESS CRACKS (Bielenie / Pęknięcia naprężeniowe)

### Przyczyna fizyczna

Bielenie lub pęknięcia naprężeniowe występują przy przekroczeniu **maksymalnej deformacji** (np. przez naprężenia zewnętrzne lub wypaczenie).

Maksymalna deformacja zależy od:
- Typu użytego materiału
- Struktury molekularnej
- Przetwórstwa
- Otaczającego klimatu detalu

Wytrzymałość na naprężenia zewnętrzne i wewnętrzne może być drastycznie zmniejszona przez **procesy fizyczne zależne od czasu i temperatury**. Siły wiążące molekuły są redukowane przez procesy zwilżania, dyfuzji i pęcznienia. Może to szczególnie sprzyjać pęknięciom naprężeniowym.

**Główne przyczyny naprężeń wewnętrznych:**
1. Naprężenia chłodzenia
2. Naprężenia przepływowe
3. **Naprężenia rozprężania** - powstają przy rozformowaniu pod ciśnieniem resztkowym

### Drzewo decyzyjne (Flow Chart 13)

```
                        START: STRESS WHITENING/CRACKS
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy rozformowanie       │
                   │ następuje bez           │
                   │ ciśnienia resztkowego?  │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────────┐
                        │    │ ZWIĘKSZ czas chłodzenia│
                        │    │ (rozformowanie bez    │
                        │    │ ciśnienia!)           │
                        │    └───────────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy wada występuje      │
                   │ na zawiasach            │
                   │ integralnych?           │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ Zginanie w CIEPŁYM│  │
              │ stanie!          │  │
              │ (tuż po rozform.)│  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy materiał jest      │
                        │   │ termoplastem częściowo │
                        │   │ krystalicznym?         │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           ▼
                        │   ┌──────────────────┐   ┌─────────────────┐
                        │   │ ↑ temp. formy    │   │ ↑ temp. formy   │
                        │   │ ↑ czas chłodzenia│   │ ↑ czas chłodzenia│
                        │   │ ↓ prędkość wtrysku│   │ ↓ naprężenia    │
                        │   └──────────────────┘   │   wewnętrzne**   │
                        │        │                 └─────────────────┘
                        │        │
                        ▼        ▼
              ┌─────────────────────────────────────────┐
              │ ZMIEŃ konstrukcję detalu:***            │
              │ • Zaokrąglij krawędzie                  │
              │ • Unikaj zmian grubości ścianek         │
              │ • Użyj materiału o wysokiej masie mol.  │
              │   lub wąskim rozkładzie mas mol.        │
              │ • Unikaj agresywnych substancji         │
              │   (ługi, smary)                         │
              └─────────────────────────────────────────┘

* Deformacja (np. zawiasy) powinna następować w ciepłym stanie
** Tylko dla rozformowania bez ciśnienia resztkowego
*** Np. zaokrąglenie krawędzi, unikanie zmian grubości ścianek, itp.
```

---

## 3.14 VISIBLE EJECTOR MARKS (Widoczne ślady wypychaczy)

### Przyczyna fizyczna

Ślady wypychaczy to wgłębienia lub wypukłości po stronie wypychaczy powierzchni detalu. Te zmiany grubości ścianki mogą powodować różnice połysku i wgłębienia na widocznej powierzchni.

**Cztery główne grupy przyczyn:**
1. **Przyczyny procesowe** - przedwczesne rozformowanie lub wysokie siły rozformowania
2. **Przyczyny geometryczne** - złe pasowanie lub nieprawidłowa długość wypychacza
3. **Przyczyny mechaniczne/wytrzymałościowe** - błędne wymiarowanie formy lub systemu wypychania
4. **Przyczyny termiczne** - wysokie różnice temperatury między wypychaczem a ścianką formy

### Drzewo decyzyjne (Flow Chart 16)

```
                        START: EJECTOR MARKS
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy są różnice temp.    │
                   │ między wypychaczami     │
                   │ a formą?                │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ WYRÓWNAJ temp.   │  │
              │ wypychaczy       │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy luz główek          │
                        │   │ wypychaczy jest OK?     │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        │           ▼
                        │        │    ┌───────────────────────┐
                        │        │    │ POPRAW pasowanie      │
                        │        │    │ główek wypychaczy     │
                        │        │    └───────────────────────┘
                        │        │           │
                        │        ▼           ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy powierzchnia       │
                        │   │ wypychaczy jest w      │
                        │   │ jednej płaszczyźnie    │
                        │   │ z formą?               │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        │           ▼
                        │        │    ┌───────────────────────┐
                        │        │    │ WYRÓWNAJ powierzchnie │
                        │        │    │ wypychaczy            │
                        │        │    └───────────────────────┘
                        │        │           │
                        │        ▼           ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy siła rozformowania │
                        │   │ jest OK?               │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        │           ▼
                        │        │    ┌───────────────────────┐
                        │        │    │ ZREDUKUJ siłę:        │
                        │        │    │ (1) Zmień ciśn. doc.  │
                        │        │    │ (2) Zmień czas chłodz.│
                        │        │    │ (3) Popraw odpow. rdzenia│
                        │        │    │ (4) Sprawdź kąty i    │
                        │        │    │     podcięcia         │
                        │        │    └───────────────────────┘
                        │        │           │
                        │        ▼           ▼
              ┌─────────────────────────────────────────┐
              │ Dodatkowe działania:                    │
              │ • Zwiększ powierzchnię wypychaczy       │
              │ • Użyj więcej wypychaczy                │
              │ • Zastosuj wypychacze tulejowe          │
              └─────────────────────────────────────────┘
```

---

## 3.15 DEFORMATION DURING DEMOULDING (Deformacje przy rozformowaniu)

### Przyczyna fizyczna

W zależności od stopnia uszkodzenia, klasyfikacja obejmuje: ślady zdzierania, pęknięcia, złamania, obszary rozciągnięte i głęboko wciśnięte wypychacze.

Krytyczne są detale z podcięciami, które są rozformowywane bez ruchomych części (np. suwaków).

**Przyczyny deformacji:**
1. Siły niezbędne do rozformowania nie mogą być przyłożone bez uszkodzenia detalu
2. Ruch rozformowania jest zakłócony

Wielkość siły rozformowania jest kluczowym kryterium i powinna być utrzymywana na niskim poziomie. Skurcz detalu ma bezpośredni wpływ na siły rozformowania.

### Drzewo decyzyjne (Flow Chart 17)

```
                        START: DEFORMATION DURING DEMOULDING
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy są zacinające się   │
                   │ wypychacze?             │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ NAPRAW/WYMIEŃ    │  │
              │ wypychacze       │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy są widoczne        │
                        │   │ ślady zarysowań?       │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           │
                        │   ┌──────────────────┐
                        │   │ WYPOLERUJ formę  │
                        │   │ w kierunku       │
                        │   │ rozformowania    │
                        │   └──────────────────┘
                        │        │           │
                        │        │           ▼
                        │        │    ┌─────────────────────────┐
                        │        │    │ Czy detal kurczy się    │
                        │        │    │ NA rdzeń?               │
                        │        │    │ (tuleje, pudełka)       │
                        │        │    └─────────────────────────┘
                        │        │         │           │
                        │        │        TAK         NIE
                        │        │         │           │
                        │        │         ▼           ▼
                        │        │   ┌──────────────┐   ┌─────────────────┐
                        │        │   │ ↑ ciśn. doc. │   │ ↓ ciśn. doc.   │
                        │        │   │ ↓ czas chłodz│   │ ↑ czas chłodz. │
                        │        │   └──────────────┘   └─────────────────┘
                        │        │         │                   │
                        │        ▼         ▼                   ▼
              ┌─────────────────────────────────────────────────────────┐
              │ SPRAWDŹ i POPRAW:                                       │
              │ • Kąty pochylenia (min 0.5°/stronę, 1-2° dla tekstury) │
              │ • Podcięcia (dodaj suwaki jeśli potrzebne)             │
              │ • Odpowietrzenie rdzenia                                │
              │ • System chłodzenia rdzenia                             │
              └─────────────────────────────────────────────────────────┘
```

---

## 3.16 FLAKING OF SURFACE LAYER (Łuszczenie warstwy powierzchniowej)

### Przyczyna fizyczna

Warstwy materiału nie są jednorodnie połączone i zaczynają się łuszczyć. Może to występować przy wlewie lub na detalu, może być zarówno duże, jak i bardzo małe i cienkie.

Łuszczenie warstw powierzchniowych wynika z **niewystarczającego połączenia sąsiednich warstw powierzchniowych**. Różne warstwy są tworzone przez różne efekty przepływowe i warunki chłodzenia po przekroju.

**Naprężenia ścinające i niejednorodności mogą zmniejszyć wiązanie** tych warstw do takiego stopnia, że pojedyncze warstwy zaczynają się łuszczyć.

### Przyczyny

**Wysokie naprężenia ścinające i uszkodzenia termiczne:**
- Wysokie prędkości wtrysku
- Wysokie temperatury stopu

**Niejednorodności:**
- Zanieczyszczenia lub inne materiały w granulacie
- Niekompatybilny barwnik lub masterbatch
- Wilgoć w/na granulacie
- Słabo uplastycznione tworzywo

### Drzewo decyzyjne (Flow Chart 18)

```
                        START: FLAKING
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy są zanieczyszczenia │
                   │ lub inne materiały      │
                   │ w granulacie?           │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ WYCZYŚĆ cylinder │  │
              │ SPRAWDŹ granulat │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy zmiana materiału    │
                        │   │ lub koloru była        │
                        │   │ niedawno?              │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           │
                        │   ┌──────────────────────────┐
                        │   │ OCZYŚĆ cylinder dokładniej│
                        │   │ (użyj środka czyszczącego)│
                        │   └──────────────────────────┘
                        │        │           │
                        │        │           ▼
                        │        │    ┌─────────────────────────┐
                        │        │    │ Czy materiał jest       │
                        │        │    │ wystarczająco           │
                        │        │    │ uplastyczniony?         │
                        │        │    └─────────────────────────┘
                        │        │         │           │
                        │        │        TAK         NIE
                        │        │         │           │
                        │        │         │           ▼
                        │        │         │    ┌───────────────────────┐
                        │        │         │    │ ↓ wydajność plastyfik.│
                        │        │         │    │ ↑ przeciwciśnienie    │
                        │        │         │    │ Użyj ślimaka o wyższym│
                        │        │         │    │ stopniu sprężania     │
                        │        │         │    └───────────────────────┘
                        │        │         │           │
                        │        ▼         ▼           ▼
              ┌─────────────────────────────────────────────────────────┐
              │ SPRAWDŹ:                                                │
              │ • Suszenie materiału (jeśli higroskopijny)              │
              │ • Kompatybilność masterbatcha (MFI!)                    │
              │ • Temp. stopu (nie za wysoka - degradacja)              │
              │ • Prędkość wtrysku (nie za wysoka - ścinanie)           │
              └─────────────────────────────────────────────────────────┘
```

---

## 3.17 COLD SLUGS / COLD FLOW LINES (Zimne zatory / Zimne linie przepływu)

### Przyczyna fizyczna

Zimne zatory tworzą się, gdy **stop krzepnie w wlewie lub dyszy przed wtryskiem** i jest transportowany do formy z następnym cyklem.

Jeśli zimne zatory nie stopią się ponownie, powodują znaczenia wyglądające jak ogony komet. Mogą być rozrzucone po całym detalu. Zimny zator może również zablokować kanał, zmuszając stop do rozdzielenia się. Rezultatem są wady powierzchniowe podobne do linii łączenia.

**Przyczyny:**
- Nieprawidłowa temperatura dyszy
- Opóźnione wycofanie jednostki plastyfikującej
- Małe średnice dyszy

### Drzewo decyzyjne (Flow Chart 19)

```
                        START: COLD SLUGS
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy zwiększenie temp.   │
                   │ dyszy pomaga?           │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ ZWIĘKSZ temp.    │  │
              │ dyszy            │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy jednostka plastyfik.│
                        │   │ może być wycofana       │
                        │   │ wcześniej?              │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           │
                        │   ┌──────────────────────────┐
                        │   │ WYCOFAJ jednostkę       │
                        │   │ wcześniej w cyklu       │
                        │   └──────────────────────────┘
                        │        │           │
                        │        │           ▼
                        │        │    ┌───────────────────────┐
                        │        │    │ SPRAWDŹ i ZMIEŃ:      │
                        │        │    │ • Średnicę dyszy ↑    │
                        │        │    │ • Zimny korek na kanale│
                        │        │    │ • Hot runner (jeśli   │
                        │        │    │   stosowany)          │
                        │        │    │ • Dysze zamykane      │
                        │        │    └───────────────────────┘
```

---

## 3.18 ENTRAPPED AIR / BLISTERS (Pęcherze powietrza)

### Przyczyna fizyczna

Podczas wtrysku powietrze jest zamykane w stopie i pojawia się jako pustka (pęcherz powietrza) na detalu.

**Dwa główne czynniki odpowiedzialne:**
1. Dekompresja zbyt wysoka lub zbyt szybka
2. Wydajność plastyfikacji zbyt niska

**Rozróżnienie pęcherzy i pustych przestrzeni (voids):**
- **Voids** to pustki wakuolowe, tworzone przez skurcz tworzywa (patrz sink marks)
- Otwarcie pustki w płynie: void (próżnia) nie pokazuje pęcherzyków gazu
- Pęcherze powietrza zmniejszają się przy braku dekompresji
- Zmiana ciśnienia lub czasu docisku nie ma wpływu na rozmiar pęcherzy powietrza

### Drzewo decyzyjne (Flow Chart 20)

```
                        START: ENTRAPPED AIR (BLISTERS)
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy wada zmniejsza się  │
                   │ przy zmniejszonej       │
                   │ dekompresji?            │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ ZWOLNIJ lub      │  │
              │ ZMNIEJSZ         │  │
              │ dekompresję      │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy pęcherze pojawiają │
                        │   │ się nieregularnie      │
                        │   │ podczas procesu?       │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           │
                        │   ┌──────────────────────────┐
                        │   │ SPRAWDŹ proces:         │
                        │   │ • Wahania temp.          │
                        │   │ • Wahania ciśnienia     │
                        │   │ • Zmiana materiału      │
                        │   └──────────────────────────┘
                        │        │           │
                        │        │           ▼
                        │        │    ┌───────────────────────────┐
                        │        │    │ ZMIEŃ parametry:          │
                        │        │    │ • Skok dozowania 1-3×D*   │
                        │        │    │ • ↓ obroty ślimaka        │
                        │        │    │ • ↑ przeciwciśnienie      │
                        │        │    │ • Sprawdź zużycie zaworu  │
                        │        │    │   zwrotnego               │
                        │        │    └───────────────────────────┘

* Skok dozowania powinien wynosić 1-3× średnicy ślimaka
```

---

## 3.19 DARK SPOTS (Ciemne plamy)

### Przyczyna fizyczna

Czarne lub ciemne plamy pojawiają się na powierzchni z powodu zużycia, uszkodzeń termicznych lub brudu.

**Przyczyny procesowe:**
- Temperatura stopu zbyt wysoka
- Czas przebywania w cylindrze zbyt długi
- Nieprawidłowy profil temperatury w hot runner

**Przyczyny związane z formą:**
- Brudny system wlewowy
- Zużycie (martwe kąty) w hot runner

**Przyczyny związane z maszyną:**
- Brudny cylinder plastyfikujący
- Zużyty ślimak i cylinder

**Przyczyny materiałowe:**
- Zanieczyszczenia w granulacie
- Wysoki udział regranulatu
- Nieodpowiedni barwnik/masterbatch

### Drzewo decyzyjne (Flow Chart 21)

```
                        START: DARK SPOTS
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy granulat jest       │
                   │ czysty (bez zanieczysz.)?│
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        │           ▼
                        │    ┌───────────────────────┐
                        │    │ WYMIEŃ granulat       │
                        │    │ Sprawdź źródło        │
                        │    └───────────────────────┘
                        │           │
                        ▼           ▼
                   ┌─────────────────────────┐
                   │ Czy zmiana materiału/   │
                   │ koloru była niedawno?   │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ OCZYŚĆ cylinder  │  │
              │ dokładnie        │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy temp. stopu jest    │
                        │   │ w zakresie przetwórstwa?│
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        │           ▼
                        │        │    ┌───────────────────────┐
                        │        │    │ OBNIŻ temp. stopu     │
                        │        │    └───────────────────────┘
                        │        │           │
                        │        ▼           ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy regranulat jest    │
                        │   │ w zakresie krytycznym? │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           ▼
                        │   ┌──────────────────┐   ┌─────────────────────┐
                        │   │ ZMNIEJSZ udział  │   │ SPRAWDŹ:            │
                        │   │ regranulatu      │   │ • Hot runner        │
                        │   └──────────────────┘   │ • Zużycie ślimaka   │
                        │        │                 │ • Cylinder          │
                        │        │                 └─────────────────────┘
                        ▼        ▼
              ┌─────────────────────────────────────────┐
              │ Użyj maszyny o wyższej wydajności      │
              │ plastyfikacji (krótszy czas przebywania)│
              └─────────────────────────────────────────┘
```

---

## 3.20 DULL SPOTS NEAR SPRUE (Matowe plamy przy wlewie)

### Przyczyna fizyczna

Matowe plamy przy wlewie są głównie powodowane przez:
- Małe wlewy
- Wysokie prędkości wtrysku

Z powodu wysokich prędkości wtrysku, małych przekrojów wlewu i przepływów za wlewem, **ekstremalnie silne orientacje łańcuchów molekularnych** są tworzone podczas wtrysku.

Jeśli nie ma wystarczającego czasu relaksacji bezpośrednio za wlewem, warstwy obwodowe stopu zamarzają przy silnej orientacji. Takie warstwy mogą być rozciągane tylko w minimalnym stopniu i pękają pod wpływem wysokich naprężeń ścinających.

Gorący stop z wnętrza przepływa do ścianki formy i tworzy bardzo małe karby. Matowy wygląd jest spowodowany rozproszonym odbiciem w tym obszarze.

### Drzewo decyzyjne (Flow Chart 22)

```
                        START: DULL SPOTS NEAR SPRUE
                              │
                              ▼
                   ┌─────────────────────────┐
                   │ Czy zwiększenie         │
                   │ przekroju wlewu         │
                   │ jest możliwe?           │
                   └─────────────────────────┘
                        │           │
                       TAK         NIE
                        │           │
                        ▼           │
              ┌──────────────────┐  │
              │ POWIĘKSZ wlew*   │  │
              └──────────────────┘  │
                        │          │
                        │          ▼
                        │   ┌─────────────────────────┐
                        │   │ Czy obniżenie prędkości │
                        │   │ wtrysku pomaga?         │
                        │   └─────────────────────────┘
                        │        │           │
                        │       TAK         NIE
                        │        │           │
                        │        ▼           ▼
                        │   ┌──────────────────┐   ┌─────────────────┐
                        │   │ OBNIŻ prędkość   │   │ Działania o     │
                        │   │ wtrysku (wolny   │   │ MAŁYM wpływie:**│
                        │   │ start)           │   │ • ↑ temp. stopu │
                        │   └──────────────────┘   │ • ↑ temp. formy │
                        │        │                 │ • ↓ przeciwciśn.│
                        │        │                 └─────────────────┘
                        ▼        ▼
              ┌─────────────────────────────────────────┐
              │ * Wlew powinien być umieszczony tak,   │
              │   aby stop nie musiał przepływać        │
              │   przez ostre krawędzie                 │
              │                                         │
              │ ** Efekt tych parametrów jest mały     │
              └─────────────────────────────────────────┘
```

---

*Kontynuacja w części 3: Dane JSON dla systemu RAG*
