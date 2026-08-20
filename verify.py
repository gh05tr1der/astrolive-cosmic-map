#!/usr/bin/env python3
"""
verify.py — independent audit of the AstroLive Cosmic Map prototype.

    pip install pyswisseph playwright && python -m playwright install chromium
    python verify.py index.html

WHAT THIS PROVES AND WHAT IT DOES NOT
-------------------------------------
It drives the prototype in a headless browser, reads what it DISPLAYS, and
re-derives every value from the Swiss Ephemeris using ONLY the birth details
typed into the form below. The prototype's own output is never used as the
source of truth for anything it is being tested against.

  A. ASTRONOMICAL      longitude, sign, house, retrograde, ascendant, ayanamsa
  B. RULE ENGINE       house signs, house lords, occupants, drishti, dasha state
  C. DISPLAYED EVENTS  every transit / ingress date the prototype shows

NOT validated here: the interpretation text (composed prose, not a calculable
quantity), the comprehension claim (see the user study), or the business
hypothesis (see the KPI framework).

Category C verifies that every event the prototype DISPLAYS is correct. It also
runs an independent day-resolution enumeration and reports whether the displayed
set matched — evidence that the scan is not missing events on these charts, not
a proof that it never can.
"""
import sys, os, datetime
import swisseph as swe
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
FLG = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
SIGN = ["Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio",
        "Sagittarius","Capricorn","Aquarius","Pisces"]
# independent tables, typed from the classical rules — NOT read from the prototype
SIGN_LORD = ["Mars","Venus","Mercury","Moon","Sun","Mercury",
             "Venus","Mars","Jupiter","Saturn","Saturn","Jupiter"]
DRISHTI = {"Su":[7],"Mo":[7],"Ma":[4,7,8],"Me":[7],"Ju":[5,7,9],"Ve":[7],"Sa":[3,7,10],"Ra":[],"Ke":[]}
NAK_LORD = ["Ketu","Venus","Sun","Moon","Mars","Rahu","Jupiter","Saturn","Mercury"]
DASHA_YRS = {"Ketu":7,"Venus":20,"Sun":6,"Moon":10,"Mars":7,
             "Rahu":18,"Jupiter":16,"Saturn":19,"Mercury":17}
SWEB = {"Su":swe.SUN,"Mo":swe.MOON,"Ma":swe.MARS,"Me":swe.MERCURY,
        "Ju":swe.JUPITER,"Ve":swe.VENUS,"Sa":swe.SATURN,"Ra":swe.MEAN_NODE}
KEYS = ["Su","Mo","Ma","Me","Ju","Ve","Sa","Ra","Ke"]
NAMES = {"Su":"Sun","Mo":"Moon","Ma":"Mars","Me":"Mercury","Ju":"Jupiter",
         "Ve":"Venus","Sa":"Saturn","Ra":"Rahu","Ke":"Ketu"}
KEY_OF = {v: k for k, v in NAMES.items()}
AREA_HOUSE = {"career":10, "money":2, "partner":7, "home":4}

# (name, DD/MM/YYYY, HH:MM, city as typed, lat, lon) — coordinates typed independently
CASES = [
    ("Riya",  "14/08/1996", "04:32", "Delhi",   28.6139, 77.2090),
    ("Arjun", "02/03/1988", "21:15", "Chennai", 13.0827, 80.2707),
    ("Nisha", "27/11/2003", "12:05", "Kolkata", 22.5726, 88.3639),
]

rows = []
tally = {"A":[0,0], "B":[0,0], "C":[0,0]}

def check(cat, item, shown, calc, tol=0, method=""):
    if isinstance(shown, float) and isinstance(calc, float):
        ok = abs(shown - calc) <= tol
    else:
        ok = shown == calc
    tally[cat][0] += 1
    if not ok:
        tally[cat][1] += 1
    rows.append((cat, item, shown, calc, "MATCH" if ok else "*** MISMATCH ***", method))

def head(txt):
    rows.append((None, txt, "", "", "", ""))

