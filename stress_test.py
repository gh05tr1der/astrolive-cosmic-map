#!/usr/bin/env python3
"""
stress_test.py — bulk accuracy test of the Cosmic Map calculation engine.

    pip install pyswisseph && python stress_test.py index.html [n]

Extracts the engine JavaScript from the prototype, runs it in Node against N
randomly generated birth moments (default 300, 1940-2040, random Indian
coordinates), and compares every sidereal longitude, sign, house and the
ascendant against the Swiss Ephemeris.

This measures ASTRONOMICAL accuracy in bulk. It does not test the rule engine,
the events, or the UI — verify.py does that on three charts in the browser.
"""
import sys, os, json, random, subprocess, tempfile, re
import swisseph as swe

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 300
swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
FLG = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
PL = {"Su":swe.SUN,"Mo":swe.MOON,"Ma":swe.MARS,"Me":swe.MERCURY,
      "Ju":swe.JUPITER,"Ve":swe.VENUS,"Sa":swe.SATURN,"Ra":swe.MEAN_NODE}

src = open(HTML, encoding="utf-8").read()
js = re.search(r"<script>([\s\S]*?)</script>", src).group(1)
# keep only the calculation engine: everything up to the interpretation layer
js = js.split("/* =====================================================================\n   Interpretation layer.")[0]

random.seed(20260819)
cases = [dict(y=random.randint(1940, 2040), mo=random.randint(1, 12), d=random.randint(1, 28),
              hh=random.randint(0, 23), mi=random.randint(0, 59), tz=5.5,
              lat=round(random.uniform(8, 34), 4), lon=round(random.uniform(68, 95), 4))
         for _ in range(N)]

harness = js + """
const cases = JSON.parse(INPUT);
console.log(JSON.stringify(cases.map(c => {
  const ch = buildChart(c.y, c.mo, c.d, c.hh, c.mi, c.tz, c.lat, c.lon);
  return {asc: ch.ascLon, p: Object.fromEntries(ch.planets.map(p => [p.k, p.lon]))};
})));
"""
with tempfile.TemporaryDirectory() as td:
    f = os.path.join(td, "h.js")
    open(f, "w", encoding="utf-8").write("const INPUT=" + json.dumps(json.dumps(cases)) + ";\n" + harness)
    out = subprocess.run(["node", f], capture_output=True, text=True)
    if out.returncode:
        print(out.stderr); sys.exit(1)
    got = json.loads(out.stdout)

err = {k: [] for k in list(PL) + ["Ke", "asc"]}
sign_bad = house_bad = total = 0
for c, g in zip(cases, got):
    jd = swe.julday(c["y"], c["mo"], c["d"], c["hh"] + c["mi"]/60 - c["tz"])
    _, ascmc = swe.houses_ex(jd, c["lat"], c["lon"], b"W", swe.FLG_SIDEREAL)
    err["asc"].append(abs(((ascmc[0] - g["asc"] + 180) % 360) - 180) * 3600)
    ascs = int(ascmc[0] // 30); mine_ascs = int(g["asc"] // 30)
    for k, ip in PL.items():
        ref = swe.calc_ut(jd, ip, FLG)[0][0]
        err[k].append(abs(((ref - g["p"][k] + 180) % 360) - 180) * 3600)
        total += 1
        if int(ref // 30) != int(g["p"][k] // 30): sign_bad += 1
        if ((int(ref // 30) - ascs) % 12) != ((int(g["p"][k] // 30) - mine_ascs) % 12): house_bad += 1
    ke = (swe.calc_ut(jd, swe.MEAN_NODE, FLG)[0][0] + 180) % 360
    err["Ke"].append(abs(((ke - g["p"]["Ke"] + 180) % 360) - 180) * 3600)

print(f"\n{N} charts · 1940-2040 · random Indian coordinates\n")
print(f"{'body':8}{'max (arcsec)':>14}{'mean':>10}{'p99':>10}")
print("-" * 42)
for k, v in err.items():
    v = sorted(v)
    print(f"{k:8}{max(v):14.2f}{sum(v)/len(v):10.2f}{v[int(0.99*len(v))]:10.2f}")
print("-" * 42)
print(f"sign placements disagreeing with Swiss Ephemeris:  {sign_bad} / {total}")
print(f"house placements disagreeing with Swiss Ephemeris: {house_bad} / {total}")
sys.exit(1 if (sign_bad or house_bad) else 0)
