# Diagnostic Scripts Output

## scripts\diagnose_2025_flood_rainfall_window.py

```text
================================================================================
2025 FLOOD RAINFALL WINDOW DIAGNOSTIC
================================================================================

Targets:
  Malda -> 9/2025
  Murshidabad -> 8/2025

Loading WB district lookup...
[district_lookup] loading WB shapefile: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp
[district_lookup] loading DFSI.csv: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\proneness\DFSI.csv
[district_lookup] DFSI district column: Unnamed: 0
[district_lookup] DFSI score column: DFSI
[district_lookup] checking WB district -> DFSI matches ...
[district_lookup] Alipurduar -> DFSI 12.287154
[district_lookup] Bankura -> DFSI 17.319553
[district_lookup] Birbhum -> DFSI 16.588414
[district_lookup] Cooch Behar -> DFSI 17.045878
[district_lookup] Dakshin Dinajpur -> DFSI 16.243608
[district_lookup] Darjeeling -> DFSI 18.018981
[district_lookup] Hooghly -> DFSI 17.486188
[district_lookup] Howrah -> DFSI 16.963763
[district_lookup] Jalpaiguri -> DFSI 18.003036
[district_lookup] Kolkata -> DFSI 15.957336
[district_lookup] Malda -> DFSI 18.258130
[district_lookup] Murshidabad -> DFSI 18.910884
[district_lookup] Nadia -> DFSI 17.534500
[district_lookup] North 24 Parganas -> DFSI 18.770538
[district_lookup] Paschim Medinipur -> DFSI 17.869046
[district_lookup] Purba Bardhaman -> DFSI 15.321666
[district_lookup] Purba Medinipur -> DFSI 18.370426
[district_lookup] Purulia -> DFSI 13.909342
[district_lookup] South 24 Parganas -> DFSI 15.125565
[district_lookup] Uttar Dinajpur -> DFSI 14.792903
[district_lookup] ready -- 20 WB district polygons loaded.

Loading rainfall lookup...
[rainfall_lookup] preloading annual grids 2018-2024 ...
[rainfall_lookup] ready.


================================================================================
TARGET: Malda — 9/2025
================================================================================
District centroid:
  latitude  = 25.135752057197294
  longitude = 88.08761229040371

Daily observations: 153
Total June-October rainfall: 390.00 mm

MONTHLY RAINFALL
            total  max_daily  mean_daily  rainy_days
month                                               
6        0.000000   0.000000    0.000000           0
7        0.000000   0.000000    0.000000           0
8       97.984101  23.369732    3.160777          12
9      146.218874  27.539715    4.873962          19
10     145.792731  43.985153    4.702991          10

Peak rainfall month:
Month 9 = 146.22 mm

TOP 15 INDIVIDUAL RAINFALL DAYS
      date  rainfall
2025-10-05 43.985153
2025-10-01 33.552048
2025-09-11 27.539715
2025-08-30 23.369732
2025-09-18 21.030514
2025-08-18 19.207186
2025-08-23 18.300903
2025-09-13 15.636930
2025-10-31 15.628176
2025-09-16 15.069838
2025-10-03 15.062515
2025-10-09 13.537303
2025-08-24 12.273749
2025-09-15 11.679823
2025-09-10 10.642616

TOP 10 TRAILING 3-DAY WINDOWS
      date  rolling_3d
2025-10-05   65.343477
2025-10-06   52.420654
2025-10-03   51.177507
2025-09-13   46.850025
2025-10-07   46.124846
2025-09-12   41.855711
2025-09-18   38.218057
2025-09-11   38.182331
2025-10-02   36.114992
2025-08-25   33.802327

TOP 10 TRAILING 7-DAY WINDOWS
      date  rolling_7d
2025-10-06  103.598161
2025-10-07  103.598161
2025-10-05  101.458469
2025-09-16   84.853042
2025-10-09   84.052432
2025-09-17   76.328131
2025-10-08   73.078073
2025-09-18   69.818930
2025-09-15   69.783204
2025-10-10   68.989917

TOP 10 TRAILING 14-DAY WINDOWS
      date  rolling_14d
2025-09-23   129.060074
2025-09-22   122.944376
2025-10-09   120.651771
2025-10-10   120.651771
2025-10-11   120.651771
2025-10-12   120.167424
2025-10-13   120.167424
2025-10-14   120.167424
2025-09-21   119.200742
2025-09-24   118.417457

TOP 10 TRAILING 28-DAY WINDOWS
      date  rolling_28d
2025-10-07   233.142583
2025-10-06   233.142583
2025-10-05   231.002890
2025-10-08   225.531926
2025-10-09   211.529514
2025-10-10   207.856134
2025-09-18   192.932738
2025-09-19   192.852688
2025-10-11   192.219204
2025-10-12   191.608464

MODEL FEATURE WINDOW ON 2025-09-28
rainfall on day: 0.48 mm
rolling_3d:     0.48 mm
rolling_7d:     10.34 mm
rolling_14d:    71.44 mm
rolling_28d:    146.22 mm

ALL DAILY RAINFALL FOR MONTH 9
      date  rainfall  rolling_3d  rolling_7d  rolling_14d
2025-09-01  0.775935   24.145667   33.267660    79.169796
2025-09-02  6.846415    7.622349   40.114074    80.818119
2025-09-03  4.455455   12.077804   44.569529    84.233856
2025-09-04  0.000000   11.301869   43.479570    80.334829
2025-09-05  4.596648    9.052103   40.044184    82.968505
2025-09-06  0.000000    4.596648   16.674452    64.667601
2025-09-07  0.000000    4.596648   16.674452    52.393852
2025-09-08  0.000000    0.000000   15.898518    49.166177
2025-09-09  0.000000    0.000000    9.052103    49.166177
2025-09-10 10.642616   10.642616   15.239264    59.808794
2025-09-11 27.539715   38.182331   42.778979    86.258549
2025-09-12  3.673380   41.855711   41.855711    81.899895
2025-09-13 15.636930   46.850025   57.492641    74.167094
2025-09-14  0.610740   19.921050   58.103381    74.777834
2025-09-15 11.679823   27.927494   69.783204    85.681722
2025-09-16 15.069838   27.360401   84.853042    93.905145
2025-09-17  2.117705   28.867366   76.328131    91.567395
2025-09-18 21.030514   38.218057   69.818930   112.597909
2025-09-19  1.882923   25.031142   68.028473   109.884184
2025-09-20  7.042838   29.956274   59.434380   116.927021
2025-09-21  2.273721   11.199481   61.097361   119.200742
2025-09-22  3.743634   13.060193   53.161172   122.944376
2025-09-23  6.115697   12.133053   44.207032   129.060074
2025-09-24  0.000000    9.859331   42.089327   118.417457
2025-09-25  0.000000    6.115697   21.058813    90.877743
2025-09-26  0.000000    0.000000   19.175890    87.204363
2025-09-27  0.000000    0.000000   12.133053    71.567433
2025-09-28  0.484348    0.484348   10.343679    71.441040
2025-09-29  0.000000    0.484348    6.600045    59.761217
2025-09-30  0.000000    0.484348    0.484348    44.691380

STRONGEST 7-DAY WINDOW
Start: 2025-09-30
End:   2025-10-06
Total: 103.60 mm

Daily rainfall in this window:
      date  rainfall
2025-09-30  0.000000
2025-10-01 33.552048
2025-10-02  2.562944
2025-10-03 15.062515
2025-10-04  6.295808
2025-10-05 43.985153
2025-10-06  2.139693

STRONGEST 14-DAY WINDOW
Start: 2025-09-10
End:   2025-09-23
Total: 129.06 mm

Daily rainfall in this window:
      date  rainfall
2025-09-10 10.642616
2025-09-11 27.539715
2025-09-12  3.673380
2025-09-13 15.636930
2025-09-14  0.610740
2025-09-15 11.679823
2025-09-16 15.069838
2025-09-17  2.117705
2025-09-18 21.030514
2025-09-19  1.882923
2025-09-20  7.042838
2025-09-21  2.273721
2025-09-22  3.743634
2025-09-23  6.115697

STRONGEST 28-DAY WINDOW
Start: 2025-09-09
End:   2025-10-06
Total: 233.14 mm

Daily rainfall in this window:
      date  rainfall
2025-09-09  0.000000
2025-09-10 10.642616
2025-09-11 27.539715
2025-09-12  3.673380
2025-09-13 15.636930
2025-09-14  0.610740
2025-09-15 11.679823
2025-09-16 15.069838
2025-09-17  2.117705
2025-09-18 21.030514
2025-09-19  1.882923
2025-09-20  7.042838
2025-09-21  2.273721
2025-09-22  3.743634
2025-09-23  6.115697
2025-09-24  0.000000
2025-09-25  0.000000
2025-09-26  0.000000
2025-09-27  0.000000
2025-09-28  0.484348
2025-09-29  0.000000
2025-09-30  0.000000
2025-10-01 33.552048
2025-10-02  2.562944
2025-10-03 15.062515
2025-10-04  6.295808
2025-10-05 43.985153
2025-10-06  2.139693


================================================================================
TARGET: Murshidabad — 8/2025
================================================================================
District centroid:
  latitude  = 24.16161785863393
  longitude = 88.22943082760106

Daily observations: 153
Total June-October rainfall: 430.71 mm

MONTHLY RAINFALL
            total  max_daily  mean_daily  rainy_days
month                                               
6        0.000000   0.000000    0.000000           0
7        0.000000   0.000000    0.000000           0
8      167.610896  65.124580    5.406803          11
9      140.749831  40.901325    4.691661          18
10     122.354015  27.917517    3.946904          11

Peak rainfall month:
Month 8 = 167.61 mm

TOP 15 INDIVIDUAL RAINFALL DAYS
      date  rainfall
2025-08-22 65.124580
2025-09-16 40.901325
2025-10-03 27.917517
2025-08-15 27.078314
2025-10-04 21.995432
2025-08-24 20.472281
2025-10-31 19.607420
2025-08-23 16.892483
2025-10-05 16.474604
2025-10-06 15.791193
2025-09-02 15.744385
2025-08-31 15.034605
2025-09-05 13.617941
2025-09-14 12.685448
2025-08-25 11.169704

TOP 10 TRAILING 3-DAY WINDOWS
      date  rolling_3d
2025-08-24  102.489344
2025-08-23   86.357119
2025-08-22   74.417060
2025-10-05   66.387552
2025-09-16   57.800955
2025-10-06   54.261229
2025-10-04   51.298427
2025-09-17   48.712623
2025-08-25   48.534468
2025-09-18   47.857722

TOP 10 TRAILING 7-DAY WINDOWS
      date  rolling_7d
2025-08-25  122.951528
2025-08-26  122.951528
2025-08-27  117.999104
2025-08-28  113.659048
2025-08-24  111.781824
2025-10-06   92.475430
2025-08-23   91.309543
2025-10-07   90.614606
2025-10-08   83.564224
2025-10-09   83.118408

TOP 10 TRAILING 14-DAY WINDOWS
      date  rolling_14d
2025-09-02   154.466132
2025-09-03   154.463431
2025-08-25   151.840677
2025-08-26   151.840677
2025-08-27   151.840677
2025-08-28   151.840677
2025-09-04   150.123375
2025-08-24   140.670972
2025-09-01   138.721748
2025-08-31   138.721748

TOP 10 TRAILING 28-DAY WINDOWS
      date  rolling_28d
2025-09-16   245.860909
2025-09-17   244.505600
2025-09-18   243.524826
2025-09-11   207.155923
2025-09-15   204.959584
2025-09-06   202.678660
2025-09-07   202.678660
2025-09-08   202.678660
2025-09-09   202.678660
2025-09-10   202.678660

MODEL FEATURE WINDOW ON 2025-08-28
rainfall on day: 0.00 mm
rolling_3d:     0.00 mm
rolling_7d:     113.66 mm
rolling_14d:    151.84 mm
rolling_28d:    151.84 mm

ALL DAILY RAINFALL FOR MONTH 8
      date  rainfall  rolling_3d  rolling_7d  rolling_14d
2025-08-01  0.000000    0.000000    0.000000     0.000000
2025-08-02  0.000000    0.000000    0.000000     0.000000
2025-08-03  0.000000    0.000000    0.000000     0.000000
2025-08-04  0.000000    0.000000    0.000000     0.000000
2025-08-05  0.000000    0.000000    0.000000     0.000000
2025-08-06  0.000000    0.000000    0.000000     0.000000
2025-08-07  0.000000    0.000000    0.000000     0.000000
2025-08-08  0.000000    0.000000    0.000000     0.000000
2025-08-09  0.000000    0.000000    0.000000     0.000000
2025-08-10  0.000000    0.000000    0.000000     0.000000
2025-08-11  0.000000    0.000000    0.000000     0.000000
2025-08-12  0.000000    0.000000    0.000000     0.000000
2025-08-13  0.000000    0.000000    0.000000     0.000000
2025-08-14  0.000000    0.000000    0.000000     0.000000
2025-08-15 27.078314   27.078314   27.078314    27.078314
2025-08-16  1.810835   28.889149   28.889149    28.889149
2025-08-17  0.000000   28.889149   28.889149    28.889149
2025-08-18  0.000000    1.810835   28.889149    28.889149
2025-08-19  0.000000    0.000000   28.889149    28.889149
2025-08-20  4.952424    4.952424   33.841573    33.841573
2025-08-21  4.340056    9.292480   38.181629    38.181629
2025-08-22 65.124580   74.417060   76.227895   103.306209
2025-08-23 16.892483   86.357119   91.309543   120.198692
2025-08-24 20.472281  102.489344  111.781824   140.670972
2025-08-25 11.169704   48.534468  122.951528   151.840677
2025-08-26  0.000000   31.641985  122.951528   151.840677
2025-08-27  0.000000   11.169704  117.999104   151.840677
2025-08-28  0.000000    0.000000  113.659048   151.840677
2025-08-29  0.276408    0.276408   48.810876   125.038771
2025-08-30  0.459206    0.735615   32.377600   123.687143
2025-08-31 15.034605   15.770220   26.939924   138.721748

STRONGEST 7-DAY WINDOW
Start: 2025-08-19
End:   2025-08-25
Total: 122.95 mm

Daily rainfall in this window:
      date  rainfall
2025-08-19  0.000000
2025-08-20  4.952424
2025-08-21  4.340056
2025-08-22 65.124580
2025-08-23 16.892483
2025-08-24 20.472281
2025-08-25 11.169704

STRONGEST 14-DAY WINDOW
Start: 2025-08-20
End:   2025-09-02
Total: 154.47 mm

Daily rainfall in this window:
      date  rainfall
2025-08-20  4.952424
2025-08-21  4.340056
2025-08-22 65.124580
2025-08-23 16.892483
2025-08-24 20.472281
2025-08-25 11.169704
2025-08-26  0.000000
2025-08-27  0.000000
2025-08-28  0.000000
2025-08-29  0.276408
2025-08-30  0.459206
2025-08-31 15.034605
2025-09-01  0.000000
2025-09-02 15.744385

STRONGEST 28-DAY WINDOW
Start: 2025-08-20
End:   2025-09-16
Total: 245.86 mm

Daily rainfall in this window:
      date  rainfall
2025-08-20  4.952424
2025-08-21  4.340056
2025-08-22 65.124580
2025-08-23 16.892483
2025-08-24 20.472281
2025-08-25 11.169704
2025-08-26  0.000000
2025-08-27  0.000000
2025-08-28  0.000000
2025-08-29  0.276408
2025-08-30  0.459206
2025-08-31 15.034605
2025-09-01  0.000000
2025-09-02 15.744385
2025-09-03  4.949723
2025-09-04  0.000000
2025-09-05 13.617941
2025-09-06  0.755716
2025-09-07  0.000000
2025-09-08  0.000000
2025-09-09  0.000000
2025-09-10  0.000000
2025-09-11  4.477263
2025-09-12  9.793180
2025-09-13  0.000000
2025-09-14 12.685448
2025-09-15  4.214182
2025-09-16 40.901325

Wrote C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\2025_malda_rainfall_window.csv

Wrote C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\2025_murshidabad_rainfall_window.csv

================================================================================
DIAGNOSTIC COMPLETE
================================================================================
```

## scripts\diagnose_2025_nearest_neighbors.py

```text
===========================================================================
2025 FLOOD CASE NEAREST-NEIGHBOR DIAGNOSTIC
===========================================================================

Loading historical labels...
Historical rows: 700

Loading WB lookup data...
[district_lookup] loading WB shapefile: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp
[district_lookup] loading DFSI.csv: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\proneness\DFSI.csv
[district_lookup] DFSI district column: Unnamed: 0
[district_lookup] DFSI score column: DFSI
[district_lookup] checking WB district -> DFSI matches ...
[district_lookup] Alipurduar -> DFSI 12.287154
[district_lookup] Bankura -> DFSI 17.319553
[district_lookup] Birbhum -> DFSI 16.588414
[district_lookup] Cooch Behar -> DFSI 17.045878
[district_lookup] Dakshin Dinajpur -> DFSI 16.243608
[district_lookup] Darjeeling -> DFSI 18.018981
[district_lookup] Hooghly -> DFSI 17.486188
[district_lookup] Howrah -> DFSI 16.963763
[district_lookup] Jalpaiguri -> DFSI 18.003036
[district_lookup] Kolkata -> DFSI 15.957336
[district_lookup] Malda -> DFSI 18.258130
[district_lookup] Murshidabad -> DFSI 18.910884
[district_lookup] Nadia -> DFSI 17.534500
[district_lookup] North 24 Parganas -> DFSI 18.770538
[district_lookup] Paschim Medinipur -> DFSI 17.869046
[district_lookup] Purba Bardhaman -> DFSI 15.321666
[district_lookup] Purba Medinipur -> DFSI 18.370426
[district_lookup] Purulia -> DFSI 13.909342
[district_lookup] South 24 Parganas -> DFSI 15.125565
[district_lookup] Uttar Dinajpur -> DFSI 14.792903
[district_lookup] ready -- 20 WB district polygons loaded.
[rainfall_lookup] preloading annual grids 2018-2024 ...
[rainfall_lookup] ready.
[elevation_lookup] opening DEM: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\terrain\merged\east_india_dem.tif
[elevation_lookup] ready -- coverage lat 21.00-28.00, lon 85.00-90.00

Building independent 2025 holdout...

2025 rows: 100
2025 positive rows: 2

2025 positive cases:
   district  month  flood_fraction
      Malda      9        0.052673
Murshidabad      8        0.040322


===========================================================================
TARGET: Malda 2025 month 9
===========================================================================

2025 feature values:
month            9.00000
elevation       30.00000
dfsi_score      18.25813
rain_lag_t1      0.00000
rain_lag_t3      0.00000
rain_lag_t7      2.27000
rain_sum_3d      0.48000
rain_sum_7d     10.34000
rain_sum_14d    71.44000

Nearest historical 1 rows:
 year  month          district  elevation  dfsi_score  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d  flood  distance
 2022      9       Murshidabad       22.0   18.910884         0.00         0.00         0.00         5.31         6.97         58.69      1  0.743202
 2022      8             Malda       30.0   18.258130         0.00         0.00         3.32         0.30        15.77         30.05      1  1.096789
 2019      8             Nadia       13.0   17.534500         0.14        17.44         5.34        12.30        30.91        114.94      1  3.003698
 2022      8   Purba Medinipur        4.0   18.370426         0.15        24.85         7.33         7.38        48.00        185.71      1  3.705297
 2019      8           Bankura       99.0   17.319553         9.09        17.58         0.00        20.54        56.48        107.91      1  4.142530
 2019      8           Hooghly       14.0   17.486188         0.53        27.02        10.90        16.73        53.12        130.06      1  4.261784
 2020      6             Malda       30.0   18.258130         2.75         1.50         3.69        21.88        56.23        224.00      1  4.399070
 2022      8 South 24 Parganas        9.0   15.125565         0.00         3.46         2.83         1.35       102.38        172.80      1  4.603311
 2019      8   Purba Medinipur        4.0   18.370426         5.10         4.00         0.00        32.63        94.71        342.81      1  4.875587
 2019      9   Purba Bardhaman       46.0   15.321666        13.62         7.80         0.00        45.33        87.83         87.83      1  4.961252

Nearest historical 0 rows:
 year  month          district  elevation  dfsi_score  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d  flood  distance
 2023      9 Paschim Medinipur       27.0   17.869046         0.87         0.99         0.39         4.19         9.78         69.10      0  0.524345
 2022      9   Purba Medinipur        4.0   18.370426         0.00         0.00         2.83         0.00         4.19         27.91      0  0.536217
 2021      9             Malda       30.0   18.258130         0.00         0.00         0.00         5.24        11.31         17.00      0  0.576165
 2022      9             Malda       30.0   18.258130         0.46         0.21         0.00         0.76         1.43         11.89      0  0.645293
 2021      9       Murshidabad       22.0   18.910884         0.00         0.00         0.00         4.90        19.16         73.06      0  0.726953
 2018      9       Murshidabad       22.0   18.910884         0.00         0.00         6.42         2.60         8.95         27.71      0  0.956228
 2018      9             Malda       30.0   18.258130         0.00         0.00        12.74         0.00         1.50         17.25      0  0.974985
 2019      8             Malda       30.0   18.258130         1.15         2.35         3.08         1.15        20.90         50.38      0  1.202810
 2022      9             Nadia       13.0   17.534500         4.66         0.57         1.81         6.73        16.62         34.80      0  1.213851
 2020     10   Purba Medinipur        4.0   18.370426         0.00         0.00         0.00         0.00         7.32         37.31      0  1.227099

Closest historical positive:
Year       : 2022
Month      : 9
District   : Murshidabad
Distance   : 0.7432

Closest historical negative:
Year       : 2023
Month      : 9
District   : Paschim Medinipur
Distance   : 0.5243

Feature-by-feature comparison:
     feature  2025_value  nearest_positive  nearest_negative  diff_vs_positive  diff_vs_negative
       month     9.00000          9.000000          9.000000          0.000000          0.000000
   elevation    30.00000         22.000000         27.000000          8.000000          3.000000
  dfsi_score    18.25813         18.910884         17.869046         -0.652754          0.389084
 rain_lag_t1     0.00000          0.000000          0.870000          0.000000         -0.870000
 rain_lag_t3     0.00000          0.000000          0.990000          0.000000         -0.990000
 rain_lag_t7     2.27000          0.000000          0.390000          2.270000          1.880000
 rain_sum_3d     0.48000          5.310000          4.190000         -4.830000         -3.710000
 rain_sum_7d    10.34000          6.970000          9.780000          3.370000          0.560000
rain_sum_14d    71.44000         58.690000         69.100000         12.750000          2.340000


===========================================================================
TARGET: Murshidabad 2025 month 8
===========================================================================

2025 feature values:
month             8.000000
elevation        22.000000
dfsi_score       18.910884
rain_lag_t1       0.000000
rain_lag_t3      11.170000
rain_lag_t7       4.340000
rain_sum_3d       0.000000
rain_sum_7d     113.660000
rain_sum_14d    151.840000

Nearest historical 1 rows:
 year  month          district  elevation  dfsi_score  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d  flood  distance
 2022      8   Purba Medinipur        4.0   18.370426         0.15        24.85         7.33         7.38        48.00        185.71      1  2.378811
 2019      8             Nadia       13.0   17.534500         0.14        17.44         5.34        12.30        30.91        114.94      1  2.700190
 2022      8             Malda       30.0   18.258130         0.00         0.00         3.32         0.30        15.77         30.05      1  2.997232
 2022      8 South 24 Parganas        9.0   15.125565         0.00         3.46         2.83         1.35       102.38        172.80      1  3.042683
 2019      8           Hooghly       14.0   17.486188         0.53        27.02        10.90        16.73        53.12        130.06      1  3.230661
 2019      8   Purba Medinipur        4.0   18.370426         5.10         4.00         0.00        32.63        94.71        342.81      1  3.364171
 2022      9       Murshidabad       22.0   18.910884         0.00         0.00         0.00         5.31         6.97         58.69      1  3.477616
 2019      7             Malda       30.0   18.258130        16.52        21.25         0.00        30.02       116.37        176.95      1  3.514911
 2019      8            Howrah        5.0   16.963763         1.03        16.75         0.82        21.76        80.24        301.02      1  3.535884
 2019      8           Bankura       99.0   17.319553         9.09        17.58         0.00        20.54        56.48        107.91      1  3.566625

Nearest historical 0 rows:
 year  month          district  elevation  dfsi_score  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d  flood  distance
 2019      8        Jalpaiguri       93.0   18.003036         0.00         4.46         2.92         0.00        73.65        164.66      0  1.713058
 2022      8 North 24 Parganas        0.0   18.770538         0.00         1.54         0.92         7.77        57.89        137.38      0  1.723704
 2022      8       Murshidabad       22.0   18.910884         0.00         1.55         3.03         0.00        52.18         73.81      0  1.796344
 2018      8             Malda       30.0   18.258130         0.37        20.67         7.79         2.77        79.11         97.90      0  1.901042
 2023      8 Paschim Medinipur       27.0   17.869046         0.00        19.40         1.16         4.44        80.02        120.58      0  1.901657
 2018      8 North 24 Parganas        0.0   18.770538         0.27         8.49        11.17         7.58        44.63         96.16      0  1.972093
 2023      8       Murshidabad       22.0   18.910884         1.53        11.00         0.00        48.84        86.16         96.13      0  2.008104
 2023      9   Purba Medinipur        4.0   18.370426         0.00        12.43        20.92         0.85        85.46        154.39      0  2.314160
 2019      8       Murshidabad       22.0   18.910884         0.00         5.73         0.13         0.99        10.36         50.82      0  2.393436
 2020      7   Purba Medinipur        4.0   18.370426         0.00         2.43         3.17        21.00        89.55        137.39      0  2.400304

Closest historical positive:
Year       : 2022
Month      : 8
District   : Purba Medinipur
Distance   : 2.3788

Closest historical negative:
Year       : 2019
Month      : 8
District   : Jalpaiguri
Distance   : 1.7131

Feature-by-feature comparison:
     feature  2025_value  nearest_positive  nearest_negative  diff_vs_positive  diff_vs_negative
       month    8.000000          8.000000          8.000000          0.000000          0.000000
   elevation   22.000000          4.000000         93.000000         18.000000        -71.000000
  dfsi_score   18.910884         18.370426         18.003036          0.540458          0.907848
 rain_lag_t1    0.000000          0.150000          0.000000         -0.150000          0.000000
 rain_lag_t3   11.170000         24.850000          4.460000        -13.680000          6.710000
 rain_lag_t7    4.340000          7.330000          2.920000         -2.990000          1.420000
 rain_sum_3d    0.000000          7.380000          0.000000         -7.380000          0.000000
 rain_sum_7d  113.660000         48.000000         73.650000         65.660000         40.010000
rain_sum_14d  151.840000        185.710000        164.660000        -33.870000        -12.820000


===========================================================================
OVERALL DISTANCE COMPARISON
===========================================================================
target_district  target_month  flood_fraction  nearest_positive_year  nearest_positive_month nearest_positive_district  nearest_positive_distance  nearest_negative_year  nearest_negative_month nearest_negative_district  nearest_negative_distance
          Malda             9        0.052673                   2022                       9               Murshidabad                   0.743202                   2023                       9         Paschim Medinipur                   0.524345
    Murshidabad             8        0.040322                   2022                       8           Purba Medinipur                   2.378811                   2019                       8                Jalpaiguri                   1.713058

Wrote C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\2025_nearest_neighbor_diagnostic.csv

--- STDERR ---
C:\Users\sanja\AppData\Roaming\Python\Python312\site-packages\sklearn\base.py:493: UserWarning: X does not have valid feature names, but StandardScaler was fitted with feature names
  warnings.warn(
C:\Users\sanja\AppData\Roaming\Python\Python312\site-packages\sklearn\base.py:493: UserWarning: X does not have valid feature names, but StandardScaler was fitted with feature names
  warnings.warn(
C:\Users\sanja\AppData\Roaming\Python\Python312\site-packages\sklearn\base.py:493: UserWarning: X does not have valid feature names, but StandardScaler was fitted with feature names
  warnings.warn(
C:\Users\sanja\AppData\Roaming\Python\Python312\site-packages\sklearn\base.py:493: UserWarning: X does not have valid feature names, but StandardScaler was fitted with feature names
  warnings.warn(
```

