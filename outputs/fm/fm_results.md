# A4 results: ECGFounder (black-box) arm

Post hoc (protocol_addendum_a4.md, amendment A4.0a). Improvement: positive = FM better.

| Primary | Improvement (95% CI) | Bootstrap p | Holm p | Class |
|---|---|---|---|---|
| P1 MIMIC-III CPO MAE, L2+FM vs L2 | -0.019 (-0.034 to -0.005) | 0.006 | 0.036 | benefit >= SESOI ruled out |
| P2 MIMIC-III log(PAPi) MAE, L2+FM vs L2 | -0.018 (-0.034 to -0.002) | 0.025 | 0.125 | benefit >= SESOI ruled out |
| P3 VitalDB CPO change MAE, T+HR+FM vs T | -0.021 (-0.049 to 0.006) | 0.121 | 0.363 | benefit >= SESOI ruled out |
| P4 VitalDB log(PAPi) change MAE, T+HR+FM vs T | -0.043 (-0.082 to -0.006) | 0.026 | 0.125 | benefit >= SESOI ruled out |
| P5 SCG-RHC CPO<0.8 LPO AUROC, B+FM vs B | -0.062 (-0.250 to 0.108) | 0.508 | 0.724 | inconclusive |
| P6 SCG-RHC log(PAPi) MAE, B+FM vs B | -0.026 (-0.081 to 0.029) | 0.362 | 0.724 | benefit >= SESOI ruled out |

P3 checks: 6-anchor improvement -0.009 (-0.027 to 0.010); direction accuracy vs T 0.000 (-0.046 to 0.045)
P4 checks: 6-anchor improvement -0.054 (-0.089 to -0.015); direction accuracy vs T -0.010 (-0.048 to 0.024)

- P1 MIMIC-III CPO MAE, L2+FM vs L2: **not positive** under the A4.3 rule
- P2 MIMIC-III log(PAPi) MAE, L2+FM vs L2: **not positive** under the A4.3 rule
- P3 VitalDB CPO change MAE, T+HR+FM vs T: **not positive** under the A4.3 rule
- P4 VitalDB log(PAPi) change MAE, T+HR+FM vs T: **not positive** under the A4.3 rule
- P5 SCG-RHC CPO<0.8 LPO AUROC, B+FM vs B: **not positive** under the A4.3 rule
- P6 SCG-RHC log(PAPi) MAE, B+FM vs B: **not positive** under the A4.3 rule

## Secondary: partial fine-tuning (MIMIC-III test)

- CPO: FT MAE 0.234 vs L2 0.234; improvement 0.001 (-0.011 to 0.013); benefit >= SESOI ruled out; 1 epochs
- log(PAPi): FT MAE 0.526 vs L2 0.527; improvement 0.001 (-0.015 to 0.019); benefit >= SESOI ruled out; 3 epochs
- CO: FT MAE 1.170 vs L2 1.202; improvement 0.032 (-0.025 to 0.090); benefit >= SESOI ruled out; 7 epochs

## Secondary contrasts

### MIMIC-III

```
    analysis               contrast    dMAE  dMAE_lo  dMAE_hi  dMAE_eq  dMAE_eq_lo  dMAE_eq_hi  dtrend_r  dtrend_r_lo  dtrend_r_hi
      CPO A4     L2+FM vs L2 HR ECG -0.0192  -0.0335  -0.0056  -0.0116     -0.0228     -0.0004   -0.0160      -0.0861       0.0519
      CPO A4   L4+FM vs L4 full ECG  0.0041  -0.0085   0.0171   0.0048     -0.0058      0.0152    0.0022      -0.0600       0.0626
      CPO A4 L2+FM vs L1 HR monitor -0.0183  -0.0341  -0.0029  -0.0128     -0.0250     -0.0004   -0.0691      -0.1593       0.0156
log(PAPi) A4     L2+FM vs L2 HR ECG -0.0178  -0.0334  -0.0028  -0.0171     -0.0300     -0.0033   -0.0644      -0.1375       0.0091
log(PAPi) A4   L4+FM vs L4 full ECG -0.0066  -0.0222   0.0094  -0.0081     -0.0201      0.0050   -0.0112      -0.0588       0.0436
log(PAPi) A4 L2+FM vs L1 HR monitor -0.0157  -0.0330   0.0011  -0.0132     -0.0265      0.0011   -0.0258      -0.1041       0.0588
       CO A4     L2+FM vs L2 HR ECG -0.0328  -0.0886   0.0261  -0.0051     -0.0456      0.0356    0.0151      -0.0502       0.0832
       CO A4   L4+FM vs L4 full ECG  0.0250  -0.0174   0.0674   0.0528      0.0205      0.0855    0.1062       0.0644       0.1535
       CO A4 L2+FM vs L1 HR monitor -0.0410  -0.0949   0.0154  -0.0084     -0.0486      0.0319    0.0070      -0.0689       0.0843
```

