# AI Fashion Video Pilot for e-commerce sellers: what a usable video really costs

> **Independent concept by Rachelle (Congrui) Liu.** Not affiliated with, sponsored or endorsed by Topazette,
> Love Bonito or TikTok. All people in the videos are AI-generated. Brand product photos are not included in this
> repo; they were used as references from the brands' public product pages.

<table>
<tr>
<td align="center"><a href="https://85913286lcr.github.io/ai-fashion-video-pilot/"><img src="docs/media/topazette_poster.jpg" width="300" alt="Topazette video"></a><br><b>Brand 1 · Topazette</b> · summer edit</td>
<td align="center"><a href="https://85913286lcr.github.io/ai-fashion-video-pilot/"><img src="docs/media/lovebonito_poster.jpg" width="300" alt="Love Bonito video"></a><br><b>Brand 2 · Love Bonito</b> · workday edit</td>
</tr>
</table>

▶ **Watch both 15-second videos:** [project page](https://85913286lcr.github.io/ai-fashion-video-pilot/) · or play them here:

https://github.com/user-attachments/assets/bd99ae35-b7c2-444b-87bb-b7ece034f438

https://github.com/user-attachments/assets/778a479b-8a8e-4fce-977c-680f66953c10

**The cheapest AI videos I made turned out to be the most expensive.**

I built this pilot for fashion sellers on TikTok Shop and other e-commerce platforms in Singapore. They list many
SKUs, every SKU needs fresh short videos, and shoots are slow and costly. I made 15 outfit videos on BytePlus
ModelArk (Seedance for video, Seedream for scenes, a vision LLM for QC). 0 of the 9 low-resolution videos were
usable. At 1080p, 3 of 6 were. Paying more per video made each usable video cheaper.

## What I found

| | Common approach | What I did | Result |
|---|---|---|---|
| Cost | Run cheap settings many times to save money | Test ideas at 480p (about USD 1), pay for 1080p (about USD 8) once the idea works | About USD 20 per usable video in the pilot; around USD 9 estimated with this flow |
| Quality | Trust the AI check, or eyeball every video | Checked the AI QC against my own review of 15 videos | 64% agreement. All 4 wrong approvals were about sharpness or subject size on a phone, so a person still signs off |
| Reuse | Write new prompts for every brand | Turned the shot into a template; each brand is one config file | Brand 2 (Love Bonito) took one JSON file and no code changes |

## Pilot numbers

| | |
|---|---|
| Videos generated (crossing template) | 15 |
| Approved by human review | 3 (2 brands) |
| AI QC agreement with human review | 64% (9 of 14) |
| Cost per approved video in the pilot | about USD 20 (list price, before tax) |
| Cost per approved video with the tiered flow | about USD 9 when the 1080p final passes on the first try (one 480p test + one 1080p final) |
| Second brand onboarding | 1 JSON config file, no code changes |

**How I ran it:** the stages, gates, metrics and the feedback I would send to the product team are in
[docs/pilot_playbook.md](docs/pilot_playbook.md).

## The template

One continuous 15-second shot at a Singapore pedestrian crossing. She waits for the green man; four tall
vehicles pass close to the camera, and each one fully hides her while her outfit changes. When the light turns
green she walks toward the camera. Template = scene + timeline + rules. Variable = brand, products, styling.

```
brands/<brand>.json ──► crossing.py ──► Seedance (reference images: street plate + 5 garments)
   products, styling,        │                    │
   scene, vehicles,          │                    ▼
   actions, wind             │            15 s video (480p test / 1080p final)
                             │                    │
                             │                    ▼
                             │            16 frames ──► vision LLM QC (7 checks) ──► fix suggestion
                             │                    │                                       │
                             └── self-repair loop ◄───────────── rejected? ◄──────────────┘
                                                  │
                                                  ▼
                                generation_log.csv (tokens, render time, seed, QC)
                                                  │
                                       human review ──► qc_eval.py (agreement, pass rate, cost)
```

## How the work maps to a forward-deployed pilot

**1. Discovery.** Fashion sellers on TikTok Shop list many SKUs, and each one needs several short videos to keep
ads fresh. I picked one use case (an outfit-change video per collection), set acceptance
criteria (outfit fidelity, no visible swap, one consistent person, sharp enough on a phone, no logos or text),
and used a real Singapore seller's public product pages as the "customer assets".

**2. Prototype.** Seedance 2.5 with multiple reference images, Seedream for the street plates, and a vision LLM
reviewing 16 frames per video against a 7-point checklist. I compared settings on the same prompt:

| Setting | Tokens (15 s) | List cost | Render time | Human pass rate |
|---|---|---|---|---|
| Flash 480p | 144,512 | USD 1.01 | about 1 min | 0 of 7 (too soft on a phone) |
| Flash 720p | 324,900 | USD 2.27 | about 1 min | 0 of 1 |
| Pro 720p | 324,900 | USD 3.48 | about 5 min | 0 of 1 |
| Pro 1080p | 731,025 | USD 7.82 | about 5 min | 3 of 6 |

**3. Pilot delivery.** Every run is logged. A human verdict was recorded for each video and compared with the AI QC
(`results/qc_eval_report.md`). Two findings changed the plan:
- The AI QC agreed with the human 64% of the time. All four of its false approvals were about sharpness and how
  large she is in the frame, which the checklist did not test. The next version adds "subject size" and "face
  sharpness" checks. The evaluation criteria have to come from what the customer actually rejects.
- I went over budget because I rendered several finals at 1080p Pro before the price per token was confirmed.
  The fix is a tiered flow: explore and self-repair at 480p Flash (about USD 1 a try), render 1080p Pro once.

**4. Productize.** Everything brand-specific sits in `brands/<brand>.json`: products, styling per look, one action
per look, scene, vehicles, wind and fidelity notes. Love Bonito (city-professional style, CBD scene) was
onboarded by writing that one file; the code did not change.

## What I learned from earlier versions

- **A visible face in an input image is refused** by the privacy filter (`InputImageSensitiveContentDetected`).
  The crossing template uploads no person image at all: the street plate and the garments (with the original
  model's head cropped off) are the references, and one continuous take keeps the same person.
- **An earlier "ceiling-fan" transition failed** because the blade was narrower than the person, so half of her
  showed the old outfit and half the new one. I studied the official Dreamina fan-blade skill prompt and kept its
  structure (fixed camera, timeline to 0.1 s, a swap rule, a long negative list), but switched to an occluder that
  is naturally bigger than a person: a bus or a truck.
- **The empty street sets the scale.** A wide plate made her tiny and blurry; a closer crop of the same plate
  made her large enough to read the fabric.
- **Small details need explicit rules:** a list of actions made her look stiff (one action per look works better),
  a white dress pulled in white sneakers until shoes were set per look, and "check her reflection in a shop
  window" moved the whole scene to a shop window.
- **Input text is moderated too** (`InputTextSensitiveContentDetected`); neutral catalogue wording plus a plainer
  fallback prompt fixed it.

## Run it

```
pip install -r requirements.txt
cp .env.example .env              # add your BytePlus ModelArk key
# put the brand's product photos in brand/<name>/ (file names as in brands/<name>.json)
python src/crossing.py --brand lovebonito --plate          # 2 street plate options (Seedream)
python src/crossing.py --brand lovebonito --use-plate 2
python src/crossing.py --brand lovebonito --auto           # 480p Flash, QC, self-repair up to 3 rounds
python src/crossing.py --brand lovebonito --video --res 1080p --pro   # final render
python src/qc_eval.py                                     # after filling outputs/human_review.csv
```

## Files

- `src/crossing.py` the template: prompt builder, reference images, Seedance call, 16-frame QC, self-repair loop
- `src/qc_eval.py` QC vs human agreement, pass rate by setting, cost per approved video
- `brands/*.json` one config per brand
- `results/` run logs, human review sheet and the evaluation report from this pilot
- `docs/` the project page and the two videos

Built with the help of AI coding tools; the design decisions, reviews and verdicts are mine.