## scripts\diagnose_2025_positives.py

```text
Loading 2018-2024 training labels ...
Training rows: 700
Training positive rows: 27
Training negative rows: 673
[district_lookup] loading WB shapefile: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp
[district_lookup] loading DFSI.csv: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\proneness\DFSI.csv
[district_lookup] DFSI district column: Unnamed: 0
[district_lookup] DFSI score column: DFSI
[district_lookup] checking WB district -> DFSI matches ...
[district_lookup] Alipurduar -> DFSI 12.287154
[district_lookup] Bankura -> DFSI 17.319553
[district_lookup] Birbhum -> DFSI 16.588414
[district_lookup] Cooch Behar -> DFSI 17.045878
[district_lookup] Dakshin Dinajpur -> DFSI 16.243608
[district_lookup] Darjeeling -> DFSI 18.018981
[district_lookup] Hooghly -> DFSI 17.486188
[district_lookup] Howrah -> DFSI 16.963763
[district_lookup] Jalpaiguri -> DFSI 18.003036
[district_lookup] Kolkata -> DFSI 15.957336
[district_lookup] Malda -> DFSI 18.258130
[district_lookup] Murshidabad -> DFSI 18.910884
[district_lookup] Nadia -> DFSI 17.534500
[district_lookup] North 24 Parganas -> DFSI 18.770538
[district_lookup] Paschim Medinipur -> DFSI 17.869046
[district_lookup] Purba Bardhaman -> DFSI 15.321666
[district_lookup] Purba Medinipur -> DFSI 18.370426
[district_lookup] Purulia -> DFSI 13.909342
[district_lookup] South 24 Parganas -> DFSI 15.125565
[district_lookup] Uttar Dinajpur -> DFSI 14.792903
[district_lookup] ready -- 20 WB district polygons loaded.

======================================================================
2018-2024 TRAINING POSITIVE FEATURE SUMMARY
======================================================================
         district  year  month  district_enc  year  month  elevation  dfsi_score  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d
          Bankura  2019      8             1  2019      8       99.0   17.319553         9.09        17.58         0.00        20.54        56.48        107.91
          Birbhum  2019      7             2  2019      7       47.0   16.588414         0.38        90.38         0.00         7.20        97.97         98.26
 Dakshin Dinajpur  2019      7             4  2019      7       33.0   16.243608        15.46         3.51         0.00        29.57        98.60        163.69
          Hooghly  2019      8             6  2019      8       14.0   17.486188         0.53        27.02        10.90        16.73        53.12        130.06
           Howrah  2019      8             7  2019      8        5.0   16.963763         1.03        16.75         0.82        21.76        80.24        301.02
          Kolkata  2019      9             9  2019      9       15.0   15.957336        43.42        18.19         0.45        50.65        69.13        103.87
            Malda  2019      7            10  2019      7       30.0   18.258130        16.52        21.25         0.00        30.02       116.37        176.95
      Murshidabad  2019      7            11  2019      7       22.0   18.910884         2.64        55.60         0.00         8.78        82.42         90.44
            Nadia  2019      8            12  2019      8       13.0   17.534500         0.14        17.44         5.34        12.30        30.91        114.94
Paschim Medinipur  2019      8            14  2019      8       27.0   17.869046         8.98         3.56         0.00        86.05       137.83        270.15
  Purba Bardhaman  2019      9            15  2019      9       46.0   15.321666        13.62         7.80         0.00        45.33        87.83         87.83
  Purba Medinipur  2019      8            16  2019      8        4.0   18.370426         5.10         4.00         0.00        32.63        94.71        342.81
South 24 Parganas  2019      8            18  2019      8        9.0   15.125565         6.20         7.42         2.17        20.83        74.64        229.02
          Birbhum  2020      7             2  2020      7       47.0   16.588414         0.00         0.00        88.51         0.00       121.79        273.92
          Hooghly  2020      8             6  2020      8       14.0   17.486188        48.02         5.76        24.09        62.36       137.80        245.20
            Malda  2020      6            10  2020      6       30.0   18.258130         2.75         1.50         3.69        21.88        56.23        224.00
      Murshidabad  2020      7            11  2020      7       22.0   18.910884         3.50        13.05        75.98         3.50        74.14        187.14
            Nadia  2020      7            12  2020      7       13.0   17.534500         0.00        16.48        42.36         9.60        88.67        155.11
Paschim Medinipur  2020      8            14  2020      8       27.0   17.869046        12.51         3.60        22.70        94.53       145.44        321.33
North 24 Parganas  2021      7            13  2021      7        0.0   18.770538        20.10         2.11         2.42        80.65       149.19        259.67
South 24 Parganas  2021      7            18  2021      7        9.0   15.125565        20.34         3.20         1.93       101.38       174.42        287.67
            Malda  2022      8            10  2022      8       30.0   18.258130         0.00         0.00         3.32         0.30        15.77         30.05
      Murshidabad  2022      9            11  2022      9       22.0   18.910884         0.00         0.00         0.00         5.31         6.97         58.69
  Purba Medinipur  2022      8            16  2022      8        4.0   18.370426         0.15        24.85         7.33         7.38        48.00        185.71
South 24 Parganas  2022      8            18  2022      8        9.0   15.125565         0.00         3.46         2.83         1.35       102.38        172.80
North 24 Parganas  2024      8            13  2024      8        0.0   18.770538        40.49        11.47         2.99        66.22       129.17        177.83
South 24 Parganas  2024      8            18  2024      8        9.0   15.125565        52.64        30.37        10.81        94.73       186.76        250.35

======================================================================
2018-2024 POSITIVE FEATURE STATISTICS
======================================================================
              count         mean        std          min          25%        50%          75%          max
district_enc   27.0    11.000000   5.091471     1.000000     8.000000    11.0000    14.500000    18.000000
year           27.0  2020.185185   1.545142  2019.000000  2019.000000  2020.0000  2021.000000  2024.000000
month          27.0     7.703704   0.724028     6.000000     7.000000     8.0000     8.000000     9.000000
elevation      27.0    22.222222  20.603087     0.000000     9.000000    15.0000    30.000000    99.000000
dfsi_score     27.0    17.298276   1.313446    15.125565    16.416011    17.5345    18.314278    18.910884
rain_lag_t1    27.0    11.985556  15.993583     0.000000     0.265000     5.1000    15.990000    52.640000
rain_lag_t3    27.0    15.050000  19.509251     0.000000     3.485000     7.8000    17.885000    90.380000
rain_lag_t7    27.0    11.431111  22.654201     0.000000     0.000000     2.4200     9.070000    88.510000
rain_sum_3d    27.0    34.502963  32.960262     0.000000     8.080000    21.7600    56.505000   101.380000
rain_sum_7d    27.0    93.221481  45.267532     6.970000    62.805000    88.6700   125.480000   186.760000
rain_sum_14d   27.0   186.904444  84.902793    30.050000   111.425000   177.8300   255.010000   342.810000

======================================================================
DFSI SCORE CHECK
======================================================================
Unique DFSI values in all training rows:
[12.287153516516195, 13.90934183977769, 14.792902568137231, 15.125565011678852, 15.321666311237394, 15.957336198809111, 16.243608173190268, 16.588413943958574, 16.963762846672328, 17.04587802487752, 17.31955291994364, 17.48618759234521, 17.534500094496988, 17.869045637008952, 18.00303602720487, 18.01898148587533, 18.258130027039368, 18.37042594956264, 18.77053767455695, 18.910883771379428]

Unique DFSI values in positive training rows:
[15.125565011678852, 15.321666311237394, 15.957336198809111, 16.243608173190268, 16.588413943958574, 16.963762846672328, 17.31955291994364, 17.48618759234521, 17.534500094496988, 17.869045637008952, 18.258130027039368, 18.37042594956264, 18.77053767455695, 18.910883771379428]

DFSI statistics:
count    700.000000
mean      16.738845
std        1.690939
min       12.287154
25%       15.798419
50%       17.182715
75%       18.007022
max       18.910884

======================================================================
2025 ACTUAL POSITIVE CASES
======================================================================
 district_enc  year  month  district_enc  year  month  elevation  dfsi_score  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d
           10  2025      9            10  2025      9       30.0         0.0          0.0         0.00         2.27         0.48        10.34         71.44
           11  2025      8            11  2025      8       22.0         0.0          0.0        11.17         4.34         0.00       113.66        151.84

======================================================================
2025 POSITIVES VS 2018-2024 POSITIVE RANGES
======================================================================

2025 CASE: district_enc=10.0, month=9.0
district_enc   :      10.00 | train range [1.00, 18.00] | INSIDE training positive range
year           :    2025.00 | train range [2019.00, 2024.00] | ABOVE training positive range
month          :       9.00 | train range [6.00, 9.00] | INSIDE training positive range
elevation      :      30.00 | train range [0.00, 99.00] | INSIDE training positive range
dfsi_score     :       0.00 | train range [15.13, 18.91] | BELOW training positive range
rain_lag_t1    :       0.00 | train range [0.00, 52.64] | INSIDE training positive range
rain_lag_t3    :       0.00 | train range [0.00, 90.38] | INSIDE training positive range
rain_lag_t7    :       2.27 | train range [0.00, 88.51] | INSIDE training positive range
rain_sum_3d    :       0.48 | train range [0.00, 101.38] | INSIDE training positive range
rain_sum_7d    :      10.34 | train range [6.97, 186.76] | INSIDE training positive range
rain_sum_14d   :      71.44 | train range [30.05, 342.81] | INSIDE training positive range

2025 CASE: district_enc=11.0, month=8.0
district_enc   :      11.00 | train range [1.00, 18.00] | INSIDE training positive range
year           :    2025.00 | train range [2019.00, 2024.00] | ABOVE training positive range
month          :       8.00 | train range [6.00, 9.00] | INSIDE training positive range
elevation      :      22.00 | train range [0.00, 99.00] | INSIDE training positive range
dfsi_score     :       0.00 | train range [15.13, 18.91] | BELOW training positive range
rain_lag_t1    :       0.00 | train range [0.00, 52.64] | INSIDE training positive range
rain_lag_t3    :      11.17 | train range [0.00, 90.38] | INSIDE training positive range
rain_lag_t7    :       4.34 | train range [0.00, 88.51] | INSIDE training positive range
rain_sum_3d    :       0.00 | train range [0.00, 101.38] | INSIDE training positive range
rain_sum_7d    :     113.66 | train range [6.97, 186.76] | INSIDE training positive range
rain_sum_14d   :     151.84 | train range [30.05, 342.81] | INSIDE training positive range

======================================================================
2025 POSITIVE PERCENTILE POSITION
======================================================================

2025 CASE: district_enc=10.0, month=9.0
district_enc   :      10.00 ->   40.7 percentile
year           :    2025.00 ->  100.0 percentile
month          :       9.00 ->  100.0 percentile
elevation      :      30.00 ->   81.5 percentile
dfsi_score     :       0.00 ->    0.0 percentile
rain_lag_t1    :       0.00 ->   18.5 percentile
rain_lag_t3    :       0.00 ->   11.1 percentile
rain_lag_t7    :       2.27 ->   48.1 percentile
rain_sum_3d    :       0.48 ->    7.4 percentile
rain_sum_7d    :      10.34 ->    3.7 percentile
rain_sum_14d   :      71.44 ->    7.4 percentile

2025 CASE: district_enc=11.0, month=8.0
district_enc   :      11.00 ->   51.9 percentile
year           :    2025.00 ->  100.0 percentile
month          :       8.00 ->   88.9 percentile
elevation      :      22.00 ->   63.0 percentile
dfsi_score     :       0.00 ->    0.0 percentile
rain_lag_t1    :       0.00 ->   18.5 percentile
rain_lag_t3    :      11.17 ->   51.9 percentile
rain_lag_t7    :       4.34 ->   66.7 percentile
rain_sum_3d    :       0.00 ->    3.7 percentile
rain_sum_7d    :     113.66 ->   66.7 percentile
rain_sum_14d   :     151.84 ->   33.3 percentile

======================================================================
2025 POSITIVES VS ALL 2018-2024 TRAINING DATA
======================================================================

2025 CASE: district_enc=10.0, month=9.0
district_enc   :      10.00 | all-train range [0.00, 19.00] | INSIDE ALL training data
year           :    2025.00 | all-train range [2018.00, 2024.00] | ABOVE ALL training data
month          :       9.00 | all-train range [6.00, 10.00] | INSIDE ALL training data
elevation      :      30.00 | all-train range [0.00, 1623.00] | INSIDE ALL training data
dfsi_score     :       0.00 | all-train range [12.29, 18.91] | BELOW ALL training data
rain_lag_t1    :       0.00 | all-train range [0.00, 123.20] | INSIDE ALL training data
rain_lag_t3    :       0.00 | all-train range [0.00, 160.34] | INSIDE ALL training data
rain_lag_t7    :       2.27 | all-train range [0.00, 199.50] | INSIDE ALL training data
rain_sum_3d    :       0.48 | all-train range [0.00, 393.28] | INSIDE ALL training data
rain_sum_7d    :      10.34 | all-train range [0.00, 575.76] | INSIDE ALL training data
rain_sum_14d   :      71.44 | all-train range [0.00, 958.09] | INSIDE ALL training data

2025 CASE: district_enc=11.0, month=8.0
district_enc   :      11.00 | all-train range [0.00, 19.00] | INSIDE ALL training data
year           :    2025.00 | all-train range [2018.00, 2024.00] | ABOVE ALL training data
month          :       8.00 | all-train range [6.00, 10.00] | INSIDE ALL training data
elevation      :      22.00 | all-train range [0.00, 1623.00] | INSIDE ALL training data
dfsi_score     :       0.00 | all-train range [12.29, 18.91] | BELOW ALL training data
rain_lag_t1    :       0.00 | all-train range [0.00, 123.20] | INSIDE ALL training data
rain_lag_t3    :      11.17 | all-train range [0.00, 160.34] | INSIDE ALL training data
rain_lag_t7    :       4.34 | all-train range [0.00, 199.50] | INSIDE ALL training data
rain_sum_3d    :       0.00 | all-train range [0.00, 393.28] | INSIDE ALL training data
rain_sum_7d    :     113.66 | all-train range [0.00, 575.76] | INSIDE ALL training data
rain_sum_14d   :     151.84 | all-train range [0.00, 958.09] | INSIDE ALL training data

======================================================================
DIAGNOSTIC SUMMARY
======================================================================
Training positive cases: 27
2025 actual positive cases: 2

This diagnostic does NOT modify the model.
It only checks whether the 2025 flood cases look similar to historical positive training cases.

Next step: inspect the output before changing the Random Forest or prediction threshold.
```

## scripts\diagnose_district_flood_coverage.py

