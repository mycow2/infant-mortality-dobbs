# Extension: Did Border Crossing Blunt the Effect of Abortion Bans?

Extends the Gemmill et al. (2024) replication. The synthetic control estimates the effect of Texas' ban on the state as a whole. This extension asks **who inside ban states was actually affected**.

## Question
Within states that ban abortion, did counties close to a state where abortion is legal see a smaller rise in infant mortality than interior counties, or counties that only border other ban states?

## Idea
- Residents near an open state can drive across for an abortion, so the ban barely changes their access.
- Residents in the interior, or next to other ban states, can't do that easily. The ban should hit them hardest.
- Mechanism: congenital anomalies (the cause of death driving the jump in the replication) are usually diagnosed around 20 weeks, well after the 6-week cutoff. Those families have to travel, so distance should matter most for them.

## Built-in test in Texas
- **Sept 2021 – mid 2022:** SB8 in effect, but Oklahoma, Louisiana, Arkansas and New Mexico are still open.
- **After Dobbs (June 2022):** Oklahoma, Louisiana and Arkansas ban too. Only New Mexico stays open.
- So counties near OK/LA lose their nearby option in 2022, while El Paso (next to NM) keeps it.

## Specification
```
Y_ct = β·(Ban × NearOpen)_ct + county FE + state×year FE + ε
```
- `c` = county (or group of counties), `t` = year
- `NearOpen` = within ~100 miles of a state where abortion is legal **in that year**
- State×year fixed effects absorb the statewide ban effect (that's what the synthetic control measures). β is the gap between near-border and other counties.
- **Hypothesis: β < 0.**
- Sample: all ban states pooled. Texas alone is too small: El Paso is only ~3% of Texas births.
- Run births as the outcome first. If births don't rise less near the border, crossing isn't happening at a scale that would matter.

## Data (CDC WONDER)
WONDER hides county counts under 10. To get around that, **select a whole group of counties in the location filter and group by State, Year**. WONDER returns combined counts, which aren't suppressed. The groups come from `border_exposure.ipynb`.

One query per outcome × group (about 9 in total), years 2018–2024, saved as `Data/Raw/Border/<outcome>_<group>.csv`:

| Outcome | Database |
|---|---|
| `infant` | Multiple Cause of Death, age < 1 year |
| `neonatal` | Same, under 28 days |
| `births` | Natality (only larger counties are named, so near-group births may be incomplete) |

Groups to pull: `always_near_open`, `lost_access`, `gained_access`. `never_near_open` = state total (already in the replication data) minus these. `border_clean.ipynb` builds the panel.

## Caveats
- Selection: people who can afford to travel are different from those who can't.
- Small samples: report confidence intervals, not just significance.
- Ban dates vary by state, and some bans were blocked by courts on and off. Check every date in step 2.

## Key reference
Dench, Pineda-Torres & Myers (2024), *The effects of post-Dobbs abortion bans on fertility*, Journal of Public Economics. They find the bans' fertility effects grow with distance to a clinic. This extension asks the same question for infant mortality.
