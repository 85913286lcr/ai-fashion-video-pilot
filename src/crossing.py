"""
crossing.py - the "crossing outfit change" TEMPLATE, driven by one config file per brand.

The template (this file) is fixed: one continuous 15 s shot, she waits at a pedestrian crossing, four tall
vehicles pass close to the camera and each one fully hides her while her outfit changes, then the green man
lights up and she walks toward the camera. Everything brand-specific lives in brands/<brand>.json:
products + garment descriptions, shoes and accessories per look, one action per look, scene (location of the
street), vehicles, wind, and brand-specific fidelity notes. Onboarding a new brand = writing one JSON file.

Built from the Topazette iterations (sg_crossing.py):
  - tall vehicles in the near lane (narrow occluders failed), no person image uploaded (privacy filter),
    official-skill prompt style (timeline, swap rule, negative list), one action per look, varied gaze, wind,
    explicit shoes per look (the model kept adding white sneakers), no lettering on vehicles,
    16-frame vision QC, self-repair loop, per-run log for the pilot metrics (qc_eval.py).

Usage (brand = topazette | lovebonito | ...):
  python src/crossing.py --brand lovebonito --plate          2 empty-street options (~USD 0.08)
  python src/crossing.py --brand lovebonito --use-plate 1    pick option 1 as the scene for videos
  python src/crossing.py --brand lovebonito --auto           self-repair loop, 480p Flash, <=3 rounds (~USD 1/round)
  python src/crossing.py --brand lovebonito --video --res 1080p --pro   final 1080p Pro clip
  options: --n 2 (two seeds in parallel), --res 480p|720p|1080p, --pro, --rounds N
"""
import io
import json
import os
import random
import shutil
import subprocess
import sys
from datetime import datetime

import imageio_ffmpeg
import requests
from PIL import Image

import config
import common as base
from common import HEADERS, to_data_url, wait

ARGS = sys.argv[1:]
if "--brand" not in ARGS:
    sys.exit(__doc__)
BRAND = ARGS[ARGS.index("--brand") + 1]
CFG = json.load(open(f"brands/{BRAND}.json"))
OUT = f"outputs/crossing_{BRAND}"
base.OUT = OUT
base.LOG = f"{OUT}/generation_log.csv"
PLATE = f"{OUT}/plate.png"
DURATION, RATIO = 15, "9:16"
MODEL = config.VIDEO_MODEL_PRO if "--pro" in ARGS else config.VIDEO_MODEL_FAST
RESOLUTION = ARGS[ARGS.index("--res") + 1] if "--res" in ARGS else "480p"
LOOKS = CFG["looks"]            # exactly 5: the first opens the video, the last is worn for the walk
assert len(LOOKS) == 5 and len(CFG["vehicles"]) == 4, "the template needs 5 looks and 4 vehicles"

TIMES = ["00:00-00:02.5", "00:03.2-00:05.0", "00:05.7-00:07.5", "00:08.2-00:10.0", "00:10.7-00:12.0"]
GAPS = ["00:02.5-00:03.2", "00:05.0-00:05.7", "00:07.5-00:08.2", "00:10.0-00:10.7"]


def look_line(i, look):
    head = f"she wears [Image {i + 2}]" if i == 0 else f"she now wears [Image {i + 2}]"
    return f"{TIMES[i]}: {head} with {look['shoes']} and {look['accessories']}; {look['action']}"


def build_prompt(extra=""):
    lines = []
    for i, look in enumerate(LOOKS):
        lines.append(look_line(i, look))
        if i < 4:
            lines.append(f"{GAPS[i]}: {CFG['vehicles'][i]} passes close to the camera and fully hides her.")
    p = f"""Generate a 15-second photorealistic street-crossing outfit-change video in one continuous take. Strictly follow [Image 1] for the Singapore street, background buildings, zebra crossing, traffic-light pole, framing, lighting and colours; keep her as large in the frame as the empty standing spot suggests. {CFG['woman']} stands on the far pavement in the centre of the frame, full body visible, waiting at the crossing; there is only this one woman throughout and her face, hair and body stay identical. [Image 2] through [Image 6] are the five complete outfits she wears, in this exact order.

Fixed camera: completely stationary eye-level shot from the near pavement, no pan, tilt, zoom or cut. Street, buildings and pole never move.

Occlusion rule: every outfit change is caused by a tall vehicle driving fast from left to right in the NEAR lane, very close to the camera. The vehicle is much taller and wider than her, so for a moment it completely hides her from hair to shoes. Only the parts of her that the vehicle has fully passed may show the next outfit; nothing changes before or beside the vehicle; no frame ever shows two outfits on her at once. Each vehicle triggers exactly one change.

{chr(10).join(lines)}
00:12.0-00:15.0: the pedestrian light turns to the green walking man and she walks across the zebra crossing toward the camera with {CFG['walk_style']}, hair and hem moving with each step, ending close to the camera in a clear full-body view and a small natural smile.

Wind: {CFG['wind']} Her gaze changes between the camera, her accessories, the street and the traffic light; she never keeps looking to the same side.

Framing: she stands on the far pavement right behind the kerb, close to the camera, her full body large in the frame, so her face and the clothes are detailed.

Outfit fidelity: copy each outfit's colour, print, cut, neckline and length exactly from its reference; {CFG['fidelity_notes']} Never mix outfits; ignore the backgrounds of the product photos. Shoes and accessories exactly as listed for each look; never sneakers or trainers; no visible brand logos on bags or accessories; no props other than those listed.

Image quality: {CFG['light']}, stable exposure and white balance, real skin texture, crisp detail in her face, hair and fabric. Vehicles have plain painted sides with no lettering, no numbers, no route displays, no logos and no readable number plates.

No dialogue. No white or black flashes, jump cuts, hard cuts, crossfades, dissolves, glows, sudden whole-body changes, clothing flicker, half-and-half outfits, character drift, face changes, duplicate people, other pedestrians, extra limbs, subtitles, text, logos, watermarks or music."""
    return p + (f"\n\nCorrections from the previous attempt (must fix): {extra}" if extra else "")


