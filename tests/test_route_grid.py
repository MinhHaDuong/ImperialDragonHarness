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
