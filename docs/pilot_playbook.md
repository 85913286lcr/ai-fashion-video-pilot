# How I ran the pilot

A short view of the thinking behind the project: what I checked at each stage, what I measured, and what I would
send back to the product team. This is a self-initiated concept, so the "customer" roles below are assumptions I
made from public information. With a real brand, each of them would be a conversation.

## Four lenses

| Lens | Question | What I did | Where it shows |
|---|---|---|---|
| Business | Is it worth doing? | Fashion sellers list many SKUs and each one needs fresh short videos. I set the target as cost and turnaround per **approved** video, not per generated video. | `results/qc_eval_report.md` |
| Product | What should it be? | One clear use case: an outfit-change video per collection. One template (Singapore crossing), with the brand, products and styling as variables. | `brands/*.json` |
| Technology | Is it stable and affordable? | Seedance multi-reference generation, Seedream street plates, a vision LLM checking 16 frames, a self-repair loop, every run logged with tokens and render time. | `src/` |
| Delivery | Is it really usable? | Human review of every video, QC measured against the human, a second brand onboarded with one config file. | `results/human_review.csv` |

## Four stages and their gates

| Stage | Gate to pass | Status |
|---|---|---|
| 1. See clearly: who owns it, what "good" means | Owner and acceptance criteria agreed | Assumed. Criteria written down: outfit fidelity, no visible swap, one consistent person, sharp on a phone, no logos or text |
| 2. Choose well: the first use case and its inputs | Target is measurable; inputs are usable | Passed. Product photos usable once the original model's head is cropped (privacy filter); street plates generated per brand |
| 3. Build: the main chain runs end to end | Runs end to end; any step can be repeated or rolled back | Passed. Config in, video + QC + log out; every run has its seed, prompt and settings |
| 4. Run and grow: prove value, then repeat | Metrics met; replicated to a second case | Partly. 3 approved videos across 2 brands; QC not yet reliable enough to drop human review |

The rule I followed: a stage's output is the next stage's input. The two times I skipped ahead (rendering at
1080p before the price was confirmed, and trusting the AI QC before checking it against a human) both cost me later.

## Three layers of metrics

| Layer | Metric | Pilot result |
|---|---|---|
| Business | Cost per approved video | about USD 20 in the pilot; about USD 9 with the tiered flow when the final passes first time |
| Product | Human pass rate | 0 of 9 below 1080p (too soft on a phone); 3 of 6 at 1080p Pro |
| Technology | AI QC agreement with human; render time | 64% (9 of 14); about 1 min at 480p Flash, about 5 min at 1080p Pro |

**Baseline.** The comparison that matters to a brand is its current cost and turnaround per video (studio or
creator shoots). I did not invent that number; it is the first thing I would collect from a real customer.

**Golden set.** The 15 videos with human verdicts are now a fixed test set: any change to the QC prompt is run
against them before it is trusted.

**Human in the loop.** Kept at the final step on purpose. All four of the QC's false approvals were about sharpness
and subject size, which the checklist did not test, so a person still signs off before anything goes to ads.

## Feedback I would send to the product team

| What I hit | Impact on a seller | Suggestion |
|---|---|---|
| Input images with a realistic face are refused | A brand cannot use photos of its own contracted model | A path for licensed or consented people |
| 1080p price not listed next to 480p / 720p | Hard to budget before running | List every resolution and an example cost per clip |
| Normal fashion wording flagged by text moderation | A prompt fails for no clear reason | A clearer error, or e-commerce wording tuned for the filter |
| Flash tops out at 720p | The cheaper model cannot produce ad-ready sharpness | A Flash tier at 1080p, or a built-in upscale step |
| A generic QC misses what the buyer rejects | Bad videos pass automated checks | Configurable evaluation criteria per customer |

## What I would do next with a real brand

1. Agree the owner, the acceptance criteria and the baseline (current cost and turnaround per video).
2. Add "subject size" and "face sharpness" to the QC and re-test it on the golden set.
3. Run 20 SKUs through the tiered flow and report cost per approved video against the baseline.