QC_CHECKS = f"""Q1 five different outfits appear in the order of GARMENT 1..5 and each matches its reference (colour, print, cut)
Q2 every outfit change happens only while a vehicle fully hides her (no change in plain view)
Q3 no frame shows two outfits on her at the same time (half-and-half)
Q4 the same single woman throughout (face, hair, body), no other pedestrians, no duplicates
Q5 the camera and street stay fixed and stable; the scene matches: {CFG['scene_short']}
Q6 natural, non-stiff movement with varied gaze; the final walk toward the camera looks real
Q7 shoes and accessories fit each look ({CFG['qc_style']}); no sneakers, no text, logos or watermarks on vehicles or bags"""


def garment(look):
    """Product photo with the real model's head cropped off (garment only)."""
    img = Image.open(f"{CFG['product_dir']}/{look['product']}.png").convert("RGB")
    w, h = img.size
    crop = img.crop((0, int(h * CFG["face_crop"]), w, h))
    os.makedirs(f"{OUT}/garment_refs", exist_ok=True)
    crop.save(f"{OUT}/garment_refs/{look['product']}_garment.jpg", quality=92)
    return crop


def make_plates():
    for i, prompt in enumerate(CFG["plate_prompts"], 1):
        path = f"{OUT}/plate_option_{i}.png"
        if os.path.exists(path):
            print(f"{path} exists, skipping.")
            continue
        body = {"model": config.IMAGE_MODEL, "prompt": prompt, "size": "1440x2560",
                "seed": random.randint(1, 2**31 - 1), "response_format": "url", "watermark": False}
        r = requests.post(f"{config.BASE_URL}/images/generations", headers=HEADERS, json=body, timeout=600)
        if r.status_code != 200:
            print(f"Plate {i} failed HTTP {r.status_code}: {r.text[:300]}")
            continue
        Image.open(io.BytesIO(requests.get(r.json()["data"][0]["url"], timeout=120).content)).save(path)
        base.append_log({"timestamp": datetime.now().isoformat(timespec="seconds"), "variant": f"plate_option_{i}",
                         "model": config.IMAGE_MODEL, "status": "succeeded", "prompt": prompt})
        print(f"Saved {path}")
    print(f"Pick one: python src/crossing.py --brand {BRAND} --use-plate N")


def submit(seed, extra=""):
    content = [{"type": "text", "text": build_prompt(extra)},
               {"type": "image_url", "image_url": {"url": to_data_url(PLATE, 2048)}, "role": "reference_image"}]
    for look in LOOKS:
        content.append({"type": "image_url", "image_url": {"url": to_data_url(garment(look), 1536)},
                        "role": "reference_image"})
    body = {"model": MODEL, "content": content, "resolution": RESOLUTION, "ratio": RATIO, "duration": DURATION,
            "seed": seed, "generate_audio": False, "watermark": False}
    r = requests.post(f"{config.BASE_URL}/contents/generations/tasks", headers=HEADERS, json=body, timeout=300)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:500]}")
    return r.json()["id"]