### VitalDB

```
              target         contrast                  metric   delta      lo      hi  p_boot
      CPO baseline=3     T+HR+FM vs T                change_r  0.0641 -0.0746  0.2116     NaN
      CPO baseline=3     T+HR+FM vs T       MAE (improvement) -0.0214 -0.0486  0.0060  0.1209
      CPO baseline=3     T+HR+FM vs T    MAE_eq (improvement) -0.0188 -0.0451  0.0081     NaN
      CPO baseline=3     T+HR+FM vs T           direction_acc  0.0000 -0.0457  0.0448     NaN
      CPO baseline=3     T+HR+FM vs T chg15_MAE (improvement) -0.0325 -0.0414 -0.0239     NaN
      CPO baseline=3  T+HR+FM vs T+HR                change_r  0.2116  0.0669  0.3655     NaN
      CPO baseline=3  T+HR+FM vs T+HR       MAE (improvement)  0.0126 -0.0181  0.0448  0.3978
      CPO baseline=3  T+HR+FM vs T+HR    MAE_eq (improvement)  0.0202 -0.0101  0.0609     NaN
      CPO baseline=3  T+HR+FM vs T+HR           direction_acc  0.0272 -0.0120  0.0658     NaN
      CPO baseline=3  T+HR+FM vs T+HR chg15_MAE (improvement)  0.0044 -0.0079  0.0170     NaN
      CPO baseline=3        T+FM vs T                change_r  0.0819 -0.0474  0.2262     NaN
      CPO baseline=3        T+FM vs T       MAE (improvement) -0.0160 -0.0436  0.0110  0.2669
      CPO baseline=3        T+FM vs T    MAE_eq (improvement) -0.0145 -0.0389  0.0110     NaN
      CPO baseline=3        T+FM vs T           direction_acc  0.0091 -0.0331  0.0529     NaN
      CPO baseline=3        T+FM vs T chg15_MAE (improvement) -0.0344 -0.0425 -0.0264     NaN
      CPO baseline=6     T+HR+FM vs T                change_r  0.1312 -0.0077  0.2577     NaN
      CPO baseline=6     T+HR+FM vs T       MAE (improvement) -0.0088 -0.0270  0.0097  0.3438
      CPO baseline=6     T+HR+FM vs T    MAE_eq (improvement) -0.0095 -0.0284  0.0100     NaN
      CPO baseline=6     T+HR+FM vs T           direction_acc -0.0250 -0.0667  0.0152     NaN
      CPO baseline=6     T+HR+FM vs T chg15_MAE (improvement) -0.0267 -0.0336 -0.0196     NaN
      CPO baseline=6  T+HR+FM vs T+HR                change_r  0.2291  0.1009  0.3511     NaN
      CPO baseline=6  T+HR+FM vs T+HR       MAE (improvement)  0.0187 -0.0008  0.0397  0.0650
      CPO baseline=6  T+HR+FM vs T+HR    MAE_eq (improvement)  0.0237  0.0022  0.0468     NaN
      CPO baseline=6  T+HR+FM vs T+HR           direction_acc  0.0160 -0.0255  0.0591     NaN
      CPO baseline=6  T+HR+FM vs T+HR chg15_MAE (improvement)  0.0019 -0.0071  0.0116     NaN
      CPO baseline=6        T+FM vs T                change_r  0.1343 -0.0072  0.2624     NaN
      CPO baseline=6        T+FM vs T       MAE (improvement) -0.0108 -0.0290  0.0083  0.2489
      CPO baseline=6        T+FM vs T    MAE_eq (improvement) -0.0084 -0.0273  0.0109     NaN
      CPO baseline=6        T+FM vs T           direction_acc -0.0139 -0.0564  0.0300     NaN
      CPO baseline=6        T+FM vs T chg15_MAE (improvement) -0.0287 -0.0366 -0.0208     NaN
log(PAPi) baseline=3     T+HR+FM vs T                change_r  0.0448 -0.1179  0.1793     NaN
log(PAPi) baseline=3     T+HR+FM vs T       MAE (improvement) -0.0426 -0.0825 -0.0058  0.0260
log(PAPi) baseline=3     T+HR+FM vs T    MAE_eq (improvement) -0.0426 -0.0855 -0.0024     NaN
log(PAPi) baseline=3     T+HR+FM vs T           direction_acc -0.0102 -0.0478  0.0235     NaN
log(PAPi) baseline=3     T+HR+FM vs T chg15_MAE (improvement) -0.0845 -0.0967 -0.0714     NaN
log(PAPi) baseline=3  T+HR+FM vs T+HR                change_r -0.0065 -0.1482  0.1259     NaN
log(PAPi) baseline=3  T+HR+FM vs T+HR       MAE (improvement) -0.0151 -0.0524  0.0196  0.4068
log(PAPi) baseline=3  T+HR+FM vs T+HR    MAE_eq (improvement) -0.0105 -0.0484  0.0242     NaN
log(PAPi) baseline=3  T+HR+FM vs T+HR           direction_acc -0.0019 -0.0351  0.0315     NaN
log(PAPi) baseline=3  T+HR+FM vs T+HR chg15_MAE (improvement) -0.0227 -0.0389 -0.0055     NaN
log(PAPi) baseline=3        T+FM vs T                change_r  0.0987 -0.0680  0.2423     NaN
log(PAPi) baseline=3        T+FM vs T       MAE (improvement) -0.0304 -0.0741  0.0099  0.1429
log(PAPi) baseline=3        T+FM vs T    MAE_eq (improvement) -0.0298 -0.0737  0.0098     NaN
log(PAPi) baseline=3        T+FM vs T           direction_acc  0.0024 -0.0381  0.0397     NaN
log(PAPi) baseline=3        T+FM vs T chg15_MAE (improvement) -0.0855 -0.0994 -0.0712     NaN
log(PAPi) baseline=6     T+HR+FM vs T                change_r -0.0164 -0.1621  0.1341     NaN
log(PAPi) baseline=6     T+HR+FM vs T       MAE (improvement) -0.0537 -0.0889 -0.0151  0.0060
log(PAPi) baseline=6     T+HR+FM vs T    MAE_eq (improvement) -0.0532 -0.0889 -0.0184     NaN
log(PAPi) baseline=6     T+HR+FM vs T           direction_acc  0.0057 -0.0375  0.0484     NaN
log(PAPi) baseline=6     T+HR+FM vs T chg15_MAE (improvement) -0.0761 -0.0930 -0.0591     NaN
log(PAPi) baseline=6  T+HR+FM vs T+HR                change_r  0.0131 -0.1419  0.1655     NaN
log(PAPi) baseline=6  T+HR+FM vs T+HR       MAE (improvement) -0.0259 -0.0627  0.0140  0.2069
log(PAPi) baseline=6  T+HR+FM vs T+HR    MAE_eq (improvement) -0.0222 -0.0600  0.0162     NaN
log(PAPi) baseline=6  T+HR+FM vs T+HR           direction_acc  0.0289 -0.0138  0.0690     NaN
log(PAPi) baseline=6  T+HR+FM vs T+HR chg15_MAE (improvement) -0.0203 -0.0381 -0.0026     NaN
log(PAPi) baseline=6        T+FM vs T                change_r -0.0312 -0.1692  0.1153     NaN
log(PAPi) baseline=6        T+FM vs T       MAE (improvement) -0.0593 -0.0942 -0.0227  0.0020
log(PAPi) baseline=6        T+FM vs T    MAE_eq (improvement) -0.0581 -0.0937 -0.0232     NaN
log(PAPi) baseline=6        T+FM vs T           direction_acc  0.0113 -0.0317  0.0540     NaN
log(PAPi) baseline=6        T+FM vs T chg15_MAE (improvement) -0.0793 -0.0986 -0.0619     NaN
       CO baseline=3     T+HR+FM vs T                change_r  0.1808  0.0162  0.3245     NaN
       CO baseline=3     T+HR+FM vs T       MAE (improvement)  0.0068 -0.1431  0.1426  0.9255
       CO baseline=3     T+HR+FM vs T    MAE_eq (improvement) -0.0076 -0.1703  0.1577     NaN
       CO baseline=3     T+HR+FM vs T           direction_acc -0.0125 -0.0505  0.0288     NaN
       CO baseline=3     T+HR+FM vs T chg15_MAE (improvement) -0.1757 -0.2153 -0.1361     NaN
       CO baseline=3  T+HR+FM vs T+HR                change_r  0.2142  0.0820  0.3438     NaN
       CO baseline=3  T+HR+FM vs T+HR       MAE (improvement)  0.0753 -0.0480  0.1989  0.2229
       CO baseline=3  T+HR+FM vs T+HR    MAE_eq (improvement)  0.1156 -0.0245  0.2726     NaN
       CO baseline=3  T+HR+FM vs T+HR           direction_acc  0.0393 -0.0017  0.0823     NaN
       CO baseline=3  T+HR+FM vs T+HR chg15_MAE (improvement)  0.0504 -0.0006  0.1060     NaN
       CO baseline=3        T+FM vs T                change_r  0.1736  0.0093  0.3189     NaN
       CO baseline=3        T+FM vs T       MAE (improvement) -0.0067 -0.1464  0.1208  0.9045
       CO baseline=3        T+FM vs T    MAE_eq (improvement) -0.0028 -0.1527  0.1436     NaN
       CO baseline=3        T+FM vs T           direction_acc -0.0062 -0.0472  0.0356     NaN
       CO baseline=3        T+FM vs T chg15_MAE (improvement) -0.1946 -0.2404 -0.1526     NaN
       CO baseline=6     T+HR+FM vs T                change_r  0.2095  0.0579  0.3391     NaN
       CO baseline=6     T+HR+FM vs T       MAE (improvement)  0.0427 -0.0866  0.1681  0.5027
       CO baseline=6     T+HR+FM vs T    MAE_eq (improvement)  0.0404 -0.0889  0.1722     NaN
       CO baseline=6     T+HR+FM vs T           direction_acc -0.0366 -0.0861  0.0161     NaN
       CO baseline=6     T+HR+FM vs T chg15_MAE (improvement) -0.2030 -0.2445 -0.1639     NaN
       CO baseline=6  T+HR+FM vs T+HR                change_r  0.2106  0.0811  0.3321     NaN
       CO baseline=6  T+HR+FM vs T+HR       MAE (improvement)  0.1064 -0.0236  0.2280  0.1039
       CO baseline=6  T+HR+FM vs T+HR    MAE_eq (improvement)  0.1438  0.0119  0.2759     NaN
       CO baseline=6  T+HR+FM vs T+HR           direction_acc  0.0193 -0.0270  0.0697     NaN
       CO baseline=6  T+HR+FM vs T+HR chg15_MAE (improvement)  0.0215 -0.0308  0.0760     NaN
       CO baseline=6        T+FM vs T                change_r  0.1805  0.0145  0.3236     NaN
       CO baseline=6        T+FM vs T       MAE (improvement) -0.0095 -0.1536  0.1269  0.9325
       CO baseline=6        T+FM vs T    MAE_eq (improvement) -0.0026 -0.1441  0.1406     NaN
       CO baseline=6        T+FM vs T           direction_acc -0.0222 -0.0701  0.0264     NaN
       CO baseline=6        T+FM vs T chg15_MAE (improvement) -0.2289 -0.2751 -0.1844     NaN
CO abp_ok baseline=3  T+HR+FM vs T+HR                change_r  0.2277  0.0808  0.3738     NaN
CO abp_ok baseline=3  T+HR+FM vs T+HR       MAE (improvement)  0.0916 -0.0325  0.2174     NaN
CO abp_ok baseline=3  T+HR+FM vs T+HR    MAE_eq (improvement)  0.1355 -0.0175  0.3048     NaN
CO abp_ok baseline=3  T+HR+FM vs T+HR           direction_acc  0.0646  0.0171  0.1157     NaN
CO abp_ok baseline=3 T+HR+ABP vs T+HR                change_r  0.2487  0.1219  0.3729     NaN
CO abp_ok baseline=3 T+HR+ABP vs T+HR       MAE (improvement)  0.1271  0.0013  0.2518     NaN
CO abp_ok baseline=3 T+HR+ABP vs T+HR    MAE_eq (improvement)  0.1917  0.0470  0.3376     NaN
CO abp_ok baseline=3 T+HR+ABP vs T+HR           direction_acc  0.0999  0.0538  0.1467     NaN
        CO full-case     T+HR+FM vs T                 trend_r  0.0554  0.0198  0.0894  0.0030
        CO full-case  T+HR+FM vs T+HR                 trend_r  0.0540  0.0166  0.0899  0.0080
        CO full-case        T+FM vs T                 trend_r  0.0555  0.0205  0.0876  0.0040
```

### SCG-RHC

```
 cohort    target  contrast          metric   delta      lo     hi  p_boot
primary   CPO<0.8 B+FM vs B       AUROC_LPO -0.0615 -0.2500 0.1077  0.5077
primary    CI<2.2 B+FM vs B       AUROC_LPO  0.0839 -0.1460 0.2981  0.4598
primary    CI<1.8 B+FM vs B       AUROC_LPO  0.3217  0.0664 0.5629  0.0170
primary log(PAPi) B+FM vs B MAE improvement -0.0265 -0.0808 0.0289  0.3618
 leadII   CPO<0.8 B+FM vs B       AUROC_LPO  0.0469 -0.1217 0.2076  0.5957
 leadII    CI<2.2 B+FM vs B       AUROC_LPO  0.1032 -0.0774 0.3032  0.2689
 leadII    CI<1.8 B+FM vs B       AUROC_LPO  0.4327  0.1651 0.6474  0.0050
 leadII log(PAPi) B+FM vs B MAE improvement  0.0102 -0.0352 0.0568  0.7076
```
