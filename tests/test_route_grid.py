import json
from pathlib import Path


ROUTE = Path(__file__).parents[1] / "skills/route"


def test_committed_grid_and_coverage_join_on_arm_without_overlap():
    grid = json.loads((ROUTE / "grid.json").read_text())
    detail = json.loads((ROUTE / "grid-coverage.json").read_text())["arms"]
    assert {row["arm"] for row in grid["grid"]} == set(detail)
    for row in grid["grid"]:
        assert row["family"] == detail[row["arm"]]["family"]
        assert not (set(row) & set(detail[row["arm"]])) - {"family"}


def test_assurance_advisor_uses_explicit_unmeasured_cross_family_fallback():
    grid = json.loads((ROUTE / "grid.json").read_text())
    assurance = grid["clusters"]["ASSURANCE"]
    assert "advisor" in assurance
    preferred = assurance["advisor"]["preferred"]
    fallback = assurance["advisor"]["fallback"]
    families = {f'{row["model"]} @{row["effort"]}': row["family"] for row in grid["grid"]}

    assert preferred == "gpt-6.3-astra @medium"
    assert preferred not in assurance["members"]
    assert fallback == "claude-opus-5-6 @medium"
    assert fallback in assurance["members"]
    assert fallback not in families
    families.update({f'{row["model"]} @{row["effort"]}': row["family"] for row in grid["unmeasured"]})
    assert families[preferred] == "OpenAI"
    assert families[preferred] != families[fallback]


def _routable(grid):
    rows = [*grid["grid"], *grid["unmeasured"]]
    return {f'{row["model"]} @{row["effort"]}': row["family"] for row in rows}


def test_review_seat_defaults_live_in_the_grid_and_are_routable():
    """Ticket 1689: the default review seats and the tier rule are data, and every
    identity they name is a measured row or an explicit `unmeasured` entry.
    The identities themselves are not pinned: changing them is a data edit."""
    grid = json.loads((ROUTE / "grid.json").read_text())
    routable = _routable(grid)
    models = {identity.split(" @")[0] for identity in routable}
    cluster = grid["clusters"]["ECONOMIQUES"]

    review = cluster.get("review_seat")
    assert review, "no review_seat entry in clusters.ECONOMIQUES"
    assert review["default"], "review_seat names no default seat"
    for family, seat in review["default"].items():
        assert routable.get(seat["identity"]) == family, seat
        measured = any(
            f'{row["model"]} @{row["effort"]}' == seat["identity"] for row in grid["grid"]
        )
        assert seat["state"] == ("measured" if measured else "provisional"), seat
        assert seat["identity"].split(" @")[0] not in review["excluded_models"]
    assert set(review["excluded_models"]) <= models

    tiers = cluster["tier_rule"]
    bulk = tiers["bulk"]
    judgment = tiers["cheap_judgment"]
    named = [bulk["input_under_100k_tokens"], bulk["input_larger_or_unmeasurable"]]
    assert judgment["identities"], "tier rule names no cheap-judgment identity"
    for identity in [*named, *judgment["identities"]]:
        assert identity in routable, identity
    assert set(judgment["excluded_models"]) <= models
    assert not {i.split(" @")[0] for i in judgment["identities"]} & set(judgment["excluded_models"])
