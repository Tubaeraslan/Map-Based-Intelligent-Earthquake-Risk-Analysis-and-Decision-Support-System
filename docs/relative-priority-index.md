# Experimental relative area-priority index

The Risk Analysis page includes an **experimental relative area-priority index**. It is a transparent comparison aid, not an AFAD score, earthquake probability, building-safety rating, or current damage forecast.

## Indicators and interpretation

| Dimension | Input | Interpretation and limitation |
| --- | --- | --- |
| Scenario impact | 2019 İBB–KRDAE night-scenario estimate for heavy + very heavy buildings | Historical model output, not observed damage and not recalculated for current exposure. |
| Exposure | Mean of normalized population density and OSM building-footprint density | Indicates concentration only. OSM footprints do not describe building age, construction, or structural safety. |
| Access gap | Mean of normalized shortest OSM road-distance proxies to a hospital and fire station | Greater distance raises the index. These are not response times or confirmed facility availability. |

AFAD's on-demand `PGA_475` value is intentionally excluded: it represents one point inside a neighborhood, not a neighborhood-level hazard value. No structural-vulnerability input is available.

## Calculation

Each raw indicator is min-max normalized to `[0, 1]` across all available neighborhoods in Kadıköy and Üsküdar. The exposure dimension is the arithmetic mean of normalized population and building densities. The access-gap dimension is the arithmetic mean of normalized hospital and fire-station distances. The 0–100 index is the weighted sum of the three dimensions, multiplied by 100; higher values indicate higher relative priority under the selected assumptions. The district filter only changes which rows are visible; it does not recalculate scores or rankings.

The default **Dengeli başlangıç** profile weights scenario impact, exposure, and access gap equally (`1/3` each). This is a neutral, provisional starting assumption because there are no locally validated empirical or expert-elicited weights. It is not a claim that the dimensions have equal scientific importance.

The page also offers three sensitivity profiles:

| Profile | Scenario impact | Exposure | Access gap |
| --- | ---: | ---: | ---: |
| 2019 scenario emphasis | 50% | 25% | 25% |
| Exposure emphasis | 25% | 50% | 25% |
| Access-gap emphasis | 25% | 25% | 50% |

For each neighborhood, the displayed rank range is the minimum and maximum rank across the default and three sensitivity profiles. Ranks are calculated only among neighborhoods with all three dimensions; ties use competition ranking.

## Coverage and limitations

- The current source set has road-distance proxies for **53 of 54** neighborhoods. Üsküdar's Selimiye neighborhood remains unscored rather than having missing access values imputed as zero or an average.
- The index combines the historical 2019 scenario with 2025 population data and 2026 OSM-derived indicators. Those vintages are not a temporally consistent earthquake-loss model.
- Scores are relative to the selected neighborhoods and source-data ranges; they are not absolute risk levels. Changes in the comparison set or source data can change scores and ranks.
- The index does not establish seismic hazard, structural vulnerability, evacuation feasibility, response time, or causation. It must not be presented as a validated earthquake-risk score.
- The default and sensitivity weights are explicit assumptions for exploration. For an academic final result, confirm indicator selection and weights with the advisor/domain experts, preferably through a documented elicitation method; report that validation separately.

The stricter `analysis/relative_priority_score_guarded.py` remains a separate analysis path and retains its own source-validation requirements. Do not treat its guarded inputs or any AFAD point sample as this index's neighborhood-level data.