```text

================================================================================
DISTRICT-LEVEL FLOOD COVERAGE DIAGNOSTIC
================================================================================
READ-ONLY ANALYSIS
No flood raster, label, model, configuration, threshold, or 2025 holdout will be modified.

Project root: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model
Boundary file: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp
Flood directory: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent

Current label threshold: 2.00%

================================================================================
LOADING WEST BENGAL DISTRICTS
================================================================================
District column: district
Total polygons: 20

  Alipurduar
  Bankura
  Purba Bardhaman
  Birbhum
  Dakshin Dinajpur
  Darjeeling
  Howrah
  Hooghly
  Jalpaiguri
  Cooch Behar
  Kolkata
  Malda
  Murshidabad
  Nadia
  North 24 Parganas
  Paschim Medinipur
  Purba Medinipur
  Purulia
  South 24 Parganas
  Uttar Dinajpur

================================================================================
CRS CHECK
================================================================================
District CRS: EPSG:4326
District CRS already matches the flood rasters.

================================================================================
PROCESSING 2018
================================================================================
Raster CRS: EPSG:4326
Raster size: 4565 x 6363

Alipurduar                      0.243% negative
Bankura                         0.320% negative
Purba Bardhaman                 0.358% negative
Birbhum                         0.161% negative
Dakshin Dinajpur                0.532% negative
Darjeeling                      0.061% negative
Howrah                          0.484% negative
Hooghly                         0.951% negative
Jalpaiguri                      0.619% negative
Cooch Behar                     0.503% negative
Kolkata                         0.879% negative
Malda                           1.907% negative
Murshidabad                     0.785% negative
Nadia                           0.671% negative
North 24 Parganas               0.261% negative
Paschim Medinipur               0.862% negative
Purba Medinipur                 0.895% negative
Purulia                         0.059% negative
South 24 Parganas               0.278% negative
Uttar Dinajpur                  1.909% negative

================================================================================
PROCESSING 2019
================================================================================
Raster CRS: EPSG:4326
Raster size: 4565 x 6363

Alipurduar                      0.339% negative
Bankura                         3.737% POSITIVE
Purba Bardhaman                10.695% POSITIVE
Birbhum                         9.315% POSITIVE
Dakshin Dinajpur                6.795% POSITIVE
Darjeeling                      0.099% negative
Howrah                          8.064% POSITIVE
Hooghly                        14.426% POSITIVE
Jalpaiguri                      1.039% negative
Cooch Behar                     0.698% negative
Kolkata                         4.320% POSITIVE
Malda                           4.512% POSITIVE
Murshidabad                     9.452% POSITIVE
Nadia                           4.262% POSITIVE
North 24 Parganas               0.954% negative
Paschim Medinipur               7.182% POSITIVE
Purba Medinipur                11.315% POSITIVE
Purulia                         0.159% negative
South 24 Parganas               8.596% POSITIVE
Uttar Dinajpur                  1.660% negative

================================================================================
PROCESSING 2020
================================================================================
Raster CRS: EPSG:4326
Raster size: 4565 x 6363

Alipurduar                      0.331% negative
Bankura                         0.936% negative
Purba Bardhaman                 1.378% negative
Birbhum                         2.257% POSITIVE
Dakshin Dinajpur                0.806% negative
Darjeeling                      0.064% negative
Howrah                          0.674% negative
Hooghly                         2.765% POSITIVE
Jalpaiguri                      0.904% negative
Cooch Behar                     1.398% negative
Kolkata                         1.086% negative
Malda                           4.290% POSITIVE
Murshidabad                     5.869% POSITIVE
Nadia                           3.347% POSITIVE
North 24 Parganas               1.067% negative
Paschim Medinipur               3.145% POSITIVE
Purba Medinipur                 1.774% negative
Purulia                         0.150% negative
South 24 Parganas               0.632% negative
Uttar Dinajpur                  0.753% negative

================================================================================
PROCESSING 2021
================================================================================
Raster CRS: EPSG:4326
Raster size: 4565 x 6363

Alipurduar                      0.406% negative
Bankura                         0.131% negative
Purba Bardhaman                 0.007% negative
Birbhum                         0.000% negative
Dakshin Dinajpur                0.005% negative
Darjeeling                      0.000% negative
Howrah                          0.000% negative
Hooghly                         0.000% negative
Jalpaiguri                      0.000% negative
Cooch Behar                     0.858% negative
Kolkata                         0.000% negative
Malda                           0.000% negative
Murshidabad                     0.000% negative
Nadia                           0.361% negative
North 24 Parganas               2.891% POSITIVE
Paschim Medinipur               0.001% negative
Purba Medinipur                 0.000% negative
Purulia                         0.227% negative
South 24 Parganas               3.564% POSITIVE
Uttar Dinajpur                  0.000% negative

================================================================================
PROCESSING 2022
================================================================================
Raster CRS: EPSG:4326
Raster size: 4565 x 6363

Alipurduar                      0.134% negative
Bankura                         0.254% negative
Purba Bardhaman                 0.897% negative
Birbhum                         0.406% negative
Dakshin Dinajpur                1.891% negative
Darjeeling                      0.042% negative
Howrah                          0.488% negative
Hooghly                         1.234% negative
Jalpaiguri                      0.219% negative
Cooch Behar                     0.141% negative
Kolkata                         0.545% negative
Malda                           2.323% POSITIVE
Murshidabad                     2.222% POSITIVE
Nadia                           0.922% negative
North 24 Parganas               1.627% negative
Paschim Medinipur               1.574% negative
Purba Medinipur                 3.767% POSITIVE
Purulia                         0.130% negative
South 24 Parganas               3.512% POSITIVE
Uttar Dinajpur                  0.489% negative

================================================================================
PROCESSING 2023
================================================================================
Raster CRS: EPSG:4326
Raster size: 4565 x 6363

Alipurduar                      0.448% negative
Bankura                         0.162% negative
Purba Bardhaman                 0.026% negative
Birbhum                         0.000% negative
Dakshin Dinajpur                0.001% negative
Darjeeling                      0.000% negative
Howrah                          0.000% negative
Hooghly                         0.000% negative
Jalpaiguri                      0.000% negative
Cooch Behar                     0.806% negative
Kolkata                         0.000% negative
Malda                           0.000% negative
Murshidabad                     0.000% negative
Nadia                           0.339% negative
North 24 Parganas               0.512% negative
Paschim Medinipur               0.002% negative
Purba Medinipur                 0.000% negative
Purulia                         0.230% negative
South 24 Parganas               0.248% negative
Uttar Dinajpur                  0.000% negative

================================================================================
PROCESSING 2024
================================================================================
Raster CRS: EPSG:4326
Raster size: 4565 x 6363

Alipurduar                      0.360% negative
Bankura                         0.119% negative
Purba Bardhaman                 0.006% negative
Birbhum                         0.000% negative
Dakshin Dinajpur                0.005% negative
Darjeeling                      0.000% negative
Howrah                          0.000% negative
Hooghly                         0.000% negative
Jalpaiguri                      0.000% negative
Cooch Behar                     0.926% negative
Kolkata                         0.000% negative
Malda                           0.000% negative
Murshidabad                     0.000% negative
Nadia                           0.749% negative
North 24 Parganas               2.262% POSITIVE
Paschim Medinipur               0.013% negative
Purba Medinipur                 0.000% negative
Purulia                         0.111% negative
South 24 Parganas               2.629% POSITIVE
Uttar Dinajpur                  0.000% negative

================================================================================
PROCESSING 2025
================================================================================
Raster CRS: EPSG:4326
Raster size: 4565 x 6363

Alipurduar                      0.175% negative
Bankura                         0.502% negative
Purba Bardhaman                 1.234% negative
Birbhum                         0.782% negative
Dakshin Dinajpur                1.184% negative
Darjeeling                      0.047% negative
Howrah                          1.434% negative
Hooghly                         1.936% negative
Jalpaiguri                      0.909% negative
Cooch Behar                     0.732% negative
Kolkata                         0.935% negative
Malda                           5.267% POSITIVE
Murshidabad                     4.032% POSITIVE
Nadia                           1.702% negative
North 24 Parganas               0.725% negative
Paschim Medinipur               1.638% negative
Purba Medinipur                 1.954% negative
Purulia                         0.140% negative
South 24 Parganas               0.302% negative
Uttar Dinajpur                  1.974% negative

================================================================================
DISTRICT FLOOD COVERAGE SUMMARY
================================================================================
 year  districts  positive_at_2pct  negative_at_2pct  min_flood_fraction  median_flood_fraction  mean_flood_fraction  max_flood_fraction
 2018         20                 0                20            0.000586               0.005175             0.006368            0.019094
 2019         20                13                 7            0.000985               0.044157             0.053809            0.144259
 2020         20                 6                14            0.000642               0.010766             0.016813            0.058695
 2021         20                 2                18            0.000000               0.000006             0.004225            0.035641
 2022         20                 4                16            0.000420               0.007212             0.011408            0.037667
 2023         20                 0                20            0.000000               0.000006             0.001387            0.008064
 2024         20                 2                18            0.000000               0.000023             0.003590            0.026287
 2025         20                 2                18            0.000466               0.010597             0.013803            0.052673

================================================================================
DISTRICTS CLOSE TO THE 2% THRESHOLD
================================================================================
 year          district  flood_percentage  threshold_2pct_positive
 2025    Uttar Dinajpur            1.9740                    False
 2025   Purba Medinipur            1.9541                    False
 2025           Hooghly            1.9365                    False
 2018    Uttar Dinajpur            1.9094                    False
 2018             Malda            1.9071                    False
 2022  Dakshin Dinajpur            1.8907                    False
 2022       Murshidabad            2.2219                     True
 2020   Purba Medinipur            1.7735                    False
 2020           Birbhum            2.2567                     True
 2024 North 24 Parganas            2.2619                     True
 2025             Nadia            1.7020                    False
 2022             Malda            2.3230                     True
 2019    Uttar Dinajpur            1.6603                    False
 2025 Paschim Medinipur            1.6381                    False
 2022 North 24 Parganas            1.6271                    False
 2022 Paschim Medinipur            1.5736                    False
 2025            Howrah            1.4341                    False
 2020       Cooch Behar            1.3980                    False
 2020   Purba Bardhaman            1.3776                    False
 2024 South 24 Parganas            2.6287                     True
 2020           Hooghly            2.7648                     True
 2022           Hooghly            1.2344                    False
 2025   Purba Bardhaman            1.2342                    False
 2025  Dakshin Dinajpur            1.1844                    False
 2021 North 24 Parganas            2.8907                     True
 2020           Kolkata            1.0864                    False
 2020 North 24 Parganas            1.0667                    False
 2019        Jalpaiguri            1.0393                    False
 2019 North 24 Parganas            0.9542                    False
 2018           Hooghly            0.9505                    False

================================================================================
HIGHEST-FLOOD-COVERAGE DISTRICTS BY YEAR
================================================================================

2018:
  Uttar Dinajpur               1.9094%
  Malda                        1.9071%
  Hooghly                      0.9505%
  Purba Medinipur              0.8947%
  Kolkata                      0.8787%

2019:
  Hooghly                      14.4259%
  Purba Medinipur              11.3146%
  Purba Bardhaman              10.6953%
  Murshidabad                  9.4517%
  Birbhum                      9.3151%

2020:
  Murshidabad                  5.8695%
  Malda                        4.2903%
  Nadia                        3.3470%
  Paschim Medinipur            3.1454%
  Hooghly                      2.7648%

2021:
  South 24 Parganas            3.5641%
  North 24 Parganas            2.8907%
  Cooch Behar                  0.8577%
  Alipurduar                   0.4062%
  Nadia                        0.3609%

2022:
  Purba Medinipur              3.7667%
  South 24 Parganas            3.5119%
  Malda                        2.3230%
  Murshidabad                  2.2219%
  Dakshin Dinajpur             1.8907%

2023:
  Cooch Behar                  0.8064%
  North 24 Parganas            0.5117%
  Alipurduar                   0.4482%
  Nadia                        0.3391%
  South 24 Parganas            0.2484%

2024:
  South 24 Parganas            2.6287%
  North 24 Parganas            2.2619%
  Cooch Behar                  0.9256%
  Nadia                        0.7494%
  Alipurduar                   0.3601%

2025:
  Malda                        5.2673%
  Murshidabad                  4.0322%
  Uttar Dinajpur               1.9740%
  Purba Medinipur              1.9541%
  Hooghly                      1.9365%

================================================================================
DISTRICTS WITH ZERO FLOOD COVERAGE IN ALL ANALYZED YEARS
================================================================================
Every district has at least some flood coverage in the 2018-2025 rasters.

================================================================================
CURRENT 2% LABEL BEHAVIOR
================================================================================
2018: 0 / 20 districts would be positive
2019: 13 / 20 districts would be positive
2020: 6 / 20 districts would be positive
2021: 2 / 20 districts would be positive
2022: 4 / 20 districts would be positive
2023: 0 / 20 districts would be positive
2024: 2 / 20 districts would be positive
2025: 2 / 20 districts would be positive

================================================================================
REPORTS WRITTEN
================================================================================
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\district_flood_coverage_2018_2025.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\district_flood_coverage_summary.csv

District-level flood coverage diagnostic completed.
```

## scripts\diagnose_feature_ablation.py

```text
Loading historical training labels...
Historical rows: 700
[district_lookup] loading WB shapefile: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp
[district_lookup] loading DFSI.csv: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\proneness\DFSI.csv
[district_lookup] DFSI district column: Unnamed: 0
[district_lookup] DFSI score column: DFSI
[district_lookup] checking WB district -> DFSI matches ...
[district_lookup] Alipurduar -> DFSI 12.287154
[district_lookup] Bankura -> DFSI 17.319553
[district_lookup] Birbhum -> DFSI 16.588414
[district_lookup] Cooch Behar -> DFSI 17.045878
[district_lookup] Dakshin Dinajpur -> DFSI 16.243608
[district_lookup] Darjeeling -> DFSI 18.018981
[district_lookup] Hooghly -> DFSI 17.486188
[district_lookup] Howrah -> DFSI 16.963763
[district_lookup] Jalpaiguri -> DFSI 18.003036
[district_lookup] Kolkata -> DFSI 15.957336
[district_lookup] Malda -> DFSI 18.258130
[district_lookup] Murshidabad -> DFSI 18.910884
[district_lookup] Nadia -> DFSI 17.534500
[district_lookup] North 24 Parganas -> DFSI 18.770538
[district_lookup] Paschim Medinipur -> DFSI 17.869046
[district_lookup] Purba Bardhaman -> DFSI 15.321666
[district_lookup] Purba Medinipur -> DFSI 18.370426
[district_lookup] Purulia -> DFSI 13.909342
[district_lookup] South 24 Parganas -> DFSI 15.125565
[district_lookup] Uttar Dinajpur -> DFSI 14.792903
[district_lookup] ready -- 20 WB district polygons loaded.

Loading rainfall + elevation...
[rainfall_lookup] preloading annual grids 2018-2024 ...
[rainfall_lookup] ready.
[elevation_lookup] opening DEM: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\terrain\merged\east_india_dem.tif
[elevation_lookup] ready -- coverage lat 21.00-28.00, lon 85.00-90.00

Building independent 2025 holdout...
2025 holdout rows: 100
2025 positives: 2

======================================================================
A - CURRENT FEATURES
======================================================================
Features:
  - district_enc
  - year
  - month
  - elevation
  - dfsi_score
  - rain_lag_t1
  - rain_lag_t3
  - rain_lag_t7
  - rain_sum_3d
  - rain_sum_7d
  - rain_sum_14d

2025 metrics:
Accuracy : 0.9800
Precision: 0.0000
Recall   : 0.0000
F1       : 0.0000

Confusion matrix ([[TN, FP], [FN, TP]]):
[[98  0]
 [ 2  0]]

Probability diagnostics:
Minimum : 0.0000
Maximum : 0.1900
Mean    : 0.0148
Median  : 0.0033
>= 0.50: 0
>= 0.25: 0
>= 0.10: 4

Actual 2025 positive cases:
   district  month  true_label  predicted_probability  predicted_class
      Malda      9           1               0.183333                0
Murshidabad      8           1               0.046667                0

Highest-probability 2025 rows:
         district  month  true_label  predicted_probability  predicted_class
South 24 Parganas      8           0               0.190000                0
            Malda      9           1               0.183333                0
  Purba Medinipur      8           0               0.123333                0
      Murshidabad      9           0               0.120000                0
  Purba Bardhaman      8           0               0.073333                0
          Birbhum      8           0               0.070000                0
      Murshidabad      8           1               0.046667                0
      Murshidabad      7           0               0.043333                0
North 24 Parganas      8           0               0.043333                0
      Murshidabad      6           0               0.043333                0

======================================================================
B - WITHOUT district_enc
======================================================================
Features:
  - year
  - month
  - elevation
  - dfsi_score
  - rain_lag_t1
  - rain_lag_t3
  - rain_lag_t7
  - rain_sum_3d
  - rain_sum_7d
  - rain_sum_14d

2025 metrics:
Accuracy : 0.9800
Precision: 0.0000
Recall   : 0.0000
F1       : 0.0000

Confusion matrix ([[TN, FP], [FN, TP]]):
[[98  0]
 [ 2  0]]

Probability diagnostics:
Minimum : 0.0000
Maximum : 0.1767
Mean    : 0.0130
Median  : 0.0000
>= 0.50: 0
>= 0.25: 0
>= 0.10: 4

Actual 2025 positive cases:
   district  month  true_label  predicted_probability  predicted_class
      Malda      9           1               0.170000                0
Murshidabad      8           1               0.056667                0

Highest-probability 2025 rows:
         district  month  true_label  predicted_probability  predicted_class
South 24 Parganas      8           0               0.176667                0
            Malda      9           1               0.170000                0
      Murshidabad      9           0               0.133333                0
  Purba Medinipur      8           0               0.100000                0
  Purba Bardhaman      8           0               0.083333                0
          Birbhum      8           0               0.063333                0
North 24 Parganas      8           0               0.060000                0
      Murshidabad      8           1               0.056667                0
           Howrah      9           0               0.043333                0
            Malda      8           0               0.036667                0

======================================================================
C - WITHOUT year
======================================================================
Features:
  - district_enc
  - month
  - elevation
  - dfsi_score
  - rain_lag_t1
  - rain_lag_t3
  - rain_lag_t7
  - rain_sum_3d
  - rain_sum_7d
  - rain_sum_14d

2025 metrics:
Accuracy : 0.9800
Precision: 0.0000
Recall   : 0.0000
F1       : 0.0000

Confusion matrix ([[TN, FP], [FN, TP]]):
[[98  0]
 [ 2  0]]

Probability diagnostics:
Minimum : 0.0000
Maximum : 0.3033
Mean    : 0.0236
Median  : 0.0000
>= 0.50: 0
>= 0.25: 1
>= 0.10: 11

Actual 2025 positive cases:
   district  month  true_label  predicted_probability  predicted_class
      Malda      9           1               0.203333                0
Murshidabad      8           1               0.123333                0

Highest-probability 2025 rows:
         district  month  true_label  predicted_probability  predicted_class
South 24 Parganas      8           0               0.303333                0
  Purba Medinipur      8           0               0.240000                0
            Malda      9           1               0.203333                0
  Purba Bardhaman      8           0               0.160000                0
            Nadia      8           0               0.146667                0
North 24 Parganas      8           0               0.146667                0
          Birbhum      8           0               0.136667                0
Paschim Medinipur      8           0               0.130000                0
      Murshidabad      8           1               0.123333                0
      Murshidabad      9           0               0.120000                0

======================================================================
D - WITHOUT district_enc + year
======================================================================
Features:
  - month
  - elevation
  - dfsi_score
  - rain_lag_t1
  - rain_lag_t3
  - rain_lag_t7
  - rain_sum_3d
  - rain_sum_7d
  - rain_sum_14d

2025 metrics:
Accuracy : 0.9800
Precision: 0.0000
Recall   : 0.0000
F1       : 0.0000

Confusion matrix ([[TN, FP], [FN, TP]]):
[[98  0]
 [ 2  0]]

Probability diagnostics:
Minimum : 0.0000
Maximum : 0.3200
Mean    : 0.0253
Median  : 0.0033
>= 0.50: 0
>= 0.25: 2
>= 0.10: 11

Actual 2025 positive cases:
   district  month  true_label  predicted_probability  predicted_class
      Malda      9           1               0.213333                0
Murshidabad      8           1               0.100000                0

Highest-probability 2025 rows:
         district  month  true_label  predicted_probability  predicted_class
South 24 Parganas      8           0               0.320000                0
  Purba Medinipur      8           0               0.266667                0
            Malda      9           1               0.213333                0
  Purba Bardhaman      8           0               0.196667                0
Paschim Medinipur      8           0               0.140000                0
North 24 Parganas      8           0               0.123333                0
            Nadia      8           0               0.116667                0
      Murshidabad      9           0               0.113333                0
 Dakshin Dinajpur      8           0               0.103333                0
          Birbhum      8           0               0.103333                0

======================================================================
ABLATION SUMMARY
======================================================================
                          model  accuracy  precision  recall  f1  max_probability  mean_probability  prob_ge_0.50  prob_ge_0.25  prob_ge_0.10
           A - CURRENT FEATURES      0.98        0.0     0.0 0.0         0.190000          0.014833             0             0             4
       B - WITHOUT district_enc      0.98        0.0     0.0 0.0         0.176667          0.013033             0             0             4
               C - WITHOUT year      0.98        0.0     0.0 0.0         0.303333          0.023600             0             1            11
D - WITHOUT district_enc + year      0.98        0.0     0.0 0.0         0.320000          0.025300             0             2            11

Wrote C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\feature_ablation_diagnostic.csv
```

## scripts\diagnose_flood_label_timing.py

