# Solar Microgrid Battery Optimisation

Linear programme (SciPy HiGHS) that schedules a battery to reduce electricity cost and carbon emissions. ![schedule](results/schedule.png)

## Run
    pip install -r requirements.txt
    python optimise.py

## Results
| strategy | mean cost per day | mean kg CO2 per day |
|---|---|---|
| no battery | 52.13 | 150.0 |
| optimised (cost) | 44.25 | 136.8 |
| optimised (cost + carbon) | 44.25 | 136.0 |

## Limitations
- All profiles are simulated, over 100 days
- Perfect foresight of demand and solar, so savings are an upper bound
- Battery degradation is ignored
- Adding a carbon price changed emissions only slightly
