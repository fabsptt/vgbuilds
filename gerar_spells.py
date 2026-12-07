#!/usr/bin/env python3
"""Gera spells.json (habilidades por item + nomes) a partir dos dumps oficiais.
Uso: python3 tools/gerar_spells.py   (corre na raiz do repositório)"""
import json, re, urllib.request
B = "https://raw.githubusercontent.com/ao-data/ao-bin-dumps/master/"
get = lambda f: json.load(urllib.request.urlopen(B + f))
items = get("items.json")["items"]
by = {}
for k in ("weapon", "equipmentitem", "transformationweapon"):
    for x in items.get(k, []):
        by[x["@uniquename"]] = x
def lst(v): return [] if v is None else ([v] if isinstance(v, dict) else v)
def spells(name, depth=0):
    x = by.get(name); l = x.get("craftingspelllist") if x else None
    if not l or depth > 8: return None
    if "@reference" in l:  # herda a lista e aplica o que este item remove/acrescenta
        base_l = spells(l["@reference"], depth + 1) or []
        rem = {r["@uniquename"] for r in lst(l.get("removespell"))}
        out = [c for c in base_l if c["@uniquename"] not in rem]
        for c in lst(l.get("craftspell")):
            out = [o for o in out if o["@uniquename"] != c["@uniquename"]] + [c]
        return out
    return lst(l.get("craftspell"))
best = {}
for name in by:
    m = re.match(r"T(\d)_(.+)", name)
    if not m: continue
    t, base = int(m.group(1)), m.group(2)
    if base not in best or t > best[base][0]: best[base] = (t, name)
out, used = {}, set()
for base, (_, name) in best.items():
    cs = spells(name)
    if not cs: continue
    act, pas = {}, []
    for s in cs:
        u = s["@uniquename"]
        if u.startswith("PASSIVE"): pas.append(u)
        else: act.setdefault(int(s.get("@slots", 0)), []).append(u)
    groups = [act[k] for k in sorted(act)] + ([pas] if pas else [])
    if groups:
        out[base] = groups
        used.update(i for g in groups for i in g)
loc = get("localization.json")["tmx"]["body"]["tu"]
allnames = {}
for t in loc:
    if t["@tuid"].startswith("@SPELLS_") and not t["@tuid"].endswith("_DESC") and "tuv" in t:
        tuv = t["tuv"] if isinstance(t["tuv"], list) else [t["tuv"]]
        allnames[t["@tuid"][8:]] = next((v["seg"] for v in tuv if v["@xml:lang"] == "EN-US"), None)
def nome(i):
    parts = i.split("_")
    while parts:  # tenta o nome completo e depois sem o sufixo (ex.: PASSIVE_X_BOW -> PASSIVE_X)
        if allnames.get("_".join(parts)): return allnames["_".join(parts)]
        parts.pop()
    return i.replace("_", " ").title()
names = {i: nome(i) for i in used}
json.dump({"names": names, "items": out}, open("spells.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "itens com habilidades;", len(names), "nomes")

# ---- items.json: só equipamento real (com categoria de mercado), sem cosméticos ----
txt = urllib.request.urlopen(B + "formatted/items.txt").read().decode("utf8")
shop = {}
for k in ("weapon", "equipmentitem", "transformationweapon", "mount", "consumableitem"):
    for x in lst(items.get(k)):
        if x.get("@shopcategory"): shop[x["@uniquename"]] = 1
def slot_of(b):
    b = re.sub(r"^UNIQUE_", "", b)
    for pat, sl in ((r"(MAIN|2H)_", "weapon"), (r"OFF_", "offhand"), (r"HEAD_", "head"), (r"ARMOR_", "armor"), (r"SHOES_", "shoes"),
                    (r"CAPEITEM_", "cape"), (r"BAG", "bag"), (r"MOUNT_", "mount"), (r"MEAL_", "food"), (r"POTION_", "potion")):
        if re.match(pat, b): return sl
agg = {}
for ln in txt.split("\n"):
    m = re.match(r"^\s*\d+:\s*(?:T(\d)_)?([A-Z0-9_]+?)(?:@(\d))?\s*:\s*(.+?)\s*$", ln)
    if not m: continue
    t, b, e, n = m.groups()
    if re.search(r"(^|_)TOOL(_|$)|_LEVEL|QUESTITEM|TRASH|VANITY|(^|_)SKIN(_|$)", b) or not slot_of(b): continue
    full = f"T{t}_{b}" if t else b
    if full not in shop and f"T{t}_{b}" not in shop: continue
    x = agg.setdefault(b, {"b": b, "n": re.sub(r"^(Beginner's|Novice's|Journeyman's|Adept's|Expert's|Master's|Grandmaster's|Elder's)\s+", "", n), "s": slot_of(b), "t": set(), "e": set()})
    if t: x["t"].add(int(t))
    if e: x["e"].add(int(e))
res = sorted(({**x, "t": sorted(x["t"]), "e": sorted(x["e"])} for x in agg.values()), key=lambda x: x["n"])
json.dump(res, open("items.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
print(len(res), "itens equipáveis em items.json")
