# Gonexar Python SDK

O SDK facilita a integração da sua aplicação Python com a API de análise geoespacial do Gonexar. Ele cuida da autenticação, monta as requisições, converte as respostas em objetos tipados e transforma cada falha em uma exceção própria.

Análises disponíveis nesta versão **beta**:

- [`CAR_REGULATORY_ASSESSMENT`](https://github.com/Gonexar/gonexar-python-sdk/blob/master/docs/analises.md#car_regulatory_assessment)
- [`LOCATION_INTERSECTS`](https://github.com/Gonexar/gonexar-python-sdk/blob/master/docs/analises.md#location_intersects)
- [`LOCATION_PROXIMITY`](https://github.com/Gonexar/gonexar-python-sdk/blob/master/docs/analises.md#location_proximity)
- [`ROUTE_INTERSECTS`](https://github.com/Gonexar/gonexar-python-sdk/blob/master/docs/analises.md#route_intersects)

O código-fonte e a documentação completa, com exemplos detalhados de cada análise, estão no [repositório do SDK no GitHub](https://github.com/Gonexar/gonexar-python-sdk).

As análises são um **apoio à decisão**: mostram o que foi encontrado e não aprovam nem reprovam nada. A decisão é sempre do cliente.

## Requisitos

- Python 3.10 ou mais novo.
- Uma API key do Gonexar. Toda chamada à API usa essa chave, e cada chamada bem-sucedida conta no contrato do dono dela.

## Instalação

```bash
pip install gonexar
```

Enquanto o SDK for beta, uma versão `0.x` nova pode mudar a API pública. Fixe a versão no seu projeto, por exemplo `gonexar==X.Y.Z`.

## Início rápido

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

# Uma vez, quando a aplicação inicia. Nada é enviado à API aqui.
Gonexar.initialize(GonexarConfig(api_key=os.environ["GONEXAR_API_KEY"]))

imovel = Polygon(
    [
        Point(latitude=-23.55, longitude=-46.64),
        Point(latitude=-23.55, longitude=-46.63),
        Point(latitude=-23.54, longitude=-46.63),
        Point(latitude=-23.54, longitude=-46.64),
    ]
)

result = Gonexar.analyze(AnalysisRequest(Operations.car_regulatory_assessment(imovel)))

car = result.result_of(OperationNames.CAR_REGULATORY_ASSESSMENT)
if car is not None:
    for match in car.interpret(Interpreters.CAR_REGULATORY_ASSESSMENT).matches:
        print(f"{match.resource.type}: {match.area_ha} ha ({match.percent}% do imóvel)")
```

### Ponto e rota

Este exemplo continua o anterior: usa os mesmos imports e a mesma inicialização.

```python
from gonexar import AreaClassifications, AreaSelection, Route

militares = AreaSelection(classifications=[AreaClassifications.MILITARY])
ponto = Point(latitude=-23.5489, longitude=-46.6388)
rota = Route.of([Point(-23.549, -46.642), Point(-23.549, -46.636)])

result = Gonexar.analyze(
    AnalysisRequest(
        Operations.location_proximity(ponto, threshold=500, selection=militares),
        Operations.route_intersects(rota, radius_detection=200, selection=militares),
    )
)

perto = result.result_of(OperationNames.LOCATION_PROXIMITY)
if perto is not None:
    for match in perto.interpret(Interpreters.LOCATION_PROXIMITY).matches:
        print(f"{match.resource.title}: {match.distance_meters} m")

cruzadas = result.result_of(OperationNames.ROUTE_INTERSECTS)
if cruzadas is not None:
    for match in cruzadas.interpret(Interpreters.ROUTE_INTERSECTS).matches:
        if match.intersected:
            print(f"{match.resource.title}: {match.percent_route_inside}% da rota")
        else:
            print(f"{match.resource.title}: passa a {match.distance_meters} m")
```

As distâncias vão de 50 a 500 metros, de 50 em 50.

## Resultado

Cada match traz as medidas da análise e o registro encontrado em `resource`, com uma visão tipada por base:

| `resource.type` | Base | Visão tipada |
|---|---|---|
| `AREA` | Áreas classificadas | `as_area()` |
| `PRISON` | Presídios | `as_prison()` |
| `CONSERVATION_UNITY_BR` | Unidades de conservação | `as_conservation_unit()` |
| `EMBARGOS_ICMBIO` | Embargos do ICMBio | `as_embargo()` |
| `INDIGENOUS_LANDS_BR` | Terras indígenas | `as_indigenous_land()` |
| `SIGEF` | Parcelas certificadas do SIGEF | `as_sigef_parcel()` |

A `CAR_REGULATORY_ASSESSMENT` consulta sempre unidades de conservação, embargos e terras indígenas. Não some os percentuais dela: registros diferentes podem cobrir a mesma área do imóvel.

## Erros

Toda chamada à API que falha lança um `GonexarError`, com `error_code` e `http_status`:

| Exceção | Quando |
|---|---|
| `InvalidApiKeyError` | A API recusou a chave |
| `PlanRestrictionError` | O plano não permite a chamada |
| `InvalidRequestError` | A requisição foi recusada, por exemplo por uma geometria inválida |
| `RateLimitedError` | O limite de chamadas foi atingido; veja `retry_after_seconds` |
| `ServerError` | A API falhou |
| `NetworkError` | Sem conexão, tempo esgotado ou falha de TLS |
| `InterpretationError` | A resposta veio em formato inesperado |

Um valor inválido no seu código, como uma coordenada fora do intervalo, lança `ValueError`, antes de qualquer chamada.

## Documentação

- [Integração](https://github.com/Gonexar/gonexar-python-sdk/blob/master/docs/integracao.md): da instalação à produção, com FastAPI, Celery e GeoJSON
- [Análises](https://github.com/Gonexar/gonexar-python-sdk/blob/master/docs/analises.md): exemplos detalhados de cada análise
- [Configuração](https://github.com/Gonexar/gonexar-python-sdk/blob/master/docs/configuracao.md): a API key, o tempo das chamadas e os logs
- [Erros](https://github.com/Gonexar/gonexar-python-sdk/blob/master/docs/erros.md): cada exceção e como tratar
- [CHANGELOG](https://github.com/Gonexar/gonexar-python-sdk/blob/master/CHANGELOG.md): o que mudou em cada versão

## O que ainda não está no beta

- O monitoramento e os eventos de entrada e saída.

## Licença

[Apache License 2.0](https://github.com/Gonexar/gonexar-python-sdk/blob/master/LICENSE). Mais sobre o Gonexar em [gonexar.com](https://www.gonexar.com).
