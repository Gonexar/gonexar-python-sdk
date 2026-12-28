# Gonexar Python SDK

O SDK facilita a integração da sua aplicação Python com a API de análise geoespacial do Gonexar. Ele cuida da autenticação, monta as requisições, converte as respostas em objetos tipados e transforma cada falha em uma exceção própria.

As análises da API chegam ao SDK aos poucos. Nesta versão **beta**, a primeira disponível é a `CAR_REGULATORY_ASSESSMENT`, que cruza o polígono de um imóvel rural com unidades de conservação, embargos do ICMBio e terras indígenas e devolve cada registro encontrado, com a área sobreposta em hectares e o percentual do imóvel.

O SDK só fala com a API do Gonexar (`https://api.gonexar.com/v1/`) e nunca decide o que perguntar. A sua aplicação monta cada requisição e recebe cada resultado.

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

## Resultado

Cada match traz `area_ha`, `percent` (de 0 a 100) e o registro encontrado em `resource`, com uma visão tipada por base:

| `resource.type` | Base | Visão tipada |
|---|---|---|
| `CONSERVATION_UNITY_BR` | Unidades de conservação | `as_conservation_unit()` |
| `EMBARGOS_ICMBIO` | Embargos do ICMBio | `as_embargo()` |
| `INDIGENOUS_LANDS_BR` | Terras indígenas | `as_indigenous_land()` |

Não some os percentuais: registros diferentes podem cobrir a mesma área do imóvel.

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

## O que ainda não está no beta

- As análises sobre o recurso `AREA` (`LOCATION_INTERSECTS`, `LOCATION_PROXIMITY` e `ROUTE_INTERSECTS`).
- O monitoramento e os eventos de entrada e saída.

## Licença

Apache License 2.0. Mais sobre o Gonexar em [gonexar.com](https://www.gonexar.com).