```text
==========================================================================================
FLOOD LABEL TIMING CONSISTENCY DIAGNOSTIC
==========================================================================================

READ-ONLY.

Purpose:
  Test whether assigning each annual flood label to the single peak-rainfall month creates
  a strong or ambiguous temporal proxy.

Loading labels:
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\data\generated\wb_flood_labels_2018_2024_enriched.csv
Loaded 700 rows.

Loading district lookup...
[district_lookup] loading WB shapefile: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp
[district_lookup] loading DFSI.csv: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\proneness\DFSI.csv
[district_lookup] DFSI district column: Unnamed: 0
[district_lookup] DFSI score column: DFSI
[district_lookup] checking WB district -> DFSI matches ...
[district_lookup] Alipurduar -> DFSI 12.287154
[district_lookup] Bankura -> DFSI 17.319553
[district_lookup] Birbhum -> DFSI 16.588414
[district_lookup] Cooch Behar -> DFSI 17.045878
[district_lookup] Dakshin Dinajpur -> DFSI 16.243608
[district_lookup] Darjeeling -> DFSI 18.018981
[district_lookup] Hooghly -> DFSI 17.486188
[district_lookup] Howrah -> DFSI 16.963763
[district_lookup] Jalpaiguri -> DFSI 18.003036
[district_lookup] Kolkata -> DFSI 15.957336
[district_lookup] Malda -> DFSI 18.258130
[district_lookup] Murshidabad -> DFSI 18.910884
[district_lookup] Nadia -> DFSI 17.534500
[district_lookup] North 24 Parganas -> DFSI 18.770538
[district_lookup] Paschim Medinipur -> DFSI 17.869046
[district_lookup] Purba Bardhaman -> DFSI 15.321666
[district_lookup] Purba Medinipur -> DFSI 18.370426
[district_lookup] Purulia -> DFSI 13.909342
[district_lookup] South 24 Parganas -> DFSI 15.125565
[district_lookup] Uttar Dinajpur -> DFSI 14.792903
[district_lookup] ready -- 20 WB district polygons loaded.

Preloading rainfall lookup...
[rainfall_lookup] preloading annual grids 2018-2024 ...
[rainfall_lookup] ready.

Building monthly rainfall timing diagnostic...
  processed 100/700
  processed 200/700
  processed 300/700
  processed 400/700
  processed 500/700
  processed 600/700
  processed 700/700

Calculating peak-month timing statistics...

==========================================================================================
FLOOD LABEL TIMING SUMMARY
==========================================================================================

Total district-month rows: 700
Positive district-month rows: 27
Positive district-years: 27

Positive month equals rainfall peak:
  27/27 (100.0%)

Positive-month rainfall rank:
positive_month_rank
1    27

Peak-vs-second-highest rainfall:
       peak_rainfall  second_peak_rainfall  peak_margin  peak_ratio
count      27.000000             27.000000    27.000000   27.000000
mean      362.775559            285.534603    77.240956    1.303192
std       141.208573            108.282429    57.668559    0.310995
min       146.371596             87.079222     0.051969    1.000150
25%       251.094472            211.418513    25.295012    1.106566
50%       345.626877            288.276364    75.141493    1.261260
75%       469.065896            356.351989   106.205159    1.376349
max       653.218503            505.884976   213.992257    2.596464

Positive district-years with peak ratio < 1.20:
  12/27 (44.4%)

Historical positive label timing:
 year          district positive_month_name  positive_month_rainfall  peak_month  peak_rainfall  second_peak_rainfall  peak_margin  peak_ratio  positive_month_rank  positive_month_max_3d  positive_month_max_7d  positive_month_max_14d
 2019           Bankura              August               210.538525           8     210.538525            185.097660    25.440865    1.137446                    1              48.172058              76.387357              131.347677
 2019           Birbhum                July               146.371596           7     146.371596            142.341060     4.030536    1.028316                    1              90.908613             101.644237              120.534401
 2020           Birbhum                July               501.435418           7     501.435418            426.293924    75.141493    1.176267                    1             207.499741             269.207592              414.899515
 2019  Dakshin Dinajpur                July               226.098050           7     226.098050             87.079222   139.018829    2.596464                    1              69.028736             104.623645              163.691658
 2019           Hooghly              August               270.404378           8     270.404378            183.255396    87.148982    1.475560                    1              75.899876             115.874820              179.372597
 2020           Hooghly              August               394.106352           8     394.106352            303.400213    90.706139    1.298965                    1             113.143363             158.215493              245.196893
 2019            Howrah              August               540.832810           8     540.832810            382.139453   158.693357    1.415276                    1             197.289793             298.045561              417.452144
 2019           Kolkata           September               249.239282           9     249.239282            238.139041    11.100241    1.046612                    1              99.015360             130.129213              165.011472
 2019             Malda                July               329.706938           7     329.706938            284.518044    45.188894    1.158826                    1              86.357119             126.893348              204.953011
 2020             Malda                June               366.993972           6     366.993972            278.581679    88.412293    1.317366                    1             122.050235             204.151741              280.032077
 2022             Malda              August               182.097901           8     182.097901            169.086068    13.011833    1.076954                    1              59.946346              83.615282               92.099390
 2019       Murshidabad                July               199.796719           7     199.796719            145.038931    54.757789    1.377539                    1              73.636097              89.647954              120.851393
 2020       Murshidabad                July               317.058550           7     317.058550            296.490601    20.567949    1.069371                    1             155.557922             182.314356              245.297750
 2022       Murshidabad           September               211.846378           9     211.846378            131.786356    80.060022    1.607499                    1              70.034977             109.665788              183.092722
 2019             Nadia              August               252.949661           8     252.949661            238.158651    14.791010    1.062106                    1              80.278349             130.089612              192.097210
 2020             Nadia                July               300.579488           7     300.579488            239.288288    61.291200    1.256140                    1              99.714588             129.697323              208.343612
 2021 North 24 Parganas                July               612.360807           7     612.360807            468.206124   144.154683    1.307887                    1             248.356140             326.126316              447.919340
 2024 North 24 Parganas              August               461.361042           8     461.361042            394.489485    66.871557    1.169514                    1             142.794476             170.323702              279.824885
 2019 Paschim Medinipur              August               476.770750           8     476.770750            430.552266    46.218485    1.107347                    1             127.212280             256.284325              353.730658
 2020 Paschim Medinipur              August               391.710387           8     391.710387            288.276364   103.434023    1.358802                    1             145.446270             206.582972              321.500834
 2019   Purba Bardhaman           September               262.888525           9     262.888525            237.739365    25.149160    1.105785                    1             100.691690             171.577677              178.885845
 2019   Purba Medinipur              August               564.654638           8     564.654638            350.662381   213.992257    1.610252                    1             183.821465             318.765796              427.845886
 2022   Purba Medinipur              August               345.626877           8     345.626877            345.574908     0.051969    1.000150                    1             106.304737             146.920964              259.516858
 2019 South 24 Parganas              August               399.455836           8     399.455836            290.479541   108.976295    1.375160                    1             126.802866             204.826213              297.491187
 2021 South 24 Parganas                July               653.218503           7     653.218503            505.884976   147.333527    1.291239                    1             298.863960             382.455963              506.627718
 2022 South 24 Parganas              August               384.473382           8     384.473382            304.832685    79.640696    1.261260                    1             133.846542             177.882397              297.998360
 2024 South 24 Parganas              August               542.363323           8     542.363323            362.041598   180.321725    1.498069                    1             168.303125             195.447531              283.745141

==========================================================================================
MONTH-LEVEL RAINFALL COMPARISON
==========================================================================================
 month month_name  rows  flood_rows  nonflood_rows  flood_mean_monthly_rainfall  nonflood_mean_monthly_rainfall  flood_median_monthly_rainfall  nonflood_median_monthly_rainfall  flood_mean_max_3d  nonflood_mean_max_3d  flood_mean_max_7d  nonflood_mean_max_7d  flood_mean_max_14d  nonflood_mean_max_14d
     6       June   140           1            139                   366.993972                      334.215455                     366.993972                        199.394755         122.050235            116.006518         204.151741            174.115422          280.032077             238.792933
     7       July   140           9            131                   365.180674                      401.269906                     317.058550                        270.852220         147.769213            129.202426         190.290082            191.717844          270.346489             277.755498
     8     August   140          14            126                   386.953276                      325.363244                     392.908369                        277.504355         122.090110            100.192070         181.375859            144.111328          269.944266             204.772726
     9  September   140           3            137                   241.324728                      318.528781                     249.239282                        277.083467          89.914009            120.901588         137.124226            168.280475          175.663346             221.281859
    10    October   140           0            140                          NaN                      133.462316                            NaN                        120.473974                NaN             77.125292                NaN             96.708254                 NaN             110.254080

==========================================================================================
REPORTS WRITTEN
==========================================================================================
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_label_timing_diagnostic.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_label_timing_positive_summary.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_label_timing_month_summary.csv

==========================================================================================
DIAGNOSTIC COMPLETE
==========================================================================================

No production files were changed.

--- STDERR ---
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\scripts\diagnose_flood_label_timing.py:564: FutureWarning: Setting an item of incompatible dtype is deprecated and will raise an error in a future version of pandas. Value '[False False False  True False]' has dtype incompatible with float64, please explicitly cast to a compatible dtype first.
  output.loc[
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\scripts\diagnose_flood_label_timing.py:574: FutureWarning: Setting an item of incompatible dtype is deprecated and will raise an error in a future version of pandas. Value '[ True False False False False]' has dtype incompatible with float64, please explicitly cast to a compatible dtype first.
  output.loc[
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\scripts\diagnose_flood_label_timing.py:586: FutureWarning: Setting an item of incompatible dtype is deprecated and will raise an error in a future version of pandas. Value 'False' has dtype incompatible with float64, please explicitly cast to a compatible dtype first.
  output.loc[
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\scripts\diagnose_flood_label_timing.py:595: FutureWarning: Setting an item of incompatible dtype is deprecated and will raise an error in a future version of pandas. Value 'False' has dtype incompatible with float64, please explicitly cast to a compatible dtype first.
  output.loc[
```

## scripts\diagnose_flood_rainfall_timing.py

```text

================================================================================
FLOOD VS RAINFALL TIMING DIAGNOSTIC
================================================================================
READ-ONLY ANALYSIS
No flood raster, label, model, configuration, threshold, or 2025 holdout will be modified.

Project root: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model
Flood directory: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent
Boundary file: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp

================================================================================
LOADING DISTRICT BOUNDARIES
================================================================================
District column: district
District polygons: 20

================================================================================
INITIALIZING RAINFALL LOOKUP
================================================================================
[rainfall_lookup] preloading annual grids 2018-2024 ...
[rainfall_lookup] ready.
Rainfall lookup initialized.

================================================================================
IDENTIFYING FLOODED DISTRICT-YEARS
================================================================================

Flooded district-years found: 29

================================================================================
RAINFALL TIMING ANALYSIS
================================================================================
2019 | Bankura                      | Flood=  3.737% | Peak rainfall unavailable
2019 | Purba Bardhaman              | Flood= 10.695% | Peak rainfall unavailable
2019 | Birbhum                      | Flood=  9.315% | Peak rainfall unavailable
2019 | Dakshin Dinajpur             | Flood=  6.795% | Peak rainfall unavailable
2019 | Howrah                       | Flood=  8.064% | Peak rainfall unavailable
2019 | Hooghly                      | Flood= 14.426% | Peak rainfall unavailable
2019 | Kolkata                      | Flood=  4.320% | Peak rainfall unavailable
2019 | Malda                        | Flood=  4.512% | Peak rainfall unavailable
2019 | Murshidabad                  | Flood=  9.452% | Peak rainfall unavailable
2019 | Nadia                        | Flood=  4.262% | Peak rainfall unavailable
2019 | Paschim Medinipur            | Flood=  7.182% | Peak rainfall unavailable
2019 | Purba Medinipur              | Flood= 11.315% | Peak rainfall unavailable
2019 | South 24 Parganas            | Flood=  8.596% | Peak rainfall unavailable
2020 | Birbhum                      | Flood=  2.257% | Peak rainfall unavailable
2020 | Hooghly                      | Flood=  2.765% | Peak rainfall unavailable
2020 | Malda                        | Flood=  4.290% | Peak rainfall unavailable
2020 | Murshidabad                  | Flood=  5.869% | Peak rainfall unavailable
2020 | Nadia                        | Flood=  3.347% | Peak rainfall unavailable
2020 | Paschim Medinipur            | Flood=  3.145% | Peak rainfall unavailable
2021 | North 24 Parganas            | Flood=  2.891% | Peak rainfall unavailable
2021 | South 24 Parganas            | Flood=  3.564% | Peak rainfall unavailable
2022 | Malda                        | Flood=  2.323% | Peak rainfall unavailable
2022 | Murshidabad                  | Flood=  2.222% | Peak rainfall unavailable
2022 | Purba Medinipur              | Flood=  3.767% | Peak rainfall unavailable
2022 | South 24 Parganas            | Flood=  3.512% | Peak rainfall unavailable
2024 | North 24 Parganas            | Flood=  2.262% | Peak rainfall unavailable
2024 | South 24 Parganas            | Flood=  2.629% | Peak rainfall unavailable
2025 | Malda                        | Flood=  5.267% | Peak=9 | Peak rainfall=146.22
2025 | Murshidabad                  | Flood=  4.032% | Peak=8 | Peak rainfall=151.84

================================================================================
TIMING DIAGNOSTIC SUMMARY
================================================================================
Flooded district-years: 29

Historical flooded district-years: 27
2025 flooded district-years: 2

PEAK-MONTH SEPARATION

PEAK MONTH DISTRIBUTION
Series([], )

================================================================================
2025 FLOODED DISTRICT-YEARS
================================================================================
   district  flood_percentage  peak_month  peak_rainfall  second_peak_month  second_peak_rainfall  peak_margin  peak_to_second_ratio
      Malda            5.2673      9.0000       146.2189            10.0000              120.1674      26.0515                1.2168
Murshidabad            4.0322      8.0000       151.8407             9.0000              138.8890      12.9517                1.0933

================================================================================
IMPORTANT DATA LIMITATION
================================================================================
For 2018-2024, the current project data source contains annual rainfall grids, not validated monthly historical rainfall grids.
Therefore, this diagnostic does NOT fabricate historical June-October rainfall totals.
Historical monthly rainfall columns may therefore be NaN unless the project's RainfallLookup provides a validated monthly/daily historical source.
2025 uses the same daily rainfall source and 28-day convention used by validate_wb_model.py.

================================================================================
REPORTS WRITTEN
================================================================================
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_rainfall_timing_diagnostic.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_rainfall_timing_summary.csv

Flood-rainfall timing diagnostic completed.

--- STDERR ---
C:\Users\sanja\AppData\Roaming\Python\Python312\site-packages\numpy\lib\nanfunctions.py:1215: RuntimeWarning: Mean of empty slice
  return np.nanmean(a, axis, out=out, keepdims=keepdims)
C:\Users\sanja\AppData\Roaming\Python\Python312\site-packages\numpy\lib\nanfunctions.py:1215: RuntimeWarning: Mean of empty slice
  return np.nanmean(a, axis, out=out, keepdims=keepdims)
C:\Users\sanja\AppData\Roaming\Python\Python312\site-packages\numpy\lib\nanfunctions.py:1215: RuntimeWarning: Mean of empty slice
  return np.nanmean(a, axis, out=out, keepdims=keepdims)
C:\Users\sanja\AppData\Roaming\Python\Python312\site-packages\numpy\lib\nanfunctions.py:1215: RuntimeWarning: Mean of empty slice
  return np.nanmean(a, axis, out=out, keepdims=keepdims)
C:\Users\sanja\AppData\Roaming\Python\Python312\site-packages\numpy\lib\nanfunctions.py:1215: RuntimeWarning: Mean of empty slice
  return np.nanmean(a, axis, out=out, keepdims=keepdims)
```

## scripts\diagnose_flood_rasters.py

```text

==============================================================================
WEST BENGAL FLOOD RASTER DIAGNOSTIC
==============================================================================

READ-ONLY ANALYSIS
No flood raster, label, model, configuration, threshold, or 2025 holdout will be modified.

Project root : C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model
Flood raster directory : C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent

Expected files:
  WB_flood_2018.tif
  WB_flood_2019.tif
  WB_flood_2020.tif
  WB_flood_2021.tif
  WB_flood_2022.tif
  WB_flood_2023.tif
  WB_flood_2024.tif
  WB_flood_2025.tif

------------------------------------------------------------------------------
FILE: WB_flood_2018.tif
------------------------------------------------------------------------------
CRS        : EPSG:4326
Dimensions : 4565 x 6363
Band count : 1
Data type  : uint8
Nodata     : None
Resolution : 0.0008983153 x 0.0008983153
Bounds     : left=85.799889, bottom=21.499380, right=89.900699, top=27.215360

Total pixels    : 29,047,095
Valid pixels    : 29,047,095
Invalid pixels  : 0

VALID VALUE STATISTICS
Minimum         : 0
Maximum         : 1
Mean            : 0.023626
Median          : 0.000000

UNIQUE VALUE ANALYSIS
Unique values   : 2

Top 2 values by frequency:
  value=           0 count=  28,360,840 percentage= 97.6374%
  value=           1 count=     686,255 percentage=  2.3626%

BINARY / FLOOD VALUE CHECK
Pixels equal to 0 : 28,360,840
Pixels equal to 1 : 686,255
Pixels > 0        : 686,255
Exactly binary 0/1? : True

FLOOD PIXEL COVERAGE
Flood pixels       : 686,255
Flood percentage   : 2.362560%

CONNECTED FLOOD REGION ANALYSIS
Connected regions : 183,403
Largest region    : 18,232 pixels
Largest region %  : 2.6567% of flood pixels

FLOOD EXTENT LOCATION
Approx spatial extent:
  X: 86.190207 -> 89.900250
  Y: 21.503422 -> 27.210419

------------------------------------------------------------------------------
FILE: WB_flood_2019.tif
------------------------------------------------------------------------------
CRS        : EPSG:4326
Dimensions : 4565 x 6363
Band count : 1
Data type  : uint8
Nodata     : None
Resolution : 0.0008983153 x 0.0008983153
Bounds     : left=85.799889, bottom=21.499380, right=89.900699, top=27.215360

Total pixels    : 29,047,095
Valid pixels    : 29,047,095
Invalid pixels  : 0

VALID VALUE STATISTICS
Minimum         : 0
Maximum         : 1
Mean            : 0.059959
Median          : 0.000000

UNIQUE VALUE ANALYSIS
Unique values   : 2

Top 2 values by frequency:
  value=           0 count=  27,305,464 percentage= 94.0041%
  value=           1 count=   1,741,631 percentage=  5.9959%

BINARY / FLOOD VALUE CHECK
Pixels equal to 0 : 27,305,464
Pixels equal to 1 : 1,741,631
Pixels > 0        : 1,741,631
Exactly binary 0/1? : True

FLOOD PIXEL COVERAGE
Flood pixels       : 1,741,631
Flood percentage   : 5.995887%

CONNECTED FLOOD REGION ANALYSIS
Connected regions : 243,527
Largest region    : 56,537 pixels
Largest region %  : 3.2462% of flood pixels

FLOOD EXTENT LOCATION
Approx spatial extent:
  X: 85.800339 -> 89.800537
  Y: 21.507914 -> 27.212216

------------------------------------------------------------------------------
FILE: WB_flood_2020.tif
------------------------------------------------------------------------------
CRS        : EPSG:4326
Dimensions : 4565 x 6363
Band count : 1
Data type  : uint8
Nodata     : None
Resolution : 0.0008983153 x 0.0008983153
Bounds     : left=85.799889, bottom=21.499380, right=89.900699, top=27.215360

Total pixels    : 29,047,095
Valid pixels    : 29,047,095
Invalid pixels  : 0

VALID VALUE STATISTICS
Minimum         : 0
Maximum         : 1
Mean            : 0.047130
Median          : 0.000000

UNIQUE VALUE ANALYSIS
Unique values   : 2

Top 2 values by frequency:
  value=           0 count=  27,678,110 percentage= 95.2870%
  value=           1 count=   1,368,985 percentage=  4.7130%

BINARY / FLOOD VALUE CHECK
Pixels equal to 0 : 27,678,110
Pixels equal to 1 : 1,368,985
Pixels > 0        : 1,368,985
Exactly binary 0/1? : True

FLOOD PIXEL COVERAGE
Flood pixels       : 1,368,985
Flood percentage   : 4.712984%

CONNECTED FLOOD REGION ANALYSIS
Connected regions : 228,888
Largest region    : 32,402 pixels
Largest region %  : 2.3669% of flood pixels

FLOOD EXTENT LOCATION
Approx spatial extent:
  X: 85.800339 -> 89.900250
  Y: 21.508812 -> 27.213114

------------------------------------------------------------------------------
FILE: WB_flood_2021.tif
------------------------------------------------------------------------------
CRS        : EPSG:4326
Dimensions : 4565 x 6363
Band count : 1
Data type  : uint8
Nodata     : None
Resolution : 0.0008983153 x 0.0008983153
Bounds     : left=85.799889, bottom=21.499380, right=89.900699, top=27.215360

Total pixels    : 29,047,095
Valid pixels    : 29,047,095
Invalid pixels  : 0

VALID VALUE STATISTICS
Minimum         : 0
Maximum         : 1
Mean            : 0.023737
Median          : 0.000000

UNIQUE VALUE ANALYSIS
Unique values   : 2

Top 2 values by frequency:
  value=           0 count=  28,357,597 percentage= 97.6263%
  value=           1 count=     689,498 percentage=  2.3737%

BINARY / FLOOD VALUE CHECK
Pixels equal to 0 : 28,357,597
Pixels equal to 1 : 689,498
Pixels > 0        : 689,498
Exactly binary 0/1? : True

FLOOD PIXEL COVERAGE
Flood pixels       : 689,498
Flood percentage   : 2.373724%

CONNECTED FLOOD REGION ANALYSIS
Connected regions : 121,971
Largest region    : 16,830 pixels
Largest region %  : 2.4409% of flood pixels

FLOOD EXTENT LOCATION
Approx spatial extent:
  X: 85.800339 -> 89.900250
  Y: 21.512405 -> 27.208622

------------------------------------------------------------------------------
FILE: WB_flood_2022.tif
------------------------------------------------------------------------------
CRS        : EPSG:4326
Dimensions : 4565 x 6363
Band count : 1
Data type  : uint8
Nodata     : None
Resolution : 0.0008983153 x 0.0008983153
Bounds     : left=85.799889, bottom=21.499380, right=89.900699, top=27.215360

Total pixels    : 29,047,095
Valid pixels    : 29,047,095
Invalid pixels  : 0

VALID VALUE STATISTICS
Minimum         : 0
Maximum         : 1
Mean            : 0.027802
Median          : 0.000000

UNIQUE VALUE ANALYSIS
Unique values   : 2

Top 2 values by frequency:
  value=           0 count=  28,239,526 percentage= 97.2198%
  value=           1 count=     807,569 percentage=  2.7802%

BINARY / FLOOD VALUE CHECK
Pixels equal to 0 : 28,239,526
Pixels equal to 1 : 807,569
Pixels > 0        : 807,569
Exactly binary 0/1? : True

FLOOD PIXEL COVERAGE
Flood pixels       : 807,569
Flood percentage   : 2.780206%

CONNECTED FLOOD REGION ANALYSIS
Connected regions : 166,481
Largest region    : 18,216 pixels
Largest region %  : 2.2557% of flood pixels

FLOOD EXTENT LOCATION
Approx spatial extent:
  X: 86.192902 -> 89.900250
  Y: 21.507914 -> 27.210419

------------------------------------------------------------------------------
FILE: WB_flood_2023.tif
------------------------------------------------------------------------------
CRS        : EPSG:4326
Dimensions : 4565 x 6363
Band count : 1
Data type  : uint8
Nodata     : None
Resolution : 0.0008983153 x 0.0008983153
Bounds     : left=85.799889, bottom=21.499380, right=89.900699, top=27.215360

Total pixels    : 29,047,095
Valid pixels    : 29,047,095
Invalid pixels  : 0

VALID VALUE STATISTICS
Minimum         : 0
Maximum         : 1
Mean            : 0.011808
Median          : 0.000000

UNIQUE VALUE ANALYSIS
Unique values   : 2

Top 2 values by frequency:
  value=           0 count=  28,704,115 percentage= 98.8192%
  value=           1 count=     342,980 percentage=  1.1808%

BINARY / FLOOD VALUE CHECK
Pixels equal to 0 : 28,704,115
Pixels equal to 1 : 342,980
Pixels > 0        : 342,980
Exactly binary 0/1? : True

FLOOD PIXEL COVERAGE
Flood pixels       : 342,980
Flood percentage   : 1.180772%

CONNECTED FLOOD REGION ANALYSIS
Connected regions : 76,656
Largest region    : 14,176 pixels
Largest region %  : 4.1332% of flood pixels

FLOOD EXTENT LOCATION
Approx spatial extent:
  X: 85.800339 -> 89.900250
  Y: 21.499829 -> 27.210419

------------------------------------------------------------------------------
FILE: WB_flood_2024.tif
------------------------------------------------------------------------------
CRS        : EPSG:4326
Dimensions : 4565 x 6363
Band count : 1
Data type  : uint8
Nodata     : None
Resolution : 0.0008983153 x 0.0008983153
Bounds     : left=85.799889, bottom=21.499380, right=89.900699, top=27.215360

Total pixels    : 29,047,095
Valid pixels    : 29,047,095
Invalid pixels  : 0

VALID VALUE STATISTICS
Minimum         : 0
Maximum         : 1
Mean            : 0.022971
Median          : 0.000000

UNIQUE VALUE ANALYSIS
Unique values   : 2

Top 2 values by frequency:
  value=           0 count=  28,379,866 percentage= 97.7029%
  value=           1 count=     667,229 percentage=  2.2971%

BINARY / FLOOD VALUE CHECK
Pixels equal to 0 : 28,379,866
Pixels equal to 1 : 667,229
Pixels > 0        : 667,229
Exactly binary 0/1? : True

FLOOD PIXEL COVERAGE
Flood pixels       : 667,229
Flood percentage   : 2.297059%

CONNECTED FLOOD REGION ANALYSIS
Connected regions : 100,258
Largest region    : 16,361 pixels
Largest region %  : 2.4521% of flood pixels

FLOOD EXTENT LOCATION
Approx spatial extent:
  X: 85.800339 -> 89.900250
  Y: 21.499829 -> 27.204131

------------------------------------------------------------------------------
FILE: WB_flood_2025.tif
------------------------------------------------------------------------------
CRS        : EPSG:4326
Dimensions : 4565 x 6363
Band count : 1
Data type  : uint8
Nodata     : None
Resolution : 0.0008983153 x 0.0008983153
Bounds     : left=85.799889, bottom=21.499380, right=89.900699, top=27.215360

Total pixels    : 29,047,095
Valid pixels    : 29,047,095
Invalid pixels  : 0

VALID VALUE STATISTICS
Minimum         : 0
Maximum         : 1
Mean            : 0.036318
Median          : 0.000000

UNIQUE VALUE ANALYSIS
Unique values   : 2

Top 2 values by frequency:
  value=           0 count=  27,992,175 percentage= 96.3682%
  value=           1 count=   1,054,920 percentage=  3.6318%

BINARY / FLOOD VALUE CHECK
Pixels equal to 0 : 27,992,175
Pixels equal to 1 : 1,054,920
Pixels > 0        : 1,054,920
Exactly binary 0/1? : True

FLOOD PIXEL COVERAGE
Flood pixels       : 1,054,920
Flood percentage   : 3.631757%

CONNECTED FLOOD REGION ANALYSIS
Connected regions : 200,627
Largest region    : 31,102 pixels
Largest region %  : 2.9483% of flood pixels

FLOOD EXTENT LOCATION
Approx spatial extent:
  X: 85.800339 -> 89.900250
  Y: 21.501625 -> 27.209521

==============================================================================
YEAR-BY-YEAR FLOOD RASTER SUMMARY
==============================================================================
 year  width  height dtype  unique_values  binary_0_1  valid_pixels  flood_pixels  flood_percentage  connected_regions  largest_region_pixels
 2018   4565    6363 uint8              2        True      29047095        686255          2.362560             183403                  18232
 2019   4565    6363 uint8              2        True      29047095       1741631          5.995887             243527                  56537
 2020   4565    6363 uint8              2        True      29047095       1368985          4.712984             228888                  32402
 2021   4565    6363 uint8              2        True      29047095        689498          2.373724             121971                  16830
 2022   4565    6363 uint8              2        True      29047095        807569          2.780206             166481                  18216
 2023   4565    6363 uint8              2        True      29047095        342980          1.180772              76656                  14176
 2024   4565    6363 uint8              2        True      29047095        667229          2.297059             100258                  16361
 2025   4565    6363 uint8              2        True      29047095       1054920          3.631757             200627                  31102

==============================================================================
RASTER CONSISTENCY CHECKS
==============================================================================
Unique widths      : [4565]
Unique heights     : [6363]
Unique data types  : ['uint8']
Unique X resolutions: [0.0008983152841195215]
Unique Y resolutions: [0.0008983152841195215]

Dimensions are consistent across analyzed rasters.
Resolution is consistent across analyzed rasters.

==============================================================================
REPORT WRITTEN
==============================================================================
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_raster_diagnostic.csv

Flood raster diagnostic completed.
```

