# Well Watch

**Can an alarm that learned on some oil wells protect a well it has never seen?** This project tests that on 32,872,250 real one-second rows from 40 wells.

| Test | AUC |
|---|---|
| Minutes mixed at random | 0.998 |
| Files mixed at random | 0.970 |
| **Wells the model never saw** | **0.673** |
| **New wells, relative signals only** | **0.819** |
| A simple limit, no model | 0.721 |

The first number looks great and means nothing. Only the tests on new wells answer the question.

At about two false alarms per well and day, the model finds 76 of 107 recorded events, and a simple limit finds 50. Nearly all of that advantage comes from one slow event, scale in the valve (28 of 36 against 0). For sudden events the simple limit is as good or better. See the [model card](MODEL_CARD.md).

![Design for a real site](docs/design.svg)

## Data quality comes first
- 4 of 27 sensors are empty in every file.
- The pressure gauge deep in the well does not move in 652 of 827 files (79%).
- 10.8% of the minutes of a well appear in more than one file.

## The stream test
`stream/` sends 86,400 real readings (four hours from six wells) through Apache Kafka with repeats, disorder and a ten-minute break, and kills the reader twice. Result: 1,434 of 1,444 one-minute averages are right at once, and all 1,444 after the daily repair.

## Run it
```
pip install -r requirements.txt
git clone --depth 1 https://github.com/petrobras/3W ../3W
python prepare.py ../3W/dataset out       # 11 seconds on 4 cores
python model.py out                       # writes results.json
pytest stream/test_windows.py               # three quick tests, no broker needed
python stream/test_stream.py localhost:9092 ../3W/dataset    # needs a running Kafka broker
```

## Read more
[Decisions](docs/decisions.md): what was chosen, what was given up, what would change it. [Way to production](docs/production.md): design step by step, size, six quality pillars.

## Limits
The alarm settings were chosen after seeing the scores. Several recordings can belong to one event. There are only 169 days of normal operation. Events 3 and 4 are left out, because they have no normal period.

## What this is
A demonstration by Zafer Yorgancı, built with the help of AI coding tools. It is not client work and has not run in production.

Data: [3W data set 2.0.0](https://github.com/petrobras/3W), Petrobras, CC BY 4.0. It is not part of this repository.
