# Model comparison (walk-forward 2018-2024, expanding window)

Skill = 1 - log-MAE / persistence log-MAE (0 = no better than 'value stays').

                    folds  mean_log_mae  std_log_mae  mean_skill  worst_skill  mean_r2_log_change
model                                                                                            
lightgbm_mae+extra      7        0.2389       0.0166      0.0447       0.0148              0.1743
xgboost_mae+extra       7        0.2390       0.0166      0.0445       0.0143              0.1728
hgb_mae+extra           7        0.2399       0.0161      0.0409       0.0140              0.1606
hgb+extra               7        0.2474       0.0170      0.0106      -0.0291              0.2206
persistence             7        0.2500       0.0158      0.0000       0.0000             -0.0197

## Final test 2025-2026 (read last, never used to choose)

                    log_mae  skill_vs_persistence  r2_log_change
model                                                           
persistence          0.2291                0.0000        -0.0133
hgb+extra            0.2160                0.0573         0.2420
hgb_mae+extra        0.2105                0.0813         0.1570
xgboost_mae+extra    0.2094                0.0862         0.1781
lightgbm_mae+extra   0.2097                0.0848         0.1805

## Rising rules (walk-forward mean; model column = which predictor ranked)

                               mean_actual_change  share_rose  share_fell  mean_excess_vs_peers
model       rule                                                                               
hgb+extra   age_only                       0.1684      0.4471      0.2467                0.1544
            everyone_eligible             -0.0036      0.2926      0.4171                0.0000
            model                          0.2230      0.5257      0.1799                0.2260
            momentum                       0.1858      0.5194      0.1953                0.2001
persistence age_only                       0.1684      0.4471      0.2467                0.1544
            everyone_eligible             -0.0036      0.2926      0.4171                0.0000
            model                          0.0146      0.3363      0.4090                0.0588
            momentum                       0.1858      0.5194      0.1953                0.2001

## Player-cluster bootstrap on the final test

           fold         model  skill_ci_low  skill_ci_high
final_2025_2026     hgb+extra        0.0508         0.0636
final_2025_2026 hgb_mae+extra        0.0774         0.0851