## scripts\diagnose_flood_temporal_metadata.py

```text
==========================================================================================
WEST BENGAL FLOOD TEMPORAL-DATA AUDIT
==========================================================================================

READ-ONLY.
No production model, labels, config, or datasets will be modified.


==========================================================================================
1. WB FLOOD RASTER TEMPORAL / METADATA AUDIT
==========================================================================================
Flood extent directory:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent

------------------------------------------------------------------------------------------
YEAR 2018
File: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2018.tif
  Driver      : GTiff
  CRS         : EPSG:4326
  Width       : 4565
  Height      : 6363
  Count       : 1
  Dtype       : ('uint8',)
  Nodata      : None
  Resolution  : (0.0008983152841195215, 0.0008983152841195215)
  Bounds      : BoundingBox(left=85.79988941682375, bottom=21.49937969483251, right=89.90069868882937, top=27.215359847685026)
  Transform   : | 0.00, 0.00, 85.80|
| 0.00,-0.00, 27.22|
| 0.00, 0.00, 1.00|

  Dataset metadata:
    AREA_OR_POINT = Area

  Band 1 metadata:
    <no band-level tags>

  Unique values:
    0: 28,360,840 pixels
    1: 686,255 pixels

  No obvious temporal metadata keywords found.

------------------------------------------------------------------------------------------
YEAR 2019
File: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2019.tif
  Driver      : GTiff
  CRS         : EPSG:4326
  Width       : 4565
  Height      : 6363
  Count       : 1
  Dtype       : ('uint8',)
  Nodata      : None
  Resolution  : (0.0008983152841195215, 0.0008983152841195215)
  Bounds      : BoundingBox(left=85.79988941682375, bottom=21.49937969483251, right=89.90069868882937, top=27.215359847685026)
  Transform   : | 0.00, 0.00, 85.80|
| 0.00,-0.00, 27.22|
| 0.00, 0.00, 1.00|

  Dataset metadata:
    AREA_OR_POINT = Area

  Band 1 metadata:
    <no band-level tags>

  Unique values:
    0: 27,305,464 pixels
    1: 1,741,631 pixels

  No obvious temporal metadata keywords found.

------------------------------------------------------------------------------------------
YEAR 2020
File: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2020.tif
  Driver      : GTiff
  CRS         : EPSG:4326
  Width       : 4565
  Height      : 6363
  Count       : 1
  Dtype       : ('uint8',)
  Nodata      : None
  Resolution  : (0.0008983152841195215, 0.0008983152841195215)
  Bounds      : BoundingBox(left=85.79988941682375, bottom=21.49937969483251, right=89.90069868882937, top=27.215359847685026)
  Transform   : | 0.00, 0.00, 85.80|
| 0.00,-0.00, 27.22|
| 0.00, 0.00, 1.00|

  Dataset metadata:
    AREA_OR_POINT = Area

  Band 1 metadata:
    <no band-level tags>

  Unique values:
    0: 27,678,110 pixels
    1: 1,368,985 pixels

  No obvious temporal metadata keywords found.

------------------------------------------------------------------------------------------
YEAR 2021
File: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2021.tif
  Driver      : GTiff
  CRS         : EPSG:4326
  Width       : 4565
  Height      : 6363
  Count       : 1
  Dtype       : ('uint8',)
  Nodata      : None
  Resolution  : (0.0008983152841195215, 0.0008983152841195215)
  Bounds      : BoundingBox(left=85.79988941682375, bottom=21.49937969483251, right=89.90069868882937, top=27.215359847685026)
  Transform   : | 0.00, 0.00, 85.80|
| 0.00,-0.00, 27.22|
| 0.00, 0.00, 1.00|

  Dataset metadata:
    AREA_OR_POINT = Area

  Band 1 metadata:
    <no band-level tags>

  Unique values:
    0: 28,357,597 pixels
    1: 689,498 pixels

  No obvious temporal metadata keywords found.

------------------------------------------------------------------------------------------
YEAR 2022
File: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2022.tif
  Driver      : GTiff
  CRS         : EPSG:4326
  Width       : 4565
  Height      : 6363
  Count       : 1
  Dtype       : ('uint8',)
  Nodata      : None
  Resolution  : (0.0008983152841195215, 0.0008983152841195215)
  Bounds      : BoundingBox(left=85.79988941682375, bottom=21.49937969483251, right=89.90069868882937, top=27.215359847685026)
  Transform   : | 0.00, 0.00, 85.80|
| 0.00,-0.00, 27.22|
| 0.00, 0.00, 1.00|

  Dataset metadata:
    AREA_OR_POINT = Area

  Band 1 metadata:
    <no band-level tags>

  Unique values:
    0: 28,239,526 pixels
    1: 807,569 pixels

  No obvious temporal metadata keywords found.

------------------------------------------------------------------------------------------
YEAR 2023
File: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2023.tif
  Driver      : GTiff
  CRS         : EPSG:4326
  Width       : 4565
  Height      : 6363
  Count       : 1
  Dtype       : ('uint8',)
  Nodata      : None
  Resolution  : (0.0008983152841195215, 0.0008983152841195215)
  Bounds      : BoundingBox(left=85.79988941682375, bottom=21.49937969483251, right=89.90069868882937, top=27.215359847685026)
  Transform   : | 0.00, 0.00, 85.80|
| 0.00,-0.00, 27.22|
| 0.00, 0.00, 1.00|

  Dataset metadata:
    AREA_OR_POINT = Area

  Band 1 metadata:
    <no band-level tags>

  Unique values:
    0: 28,704,115 pixels
    1: 342,980 pixels

  No obvious temporal metadata keywords found.

------------------------------------------------------------------------------------------
YEAR 2024
File: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2024.tif
  Driver      : GTiff
  CRS         : EPSG:4326
  Width       : 4565
  Height      : 6363
  Count       : 1
  Dtype       : ('uint8',)
  Nodata      : None
  Resolution  : (0.0008983152841195215, 0.0008983152841195215)
  Bounds      : BoundingBox(left=85.79988941682375, bottom=21.49937969483251, right=89.90069868882937, top=27.215359847685026)
  Transform   : | 0.00, 0.00, 85.80|
| 0.00,-0.00, 27.22|
| 0.00, 0.00, 1.00|

  Dataset metadata:
    AREA_OR_POINT = Area

  Band 1 metadata:
    <no band-level tags>

  Unique values:
    0: 28,379,866 pixels
    1: 667,229 pixels

  No obvious temporal metadata keywords found.

------------------------------------------------------------------------------------------
YEAR 2025
File: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2025.tif
  Driver      : GTiff
  CRS         : EPSG:4326
  Width       : 4565
  Height      : 6363
  Count       : 1
  Dtype       : ('uint8',)
  Nodata      : None
  Resolution  : (0.0008983152841195215, 0.0008983152841195215)
  Bounds      : BoundingBox(left=85.79988941682375, bottom=21.49937969483251, right=89.90069868882937, top=27.215359847685026)
  Transform   : | 0.00, 0.00, 85.80|
| 0.00,-0.00, 27.22|
| 0.00, 0.00, 1.00|

  Dataset metadata:
    AREA_OR_POINT = Area

  Band 1 metadata:
    <no band-level tags>

  Unique values:
    0: 27,992,175 pixels
    1: 1,054,920 pixels

  No obvious temporal metadata keywords found.


==========================================================================================
2. INDOFLOODS TEMPORAL / SPATIAL FIELD AUDIT
==========================================================================================
Directory: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\indofloods

Reading:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\indofloods\floodevents_indofloods.csv

Shape: (4548, 13)

Columns:
  - EventID
  - Start Date
  - End Date
  - Peak Flood Level (m)
  - Peak FL Date
  - Num Peak FL
  - Peak Discharge Q (cumec)
  - Peak Discharge Date
  - Flood Volume (cumec)
  - Event Duration (days)
  - Time to Peak (days)
  - Recession Time (day)
  - Flood Type

Dtypes:
EventID                      object
Start Date                   object
End Date                     object
Peak Flood Level (m)        float64
Peak FL Date                 object
Num Peak FL                   int64
Peak Discharge Q (cumec)    float64
Peak Discharge Date          object
Flood Volume (cumec)        float64
Event Duration (days)         int64
Time to Peak (days)           int64
Recession Time (day)          int64
Flood Type                   object

First 5 rows:
                EventID Start Date   End Date  Peak Flood Level (m) Peak FL Date  Num Peak FL  Peak Discharge Q (cumec) Peak Discharge Date  Flood Volume (cumec)  Event Duration (days)  Time to Peak (days)  Recession Time (day)   Flood Type
INDOFLOODS-gauge-1010-1 2010-07-21 2010-07-21                 47.95   2010-07-21            1                       NaN                 NaN                   NaN                      1                    1                     1        Flood
INDOFLOODS-gauge-1010-2 2016-07-23 2016-07-23                 48.05   2016-07-23            1                       NaN                 NaN                   NaN                      1                    1                     1        Flood
INDOFLOODS-gauge-1010-3 2016-07-26 2016-07-26                 48.00   2016-07-26            1                       NaN                 NaN                   NaN                      1                    1                     1        Flood
INDOFLOODS-gauge-1010-4 2017-08-11 2017-08-13                 48.95   2017-08-12            1                       NaN                 NaN                   NaN                      3                    2                     2 Severe Flood
INDOFLOODS-gauge-1012-1 2010-07-21 2010-07-21                 48.10   2010-07-21            1                       NaN                 NaN                   NaN                      1                    1                     1        Flood

Potential temporal columns:
  - Start Date
  - End Date
  - Peak FL Date
  - Peak Discharge Date
  - Event Duration (days)
  - Time to Peak (days)
  - Recession Time (day)

Date-like column ranges:
  Start Date: 1965-07-21 00:00:00 -> 2020-09-24 00:00:00 (4,548 parseable)
  End Date: 1965-07-21 00:00:00 -> 2020-09-28 00:00:00 (4,548 parseable)
  Peak FL Date: 1965-07-21 00:00:00 -> 2020-09-28 00:00:00 (4,548 parseable)
  Peak Discharge Date: 1965-07-21 00:00:00 -> 2019-02-12 00:00:00 (3,993 parseable)
  Time to Peak (days): 1970-01-01 00:00:00.000000001 -> 1970-01-01 00:00:00.000001900 (4,548 parseable)
  Recession Time (day): 1970-01-01 00:00:00.000000001 -> 1970-01-01 00:00:00.000009357 (4,548 parseable)

Potential geographic/station columns:
  <none detected>

West Bengal-related textual matches:
  No obvious West Bengal textual matches found.

Reading:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\indofloods\precipitation_variables_indofloods.csv

Shape: (4548, 11)

Columns:
  - EventID
  - T1d
  - T2d
  - T3d
  - T4d
  - T5d
  - T6d
  - T7d
  - T8d
  - T9d
  - T10d

First 5 rows:
                EventID       T1d        T2d        T3d        T4d        T5d        T6d        T7d        T8d        T9d       T10d
INDOFLOODS-gauge-1010-1 32.833274  65.228899  99.413481 124.272676 133.344557 138.143367 140.458797 155.228323 177.372062 203.686949
INDOFLOODS-gauge-1010-2 27.011286  60.147585  86.528438 111.753411 136.083522 158.516418 197.476361 216.301547 243.307830 247.079665
INDOFLOODS-gauge-1010-3 50.413312  82.466743 124.859376 151.870662 185.006961 211.387814 236.612787 260.942897 283.375793 322.335737
INDOFLOODS-gauge-1010-4 46.282306  86.765681 104.849158 115.481116 125.934658 130.959363 134.251184 148.829043 167.936433 182.415493
INDOFLOODS-gauge-1012-1 86.018135 137.676182 176.841432 203.447235 215.046211 225.184558 239.477965 284.881663 411.163733 522.828973

Rainfall / precipitation columns:
  - T1d
  - T2d
  - T3d
  - T4d
  - T5d
  - T6d
  - T7d
  - T8d
  - T9d
  - T10d

Columns shared by flood-events and precipitation files:
  - EventID


==========================================================================================
3. EXISTING WB LABEL FILE TEMPORAL AUDIT
==========================================================================================

FILE:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\data\generated\wb_flood_labels_2018_2024_enriched.csv
Shape: (700, 12)
Columns:
  - district
  - year
  - month
  - dfsi_score
  - rain_lag_t1
  - rain_lag_t3
  - rain_lag_t7
  - rain_sum_3d
  - rain_sum_7d
  - rain_sum_14d
  - flood
  - elevation

First 5 rows:
  district  year  month  dfsi_score  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d  flood  elevation
Alipurduar  2018      6   12.287154         2.30        87.03         1.49        33.93       272.21        489.13      0       92.0
Alipurduar  2018      7   12.287154         0.00        31.44        36.27         3.82        38.45         83.89      0       92.0
Alipurduar  2018      8   12.287154         1.81         9.57         0.00        11.07        48.38         76.97      0       92.0
Alipurduar  2018      9   12.287154         3.58        89.86        32.28        87.49       186.46        272.15      0       92.0
Alipurduar  2018     10   12.287154         0.00         0.00         0.00         0.00         0.00         35.88      0       92.0

Potential event/date columns:
  <none>

FILE:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\ml-training\wb_flood_labels_2018_2024_enriched.csv
Shape: (797, 8)
Columns:
  - year
  - month
  - month_name
  - district
  - flood
  - event_type
  - notes
  - flood_extent_pct

First 5 rows:
 year  month month_name   district  flood event_type                      notes  flood_extent_pct
 2018    6.0       June Alipurduar      0        NaN       No significant flood           0.00243
 2018    7.0       July Alipurduar      0        NaN       No significant flood           0.00243
 2018    8.0     August Alipurduar      1    Monsoon           Monsoon flooding           0.00243
 2018    9.0  September Alipurduar      1    Monsoon Continued monsoon flooding           0.00243
 2018   10.0    October Alipurduar      0        NaN             Water receding           0.00243

Potential event/date columns:
  - event_type


==========================================================================================
4. AUDIT INTERPRETATION
==========================================================================================
Rasters inspected: 8
Rasters with obvious temporal metadata keywords: 0

RESULT:
  The raster files appear to provide spatial flood extent snapshots only.
  Their filenames identify the YEAR, but the raster metadata does not expose an event/acquisition date.

Therefore:
  - We should NOT invent an event date.
  - The current peak-rainfall-month assignment remains a proxy.
  - The next possible source of actual event timing is an external event dataset.

IMPORTANT:
  This diagnostic does not determine that any IndoFloods event corresponds to a particular WB raster.
  A spatial/temporal join must be demonstrated before IndoFloods can be used as WB ground truth.


==========================================================================================
AUDIT COMPLETE
==========================================================================================

Raster metadata report:
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_temporal_raster_metadata.csv
```

## scripts\diagnose_flood_threshold_sensitivity.py

```text
==========================================================================================
FLOOD-COVERAGE THRESHOLD SENSITIVITY DIAGNOSTIC
==========================================================================================

READ-ONLY.

Current production threshold: 2.0%

Thresholds being tested:
  0.5%
  1.0%
  1.5%
  2.0% <- CURRENT
  2.5%
  3.0%
  5.0%

Loading WB district boundaries...
District column: district
District polygons: 20

Processing raster:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2018.tif
  CRS: EPSG:4326
  Size: 4565 x 6363
  Resolution: (0.0008983152841195215, 0.0008983152841195215)

Processing raster:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2019.tif
  CRS: EPSG:4326
  Size: 4565 x 6363
  Resolution: (0.0008983152841195215, 0.0008983152841195215)

Processing raster:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2020.tif
  CRS: EPSG:4326
  Size: 4565 x 6363
  Resolution: (0.0008983152841195215, 0.0008983152841195215)

Processing raster:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2021.tif
  CRS: EPSG:4326
  Size: 4565 x 6363
  Resolution: (0.0008983152841195215, 0.0008983152841195215)

Processing raster:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2022.tif
  CRS: EPSG:4326
  Size: 4565 x 6363
  Resolution: (0.0008983152841195215, 0.0008983152841195215)

Processing raster:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2023.tif
  CRS: EPSG:4326
  Size: 4565 x 6363
  Resolution: (0.0008983152841195215, 0.0008983152841195215)

Processing raster:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2024.tif
  CRS: EPSG:4326
  Size: 4565 x 6363
  Resolution: (0.0008983152841195215, 0.0008983152841195215)

Processing raster:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2025.tif
  CRS: EPSG:4326
  Size: 4565 x 6363
  Resolution: (0.0008983152841195215, 0.0008983152841195215)

Calculated flood coverage for 160 district-years.

==========================================================================================
POSITIVE DISTRICTS BY YEAR AND THRESHOLD
==========================================================================================
threshold_percent  0.5  1.0  1.5  2.0  2.5  3.0  5.0
year                                                
2018                16   11    8    4    2    2    1
2019                18   17   17   15   14   14   13
2020                18   17   15   12   11    9    6
2021                 5    3    3    2    2    2    2
2022                14   13   10   10    8    7    2
2023                 4    2    1    0    0    0    0
2024                 5    4    4    3    2    2    1
2025                17   15   14   11    9    9    3

==========================================================================================
TOTAL POSITIVE DISTRICT-YEARS
==========================================================================================
  0.5% : 97
  1.0% : 82
  1.5% : 72
  2.0% : 57
  2.5% : 48
  3.0% : 45
  5.0% : 28

==========================================================================================
DISTRICT-YEARS NEAR THE CURRENT 2% THRESHOLD
==========================================================================================
 year          district  flood_percent  flood_pixels  total_pixels
 2018             Nadia       1.598718          6866        429469
 2018 Paschim Medinipur       1.662192         16982       1021663
 2018       Murshidabad       1.733758         10329        595758
 2018   Purba Medinipur       1.787502          7715        431608
 2018           Kolkata       2.037334           203          9964
 2018           Hooghly       2.172743          7468        343713
 2018             Malda       3.669956         14701        400577
 2019       Cooch Behar       1.589025          6028        379352
 2019        Jalpaiguri       1.645725          6258        380258
 2019 North 24 Parganas       2.446850         15473        632364
 2019    Uttar Dinajpur       4.976374         18662        375012
 2020  Dakshin Dinajpur       1.536370          3616        235360
 2020            Howrah       1.563098          2449        156676
 2020           Bankura       1.793536         13647        760899
 2020    Uttar Dinajpur       2.255928          8460        375012
 2020           Kolkata       2.519069           251          9964
 2020 North 24 Parganas       2.735292         17297        632364
 2020       Cooch Behar       3.180951         12067        379352
 2020   Purba Bardhaman       3.421744         26380        770952
 2020   Purba Medinipur       3.543261         15293        431608
 2021       Cooch Behar       1.951486          7403        379352
 2022             Nadia       2.197132          9436        429469
 2022   Purba Bardhaman       2.228025         17177        770952
 2022           Hooghly       2.821540          9698        343713
 2022 Paschim Medinipur       3.032703         30984       1021663
 2022  Dakshin Dinajpur       3.604266          8483        235360
 2022 North 24 Parganas       4.172281         26384        632364
 2022             Malda       4.470302         17907        400577
 2022       Murshidabad       4.906522         29231        595758
 2023       Cooch Behar       1.834708          6960        379352
 2024             Nadia       1.786159          7671        429469
 2024       Cooch Behar       2.105960          7989        379352
 2024 South 24 Parganas       4.754120         28500        599480
 2025       Cooch Behar       1.665735          6319        379352
 2025 North 24 Parganas       1.859056         11756        632364
 2025           Birbhum       1.897095          9499        500713
 2025           Kolkata       2.167804           216          9964
 2025  Dakshin Dinajpur       2.257818          5314        235360
 2025   Purba Bardhaman       3.065561         23634        770952
 2025 Paschim Medinipur       3.156912         32253       1021663
 2025            Howrah       3.325334          5210        156676
 2025   Purba Medinipur       3.904005         16850        431608
 2025             Nadia       4.056637         17422        429469
 2025           Hooghly       4.426367         15214        343713

==========================================================================================
2025 THRESHOLD SENSITIVITY
==========================================================================================
         district  flood_percent  flood_at_0.5pct  flood_at_1.0pct  flood_at_1.5pct  flood_at_2.0pct  flood_at_2.5pct  flood_at_3.0pct  flood_at_5.0pct
            Malda      10.136378                1                1                1                1                1                1                1
      Murshidabad       8.904119                1                1                1                1                1                1                1
   Uttar Dinajpur       5.916611                1                1                1                1                1                1                1
          Hooghly       4.426367                1                1                1                1                1                1                0
            Nadia       4.056637                1                1                1                1                1                1                0
  Purba Medinipur       3.904005                1                1                1                1                1                1                0
           Howrah       3.325334                1                1                1                1                1                1                0
Paschim Medinipur       3.156912                1                1                1                1                1                1                0
  Purba Bardhaman       3.065561                1                1                1                1                1                1                0
 Dakshin Dinajpur       2.257818                1                1                1                1                0                0                0
          Kolkata       2.167804                1                1                1                1                0                0                0
          Birbhum       1.897095                1                1                1                0                0                0                0
North 24 Parganas       1.859056                1                1                1                0                0                0                0
      Cooch Behar       1.665735                1                1                1                0                0                0                0
       Jalpaiguri       1.439286                1                1                0                0                0                0                0
          Bankura       0.961231                1                0                0                0                0                0                0
South 24 Parganas       0.546807                1                0                0                0                0                0                0
          Purulia       0.270356                0                0                0                0                0                0                0
       Alipurduar       0.269464                0                0                0                0                0                0                0
       Darjeeling       0.111620                0                0                0                0                0                0                0

==========================================================================================
DISTRICTS THAT CHANGE STATUS AROUND 2%
==========================================================================================
 year          district  flood_percent  flood_at_1.0pct  flood_at_1.5pct  flood_at_2.0pct  flood_at_2.5pct  flood_at_3.0pct
 2018  Dakshin Dinajpur       1.014191                1                0                0                0                0
 2018            Howrah       1.122061                1                0                0                0                0
 2018           Hooghly       2.172743                1                1                1                0                0
 2018       Cooch Behar       1.144320                1                0                0                0                0
 2018           Kolkata       2.037334                1                1                1                0                0
 2018       Murshidabad       1.733758                1                1                0                0                0
 2018             Nadia       1.598718                1                1                0                0                0
 2018 Paschim Medinipur       1.662192                1                1                0                0                0
 2018   Purba Medinipur       1.787502                1                1                0                0                0
 2019        Jalpaiguri       1.645725                1                1                0                0                0
 2019       Cooch Behar       1.589025                1                1                0                0                0
 2019 North 24 Parganas       2.446850                1                1                1                0                0
 2020           Bankura       1.793536                1                1                0                0                0
 2020  Dakshin Dinajpur       1.536370                1                1                0                0                0
 2020            Howrah       1.563098                1                1                0                0                0
 2020        Jalpaiguri       1.432186                1                0                0                0                0
 2020           Kolkata       2.519069                1                1                1                1                0
 2020 North 24 Parganas       2.735292                1                1                1                1                0
 2020 South 24 Parganas       1.142824                1                0                0                0                0
 2020    Uttar Dinajpur       2.255928                1                1                1                0                0
 2021       Cooch Behar       1.951486                1                1                0                0                0
 2022   Purba Bardhaman       2.228025                1                1                1                0                0
 2022            Howrah       1.131635                1                0                0                0                0
 2022           Hooghly       2.821540                1                1                1                1                0
 2022           Kolkata       1.264552                1                0                0                0                0
 2022             Nadia       2.197132                1                1                1                0                0
 2022    Uttar Dinajpur       1.464486                1                0                0                0                0
 2023       Cooch Behar       1.834708                1                1                0                0                0
 2023 North 24 Parganas       1.312219                1                0                0                0                0
 2024       Cooch Behar       2.105960                1                1                1                0                0
 2024             Nadia       1.786159                1                1                0                0                0
 2025           Birbhum       1.897095                1                1                0                0                0
 2025  Dakshin Dinajpur       2.257818                1                1                1                0                0
 2025        Jalpaiguri       1.439286                1                0                0                0                0
 2025       Cooch Behar       1.665735                1                1                0                0                0
 2025           Kolkata       2.167804                1                1                1                0                0
 2025 North 24 Parganas       1.859056                1                1                0                0                0

==========================================================================================
2025 DISTRICTS NEAR THE 2% THRESHOLD
==========================================================================================
         district  flood_percent  flood_at_1.0pct  flood_at_1.5pct  flood_at_2.0pct  flood_at_2.5pct  flood_at_3.0pct  flood_at_5.0pct
          Hooghly       4.426367                1                1                1                1                1                0
            Nadia       4.056637                1                1                1                1                1                0
  Purba Medinipur       3.904005                1                1                1                1                1                0
           Howrah       3.325334                1                1                1                1                1                0
Paschim Medinipur       3.156912                1                1                1                1                1                0
  Purba Bardhaman       3.065561                1                1                1                1                1                0
 Dakshin Dinajpur       2.257818                1                1                1                0                0                0
          Kolkata       2.167804                1                1                1                0                0                0
          Birbhum       1.897095                1                1                0                0                0                0
North 24 Parganas       1.859056                1                1                0                0                0                0
      Cooch Behar       1.665735                1                1                0                0                0                0
       Jalpaiguri       1.439286                1                0                0                0                0                0

==========================================================================================
REPORTS WRITTEN
==========================================================================================
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_threshold_sensitivity_districts.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_threshold_sensitivity_summary.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\flood_threshold_sensitivity_changes.csv

==========================================================================================
DIAGNOSTIC COMPLETE
==========================================================================================

No production files were changed.
```

