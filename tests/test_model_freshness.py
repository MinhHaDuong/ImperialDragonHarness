"""Freshness probe on fixture trees only; never the live routes.json."""
import datetime as dt
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "model_freshness", Path(__file__).parents[1] / "scripts" / "model_freshness.py")
mf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mf)

TODAY = dt.date(2026, 12, 2)


def tree(tmp_path, verified="2026-11-20"):
    route = tmp_path / "skills" / "route"
    route.mkdir(parents=True)
    (tmp_path / "scripts").mkdir()
    (route / "grid.json").write_text(json.dumps({"grid": [
        {"model": "claude-opus-5-5", "cost": "0.8 USD"},
        {"model": "gpt-6.2-sol", "cost": "0.2 USD"}]}))
    (route / "routes.json").write_text(
        '{\n "routes": {\n  "anthropic": {\n   "model": "claude-old-1", "note": "once used claude-retired-2",\n'
        f'   "last_verified": "{verified}"\n  }}\n }}\n}}\n')
    (route / "model-descriptions.md").write_text("Use `claude-opus-5-5`.\n")
    (tmp_path / "scripts" / "trace_events.py").write_text(
        'OPENAI_PRICING = {\n    "gpt-6.2-sol": 1,\n}\n')
    return tmp_path


def run(root, served, today=TODAY):
    return mf.probe(root, {d: (None if s is None else set(s)) for d, s in served.items()}, today)


def test_stale_entry_is_flagged_on_every_axis(tmp_path):  # positive control
    res = run(tree(tmp_path, verified="2026-09-01"),
              {"anthropic": ["claude-opus-5-5", "claude-new-9"], "openai": ["gpt-6.2-sol"]})
    f = res["flags"]
    assert any("claude-new-9 listed, no grid row" in x for x in f["a"])
    assert any("claude-old-1" in x and "routes.json:" in x and "not listed" in x for x in f["b"])
    assert any("claude-new-9" in x for x in f["c"])
    assert any("anthropic" in x and "routes.json:5" in x for x in f["d"])


def test_fresh_consistent_tree_with_read_doors_is_clean_of_flags(tmp_path):
    root = tree(tmp_path)
    (root / "skills/route/routes.json").write_text(
        '{\n "routes": {\n  "anthropic": {\n   "last_verified": "2026-11-20"\n  }\n }\n}\n')
    res = run(root, {"anthropic": ["claude-opus-5-5"], "openai": ["gpt-6.2-sol"]})
    assert not any(res["flags"].values()) and res["unread"] == []


def test_unread_door_is_reported_never_clean(tmp_path):
    root = tree(tmp_path)
    served = tmp_path / "served.json"
    served.write_text(json.dumps({"anthropic": None}))
    res = run(root, {"anthropic": None})
    assert res["unread"] == ["anthropic"]
    # named-but-unserved cannot be claimed for an unread door
    assert not any("claude-old-1" in x for x in res["flags"]["b"])
    # flag-free tree, so the exit code is the unread path alone
    (root / "skills/route/routes.json").write_text(
        '{\n "routes": {\n  "anthropic": {\n   "last_verified": "2026-11-20"\n  }\n }\n}\n')
    (root / "skills/route/model-descriptions.md").write_text("")
    (root / "skills/route/grid.json").write_text(json.dumps({"grid": [{"model": "gpt-6.2-sol", "cost": "1"}]}))
    served.write_text(json.dumps({"anthropic": None}))
    assert mf.main(["--root", str(root), "--served", str(served), "--today", "2026-11-25"]) == 3


def test_model_served_by_another_door_is_not_unserved(tmp_path):
    root = tree(tmp_path)
    (root / "skills/route/model-descriptions.md").write_text("`gpt-oss-120b` and `claude-opus-5-5`.\n")
    res = run(root, {"anthropic": ["claude-opus-5-5"], "openai": ["gpt-6.2-sol"], "albert": ["gpt-oss-120b"]})
    assert not any("gpt-oss-120b" in x for x in res["flags"]["b"])
    (root / "skills/route/model-descriptions.md").write_text("`gpt-6.9` and `claude-opus-5-5`.\n")
    res = run(root, {"anthropic": ["claude-opus-5-5"], "openai": ["gpt-6.2-sol"]})
    assert any("gpt-6.9" in x for x in res["flags"]["b"])
    assert mf.door_of("gpt-oss-120b") is None


