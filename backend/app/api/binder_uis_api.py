"""Decision + Meal binder UIs — markdown-backed User Workflow surfaces.

Skills: skills/plought-decision (weighted-sum/TOPSIS/sensitivity) and
skills/weeknights-meal-binder (recipes, unordered week, grocery by
department, cook log). One decision / one recipe = one markdown file;
the binder is source of truth, sync never duplicate.

Storage (configurable, seeded with examples when empty):
  decisions: $MARKSMITH_DECISIONS_DIR or <vault>/decisions/*.md
  meals:     $MARKSMITH_MEALS_DIR or <vault>/meals/{recipes/*.md,week.md}

  GET  /api/decisions                 list
  POST /api/decisions                 create {title,criteria,alternatives,...}
  GET  /api/decisions/{slug}          read (+ scores)
  POST /api/decisions/{slug}/score    score (optional what-if criteria/alternatives)
  POST /api/decisions/{slug}/outcome  record {outcome,rationale,review_trigger}
  GET  /api/meals/recipes             list
  POST /api/meals/recipes             create
  GET  /api/meals/week                week list (unordered)
  PUT  /api/meals/week                set {slugs,status}
  GET  /api/meals/grocery             aggregated by department
  POST /api/meals/recipes/{slug}/cook log {rating,verdict,date}
"""
from __future__ import annotations

import errno
import json
import math
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import date
from pathlib import Path

from aiohttp import web

DEPARTMENTS = ["produce", "meat", "dairy", "pantry", "frozen", "other"]
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


# iCloud dataless guard: evicted Vault files raise EDEADLK; brctl download + retry.
def _materialise(path):
    if sys.platform != 'darwin':
        return
    for target in (path, path.parent):
        try:
            subprocess.run(['brctl','download',str(target)], capture_output=True, timeout=30)
        except Exception:
            pass

def _read(path):
    for attempt in range(6):
        try:
            return path.read_text()
        except OSError as e:
            if e.errno != errno.EDEADLK or attempt == 5:
                raise
            _materialise(path); time.sleep(0.5*(attempt+1))

def _write(path, text):
    for attempt in range(6):
        try:
            path.write_text(text); return
        except OSError as e:
            if e.errno != errno.EDEADLK or attempt == 5:
                raise
            _materialise(path); time.sleep(0.5*(attempt+1))

# ── storage roots ────────────────────────────────────────────────────
def _vault() -> Path:
    from app.core.settings import settings

    return Path(settings.vault_root).expanduser()


def decisions_dir() -> Path:
    env = os.environ.get("MARKSMITH_DECISIONS_DIR")
    return Path(env).expanduser() if env else _vault() / "decisions"


def meals_dir() -> Path:
    env = os.environ.get("MARKSMITH_MEALS_DIR")
    return Path(env).expanduser() if env else _vault() / "meals"


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "untitled"


def _safe_slug(slug: str) -> str:
    if not SLUG_RE.match(slug or ""):
        raise ValueError(f"invalid slug: {slug!r}")
    return slug


# ── decisions: parse / render / score ────────────────────────────────
def parse_decision(text: str, slug: str = "") -> dict:
    fm = text.split("---", 2)[1] if text.startswith("---") else ""
    scalars = {}
    for line in fm.splitlines():
        m = re.match(r"^(\w+):\s*(.+?)\s*(?:#.*)?$", line)
        if m and m.group(1) not in ("criteria", "alternatives"):
            v = m.group(2).strip().strip('"')
            scalars[m.group(1)] = None if v in ("null", "~", "") else v
    criteria = [
        {"name": n, "weight": float(w), "direction": d}
        for n, w, d in re.findall(
            r"\{name:\s*([\w-]+),\s*weight:\s*([\d.]+),\s*direction:\s*(lower|higher)\}", fm)
    ]
    alternatives = [
        {"name": name, "scores": {k: float(v) for k, v in
                                  re.findall(r"([\w-]+):\s*([\d.]+)", scores)}}
        for name, scores in re.findall(
            r'\{name:\s*"([^"]+)",\s*scores:\s*\{([^}]+)\}\}', fm)
    ]
    body = text.split("---", 2)[2].strip() if text.startswith("---") else text
    def section(name):
        m = re.search(rf"^## {name}\n(.*?)(?=^## |\Z)", body, re.M | re.S)
        return m.group(1).strip() if m else None
    return {"slug": slug, "title": scalars.get("title") or slug,
            "status": scalars.get("status") or "open",
            "decider": scalars.get("decider"), "deadline": scalars.get("deadline"),
            "method": scalars.get("method") or "weighted-sum",
            "outcome": scalars.get("outcome"), "decided_on": scalars.get("decided_on"),
            "review_trigger": scalars.get("review_trigger"),
            "criteria": criteria, "alternatives": alternatives, "body": body,
            "frame": section("Frame"), "tradeoffs": section("Tradeoffs"),
            "outcome_text": section("Outcome")}


