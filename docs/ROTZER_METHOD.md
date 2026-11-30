# Rötzer Method Reference

This document collects the method-specific terminology, observation
classifications, and calculation rules referenced by the app requirements. It is
a product reference, not medical advice or a substitute for instruction from a
qualified fertility-awareness educator.

## Scope and terminology

The app's product name may refer to this method, but its observation
classifications and derived chart data follow the reference conventions in this
document. User-facing Polish labels and abbreviations are included alongside
their descriptions.

## Cycle definition

- A new cycle begins on the first day of menstrual bleeding.
- Premenstrual spotting (`plamienie`) does not start a new cycle.

## Daily observations

### Basal body temperature

Record temperature, measurement time, and measurement site. Measurement sites:

- Mouth (`usta`)
- Vagina (`pochwa`)
- Rectum (`odbyt`)

Disturbed readings should be marked and excluded from thermal-shift
calculations.

Suggested disturbance tags:

- Illness or fever (`Choroba / gorączka`)
- Alcohol (`Alkohol`)
- Late bedtime (`Późne pójście spać`)
- Short or interrupted sleep (`Krótki sen / budzenie w nocy`)
- Thermometer change (`Zmiana termometru`)
- Other (`Inne`)

### Menstruation and bleeding

The chart uses the following bleeding categories:

- None (`Brak`)
- Spotting (`Plamienie`, `P`)
- Light (`Skąpe`, `/`)
- Moderate (`Umiarkowane`, `X`)
- Heavy (`Obfite`, `XX`)

### Cervical mucus

Record sensation (`Odczucie`):

- Dry (`Sucho`, `S`)
- Moist (`Wilgotno`, `W`)
- Slippery / wet (`Ślisko / mokro`, `Ś`)
- Careful observation (`Wnikliwa obserwacja`, `WO`)

Record appearance / quality (`Wygląd i jakość`).

Lower-quality categories:

- Cloudy (`Mętny`, `m`)
- Whitish (`Białawy`, `b`)
- Yellowish (`Żółtawy`, `ż`)
- Creamy (`Kremowy`, `k`)
- Sticky / thick (`Lepki / gęsty`, `l`)

Higher-quality, fertile-type categories:

- Clear / glassy (`Przejrzysty / szklisty`, `p`)
- Stretchy (`Rozciągliwy`, `r`)
- Egg-white-like (`Jak białko jaja kurzego`, `bj`)

The user may manually mark the mucus peak day (`Oznacz jako dzień szczytu
śluzu`). An optional suggestion may highlight the last day of best-quality mucus
before drying up or reverting to lower quality.

### Cervix characteristics

The optional / advanced cervix observations are:

- Position (`Położenie`): low (`Nisko`), medium (`Średnio`), high (`Wysoko`).
- Consistency (`Twardość`): firm like the tip of a nose, medium, or soft like
  the lips.
- Opening (`Otwarcie`): closed (`Zamknięta`), slightly open (`Lekko otwarta`),
  or open (`Otwarta`).

### Secondary indicators

The chart may record these additional indicators:

- Ovulation pain (`Ból owulacyjny`, `BO`)
- Breast symptom (`Objaw piersiowy`, `OP`)
- Intercourse (`Współżycie`, `S`)
- LH test (`Test LH`, positive / negative)

### Cycle metrics

The app tracks cycle start date, end date, total length, and notes. Method-based
metrics include luteal-phase length, mucus peak day, temperature-shift day,
pre-ovulatory phase length, and post-ovulatory phase length.

## Chart and calculation conventions

- A traditional Rötzer observation chart aligns cycle day, calendar date, and
  measurement time with the temperature curve and observation rows.
- Chart observation rows include temperature, bleeding, mucus sensation and
  quality, mucus peak, cervix characteristics, and notes.
- The temperature curve uses 0.05 °C grid lines. The default chart viewport is
  36.0 °C–37.5 °C with automatic scaling.
- The cover line (`Linia podstawowa`) is based on the six undisturbed
  pre-shift temperatures.
- After the mucus peak, the chart highlights the three higher temperatures
  (`3 wyższe temperatury`). Check whether the third temperature is at least
  0.2 °C above the cover line; otherwise prompt for a fourth higher temperature
  according to the specified Rötzer rules.
- The Döring / calculation rule uses the shortest cycle among the last 12
  cycles for historical statistics.
- Cycle comparisons may align observations by cycle day (`Dzień cyklu 1..N`) or
  by mucus peak day (`Dzień szczytu = Dzień 0`). Comparison metrics include
  cycle length, pre-ovulatory phase length, cover-line temperature, and
  post-ovulatory phase length.

These method-derived results are non-diagnostic. The app must present them as
rule assistance and must not describe them as medical diagnoses or guarantees.
