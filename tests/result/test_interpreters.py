from __future__ import annotations

from typing import Any

import pytest

from gonexar import (
    CarRegulatoryResult,
    InterpretationError,
    Interpreter,
    Interpreters,
    OperationResult,
)
from tests.car_fixtures import CONSERVATION_UNIT, EMBARGO, INDIGENOUS_LAND


def interpret(value: Any) -> CarRegulatoryResult:
    result = OperationResult("CAR_REGULATORY_ASSESSMENT", value, {})
    return result.interpret(Interpreters.CAR_REGULATORY_ASSESSMENT)


def test_reads_each_match_in_the_order_the_api_sent() -> None:
    result = interpret({"matches": [CONSERVATION_UNIT, EMBARGO, INDIGENOUS_LAND]})

    assert result.match_count == 3
    assert [match.resource.type for match in result.matches] == [
        "CONSERVATION_UNITY_BR",
        "EMBARGOS_ICMBIO",
        "INDIGENOUS_LANDS_BR",
    ]
    embargo = result.matches[1]
    assert (embargo.relation, embargo.area_ha, embargo.percent) == ("INTERSECTING", 12.5, 16.3)


def test_no_incidence_is_an_empty_result() -> None:
    assert interpret({"matches": []}).matches == ()


@pytest.mark.parametrize(
    ("record", "view"),
    [
        (CONSERVATION_UNIT, "as_conservation_unit"),
        (EMBARGO, "as_embargo"),
        (INDIGENOUS_LAND, "as_indigenous_land"),
    ],
)
def test_typed_view_carries_every_field_of_its_own_resource_only(
    record: dict[str, Any], view: str
) -> None:
    [match] = interpret({"matches": [record]}).matches
    expected = {key: value for key, value in record.items() if key not in ("resource", "analysis")}
    assert match.resource.fields == expected

    typed = getattr(match.resource, view)()
    # The view's names are the API's in snake_case, in the same order.
    assert list(vars(typed).values()) == list(expected.values())
    assert [name.replace("_", "") for name in vars(typed)] == [key.lower() for key in expected]

    views = {"as_conservation_unit", "as_embargo", "as_indigenous_land"} - {view}
    assert all(getattr(match.resource, other)() is None for other in views)


def test_null_missing_and_new_fields_do_not_break_the_reading() -> None:
    record = {
        "resource": "INDIGENOUS_LANDS_BR",
        "terraiNom": None,
        "superficie": "mistyped",
        "newField": 1,
        "analysis": {"relation": "INTERSECTING", "areaHa": 1.0, "percent": 2.0, "new": True},
    }
    [match] = interpret({"matches": [record]}).matches
    land = match.resource.as_indigenous_land()
    assert land is not None
    assert land.terrai_nom is None
    assert land.superficie is None
    assert land.terrai_cod is None
    assert match.resource.fields["newField"] == 1


def test_number_too_large_for_a_float_reads_as_missing() -> None:
    [match] = interpret({"matches": [{**CONSERVATION_UNIT, "haTotal": 10**400}]}).matches
    unit = match.resource.as_conservation_unit()
    assert unit is not None
    assert unit.ha_total is None

    analysis = {**CONSERVATION_UNIT["analysis"], "areaHa": 10**400}
    with pytest.raises(InterpretationError, match="needs"):
        interpret({"matches": [{**CONSERVATION_UNIT, "analysis": analysis}]})


def test_resource_the_sdk_does_not_know_stays_readable_in_fields() -> None:
    record = {**EMBARGO, "resource": "NEW_RESOURCE"}
    [match] = interpret({"matches": [record]}).matches
    assert match.resource.type == "NEW_RESOURCE"
    assert match.resource.as_embargo() is None
    assert match.resource.fields["numeroEmb"] == "000005"


@pytest.mark.parametrize(
    ("value", "message"),
    [
        (None, "no matches list"),
        ({}, "no matches list"),
        ({"matches": ["x"]}, "match 0 is not an object"),
        ({"matches": [{"analysis": {}}]}, "no resource"),
        ({"matches": [{"resource": "X"}]}, "no analysis"),
        ({"matches": [{"resource": "X", "analysis": {"relation": "INTERSECTING"}}]}, "needs"),
    ],
)
def test_unexpected_shapes_are_refused(value: Any, message: str) -> None:
    with pytest.raises(InterpretationError, match=message):
        interpret(value)


def test_interpreter_of_another_operation_is_refused() -> None:
    result = OperationResult("OTHER", {"matches": []}, {})
    with pytest.raises(InterpretationError, match="cannot read a OTHER result"):
        result.interpret(Interpreters.CAR_REGULATORY_ASSESSMENT)


def test_client_can_write_its_own_interpreter() -> None:
    class Count(Interpreter[int]):
        operation = "OTHER"

        def interpret(self, result: OperationResult) -> int:
            return len(result.value)

    assert OperationResult("OTHER", [1, 2], {}).interpret(Count()) == 2


@pytest.mark.parametrize("number", [float("inf"), float("-inf"), float("nan")])
def test_a_measurement_that_is_not_finite_is_not_a_measurement(number: float) -> None:
    analysis = {**CONSERVATION_UNIT["analysis"], "areaHa": number}
    with pytest.raises(InterpretationError):
        interpret({"matches": [{**CONSERVATION_UNIT, "analysis": analysis}]})

    [match] = interpret({"matches": [{**CONSERVATION_UNIT, "haTotal": number}]}).matches
    unit = match.resource.as_conservation_unit()
    assert unit is not None
    assert unit.ha_total is None
