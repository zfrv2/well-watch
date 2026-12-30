"""Sends real well readings through a real Kafka broker with repeats, disorder and late data, kills the reader twice,
and compares the result with a plain calculation. Usage: python test_stream.py <broker> <3W dataset folder>"""
import glob, json, random, sqlite3, subprocess, sys, time, os
import pandas as pd
from confluent_kafka import Producer
from confluent_kafka.admin import AdminClient, NewTopic

broker, src = sys.argv[1], sys.argv[2]; topic, db = f"p-tpt-{int(time.time())}", f"/tmp/stream-{int(time.time())}.db"
r = random.Random(1); data = {}
for f in sorted(glob.glob(f"{src}/0/WELL-*.parquet"), key=os.path.getsize, reverse=True):
    w = os.path.basename(f)[:10]
    if w in data: continue
    d = pd.read_parquet(f, columns=["P-TPT"])["P-TPT"].dropna().iloc[:4 * 3600]      # subsea pressure, one reading a second
    if len(d) == 4 * 3600: data[w] = [(int(t.timestamp()), float(v)) for t, v in d.items()]
    if len(data) == 6: break
HELD = sorted(data)[0]
admin = AdminClient({"bootstrap.servers": broker}); admin.create_topics([NewTopic(topic, 3, 1)])[topic].result(20)
send = []                                    # (arrival time, well, event time, value)
base = {w: rows[0][0] for w, rows in data.items()}
sent_twice = disorder = held = 0
for w, rows in data.items():
    for s, v in rows:
        at = s - base[w]; x = r.random()
        if x < .05: at += r.uniform(5, 90); disorder += 1          # the network delays it, within the allowed two minutes
        if w == HELD and 7200 <= s - base[w] < 7800: at = 9000 + r.random(); held += 1   # ten minutes held back at the site
        send.append((at, w, s, v))
        if r.random() < .02: send.append((at + r.uniform(0, 60), w, s, v)); sent_twice += 1
send.sort(); p = Producer({"bootstrap.servers": broker, "linger.ms": 20, "enable.idempotence": True}); t = time.time()
for i, (_, w, s, v) in enumerate(send):
    p.produce(topic, json.dumps(dict(s=s, v=v)), key=w)
    if i % 5000 == 0: p.poll(0)
p.flush(); sec = time.time() - t
runs = []
for crash in (30000, 47000, 0):
    o = subprocess.run([sys.executable, "consumer.py", broker, topic, db, str(crash)], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__)))
    runs.append((o.returncode, o.stdout.strip() or o.stderr[-300:])); print(runs[-1])
c = sqlite3.connect(db); got = {(w, m): (v, n) for w, m, v, n in c.execute("select * from minute")}; late = c.execute("select well, count(*) from late group by 1").fetchall()
want = {}
lateset = {(w, s) for w, s in c.execute("select well, second from late")}
for w, rows in data.items():
    for s, v in rows: want.setdefault((w, s // 60), []).append((s, v))
exact = {k: (sum(v for _, v in x) / len(x), len(x)) for k, x in want.items()}
same = sum(k in got and got[k] == v for k, v in exact.items()); touched = {(w, s // 60) for w, s in lateset}
wrong = [k for k in exact if got.get(k) != exact[k] and k not in touched]
fix = subprocess.run([sys.executable, "repair.py", broker, topic, db], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__)))
after = {(w, m): (v, n) for w, m, v, n in sqlite3.connect(db).execute("select * from minute")}
out = dict(kafka="4.4.0", wells=len(data), readings=sum(map(len, data.values())), sent=len(send), sent_twice=sent_twice, out_of_order=disorder, held_back=held, send_seconds=round(sec, 2),
           reader_runs=runs, counts=dict(c.execute("select * from count")), late=dict(late), minutes=len(exact), identical=same, minutes_with_late_data=len(touched), wrong_without_reason=len(wrong),
           repair=json.loads(fix.stdout), identical_after_repair=sum(after.get(k) == v for k, v in exact.items()))
print(json.dumps(out, indent=1)); json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w"), indent=1)
assert not wrong and after == exact
