"""Reads the topic, builds minutes, stores them. State, results and position are saved in one transaction.
After a crash it continues from the saved position, so every reading counts exactly once."""
import json, pickle, sqlite3, sys, time
from confluent_kafka import Consumer, TopicPartition
from windows import Minutes

def main(broker, topic, db, crash_after=0):
    c = sqlite3.connect(db, isolation_level=None)
    c.executescript("""create table if not exists minute(well text, minute int, value real, n int, primary key(well, minute));
        create table if not exists position(part int primary key, next int, state blob);
        create table if not exists late(well text, second int, value real);
        create table if not exists count(kind text primary key, n int)""")
    k = Consumer({"bootstrap.servers": broker, "group.id": "minutes", "enable.auto.commit": False, "auto.offset.reset": "earliest", "enable.partition.eof": False})
    parts = sorted(k.list_topics(topic, 20).topics[topic].partitions)
    saved = {p: (n, pickle.loads(s)) for p, n, s in c.execute("select * from position")}
    state = {p: saved[p][1] if p in saved else Minutes() for p in parts}
    end = {p: k.get_watermark_offsets(TopicPartition(topic, p))[1] for p in parts}
    pos = {p: saved[p][0] if p in saved else 0 for p in parts}
    k.assign([TopicPartition(topic, p, pos[p]) for p in parts])
    seen, t = 0, time.time()
    while any(pos[p] < end[p] for p in parts):
        batch = k.consume(5000, 1.0)
        c.execute("begin")
        for m in batch:
            if m.error(): continue
            p, r = m.partition(), json.loads(m.value()); w = m.key().decode()
            kind = state[p].add(w, r["s"], r["v"]); pos[p] = m.offset() + 1; seen += 1
            c.execute("insert into count values (?,1) on conflict(kind) do update set n=n+1", (kind,))
            if kind == "late": c.execute("insert into late values (?,?,?)", (w, r["s"], r["v"]))
            for row in state[p].ready(w): c.execute("insert into minute values (?,?,?,?)", (w, *row))
            if crash_after and seen >= crash_after:
                import os; os._exit(9)          # the power goes off in the middle of a batch
        for p in parts: c.execute("insert or replace into position values (?,?,?)", (p, pos[p], pickle.dumps(state[p])))
        c.execute("commit")
    c.execute("begin")
    for p in parts:
        for w in list(state[p].open):
            for row in state[p].finish(w): c.execute("insert into minute values (?,?,?,?)", (w, *row))
    c.execute("commit")
    print(json.dumps(dict(read=seen, seconds=round(time.time() - t, 2))))

if __name__ == "__main__": main(*sys.argv[1:4], int(sys.argv[4]) if len(sys.argv) > 4 else 0)