def render_decision(d: dict) -> str:
    crit = "\n".join(
        f"  - {{name: {c['name']}, weight: {c['weight']}, direction: {c['direction']}}}"
        for c in d["criteria"])
    alts = "\n".join(
        '  - {name: "%s", scores: {%s}}' % (
            a["name"].replace('"', "'"),
            ", ".join(f"{k}: {v:g}" for k, v in a["scores"].items()))
        for a in d["alternatives"])
    def val(v): return "null" if v in (None, "") else str(v)
    return f"""---
title: "{d['title'].replace('"', "'")}"
status: {val(d.get('status') or 'open')}
decider: {val(d.get('decider') or 'Fred')}
deadline: {val(d.get('deadline'))}
method: {val(d.get('method') or 'weighted-sum')}
criteria:
{crit}
alternatives:
{alts}
outcome: {val(d.get('outcome'))}
decided_on: {val(d.get('decided_on'))}
review_trigger: {val(d.get('review_trigger'))}
---

# {d['title']}

## Frame
{d.get('frame') or 'Decision, deadline, constraints/vetoes (applied before scoring).'}

## Evidence
Per alternative/criterion: source links, quotes, numbers.

## Scores
Computed by the Decision surface (weighted-sum + TOPSIS + sensitivity).

## Tradeoffs
{d.get('tradeoffs') or 'Winner vs runner-up; sensitivity noted in the surface.'}

## Outcome
{d.get('outcome_text') or 'Not decided yet.'}
"""


def _weighted(criteria, alts):
    return {a["name"]: sum(
        c["weight"] * (a["scores"][c["name"]] if c["direction"] == "higher"
                       else 10 - a["scores"][c["name"]]) for c in criteria)
        for a in alts}


def score_decision(criteria: list, alternatives: list) -> dict:
    """Weighted-sum + TOPSIS + ±20% top-weight sensitivity (stdlib, ported
    from skills/plought-decision/templates/score.py)."""
    if not criteria or not alternatives:
        raise ValueError("need criteria and alternatives")
    total = sum(c["weight"] for c in criteria)
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"weights sum to {total}, must sum to 1")
    for c in criteria:
        if c["direction"] not in ("lower", "higher"):
            raise ValueError(f"bad direction for {c['name']}")
    for a in alternatives:
        for c in criteria:
            if c["name"] not in a["scores"]:
                raise ValueError(f"{a['name']} missing score {c['name']}")
            if not 0 <= a["scores"][c["name"]] <= 10:
                raise ValueError(f"{a['name']} score {c['name']} out of 0-10")
    ws = _weighted(criteria, alternatives)
    norm = {c["name"]: math.sqrt(sum(a["scores"][c["name"]] ** 2
                                      for a in alternatives)) or 1 for c in criteria}
    weighted = {a["name"]: {c["name"]: c["weight"] * a["scores"][c["name"]] / norm[c["name"]]
                             for c in criteria} for a in alternatives}
    ideal, anti = {}, {}
    for c in criteria:
        vals = [weighted[a["name"]][c["name"]] for a in alternatives]
        ideal[c["name"]] = max(vals) if c["direction"] == "higher" else min(vals)
        anti[c["name"]] = min(vals) if c["direction"] == "higher" else max(vals)
    topsis = {}
    for a in alternatives:
        d_pos = math.sqrt(sum((weighted[a["name"]][c["name"]] - ideal[c["name"]]) ** 2
                              for c in criteria))
        d_neg = math.sqrt(sum((weighted[a["name"]][c["name"]] - anti[c["name"]]) ** 2
                              for c in criteria))
        topsis[a["name"]] = d_neg / (d_pos + d_neg) if d_pos + d_neg else 0.5

    def ranking(scores):
        return [{"name": n, "score": round(s, 3)}
                for n, s in sorted(scores.items(), key=lambda kv: -kv[1])]

    # Sensitivity: top weight ±20%, others rescaled to keep sum 1.
    top = max(criteria, key=lambda c: c["weight"])
    winner = ranking(ws)[0]["name"]
    flips, detail = False, []
    for factor in (0.8, 1.2):
        new_top = min(top["weight"] * factor, 0.99)
        rest = 1 - top["weight"]
        scaled = []
        for c in criteria:
            w = new_top if c is top else (
                c["weight"] * (1 - new_top) / rest if rest else 0)
            scaled.append({**c, "weight": w})
        w2 = ranking(_weighted(scaled, alternatives))[0]["name"]
        flips = flips or w2 != winner
        detail.append({"factor": factor, "winner": w2})
    note = (f"Varying the top weight ({top['name']}, {top['weight']:g}) ±20% "
            + ("flips the winner — a judgement call, weigh the tradeoff."
               if flips else f"keeps {winner} in front — robust to weight noise."))
    return {"weighted_sum": ranking(ws), "topsis": ranking(topsis),
            "winner": winner,
            "runner_up": ranking(ws)[1]["name"] if len(alternatives) > 1 else None,
            "sensitivity": {"top_criterion": top["name"], "flips": flips,
                            "detail": detail, "note": note}}


