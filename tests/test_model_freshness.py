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
    (route / "routes-recommendations-pi.md").write_text("Use `claude-opus-5-5`.\n")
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
    (root / "skills/route/routes-recommendations-pi.md").write_text("")
    (root / "skills/route/grid.json").write_text(json.dumps({"grid": [{"model": "gpt-6.2-sol", "cost": "1"}]}))
    served.write_text(json.dumps({"anthropic": None}))
    assert mf.main(["--root", str(root), "--served", str(served), "--today", "2026-11-25"]) == 3


def test_model_served_by_another_door_is_not_unserved(tmp_path):
    root = tree(tmp_path)
    (root / "skills/route/routes-recommendations-pi.md").write_text("`gpt-oss-120b` and `claude-opus-5-5`.\n")
    res = run(root, {"anthropic": ["claude-opus-5-5"], "openai": ["gpt-6.2-sol"], "albert": ["gpt-oss-120b"]})
    assert not any("gpt-oss-120b" in x for x in res["flags"]["b"])
    (root / "skills/route/routes-recommendations-pi.md").write_text("`gpt-6.9` and `claude-opus-5-5`.\n")
    res = run(root, {"anthropic": ["claude-opus-5-5"], "openai": ["gpt-6.2-sol"]})
    assert any("gpt-6.9" in x for x in res["flags"]["b"])
    assert mf.door_of("gpt-oss-120b") is None


def test_historical_mentions_do_not_create_route_alerts(tmp_path):
    root = tree(tmp_path)
    (root / "skills/route/routes-recommendations-pi.md").write_text(
        "Formerly claude-obsolete-3. Use `pi -m claude-current-4`.\n")
    result = run(root, {"anthropic": ["claude-opus-5-5"]})
    alerts = "\n".join(result["flags"]["b"] + result["flags"]["c"])
    assert "claude-old-1" in alerts and "claude-current-4" in alerts
    assert "claude-retired-2" not in alerts and "claude-obsolete-3" not in alerts


def test_routing_is_independent_of_inventory(tmp_path, capsys, monkeypatch):
    root = tree(tmp_path)
    route = root / "skills/route"
    doc = route / "routes-recommendations-pi.md"
    doc.write_text(
        "Retired `gpt-6-sol`. Formerly gpt-6.1-terra.\n"
        "Exclude `qwen3-coder-30b-a3b-instruct @off · albert` and `gpt-oss-120b @medium · albert`.\n"
        "Use `gpt-6.1-terra`. <!-- route: provisional gpt-6.1-terra -->\n"
        "<!-- route: current gpt-6.2-sol -->\n"
        "<!-- route: current local-new -->\n")
    (route / "routes-recommendations-vibe.md").write_text(
        "<!-- route: provisional openai/gpt-6.1-terra -->\n")
    args = ["--root", str(root), "--routing"]
    monkeypatch.setattr(mf, "read_served", lambda _: pytest.fail("unexpected catalog read"))
    for catalog in [None, ["gpt-hidden-1"]]:
        fixture = root / "served.json"
        fixture.write_text(json.dumps({"openai": catalog}))
        assert mf.main(args + ["--served", str(fixture)]) == 1
        output = capsys.readouterr().out
        assert output.count("gpt-6.1-terra") == 1
        assert "provisional" in output and f"{doc.name}:3" in output
        assert "local-new" in output
        assert all(m not in output for m in ("gpt-hidden", "gpt-6-sol", "gpt-6.2-sol", "qwen", "gpt-oss"))
    doc.write_text("<!-- route: current gpt-6.2-sol -->\n")
    (route / "routes-recommendations-vibe.md").write_text("")
    assert mf.main(args) == 0


def test_routing_recognizes_an_explicitly_unmeasured_identity(tmp_path, capsys):
    root = tree(tmp_path)
    route = root / "skills/route"
    grid = route / "grid.json"
    data = json.loads(grid.read_text())
    data["unmeasured"] = [
        {"model": "claude-opus-5-6", "effort": "medium", "family": "Anthropic", "basis": "Author choice"},
    ]
    grid.write_text(json.dumps(data))
    (route / "routes-recommendations-pi.md").write_text("<!-- route: current claude-opus-5-6 -->\n")

    assert mf.main(["--root", str(root), "--routing"]) == 0, capsys.readouterr().out
    assert "claude-opus-5-6" not in mf.price_rows(root)
    flagged = run(root, {"anthropic": ["claude-opus-5-5"], "openai": ["gpt-6.2-sol"]})["flags"]["b"]
    assert any("claude-opus-5-6" in x and "grid.json" in x and "not listed" in x for x in flagged)
