from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from gonexar._internal.json_read import opt_float, opt_int, opt_object, opt_str, str_map
from gonexar.request.names import ResourceTypes


@dataclass(frozen=True)
class Resource:
    """The record a match is about.

    ``fields`` holds the whole record as the API sent it; the ``as_...`` methods read it into
    typed views.
    """

    type: str
    """The resource the record came from (see :class:`~gonexar.request.ResourceTypes`).

    CAR_REGULATORY_ASSESSMENT names it. The location and route analyses do not, so the SDK
    recognizes it by the record's fields, and it is ``UNKNOWN`` when it cannot.
    """

    fields: Mapping[str, Any]

    resource_id: str | None = None
    """The record's stable id. CAR_REGULATORY_ASSESSMENT does not send it."""

    measurements: Mapping[str, Measurement] = field(default_factory=dict)
    """The enrichments computed for this record, by name (``AREA``, ``PERIMETER``)."""

    @property
    def title(self) -> str | None:
        """The record's name, when the analysis sends one."""
        return opt_str(self.fields, "title")

    def as_area(self) -> Area | None:
        """This record as an area, or None if it is another kind of resource."""
        if self.type != ResourceTypes.AREA:
            return None
        return Area(
            title=self.title,
            abstract_text=opt_str(self.fields, "abstractText"),
            labels=str_map(self.fields, "labels"),
            classification=opt_str(self.fields, "classification"),
            ownership=opt_str(self.fields, "ownership"),
            access_level=opt_str(self.fields, "accessLevel"),
            risk_level=opt_str(self.fields, "riskLevel"),
            polygon=opt_object(self.fields, "polygon"),
            metadata=opt_object(self.fields, "metadata"),
        )

    def as_prison(self) -> Prison | None:
        """This record as a prison, or None if it is another kind of resource."""
        if self.type != ResourceTypes.PRISON:
            return None
        return Prison(
            title=self.title,
            abstract_text=opt_str(self.fields, "abstractText"),
            labels=str_map(self.fields, "labels"),
            official_code=opt_str(self.fields, "officialCode"),
            establishment_type=opt_str(self.fields, "establishmentType"),
            target_sex=opt_str(self.fields, "targetSex"),
            polygon=opt_object(self.fields, "polygon"),
            metadata=opt_object(self.fields, "metadata"),
        )

    def as_conservation_unit(self) -> ConservationUnit | None:
        """This record as a conservation unit, or None if it is another kind of resource."""
        if self.type != ResourceTypes.CONSERVATION_UNITY_BR:
            return None
        return ConservationUnit(
            uc_id=opt_int(self.fields, "ucId"),
            nome_uc=opt_str(self.fields, "nomeUc"),
            cd_cnuc=opt_str(self.fields, "cdCnuc"),
            situacao=opt_str(self.fields, "situacao"),
            uf=opt_str(self.fields, "uf"),
            cria_ano=opt_str(self.fields, "criaAno"),
            cria_ato=opt_str(self.fields, "criaAto"),
            ha_total=opt_float(self.fields, "haTotal"),
            matlantica=opt_float(self.fields, "matlantica"),
            docleg_id=opt_int(self.fields, "doclegId"),
            dt_cert_og=opt_str(self.fields, "dtCertOg"),
        )

    def as_embargo(self) -> Embargo | None:
        """This record as an ICMBio embargo, or None if it is another kind of resource."""
        if self.type != ResourceTypes.EMBARGOS_ICMBIO:
            return None
        return Embargo(
            numero_emb=opt_str(self.fields, "numeroEmb"),
            numero_ai=opt_str(self.fields, "numeroAi"),
            nome_uc=opt_str(self.fields, "nomeUc"),
            cnuc=opt_str(self.fields, "cnuc"),
            tipo_infra=opt_str(self.fields, "tipoInfra"),
            desc_inf1=opt_str(self.fields, "descInf1"),
            desc_san1=opt_str(self.fields, "descSan1"),
            processo=opt_str(self.fields, "processo"),
            data=opt_str(self.fields, "data"),
            municipio=opt_str(self.fields, "municipio"),
            uf=opt_str(self.fields, "uf"),
            origem=opt_str(self.fields, "origem"),
        )

    def as_indigenous_land(self) -> IndigenousLand | None:
        """This record as an indigenous land, or None if it is another kind of resource."""
        if self.type != ResourceTypes.INDIGENOUS_LANDS_BR:
            return None
        return IndigenousLand(
            terrai_cod=opt_int(self.fields, "terraiCod"),
            terrai_nom=opt_str(self.fields, "terraiNom"),
            etnia_nome=opt_str(self.fields, "etniaNome"),
            fase_ti=opt_str(self.fields, "faseTi"),
            modalidade=opt_str(self.fields, "modalidade"),
            faixa_fron=opt_str(self.fields, "faixaFron"),
            municipio=opt_str(self.fields, "municipio"),
            uf_sigla=opt_str(self.fields, "ufSigla"),
            superficie=opt_float(self.fields, "superficie"),
            data_atual=opt_str(self.fields, "dataAtual"),
            cr=opt_str(self.fields, "cr"),
        )

    def as_sigef_parcel(self) -> SigefParcel | None:
        """This record as a SIGEF parcel, or None if it is another kind of resource."""
        if self.type != ResourceTypes.SIGEF:
            return None
        return SigefParcel(
            status=opt_str(self.fields, "status"),
            rt=opt_str(self.fields, "rt"),
            data_aprov=opt_str(self.fields, "dataAprov"),
            data_submi=opt_str(self.fields, "dataSubmi"),
            parcela_co=opt_str(self.fields, "parcelaCo"),
            situacao_i=opt_str(self.fields, "situacaoI"),
            registro_c=opt_str(self.fields, "registroC"),
            registro_m=opt_str(self.fields, "registroM"),
            data_regis=opt_str(self.fields, "dataRegis"),
            transcrica=opt_str(self.fields, "transcrica"),
            natureza=opt_str(self.fields, "natureza"),
            codigo_imo=opt_str(self.fields, "codigoImo"),
            municipio=opt_int(self.fields, "municipio"),
            uf_id=opt_int(self.fields, "ufId"),
            area_hecta=opt_float(self.fields, "areaHecta"),
            nome_area=opt_str(self.fields, "nomeArea"),
            tipo_envio=opt_str(self.fields, "tipoEnvio"),
        )