## scripts\diagnose_historical_rainfall_windows.py

```text
================================================================================
HISTORICAL FLOOD RAINFALL-WINDOW DIAGNOSTIC
================================================================================

This is READ-ONLY.
No labels, models, or config files will be modified.

Loading WB district lookup...
[district_lookup] loading WB shapefile: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp
[district_lookup] loading DFSI.csv: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\proneness\DFSI.csv
[district_lookup] DFSI district column: Unnamed: 0
[district_lookup] DFSI score column: DFSI
[district_lookup] checking WB district -> DFSI matches ...
[district_lookup] Alipurduar -> DFSI 12.287154
[district_lookup] Bankura -> DFSI 17.319553
[district_lookup] Birbhum -> DFSI 16.588414
[district_lookup] Cooch Behar -> DFSI 17.045878
[district_lookup] Dakshin Dinajpur -> DFSI 16.243608
[district_lookup] Darjeeling -> DFSI 18.018981
[district_lookup] Hooghly -> DFSI 17.486188
[district_lookup] Howrah -> DFSI 16.963763
[district_lookup] Jalpaiguri -> DFSI 18.003036
[district_lookup] Kolkata -> DFSI 15.957336
[district_lookup] Malda -> DFSI 18.258130
[district_lookup] Murshidabad -> DFSI 18.910884
[district_lookup] Nadia -> DFSI 17.534500
[district_lookup] North 24 Parganas -> DFSI 18.770538
[district_lookup] Paschim Medinipur -> DFSI 17.869046
[district_lookup] Purba Bardhaman -> DFSI 15.321666
[district_lookup] Purba Medinipur -> DFSI 18.370426
[district_lookup] Purulia -> DFSI 13.909342
[district_lookup] South 24 Parganas -> DFSI 15.125565
[district_lookup] Uttar Dinajpur -> DFSI 14.792903
[district_lookup] ready -- 20 WB district polygons loaded.

Loading rainfall lookup...
[rainfall_lookup] preloading annual grids 2018-2024 ...
[rainfall_lookup] ready.

Building 2018-2024 historical rainfall-window dataset...
Historical label rows available: 700
  Processing historical row 1/700 ...
  Processing historical row 101/700 ...
  Processing historical row 201/700 ...
  Processing historical row 301/700 ...
  Processing historical row 401/700 ...
  Processing historical row 501/700 ...
  Processing historical row 601/700 ...

Historical diagnostic rows: 700
Historical flood rows: 27
Historical non-flood rows: 673


================================================================================
HISTORICAL RAINFALL-WINDOW COMPARISON
================================================================================

Flood-month rows    : 27
Non-flood rows      : 673
           feature  flood_mean  nonflood_mean  flood_median  nonflood_median
 day28_rain_sum_3d       34.50          33.29         21.76            15.03
 day28_rain_sum_7d       93.22          73.61         88.67            48.38
day28_rain_sum_14d      186.90         140.86        177.83            95.13
            max_3d      127.07         108.52        113.14            81.77
            max_7d      180.27         154.63        170.32           114.74
           max_14d      259.98         209.70        245.30           151.55
      wider_max_3d      129.67         144.16        113.14           108.88
      wider_max_7d      182.92         208.09        171.58           166.00
     wider_max_14d      265.80         288.96        245.30           222.91


================================================================================
DAY-28 WINDOW GAP
================================================================================

3-day window:
  Flood months with stronger window than day-28: 27/27
  Flood months where max >= 2x day-28: 21/27
  Flood months where day-28 window = 0 but month had rainfall: 1/27

7-day window:
  Flood months with stronger window than day-28: 27/27
  Flood months where max >= 2x day-28: 13/27
  Flood months where day-28 window = 0 but month had rainfall: 0/27

14-day window:
  Flood months with stronger window than day-28: 26/27
  Flood months where max >= 2x day-28: 3/27
  Flood months where day-28 window = 0 but month had rainfall: 0/27


================================================================================
HISTORICAL FLOOD MONTHS
================================================================================
 year  month          district  monthly_total  day28_rain_sum_3d  day28_rain_sum_7d  day28_rain_sum_14d  max_3d  max_7d  max_14d max_3d_start max_3d_end max_7d_start max_7d_end max_14d_start max_14d_end
 2019      8           Bankura         210.54              20.54              56.48              107.91   48.17   76.39   131.35   2019-08-13 2019-08-15   2019-08-12 2019-08-18    2019-08-05  2019-08-18
 2019      7           Birbhum         146.37               7.20              97.97               98.26   90.91  101.64   120.53   2019-07-24 2019-07-26   2019-07-24 2019-07-30    2019-07-12  2019-07-25
 2019      7  Dakshin Dinajpur         226.10              29.57              98.60              163.69   69.03  104.62   163.69   2019-07-23 2019-07-25   2019-07-19 2019-07-25    2019-07-15  2019-07-28
 2019      8           Hooghly         270.40              16.73              53.12              130.06   75.90  115.87   179.37   2019-08-13 2019-08-15   2019-08-13 2019-08-19    2019-08-13  2019-08-26
 2019      8            Howrah         540.83              21.76              80.24              301.02  197.29  298.05   417.45   2019-08-17 2019-08-19   2019-08-13 2019-08-19    2019-08-05  2019-08-18
 2019      9           Kolkata         249.24              50.65              69.13              103.87   99.02  130.13   165.01   2019-09-27 2019-09-29   2019-09-24 2019-09-30    2019-09-17  2019-09-30
 2019      7             Malda         329.71              30.02             116.37              176.95   86.36  126.89   204.95   2019-07-23 2019-07-25   2019-07-08 2019-07-14    2019-07-11  2019-07-24
 2019      7       Murshidabad         199.80               8.78              82.42               90.44   73.64   89.65   120.85   2019-07-23 2019-07-25   2019-07-24 2019-07-30    2019-07-12  2019-07-25
 2019      8             Nadia         252.95              12.30              30.91              114.94   80.28  130.09   192.10   2019-08-13 2019-08-15   2019-08-12 2019-08-18    2019-08-04  2019-08-17
 2019      8 Paschim Medinipur         476.77              86.05             137.83              270.15  127.21  256.28   353.73   2019-08-12 2019-08-14   2019-08-12 2019-08-18    2019-08-13  2019-08-26
 2019      9   Purba Bardhaman         262.89              45.33              87.83               87.83  100.69  171.58   178.89   2019-09-27 2019-09-29   2019-09-23 2019-09-29    2019-09-17  2019-09-30
 2019      8   Purba Medinipur         564.65              32.63              94.71              342.81  183.82  318.77   427.85   2019-08-17 2019-08-19   2019-08-13 2019-08-19    2019-08-06  2019-08-19
 2019      8 South 24 Parganas         399.46              20.83              74.64              229.02  126.80  204.83   297.49   2019-08-16 2019-08-18   2019-08-12 2019-08-18    2019-08-06  2019-08-19
 2020      7           Birbhum         501.44               0.00             121.79              273.92  207.50  269.21   414.90   2020-07-20 2020-07-22   2020-07-18 2020-07-24    2020-07-10  2020-07-23
 2020      8           Hooghly         394.11              62.36             137.80              245.20  113.14  158.22   245.20   2020-08-05 2020-08-07   2020-08-21 2020-08-27    2020-08-15  2020-08-28
 2020      6             Malda         366.99              21.88              56.23              224.00  122.05  204.15   280.03   2020-06-17 2020-06-19   2020-06-13 2020-06-19    2020-06-06  2020-06-19
 2020      7       Murshidabad         317.06               3.50              74.14              187.14  155.56  182.31   245.30   2020-07-20 2020-07-22   2020-07-19 2020-07-25    2020-07-10  2020-07-23
 2020      7             Nadia         300.58               9.60              88.67              155.11   99.71  129.70   208.34   2020-07-21 2020-07-23   2020-07-19 2020-07-25    2020-07-12  2020-07-25
 2020      8 Paschim Medinipur         391.71              94.53             145.44              321.33  145.45  206.58   321.50   2020-08-19 2020-08-21   2020-08-20 2020-08-26    2020-08-14  2020-08-27
 2021      7 North 24 Parganas         612.36              80.65             149.19              259.67  248.36  326.13   447.92   2021-07-28 2021-07-30   2021-07-24 2021-07-30    2021-07-18  2021-07-31
 2021      7 South 24 Parganas         653.22             101.38             174.42              287.67  298.86  382.46   506.63   2021-07-28 2021-07-30   2021-07-24 2021-07-30    2021-07-18  2021-07-31
 2022      8             Malda         182.10               0.30              15.77               30.05   59.95   83.62    92.10   2022-08-29 2022-08-31   2022-08-01 2022-08-07    2022-08-01  2022-08-14
 2022      9       Murshidabad         211.85               5.31               6.97               58.69   70.03  109.67   183.09   2022-09-13 2022-09-15   2022-09-10 2022-09-16    2022-09-03  2022-09-16
 2022      8   Purba Medinipur         345.63               7.38              48.00              185.71  106.30  146.92   259.52   2022-08-19 2022-08-21   2022-08-19 2022-08-25    2022-08-07  2022-08-20
 2022      8 South 24 Parganas         384.47               1.35             102.38              172.80  133.85  177.88   298.00   2022-08-10 2022-08-12   2022-08-09 2022-08-15    2022-08-11  2022-08-24
 2024      8 North 24 Parganas         461.36              66.22             129.17              177.83  142.79  170.32   279.82   2024-08-02 2024-08-04   2024-08-01 2024-08-07    2024-08-01  2024-08-14
 2024      8 South 24 Parganas         542.36              94.73             186.76              250.35  168.30  195.45   283.75   2024-08-01 2024-08-03   2024-08-01 2024-08-07    2024-08-01  2024-08-14


================================================================================
BUILDING 2025 TARGET CASES
================================================================================
 year  month    district  monthly_total  day28_rain_sum_3d  day28_rain_sum_7d  day28_rain_sum_14d  max_3d  max_7d  max_14d  wider_max_3d  wider_max_7d  wider_max_14d
 2025      9       Malda         146.22               0.48              10.34               71.44   46.85   84.85   129.06         46.85         84.85         129.06
 2025      8 Murshidabad         167.61               0.00             113.66              151.84  102.49  122.95   151.84        102.49        122.95         151.84


================================================================================
2025 TARGETS — NEAREST HISTORICAL FLOOD MONTHS
================================================================================
 target_year  target_month target_district  rank  historical_year  historical_month historical_district  distance  target_day28_3d  historical_day28_3d  target_day28_7d  historical_day28_7d  target_day28_14d  historical_day28_14d  target_max_3d  historical_max_3d  target_max_7d  historical_max_7d  target_max_14d  historical_max_14d
        2025             9           Malda     1             2022                 9         Murshidabad     0.607            0.480                5.310           10.340                6.970            71.440                58.690         46.850             70.035         84.853            109.666         129.060             183.093
        2025             9           Malda     2             2022                 8               Malda     0.689            0.480                0.300           10.340               15.770            71.440                30.050         46.850             59.946         84.853             83.615         129.060              92.099
        2025             9           Malda     3             2019                 8             Bankura     0.737            0.480               20.540           10.340               56.480            71.440               107.910         46.850             48.172         84.853             76.387         129.060             131.348
        2025             9           Malda     4             2019                 8               Nadia     0.951            0.480               12.300           10.340               30.910            71.440               114.940         46.850             80.278         84.853            130.090         129.060             192.097
        2025             9           Malda     5             2019                 8             Hooghly     0.983            0.480               16.730           10.340               53.120            71.440               130.060         46.850             75.900         84.853            115.875         129.060             179.373
        2025             8     Murshidabad     1             2020                 7               Nadia     0.546            0.000                9.600          113.660               88.670           151.840               155.110        102.489             99.715        122.952            129.697         151.841             208.344
        2025             8     Murshidabad     2             2019                 7             Birbhum     0.559            0.000                7.200          113.660               97.970           151.840                98.260        102.489             90.909        122.952            101.644         151.841             120.534
        2025             8     Murshidabad     3             2019                 7               Malda     0.794            0.000               30.020          113.660              116.370           151.840               176.950        102.489             86.357        122.952            126.893         151.841             204.953
        2025             8     Murshidabad     4             2019                 7         Murshidabad     0.843            0.000                8.780          113.660               82.420           151.840                90.440        102.489             73.636        122.952             89.648         151.841             120.851
        2025             8     Murshidabad     5             2019                 7    Dakshin Dinajpur     0.862            0.000               29.570          113.660               98.600           151.840               163.690        102.489             69.029        122.952            104.624         151.841             163.692


================================================================================
REPORTS WRITTEN
================================================================================
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\historical_rainfall_window_diagnostic.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\historical_rainfall_window_summary.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\historical_rainfall_window_percentiles.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\2025_rainfall_window_comparison.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\2025_rainfall_window_nearest_floods.csv


================================================================================
DIAGNOSTIC COMPLETE
================================================================================

Interpretation reminder:
- This diagnostic does not select a new model.
- It does not select a threshold.
- It does not modify the production labels.
- It tests whether rainfall-event timing contains information that the fixed day-28 feature snapshot misses.
```

## scripts\diagnose_probability_separation.py

```text
======================================================================
WB MODEL PROBABILITY SEPARATION DIAGNOSTIC
======================================================================

Loading model...
Loading historical labels...
Rows: 700

Building district encoding...
[district_lookup] loading WB shapefile: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp
[district_lookup] loading DFSI.csv: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\proneness\DFSI.csv
[district_lookup] DFSI district column: Unnamed: 0
[district_lookup] DFSI score column: DFSI
[district_lookup] checking WB district -> DFSI matches ...
[district_lookup] Alipurduar -> DFSI 12.287154
[district_lookup] Bankura -> DFSI 17.319553
[district_lookup] Birbhum -> DFSI 16.588414
[district_lookup] Cooch Behar -> DFSI 17.045878
[district_lookup] Dakshin Dinajpur -> DFSI 16.243608
[district_lookup] Darjeeling -> DFSI 18.018981
[district_lookup] Hooghly -> DFSI 17.486188
[district_lookup] Howrah -> DFSI 16.963763
[district_lookup] Jalpaiguri -> DFSI 18.003036
[district_lookup] Kolkata -> DFSI 15.957336
[district_lookup] Malda -> DFSI 18.258130
[district_lookup] Murshidabad -> DFSI 18.910884
[district_lookup] Nadia -> DFSI 17.534500
[district_lookup] North 24 Parganas -> DFSI 18.770538
[district_lookup] Paschim Medinipur -> DFSI 17.869046
[district_lookup] Purba Bardhaman -> DFSI 15.321666
[district_lookup] Purba Medinipur -> DFSI 18.370426
[district_lookup] Purulia -> DFSI 13.909342
[district_lookup] South 24 Parganas -> DFSI 15.125565
[district_lookup] Uttar Dinajpur -> DFSI 14.792903
[district_lookup] ready -- 20 WB district polygons loaded.

======================================================================
OVERALL PROBABILITY DISTRIBUTION
======================================================================
Minimum : 0.0000
Maximum : 0.8900
Mean    : 0.0356
Median  : 0.0033

======================================================================
PROBABILITY BY TRUE LABEL
======================================================================

NEGATIVE
Rows   : 673
Mean   : 0.0137
Median : 0.0033
Min    : 0.0000
Max    : 0.4633

Percentiles:
0.25    0.000000
0.50    0.003333
0.75    0.010000
0.90    0.036667
0.95    0.061333
0.99    0.163200

POSITIVE
Rows   : 27
Mean   : 0.5793
Median : 0.6633
Min    : 0.0000
Max    : 0.8900

Percentiles:
0.25    0.605000
0.50    0.663333
0.75    0.725000
0.90    0.788000
0.95    0.804000
0.99    0.869200

======================================================================
HISTORICAL THRESHOLD DIAGNOSTIC
======================================================================
 Threshold    Pred+       TP       FP       FN
      0.01      234       26      208        1
      0.02      144       26      118        1
      0.03      111       25       86        2
      0.05       78       24       54        3
      0.10       42       23       19        4
      0.15       32       23        9        4
      0.20       27       22        5        5
      0.25       25       22        3        5
      0.30       23       22        1        5
      0.40       23       22        1        5
      0.50       22       22        0        5

======================================================================
HISTORICAL POSITIVE ROWS
======================================================================
 year  month          district  elevation  dfsi_score  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d  predicted_probability
 2019      8 Paschim Medinipur       27.0   17.869046         8.98         3.56         0.00        86.05       137.83        270.15               0.890000
 2019      7             Malda       30.0   18.258130        16.52        21.25         0.00        30.02       116.37        176.95               0.810000
 2019      7  Dakshin Dinajpur       33.0   16.243608        15.46         3.51         0.00        29.57        98.60        163.69               0.790000
 2019      8 South 24 Parganas        9.0   15.125565         6.20         7.42         2.17        20.83        74.64        229.02               0.786667
 2021      7 North 24 Parganas        0.0   18.770538        20.10         2.11         2.42        80.65       149.19        259.67               0.760000
 2019      8            Howrah        5.0   16.963763         1.03        16.75         0.82        21.76        80.24        301.02               0.756667
 2019      8   Purba Medinipur        4.0   18.370426         5.10         4.00         0.00        32.63        94.71        342.81               0.736667
 2020      8 Paschim Medinipur       27.0   17.869046        12.51         3.60        22.70        94.53       145.44        321.33               0.713333
 2019      7       Murshidabad       22.0   18.910884         2.64        55.60         0.00         8.78        82.42         90.44               0.703333
 2024      8 South 24 Parganas        9.0   15.125565        52.64        30.37        10.81        94.73       186.76        250.35               0.693333
 2020      8           Hooghly       14.0   17.486188        48.02         5.76        24.09        62.36       137.80        245.20               0.686667
 2021      7 South 24 Parganas        9.0   15.125565        20.34         3.20         1.93       101.38       174.42        287.67               0.683333
 2019      9   Purba Bardhaman       46.0   15.321666        13.62         7.80         0.00        45.33        87.83         87.83               0.670000
 2022      8 South 24 Parganas        9.0   15.125565         0.00         3.46         2.83         1.35       102.38        172.80               0.663333
 2022      8   Purba Medinipur        4.0   18.370426         0.15        24.85         7.33         7.38        48.00        185.71               0.653333
 2020      7           Birbhum       47.0   16.588414         0.00         0.00        88.51         0.00       121.79        273.92               0.646667
 2019      7           Birbhum       47.0   16.588414         0.38        90.38         0.00         7.20        97.97         98.26               0.636667
 2024      8 North 24 Parganas        0.0   18.770538        40.49        11.47         2.99        66.22       129.17        177.83               0.633333
 2020      7             Nadia       13.0   17.534500         0.00        16.48        42.36         9.60        88.67        155.11               0.630000
 2019      9           Kolkata       15.0   15.957336        43.42        18.19         0.45        50.65        69.13        103.87               0.606667
 2020      6             Malda       30.0   18.258130         2.75         1.50         3.69        21.88        56.23        224.00               0.603333
 2022      9       Murshidabad       22.0   18.910884         0.00         0.00         0.00         5.31         6.97         58.69               0.600000
 2020      7       Murshidabad       22.0   18.910884         3.50        13.05        75.98         3.50        74.14        187.14               0.160000
 2019      8           Hooghly       14.0   17.486188         0.53        27.02        10.90        16.73        53.12        130.06               0.070000
 2019      8             Nadia       13.0   17.534500         0.14        17.44         5.34        12.30        30.91        114.94               0.030000
 2019      8           Bankura       99.0   17.319553         9.09        17.58         0.00        20.54        56.48        107.91               0.026667
 2022      8             Malda       30.0   18.258130         0.00         0.00         3.32         0.30        15.77         30.05               0.000000

======================================================================
PROBABILITY BY YEAR
======================================================================
      rows  positives  mean_probability  max_probability  positive_mean_probability
year                                                                               
2018   100          0          0.007367         0.066667                        NaN
2019   100         13          0.087867         0.890000                   0.577949
2020   100          6          0.055500         0.713333                   0.573333
2021   100          2          0.028767         0.760000                   0.721667
2022   100          4          0.027200         0.663333                   0.479167
2023   100          0          0.014767         0.463333                        NaN
2024   100          2          0.027467         0.693333                   0.663333

Wrote C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\probability_separation_diagnostic.csv
```

