# Guia de integração do SDK Python do Gonexar

O SDK facilita a integração da sua aplicação Python com a API do Gonexar. Este guia usa a primeira análise disponível, a `CAR_REGULATORY_ASSESSMENT`: a aplicação envia o polígono de um imóvel rural e recebe cada unidade de conservação, embargo do ICMBio e terra indígena que ele toca, com a área sobreposta em hectares e o percentual do imóvel.

**A análise é um apoio à decisão.** Ela mostra os registros encontrados, mas não aprova nem reprova um imóvel. A decisão, e a responsabilidade por ela, é sempre do cliente.

Este guia vale para a versão 0.1.1, que é beta: uma versão `0.x` nova pode mudar a API pública. As análises de ponto e de rota entram na próxima versão e estão em [Análises](analises.md#análises-de-ponto-e-de-rota).

## Antes de começar

- **Python 3.10 ou mais novo.** A única dependência direta do SDK é o `httpx`.
- **Uma API key do Gonexar**, com um plano que permita a `CAR_REGULATORY_ASSESSMENT`. Cada análise bem-sucedida conta no contrato do dono da chave.
- **Saída HTTPS para `api.gonexar.com`** no servidor em que a aplicação roda.
- **O polígono do imóvel em WGS 84** (EPSG:4326), em graus. Converta antes se ele estiver em outro sistema de coordenadas.

Use o SDK no servidor, nunca em um programa entregue ao usuário final, porque quem tem o programa consegue extrair a chave.

### Quem faz o quê

| O SDK faz | A sua aplicação faz |
| --- | --- |
| Monta e envia a requisição | Decide quando consultar e qual imóvel |
| Transforma a resposta em objetos tipados | Grava o resultado e o apresenta a quem decide |
| Transforma cada falha em uma exceção própria | Decide se tenta de novo e o que mostrar |

O SDK não repete chamadas nem guarda resultados. A referência completa está em [Configuração](configuracao.md), [Análises](analises.md) e [Erros](erros.md).

## Instalar e fazer a primeira análise

### 1. Instale o pacote

Instale o `gonexar` no ambiente virtual da sua aplicação:

```bash
python -m pip install gonexar==0.1.1
```

Fixe a versão também no `requirements.txt` ou no `pyproject.toml`, para que o deploy instale sempre a mesma.

### 2. Defina a chave

Guarde a chave em uma variável de ambiente ou em um cofre de segredos, nunca no código-fonte.

Linux e macOS:

```bash
export GONEXAR_API_KEY="sua-chave"
```

Windows (PowerShell):

```powershell
$env:GONEXAR_API_KEY="sua-chave"
```

### 3. Rode uma análise

Salve como `primeira_analise.py` e execute com `python primeira_analise.py`:

```python
import os

from gonexar import (
    AnalysisRequest,
    Gonexar,
    GonexarConfig,
    Interpreters,
    OperationNames,
    Operations,
    Point,
    Polygon,
)

Gonexar.initialize(GonexarConfig(api_key=os.environ["GONEXAR_API_KEY"]))

# Uma área dentro do Parque Nacional do Jaú (AM)
imovel = Polygon(
    [
        Point(latitude=-2.30, longitude=-63.05),
        Point(latitude=-2.30, longitude=-63.04),
        Point(latitude=-2.29, longitude=-63.04),
        Point(latitude=-2.29, longitude=-63.05),
    ]
)

result = Gonexar.analyze(AnalysisRequest(Operations.car_regulatory_assessment(imovel)))

car = result.result_of(OperationNames.CAR_REGULATORY_ASSESSMENT)
if car is not None:
    for match in car.interpret(Interpreters.CAR_REGULATORY_ASSESSMENT).matches:
        print(f"{match.resource.type}: {match.area_ha:.2f} ha ({match.percent:.2f}% do imóvel)")
```

A saída deve trazer uma linha `CONSERVATION_UNITY_BR` com cerca de 123 ha e 100% do imóvel. Se aparecer um erro, veja a seção [Tratar falhas](#tratar-falhas).

## Incorporar na aplicação

Concentre o uso do SDK em um módulo seu. O resto da aplicação conhece só os seus tipos, e uma versão nova do SDK afeta um arquivo.

### O módulo de avaliação

Este é o `regulatorio.py`, usado em todos os exemplos seguintes:

```python
from dataclasses import dataclass

from gonexar import (
    AnalysisRequest,
    Gonexar,
    InterpretationError,
    Interpreters,
    MultiPolygon,
    OperationNames,
    Operations,
    Polygon,
)


@dataclass(frozen=True)
class Incidencia:
    base: str
    nome: str | None
    codigo: str | None
    area_ha: float
    percentual: float


@dataclass(frozen=True)
class Avaliacao:
    request_id: str | None
    incidencias: list[Incidencia]
    resposta: dict


def avaliar_imovel(imovel: Polygon | MultiPolygon, referencia: str) -> Avaliacao:
    """Consulta o Gonexar uma vez. `referencia` identifica a chamada, por exemplo "proposta-42"."""
    request = AnalysisRequest(Operations.car_regulatory_assessment(imovel))
    result = Gonexar.analyze(request, client_request_id=referencia)

    car = result.result_of(OperationNames.CAR_REGULATORY_ASSESSMENT)
    if car is None:
        raise InterpretationError("A resposta não traz a CAR_REGULATORY_ASSESSMENT.")
    matches = car.interpret(Interpreters.CAR_REGULATORY_ASSESSMENT).matches
    return Avaliacao(result.request_id, [_incidencia(match) for match in matches], car.value)


def _incidencia(match) -> Incidencia:
    nome = codigo = None
    if unidade := match.resource.as_conservation_unit():
        nome, codigo = unidade.nome_uc, unidade.cd_cnuc
    elif embargo := match.resource.as_embargo():
        nome, codigo = embargo.nome_uc, embargo.numero_emb
    elif terra := match.resource.as_indigenous_land():
        nome = terra.terrai_nom
        codigo = str(terra.terrai_cod) if terra.terrai_cod is not None else None
    return Incidencia(match.resource.type, nome, codigo, match.area_ha, match.percent)
```

A `referencia` vai no header `X-Client-Request-Id` e serve para achar a chamada nos seus logs. Ela aceita de 1 a 128 caracteres ASCII, sem espaços nem acentos.

### Onde inicializar

Chame `Gonexar.initialize` uma vez por processo, quando a aplicação inicia. Ele não chama a API, então uma chave inválida só aparece na primeira análise.

| Aplicação | Onde chamar `initialize` |
| --- | --- |
| Script ou job | No começo do programa |
| FastAPI | No `lifespan` |
| Django | No `ready()` do `AppConfig` |
| Celery | No sinal `worker_process_init` |
| gunicorn com `--preload` | No hook `post_fork` |

Em servidores que criam processos com `fork`, inicialize dentro de cada processo filho. Depois disso, `Gonexar` pode ser usado por várias threads ao mesmo tempo.

### FastAPI

```python
import os
from contextlib import asynccontextmanager
from dataclasses import asdict

from fastapi import FastAPI, HTTPException
from gonexar import Gonexar, GonexarConfig, GonexarError, InvalidRequestError

from geometria import do_geojson
from regulatorio import avaliar_imovel


@asynccontextmanager
async def lifespan(app: FastAPI):
    Gonexar.initialize(GonexarConfig(api_key=os.environ["GONEXAR_API_KEY"]))
    yield


app = FastAPI(lifespan=lifespan)


@app.post("/imoveis/{imovel_id}/avaliacao")
def avaliar(imovel_id: int, geometry: dict):
    try:
        imovel = do_geojson(geometry)
    except (KeyError, TypeError, ValueError) as error:
        raise HTTPException(422, "Geometria do imóvel inválida.") from error
    try:
        return asdict(avaliar_imovel(imovel, referencia=f"imovel-{imovel_id}"))
    except InvalidRequestError as error:
        raise HTTPException(422, "O Gonexar recusou a geometria do imóvel.") from error
    except GonexarError as error:
        raise HTTPException(503, "Avaliação indisponível no momento.") from error
```

O módulo `geometria` está na seção [Enviar o imóvel](#enviar-o-imóvel). A rota usa `def`, e não `async def`, porque `analyze` bloqueia a thread. Em código assíncrono, chame:

```python
avaliacao = await asyncio.to_thread(avaliar_imovel, imovel, "proposta-42")
```

### Celery

```python
import os

from celery import Celery
from celery.signals import worker_process_init
from gonexar import Gonexar, GonexarConfig

app = Celery("tarefas")


@worker_process_init.connect
def iniciar_gonexar(**_):
    Gonexar.initialize(GonexarConfig(api_key=os.environ["GONEXAR_API_KEY"]))
```

Uma fila é a melhor escolha quando o usuário não precisa da resposta na mesma tela: a análise não prende a requisição web, e uma falha temporária pode ser repetida depois.

## Enviar o imóvel

O imóvel é um `Polygon` ou um `MultiPolygon`. O SDK fecha sozinho um anel cujo último ponto não repete o primeiro.

| Situação | Como montar |
| --- | --- |
| Imóvel em uma parte | `Polygon(pontos)` |
| Imóvel com áreas internas excluídas | `Polygon(externo, holes=[interno])` |
| Imóvel em partes separadas | `MultiPolygon([parte1, parte2])` |

### A partir de GeoJSON

Este é o `geometria.py`. No GeoJSON, a longitude vem antes da latitude; trocar as duas é o erro mais comum.

```python
from gonexar import MultiPolygon, Point, Polygon


def do_geojson(geometry: dict) -> Polygon | MultiPolygon:
    if geometry["type"] == "Polygon":
        return _poligono(geometry["coordinates"])
    if geometry["type"] == "MultiPolygon":
        return MultiPolygon([_poligono(aneis) for aneis in geometry["coordinates"]])
    raise ValueError(f"O imóvel deve ser Polygon ou MultiPolygon, veio {geometry['type']}.")


def _poligono(aneis: list) -> Polygon:
    # No GeoJSON, a longitude vem primeiro.
    externo, *internos = [
        [Point(latitude=lat, longitude=lon) for lon, lat, *_ in anel] for anel in aneis
    ]
    return Polygon(externo, internos)
```

### A partir de WKT, shapefile ou PostGIS

Se a sua aplicação já usa Shapely, converta com a mesma função:

```python
from shapely import from_wkt
from shapely.geometry import mapping

imovel = do_geojson(mapping(from_wkt(wkt)))
```

O mesmo vale para geometrias lidas com GeoPandas, que são objetos Shapely.

## Ler e guardar o resultado

Cada `match` é um registro que o imóvel toca. A interseção é exata: um registro vizinho que o polígono não toca não aparece.

| Campo do match | O que é |
| --- | --- |
| `relation` | Sempre `INTERSECTING` |
| `area_ha` | Área da interseção, em hectares |
| `percent` | Quanto essa área representa do imóvel, de 0 a 100 |
| `resource` | O registro encontrado: `type`, `fields` e as visões tipadas |

A visão tipada depende da base de onde o registro veio:

| `resource.type` | Base | Visão tipada | Campos principais |
| --- | --- | --- | --- |
| `CONSERVATION_UNITY_BR` | Unidades de conservação | `as_conservation_unit()` | `nome_uc`, `cd_cnuc`, `situacao`, `uf` |
| `EMBARGOS_ICMBIO` | Embargos do ICMBio | `as_embargo()` | `numero_emb`, `data`, `processo`, `municipio` |
| `INDIGENOUS_LANDS_BR` | Terras indígenas | `as_indigenous_land()` | `terrai_nom`, `etnia_nome`, `fase_ti`, `uf_sigla` |

Qualquer campo das visões pode vir `None`. As datas são textos, como a API as envia. `resource.fields` traz todos os campos do registro.

### Cuidados ao usar o resultado

- **Não some os percentuais.** Registros diferentes podem cobrir a mesma área do imóvel.
- **Lista vazia quer dizer que nenhuma das três bases foi tocada.** Outras restrições, como embargos do IBAMA, não são consultadas.
- **Um registro não é uma reprovação.** Apresente as incidências a uma pessoa responsável, que decide com base nelas e em outras informações. Não use o resultado para aprovar ou recusar automaticamente.
- **Aceite um `resource.type` desconhecido.** A API pode passar a consultar outra base; o `regulatorio.py` já o mantém na lista.

### O que gravar

Grave junto à proposta ou ao imóvel:

- a data da consulta e a geometria enviada;
- o `request_id`, que o suporte do Gonexar usa para achar a chamada;
- as incidências, para quem vai decidir;
- a `resposta` completa, para auditoria.

Reaproveite esse resultado enquanto a geometria não mudar e a sua política de validade permitir. Assim você evita pagar duas vezes pela mesma análise.

## Tratar falhas

Toda chamada à API que falha lança um `GonexarError`, com `message`, `error_code` e `http_status`. Só três tipos valem uma nova tentativa automática:

| Exceção | Causa | Nova tentativa? | O que fazer |
| --- | --- | --- | --- |
| `NetworkError` | Sem conexão, tempo esgotado ou falha de TLS | Sim | Tentar de novo, com intervalo |
| `RateLimitedError` | Limite de chamadas atingido (HTTP 429) | Sim | Esperar `retry_after_seconds`, quando vier |
| `ServerError` | Falha na API (HTTP 5xx) | Sim | Tentar de novo, com intervalo |
| `InvalidRequestError` | Requisição recusada, como uma geometria inválida | Não | Corrigir o imóvel |
| `InvalidApiKeyError` | Chave errada, bloqueada ou revogada | Não | Alertar a equipe e trocar a chave |
| `PlanRestrictionError` | O plano está inativo ou não permite a chamada | Não | Alertar o responsável pelo contrato |
| `InterpretationError` | Resposta em formato inesperado | Não | Registrar e verificar se há versão nova do SDK |

Valores errados no seu código não são `GonexarError`: uma coordenada fora do intervalo ou uma `referencia` com espaço lança `ValueError`, antes de qualquer chamada.

### Novas tentativas

```python
import time

from gonexar import NetworkError, RateLimitedError, ServerError

from regulatorio import Avaliacao, avaliar_imovel


def avaliar_com_novas_tentativas(imovel, referencia: str, tentativas: int = 3) -> Avaliacao:
    for tentativa in range(1, tentativas + 1):
        try:
            return avaliar_imovel(imovel, referencia)
        except (NetworkError, RateLimitedError, ServerError) as error:
            if tentativa == tentativas:
                raise
            espera = getattr(error, "retry_after_seconds", None) or 2**tentativa
            time.sleep(espera)
    raise ValueError("tentativas deve ser pelo menos 1.")
```

Um tempo esgotado não garante que a API deixou de processar a chamada. Por isso, uma nova tentativa pode contar como outra análise no contrato. Mantenha poucas tentativas.

Dentro de uma requisição web, faça uma tentativa só e deixe as outras para uma fila.

### Tempo de espera

O padrão é de 15 segundos para cada etapa de rede (conectar, enviar e receber), e não para a soma delas. Para mudar:

```python
Gonexar.initialize(GonexarConfig(api_key=chave, timeout_seconds=30.0))
```

### Muitos imóveis de uma vez

Envie poucas chamadas simultâneas e aumente aos poucos, observando o `RateLimitedError`:

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

from gonexar import GonexarError, InvalidApiKeyError, PlanRestrictionError

from tentativas import avaliar_com_novas_tentativas


def avaliar_lote(imoveis: dict, simultaneas: int = 4):
    """`imoveis` associa a referência de cada imóvel à geometria dele."""
    with ThreadPoolExecutor(max_workers=simultaneas) as pool:
        chamadas = {
            pool.submit(avaliar_com_novas_tentativas, imovel, referencia): referencia
            for referencia, imovel in imoveis.items()
        }
        for chamada in as_completed(chamadas):
            try:
                yield chamadas[chamada], chamada.result(), None
            except (InvalidApiKeyError, PlanRestrictionError):
                pool.shutdown(cancel_futures=True)  # as próximas falhariam igual
                raise
            except GonexarError as error:
                yield chamadas[chamada], None, error
```

A função entrega a referência, a avaliação e o erro de cada imóvel assim que ele termina. Grave cada resultado na hora, para não repetir as análises prontas se o lote parar no meio. O módulo `tentativas` é o exemplo anterior.

## Testar sem chamar a API

Nos testes automáticos, substitua `Gonexar.analyze`. Assim eles rodam sem chave, sem rede e sem consumir o contrato:

```python
from unittest.mock import patch

import pytest
from gonexar import AnalysisResult, Gonexar, NetworkError, OperationResult, Point, Polygon

from regulatorio import avaliar_imovel

IMOVEL = Polygon([Point(-23.55, -46.64), Point(-23.55, -46.63), Point(-23.54, -46.63)])


def resposta(*matches: dict) -> AnalysisResult:
    operacao = OperationResult("CAR_REGULATORY_ASSESSMENT", {"matches": list(matches)}, {})
    return AnalysisResult("req-1", None, [operacao])


def test_imovel_com_embargo():
    embargo = {
        "resource": "EMBARGOS_ICMBIO",
        "numeroEmb": "000005",
        "nomeUc": "FLONA do Bom Futuro",
        "analysis": {"relation": "INTERSECTING", "areaHa": 12.5, "percent": 16.3},
    }
    with patch.object(Gonexar, "analyze", return_value=resposta(embargo)):
        avaliacao = avaliar_imovel(IMOVEL, "teste")
    assert avaliacao.incidencias[0].codigo == "000005"
    assert avaliacao.incidencias[0].percentual == 16.3


def test_imovel_sem_incidencia():
    with patch.object(Gonexar, "analyze", return_value=resposta()):
        assert avaliar_imovel(IMOVEL, "teste").incidencias == []


def test_falha_de_rede_chega_a_quem_chamou():
    with patch.object(Gonexar, "analyze", side_effect=NetworkError("sem rede")):
        with pytest.raises(NetworkError):
            avaliar_imovel(IMOVEL, "teste")
```

Antes de publicar, rode também algumas análises reais com imóveis que a sua equipe já conhece.

## Registrar e depurar

Para ver o tráfego do SDK, escolha um nível e habilite o `INFO` no seu log:

```python
import logging

from gonexar import Gonexar, GonexarConfig, HttpLogLevel

logging.basicConfig(level=logging.INFO)
Gonexar.initialize(GonexarConfig(api_key=chave, http_log_level=HttpLogLevel.BASIC))
```

| Nível | O que registra |
| --- | --- |
| `NONE` | Nada. É o padrão. |
| `BASIC` | Endereço e status de cada chamada |
| `HEADERS` | O mesmo, mais os headers |
| `BODY` | O mesmo, mais as coordenadas enviadas e as respostas |

A chave sai sempre mascarada. Evite `BODY` em produção, porque ele grava os dados do imóvel.

Ao falar com o suporte do Gonexar, informe o `request_id`. Se a chamada falhou, informe o horário, a `referencia`, o `error_code` e o `http_status`.

## Antes de ir para produção

- [ ] A chave está em um cofre de segredos ou variável de ambiente, e é diferente da usada em desenvolvimento.
- [ ] A versão do `gonexar` está fixada no deploy.
- [ ] `Gonexar.initialize` roda uma vez em cada processo.
- [ ] As coordenadas estão em WGS 84, com latitude e longitude na ordem certa.
- [ ] As novas tentativas cobrem só `NetworkError`, `RateLimitedError` e `ServerError`.
- [ ] `InvalidApiKeyError` e `PlanRestrictionError` geram um alerta para a equipe.
- [ ] O resultado é gravado com a data, a geometria e o `request_id`.
- [ ] Uma pessoa responsável vê as incidências e toma a decisão, inclusive quando a análise estiver indisponível.
- [ ] O consumo previsto cabe no plano contratado.

Para trocar a chave, gere a nova, atualize o segredo, reinicie a aplicação e só então revogue a antiga.
