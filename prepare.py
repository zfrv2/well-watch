"""Step 1: read every real file once. Profile the raw data and write one row per minute."""
import glob, os, sys, time, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
SRC = sys.argv[1]
OUT = sys.argv[2]

def one(path):
    d = pd.read_parquet(path)
    if d.index.name == "timestamp": d = d.reset_index()
    kind, name = path.split("/")[-2:]
    well, start = name[:-8].split("_")
    tags = [c for c in d.columns if c not in ("timestamp", "class", "state")]
    v = d[tags].astype("float64")
    filled = v.notna().sum()
    const = v.nunique() <= 1            # a sensor that never moves in the whole file
    q = pd.DataFrame({"file": name, "event": int(kind), "well": well, "tag": tags, "rows": len(d),
                      "filled": filled.values, "frozen": (const & (filled > 0)).values})
    lab = d["class"]
    minute = d["timestamp"].dt.floor("min")
    m = v.groupby(minute).mean().astype("float32")
    g = lab.groupby(minute).max()
    m["label"] = g.astype("float32")
    m["unlabelled"] = lab.isna().groupby(minute).mean().astype("float32")
    m = m.reset_index().rename(columns={"timestamp": "minute"})
    m.insert(0, "file", name); m.insert(1, "event", int(kind)); m.insert(2, "well", well)
    gaps = int((d["timestamp"].diff().dt.total_seconds().iloc[1:] != 1).sum())
    return q, m, dict(file=name, rows=len(d), gaps=gaps, dup=int(d["timestamp"].duplicated().sum()), bytes=os.path.getsize(path))

if __name__ == "__main__":
    t = time.time()
    files = sorted(glob.glob(SRC + "/[0-9]/WELL-*.parquet"))
    with ProcessPoolExecutor(4) as ex: r = list(ex.map(one, files, chunksize=8))
    os.makedirs(OUT, exist_ok=True)
    pd.concat([x[0] for x in r]).to_parquet(OUT + "/quality.parquet")
    pd.concat([x[1] for x in r]).to_parquet(OUT + "/minutes.parquet")
    pd.DataFrame([x[2] for x in r]).to_parquet(OUT + "/files.parquet")
    print(len(files), "files", round(time.time() - t), "s")
