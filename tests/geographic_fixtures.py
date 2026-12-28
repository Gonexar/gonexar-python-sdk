"""Answers of the location and route analyses, in the format the API documentation publishes."""

from __future__ import annotations

from typing import Any

AREA_ID = "3f6a9c1e-2b4d-4e8f-9a7c-5d1e0b2f4a68"
POLYGON: dict[str, Any] = {
    "type": "MultiPolygon",
    "coordinates": [[[[-46.6405, -23.55], [-46.6375, -23.55], [-46.6375, -23.548]]]],
}


def _entity(resource_id: str, title: str, **fields: Any) -> dict[str, Any]:
    return {
        "resourceId": resource_id,
        "labels": {"pt": title},
        "title": title,
        "abstractText": None,
        **fields,
        "polygon": None,
        "metadata": None,
    }


AREA = {
    **_entity(
        AREA_ID,
        "Quartel Central",
        classification="MILITARY",
        ownership="FEDERAL_GOVERNMENT",
        accessLevel="RESTRICTED",
        riskLevel="HIGH",
    ),
    "polygon": POLYGON,
}
PRISON = _entity(
    "1f2e3d4c-5b6a-4789-8a9b-0c1d2e3f4a5b",
    "Penitenciária",
    officialCode="SP-01",
    establishmentType="CLOSED_REGIME",
    targetSex="MALE",
)
CONSERVATION_UNIT = _entity(
    "00000000-0000-4000-8000-000000000001",
    "PARNA do Jaú",
    ucId=1,
    cdCnuc=None,
    nomeUc="PARNA do Jaú",
    grupo="Proteção Integral",
)
EMBARGO = _entity(
    "00000000-0000-4000-8000-000000000002",
    "000005",
    numeroEmb="000005",
    nomeUc="FLONA do Bom Futuro",
    ano="2009",
)
INDIGENOUS_LAND = _entity(
    "00000000-0000-4000-8000-000000000003", "Yanomami", terraiCod=1, terraiNom="Yanomami"
)
SIGEF_FIELDS: dict[str, Any] = {
    "status": "CERTIFICADA",
    "rt": "ABC",
    "dataAprov": "2020-01-02T03:00:00Z",
    "dataSubmi": "2020-01-01T03:00:00Z",
    "parcelaCo": "d1c2",
    "situacaoI": "IMOVEL REGISTRADO",
    "registroC": "1234",
    "registroM": "5678",
    "dataRegis": None,
    "transcrica": None,
    "natureza": "PARTICULAR",
    "codigoImo": "9500",
    "municipio": 3550308,
    "ufId": 35,
    "areaHecta": 12.5,
    "nomeArea": "Fazenda Boa Vista",
    "tipoEnvio": "WEB",
}
SIGEF = _entity("00000000-0000-4000-8000-000000000004", "Fazenda Boa Vista", **SIGEF_FIELDS)


def match(entity: Any, **analysis: Any) -> dict[str, Any]:
    return {"analysis": analysis, "entity": entity}


def value(*matches: Any) -> dict[str, Any]:
    return {"matches": list(matches), "matchCount": len(matches)}