## scripts\diagnose_rainfall_feature_variants.py

```text
==========================================================================================
RAINFALL FEATURE VARIANT TEMPORAL DIAGNOSTIC
==========================================================================================

READ-ONLY.

Feature variants:
  CURRENT:
      - rain_lag_t1
      - rain_lag_t3
      - rain_lag_t7
      - rain_sum_3d
      - rain_sum_7d
      - rain_sum_14d
  EVENT_MAX:
      - max_3d
      - max_7d
      - max_14d
  COMBINED:
      - rain_lag_t1
      - rain_lag_t3
      - rain_lag_t7
      - rain_sum_3d
      - rain_sum_7d
      - rain_sum_14d
      - max_3d
      - max_7d
      - max_14d

Loading labels:
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\data\generated\wb_flood_labels_2018_2024_enriched.csv
Loaded 700 rows.

Loading district lookup...
[district_lookup] loading WB shapefile: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\boundaries\west_bengal_districts.shp
[district_lookup] loading DFSI.csv: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\proneness\DFSI.csv
[district_lookup] DFSI district column: Unnamed: 0
[district_lookup] DFSI score column: DFSI
[district_lookup] checking WB district -> DFSI matches ...
[district_lookup] Alipurduar -> DFSI 12.287154
[district_lookup] Bankura -> DFSI 17.319553
[district_lookup] Birbhum -> DFSI 16.588414
[district_lookup] Cooch Behar -> DFSI 17.045878
[district_lookup] Dakshin Dinajpur -> DFSI 16.243608
[district_lookup] Darjeeling -> DFSI 18.018981
[district_lookup] Hooghly -> DFSI 17.486188
[district_lookup] Howrah -> DFSI 16.963763
[district_lookup] Jalpaiguri -> DFSI 18.003036
[district_lookup] Kolkata -> DFSI 15.957336
[district_lookup] Malda -> DFSI 18.258130
[district_lookup] Murshidabad -> DFSI 18.910884
[district_lookup] Nadia -> DFSI 17.534500
[district_lookup] North 24 Parganas -> DFSI 18.770538
[district_lookup] Paschim Medinipur -> DFSI 17.869046
[district_lookup] Purba Bardhaman -> DFSI 15.321666
[district_lookup] Purba Medinipur -> DFSI 18.370426
[district_lookup] Purulia -> DFSI 13.909342
[district_lookup] South 24 Parganas -> DFSI 15.125565
[district_lookup] Uttar Dinajpur -> DFSI 14.792903
[district_lookup] ready -- 20 WB district polygons loaded.

Preloading rainfall lookup...
[rainfall_lookup] preloading annual grids 2018-2024 ...
[rainfall_lookup] ready.

Rebuilding diagnostic rainfall features...
  processed 100/700
  processed 200/700
  processed 300/700
  processed 400/700
  processed 500/700
  processed 600/700
  processed 700/700

Diagnostic dataset:
 year   district  month  flood  rain_sum_3d  rain_sum_7d  rain_sum_14d  max_3d  max_7d  max_14d
 2018 Alipurduar      6      0        33.93       272.21        489.13  191.51  297.40   567.80
 2018 Alipurduar      7      0         3.82        38.45         83.89  306.41  485.57   507.26
 2018 Alipurduar      8      0        11.07        48.38         76.97  158.96  207.62   343.27
 2018 Alipurduar      9      0        87.49       186.46        272.15  226.19  473.46   510.13
 2018 Alipurduar     10      0         0.00         0.00         35.88   36.33   36.33    47.12
 2018    Bankura      6      0        42.60        64.29         71.54   67.02   79.80   148.10
 2018    Bankura      7      0        59.32        93.03        193.54   64.26  117.93   193.54
 2018    Bankura      8      0        19.46        24.83         54.78   39.68   56.10    89.17
 2018    Bankura      9      0         1.12         4.35         53.25   49.70   74.27    97.88
 2018    Bankura     10      0         0.00         0.00          0.00   17.65   20.02    20.02

Historical rows: 700
2025 rows: 0
Historical positives: 27

==========================================================================================
TEMPORAL VALIDATION
==========================================================================================


------------------------------------------------------------------------------------------
FEATURE VARIANT: CURRENT
------------------------------------------------------------------------------------------

Train <= 2019 -> Test 2020
  train rows=200 positives=13
  test rows=100 positives=6
  accuracy=0.9400 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=0 FN=6 TN=94
  mean_probability=0.0463 max_probability=0.4917

Train <= 2020 -> Test 2021
  train rows=300 positives=19
  test rows=100 positives=2
  accuracy=0.9600 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=2 FN=2 TN=96
  mean_probability=0.0878 max_probability=0.6156

Train <= 2021 -> Test 2022
  train rows=400 positives=21
  test rows=100 positives=4
  accuracy=0.9600 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=0 FN=4 TN=96
  mean_probability=0.0547 max_probability=0.4882

Train <= 2022 -> Test 2023
  train rows=500 positives=25
  test rows=100 positives=0
  accuracy=1.0000 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=0 FN=0 TN=100
  mean_probability=0.0840 max_probability=0.4800

Train <= 2023 -> Test 2024
  train rows=600 positives=25
  test rows=100 positives=2
  accuracy=0.9500 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=3 FN=2 TN=95
  mean_probability=0.0992 max_probability=0.5552


------------------------------------------------------------------------------------------
FEATURE VARIANT: EVENT_MAX
------------------------------------------------------------------------------------------

Train <= 2019 -> Test 2020
  train rows=200 positives=13
  test rows=100 positives=6
  accuracy=0.9400 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=0 FN=6 TN=94
  mean_probability=0.1391 max_probability=0.4762

Train <= 2020 -> Test 2021
  train rows=300 positives=19
  test rows=100 positives=2
  accuracy=0.9500 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=3 FN=2 TN=95
  mean_probability=0.1336 max_probability=0.7460

Train <= 2021 -> Test 2022
  train rows=400 positives=21
  test rows=100 positives=4
  accuracy=0.9600 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=0 FN=4 TN=96
  mean_probability=0.0795 max_probability=0.4290

Train <= 2022 -> Test 2023
  train rows=500 positives=25
  test rows=100 positives=0
  accuracy=1.0000 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=0 FN=0 TN=100
  mean_probability=0.0767 max_probability=0.4677

Train <= 2023 -> Test 2024
  train rows=600 positives=25
  test rows=100 positives=2
  accuracy=0.9600 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=2 FN=2 TN=96
  mean_probability=0.0712 max_probability=0.5563


------------------------------------------------------------------------------------------
FEATURE VARIANT: COMBINED
------------------------------------------------------------------------------------------

Train <= 2019 -> Test 2020
  train rows=200 positives=13
  test rows=100 positives=6
  accuracy=0.9300 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=1 FN=6 TN=93
  mean_probability=0.0511 max_probability=0.5165

Train <= 2020 -> Test 2021
  train rows=300 positives=19
  test rows=100 positives=2
  accuracy=0.9700 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=1 FN=2 TN=97
  mean_probability=0.0957 max_probability=0.5697

Train <= 2021 -> Test 2022
  train rows=400 positives=21
  test rows=100 positives=4
  accuracy=0.9600 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=0 FN=4 TN=96
  mean_probability=0.0563 max_probability=0.3592

Train <= 2022 -> Test 2023
  train rows=500 positives=25
  test rows=100 positives=0
  accuracy=0.9900 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=1 FN=0 TN=99
  mean_probability=0.0796 max_probability=0.5255

Train <= 2023 -> Test 2024
  train rows=600 positives=25
  test rows=100 positives=2
  accuracy=0.9800 precision=0.0000 recall=0.0000 f1=0.0000
  TP=0 FP=0 FN=2 TN=98
  mean_probability=0.0878 max_probability=0.4647

==========================================================================================
AGGREGATE TEMPORAL RESULTS
==========================================================================================
  variant  test_rows  test_positives  accuracy  precision  recall  f1  total_tp  total_fp  total_fn  total_tn  mean_probability  max_probability
  CURRENT        500              14     0.962        0.0     0.0 0.0         0         5        14       481          0.074409         0.615587
EVENT_MAX        500              14     0.962        0.0     0.0 0.0         0         5        14       481          0.100021         0.746042
 COMBINED        500              14     0.966        0.0     0.0 0.0         0         3        14       483          0.074124         0.569730

==========================================================================================
FEATURE IMPORTANCE
==========================================================================================

CURRENT:
     feature  importance
rain_sum_14d    0.256620
 rain_sum_7d    0.230969
 rain_lag_t3    0.192965
 rain_sum_3d    0.145738
 rain_lag_t1    0.087074
 rain_lag_t7    0.086634

EVENT_MAX:
feature  importance
max_14d    0.357394
 max_7d    0.325124
 max_3d    0.317481

COMBINED:
     feature  importance
 rain_sum_7d    0.155711
rain_sum_14d    0.150751
 rain_lag_t3    0.137184
      max_3d    0.127682
      max_7d    0.115930
     max_14d    0.113507
 rain_sum_3d    0.094765
 rain_lag_t7    0.059455
 rain_lag_t1    0.045015

==========================================================================================
2025 DIAGNOSTIC PROBABILITIES
==========================================================================================

Building independent 2025 diagnostic rows...
  Malda month=9 day28_3d=0.48 day28_7d=10.34 day28_14d=71.44 max_3d=46.85 max_7d=84.85 max_14d=129.06
  Murshidabad month=8 day28_3d=0.00 day28_7d=113.66 day28_14d=151.84 max_3d=102.49 max_7d=122.95 max_14d=151.84
2025 diagnostic rows constructed: 2

  Variant: CURRENT
    Malda 09/2025: probability=0.0797
    Murshidabad 08/2025: probability=0.1186

  Variant: EVENT_MAX
    Malda 09/2025: probability=0.0875
    Murshidabad 08/2025: probability=0.0063

  Variant: COMBINED
    Malda 09/2025: probability=0.1254
    Murshidabad 08/2025: probability=0.0316

REPORTS WRITTEN
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\rainfall_feature_variant_temporal.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\rainfall_feature_variant_importance.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\rainfall_feature_variant_2025_probabilities.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\rainfall_feature_variant_diagnostic.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\rainfall_feature_variant_2025_features.csv

==========================================================================================
DIAGNOSTIC COMPLETE
==========================================================================================

No production files were changed.
```

## scripts\diagnose_spatial_label_quality.py

```text
==========================================================================================
SPATIAL LABEL QUALITY DIAGNOSTIC
==========================================================================================

READ-ONLY.

Current flood-label threshold: 2.0%

This diagnostic compares district-level flood labels with centroid-based spatial representation.

Loading WB district boundaries...
District column: district
District count: 20
District CRS: EPSG:4326

==========================================================================================
CALCULATING SPATIAL ELEVATION STATISTICS
==========================================================================================
DEM CRS: EPSG:4326
DEM size: 18001 x 25201
DEM resolution: (0.0002777777777777778, 0.0002777777777777778)

Elevation statistics calculated for 20 districts.

Processing flood raster for 2018:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2018.tif

Processing flood raster for 2019:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2019.tif

Processing flood raster for 2020:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2020.tif

Processing flood raster for 2021:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2021.tif

Processing flood raster for 2022:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2022.tif

Processing flood raster for 2023:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2023.tif

Processing flood raster for 2024:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2024.tif

Processing flood raster for 2025:
  C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\data-lake\flood_extent\WB_flood_2025.tif

==========================================================================================
OVERALL SPATIAL DATASET
==========================================================================================
District-years: 160
Positive district-years at 2.0%: 57
Negative district-years: 103

==========================================================================================
FLOODED-AREA CENTROID VS DISTRICT CENTROID
==========================================================================================
Positive district-years: 57
Mean distance: 12.31 km
Median distance: 10.77 km
Minimum distance: 0.32 km
Maximum distance: 38.31 km

Distance categories:
centroid_distance_class
close    57

==========================================================================================
POSITIVE DISTRICT-YEARS WITH LARGEST CENTROID DISPLACEMENT
==========================================================================================
 year          district  flood_percent  centroid_distance_km  district_centroid_lon  district_centroid_lat  flood_centroid_lon  flood_centroid_lat
 2020 North 24 Parganas       2.735292             38.306470              88.778291              22.463699           88.776725           22.808194
 2022   Purba Bardhaman       2.228025             27.165264              87.763254              23.425332           87.999399           23.312670
 2019           Bankura       7.159032             26.322926              87.129966              23.138207           87.381114           23.086406
 2022 Paschim Medinipur       3.032703             26.076242              87.262407              22.410423           87.462561           22.266478
 2021 South 24 Parganas       6.445920             24.723666              88.416060              22.114312           88.578568           22.278011
 2019 North 24 Parganas       2.446850             23.687943              88.778291              22.463699           88.658640           22.645830
 2025 Paschim Medinipur       3.156912             23.218463              87.262407              22.410423           87.482939           22.455686
 2019    Uttar Dinajpur       4.976374             22.890495              88.157162              25.873894           88.144419           25.668356
 2020   Purba Bardhaman       3.421744             22.419136              87.763254              23.425332           87.947453           23.315514
 2025   Purba Bardhaman       3.065561             22.070556              87.763254              23.425332           87.970425           23.368373
 2024 North 24 Parganas       5.800140             21.988639              88.778291              22.463699           88.837783           22.653662
 2019   Purba Bardhaman      26.566116             21.415108              87.763254              23.425332           87.953588           23.344270
 2020 Paschim Medinipur       6.061784             19.641671              87.262407              22.410423           87.446517           22.363279
 2019 Paschim Medinipur      13.841453             19.501902              87.262407              22.410423           87.449638           22.438807
 2024 South 24 Parganas       4.754120             18.470689              88.416060              22.114312           88.557814           22.216089
 2020   Purba Medinipur       3.543261             18.349245              87.774335              22.026699           87.596744           22.015458
 2020    Uttar Dinajpur       2.255928             18.205390              88.157162              25.873894           88.116500           25.714315
 2020             Nadia       7.977526             17.819222              88.517220              23.476800           88.489444           23.635017
 2022   Purba Medinipur       7.525347             14.318079              87.774335              22.026699           87.688213           21.925693
 2025    Uttar Dinajpur       5.916611             14.216242              88.157162              25.873894           88.117485           25.751135

==========================================================================================
CENTROID ELEVATION VS DISTRICT-WIDE ELEVATION
==========================================================================================
         district  centroid_elevation  district_elevation_mean  district_elevation_median  district_elevation_std  centroid_minus_mean_elevation  centroid_abs_difference_elevation  centroid_to_mean_elevation_ratio
       Darjeeling              1623.0               914.038558                      746.0              765.281425                     708.961442                         708.961442                          1.775636
       Alipurduar                92.0               131.321363                       85.0              163.875543                     -39.321363                          39.321363                          0.700571
       Jalpaiguri                93.0               123.609060                      102.0               59.085983                     -30.609060                          30.609060                          0.752372
          Purulia               201.0               227.667508                      218.0               73.954867                     -26.667508                          26.667508                          0.882866
Paschim Medinipur                27.0                48.134970                       40.0               40.734872                     -21.134970                          21.134970                          0.560923
          Birbhum                47.0                53.632902                       47.0               23.511303                      -6.632902                           6.632902                          0.876328
North 24 Parganas                 0.0                 5.984276                        5.0                3.896690                      -5.984276                           5.984276                          0.000000
          Kolkata                15.0                 9.036647                        9.0                3.568318                       5.963353                           5.963353                          1.659908
South 24 Parganas                 9.0                 4.624416                        4.0                2.436266                       4.375584                           4.375584                          1.946192
 Dakshin Dinajpur                33.0                29.329509                       29.0                3.457229                       3.670491                           3.670491                          1.125147
   Uttar Dinajpur                43.0                46.067722                       40.0               15.926026                      -3.067722                           3.067722                          0.933408
          Bankura                99.0                96.251477                       92.0               40.300562                       2.748523                           2.748523                          1.028556
           Howrah                 5.0                 6.904013                        7.0                3.522440                      -1.904013                           1.904013                          0.724216
  Purba Medinipur                 4.0                 5.706061                        5.0                2.730829                      -1.706061                           1.706061                          0.701009
            Malda                30.0                28.690479                       28.0                5.228099                       1.309521                           1.309521                          1.045643
      Cooch Behar                49.0                47.943958                       46.0               11.190482                       1.056042                           1.056042                          1.022027
            Nadia                13.0                13.752487                       14.0                4.051597                      -0.752487                           0.752487                          0.945284
  Purba Bardhaman                46.0                45.372941                       31.0               36.334266                       0.627059                           0.627059                          1.013820
          Hooghly                14.0                13.648315                       13.0                5.953204                       0.351685                           0.351685                          1.025768
      Murshidabad                22.0                22.015558                       21.0                5.374740                      -0.015558                           0.015558                          0.999293

Mean absolute centroid-vs-mean elevation difference: 43.34
Median absolute difference: 3.37

==========================================================================================
HISTORICAL POSITIVE VS NEGATIVE SPATIAL CHARACTERISTICS
==========================================================================================
                          feature  positive_mean  negative_mean  positive_median  negative_median
                    flood_percent       8.179266       0.499073         5.761445         0.243169
             centroid_distance_km      12.691165      21.983045        10.333303        17.608389
               centroid_elevation      23.565217     172.031915        18.500000        46.000000
          district_elevation_mean      25.065252     127.267276        17.884023        47.943958
centroid_abs_difference_elevation       3.940034      62.625274         2.326268         3.670491

==========================================================================================
2025 SPATIAL LABEL QUALITY
==========================================================================================
         district  flood_percent  label_at_2pct  centroid_distance_km centroid_distance_class  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation  district_centroid_lon  district_centroid_lat  flood_centroid_lon  flood_centroid_lat
            Malda      10.136378              1              7.092939                   close                30.0                28.690479                           1.309521              88.087612              25.135752           88.048806           25.082515
      Murshidabad       8.904119              1              4.947379                   close                22.0                22.015558                           0.015558              88.229431              24.161618           88.247491           24.202948
   Uttar Dinajpur       5.916611              1             14.216242                   close                43.0                46.067722                           3.067722              88.157162              25.873894           88.117485           25.751135
          Hooghly       4.426367              1              0.901379                   close                14.0                13.648315                           0.351685              88.075876              22.881569           88.070789           22.874955
            Nadia       4.056637              1             13.325935                   close                13.0                13.752487                           0.752487              88.517220              23.476800           88.495861           23.595033
  Purba Medinipur       3.904005              1             11.394216                   close                 4.0                 5.706061                           1.706061              87.774335              22.026699           87.697926           21.952670
           Howrah       3.325334              1              7.825387                   close                 5.0                 6.904013                           1.904013              88.064551              22.523697           88.030534           22.586671
Paschim Medinipur       3.156912              1             23.218463                   close                27.0                48.134970                          21.134970              87.262407              22.410423           87.482939           22.455686
  Purba Bardhaman       3.065561              1             22.070556                   close                46.0                45.372941                           0.627059              87.763254              23.425332           87.970425           23.368373
 Dakshin Dinajpur       2.257818              1             12.177501                   close                33.0                29.329509                           3.670491              88.594655              25.361290           88.476154           25.384298
          Kolkata       2.167804              1              0.447635                   close                15.0                 9.036647                           5.963353              88.352337              22.551730           88.348792           22.554073
          Birbhum       1.897095              0              9.440282                   close                47.0                53.632902                           6.632902              87.661586              23.951730           87.754006           23.960359
North 24 Parganas       1.859056              0             31.958903                   close                 0.0                 5.984276                           5.984276              88.778291              22.463699           88.797530           22.750562
      Cooch Behar       1.665735              0              3.837872                   close                49.0                47.943958                           1.056042              89.341313              26.292182           89.303050           26.288382
       Jalpaiguri       1.439286              0              8.074305                   close                93.0               123.609060                          30.609060              88.763918              26.686227           88.723956           26.623004
          Bankura       0.961231              0             13.389506                   close                99.0                96.251477                           2.748523              87.129966              23.138207           87.194087           23.033230
South 24 Parganas       0.546807              0             10.917596                   close                 9.0                 4.624416                           4.375584              88.416060              22.114312           88.388761           22.209185
          Purulia       0.270356              0             19.878147                   close               201.0               227.667508                          26.667508              86.412650              23.274989           86.516908           23.124075
       Alipurduar       0.269464              0              5.929016                   close                92.0               131.321363                          39.321363              89.461105              26.632953           89.417708           26.596377
       Darjeeling       0.111620              0             19.794498                   close              1623.0               914.038558                         708.961442              88.392370              26.914407           88.346271           26.741210

==========================================================================================
2025 POSITIVE DISTRICTS
==========================================================================================
         district  flood_percent  centroid_distance_km centroid_distance_class  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation  district_centroid_lon  district_centroid_lat  flood_centroid_lon  flood_centroid_lat
            Malda      10.136378              7.092939                   close                30.0                28.690479                           1.309521              88.087612              25.135752           88.048806           25.082515
      Murshidabad       8.904119              4.947379                   close                22.0                22.015558                           0.015558              88.229431              24.161618           88.247491           24.202948
   Uttar Dinajpur       5.916611             14.216242                   close                43.0                46.067722                           3.067722              88.157162              25.873894           88.117485           25.751135
          Hooghly       4.426367              0.901379                   close                14.0                13.648315                           0.351685              88.075876              22.881569           88.070789           22.874955
            Nadia       4.056637             13.325935                   close                13.0                13.752487                           0.752487              88.517220              23.476800           88.495861           23.595033
  Purba Medinipur       3.904005             11.394216                   close                 4.0                 5.706061                           1.706061              87.774335              22.026699           87.697926           21.952670
           Howrah       3.325334              7.825387                   close                 5.0                 6.904013                           1.904013              88.064551              22.523697           88.030534           22.586671
Paschim Medinipur       3.156912             23.218463                   close                27.0                48.134970                          21.134970              87.262407              22.410423           87.482939           22.455686
  Purba Bardhaman       3.065561             22.070556                   close                46.0                45.372941                           0.627059              87.763254              23.425332           87.970425           23.368373
 Dakshin Dinajpur       2.257818             12.177501                   close                33.0                29.329509                           3.670491              88.594655              25.361290           88.476154           25.384298
          Kolkata       2.167804              0.447635                   close                15.0                 9.036647                           5.963353              88.352337              22.551730           88.348792           22.554073

==========================================================================================
2025 POSITIVE DISTRICTS VS THEIR HISTORICAL ROWS
==========================================================================================

District: Dakshin Dinajpur
 year         district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018 Dakshin Dinajpur       1.014191              0              1.081849                33.0                29.329509                           3.670491
 2019 Dakshin Dinajpur      12.953773              1              4.187789                33.0                29.329509                           3.670491
 2020 Dakshin Dinajpur       1.536370              0              3.567792                33.0                29.329509                           3.670491
 2021 Dakshin Dinajpur       0.010197              0             40.616396                33.0                29.329509                           3.670491
 2022 Dakshin Dinajpur       3.604266              1              8.208524                33.0                29.329509                           3.670491
 2023 Dakshin Dinajpur       0.002124              0             41.056097                33.0                29.329509                           3.670491
 2024 Dakshin Dinajpur       0.008923              0             40.381081                33.0                29.329509                           3.670491

District: Hooghly
 year district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018  Hooghly       2.172743              1              9.899624                14.0                13.648315                           0.351685
 2019  Hooghly      32.974895              1              1.208635                14.0                13.648315                           0.351685
 2020  Hooghly       6.319808              1              5.367898                14.0                13.648315                           0.351685
 2021  Hooghly       0.000000              0                   NaN                14.0                13.648315                           0.351685
 2022  Hooghly       2.821540              1              4.943395                14.0                13.648315                           0.351685
 2023  Hooghly       0.000000              0                   NaN                14.0                13.648315                           0.351685
 2024  Hooghly       0.000000              0                   NaN                14.0                13.648315                           0.351685

District: Howrah
 year district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018   Howrah       1.122061              0              6.433368                 5.0                 6.904013                           1.904013
 2019   Howrah      18.698461              1              5.625629                 5.0                 6.904013                           1.904013
 2020   Howrah       1.563098              0             10.603949                 5.0                 6.904013                           1.904013
 2021   Howrah       0.000000              0                   NaN                 5.0                 6.904013                           1.904013
 2022   Howrah       1.131635              0              5.119039                 5.0                 6.904013                           1.904013
 2023   Howrah       0.000000              0                   NaN                 5.0                 6.904013                           1.904013
 2024   Howrah       0.000000              0                   NaN                 5.0                 6.904013                           1.904013

District: Kolkata
 year district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018  Kolkata       2.037334              1              2.106784                15.0                 9.036647                           5.963353
 2019  Kolkata      10.016058              1              0.316361                15.0                 9.036647                           5.963353
 2020  Kolkata       2.519069              1              1.839821                15.0                 9.036647                           5.963353
 2021  Kolkata       0.000000              0                   NaN                15.0                 9.036647                           5.963353
 2022  Kolkata       1.264552              0              1.310531                15.0                 9.036647                           5.963353
 2023  Kolkata       0.000000              0                   NaN                15.0                 9.036647                           5.963353
 2024  Kolkata       0.000000              0                   NaN                15.0                 9.036647                           5.963353

District: Malda
 year district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018    Malda       3.669956              1              9.256351                30.0                28.690479                           1.309521
 2019    Malda       8.681976              1              5.140265                30.0                28.690479                           1.309521
 2020    Malda       8.256340              1              5.506732                30.0                28.690479                           1.309521
 2021    Malda       0.000000              0                   NaN                30.0                28.690479                           1.309521
 2022    Malda       4.470302              1              6.527535                30.0                28.690479                           1.309521
 2023    Malda       0.000000              0                   NaN                30.0                28.690479                           1.309521
 2024    Malda       0.000000              0                   NaN                30.0                28.690479                           1.309521

District: Paschim Medinipur
 year          district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018 Paschim Medinipur       1.662192              0             23.676754                27.0                 48.13497                           21.13497
 2019 Paschim Medinipur      13.841453              1             19.501902                27.0                 48.13497                           21.13497
 2020 Paschim Medinipur       6.061784              1             19.641671                27.0                 48.13497                           21.13497
 2021 Paschim Medinipur       0.002251              0             49.409734                27.0                 48.13497                           21.13497
 2022 Paschim Medinipur       3.032703              1             26.076242                27.0                 48.13497                           21.13497
 2023 Paschim Medinipur       0.003328              0             49.121684                27.0                 48.13497                           21.13497
 2024 Paschim Medinipur       0.025742              0             51.237471                27.0                 48.13497                           21.13497

District: Murshidabad
 year    district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018 Murshidabad       1.733758              0             11.455205                22.0                22.015558                           0.015558
 2019 Murshidabad      20.871898              1             11.626532                22.0                22.015558                           0.015558
 2020 Murshidabad      12.961471              1              9.054634                22.0                22.015558                           0.015558
 2021 Murshidabad       0.000000              0                   NaN                22.0                22.015558                           0.015558
 2022 Murshidabad       4.906522              1              3.413012                22.0                22.015558                           0.015558
 2023 Murshidabad       0.000000              0                   NaN                22.0                22.015558                           0.015558
 2024 Murshidabad       0.000000              0                   NaN                22.0                22.015558                           0.015558

District: Nadia
 year district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018    Nadia       1.598718              0              8.026058                13.0                13.752487                           0.752487
 2019    Nadia      10.157194              1             13.263978                13.0                13.752487                           0.752487
 2020    Nadia       7.977526              1             17.819222                13.0                13.752487                           0.752487
 2021    Nadia       0.860132              0             26.542001                13.0                13.752487                           0.752487
 2022    Nadia       2.197132              1              9.385609                13.0                13.752487                           0.752487
 2023    Nadia       0.808207              0             27.071822                13.0                13.752487                           0.752487
 2024    Nadia       1.786159              0             29.726456                13.0                13.752487                           0.752487

District: Purba Bardhaman
 year        district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018 Purba Bardhaman       0.889679              0             24.420105                46.0                45.372941                           0.627059
 2019 Purba Bardhaman      26.566116              1             21.415108                46.0                45.372941                           0.627059
 2020 Purba Bardhaman       3.421744              1             22.419136                46.0                45.372941                           0.627059
 2021 Purba Bardhaman       0.016733              0             92.596903                46.0                45.372941                           0.627059
 2022 Purba Bardhaman       2.228025              1             27.165264                46.0                45.372941                           0.627059
 2023 Purba Bardhaman       0.064595              0             96.981715                46.0                45.372941                           0.627059
 2024 Purba Bardhaman       0.015435              0             92.299931                46.0                45.372941                           0.627059

District: Purba Medinipur
 year        district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018 Purba Medinipur       1.787502              0             16.372668                 4.0                 5.706061                           1.706061
 2019 Purba Medinipur      22.605003              1              5.857955                 4.0                 5.706061                           1.706061
 2020 Purba Medinipur       3.543261              1             18.349245                 4.0                 5.706061                           1.706061
 2021 Purba Medinipur       0.000000              0                   NaN                 4.0                 5.706061                           1.706061
 2022 Purba Medinipur       7.525347              1             14.318079                 4.0                 5.706061                           1.706061
 2023 Purba Medinipur       0.000000              0                   NaN                 4.0                 5.706061                           1.706061
 2024 Purba Medinipur       0.000000              0                   NaN                 4.0                 5.706061                           1.706061

District: Uttar Dinajpur
 year       district  flood_percent  label_at_2pct  centroid_distance_km  centroid_elevation  district_elevation_mean  centroid_abs_difference_elevation
 2018 Uttar Dinajpur       5.722750              1              9.150301                43.0                46.067722                           3.067722
 2019 Uttar Dinajpur       4.976374              1             22.890495                43.0                46.067722                           3.067722
 2020 Uttar Dinajpur       2.255928              1             18.205390                43.0                46.067722                           3.067722
 2021 Uttar Dinajpur       0.000000              0                   NaN                43.0                46.067722                           3.067722
 2022 Uttar Dinajpur       1.464486              0             17.392411                43.0                46.067722                           3.067722
 2023 Uttar Dinajpur       0.000000              0                   NaN                43.0                46.067722                           3.067722
 2024 Uttar Dinajpur       0.000000              0                   NaN                43.0                46.067722                           3.067722

==========================================================================================
DISTRICT CENTROID STABILITY
==========================================================================================
Unique centroid coordinates per district:
1    20

==========================================================================================
POSITIVE DISTRICT-YEARS WITH >= 100 KM CENTROID DISPLACEMENT
==========================================================================================
None.

==========================================================================================
DIAGNOSTIC INTERPRETATION HELPERS
==========================================================================================

These are diagnostic indicators only.

1. Large flood-centroid distance:
   The flooded area may not be spatially represented well by the district centroid.

2. Large centroid-vs-mean elevation difference:
   A single centroid elevation may not represent the district's terrain.

3. 2025 positives with large spatial displacement:
   This can help explain why a district-level flood label does not correspond closely to centroid-based model features.

4. Similar spatial statistics between 2025 positives and historical positives:
   Spatial representation alone becomes a weaker explanation for the model's 2025 probability separation.

==========================================================================================
REPORTS WRITTEN
==========================================================================================
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\spatial_label_quality_districts.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\spatial_label_quality_summary.csv
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\spatial_label_quality_2025.csv

==========================================================================================
SPATIAL LABEL QUALITY DIAGNOSTIC COMPLETE
==========================================================================================

No production files were changed.
```

