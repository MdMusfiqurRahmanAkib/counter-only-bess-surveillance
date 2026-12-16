# Feature dictionary

All windows end at day t and use only observations up to and including t. Rolling statistics require at least
two observations (four for the variability family, seven or ten for the 14- and 30-day slopes).

| # | Feature | Family | Definition |
|---|---|---|---|
| 1 | `Ec` | Level | daily charge energy E_c(t), kWh |
| 2 | `Ed` | Level | daily discharge energy E_d(t), kWh |
| 3 | `T` | Level | throughput E_c(t) + E_d(t), kWh |
| 4 | `Net` | Level | net energy E_c(t) - E_d(t), kWh |
| 5 | `Idle` | Level | 1 if E_c(t) = E_d(t) = 0 |
| 6 | `CumT` | Level | cumulative throughput since the start of the record, kWh |
| 7 | `Age` | Level | days since commissioning (-1 before commissioning) |
| 8 | `ERR_7` | Balance | 7-day energy-return ratio sum(E_d)/sum(E_c), evaluated when sum(E_c) >= 0.5 kWh, clipped to [0, 3] |
| 9 | `ERR_30` | Balance | 30-day energy-return ratio, evaluated when sum(E_c) >= 2.14 kWh, clipped to [0, 3] |
| 10 | `Ec_mean3` | Rolling | rolling mean of daily charge E_c over the last 3 days (including day t) |
| 11 | `Ec_std3` | Rolling | rolling standard deviation of daily charge E_c over the last 3 days (including day t) |
| 12 | `Ec_med3` | Rolling | rolling median of daily charge E_c over the last 3 days (including day t) |
| 13 | `Ec_max3` | Rolling | rolling maximum of daily charge E_c over the last 3 days (including day t) |
| 14 | `Ec_min3` | Rolling | rolling minimum of daily charge E_c over the last 3 days (including day t) |
| 15 | `Ec_mean7` | Rolling | rolling mean of daily charge E_c over the last 7 days (including day t) |
| 16 | `Ec_std7` | Rolling | rolling standard deviation of daily charge E_c over the last 7 days (including day t) |
| 17 | `Ec_med7` | Rolling | rolling median of daily charge E_c over the last 7 days (including day t) |
| 18 | `Ec_max7` | Rolling | rolling maximum of daily charge E_c over the last 7 days (including day t) |
| 19 | `Ec_min7` | Rolling | rolling minimum of daily charge E_c over the last 7 days (including day t) |
| 20 | `Ec_mean14` | Rolling | rolling mean of daily charge E_c over the last 14 days (including day t) |
| 21 | `Ec_std14` | Rolling | rolling standard deviation of daily charge E_c over the last 14 days (including day t) |
| 22 | `Ec_med14` | Rolling | rolling median of daily charge E_c over the last 14 days (including day t) |
| 23 | `Ec_max14` | Rolling | rolling maximum of daily charge E_c over the last 14 days (including day t) |
| 24 | `Ec_min14` | Rolling | rolling minimum of daily charge E_c over the last 14 days (including day t) |
| 25 | `Ec_mean30` | Rolling | rolling mean of daily charge E_c over the last 30 days (including day t) |
| 26 | `Ec_std30` | Rolling | rolling standard deviation of daily charge E_c over the last 30 days (including day t) |
| 27 | `Ec_med30` | Rolling | rolling median of daily charge E_c over the last 30 days (including day t) |
| 28 | `Ec_max30` | Rolling | rolling maximum of daily charge E_c over the last 30 days (including day t) |
| 29 | `Ec_min30` | Rolling | rolling minimum of daily charge E_c over the last 30 days (including day t) |
| 30 | `Ec_ewm7` | Rolling | exponentially weighted mean of daily charge E_c, span 7 days |
| 31 | `Ec_ewm30` | Rolling | exponentially weighted mean of daily charge E_c, span 30 days |
| 32 | `Ec_slope14` | Rolling | least-squares slope of daily charge E_c over the last 14 days, kWh per day |
| 33 | `Ec_slope30` | Rolling | least-squares slope of daily charge E_c over the last 30 days, kWh per day |
| 34 | `Ed_mean3` | Rolling | rolling mean of daily discharge E_d over the last 3 days (including day t) |
| 35 | `Ed_std3` | Rolling | rolling standard deviation of daily discharge E_d over the last 3 days (including day t) |
| 36 | `Ed_med3` | Rolling | rolling median of daily discharge E_d over the last 3 days (including day t) |
| 37 | `Ed_max3` | Rolling | rolling maximum of daily discharge E_d over the last 3 days (including day t) |
| 38 | `Ed_min3` | Rolling | rolling minimum of daily discharge E_d over the last 3 days (including day t) |
| 39 | `Ed_mean7` | Rolling | rolling mean of daily discharge E_d over the last 7 days (including day t) |
| 40 | `Ed_std7` | Rolling | rolling standard deviation of daily discharge E_d over the last 7 days (including day t) |
| 41 | `Ed_med7` | Rolling | rolling median of daily discharge E_d over the last 7 days (including day t) |
| 42 | `Ed_max7` | Rolling | rolling maximum of daily discharge E_d over the last 7 days (including day t) |
| 43 | `Ed_min7` | Rolling | rolling minimum of daily discharge E_d over the last 7 days (including day t) |
| 44 | `Ed_mean14` | Rolling | rolling mean of daily discharge E_d over the last 14 days (including day t) |
| 45 | `Ed_std14` | Rolling | rolling standard deviation of daily discharge E_d over the last 14 days (including day t) |
| 46 | `Ed_med14` | Rolling | rolling median of daily discharge E_d over the last 14 days (including day t) |
| 47 | `Ed_max14` | Rolling | rolling maximum of daily discharge E_d over the last 14 days (including day t) |
| 48 | `Ed_min14` | Rolling | rolling minimum of daily discharge E_d over the last 14 days (including day t) |
| 49 | `Ed_mean30` | Rolling | rolling mean of daily discharge E_d over the last 30 days (including day t) |
| 50 | `Ed_std30` | Rolling | rolling standard deviation of daily discharge E_d over the last 30 days (including day t) |
| 51 | `Ed_med30` | Rolling | rolling median of daily discharge E_d over the last 30 days (including day t) |
| 52 | `Ed_max30` | Rolling | rolling maximum of daily discharge E_d over the last 30 days (including day t) |
| 53 | `Ed_min30` | Rolling | rolling minimum of daily discharge E_d over the last 30 days (including day t) |
| 54 | `Ed_ewm7` | Rolling | exponentially weighted mean of daily discharge E_d, span 7 days |
| 55 | `Ed_ewm30` | Rolling | exponentially weighted mean of daily discharge E_d, span 30 days |
| 56 | `Ed_slope14` | Rolling | least-squares slope of daily discharge E_d over the last 14 days, kWh per day |
| 57 | `Ed_slope30` | Rolling | least-squares slope of daily discharge E_d over the last 30 days, kWh per day |
| 58 | `T_mean3` | Rolling | rolling mean of daily throughput T = E_c + E_d over the last 3 days (including day t) |
| 59 | `T_std3` | Rolling | rolling standard deviation of daily throughput T = E_c + E_d over the last 3 days (including day t) |
| 60 | `T_med3` | Rolling | rolling median of daily throughput T = E_c + E_d over the last 3 days (including day t) |
| 61 | `T_max3` | Rolling | rolling maximum of daily throughput T = E_c + E_d over the last 3 days (including day t) |
| 62 | `T_min3` | Rolling | rolling minimum of daily throughput T = E_c + E_d over the last 3 days (including day t) |
| 63 | `T_mean7` | Rolling | rolling mean of daily throughput T = E_c + E_d over the last 7 days (including day t) |
| 64 | `T_std7` | Rolling | rolling standard deviation of daily throughput T = E_c + E_d over the last 7 days (including day t) |
| 65 | `T_med7` | Rolling | rolling median of daily throughput T = E_c + E_d over the last 7 days (including day t) |
| 66 | `T_max7` | Rolling | rolling maximum of daily throughput T = E_c + E_d over the last 7 days (including day t) |
| 67 | `T_min7` | Rolling | rolling minimum of daily throughput T = E_c + E_d over the last 7 days (including day t) |
| 68 | `T_mean14` | Rolling | rolling mean of daily throughput T = E_c + E_d over the last 14 days (including day t) |
| 69 | `T_std14` | Rolling | rolling standard deviation of daily throughput T = E_c + E_d over the last 14 days (including day t) |
| 70 | `T_med14` | Rolling | rolling median of daily throughput T = E_c + E_d over the last 14 days (including day t) |
| 71 | `T_max14` | Rolling | rolling maximum of daily throughput T = E_c + E_d over the last 14 days (including day t) |
| 72 | `T_min14` | Rolling | rolling minimum of daily throughput T = E_c + E_d over the last 14 days (including day t) |
| 73 | `T_mean30` | Rolling | rolling mean of daily throughput T = E_c + E_d over the last 30 days (including day t) |
| 74 | `T_std30` | Rolling | rolling standard deviation of daily throughput T = E_c + E_d over the last 30 days (including day t) |
| 75 | `T_med30` | Rolling | rolling median of daily throughput T = E_c + E_d over the last 30 days (including day t) |
| 76 | `T_max30` | Rolling | rolling maximum of daily throughput T = E_c + E_d over the last 30 days (including day t) |
| 77 | `T_min30` | Rolling | rolling minimum of daily throughput T = E_c + E_d over the last 30 days (including day t) |
| 78 | `T_ewm7` | Rolling | exponentially weighted mean of daily throughput T = E_c + E_d, span 7 days |
| 79 | `T_ewm30` | Rolling | exponentially weighted mean of daily throughput T = E_c + E_d, span 30 days |
| 80 | `T_slope14` | Rolling | least-squares slope of daily throughput T = E_c + E_d over the last 14 days, kWh per day |
| 81 | `T_slope30` | Rolling | least-squares slope of daily throughput T = E_c + E_d over the last 30 days, kWh per day |
| 82 | `Ec_lag1` | Lag | daily charge E_c 1 days earlier |
| 83 | `Ec_lag2` | Lag | daily charge E_c 2 days earlier |
| 84 | `Ec_lag3` | Lag | daily charge E_c 3 days earlier |
| 85 | `Ec_lag4` | Lag | daily charge E_c 4 days earlier |
| 86 | `Ec_lag5` | Lag | daily charge E_c 5 days earlier |
| 87 | `Ec_lag6` | Lag | daily charge E_c 6 days earlier |
| 88 | `Ec_lag7` | Lag | daily charge E_c 7 days earlier |
| 89 | `Ec_lag14` | Lag | daily charge E_c 14 days earlier |
| 90 | `Ec_lag21` | Lag | daily charge E_c 21 days earlier |
| 91 | `Ec_lag28` | Lag | daily charge E_c 28 days earlier |
| 92 | `Ed_lag1` | Lag | daily discharge E_d 1 days earlier |
| 93 | `Ed_lag2` | Lag | daily discharge E_d 2 days earlier |
| 94 | `Ed_lag3` | Lag | daily discharge E_d 3 days earlier |
| 95 | `Ed_lag4` | Lag | daily discharge E_d 4 days earlier |
| 96 | `Ed_lag5` | Lag | daily discharge E_d 5 days earlier |
| 97 | `Ed_lag6` | Lag | daily discharge E_d 6 days earlier |
| 98 | `Ed_lag7` | Lag | daily discharge E_d 7 days earlier |
| 99 | `Ed_lag14` | Lag | daily discharge E_d 14 days earlier |
| 100 | `Ed_lag21` | Lag | daily discharge E_d 21 days earlier |
| 101 | `Ed_lag28` | Lag | daily discharge E_d 28 days earlier |
| 102 | `T_lag1` | Lag | daily throughput T = E_c + E_d 1 days earlier |
| 103 | `T_lag2` | Lag | daily throughput T = E_c + E_d 2 days earlier |
| 104 | `T_lag3` | Lag | daily throughput T = E_c + E_d 3 days earlier |
| 105 | `T_lag4` | Lag | daily throughput T = E_c + E_d 4 days earlier |
| 106 | `T_lag5` | Lag | daily throughput T = E_c + E_d 5 days earlier |
| 107 | `T_lag6` | Lag | daily throughput T = E_c + E_d 6 days earlier |
| 108 | `T_lag7` | Lag | daily throughput T = E_c + E_d 7 days earlier |
| 109 | `T_lag14` | Lag | daily throughput T = E_c + E_d 14 days earlier |
| 110 | `T_lag21` | Lag | daily throughput T = E_c + E_d 21 days earlier |
| 111 | `T_lag28` | Lag | daily throughput T = E_c + E_d 28 days earlier |
| 112 | `Ec_cv7` | Variability | rolling coefficient of variation (std / (|mean| + 0.001)) of daily charge E_c over the last 7 days (including day t) |
| 113 | `Ec_mad7` | Variability | rolling median absolute deviation of daily charge E_c over the last 7 days (including day t) |
| 114 | `Ec_iqr7` | Variability | rolling interquartile range of daily charge E_c over the last 7 days (including day t) |
| 115 | `Ec_ent7` | Variability | rolling histogram entropy (8 bins, bits) of daily charge E_c over the last 7 days (including day t) |
| 116 | `Ec_cv14` | Variability | rolling coefficient of variation (std / (|mean| + 0.001)) of daily charge E_c over the last 14 days (including day t) |
| 117 | `Ec_mad14` | Variability | rolling median absolute deviation of daily charge E_c over the last 14 days (including day t) |
| 118 | `Ec_iqr14` | Variability | rolling interquartile range of daily charge E_c over the last 14 days (including day t) |
| 119 | `Ec_ent14` | Variability | rolling histogram entropy (8 bins, bits) of daily charge E_c over the last 14 days (including day t) |
| 120 | `Ec_cv30` | Variability | rolling coefficient of variation (std / (|mean| + 0.001)) of daily charge E_c over the last 30 days (including day t) |
| 121 | `Ec_mad30` | Variability | rolling median absolute deviation of daily charge E_c over the last 30 days (including day t) |
| 122 | `Ec_iqr30` | Variability | rolling interquartile range of daily charge E_c over the last 30 days (including day t) |
| 123 | `Ec_ent30` | Variability | rolling histogram entropy (8 bins, bits) of daily charge E_c over the last 30 days (including day t) |
| 124 | `Ed_cv7` | Variability | rolling coefficient of variation (std / (|mean| + 0.001)) of daily discharge E_d over the last 7 days (including day t) |
| 125 | `Ed_mad7` | Variability | rolling median absolute deviation of daily discharge E_d over the last 7 days (including day t) |
| 126 | `Ed_iqr7` | Variability | rolling interquartile range of daily discharge E_d over the last 7 days (including day t) |
| 127 | `Ed_ent7` | Variability | rolling histogram entropy (8 bins, bits) of daily discharge E_d over the last 7 days (including day t) |
| 128 | `Ed_cv14` | Variability | rolling coefficient of variation (std / (|mean| + 0.001)) of daily discharge E_d over the last 14 days (including day t) |
| 129 | `Ed_mad14` | Variability | rolling median absolute deviation of daily discharge E_d over the last 14 days (including day t) |
| 130 | `Ed_iqr14` | Variability | rolling interquartile range of daily discharge E_d over the last 14 days (including day t) |
| 131 | `Ed_ent14` | Variability | rolling histogram entropy (8 bins, bits) of daily discharge E_d over the last 14 days (including day t) |
| 132 | `Ed_cv30` | Variability | rolling coefficient of variation (std / (|mean| + 0.001)) of daily discharge E_d over the last 30 days (including day t) |
| 133 | `Ed_mad30` | Variability | rolling median absolute deviation of daily discharge E_d over the last 30 days (including day t) |
| 134 | `Ed_iqr30` | Variability | rolling interquartile range of daily discharge E_d over the last 30 days (including day t) |
| 135 | `Ed_ent30` | Variability | rolling histogram entropy (8 bins, bits) of daily discharge E_d over the last 30 days (including day t) |
| 136 | `T_cv7` | Variability | rolling coefficient of variation (std / (|mean| + 0.001)) of daily throughput T = E_c + E_d over the last 7 days (including day t) |
| 137 | `T_mad7` | Variability | rolling median absolute deviation of daily throughput T = E_c + E_d over the last 7 days (including day t) |
| 138 | `T_iqr7` | Variability | rolling interquartile range of daily throughput T = E_c + E_d over the last 7 days (including day t) |
| 139 | `T_ent7` | Variability | rolling histogram entropy (8 bins, bits) of daily throughput T = E_c + E_d over the last 7 days (including day t) |
| 140 | `T_cv14` | Variability | rolling coefficient of variation (std / (|mean| + 0.001)) of daily throughput T = E_c + E_d over the last 14 days (including day t) |
| 141 | `T_mad14` | Variability | rolling median absolute deviation of daily throughput T = E_c + E_d over the last 14 days (including day t) |
| 142 | `T_iqr14` | Variability | rolling interquartile range of daily throughput T = E_c + E_d over the last 14 days (including day t) |
| 143 | `T_ent14` | Variability | rolling histogram entropy (8 bins, bits) of daily throughput T = E_c + E_d over the last 14 days (including day t) |
| 144 | `T_cv30` | Variability | rolling coefficient of variation (std / (|mean| + 0.001)) of daily throughput T = E_c + E_d over the last 30 days (including day t) |
| 145 | `T_mad30` | Variability | rolling median absolute deviation of daily throughput T = E_c + E_d over the last 30 days (including day t) |
| 146 | `T_iqr30` | Variability | rolling interquartile range of daily throughput T = E_c + E_d over the last 30 days (including day t) |
| 147 | `T_ent30` | Variability | rolling histogram entropy (8 bins, bits) of daily throughput T = E_c + E_d over the last 30 days (including day t) |
| 148 | `IdleStreak` | Variability | current run length of idle days |
| 149 | `IdleRate30` | Variability | share of idle days in the last 30 days |
| 150 | `dow` | Calendar | day of week (0 = Monday) |
| 151 | `month` | Calendar | calendar month |
| 152 | `doy_sin` | Calendar | sin(2 pi day-of-year / 365.25) |
| 153 | `doy_cos` | Calendar | cos(2 pi day-of-year / 365.25) |
| 154 | `weekend` | Calendar | 1 for Friday to Sunday |
| 155 | `is_U1` | UnitID | indicator of unit U1 |
| 156 | `is_U2` | UnitID | indicator of unit U2 |
| 157 | `is_U3` | UnitID | indicator of unit U3 |
