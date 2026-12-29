"""🎬 10.0 What the director's sets need and the painter's shelf hasn't: the front of a shop at night or by day with its name on the board, a bed of coffee beans.
Programs in the painter's own language (brush.py), and where they go in a scene. Also: what belongs together stands together (steam on the coffee, not on the saucer)."""
import re

SHOP = r"""part("shopfront", 1200, 1500, (g, t, o) => { const N = !!o.night, m = (o.c && o.c.main) || "#7a4a28", a = (o.c && o.c.awning) || mixc(m, "#1a0c06", .25), gold = (o.c && o.c.gold) || "#f2c46a", cream = "#f3e3c6", warm = "#ffd98a";
 const wall = mixc(m, N ? "#120c14" : "#f0dcc0", N ? .52 : .55); g.fillStyle = lin(g, 0, 0, 0, 1130, [0, mixc(wall, "#ffffff", .06)], [1, mixc(wall, "#000000", .22)]); g.fillRect(0, 0, 1200, 1130);
 g.fillStyle = hexa("#000000", .10); for (let y = 24; y < 380; y += 38) for (let x = (y / 38 | 0) % 2 ? -30 : 30; x < 1200; x += 120) g.fillRect(x, y, 116, 3);
 g.fillStyle = mixc(wall, "#ffffff", .18); g.fillRect(0, 0, 1200, 26); g.fillStyle = hexa("#000000", .25); g.fillRect(0, 26, 1200, 10);
 for (const [x, on] of [[130, 0], [525, 1], [920, 0]]) { g.fillStyle = mixc(wall, "#ffffff", .22); g.fillRect(x - 14, 76, 178, 240); g.fillStyle = N && on ? lin(g, 0, 90, 0, 300, [0, "#ffe6a8"], [1, "#e89a3c"]) : N ? "#1b1a28" : "#8fb0bd"; g.fillRect(x, 90, 150, 212); g.fillStyle = mixc(m, "#1a0c06", .5); g.fillRect(x + 71, 90, 8, 212); g.fillRect(x, 190, 150, 7); if (N && on) glow(g, x + 75, 196, 250, warm, .35); }
 g.fillStyle = mixc(m, "#0c0605", .62); g.beginPath(); g.roundRect(90, 372, 1020, 128, 16); g.fill(); g.strokeStyle = gold; g.lineWidth = 5; g.beginPath(); g.roundRect(102, 384, 996, 104, 10); g.stroke();
 const s = String(o.text || "").slice(0, 26); if (s) { g.font = "800 84px Cairo"; const z = Math.min(84, 84 * 880 / Math.max(1, g.measureText(s).width)); g.font = `800 ${z}px Cairo`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = gold; g.fillText(s, 600, 440); } else { g.fillStyle = gold; g.beginPath(); g.roundRect(552, 410, 80, 52, [6, 6, 26, 26]); g.fill(); g.strokeStyle = gold; g.lineWidth = 9; g.beginPath(); g.arc(636, 432, 15, -1.4, 1.4); g.stroke(); }
 const inside = (x, w) => { g.save(); g.beginPath(); g.roundRect(x, 640, w, 400, 8); g.clip(); g.fillStyle = N ? lin(g, 0, 640, 0, 1040, [0, "#ffe9b4"], [.5, "#f6b55a"], [1, "#a8602a"]) : lin(g, 0, 640, 0, 1040, [0, "#e9d6b6"], [1, "#a9835a"]); g.fillRect(x, 640, w, 400);
  g.fillStyle = hexa("#5a2e14", .55); g.fillRect(x, 770, w, 10); g.fillRect(x, 850, w, 10); for (let i = 0; i < w / 46; i++) { const q = x + 14 + i * 46; g.fillStyle = i % 3 ? hexa(cream, .9) : hexa("#7a3f1c", .9); g.beginPath(); g.roundRect(q, 734 + (i % 2) * 6, 26, 36 - (i % 2) * 6, [3, 3, 9, 9]); g.fill(); g.fillStyle = i % 2 ? hexa("#6b3517", .9) : hexa(cream, .85); g.beginPath(); g.roundRect(q, 812, 28, 38, 5); g.fill(); }
  for (const k of [.28, .72]) { const q = x + w * k, b = Math.sin(t * 1.1 + k * 9) * 2.5; g.strokeStyle = "#3a1c0c"; g.lineWidth = 4; g.beginPath(); g.moveTo(q, 640); g.lineTo(q + b, 690); g.stroke(); g.fillStyle = "#3a1c0c"; g.beginPath(); g.moveTo(q - 30 + b, 716); g.quadraticCurveTo(q + b, 672, q + 30 + b, 716); g.fill(); glow(g, q + b, 724, N ? 120 : 60, "#fff2c4", N ? .85 : .5); }
  g.fillStyle = "#3b1d0f"; const c = x + w * .5; g.beginPath(); g.roundRect(c - 90, 958, 180, 14, 6); g.fill(); g.fillRect(c - 6, 970, 12, 80); for (const e of [-1, 1]) { g.beginPath(); g.arc(c + e * 118, 896, 27, 0, TAU); g.fill(); g.beginPath(); g.roundRect(c + e * 118 - 40, 926, 80, 124, [34, 34, 6, 6]); g.fill(); g.fillStyle = cream; g.beginPath(); g.roundRect(c + e * 46 - 14, 936, 28, 22, [2, 2, 9, 9]); g.fill(); g.fillStyle = "#3b1d0f"; } g.restore();
  g.strokeStyle = mixc(m, "#1a0c06", .55); g.lineWidth = 16; g.beginPath(); g.roundRect(x, 640, w, 400, 8); g.stroke(); g.fillStyle = hexa("#ffffff", .13); g.beginPath(); g.moveTo(x + w * .08, 648); g.lineTo(x + w * .30, 648); g.lineTo(x + w * .12, 1032); g.lineTo(x + 8, 1032); g.lineTo(x + 8, 760); g.fill(); };
 g.fillStyle = mixc(m, "#0c0605", .42); g.fillRect(60, 600, 1080, 530); inside(100, 390); inside(710, 390);
 g.fillStyle = mixc(m, "#0c0605", .2); g.beginPath(); g.roundRect(520, 630, 160, 500, [10, 10, 0, 0]); g.fill(); g.fillStyle = N ? lin(g, 0, 650, 0, 1000, [0, "#ffe9b4"], [1, "#e59b45"]) : "#c9b48f"; g.beginPath(); g.roundRect(540, 650, 120, 330, 8); g.fill(); g.fillStyle = gold; g.beginPath(); g.arc(650, 1020, 9, 0, TAU); g.fill();
 const n = 12, w = 1100 / n; for (let i = 0; i < n; i++) { g.fillStyle = i % 2 ? cream : a; const sway = Math.sin(t * 1.3 + i * .5) * 3; g.beginPath(); g.moveTo(80 + i * (1040 / n), 508); g.lineTo(80 + (i + 1) * (1040 / n), 508); g.lineTo(50 + (i + 1) * w, 612 + sway); g.quadraticCurveTo(50 + (i + .5) * w, 656 + sway, 50 + i * w, 612 + sway); g.fill(); } g.fillStyle = lin(g, 0, 508, 0, 640, [0, hexa("#000000", N ? .42 : .12)], [1, hexa("#000000", 0)]); g.fillRect(50, 508, 1100, 130);
 for (const x of [60, 1140]) { g.fillStyle = "#1f1210"; g.fillRect(x - 5, 640, 10, 46); g.fillStyle = N ? "#fff0bf" : cream; g.beginPath(); g.roundRect(x - 17, 684, 34, 54, 8); g.fill(); if (N) glow(g, x, 712, 170, warm, .7 + .06 * Math.sin(t * 5 + x)); }
 for (const x of [78, 1046]) { g.fillStyle = "#6b3a1f"; g.beginPath(); g.moveTo(x, 1060); g.lineTo(x + 76, 1060); g.lineTo(x + 64, 1138); g.lineTo(x + 12, 1138); g.fill(); g.fillStyle = N ? "#2f5a35" : "#4c8a4a"; for (let i = 0; i < 9; i++) { g.beginPath(); g.ellipse(x + 38 + Math.cos(i * 2.4) * 30, 1020 + Math.sin(i * 2.4) * 34, 26, 15, i, 0, TAU); g.fill(); } }
 g.fillStyle = lin(g, 0, 1130, 0, 1500, [0, N ? "#4a3a38" : "#b9a78e"], [1, N ? "#17131a" : "#8d7c68"]); g.fillRect(0, 1130, 1200, 370); g.fillStyle = hexa("#000000", .22); for (let i = 1; i < 6; i++) g.fillRect(0, 1130 + i * i * 13, 1200, 3); g.fillStyle = hexa("#000000", .35); g.fillRect(0, 1130, 1200, 12);
 if (N) for (const [x, q] of [[295, 330], [600, 110], [905, 330]]) for (let i = 0; i < 16; i++) { const y = 1150 + i * 21, z = q * (.55 + .28 * Math.sin(i * 1.7 + t * 1.6 + x)); g.fillStyle = hexa(warm, .34 * (1 - i / 17)); g.beginPath(); g.ellipse(x + Math.sin(i * 2.3 + t) * 16, y, z / 2, 5.5, 0, 0, TAU); g.fill(); } });"""