EXAMPLE_DECISION = {
    "title": "Example: venue format for the next season",
    "status": "open", "decider": "Fred", "method": "weighted-sum",
    "frame": "Example seeded from the plought-decision template — replace with a real call.",
    "criteria": [{"name": "cost", "weight": 0.4, "direction": "lower"},
                 {"name": "quality", "weight": 0.4, "direction": "higher"},
                 {"name": "effort", "weight": 0.2, "direction": "lower"}],
    "alternatives": [
        {"name": "Option A", "scores": {"cost": 8, "quality": 6, "effort": 5}},
        {"name": "Option B", "scores": {"cost": 4, "quality": 9, "effort": 7}},
        {"name": "Do nothing", "scores": {"cost": 10, "quality": 3, "effort": 10}}],
}


def ensure_decisions(root: Path | None = None) -> Path:
    root = root or decisions_dir()
    root.mkdir(parents=True, exist_ok=True)
    if not any(root.glob("*.md")):
        _write(root / f"{slugify(EXAMPLE_DECISION['title'])}.md",
            render_decision(EXAMPLE_DECISION))
    return root


def list_decisions(root: Path | None = None) -> list[dict]:
    root = ensure_decisions(root)
    out = []
    for p in sorted(root.glob("*.md")):
        d = parse_decision(_read(p), p.stem)
        d.pop("body", None)
        try:
            d["scores"] = score_decision(d["criteria"], d["alternatives"])
        except ValueError as e:
            d["scores"] = None
            d["score_error"] = str(e)
        out.append(d)
    return out


# ── meals: parse / render / grocery ──────────────────────────────────
ING = re.compile(r"^-\s+([\d.]+)\s+(\S+)\s+(.+?)\s*\[(\w+)\]\s*$")
ING_NO_UNIT = re.compile(r"^-\s+([\d.]+)\s+(.+?)\s*\[(\w+)\]\s*$")


def parse_recipe(text: str, slug: str = "") -> dict:
    fm = text.split("---", 2)[1] if text.startswith("---") else ""
    scalars = {}
    for line in fm.splitlines():
        m = re.match(r"^(\w+):\s*(.+?)\s*(?:#.*)?$", line)
        if m:
            v = m.group(2).strip().strip('"')
            scalars[m.group(1)] = None if v in ("null", "~", "[]", "") else v
    ingredients, cook_log, section, method_lines = [], [], "", []
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        if section == "ingredients":
            if m := ING.match(line):
                qty, unit, item, dept = m.groups()
                ingredients.append({"qty": float(qty), "unit": unit,
                                    "item": item.strip(), "department": dept.lower()})
            elif m := ING_NO_UNIT.match(line):
                qty, item, dept = m.groups()
                ingredients.append({"qty": float(qty), "unit": "",
                                    "item": item.strip(), "department": dept.lower()})
        elif section == "cook log" and line.startswith("- "):
            cook_log.append(line[2:].strip())
        elif section == "method" and line.strip():
            method_lines.append(line)
    def num(key, cast):
        try:
            return cast(scalars[key]) if scalars.get(key) is not None else None
        except ValueError:
            return None
    return {"slug": slug, "title": scalars.get("title") or slug,
            "section": scalars.get("section") or "weeknight",
            "serves": num("serves", int), "time_min": num("time_min", int),
            "rating": num("rating", float), "last_cooked": scalars.get("last_cooked"),
            "source": scalars.get("source"), "ingredients": ingredients,
            "method": "\n".join(method_lines) or None,
            "cook_log": cook_log}


