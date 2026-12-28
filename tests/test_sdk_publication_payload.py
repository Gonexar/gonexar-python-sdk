from __future__ import annotations

import copy
import importlib.util
import json
import pathlib
from types import ModuleType
from typing import Any

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/ci/sdk_publication_payload.py"
SHA = "496308e9b457a8ea9e9b09f6b2490ea7021dd59b"

if not SCRIPT.exists():  # o sdist traz os testes, mas não os scripts da CI
    pytest.skip("needs the repository", allow_module_level=True)


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("sdk_publication_payload", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


script = load_script()
PAGE: dict[str, Any] = json.loads((ROOT / "publication/sdk-page.json").read_text(encoding="utf-8"))
CLASSIFIERS: list[str] = script.read_classifiers((ROOT / "pyproject.toml").read_text("utf-8"))


def build(page: dict[str, Any] = PAGE, published_at: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = script.build(page, CLASSIFIERS, "0.1.1", SHA, published_at)
    return payload


def test_release_payload_points_to_the_published_package() -> None:
    payload = build(published_at="2026-12-28T00:40:00Z")
    assert payload["sdk"]["id"] == "gonexar-python-sdk"
    assert payload["sdk"]["platform"] == "python"
    assert payload["publication"]["dependency"] == "pip install gonexar==0.1.1"
    assert payload["publication"]["repository"] == "PYPI"
    assert payload["release"] == {
        "version": "0.1.1",
        "channel": "BETA",
        "tag": "v0.1.1",
        "commit": SHA,
        "publishedAt": "2026-12-28T00:40:00Z",
        "releaseUrl": "https://pypi.org/project/gonexar/0.1.1/",
    }
    assert payload["compatibility"]["python"] == {"minVersion": "3.10", "maxTestedVersion": "3.14"}


def test_dry_run_claims_no_publication() -> None:
    payload = build()
    assert payload["publication"]["repository"] == "LOCAL"
    assert payload["release"]["tag"] is None
    assert payload["release"]["publishedAt"] is None
    assert payload["release"]["releaseUrl"] is None


def test_capability_describes_the_code() -> None:
    capabilities = {c["implementation"]["method"]: c for c in build()["capabilities"]}
    assert capabilities.keys() == PAGE["capabilities"].keys()
    capability = capabilities["car_regulatory_assessment"]
    assert capability["implementation"] == {
        "class": "gonexar.Operations",
        "method": "car_regulatory_assessment",
        "signature": "car_regulatory_assessment(geometry: Polygon | MultiPolygon) -> Operation",
    }
    [parameter] = capability["parameters"]
    assert parameter["type"] == "Polygon | MultiPolygon"
    assert parameter["required"] is True
    assert parameter["nullable"] is False

    parameters = {p["name"]: p for p in capabilities["route_intersects"]["parameters"]}
    assert parameters["radius_detection"]["required"] is True
    assert parameters["configuration"]["required"] is False
    assert parameters["configuration"]["nullable"] is True


def test_texts_that_do_not_match_the_code_are_all_reported() -> None:
    page = copy.deepcopy(PAGE)
    text = page["capabilities"]["car_regulatory_assessment"]
    text["parameters"]["radius"] = {"en": "Radius"}
    text["name"] = "UNKNOWN"
    page["capabilities"]["removed"] = copy.deepcopy(text)
    with pytest.raises(ValueError) as error:
        build(page)
    assert len(error.value.args[0]) == 3

    page["capabilities"] = {}
    with pytest.raises(ValueError, match=r"no texts for Operations\.car_regulatory_assessment"):
        build(page)


def test_every_text_exists_in_both_languages() -> None:
    messages = PAGE["localization"]["messages"]
    assert messages["pt-BR"].keys() == messages["en"].keys()
    for text in PAGE["capabilities"].values():
        for entry in (text["description"], text["returns"], *text["parameters"].values()):
            assert entry.keys() == {"pt-BR", "en"}