def test_historical_mentions_do_not_create_route_alerts(tmp_path):
    root = tree(tmp_path)
    (root / "skills/route/model-descriptions.md").write_text(
        "Formerly claude-obsolete-3. Use `pi -m claude-current-4`.\n")
    result = run(root, {"anthropic": ["claude-opus-5-5"]})
    alerts = "\n".join(result["flags"]["b"] + result["flags"]["c"])
    assert "claude-old-1" in alerts and "claude-current-4" in alerts
    assert "claude-retired-2" not in alerts and "claude-obsolete-3" not in alerts


def test_inventory_reads_model_descriptions(tmp_path):
    root = tree(tmp_path)
    catalog = root / "skills/route/model-descriptions.md"
    catalog.write_text("Use `gpt-6.9` for this description.\n")
    named = mf.named_models(root)
    assert named["gpt-6.9"][0].endswith("model-descriptions.md")
    assert named["gpt-6.9"][1] == 1


def test_catalog_model_id_boundaries(tmp_path):
    root = tree(tmp_path)
    (root / "skills/route/model-descriptions.md").write_text(
        "`zai-glm-5-3`, `deepseek-flash`, `gpt-6-luna` and `gpt-7-sol`.\n")
    named = mf.named_models(root)
    assert "zai-glm-5-3" in named
    assert "deepseek-flash" in named
    assert "gpt-6-luna" in named
    assert "gpt-7-sol" in named
    assert "glm-5-3" not in named


def test_catalog_check_does_not_read_doors(tmp_path, monkeypatch):
    root = tree(tmp_path)
    catalog = root / "skills/route/model-descriptions.md"
    monkeypatch.setattr(mf, "read_served", lambda _: pytest.fail("unexpected catalog read"))
    catalog.write_text("Use `gpt-6.9` for this description.\n")
    assert mf.main(["--root", str(root), "--catalog"]) == 1
    catalog.write_text("Use `claude-opus-5-5` for this description.\n")
    assert mf.main(["--root", str(root), "--catalog"]) == 1
    catalog.write_text("Use `claude-opus-5-5` and `gpt-6.2-sol`.\n")
    assert mf.main(["--root", str(root), "--catalog"]) == 0


def test_catalog_check_without_descriptions_is_unread(tmp_path):
    root = tree(tmp_path)
    catalog = root / "skills/route/model-descriptions.md"
    catalog.write_text("No model here.\n")
    assert mf.main(["--root", str(root), "--catalog"]) == 3
    catalog.unlink()
    assert mf.main(["--root", str(root), "--catalog"]) == 3


def test_unmeasured_identity_is_not_a_price_row(tmp_path):
    root = tree(tmp_path)
    route = root / "skills/route"
    grid = route / "grid.json"
    data = json.loads(grid.read_text())
    data["unmeasured"] = [
        {"model": "claude-opus-5-6", "effort": "medium", "family": "Anthropic", "basis": "Author choice"},
    ]
    grid.write_text(json.dumps(data))
    catalog = route / "model-descriptions.md"
    catalog.write_text("`claude-opus-5-5` and `gpt-6.2-sol`\n")
    assert mf.main(["--root", str(root), "--catalog"]) == 1
    catalog.write_text("`claude-opus-5-5`, `gpt-6.2-sol` and `claude-opus-5-6`\n")
    assert mf.main(["--root", str(root), "--catalog"]) == 0

    assert "claude-opus-5-6" in mf.grid_models(root, include_unmeasured=True)
    assert "claude-opus-5-6" not in mf.price_rows(root)
    flagged = run(root, {"anthropic": ["claude-opus-5-5"], "openai": ["gpt-6.2-sol"]})["flags"]["b"]
    assert any("claude-opus-5-6" in x and "grid.json" in x and "not listed" in x for x in flagged)
