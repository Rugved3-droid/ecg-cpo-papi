# A4 results: ECGFounder (black-box) arm

Post hoc (protocol_addendum_a4.md, amendment A4.0a). Improvement: positive = FM better.

| Primary | Improvement (95% CI) | Bootstrap p | Holm p | Class |
|---|---|---|---|---|
| P1 MIMIC-III CPO MAE, L2+FM vs L2 | -0.020 (-0.033 to -0.007) | 0.003 | 0.009 | benefit >= SESOI ruled out |
| P2 MIMIC-III log(PAPi) MAE, L2+FM vs L2 | -0.022 (-0.035 to -0.009) | 0.001 | 0.006 | benefit >= SESOI ruled out |
| P3 VitalDB CPO change MAE, T+HR+FM vs T | -0.050 (-0.076 to -0.026) | 0.001 | 0.006 | benefit >= SESOI ruled out |
| P4 VitalDB log(PAPi) change MAE, T+HR+FM vs T | -0.075 (-0.116 to -0.041) | 0.001 | 0.006 | benefit >= SESOI ruled out |
| P5 SCG-RHC CPO<0.8 LPO AUROC, B+FM vs B | -0.019 (-0.138 to 0.088) | 0.809 | 0.920 | inconclusive |
| P6 SCG-RHC log(PAPi) MAE, B+FM vs B | -0.017 (-0.062 to 0.029) | 0.460 | 0.920 | benefit >= SESOI ruled out |

P3 checks: 6-anchor improvement -0.038 (-0.055 to -0.021); direction accuracy vs T -0.028 (-0.072 to 0.018)
P4 checks: 6-anchor improvement -0.074 (-0.104 to -0.048); direction accuracy vs T -0.014 (-0.049 to 0.019)

- P1 MIMIC-III CPO MAE, L2+FM vs L2: **not positive** under the A4.3 rule
- P2 MIMIC-III log(PAPi) MAE, L2+FM vs L2: **not positive** under the A4.3 rule
- P3 VitalDB CPO change MAE, T+HR+FM vs T: **not positive** under the A4.3 rule
- P4 VitalDB log(PAPi) change MAE, T+HR+FM vs T: **not positive** under the A4.3 rule
- P5 SCG-RHC CPO<0.8 LPO AUROC, B+FM vs B: **not positive** under the A4.3 rule
- P6 SCG-RHC log(PAPi) MAE, B+FM vs B: **not positive** under the A4.3 rule

## Secondary contrasts

### MIMIC-III

```
    analysis               contrast    dMAE  dMAE_lo  dMAE_hi  dMAE_eq  dMAE_eq_lo  dMAE_eq_hi  dtrend_r  dtrend_r_lo  dtrend_r_hi
      CPO A4     L2+FM vs L2 HR ECG -0.0203  -0.0333  -0.0079  -0.0125     -0.0208     -0.0043   -0.0385      -0.1140       0.0291
      CPO A4   L4+FM vs L4 full ECG -0.0033  -0.0086   0.0019  -0.0066     -0.0119     -0.0007   -0.0116      -0.0391       0.0170
      CPO A4 L2+FM vs L1 HR monitor -0.0194  -0.0322  -0.0068  -0.0137     -0.0223     -0.0052   -0.0916      -0.1638      -0.0134
log(PAPi) A4     L2+FM vs L2 HR ECG -0.0222  -0.0363  -0.0079  -0.0246     -0.0367     -0.0123   -0.0622      -0.1279       0.0050
log(PAPi) A4   L4+FM vs L4 full ECG -0.0039  -0.0138   0.0064  -0.0044     -0.0121      0.0038    0.0104      -0.0359       0.0487
log(PAPi) A4 L2+FM vs L1 HR monitor -0.0200  -0.0355  -0.0044  -0.0206     -0.0348     -0.0072   -0.0236      -0.0924       0.0477
       CO A4     L2+FM vs L2 HR ECG -0.0407  -0.0807  -0.0054  -0.0237     -0.0481      0.0008   -0.0424      -0.0920       0.0077
       CO A4   L4+FM vs L4 full ECG -0.0033  -0.0186   0.0120  -0.0038     -0.0187      0.0120    0.0137      -0.0091       0.0368
       CO A4 L2+FM vs L1 HR monitor -0.0489  -0.0870  -0.0132  -0.0270     -0.0524     -0.0022   -0.0505      -0.1062       0.0027
```

### VitalDB

