from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any

from app.models import Farm, FarmCrop, FarmerProfile, Scheme, SchemeRule


@dataclass
class EvaluationOutput:
    status: str  # potential_match | needs_information | not_matched | requires_official_verification
    matching_criteria: list[dict[str, Any]]
    failed_criteria: list[dict[str, Any]]
    missing_information: list[dict[str, Any]]
    next_recommended_action: str


def build_farmer_context(farmer: FarmerProfile, farms: list[Farm]) -> dict[str, Any]:
    active_crop_codes: set[str] = set()
    total_farm_acres = 0.0
    soil_types: set[str] = set()
    irrigation_types: set[str] = set()

    for farm in farms:
        total_farm_acres += farm.area_acres or 0.0
        if farm.soil_type:
            soil_types.add(farm.soil_type.lower())
        if farm.irrigation_type:
            irrigation_types.add(farm.irrigation_type.lower())
        for fc in farm.farm_crops:
            if fc.is_active and fc.crop:
                active_crop_codes.add(fc.crop.code.lower())

    total_land = farmer.total_land_acres if farmer.total_land_acres is not None else (
        total_farm_acres if total_farm_acres > 0 else None
    )

    return {
        "state": farmer.state,
        "district": farmer.district,
        "village": farmer.village,
        "total_land_acres": total_land,
        "farmer_category": farmer.farmer_category,
        "irrigation_access": farmer.irrigation_access,
        "age": farmer.age,
        "gender": farmer.gender,
        "occupation": farmer.occupation,
        "annual_income_inr": farmer.annual_income_inr,
        "farm_count": len(farms),
        "has_active_crops": len(active_crop_codes) > 0,
        "active_crops": sorted(active_crop_codes),
        "soil_types": sorted(soil_types),
        "irrigation_types": sorted(irrigation_types),
    }


def _evaluate_operator(actual: Any, operator: str, expected: Any) -> bool:
    if operator == "eq":
        if isinstance(actual, str) and isinstance(expected, str):
            return actual.strip().lower() == expected.strip().lower()
        return actual == expected
    if operator in ("ne", "neq"):
        if isinstance(actual, str) and isinstance(expected, str):
            return actual.strip().lower() != expected.strip().lower()
        return actual != expected
    if operator == "gt":
        return float(actual) > float(expected)
    if operator == "gte":
        return float(actual) >= float(expected)
    if operator == "lt":
        return float(actual) < float(expected)
    if operator == "lte":
        return float(actual) <= float(expected)
    if operator == "in":
        if isinstance(actual, str) and isinstance(expected, list):
            return actual.strip().lower() in [str(x).strip().lower() for x in expected]
        return actual in expected
    if operator == "contains_any":
        if not isinstance(actual, (list, set, tuple)):
            return False
        actual_set = {str(x).strip().lower() for x in actual}
        expected_set = {str(x).strip().lower() for x in (expected or [])}
        return bool(actual_set & expected_set)
    if operator == "is_true":
        return bool(actual) is True
    if operator == "is_false":
        return bool(actual) is False
    return False


def evaluate_scheme_for_farmer(
    scheme: Scheme,
    rules: list[SchemeRule],
    context: dict[str, Any],
    today: date | None = None,
) -> EvaluationOutput:
    today = today or datetime.now(timezone.utc).date()

    if scheme.verification_status == "expired" or (
        scheme.application_end_date is not None and scheme.application_end_date < today
    ):
        return EvaluationOutput(
            status="not_matched",
            matching_criteria=[],
            failed_criteria=[
                {
                    "field": "application_end_date",
                    "reason": "Scheme application window has expired.",
                }
            ],
            missing_information=[],
            next_recommended_action="This scheme has expired. Check active verified schemes in Yojana Mitra.",
        )

    if scheme.verification_status != "verified" or not scheme.is_active:
        return EvaluationOutput(
            status="requires_official_verification",
            matching_criteria=[],
            failed_criteria=[],
            missing_information=[],
            next_recommended_action=f"Verify current status directly on the official portal: {scheme.official_url}",
        )

    matching: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []

    current_rules = [r for r in rules if r.version_number == scheme.current_version] or rules

    for rule in current_rules:
        actual = context.get(rule.field_path)
        expected = (rule.expected_value or {}).get("value")
        rule_meta = {
            "rule_id": str(rule.id),
            "rule_type": rule.rule_type,
            "field": rule.field_path,
            "operator": rule.operator,
            "expected": expected,
            "description": rule.description_translations,
        }

        if actual is None or (isinstance(actual, str) and actual.strip() == ""):
            if rule.is_mandatory:
                missing.append({**rule_meta, "reason": f"Missing required profile/farm field: {rule.field_path}"})
            continue

        passed = _evaluate_operator(actual, rule.operator, expected)

        if rule.rule_type == "exclusion":
            if passed:
                failed.append({**rule_meta, "actual": actual, "reason": "Matched an exclusion rule."})
            else:
                matching.append({**rule_meta, "actual": actual, "reason": "Did not trigger exclusion rule."})
        else:
            if passed:
                matching.append({**rule_meta, "actual": actual})
            else:
                failed.append({**rule_meta, "actual": actual, "reason": "Did not meet inclusion criterion."})

    if failed:
        return EvaluationOutput(
            status="not_matched",
            matching_criteria=matching,
            failed_criteria=failed,
            missing_information=missing,
            next_recommended_action="Review failed criteria or check other eligible schemes.",
        )

    if missing:
        missing_fields = ", ".join(m["field"] for m in missing)
        return EvaluationOutput(
            status="needs_information",
            matching_criteria=matching,
            failed_criteria=[],
            missing_information=missing,
            next_recommended_action=f"Update your profile/farm details ({missing_fields}) to complete eligibility check.",
        )

    return EvaluationOutput(
        status="potential_match",
        matching_criteria=matching,
        failed_criteria=[],
        missing_information=[],
        next_recommended_action=f"Prepare required documents and apply via official portal: {scheme.official_url}",
    )