BEANS = r"""part("beansbed", 1200, 2100, (g, t, o) => { const m = (o.c && o.c.main) || "#6b3a1c", c = still("beansbed" + m, 1200, 2100, g => { g.fillStyle = mixc(m, "#0c0503", .74); g.fillRect(0, 0, 1200, 2100); const r = rng(9), one = (x, y, z, a, k) => { g.save(); g.translate(x, y); g.rotate(a); g.fillStyle = hexa("#000000", .38); g.beginPath(); g.ellipse(7, 12, z, z * .68, 0, 0, TAU); g.fill(); g.fillStyle = rad(g, -z * .35, -z * .3, 0, z * 1.5, [0, mixc(m, "#ffcf92", .34 * k)], [.5, mixc(m, "#1a0a04", .12 + .25 * (1 - k))], [1, mixc(m, "#0c0402", .66)]); g.beginPath(); g.ellipse(0, 0, z, z * .68, 0, 0, TAU); g.fill(); g.strokeStyle = mixc(m, "#080201", .86); g.lineWidth = z * .11; g.lineCap = "round"; g.beginPath(); g.moveTo(-z * .88, 0); g.bezierCurveTo(-z * .3, z * .34, z * .3, -z * .34, z * .88, 0); g.stroke(); g.restore(); }; for (let L = 0; L < 3; L++) for (let i = 0; i < 150; i++) one(r() * 1260 - 30, r() * 2160 - 30, 74 + r() * 20, r() * TAU, .3 + L * .35); }); g.drawImage(c, 0, 0); });"""