```
              target         contrast                  metric   delta      lo      hi  p_boot
      CPO baseline=3     T+HR+FM vs T                change_r -0.1290 -0.2511 -0.0132     NaN
      CPO baseline=3     T+HR+FM vs T       MAE (improvement) -0.0498 -0.0759 -0.0258  0.0010
      CPO baseline=3     T+HR+FM vs T    MAE_eq (improvement) -0.0577 -0.0931 -0.0280     NaN
      CPO baseline=3     T+HR+FM vs T           direction_acc -0.0278 -0.0723  0.0180     NaN
      CPO baseline=3     T+HR+FM vs T chg15_MAE (improvement) -0.0507 -0.0603 -0.0414     NaN
      CPO baseline=3  T+HR+FM vs T+HR                change_r  0.0185 -0.0605  0.0951     NaN
      CPO baseline=3  T+HR+FM vs T+HR       MAE (improvement) -0.0158 -0.0347  0.0017  0.0810
      CPO baseline=3  T+HR+FM vs T+HR    MAE_eq (improvement) -0.0186 -0.0380  0.0003     NaN
      CPO baseline=3  T+HR+FM vs T+HR           direction_acc -0.0006 -0.0373  0.0345     NaN
      CPO baseline=3  T+HR+FM vs T+HR chg15_MAE (improvement) -0.0139 -0.0243 -0.0038     NaN
      CPO baseline=3        T+FM vs T                change_r -0.1068 -0.1903 -0.0181     NaN
      CPO baseline=3        T+FM vs T       MAE (improvement) -0.0305 -0.0455 -0.0147  0.0010
      CPO baseline=3        T+FM vs T    MAE_eq (improvement) -0.0278 -0.0432 -0.0122     NaN
      CPO baseline=3        T+FM vs T           direction_acc -0.0349 -0.0734  0.0034     NaN
      CPO baseline=3        T+FM vs T chg15_MAE (improvement) -0.0439 -0.0508 -0.0373     NaN
      CPO baseline=6     T+HR+FM vs T                change_r -0.0567 -0.1617  0.0413     NaN
      CPO baseline=6     T+HR+FM vs T       MAE (improvement) -0.0378 -0.0554 -0.0211  0.0010
      CPO baseline=6     T+HR+FM vs T    MAE_eq (improvement) -0.0472 -0.0726 -0.0239     NaN
      CPO baseline=6     T+HR+FM vs T           direction_acc -0.0222 -0.0611  0.0140     NaN
      CPO baseline=6     T+HR+FM vs T chg15_MAE (improvement) -0.0410 -0.0489 -0.0338     NaN
      CPO baseline=6  T+HR+FM vs T+HR                change_r  0.0412 -0.0411  0.1284     NaN
      CPO baseline=6  T+HR+FM vs T+HR       MAE (improvement) -0.0103 -0.0240  0.0040  0.1859
      CPO baseline=6  T+HR+FM vs T+HR    MAE_eq (improvement) -0.0140 -0.0298  0.0042     NaN
      CPO baseline=6  T+HR+FM vs T+HR           direction_acc  0.0187 -0.0132  0.0500     NaN
      CPO baseline=6  T+HR+FM vs T+HR chg15_MAE (improvement) -0.0124 -0.0202 -0.0041     NaN
      CPO baseline=6        T+FM vs T                change_r -0.0623 -0.1455  0.0306     NaN
      CPO baseline=6        T+FM vs T       MAE (improvement) -0.0289 -0.0406 -0.0168  0.0010
      CPO baseline=6        T+FM vs T    MAE_eq (improvement) -0.0292 -0.0411 -0.0163     NaN
      CPO baseline=6        T+FM vs T           direction_acc -0.0541 -0.0910 -0.0174     NaN
      CPO baseline=6        T+FM vs T chg15_MAE (improvement) -0.0374 -0.0432 -0.0312     NaN
log(PAPi) baseline=3     T+HR+FM vs T                change_r -0.0374 -0.1669  0.0730     NaN
log(PAPi) baseline=3     T+HR+FM vs T       MAE (improvement) -0.0753 -0.1162 -0.0409  0.0010
log(PAPi) baseline=3     T+HR+FM vs T    MAE_eq (improvement) -0.0808 -0.1205 -0.0467     NaN
log(PAPi) baseline=3     T+HR+FM vs T           direction_acc -0.0140 -0.0492  0.0192     NaN
log(PAPi) baseline=3     T+HR+FM vs T chg15_MAE (improvement) -0.1016 -0.1271 -0.0819     NaN
log(PAPi) baseline=3  T+HR+FM vs T+HR                change_r -0.0887 -0.1987  0.0186     NaN
log(PAPi) baseline=3  T+HR+FM vs T+HR       MAE (improvement) -0.0478 -0.0871 -0.0129  0.0040
log(PAPi) baseline=3  T+HR+FM vs T+HR    MAE_eq (improvement) -0.0488 -0.0814 -0.0178     NaN
log(PAPi) baseline=3  T+HR+FM vs T+HR           direction_acc -0.0058 -0.0428  0.0284     NaN
log(PAPi) baseline=3  T+HR+FM vs T+HR chg15_MAE (improvement) -0.0398 -0.0637 -0.0192     NaN
log(PAPi) baseline=3        T+FM vs T                change_r -0.1141 -0.2236  0.0007     NaN
log(PAPi) baseline=3        T+FM vs T       MAE (improvement) -0.0860 -0.1329 -0.0464  0.0010
log(PAPi) baseline=3        T+FM vs T    MAE_eq (improvement) -0.0849 -0.1312 -0.0463     NaN
log(PAPi) baseline=3        T+FM vs T           direction_acc -0.0208 -0.0550  0.0124     NaN
log(PAPi) baseline=3        T+FM vs T chg15_MAE (improvement) -0.0963 -0.1235 -0.0749     NaN
log(PAPi) baseline=6     T+HR+FM vs T                change_r -0.0827 -0.1742  0.0083     NaN
log(PAPi) baseline=6     T+HR+FM vs T       MAE (improvement) -0.0741 -0.1037 -0.0476  0.0010
log(PAPi) baseline=6     T+HR+FM vs T    MAE_eq (improvement) -0.0734 -0.1016 -0.0473     NaN
log(PAPi) baseline=6     T+HR+FM vs T           direction_acc  0.0026 -0.0302  0.0341     NaN
log(PAPi) baseline=6     T+HR+FM vs T chg15_MAE (improvement) -0.1023 -0.1226 -0.0836     NaN
log(PAPi) baseline=6  T+HR+FM vs T+HR                change_r -0.0531 -0.1823  0.0694     NaN
log(PAPi) baseline=6  T+HR+FM vs T+HR       MAE (improvement) -0.0463 -0.0766 -0.0198  0.0010
log(PAPi) baseline=6  T+HR+FM vs T+HR    MAE_eq (improvement) -0.0423 -0.0685 -0.0171     NaN
log(PAPi) baseline=6  T+HR+FM vs T+HR           direction_acc  0.0258 -0.0145  0.0672     NaN
log(PAPi) baseline=6  T+HR+FM vs T+HR chg15_MAE (improvement) -0.0466 -0.0631 -0.0298     NaN
log(PAPi) baseline=6        T+FM vs T                change_r -0.0855 -0.2029  0.0337     NaN
log(PAPi) baseline=6        T+FM vs T       MAE (improvement) -0.0678 -0.1038 -0.0357  0.0010
log(PAPi) baseline=6        T+FM vs T    MAE_eq (improvement) -0.0661 -0.0976 -0.0358     NaN
log(PAPi) baseline=6        T+FM vs T           direction_acc -0.0113 -0.0464  0.0209     NaN
log(PAPi) baseline=6        T+FM vs T chg15_MAE (improvement) -0.1045 -0.1269 -0.0837     NaN
       CO baseline=3     T+HR+FM vs T                change_r  0.0160 -0.1280  0.1557     NaN
       CO baseline=3     T+HR+FM vs T       MAE (improvement) -0.1292 -0.2890  0.0056  0.0660
       CO baseline=3     T+HR+FM vs T    MAE_eq (improvement) -0.1675 -0.3340 -0.0101     NaN
       CO baseline=3     T+HR+FM vs T           direction_acc -0.0571 -0.0942 -0.0178     NaN
       CO baseline=3     T+HR+FM vs T chg15_MAE (improvement) -0.2818 -0.3350 -0.2290     NaN
       CO baseline=3  T+HR+FM vs T+HR                change_r  0.0494 -0.0519  0.1542     NaN
       CO baseline=3  T+HR+FM vs T+HR       MAE (improvement) -0.0607 -0.1649  0.0387  0.2309
       CO baseline=3  T+HR+FM vs T+HR    MAE_eq (improvement) -0.0443 -0.1391  0.0596     NaN
       CO baseline=3  T+HR+FM vs T+HR           direction_acc -0.0054 -0.0438  0.0334     NaN
       CO baseline=3  T+HR+FM vs T+HR chg15_MAE (improvement) -0.0557 -0.1169  0.0031     NaN
       CO baseline=3        T+FM vs T                change_r -0.0148 -0.1532  0.1211     NaN
       CO baseline=3        T+FM vs T       MAE (improvement) -0.1450 -0.2441 -0.0518  0.0040
       CO baseline=3        T+FM vs T    MAE_eq (improvement) -0.1312 -0.2294 -0.0270     NaN
       CO baseline=3        T+FM vs T           direction_acc -0.0598 -0.1017 -0.0201     NaN
       CO baseline=3        T+FM vs T chg15_MAE (improvement) -0.2807 -0.3295 -0.2349     NaN
       CO baseline=6     T+HR+FM vs T                change_r  0.0479 -0.0820  0.1717     NaN
       CO baseline=6     T+HR+FM vs T       MAE (improvement) -0.1324 -0.2363 -0.0278  0.0140
       CO baseline=6     T+HR+FM vs T    MAE_eq (improvement) -0.1713 -0.3101 -0.0386     NaN
       CO baseline=6     T+HR+FM vs T           direction_acc -0.0492 -0.0921 -0.0030     NaN
       CO baseline=6     T+HR+FM vs T chg15_MAE (improvement) -0.2722 -0.3265 -0.2156     NaN
       CO baseline=6  T+HR+FM vs T+HR                change_r  0.0490 -0.0649  0.1580     NaN
       CO baseline=6  T+HR+FM vs T+HR       MAE (improvement) -0.0687 -0.1653  0.0255  0.1509
       CO baseline=6  T+HR+FM vs T+HR    MAE_eq (improvement) -0.0679 -0.1737  0.0512     NaN
       CO baseline=6  T+HR+FM vs T+HR           direction_acc  0.0068 -0.0250  0.0362     NaN
       CO baseline=6  T+HR+FM vs T+HR chg15_MAE (improvement) -0.0477 -0.0994  0.0036     NaN
       CO baseline=6        T+FM vs T                change_r -0.0106 -0.1392  0.1185     NaN
       CO baseline=6        T+FM vs T       MAE (improvement) -0.1514 -0.2402 -0.0681  0.0010
       CO baseline=6        T+FM vs T    MAE_eq (improvement) -0.1416 -0.2303 -0.0476     NaN
       CO baseline=6        T+FM vs T           direction_acc -0.0386 -0.0802  0.0056     NaN
       CO baseline=6        T+FM vs T chg15_MAE (improvement) -0.2868 -0.3412 -0.2386     NaN
CO abp_ok baseline=3  T+HR+FM vs T+HR                change_r  0.0286 -0.0759  0.1330     NaN
CO abp_ok baseline=3  T+HR+FM vs T+HR       MAE (improvement) -0.0836 -0.1862  0.0058     NaN
CO abp_ok baseline=3  T+HR+FM vs T+HR    MAE_eq (improvement) -0.0732 -0.1681  0.0225     NaN
CO abp_ok baseline=3  T+HR+FM vs T+HR           direction_acc  0.0069 -0.0355  0.0489     NaN
CO abp_ok baseline=3 T+HR+ABP vs T+HR                change_r  0.2487  0.1219  0.3729     NaN
CO abp_ok baseline=3 T+HR+ABP vs T+HR       MAE (improvement)  0.1271  0.0013  0.2518     NaN
CO abp_ok baseline=3 T+HR+ABP vs T+HR    MAE_eq (improvement)  0.1917  0.0470  0.3376     NaN
CO abp_ok baseline=3 T+HR+ABP vs T+HR           direction_acc  0.0999  0.0538  0.1467     NaN
        CO full-case     T+HR+FM vs T                 trend_r -0.0063 -0.0402  0.0305  0.7626
        CO full-case  T+HR+FM vs T+HR                 trend_r -0.0077 -0.0250  0.0110  0.4108
        CO full-case        T+FM vs T                 trend_r -0.0453 -0.0691 -0.0213  0.0010
```

### SCG-RHC

```
 cohort    target  contrast          metric   delta      lo      hi  p_boot
primary   CPO<0.8 B+FM vs B       AUROC_LPO -0.0192 -0.1385  0.0885  0.8086
primary    CI<2.2 B+FM vs B       AUROC_LPO  0.0280 -0.1304  0.1925  0.7696
primary    CI<1.8 B+FM vs B       AUROC_LPO  0.1958 -0.0071  0.4021  0.0600
primary log(PAPi) B+FM vs B MAE improvement -0.0175 -0.0621  0.0293  0.4598
 leadII   CPO<0.8 B+FM vs B       AUROC_LPO  0.0536 -0.0726  0.1830  0.4178
 leadII    CI<2.2 B+FM vs B       AUROC_LPO -0.1452 -0.2161 -0.0795  0.0010
 leadII    CI<1.8 B+FM vs B       AUROC_LPO  0.2885  0.1106  0.4647  0.0030
 leadII log(PAPi) B+FM vs B MAE improvement  0.0046 -0.0199  0.0277  0.7156
```
