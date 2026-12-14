"""Supplementary pass: count purchase events per session across the full file."""
from collections import Counter
from pathlib import Path
import json
import pandas as pd

root = Path(__file__).parent
csv_path = root / "2019-Oct.csv" / "2019-Oct.csv"
counts = Counter()
for frame in pd.read_csv(csv_path, usecols=["event_type", "user_session"], chunksize=2_000_000, dtype={"event_type":"string", "user_session":"string"}):
    p = frame.loc[frame.event_type.eq("purchase"), "user_session"].dropna().value_counts()
    counts.update(p.to_dict())
summary = {
    "purchase_sessions": len(counts),
    "purchase_session_event_count_distribution": dict(sorted(Counter(counts.values()).items())),
    "purchase_events_in_sessions": sum(counts.values()),
    "sessions_with_multiple_purchase_events": sum(v > 1 for v in counts.values()),
}
path = root / "audit_oct_summary.json"
data = json.loads(path.read_text(encoding="utf-8"))
data.update(summary)
path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False), flush=True)