def _num(line, k, e):
    m = re.search(rf"\b{k}\s*:\s*(-?\d*\.?\d+)", line)
    return float(m[1]) if m else e


def _is(line, *names):
    return re.match(rf"""\s*put\(\s*["'](?:{"|".join(names)})["']""", line)


SHOPS = r"\b(?:coffee ?shop|caf[eé]|shop ?front|shop|store|bakery|restaurant|boutique|kiosk|storefront)\b"


def staged(code, see, ratio="9:16", name="", night=False, cols=()) -> str:
    """the shot of a scene, its things where they belong"""
    low, l = see.lower(), code.split("\n")
    a, b = (int(x) for x in ratio.split(":"))
    shot = next((i for i, x in enumerate(l) if re.match(r"\s*shot\(", x)), -1)
    if shot < 0:
        return code
    near = re.search(r"\b(?:cup|mug|espresso|cappuccino)\b", low)
    shop = re.search(SHOPS, low) and not re.search(r"\binside\b|\binterior\b|\bcounter\b|\bbarista\b|close[- ]up", low)
    if shop:                                                             # its whole front, with the lights on; the inside of a plane's cabin is no window of a café
        keep = [x for x in l[shot + 1:] if not re.match(r"\s*put\(", x) or _is(x, "sun", "moon", "stars", "cloud")]
        w = 1.14 if b > a else 1.02 if a == b else .62
        tall = w * 1.25 * a / b
        gold = next((c for c in cols if c.lower() in ("#f2b233", "#dfa42f")), "#f2c46a")
        put = f'put("shopfront", {{x:.5, y:{1.02 - tall / 2:.3f}, w:{w}, text:{_js(name)}, night:{"true" if night else "false"}, c:{{gold:"{gold}"}}}});'
        l = l[:shot] + [SHOP, l[shot]] + keep + (['put("street", {x:.5, y:.72, w:1.1});'] if a > b else []) + [put] + ([f'put("glow", {{x:{.5 + d * w:.3f}, y:{1.02 - tall * .44:.3f}, w:{w * .62:.2f}, c:{{main:"#ffbe5c"}}, a:.55, blend:"screen"}});' for d in (-.25, .25)] if night else [])
    elif re.search(r"\bcoffee beans?\b", low) and not re.search(r"\btree|\bfield|\bbranch", low):
        l = [x for x in l if not _is(x, "coffee", "cup", "beans", "coffee_beans", "sun", "mountains", "cloud", "table", "rock")]
        l = l[:shot] + [BEANS] + l[shot:] + ['put("beansbed", {x:.5, y:.5, w:1.14, z:.6});']
    cup = next((x for x in l if _is(x, "coffee", "cup")), None)
    if cup and not near and not shop and _num(cup, "w", .6) > 1.4:
        cup = None
    if cup:
        cx, cy, cw = _num(cup, "x", .5), _num(cup, "y", .6), _num(cup, "w", .6)
        table = next((x for x in l if _is(x, "table")), None)
        if table:                                                        # the cup stands on the table, whole
            top = _num(table, "y", .86) - _num(table, "w", 1.2) * 640 / 1500 * a / b / 2
            cw = min(cw, .72 if b > a else .34)
            cy = top + .10 - cw * .84 * a / b / 2 + .06
            new = re.sub(r"\bw\s*:\s*\d*\.?\d+", f"w:{cw:g}", re.sub(r"\by\s*:\s*-?\d*\.?\d+", f"y:{cy:.3f}", cup))
            l[l.index(cup)] = cup = new
        if any(_is(x, "steam") for x in l) or "steam" in low:            # and the steam rises from the coffee
            l = [x for x in l if not _is(x, "steam")]
            sw = cw * .62
            l.insert(l.index(cup) + 1, f'put("steam", {{x:{cx:g}, y:{cy - cw * .84 * a / b * .17 - sw * 7 / 6 * a / b / 2 + .012:.3f}, w:{sw:.2f}}});')
    return "\n".join(l)


def _js(t) -> str:
    return '"' + re.sub(r"[^\w\s'’.&-]", "", str(t or ""))[:26].strip().replace("'", "’") + '"'
