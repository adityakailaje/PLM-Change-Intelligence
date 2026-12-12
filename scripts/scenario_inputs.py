"""Load structured change inputs from the human-authored scenario descriptions."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import yaml

from app.schemas.impact import ChangeInput
from app.schemas.plm import ECR_ID_PATTERN
from app.schemas.snapshot import PLMSnapshot

SCENARIO_DIRECTORY = Path("data/change_scenarios")
_CHANGE_TYPE_ALIASES = {
    "dimension_change": "dimension_change",
    "dimensional_change": "dimension_change",
    "material_change": "material_change",
    "material_grade_change": "material_change",
    "supplier_change": "supplier_change",
}


def _scenario_fields(scenario_id: str) -> dict[str, object]:
    if not re.fullmatch(ECR_ID_PATTERN, scenario_id):
        raise ValueError(f"invalid ECR scenario ID: {scenario_id!r}")
    path = SCENARIO_DIRECTORY / f"{scenario_id}.md"
    if not path.is_file():
        raise FileNotFoundError(f"scenario description not found: {path}")
    text = path.read_text(encoding="utf-8")
    match = re.search(r"```yaml\s*(.*?)```", text, re.DOTALL)
    if match is None:
        raise ValueError(f"scenario {scenario_id} has no YAML input block")
    fields = yaml.safe_load(match.group(1))
    if not isinstance(fields, dict) or fields.get("ecr_id") != scenario_id:
        raise ValueError(f"scenario input block does not match {scenario_id}")
    return fields


def load_scenario_input(
    scenario_id: str,
    snapshot: PLMSnapshot,
    as_of: date,
) -> ChangeInput:
    """Parse a scenario input and resolve its base item ID to an active revision."""
    fields = _scenario_fields(scenario_id)
    change_type = _CHANGE_TYPE_ALIASES.get(str(fields.get("change_type")))
    if change_type is None:
        raise ValueError(f"unsupported scenario change type for {scenario_id}")

    target_revision_id = fields.get("target_item_revision_id")
    if target_revision_id is None:
        item_id = fields.get("part_number")
        if not isinstance(item_id, str):
            raise ValueError(f"scenario {scenario_id} has no target item")
        revisions = [
            row
            for row in snapshot.item_revisions
            if row.item_id == item_id
            and row.lifecycle_state == "Released"
            and (row.effectivity_start is None or row.effectivity_start <= as_of)
            and (row.effectivity_end is None or as_of < row.effectivity_end)
        ]
        if len(revisions) != 1:
            raise ValueError(
                f"scenario {scenario_id} target {item_id!r} has "
                f"{len(revisions)} effective Released revisions"
            )
        target_revision_id = revisions[0].item_revision_id

    return ChangeInput(
        ecr_id=scenario_id,
        target_item_revision_id=str(target_revision_id),
        change_type=change_type,
        current_value=(
            str(fields["current_value"])
            if fields.get("current_value") is not None
            else None
        ),
        proposed_value=(
            str(fields["proposed_value"])
            if fields.get("proposed_value") is not None
            else None
        ),
    )
