# From experiment to production: the well alarm

The model is an experiment. The data path and the sensor health page could start earlier.

## The design, step by step

1. The site gateway reads the historian. It cannot write to the control system.
2. It stores data for 24 hours and packs ten seconds into one message.
3. The stream keeps the order for each well.
4. One function builds minutes by event time and marks late ones.
5. Sensor health comes first. A broken sensor blocks the alarm for that well.
6. The limit and the model score each minute. Both are shown.
7. The operator answers "useful" or "false". The answer is stored for training.

## Size, calculated

| Fact | Value |
| --- | --- |
| Wells | 1,000 |
| Readings a second, 27 values each | 1,000 |
| Raw messages a day, 200 bytes each | 17 GB |
| The same as Parquet, 15.7 bytes a row | 1.4 GB |
| Minute rows a day | 1.44 million |

## Next three steps

1. Sensor health page for 50 wells
2. Silent test for eight weeks, limits fixed before the start
3. Ask operators to judge 200 alarms

## Review with the six pillars of the AWS Well-Architected Framework

| Pillar | Shown in this work | Needed for production |
| --- | --- | --- |
| **Operations** | Model card, repair job | Alarm if a site is silent for 10 minutes |
| **Security** | One-way data flow | Certificates for each site, network test |
| **Reliability** | Crash test, late data repaired | Two zones, test with a broken line |
| **Performance** | Minutes in place of seconds | Alarm on the screen in under 5 minutes |
| **Cost** | Packed messages cost 73% less | Old seconds move to cheap storage |
| **Sustainability** | Small tree model, no graphics card | Keep seconds only around events |
