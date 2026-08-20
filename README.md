# AstroLive Cosmic Map

### Don't just read your Kundli. Understand it.

**▶ Live prototype: https://YOUR-USERNAME.github.io/astrolive-cosmic-map/**

---

> **The information isn't missing. The reasoning is.**

Every major Indian astrology platform gives away more chart data than a user can absorb. What none of them gives away is the *inference* — how a chart becomes a conclusion. AstroLive's own Kundli page promises to calculate "planetary positions, houses, doshas, yogas, and more … within seconds," and tells the user their "Kundli holds the answers." It does. The user just can't read them.

**Cosmic Map is a comprehension layer over the Kundli, not another Kundli.**

---

## Try it in 60 seconds

1. Open the live link above.
2. Tap **Riya**, **Arjun** or **Nisha** for a pre-checked sample chart — or type your own date, time and Indian city. **The chart really recomputes.** There is no fixed demo chart.
3. Tap **Show why** in the bottom bar, pick **Career**, and press **Next step** five times.

That third step is the whole product. The interpretation does not appear until the derivation is complete.

---

## The hero feature: Show Me Why

The user picks a life area and the chart builds the answer one rule at a time, highlighting the relevant house, planet or aspect at each step. Worked example on the sample chart (Cancer ascendant, 10°13′):

| Step | Rule applied | Result on this chart |
|---|---|---|
| 1 of 5 | A life area is read from a house | Career → the 10th house (*Karma bhava*) |
| 2 of 5 | The house takes the sign that falls there | The 10th is **Aries** — and it is empty |
| 3 of 5 | A house is read through its lord, wherever that lord has gone | Aries is ruled by **Mars**; Mars sits at 18°57′ Gemini in the **12th house** |
| 4 of 5 | Grahas also cast aspects (drishti) | **Jupiter**, from the 6th, casts its 5th aspect onto the 10th |
| 5 of 5 | **And only now — the traditional reading** | Composed strictly from the four rules above |

Every step carries a plain-English headline, a "why this step matters" note, and a toggle that reveals the astrological terminology underneath.

![Show Me Why](report/screenshot-show-me-why.png)

---

## What's in this repository

| Path | What it is |
|---|---|
| `index.html` | The complete working prototype. One self-contained file, ~143 KB, no dependencies, no server, no build step. |
| `report/` | The final project report (Word), plus screenshots. |
| `validation/verify.py` | Drives the running prototype in a headless browser and re-derives every displayed value from the Swiss Ephemeris. |
| `validation/stress_test.py` | Runs the calculation engine across 300 random charts against the Swiss Ephemeris. |
| `validation/VALIDATION.txt` | Combined output of both scripts. |

---

## This prototype does real astronomy

Chart calculation runs entirely in the browser: **VSOP87D** (truncated) for the planets, **ELP‑2000/82** for the Moon, with light-time, annual aberration and ΔT corrections, converted to the sidereal zodiac with the **Lahiri (Chitrapaksha)** ayanamsa and **whole-sign** houses. Transit events — ingresses, exact conjunctions with natal points, Vimshottari period changes — are found by bisection on the ephemeris at run time, not read from a table.

### Validated — and reproducible

Two artifacts, deliberately kept separate. **They are not one number.**

**`stress_test.py`** — bulk astronomical accuracy, 300 random charts, 1940–2040, random Indian coordinates:

```
worst-case longitude error   10.3″ (Moon), 8.1″ (ascendant), typically under 1″
sign placements disagreeing with Swiss Ephemeris     0 / 2400
house placements disagreeing with Swiss Ephemeris    0 / 2400
```

**`verify.py`** — what the running product actually displays, checked in-browser and non-circular (all targets come from the Swiss Ephemeris, never from the prototype's own output):

```
[A] astronomical        111 checks · 0 mismatches
[B] rule engine         153 checks · 0 mismatches
[C] displayed events     99 checks · 0 mismatches
    TOTAL               363 checks · 0 mismatches
```

On all three test charts, an independent day-resolution enumeration found **exactly** the event set the prototype displayed — 0 missed, 0 spurious.

### Run the validation yourself

```bash
cd validation
pip install -r requirements.txt
python -m playwright install chromium

python stress_test.py ../index.html 300
python verify.py ../index.html
```

Both scripts exit non-zero on any mismatch.

---

## What is *not* validated

This matters as much as what is.

- **Interpretation text** is composed by rule from classical significations. No astrologer has authored or reviewed it, and no test can validate prose.
- **Comprehension.** The claim that visible reasoning helps users understand their chart is a hypothesis. A directional user study is designed in §12 of the report; it has not been run, and no user-study results appear anywhere in this repository.
- **Commercial impact.** That comprehension increases consultation intent is the load-bearing business hypothesis. §10.4 of the report states plainly what happens to the case if it turns out to be false.

Technical correctness says nothing about user behaviour. We keep the two apart on purpose.

---

## Known limitations (also stated inside the product)

- Dasha boundary dates carry roughly **±1–2 days** of uncertainty, because a Vimshottari boundary derives from the Moon's exact longitude and this engine's Moon carries ~10″ of error.
- Places come from a **fixed table of 68 Indian cities** at UTC+5:30 — no geocoder, so historical DST and timezone-boundary handling is not exercised.
- Divisional charts, Ashtakvarga and planetary strength are **not implemented**.
- The two-person Cosmic Map is **roadmap, not built** — and is labelled as such inside the product.

The product ships a **Methodology** sheet (top right of every screen) declaring the tradition it uses *and* the points where other Jyotisha schools disagree with it. Every reading is phrased "in this tradition." No causal, medical, legal or financial claims are made anywhere.

---

## Tested

60 of 60 automated interaction assertions passing across desktop, mobile and reduced-motion configurations: map rendering, planet and house panels, all four derivation chains to completion, the timeline scrubber, life-area filters, event navigation, the traditional chart, signature generation, the consultation handoff, keyboard rotation, chart reset and invalid input. Zero JavaScript console errors.

---

## Not affiliated with AstroLive

Built as a competition submission. Astrologer names, rates and payment flows in the prototype are placeholders for demonstration.
