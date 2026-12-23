# Model comparison (walk-forward 2018-2024, expanding window)

Skill = 1 - log-MAE / persistence log-MAE (0 = no better than 'value stays').

                     folds  mean_log_mae  std_log_mae  mean_skill  worst_skill  mean_r2_log_change
model                                                                                             
xgboost+extra            7        0.2470       0.0169      0.0123      -0.0264              0.2229
lightgbm+extra           7        0.2470       0.0171      0.0122      -0.0275              0.2237
hgb+extra                7        0.2474       0.0170      0.0109      -0.0297              0.2203
persistence              7        0.2500       0.0158      0.0000       0.0000             -0.0197
random_forest+extra      7        0.2522       0.0167     -0.0086      -0.0490              0.1923
lightgbm                 7        0.2534       0.0195     -0.0127      -0.0439              0.1842
hgb                      7        0.2534       0.0193     -0.0128      -0.0436              0.1828
xgboost                  7        0.2536       0.0194     -0.0137      -0.0449              0.1815
mlp+extra                7        0.2538       0.0177     -0.0149      -0.0496              0.1859
mlp                      7        0.2545       0.0190     -0.0173      -0.0590              0.1822
random_forest            7        0.2565       0.0191     -0.0253      -0.0580              0.1676
ridge+extra              7        0.2588       0.0192     -0.0344      -0.0556              0.1657
ridge                    7        0.2598       0.0192     -0.0386      -0.0604              0.1627

## Final test 2025-2026 (read last, never used to choose)

                     log_mae  skill_vs_persistence  r2_log_change
model                                                            
persistence           0.2291                0.0000        -0.0133
hgb                   0.2166                0.0547         0.2309
ridge                 0.2242                0.0213         0.2026
random_forest         0.2189                0.0444         0.2188
mlp                   0.2192                0.0432         0.2318
hgb+extra             0.2158                0.0581         0.2435
ridge+extra           0.2227                0.0283         0.2069
random_forest+extra   0.2180                0.0486         0.2283
mlp+extra             0.2181                0.0483         0.2235
xgboost               0.2162                0.0564         0.2357
xgboost+extra         0.2157                0.0587         0.2451
lightgbm              0.2162                0.0565         0.2355
lightgbm+extra        0.2157                0.0588         0.2455

## Rising rules (walk-forward mean; model column = which predictor ranked)

                               mean_actual_change  share_rose  share_fell  mean_excess_vs_peers
model       rule                                                                               
hgb         age_only                       0.1684      0.4471      0.2467                0.1544
            everyone_eligible             -0.0036      0.2926      0.4171                0.0000
            model                          0.2177      0.5254      0.1850                0.2206
            momentum                       0.1858      0.5194      0.1952                0.2001
hgb+extra   age_only                       0.1684      0.4471      0.2467                0.1544
            everyone_eligible             -0.0036      0.2926      0.4171                0.0000
            model                          0.2231      0.5274      0.1800                0.2262
            momentum                       0.1858      0.5194      0.1952                0.2001
persistence age_only                       0.1684      0.4471      0.2467                0.1544
            everyone_eligible             -0.0036      0.2926      0.4171                0.0000
            model                          0.0147      0.3363      0.4087                0.0590
            momentum                       0.1858      0.5194      0.1952                0.2001

## Player-cluster bootstrap on the final test

           fold     model  skill_ci_low  skill_ci_high
final_2025_2026       hgb        0.0483         0.0607
final_2025_2026 hgb+extra        0.0517         0.0646
