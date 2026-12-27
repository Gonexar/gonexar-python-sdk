from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from gonexar._internal.json_read import opt_float, opt_int, opt_str
from gonexar.request.names import ResourceTypes


@dataclass(frozen=True)
class Resource:
    """The record a match is about.

    ``fields`` holds the whole record as the API sent it; :meth:`as_conservation_unit`,
    :meth:`as_embargo` and :meth:`as_indigenous_land` read it into typed views.
    """

    type: str
    """The resource the record came from (see :class:`~gonexar.request.ResourceTypes`)."""

    fields: Mapping[str, Any]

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