## scripts\diagnose_wb_model.py

```text

==============================================================================
WB FLOOD MODEL FEATURE + LABEL DIAGNOSTIC
==============================================================================

ANALYSIS ONLY
No model, labels, threshold, configuration, or 2025 holdout will be modified.

Project root: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model

==============================================================================
1. LOADING HISTORICAL LABELS
==============================================================================
Labels file: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\data\generated\wb_flood_labels_2018_2024_enriched.csv
Rows loaded: 700

Columns:
['district', 'year', 'month', 'dfsi_score', 'rain_lag_t1', 'rain_lag_t3', 'rain_lag_t7', 'rain_sum_3d', 'rain_sum_7d', 'rain_sum_14d', 'flood', 'elevation']

All expected historical label columns are present.

==============================================================================
2. LABEL DISTRIBUTION
==============================================================================
Total rows      : 700
Positive rows   : 27
Negative rows   : 673
Positive rate   : 0.0386

Positive rows by year:
year
2019    13
2020     6
2021     2
2022     4
2024     2

Positive rows by month:
month
6     1
7     9
8    14
9     3

==============================================================================
3. ALL HISTORICAL POSITIVE ROWS
==============================================================================
         district  year  month  elevation  dfsi_score  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d  flood
          Birbhum  2019      7       47.0   16.588414         0.38        90.38         0.00         7.20        97.97         98.26      1
 Dakshin Dinajpur  2019      7       33.0   16.243608        15.46         3.51         0.00        29.57        98.60        163.69      1
            Malda  2019      7       30.0   18.258130        16.52        21.25         0.00        30.02       116.37        176.95      1
      Murshidabad  2019      7       22.0   18.910884         2.64        55.60         0.00         8.78        82.42         90.44      1
          Bankura  2019      8       99.0   17.319553         9.09        17.58         0.00        20.54        56.48        107.91      1
          Hooghly  2019      8       14.0   17.486188         0.53        27.02        10.90        16.73        53.12        130.06      1
           Howrah  2019      8        5.0   16.963763         1.03        16.75         0.82        21.76        80.24        301.02      1
            Nadia  2019      8       13.0   17.534500         0.14        17.44         5.34        12.30        30.91        114.94      1
Paschim Medinipur  2019      8       27.0   17.869046         8.98         3.56         0.00        86.05       137.83        270.15      1
  Purba Medinipur  2019      8        4.0   18.370426         5.10         4.00         0.00        32.63        94.71        342.81      1
South 24 Parganas  2019      8        9.0   15.125565         6.20         7.42         2.17        20.83        74.64        229.02      1
          Kolkata  2019      9       15.0   15.957336        43.42        18.19         0.45        50.65        69.13        103.87      1
  Purba Bardhaman  2019      9       46.0   15.321666        13.62         7.80         0.00        45.33        87.83         87.83      1
            Malda  2020      6       30.0   18.258130         2.75         1.50         3.69        21.88        56.23        224.00      1
          Birbhum  2020      7       47.0   16.588414         0.00         0.00        88.51         0.00       121.79        273.92      1
      Murshidabad  2020      7       22.0   18.910884         3.50        13.05        75.98         3.50        74.14        187.14      1
            Nadia  2020      7       13.0   17.534500         0.00        16.48        42.36         9.60        88.67        155.11      1
          Hooghly  2020      8       14.0   17.486188        48.02         5.76        24.09        62.36       137.80        245.20      1
Paschim Medinipur  2020      8       27.0   17.869046        12.51         3.60        22.70        94.53       145.44        321.33      1
North 24 Parganas  2021      7        0.0   18.770538        20.10         2.11         2.42        80.65       149.19        259.67      1
South 24 Parganas  2021      7        9.0   15.125565        20.34         3.20         1.93       101.38       174.42        287.67      1
            Malda  2022      8       30.0   18.258130         0.00         0.00         3.32         0.30        15.77         30.05      1
  Purba Medinipur  2022      8        4.0   18.370426         0.15        24.85         7.33         7.38        48.00        185.71      1
South 24 Parganas  2022      8        9.0   15.125565         0.00         3.46         2.83         1.35       102.38        172.80      1
      Murshidabad  2022      9       22.0   18.910884         0.00         0.00         0.00         5.31         6.97         58.69      1
North 24 Parganas  2024      8        0.0   18.770538        40.49        11.47         2.99        66.22       129.17        177.83      1
South 24 Parganas  2024      8        9.0   15.125565        52.64        30.37        10.81        94.73       186.76        250.35      1

==============================================================================
4. POSITIVE VS NEGATIVE FEATURE DISTRIBUTIONS
==============================================================================
     feature  positive_mean  negative_mean  positive_median  negative_median  positive_min  negative_min  positive_max  negative_max  mean_difference  standardized_difference
   elevation        22.2222       127.3031          15.0000          33.0000        0.0000        0.0000       99.0000     1623.0000        -105.0809                  -0.3028
  dfsi_score        17.2983        16.7164          17.5345          17.0459       15.1256       12.2872       18.9109       18.9109           0.5819                   0.3446
 rain_lag_t1        11.9856        10.8627           5.1000           2.1600        0.0000        0.0000       52.6400      123.2000           1.1229                   0.0579
 rain_lag_t3        15.0500        10.7207           7.8000           2.1800        0.0000        0.0000       90.3800      160.3400           4.3293                   0.2202
 rain_lag_t7        11.4311        10.3257           2.4200           2.2700        0.0000        0.0000       88.5100      199.5000           1.1054                   0.0533
 rain_sum_3d        34.5030        33.2902          21.7600          15.0300        0.0000        0.0000      101.3800      393.2800           1.2127                   0.0253
 rain_sum_7d        93.2215        73.6122          88.6700          48.3800        6.9700        0.0000      186.7600      575.7600          19.6093                   0.2339
rain_sum_14d       186.9044       140.8609         177.8300          95.1300       30.0500        0.0000      342.8100      958.0900          46.0436                   0.3009

==============================================================================
5. RAINFALL FEATURE COMPARISON
==============================================================================
     feature  positive_mean  negative_mean  positive_median  negative_median  positive_max  negative_max
 rain_lag_t1        11.9856        10.8627           5.1000           2.1600       52.6400      123.2000
 rain_lag_t3        15.0500        10.7207           7.8000           2.1800       90.3800      160.3400
 rain_lag_t7        11.4311        10.3257           2.4200           2.2700       88.5100      199.5000
 rain_sum_3d        34.5030        33.2902          21.7600          15.0300      101.3800      393.2800
 rain_sum_7d        93.2215        73.6122          88.6700          48.3800      186.7600      575.7600
rain_sum_14d       186.9044       140.8609         177.8300          95.1300      342.8100      958.0900

==============================================================================
6. POSITIVE LABELS BY DISTRICT
==============================================================================
         district  positive_count
South 24 Parganas               4
            Malda               3
      Murshidabad               3
          Birbhum               2
          Hooghly               2
            Nadia               2
Paschim Medinipur               2
  Purba Medinipur               2
North 24 Parganas               2
          Bankura               1
 Dakshin Dinajpur               1
           Howrah               1
          Kolkata               1
  Purba Bardhaman               1

==============================================================================
7. POSITIVE LABELS BY MONTH
==============================================================================
month
6     1
7     9
8    14
9     3

==============================================================================
8. POSITIVE DISTRICT-YEAR COMBINATIONS
==============================================================================
         district  year  month
          Bankura  2019      8
          Birbhum  2019      7
 Dakshin Dinajpur  2019      7
          Hooghly  2019      8
           Howrah  2019      8
          Kolkata  2019      9
            Malda  2019      7
      Murshidabad  2019      7
            Nadia  2019      8
Paschim Medinipur  2019      8
  Purba Bardhaman  2019      9
  Purba Medinipur  2019      8
South 24 Parganas  2019      8
          Birbhum  2020      7
          Hooghly  2020      8
            Malda  2020      6
      Murshidabad  2020      7
            Nadia  2020      7
Paschim Medinipur  2020      8
North 24 Parganas  2021      7
South 24 Parganas  2021      7
            Malda  2022      8
      Murshidabad  2022      9
  Purba Medinipur  2022      8
South 24 Parganas  2022      8
North 24 Parganas  2024      8
South 24 Parganas  2024      8

==============================================================================
9. CURRENT MODEL FEATURE IMPORTANCE
==============================================================================
Model path: C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\models\model_wb_districts_v2.pkl
     feature  importance
 rain_sum_7d    0.192304
rain_sum_14d    0.189331
   elevation    0.143779
 rain_lag_t3    0.100505
 rain_sum_3d    0.069881
       month    0.060403
        year    0.059527
 rain_lag_t7    0.057230
  dfsi_score    0.056109
district_enc    0.036429
 rain_lag_t1    0.034502

==============================================================================
10. POSITIVE ROWS — RAINFALL FEATURE DETAILS
==============================================================================
         district  year  month  rain_lag_t1  rain_lag_t3  rain_lag_t7  rain_sum_3d  rain_sum_7d  rain_sum_14d
          Birbhum  2019      7         0.38        90.38         0.00         7.20        97.97         98.26
 Dakshin Dinajpur  2019      7        15.46         3.51         0.00        29.57        98.60        163.69
            Malda  2019      7        16.52        21.25         0.00        30.02       116.37        176.95
      Murshidabad  2019      7         2.64        55.60         0.00         8.78        82.42         90.44
          Bankura  2019      8         9.09        17.58         0.00        20.54        56.48        107.91
          Hooghly  2019      8         0.53        27.02        10.90        16.73        53.12        130.06
           Howrah  2019      8         1.03        16.75         0.82        21.76        80.24        301.02
            Nadia  2019      8         0.14        17.44         5.34        12.30        30.91        114.94
Paschim Medinipur  2019      8         8.98         3.56         0.00        86.05       137.83        270.15
  Purba Medinipur  2019      8         5.10         4.00         0.00        32.63        94.71        342.81
South 24 Parganas  2019      8         6.20         7.42         2.17        20.83        74.64        229.02
          Kolkata  2019      9        43.42        18.19         0.45        50.65        69.13        103.87
  Purba Bardhaman  2019      9        13.62         7.80         0.00        45.33        87.83         87.83
            Malda  2020      6         2.75         1.50         3.69        21.88        56.23        224.00
          Birbhum  2020      7         0.00         0.00        88.51         0.00       121.79        273.92
      Murshidabad  2020      7         3.50        13.05        75.98         3.50        74.14        187.14
            Nadia  2020      7         0.00        16.48        42.36         9.60        88.67        155.11
          Hooghly  2020      8        48.02         5.76        24.09        62.36       137.80        245.20
Paschim Medinipur  2020      8        12.51         3.60        22.70        94.53       145.44        321.33
North 24 Parganas  2021      7        20.10         2.11         2.42        80.65       149.19        259.67
South 24 Parganas  2021      7        20.34         3.20         1.93       101.38       174.42        287.67
            Malda  2022      8         0.00         0.00         3.32         0.30        15.77         30.05
  Purba Medinipur  2022      8         0.15        24.85         7.33         7.38        48.00        185.71
South 24 Parganas  2022      8         0.00         3.46         2.83         1.35       102.38        172.80
      Murshidabad  2022      9         0.00         0.00         0.00         5.31         6.97         58.69
North 24 Parganas  2024      8        40.49        11.47         2.99        66.22       129.17        177.83
South 24 Parganas  2024      8        52.64        30.37        10.81        94.73       186.76        250.35

==============================================================================
11. POSITIVE VALUES VS NEGATIVE PERCENTILES
==============================================================================
     feature  negative_p25  negative_p50  negative_p75  negative_p90  negative_p95  positive_median  positive_max
 rain_lag_t1        0.0000        2.1600       13.0600       33.4800       51.3460           5.1000       52.6400
 rain_lag_t3        0.0000        2.1800       12.7900       32.8800       47.6700           7.8000       90.3800
 rain_lag_t7        0.0000        2.2700       12.1000       27.9200       49.4920           2.4200       88.5100
 rain_sum_3d        2.3700       15.0300       43.5500       90.9660      133.3040          21.7600      101.3800
 rain_sum_7d       15.1000       48.3800       98.3800      180.0400      253.3900          88.6700      186.7600
rain_sum_14d       45.0900       95.1300      176.4200      300.0300      457.3260         177.8300      342.8100

==============================================================================
12. WRITING DIAGNOSTIC REPORTS
==============================================================================
Feature comparison:
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\feature_label_diagnostic.csv

Rainfall comparison:
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\rainfall_feature_diagnostic.csv

Rainfall percentile comparison:
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\rainfall_percentile_diagnostic.csv

Historical positive rows:
C:\Users\sanja\Desktop\vscode\flood-prediction-workspace\project-wb-risk-model\reports\historical_positive_rows.csv

==============================================================================
13. DIAGNOSTIC SUMMARY
==============================================================================
Historical samples  : 700
Historical positives: 27
Historical negatives : 673
Historical positive rate: 0.0386

This diagnostic is descriptive only.
It does not select a threshold.
It does not change the model.
It does not use the 2025 holdout.

Diagnostic completed successfully.
```

