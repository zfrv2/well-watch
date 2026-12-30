# Decisions

Each record says what was chosen, what was given up, and what would change the choice.

## 1. Split the test by well
**Question:** how do we know that the alarm works?
**Options:** mix minutes, mix files, or hold back complete wells.
**Chosen:** hold back wells. A client will use the alarm on wells that the model has never seen.
**Given up:** the beautiful score. It falls from 0.998 to 0.673.
**Change it if:** the alarm is only for wells with a long history. Then split by time inside each well.

## 2. Relative signals only
**Question:** which inputs does the model get?
**Chosen:** changes against the last hour, changes against the start, and how nervous the signal is. No absolute pressure.
**Why:** absolute values tell the model which well it is. Without them the score on new wells rises from 0.673 to 0.819.
**Given up:** information that helps on known wells.
**Change it if:** each well has months of its own data.

## 3. Always compare with a simple limit
**Chosen:** a limit on the size of the change, tested in the same way.
**Why:** it beat the first model on new wells. Per type of event it is still as good or better for sudden events.
**Result:** the recommendation is to run both, not to replace the limit.

## 4. Kafka, with the position stored in the target database
**Question:** how does each reading count exactly once after a crash?
**Options:** Kafka transactions, or results and position in one database transaction.
**Chosen:** one database transaction. The target is a database, and Kafka transactions do not reach it.
**Given up:** some speed, and the reader must own its partitions.
**Change it if:** the target is another Kafka topic.

## 5. Wait two minutes for late data, repair the rest once a day
**Given up:** complete numbers at once. Ten of 1,444 minutes were incomplete until the repair.
**Change it if:** operators need earlier alarms, or if the network is often down for longer.

## 6. No control
The alarm advises. Nothing here can change a machine. That is a safety decision and not a technical one.