def frames16(video, name):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    paths = []
    for i in range(16):
        t = 0.2 + i * (DURATION - 0.4) / 15
        p = f"{OUT}/{name}_q{i + 1:02d}.jpg"
        subprocess.run([ff, "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-q:v", "3",
                        p], check=True)
        paths.append(p)
    fr = [Image.open(p) for p in paths]
    w, h = fr[0].size
    sheet = Image.new("RGB", (w * 8, h * 2), "white")
    for i, f in enumerate(fr):
        sheet.paste(f, ((i % 8) * w, (i // 8) * h))
    sheet.save(f"{OUT}/{name}_sheet16.jpg", quality=88)
    return paths


def run_qc(frames):
    content = []
    for i, look in enumerate(LOOKS):
        content += [{"type": "text", "text": f"GARMENT {i + 1} ({look['desc']}):"},
                    {"type": "image_url", "image_url": {"url": to_data_url(garment(look), 640)}}]
    for i, p in enumerate(frames):
        content += [{"type": "text", "text": f"VIDEO FRAME {i + 1} of {len(frames)} (t={0.2 + i * (DURATION - 0.4) / 15:.1f}s):"},
                    {"type": "image_url", "image_url": {"url": to_data_url(p, 640)}}]
    content.append({"type": "text", "text": f"""You are a strict QC reviewer for an apparel brand's TikTok ad.
Run these checks:
{QC_CHECKS}
Answer "pass", "fail" or "unsure" for each with a short reason that names frame numbers. Do not describe what you cannot see.
Return ONLY JSON: {{"checks": {{"Q1": {{"result": "...", "reason": "..."}}, ...}}, "summary": "one sentence",
"main_issue": "biggest problem or 'none'", "fix": "one concrete prompt change for the next run"}}"""})
    for attempt in (1, 2):
        try:
            r = requests.post(f"{config.BASE_URL}/chat/completions", headers=HEADERS, timeout=900,
                              json={"model": config.LLM_MODEL, "messages": [{"role": "user", "content": content}]})
            if r.status_code != 200:
                raise RuntimeError(f"QC HTTP {r.status_code}: {r.text[:300]}")
            text = r.json()["choices"][0]["message"]["content"]
            return json.loads(text[text.find("{"): text.rfind("}") + 1])
        except (requests.RequestException, RuntimeError, ValueError) as e:
            print(f"  QC attempt {attempt} failed: {e}")
    return None


def generate(name, seed, extra, row):
    """Submit, wait, download, QC, log. Returns the log row."""
    tid = submit(seed, extra)
    print(f"Submitted {name} ({MODEL}, {RESOLUTION}, seed {seed}): {tid}")
    t = wait(tid)
    usage = t.get("usage") or {}
    row.update({"timestamp": datetime.now().isoformat(timespec="seconds"), "variant": name, "brand": BRAND,
                "model": MODEL, "resolution": RESOLUTION, "duration_s": DURATION, "seed": seed, "task_id": tid,
                "status": t.get("status"), "prompt_extra": extra,
                "video_tokens": usage.get("completion_tokens") or usage.get("total_tokens") or 0})
    try:
        row["render_s"] = int(t["updated_at"]) - int(t["created_at"])
    except (KeyError, TypeError, ValueError):
        pass
    if t.get("status") == "succeeded":
        video = f"{OUT}/{name}.mp4"
        with open(video, "wb") as fh:
            fh.write(requests.get(t["content"]["video_url"], timeout=300).content)
        row["video_path"] = video
        print(f"Saved {video} | tokens {row['video_tokens']} | render {row.get('render_s')}s")
        qc = run_qc(frames16(video, name))
        if qc:
            fails = [k for k, v in qc.get("checks", {}).items() if v.get("result") != "pass"]
            row.update({"qc_verdict": "approved" if not fails else "rejected", "qc_failed": " ".join(fails),
                        "qc_summary": qc.get("summary"), "qc_main_issue": qc.get("main_issue"), "qc_fix": qc.get("fix")})
            json.dump(qc, open(f"{OUT}/{name}_qc.json", "w"), indent=2, ensure_ascii=False)
            print(f"QC {row['qc_verdict']} | failed: {row['qc_failed'] or '-'} | {qc.get('main_issue')}")
    else:
        print(f"{name} FAILED: {t.get('error')}")
    base.append_log(row)
    return row


def need_plate():
    if not os.path.exists(PLATE):
        sys.exit(f"Missing {PLATE}. Run --plate, then --use-plate N.")


def make_videos(n):
    need_plate()
    stamp = datetime.now().strftime("%m%d_%H%M")
    for i in range(n):
        generate(f"{BRAND}_{stamp}_{i + 1}", random.randint(1, 2**31 - 1), "", {})
    print(f"Done. Videos are in {OUT}/")


def make_auto(max_rounds):
    need_plate()
    run_id = datetime.now().strftime(f"{BRAND}_auto_%m%d_%H%M")
    extra = ""
    for rnd in range(1, max_rounds + 1):
        row = generate(f"{run_id}_r{rnd}", random.randint(1, 2**31 - 1), extra, {"run_id": run_id, "round": rnd})
        if row.get("qc_verdict") == "approved":
            print(f"[{run_id}] approved in round {rnd}.")
            break
        extra = (extra + " " if extra else "") + \
            f"Round {rnd} problem: {row.get('qc_main_issue') or ''} Fix: {row.get('qc_fix') or ''}".strip()
    else:
        print(f"[{run_id}] not approved after {max_rounds} rounds; a human should review.")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if "--plate" in ARGS:
        make_plates()
    elif "--use-plate" in ARGS:
        k = ARGS[ARGS.index("--use-plate") + 1]
        shutil.copy(f"{OUT}/plate_option_{k}.png", PLATE)
        print(f"{PLATE} <- plate_option_{k}.png")
    elif "--auto" in ARGS:
        make_auto(int(ARGS[ARGS.index("--rounds") + 1]) if "--rounds" in ARGS else 3)
    elif "--video" in ARGS:
        make_videos(int(ARGS[ARGS.index("--n") + 1]) if "--n" in ARGS else 1)
    elif "--print-prompt" in ARGS:
        print(build_prompt())
    else:
        print(__doc__)
