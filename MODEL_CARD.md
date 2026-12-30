# Model card: well alarm

| | |
|---|---|
| Purpose | Tells an operator that a well may be leaving its normal state. Advice only |
| Not for | Automatic shutdown, safety functions, wells without the six signals |
| Input | Six pressures and temperatures as one-minute averages, changed to relative signals |
| Method | Gradient boosted trees, 150 rounds. Each well has the same weight in training |
| Training data | 3W 2.0.0, real recordings only: 431,040 labelled minutes, 40 wells |
| Test | Eight rounds. The test wells never appear in training |
| Result | AUC 0.819 on new wells. 76 of 107 events at 1.88 false alarms per well and normal day. Median delay 19 minutes |
| Compared with a simple limit | Better for slow scale (28 of 36 against 0). Not better for sudden events |
| Weak points | Quick blockage of the valve: 1 of 6 found. Plug in the service line: 6 of 14 |
| Known bias | A few wells give most of the recordings. Settings were chosen after seeing the scores |
| Human control | Each alarm shows the signals behind it. The operator answers "useful" or "false" |
| Check again when | A new type of well is added, a sensor is replaced, or false alarms double |
| Status | Experiment. Not approved for operation |
