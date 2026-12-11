# One Image: The Fridge at 3 A.M. — Midnight Barber

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/zetsuryu/fridge-1422-e1/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/zetsuryu/fridge-1422-e1/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

At 3 a.m. the fridge turns into a barbershop: a wide-eyed broccoli sits in
the chair under a striped cape while a moustached carrot barber, standing on
a block of cheese, snips its floret "hair" with oversized scissors. Fresh
clippings fall to the shelf, one side of the head is already cut flat, and
the wall clock confirms nobody should be awake for this.

The image is drawn entirely by code — a hand-rolled raster canvas with 2x
supersampling, encoded to PNG with nothing but the Python standard library
(`zlib` + `struct`). No image assets, no network, fully deterministic.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024, under 1 MiB). Set `ENTRY_OUTPUT` to
override the output path for local previews.

---

Built for [make.fun](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d).
