"""Small shared helpers: auth header, image encoding, task polling, run log."""
import base64
import io
import os
import time

import pandas as pd
import requests
from PIL import Image

import config

HEADERS = {"Authorization": f"Bearer {config.API_KEY}", "Content-Type": "application/json"}
OUT = "outputs"
LOG = f"{OUT}/generation_log.csv"


def to_data_url(img_or_path, max_side=None):
    img = Image.open(img_or_path) if isinstance(img_or_path, str) else img_or_path
    img = img.convert("RGB")
    if max_side:
        img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def wait(task_id):
    """Poll an async Seedance task until it finishes."""
    start = time.time()
    while True:
        t = requests.get(f"{config.BASE_URL}/contents/generations/tasks/{task_id}", headers=HEADERS, timeout=60).json()
        if t.get("status") in ("succeeded", "failed", "expired"):
            return t
        print(f"  {task_id}: {t.get('status')} ({int(time.time() - start)}s)")
        time.sleep(10)


def append_log(row):
    """One row per generation: model, resolution, seed, tokens, render time, QC result (+ human verdict later)."""
    df = pd.DataFrame([row])
    df["human_verdict"], df["human_issue"] = "", ""
    if os.path.exists(LOG):
        df = pd.concat([pd.read_csv(LOG), df], ignore_index=True)
    df.to_csv(LOG, index=False)
