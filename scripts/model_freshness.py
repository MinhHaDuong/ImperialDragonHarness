#!/usr/bin/env python3
"""Inspect the descriptive model catalog and route data.

The catalog is read for model IDs only, independent of provider, effort and
catalog access. It does not declare routes. `--catalog` checks it against the
grid without reading doors.
Inventory flags:
  (a) listed without a grid row
  (b) named but absent from read lists (guessed door must be readable)
  (c) listed or named without a price row
  (d) routes.json last_verified older than 30 days
Exit 0 clean, 1 flags, 3 unread only (with --catalog: no description found).
Listings do not establish live access. A missing grid row says nothing about
prior benchmarks.
Served lists: `pi --list-models` (per provider) and the Codex model cache, or
`--served FILE` (JSON {door: [ids] | null}, null = unread) for fixtures.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_ID = re.compile(r"\b(?:deepseek-flash|(?:claude|gpt|qwen|glm|deepseek|mistral|mimo|gemini|kimi|minimax|zai)[a-z]*[-.]?(?=[a-z.\-]*[0-9])[a-z0-9][a-z0-9.\-]*)\b", re.I)
FAMILY_DOOR = {"claude": "anthropic", "gpt": "openai", "mistral": "mistral", "deepseek": "deepseek"}
MAX_AGE_DAYS = 30


def norm(model: str) -> str:
    """Id without its arm suffix (quantisation, effort): first word, lowercase, no provider."""
    return model.strip().split()[0].lower().split("/")[-1].rstrip(".,;:)")


def door_of(model: str) -> str | None:
    if model.startswith("gpt-oss"):  # open weights, served by other doors under aliases
        return None
    return FAMILY_DOOR.get(re.split(r"[-.\d]", model, maxsplit=1)[0])


def line_of(path: Path, needle: str) -> int:
    for n, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if needle in text:
            return n
    return 0


def read_pi() -> dict[str, set[str]] | None:
    try:
        out = subprocess.run(["pi", "--list-models"], capture_output=True, text=True,
                             timeout=30, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    served: dict[str, set[str]] = {}
    for row in out.stdout.splitlines()[1:]:
        cols = row.split()
        if len(cols) >= 2:
            served.setdefault(cols[0], set()).add(cols[1].lower())
    return served or None


def read_codex() -> set[str] | None:
    cache = Path.home() / ".codex" / "models_cache.json"
    try:
        return {m["slug"].lower() for m in json.loads(cache.read_text())["models"]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def read_served(doors: list[str]) -> dict[str, set[str] | None]:
    pi, codex = read_pi(), read_codex()
    served: dict[str, set[str] | None] = {}
    for door in doors:
        parts = [s for s in ((pi or {}).get(door), codex if door == "openai" else None) if s]
        served[door] = set().union(*parts) if parts else None
    return served


def named_models(root: Path) -> dict[str, tuple[str, int]]:
    """Every model id the tables name -> (source file, line) of its first mention."""
    route = root / "skills" / "route"
    named: dict[str, tuple[str, int]] = {}

    def add(model: str, path: Path) -> None:
        m = norm(model)
        if m and m not in named:
            named[m] = (str(path.relative_to(root)), line_of(path, model.split()[0]))

    grid = route / "grid.json"
    tables = json.loads(grid.read_text())
    for row in [*tables["grid"], *tables.get("unmeasured", [])]:
        add(row["model"], grid)
    # Route notes and verification transcripts contain retired model IDs.
    # Read structured selections and the descriptive catalog.
    def selections(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {"model", "models", "default_model", "fallback_model"}:
                    for model in MODEL_ID.findall(json.dumps(child)):
                        add(model, routes)
                else:
                    selections(child)
        elif isinstance(value, list):
            for item in value:
                selections(item)

    routes = route / "routes.json"
    selections(json.loads(routes.read_text(encoding="utf-8")))
    catalog = route / "model-descriptions.md"
    if catalog.exists():
        for code in re.findall(r"`([^`]+)`", catalog.read_text(encoding="utf-8")):
            for model in MODEL_ID.findall(code):
                add(model, catalog)
    trace = root / "scripts" / "trace_events.py"
    if trace.exists():
        block = re.search(r"OPENAI_PRICING = \{(.*?)\n\}", trace.read_text(), re.S)
        for m in re.findall(r'"([^"]+)":', block.group(1) if block else ""):
            add(m, trace)
    return named


def price_rows(root: Path) -> set[str]:
    rows = {norm(r["model"]) for r in json.loads((root / "skills/route/grid.json").read_text())["grid"]
            if r.get("cost")}
    trace = root / "scripts" / "trace_events.py"
    if trace.exists():
        block = re.search(r"OPENAI_PRICING = \{(.*?)\n\}", trace.read_text(), re.S)
        rows |= set(re.findall(r'"([^"]+)":', block.group(1) if block else ""))
    return rows


def stale_doors(root: Path, today: dt.date) -> list[tuple[str, str, int]]:
    path = root / "skills/route/routes.json"
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    for door, spec in json.loads(path.read_text())["routes"].items():
        start = next((i for i, t in enumerate(lines) if t.strip().startswith(f'"{door}":')), 0)
        n = next((i + 1 for i in range(start, len(lines)) if '"last_verified"' in lines[i]), 0)
        stamp = spec.get("last_verified")
        try:
            age = (today - dt.date.fromisoformat(stamp)).days
        except (TypeError, ValueError):
            out.append((door, f"last_verified missing or unparsable ({stamp!r})", n))
            continue
        if age > MAX_AGE_DAYS:
            out.append((door, f"last_verified {stamp} is {age} days old", n))
    return out


def grid_models(root: Path, *, include_unmeasured: bool = False) -> set[str]:
    grid = json.loads((root / "skills/route/grid.json").read_text())
    rows = grid["grid"]
    if include_unmeasured:
        rows = [*rows, *grid.get("unmeasured", [])]
    return {norm(row["model"]) for row in rows}


def report_catalog(root: Path) -> int:
    """Check descriptive catalog IDs against the grid without reading doors."""
    catalog = root / "skills/route/model-descriptions.md"
    described = {}
    if catalog.exists():
        for n, line in enumerate(catalog.read_text(encoding="utf-8").splitlines(), 1):
            for code in re.findall(r"`([^`]+)`", line):
                for model in MODEL_ID.findall(code):
                    described.setdefault(norm(model), f"described at {catalog.relative_to(root)}:{n}")
    if not described:
        print("No model descriptions found", file=sys.stderr)
        return 3
    grid = grid_models(root, include_unmeasured=True)
    gaps = sorted(described.keys() - grid)
    missing = sorted(grid - described.keys())
    print(f"Described models without a grid row: {len(gaps)}")
    for model in gaps:
        print(f"  {model} ({described[model]})")
    print(f"Grid identities without a description: {len(missing)}")
    for model in missing:
        print(f"  {model}")
    return int(bool(gaps or missing))


def probe(root: Path, served: dict[str, set[str] | None], today: dt.date) -> dict:
    named = named_models(root)
    grid = grid_models(root)
    priced = price_rows(root)
    read = {d: {norm(m) for m in s} for d, s in served.items() if s is not None}
    flags = {"a": [], "b": [], "c": [], "d": []}
    for door, models in sorted(read.items()):
        for m in sorted(models - grid):
            flags["a"].append(f"{door}/{m} listed, no grid row")
        for m in sorted(models - priced):
            flags["c"].append(f"{door}/{m} listed, no price row")
    for m, (src, n) in sorted(named.items()):
        door = door_of(m)
        # a model's door is guessed from its name; any read door serving it clears it
        if door in read and not any(m in ids for ids in read.values()):
            flags["b"].append(f"{m} named at {src}:{n}, not listed by {door} or any other read door")
        if m not in priced and door is not None:
            flags["c"].append(f"{m} named at {src}:{n}, no price row")
    for door, why, n in stale_doors(root, today):
        flags["d"].append(f"{door}: {why} (skills/route/routes.json:{n})")
    unread = sorted(d for d, s in served.items() if s is None)
    return {"flags": flags, "unread": unread, "read": sorted(read)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--served", type=Path, help="JSON {door: [ids] | null} instead of reading the doors")
    ap.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today())
    ap.add_argument("--catalog", action="store_true", help="check model descriptions against the grid without reading doors")
    args = ap.parse_args(argv)
    if args.catalog:
        return report_catalog(args.root)
    if args.served:
        served = {d: (None if s is None else set(s)) for d, s in json.loads(args.served.read_text()).items()}
    else:
        doors = list(json.loads((args.root / "skills/route/routes.json").read_text())["routes"])
        served = read_served(doors)
    res = probe(args.root, served, args.today)
    titles = {"a": "listed without a grid row", "b": "named but absent from read lists",
              "c": "without a price row", "d": f"last_verified older than {MAX_AGE_DAYS} days"}
    for k, items in res["flags"].items():
        print(f"({k}) {titles[k]}: {len(items)}")
        for item in items:
            print(f"  {item}")
    print(f"read doors: {', '.join(res['read']) or 'none'}")
    print(f"UNREAD doors (not clean): {', '.join(res['unread']) or 'none'}")
    if any(res["flags"].values()):
        return 1
    return 3 if res["unread"] else 0


if __name__ == "__main__":
    sys.exit(main())