def render_recipe(r: dict) -> str:
    ings = "\n".join(
        f"- {i['qty']:g} {i['unit']} {i['item']} [{i['department']}]".replace("  ", " ")
        for i in r["ingredients"])
    log = "\n".join(f"- {entry}" for entry in r.get("cook_log", [])) or "- not cooked yet"
    def val(v): return "null" if v in (None, "") else str(v)
    return f"""---
title: "{r['title'].replace('"', "'")}"
section: {val(r.get('section') or 'weeknight')}
serves: {val(r.get('serves'))}
time_min: {val(r.get('time_min'))}
rating: {val(r.get('rating'))}
last_cooked: {val(r.get('last_cooked'))}
tags: []
source: {val(r.get('source'))}
---

# {r['title']}

## Ingredients
{ings}

## Method
{r.get('method') or '1. …'}

## Cook log
{log}
"""


EXAMPLE_RECIPES = [
    {"title": "Lemon chicken traybake", "section": "weeknight", "serves": 4,
     "time_min": 40, "rating": 5, "method": "1. Roast everything at 200°C for 35 min.",
     "ingredients": [
         {"qty": 500, "unit": "g", "item": "chicken thigh", "department": "meat"},
         {"qty": 2, "unit": "tbsp", "item": "olive oil", "department": "pantry"},
         {"qty": 1, "unit": "", "item": "lemon", "department": "produce"},
         {"qty": 600, "unit": "g", "item": "potatoes", "department": "produce"}]},
    {"title": "Miso salmon and greens", "section": "weeknight", "serves": 2,
     "time_min": 20, "rating": 4, "method": "1. Grill salmon, wilt greens, dress.",
     "ingredients": [
         {"qty": 2, "unit": "", "item": "salmon fillets", "department": "meat"},
         {"qty": 1, "unit": "tbsp", "item": "miso paste", "department": "pantry"},
         {"qty": 200, "unit": "g", "item": "broccolini", "department": "produce"},
         {"qty": 1, "unit": "", "item": "lemon", "department": "produce"}]},
    {"title": "Slow beef ragu", "section": "slow", "serves": 6,
     "time_min": 180, "rating": None, "method": "1. Brown, braise low and slow, shred.",
     "ingredients": [
         {"qty": 800, "unit": "g", "item": "beef chuck", "department": "meat"},
         {"qty": 400, "unit": "g", "item": "crushed tomatoes", "department": "pantry"},
         {"qty": 2, "unit": "", "item": "onions", "department": "produce"},
         {"qty": 500, "unit": "g", "item": "pappardelle", "department": "pantry"},
         {"qty": 50, "unit": "g", "item": "parmesan", "department": "dairy"}]},
]


def ensure_meals(root: Path | None = None) -> Path:
    root = root or meals_dir()
    recipes = root / "recipes"
    recipes.mkdir(parents=True, exist_ok=True)
    if not any(recipes.glob("*.md")):
        for r in EXAMPLE_RECIPES:
            _write(recipes / f"{slugify(r['title'])}.md", render_recipe(r))
    if not (root / "week.md").exists():
        slugs = [slugify(r["title"]) for r in EXAMPLE_RECIPES]
        write_week(root, slugs, "draft")
    return root


def list_recipes(root: Path | None = None) -> list[dict]:
    root = ensure_meals(root)
    recipes = [parse_recipe(_read(p), p.stem)
               for p in sorted((root / "recipes").glob("*.md"))]
    # Favourites first (remembered ratings), then title.
    return sorted(recipes, key=lambda r: (-(r["rating"] or 0), r["title"]))


