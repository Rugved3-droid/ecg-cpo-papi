"""Step 0.1a: mirror processed_data + meta_information of SCG-RHC v1.0.0 from PhysioNet.
wget is unavailable on this machine and the /files/ directory index returns 502, so files are
fetched individually from SHA256SUMS.txt and verified against it. raw_data/{macLabData,wearable_patch} and signal_preview/
are skipped (not needed for Phase 0). Usage: python -I scripts/s00_download.py <dest_dir> [--headers-only]
"""
import hashlib, sys, time, urllib.request
from pathlib import Path

BASE = "https://physionet.org/files/scg-rhc-wearable-database/1.0.0/"
dest = Path(sys.argv[1]); headers_only = "--headers-only" in sys.argv
dest.mkdir(parents=True, exist_ok=True)

def fetch(rel, out):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(BASE + rel, timeout=120) as r, open(out, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
            return
        except Exception as e:
            print(f"retry {attempt+1} {rel}: {e}", flush=True); time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"failed {rel}")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

sums = dest / "SHA256SUMS.txt"
if not sums.exists():
    fetch("SHA256SUMS.txt", sums)
entries = [l.split(maxsplit=1) for l in sums.read_text().splitlines() if l.strip()]
wanted = [(h, p.strip()) for h, p in entries if p.strip().startswith(("processed_data/", "meta_information/", "raw_data/annotations/"))]
if headers_only:
    wanted = [(h, p) for h, p in wanted if not p.endswith(".dat")]
from concurrent.futures import ThreadPoolExecutor

def one(item):
    h, rel = item
    out = dest / rel; out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and sha(out) == h:
        return 0
    tmp = out.with_suffix(out.suffix + ".part")
    fetch(rel, tmp)
    if sha(tmp) != h:
        print("CHECKSUM MISMATCH", rel, flush=True); return 1
    tmp.replace(out); print("ok", rel, flush=True); return 0

with ThreadPoolExecutor(max_workers=8) as ex:
    bad = sum(ex.map(one, wanted))
print(f"done: {len(wanted)} files, {bad} mismatches")
