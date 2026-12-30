"""Runs once a day. Finds minutes that received late readings and calculates only those again from the stored topic."""
import json, sqlite3, sys
from confluent_kafka import Consumer, TopicPartition

def main(broker, topic, db):
    c = sqlite3.connect(db); need = {(w, s // 60) for w, s in c.execute("select well, second from late")}
    k = Consumer({"bootstrap.servers": broker, "group.id": "repair", "enable.auto.commit": False})
    parts = list(k.list_topics(topic, 20).topics[topic].partitions); end = {p: k.get_watermark_offsets(TopicPartition(topic, p))[1] for p in parts}
    k.assign([TopicPartition(topic, p, 0) for p in parts]); pos, all_ = dict.fromkeys(parts, 0), {}
    while any(pos[p] < end[p] for p in parts):
        for m in k.consume(5000, 1.0):
            if m.error(): continue
            r, w = json.loads(m.value()), m.key().decode(); pos[m.partition()] = m.offset() + 1
            if (w, r["s"] // 60) in need: all_.setdefault((w, r["s"] // 60), {})[r["s"]] = r["v"]
    with c:
        c.executemany("insert or replace into minute values (?,?,?,?)", [(*key, sum(v[s] for s in sorted(v)) / len(v), len(v)) for key, v in all_.items()])
    print(json.dumps(dict(minutes_repaired=len(all_))))
if __name__ == "__main__": main(*sys.argv[1:4])