def read_week(root: Path | None = None) -> dict:
    root = ensure_meals(root)
    text = _read(root / "week.md")
    fm = text.split("---", 2)[1] if text.startswith("---") else ""
    status = re.search(r"^status:\s*(\w+)", fm, re.M)
    week_of = re.search(r"^week_of:\s*(\S+)", fm, re.M)
    slugs = re.findall(r"^-\s+([a-z0-9-]+)\s*$", text, re.M)
    by_slug = {r["slug"]: r for r in list_recipes(root)}
    return {"week_of": week_of.group(1) if week_of else None,
            "status": status.group(1) if status else "draft",
            "slugs": slugs,
            "recipes": [by_slug[s] for s in slugs if s in by_slug]}


def write_week(root: Path, slugs: list[str], status: str = "draft") -> dict:
    root.mkdir(parents=True, exist_ok=True)
    lines = "\n".join(f"- {_safe_slug(s)}" for s in slugs)
    _write(root / "week.md", f"""---
week_of: {date.today().isoformat()}
status: {status}
---

# Dinners this week (any order, no day slots)

{lines}

## Grocery list
Aggregated by the Meals surface; pantry check before status: shopped.
""")
    return read_week(root)


def grocery_list(root: Path | None = None) -> dict:
    """Aggregate the week's ingredients, merged, sorted by department
    (ported from skills/weeknights-meal-binder/templates/grocery.py)."""
    root = ensure_meals(root)
    totals: dict[tuple, float] = defaultdict(float)
    dept_of = {}
    for recipe in read_week(root)["recipes"]:
        for i in recipe["ingredients"]:
            key = (i["item"].lower(), i["unit"])
            totals[key] += i["qty"]
            dept_of[key] = i["department"] if i["department"] in DEPARTMENTS else "other"
    departments = []
    for dept in DEPARTMENTS:
        items = [{"item": item, "unit": unit,
                  "qty": int(q) if q == int(q) else q}
                 for (item, unit), q in sorted(totals.items()) if dept_of[(item, unit)] == dept]
        if items:
            departments.append({"department": dept, "items": items})
    return {"departments": departments}


def log_cook(root: Path, slug: str, rating: int, verdict: str,
             cooked_on: str | None = None) -> dict:
    if not 1 <= int(rating) <= 5:
        raise ValueError("rating must be 1-5")
    path = ensure_meals(root) / "recipes" / f"{_safe_slug(slug)}.md"
    if not path.exists():
        raise FileNotFoundError(slug)
    recipe = parse_recipe(_read(path), slug)
    cooked_on = cooked_on or date.today().isoformat()
    stars = "★" * int(rating) + "☆" * (5 - int(rating))
    recipe["cook_log"] = [e for e in recipe["cook_log"] if e != "not cooked yet"]
    recipe["cook_log"].append(f"{cooked_on} {stars} {verdict}".strip())
    recipe["rating"] = int(rating)
    recipe["last_cooked"] = cooked_on
    _write(path, render_recipe(recipe))
    return parse_recipe(_read(path), slug)


# ── HTTP handlers ────────────────────────────────────────────────────
def _err(message: str, status: int = 400) -> web.Response:
    return web.json_response({"error": message}, status=status)


async def _body(request: web.Request) -> dict:
    try:
        data = await request.json()
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, ValueError):
        return {}


async def handle_list_decisions(request):
    return web.json_response({"decisions": list_decisions(),
                              "dir": str(decisions_dir())})


async def handle_create_decision(request):
    data = await _body(request)
    if not data.get("title"):
        return _err("title required")
    try:
        score_decision(data.get("criteria") or [], data.get("alternatives") or [])
    except ValueError as e:
        return _err(str(e))
    root = ensure_decisions()
    slug = slugify(data["title"])
    path = root / f"{slug}.md"
    if path.exists():
        return _err(f"decision already exists: {slug}", 409)
    _write(path, render_decision({**data, "status": "open"}))
    return web.json_response({"decision": parse_decision(_read(path), slug)},
                             status=201)


def _decision_path(slug: str) -> Path:
    return ensure_decisions() / f"{_safe_slug(slug)}.md"


