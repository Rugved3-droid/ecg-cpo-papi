# Blinded ECG over-read

Fill in `overread_sheet.csv`, one row per review ID. Allowed values:

- **rhythm**: sinus / AF / flutter / other
- **paced**: none / atrial / ventricular / BiV / uncertain
- **bbb**: none / RBBB / LBBB / IVCD / uncertain

Only leads I, II and V1 exist (some patients have lead II only), so mark `uncertain` when the available leads can't support a call. Strips are 10 s each, already selected for signal quality; the median beat is on the right. No clinical or hemodynamic information is included.

| Review ID | Leads | Strips | Plot |
|---|---|---|---|
| R01 | I+II+V1 | 3 | [plots/R01.png](plots/R01.png) |
| R02 | I+II+V1 | 3 | [plots/R02.png](plots/R02.png) |
| R03 | I+II+V1 | 3 | [plots/R03.png](plots/R03.png) |
| R04 | I+II+V1 | 3 | [plots/R04.png](plots/R04.png) |
| R05 | I+II+V1 | 3 | [plots/R05.png](plots/R05.png) |
| R06 | I+II+V1 | 3 | [plots/R06.png](plots/R06.png) |
| R07 | I+II+V1 | 3 | [plots/R07.png](plots/R07.png) |
| R08 | II | 3 | [plots/R08.png](plots/R08.png) |
| R09 | II | 3 | [plots/R09.png](plots/R09.png) |
| R10 | I+II+V1 | 3 | [plots/R10.png](plots/R10.png) |
| R11 | I+II+V1 | 3 | [plots/R11.png](plots/R11.png) |
| R12 | I+II+V1 | 3 | [plots/R12.png](plots/R12.png) |
| R13 | II | 3 | [plots/R13.png](plots/R13.png) |
| R14 | I+II+V1 | 3 | [plots/R14.png](plots/R14.png) |
| R15 | I+II+V1 | 3 | [plots/R15.png](plots/R15.png) |
| R16 | II | 3 | [plots/R16.png](plots/R16.png) |
| R17 | I+II+V1 | 3 | [plots/R17.png](plots/R17.png) |
| R18 | I+II+V1 | 3 | [plots/R18.png](plots/R18.png) |
| R19 | I+II+V1 | 3 | [plots/R19.png](plots/R19.png) |
| R20 | II | 3 | [plots/R20.png](plots/R20.png) |
| R21 | I+II+V1 | 3 | [plots/R21.png](plots/R21.png) |
| R22 | I+II+V1 | 2 | [plots/R22.png](plots/R22.png) |
| R23 | I+II+V1 | 3 | [plots/R23.png](plots/R23.png) |
| R24 | II | 3 | [plots/R24.png](plots/R24.png) |
| R25 | I+II+V1 | 3 | [plots/R25.png](plots/R25.png) |
| R26 | I+II+V1 | 3 | [plots/R26.png](plots/R26.png) |
| R27 | I+II+V1 | 3 | [plots/R27.png](plots/R27.png) |
| R28 | I+II+V1 | 3 | [plots/R28.png](plots/R28.png) |
| R29 | II | 3 | [plots/R29.png](plots/R29.png) |
| R30 | II | 3 | [plots/R30.png](plots/R30.png) |
| R31 | I+II+V1 | 3 | [plots/R31.png](plots/R31.png) |
| R32 | II | 3 | [plots/R32.png](plots/R32.png) |
| R33 | II | 3 | [plots/R33.png](plots/R33.png) |
| R34 | II | 3 | [plots/R34.png](plots/R34.png) |
| R35 | I+II+V1 | 3 | [plots/R35.png](plots/R35.png) |
| R36 | I+II+V1 | 3 | [plots/R36.png](plots/R36.png) |
| R37 | II | 3 | [plots/R37.png](plots/R37.png) |
| R38 | I+II+V1 | 3 | [plots/R38.png](plots/R38.png) |
| R39 | I+II+V1 | 3 | [plots/R39.png](plots/R39.png) |
| R40 | II | 3 | [plots/R40.png](plots/R40.png) |
| R41 | II | 3 | [plots/R41.png](plots/R41.png) |
| R42 | I+II+V1 | 3 | [plots/R42.png](plots/R42.png) |
| R43 | I+II+V1 | 3 | [plots/R43.png](plots/R43.png) |
| R44 | II | 3 | [plots/R44.png](plots/R44.png) |
| R45 | II | 3 | [plots/R45.png](plots/R45.png) |
| R46 | II | 3 | [plots/R46.png](plots/R46.png) |
| R47 | II | 3 | [plots/R47.png](plots/R47.png) |
| R48 | I+II+V1 | 3 | [plots/R48.png](plots/R48.png) |
| R49 | I+II+V1 | 3 | [plots/R49.png](plots/R49.png) |
| R50 | II | 3 | [plots/R50.png](plots/R50.png) |
| R51 | II | 3 | [plots/R51.png](plots/R51.png) |
| R52 | I+II+V1 | 3 | [plots/R52.png](plots/R52.png) |
| R53 | I+II+V1 | 3 | [plots/R53.png](plots/R53.png) |
| R54 | I+II+V1 | 3 | [plots/R54.png](plots/R54.png) |
| R55 | I+II+V1 | 3 | [plots/R55.png](plots/R55.png) |
| R56 | II | 3 | [plots/R56.png](plots/R56.png) |
| R57 | I+II+V1 | 3 | [plots/R57.png](plots/R57.png) |
| R58 | I+II+V1 | 3 | [plots/R58.png](plots/R58.png) |
| R59 | II | 3 | [plots/R59.png](plots/R59.png) |
| R60 | I+II+V1 | 3 | [plots/R60.png](plots/R60.png) |
| R61 | II | 3 | [plots/R61.png](plots/R61.png) |
| R62 | I+II+V1 | 3 | [plots/R62.png](plots/R62.png) |
| R63 | II | 3 | [plots/R63.png](plots/R63.png) |
