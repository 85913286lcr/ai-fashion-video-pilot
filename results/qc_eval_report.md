# QC evaluation and pilot metrics

Videos generated: 15
Videos with a human verdict: 15

## Can we trust the automatic QC?
- Agreement with the human reviewer: 64% (14 videos)
- False approvals (QC passed a video the human rejected - the risky case): 4
  - crossing_1617_2: human says 'natural movement but face far too blurry'
  - crossing_1624_1: human says 'person larger but still blurry'
  - crossing_1628_1: human says '720p still not sharp enough'
  - crossing_1636_1: human says 'person not centred; still not sharp'
- False rejections (QC rejected a video the human accepted - wasted reruns): 1
  - crossing_1701_1: QC said 'The GARMENT3 to GARMENT4 outfit change occurs in plain view without a vehicle obscuring the model, breaking the transition effect of the ad.'

## Human pass rate by setting
- dreamina-seedance-2-5-260628 1080p: 50% of 6
- dreamina-seedance-2-5-260628 720p: 0% of 1
- dreamina-seedance-2-5-flash-261115 480p: 0% of 7
- dreamina-seedance-2-5-flash-261115 720p: 0% of 1

## Auto-repair loop: pass rate by round
- round 1: 0% of 1

## Cost
- Known cost of reviewed videos: USD 59.76 (list prices: Flash 7.00, Pro 10.70 USD per 1M tokens, before tax)
- Approved videos: 3 -> USD 19.92 per approved video

## Tokens and render time by setting
- dreamina-seedance-2-5-260628 1080p: 6 videos, 731,025 tokens, 298s render on average
- dreamina-seedance-2-5-260628 720p: 1 videos, 324,900 tokens, 320s render on average
- dreamina-seedance-2-5-flash-261115 480p: 7 videos, 144,512 tokens, 62s render on average
- dreamina-seedance-2-5-flash-261115 720p: 1 videos, 324,900 tokens, 71s render on average