@dataclass(frozen=True)
class Measurement:
    """A measured value of a record, such as its area."""

    value: float
    unit: str | None
    """The unit of ``value`` (see :class:`~gonexar.request.MeasurementUnits`)."""


# The views keep the source's own field names, only in snake_case: they are the names in the
# official registries and in the API documentation. Dates are the API's strings.


@dataclass(frozen=True)
class ConservationUnit:
    """A Brazilian conservation unit (``CONSERVATION_UNITY_BR``)."""

    uc_id: int | None
    nome_uc: str | None
    cd_cnuc: str | None
    situacao: str | None
    uf: str | None
    cria_ano: str | None
    cria_ato: str | None
    ha_total: float | None
    matlantica: float | None
    docleg_id: int | None
    dt_cert_og: str | None


@dataclass(frozen=True)
class Embargo:
    """An ICMBio environmental embargo (``EMBARGOS_ICMBIO``)."""

    numero_emb: str | None
    numero_ai: str | None
    nome_uc: str | None
    cnuc: str | None
    tipo_infra: str | None
    desc_inf1: str | None
    desc_san1: str | None
    processo: str | None
    data: str | None
    municipio: str | None
    uf: str | None
    origem: str | None


@dataclass(frozen=True)
class IndigenousLand:
    """A Brazilian indigenous land (``INDIGENOUS_LANDS_BR``)."""

    terrai_cod: int | None
    terrai_nom: str | None
    etnia_nome: str | None
    fase_ti: str | None
    modalidade: str | None
    faixa_fron: str | None
    municipio: str | None
    uf_sigla: str | None
    superficie: float | None
    data_atual: str | None
    cr: str | None


@dataclass(frozen=True)
class SigefParcel:
    """A parcel certified in INCRA's SIGEF (``SIGEF``)."""

    status: str | None
    rt: str | None
    data_aprov: str | None
    data_submi: str | None
    parcela_co: str | None
    situacao_i: str | None
    registro_c: str | None
    registro_m: str | None
    data_regis: str | None
    transcrica: str | None
    natureza: str | None
    codigo_imo: str | None
    municipio: int | None
    uf_id: int | None
    area_hecta: float | None
    nome_area: str | None
    tipo_envio: str | None


@dataclass(frozen=True)
class Area:
    """A classified area (``AREA``). Enumerated fields are the API's strings (``MILITARY``...).

    ``polygon`` (GeoJSON) and ``metadata`` come only when the request's configuration asked for
    them.
    """

    title: str | None
    abstract_text: str | None
    labels: Mapping[str, str]
    classification: str | None
    ownership: str | None
    access_level: str | None
    risk_level: str | None
    polygon: Mapping[str, Any] | None
    metadata: Mapping[str, Any] | None


@dataclass(frozen=True)
class Prison:
    """A prison (``PRISON``). Enumerated fields are the API's strings (``CLOSED_REGIME``...).

    ``polygon`` (GeoJSON) and ``metadata`` come only when the request's configuration asked for
    them.
    """

    title: str | None
    abstract_text: str | None
    labels: Mapping[str, str]
    official_code: str | None
    establishment_type: str | None
    target_sex: str | None
    polygon: Mapping[str, Any] | None
    metadata: Mapping[str, Any] | None