async def handle_get_decision(request):
    try:
        path = _decision_path(request.match_info["slug"])
    except ValueError as e:
        return _err(str(e))
    if not path.exists():
        return _err("not found", 404)
    d = parse_decision(_read(path), path.stem)
    try:
        d["scores"] = score_decision(d["criteria"], d["alternatives"])
    except ValueError as e:
        d["scores"], d["score_error"] = None, str(e)
    return web.json_response({"decision": d})


async def handle_score_decision(request):
    data = await _body(request)
    try:
        path = _decision_path(request.match_info["slug"])
        if data.get("criteria") and data.get("alternatives"):
            criteria, alternatives = data["criteria"], data["alternatives"]
        elif path.exists():
            d = parse_decision(_read(path), path.stem)
            criteria, alternatives = d["criteria"], d["alternatives"]
        else:
            return _err("not found", 404)
        return web.json_response({"scores": score_decision(criteria, alternatives)})
    except ValueError as e:
        return _err(str(e))


async def handle_record_outcome(request):
    data = await _body(request)
    if not data.get("outcome"):
        return _err("outcome required")
    try:
        path = _decision_path(request.match_info["slug"])
    except ValueError as e:
        return _err(str(e))
    if not path.exists():
        return _err("not found", 404)
    d = parse_decision(_read(path), path.stem)
    if data["outcome"] not in [a["name"] for a in d["alternatives"]]:
        return _err("outcome must be one of the alternatives")
    d.update(status="decided", outcome=data["outcome"],
             decided_on=date.today().isoformat(),
             review_trigger=data.get("review_trigger"),
             outcome_text=(f"Decided: {data['outcome']} on {date.today().isoformat()}"
                           f" because {data.get('rationale') or '—'}."
                           f" Review when {data.get('review_trigger') or 'the trigger fires'}."))
    _write(path, render_decision(d))
    return web.json_response({"decision": parse_decision(_read(path), path.stem)})


async def handle_list_recipes(request):
    return web.json_response({"recipes": list_recipes(), "dir": str(meals_dir())})


async def handle_create_recipe(request):
    data = await _body(request)
    if not data.get("title") or not data.get("ingredients"):
        return _err("title and ingredients required")
    root = ensure_meals()
    slug = slugify(data["title"])
    path = root / "recipes" / f"{slug}.md"
    if path.exists():
        return _err(f"recipe already exists: {slug}", 409)
    _write(path, render_recipe(data))
    return web.json_response({"recipe": parse_recipe(_read(path), slug)}, status=201)


async def handle_get_week(request):
    return web.json_response({"week": read_week()})


async def handle_put_week(request):
    data = await _body(request)
    slugs = data.get("slugs") or []
    known = {r["slug"] for r in list_recipes()}
    unknown = [s for s in slugs if s not in known]
    if unknown:
        return _err(f"unknown recipes: {unknown}")
    try:
        return web.json_response(
            {"week": write_week(meals_dir(), slugs, data.get("status") or "draft")})
    except ValueError as e:
        return _err(str(e))


async def handle_grocery(request):
    return web.json_response(grocery_list())


async def handle_log_cook(request):
    data = await _body(request)
    try:
        recipe = log_cook(meals_dir(), request.match_info["slug"],
                          int(data.get("rating") or 0), data.get("verdict") or "",
                          data.get("date"))
    except FileNotFoundError:
        return _err("not found", 404)
    except (ValueError, TypeError) as e:
        return _err(str(e))
    return web.json_response({"recipe": recipe})


def register_binder_uis_routes(app: web.Application) -> None:
    app.router.add_get("/api/decisions", handle_list_decisions)
    app.router.add_post("/api/decisions", handle_create_decision)
    app.router.add_get("/api/decisions/{slug}", handle_get_decision)
    app.router.add_post("/api/decisions/{slug}/score", handle_score_decision)
    app.router.add_post("/api/decisions/{slug}/outcome", handle_record_outcome)
    app.router.add_get("/api/meals/recipes", handle_list_recipes)
    app.router.add_post("/api/meals/recipes", handle_create_recipe)
    app.router.add_post("/api/meals/recipes/{slug}/cook", handle_log_cook)
    app.router.add_get("/api/meals/week", handle_get_week)
    app.router.add_put("/api/meals/week", handle_put_week)
    app.router.add_get("/api/meals/grocery", handle_grocery)