# ---------- independent Swiss Ephemeris derivations ----------
def sid(k, jd):
    if k == "Ke":
        return (swe.calc_ut(jd, swe.MEAN_NODE, FLG)[0][0] + 180) % 360
    return swe.calc_ut(jd, SWEB[k], FLG)[0][0]

def speed(k, jd):
    if k == "Ke":
        return -abs(swe.calc_ut(jd, swe.MEAN_NODE, FLG)[0][3])
    return swe.calc_ut(jd, SWEB[k], FLG)[0][3]

def ref_chart(y, mo, d, hh, mi, lat, lon):
    jd = swe.julday(y, mo, d, hh + mi/60 - 5.5)
    _, ascmc = swe.houses_ex(jd, lat, lon, b"W", swe.FLG_SIDEREAL)
    asc = ascmc[0]; ascSign = int(asc // 30)
    pl = {}
    for k in KEYS:
        L = sid(k, jd)
        pl[k] = {"lon": L, "sign": int(L // 30),
                 "house": ((int(L // 30) - ascSign) % 12) + 1,
                 "retro": speed(k, jd) < 0}
    return {"jd": jd, "ay": swe.get_ayanamsa_ut(jd), "asc": asc, "ascSign": ascSign, "pl": pl}

def ref_vimshottari(ref, at_jd):
    L = ref["pl"]["Mo"]["lon"]; span = 360/27
    lord = NAK_LORD[int(L // span) % 9]
    frac = (L % span) / span
    cur = ref["jd"] - frac * DASHA_YRS[lord] * 365.2425
    order = NAK_LORD[:]; i = order.index(lord)
    for kk in range(9):
        Lm = order[(i + kk) % 9]
        c2 = cur
        for j in range(9):
            A = order[(order.index(Lm) + j) % 9]
            e2 = c2 + DASHA_YRS[Lm] * DASHA_YRS[A] / 120 * 365.2425
            if c2 <= at_jd < e2:
                return {"maha": Lm, "antar": A, "end": e2}
            c2 = e2
        cur += DASHA_YRS[Lm] * 365.2425
    return None

def bisect(k, target, a, b):
    f = lambda j: (((sid(k, j) - target + 540) % 360) - 180)
    if f(a) * f(b) > 0:
        return None
    for _ in range(60):
        m = (a + b) / 2
        if f(a) * f(m) <= 0: b = m
        else: a = m
    return (a + b) / 2

def enumerate_events(ref, jd_from, jd_to, slow=("Ju","Sa","Ra","Ke")):
    """Independent day-resolution enumeration of ingresses and natal conjunctions."""
    found = []
    for k in slow:
        prev = sid(k, jd_from); j = jd_from + 1
        while j <= jd_to:
            cur = sid(k, j)
            step = ((cur - prev + 540) % 360) - 180
            if abs(step) < 5:
                if int(prev // 30) != int(cur // 30):
                    boundary = ((int(cur // 30) * 30) if step > 0 else (int(prev // 30) * 30)) % 360
                    t = bisect(k, boundary, j - 1, j)
                    if t: found.append(("ingress", k, None, t))
                for nk in KEYS:
                    tgt = ref["pl"][nk]["lon"]
                    d0 = ((prev - tgt + 540) % 360) - 180
                    d1 = ((cur - tgt + 540) % 360) - 180
                    # sign change AND near zero: without the second test the wrap at
                    # +-180 registers oppositions as conjunctions
                    if d0 * d1 < 0 and abs(d1) < 5:
                        t = bisect(k, tgt, j - 1, j)
                        if t: found.append(("conj", k, nk, t))
            prev = cur; j += 1
    return sorted(found, key=lambda e: e[3])

# ---------- drive the prototype ----------
def load(pg, name, date, time, city):
    if pg.is_visible("#backBtn"):
        pg.click("#backBtn"); pg.wait_for_timeout(300)
    pg.fill("#f-name", name); pg.fill("#f-date", date)
    pg.fill("#f-time", time); pg.fill("#f-place", city)
    pg.click("text=Compute this chart"); pg.wait_for_timeout(3800)
    return pg.evaluate("""()=>{
      const areas={};
      for(const a of AREAS){
        const D=derive(chart,a.key);
        areas[a.key]={H:D.H, sign:D.sign, lord:D.lord.n, lordHouse:D.lord.house,
          occ:D.occ.map(p=>p.k).sort(), asps:D.asps.map(x=>x.p.k+':'+x.a).sort()};
      }
      return {jd:chart.jd, ay:chart.ay, ascLon:chart.ascLon,
        planets:chart.planets.map(p=>({k:p.k,lon:p.lon,sign:p.sign,house:p.house,retro:p.retro})),
        houseSigns:[...Array(12)].map((_,i)=>houseSignOf(chart,i+1)),
        houseLords:[...Array(12)].map((_,i)=>lordOfHouse(chart,i+1)),
        antar:dashaAt(maha,jdNow()), areas, trBase, TR_N,
        events:allEvents.map(e=>({jd:e.jd,kind:e.kind,k:e.k,with:e.with,title:e.title}))};
    }""")

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page()
    js_errors = []
    pg.on("pageerror", lambda e: js_errors.append(str(e)))
    pg.goto("file://" + os.path.abspath(HTML)); pg.wait_for_timeout(1200)
    now = datetime.datetime.now(datetime.timezone.utc)
    now_jd = swe.julday(now.year, now.month, now.day, now.hour + now.minute/60)

    for (name, date, time, city, lat, lon) in CASES:
        got = load(pg, name, date, time, city)
        d, mo, y = [int(x) for x in date.split("/")]
        hh, mi = [int(x) for x in time.split(":")]
        ref = ref_chart(y, mo, d, hh, mi, lat, lon)
        head(f"=== {name} · {date} {time} IST · {city} ({lat}N {lon}E) ===")

        head("  [A] ASTRONOMICAL")
        check("A", "Julian day (UT)", round(got["jd"],6), round(ref["jd"],6), 1e-5,
              "Meeus ch.7 vs swe_julday")
        check("A", "Lahiri ayanamsa", round(got["ay"],5), round(ref["ay"],5), 1e-4,
              "fitted polynomial vs swe_get_ayanamsa_ut")
        check("A", "Ascendant (sidereal)", round(got["ascLon"],4), round(ref["asc"],4), 0.005,
              "LST/obliquity vs swe_houses_ex")
        for p in got["planets"]:
            r = ref["pl"][p["k"]]
            check("A", f"  {NAMES[p['k']]} longitude", round(p["lon"],4), round(r["lon"],4), 0.005,
                  "VSOP87D/ELP-2000 vs Swiss Ephemeris")
            check("A", f"  {NAMES[p['k']]} sign", SIGN[p["sign"]], SIGN[r["sign"]])
            check("A", f"  {NAMES[p['k']]} house", p["house"], r["house"])
            if p["k"] not in ("Su","Mo"):
                check("A", f"  {NAMES[p['k']]} retrograde", p["retro"], r["retro"])

        head("  [B] RULE ENGINE")
        for h in range(1, 13):
            rs = (ref["ascSign"] + h - 1) % 12
            check("B", f"  house {h} sign", SIGN[got["houseSigns"][h-1]], SIGN[rs],
                  method="whole sign from independently computed ascendant")
            check("B", f"  house {h} lord", got["houseLords"][h-1], SIGN_LORD[rs],
                  method="classical sign rulership")
        va = ref_vimshottari(ref, now_jd)
        if got["antar"] and va:
            check("B", "  dasha (mahadasha)", got["antar"]["maha"]["lord"], va["maha"],
                  method="Vimshottari from independently computed Moon longitude")
            check("B", "  dasha (antardasha)", got["antar"]["antar"]["lord"], va["antar"])
            # Tolerance 2 days, not hours: a dasha boundary is derived from the Moon's
            # longitude, and this engine's Moon carries up to ~10 arcsec of error.
            # 10" of Moon = ~1.5 days on a 20-year mahadasha. Documented in Methodology.
            check("B", "  antardasha end (JD, ±2d)", round(got["antar"]["antar"]["end"],2),
                  round(va["end"],2), 2.0,
                  "Vimshottari; ±2d tolerance from Moon-model precision")
        for akey, H in AREA_HOUSE.items():
            A = got["areas"][akey]; rs = (ref["ascSign"] + H - 1) % 12
            check("B", f"  {akey}: bhava", A["H"], H, method="life-area to house mapping")
            check("B", f"  {akey}: sign", SIGN[A["sign"]], SIGN[rs])
            check("B", f"  {akey}: lord", A["lord"], SIGN_LORD[rs])
            check("B", f"  {akey}: lord's house", A["lordHouse"], ref["pl"][KEY_OF[SIGN_LORD[rs]]]["house"])
            check("B", f"  {akey}: occupants", A["occ"],
                  sorted([k for k in KEYS if ref["pl"][k]["house"] == H]),
                  method="independent occupancy scan")
            check("B", f"  {akey}: drishti on house", A["asps"],
                  sorted([f"{k}:{a}" for k in KEYS for a in DRISHTI[k]
                          if ((ref["pl"][k]["house"] - 1 + a - 1) % 12) + 1 == H]),
                  method="independent drishti table")

        head("  [C] DISPLAYED EVENTS")
        for e in got["events"]:
            if e["kind"] == "dasha":
                continue                     # covered by the [B] dasha checks
            if e["kind"] == "conj":
                tgt = ref["pl"][e["with"]]["lon"]      # target from Swiss Ephemeris, not the page
                t = (bisect(e["k"], tgt, e["jd"]-4, e["jd"]+4)
                     or bisect(e["k"], tgt, e["jd"]-25, e["jd"]+25))
            else:
                t = None                     # locate the boundary crossing independently
                for off in range(-4, 5):
                    a, b = e["jd"] + off, e["jd"] + off + 1
                    la, lb = sid(e["k"], a), sid(e["k"], b)
                    if int(la // 30) != int(lb // 30):
                        stepd = ((lb - la + 540) % 360) - 180
                        boundary = ((int(lb // 30) * 30) if stepd > 0 else (int(la // 30) * 30)) % 360
                        t = bisect(e["k"], boundary, a, b)
                        break
            check("C", f"  {e['title'][:46]}", round(e["jd"],3),
                  round(t,3) if t else float("nan"), 0.5,
                  "independent bisection on Swiss Ephemeris")

        shown = [(e["kind"], e["k"], e.get("with"), e["jd"])
                 for e in got["events"] if e["kind"] != "dasha"]
        enum = enumerate_events(ref, got["trBase"], got["trBase"] + got["TR_N"]*30.44)
        same = lambda a, b: a[0] == b[0] and a[1] == b[1] and a[2] == b[2] and abs(a[3]-b[3]) < 1
        missed = [e for e in enum if not any(same(e, s2) for s2 in shown)]
        extra = [e for e in shown if not any(same(e, s2) for s2 in enum)]
        head(f"  [C] completeness cross-check — displayed {len(shown)}, independent "
             f"day-resolution scan found {len(enum)}; missed {len(missed)}, spurious {len(extra)}")

    br.close()

# ---------- report ----------
w = max(len(r[1]) for r in rows) + 2
print(f"\n{'ITEM'.ljust(w)}{'DISPLAYED':>16}{'RECALCULATED':>16}  {'RESULT':<20}METHOD")
print("=" * (w + 90))
for cat, item, sh, ca, res, meth in rows:
    if cat is None:
        print(f"\n{item}"); continue
    print(f"{item.ljust(w)}{str(sh):>16}{str(ca):>16}  {res:<20}{meth}")
print("=" * (w + 90))
tot = sum(v[0] for v in tally.values()); bad = sum(v[1] for v in tally.values())
for c, label in (("A","astronomical"), ("B","rule engine"), ("C","displayed events")):
    print(f"  [{c}] {label:18} {tally[c][0]:4} checks · {tally[c][1]} mismatches")
print(f"  {'TOTAL':24} {tot:4} checks · {bad} mismatches")
print(f"  JS runtime errors: {js_errors or 'none'}")
print("\nNot covered by this script: interpretation text, comprehension, business impact.")
sys.exit(1 if (bad or js_errors) else 0)
