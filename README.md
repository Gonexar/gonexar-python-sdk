# Gonexar Python SDK

O SDK leva a análise geoespacial do Gonexar para aplicações Python. Nesta versão **beta**, ele traz uma análise: a `CAR_REGULATORY_ASSESSMENT`, que cruza o polígono de um imóvel rural com unidades de conservação, embargos do ICMBio e terras indígenas e devolve cada registro encontrado, com a área sobreposta em hectares e o percentual do imóvel.

O SDK só fala com a API do Gonexar (`https://api.gonexar.com/v1/`) e nunca decide o que perguntar. A sua aplicação monta cada requisição e decide o que fazer com cada resultado.

## Conteúdo

| Guia | O que cobre |
|---|---|
| [Integração](docs/integracao.md) | Incorporar o SDK na sua aplicação, da instalação à produção |
| [Configuração](docs/configuracao.md) | `GonexarConfig`, a API key, o tempo das chamadas e os logs |
| [Análises](docs/analises.md) | Montar uma requisição, chamar `analyze` e ler o resultado |
| [Erros](docs/erros.md) | Cada `GonexarError` e como tratar |
| [Publicação](docs/PUBLISHING.md) | Versões, pacotes e PyPI (para quem mantém o SDK) |
| [Processo de release](docs/release-process.md) | Como abrir, validar e lançar uma versão (para quem mantém o SDK) |
| [CHANGELOG](CHANGELOG.md) | O que mudou em cada versão |

## Requisitos

- Python 3.10 ou mais novo.
- Uma API key do Gonexar. Toda chamada à API usa essa chave, e cada chamada bem-sucedida conta no contrato do dono dela.

## Instalação

O pacote ainda não está no PyPI. Até lá, instale o wheel de uma [GitHub Release](https://github.com/Gonexar/gonexar-python-sdk/releases):

```bash
pip install ./gonexar-X.Y.Z-py3-none-any.whl
```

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

## O que ainda não está no beta

- As análises sobre o recurso `AREA` (`LOCATION_INTERSECTS`, `LOCATION_PROXIMITY` e `ROUTE_INTERSECTS`).
- O monitoramento e os eventos de entrada e saída.

## Princípios

São os mesmos do SDK Android:

- **Declarativo.** Você descreve a requisição. O SDK executa e devolve o resultado bruto, que você lê com um `Interpreter`.
- **Os nomes são os da API.** Operações e recursos são strings, com constantes de conveniência (`OperationNames`, `ResourceTypes`). Um valor novo do catálogo pode ser usado antes de o SDK listá-lo.
- **Apoio à decisão.** As análises mostram o que foi encontrado e não aprovam nem reprovam nada. A decisão é sempre do cliente.
- **Nada é decidido por você.** O SDK não repete chamadas nem guarda resultados.

## Desenvolvimento

```bash
python -m pip install -e . --group dev   # pip 25.1 ou mais novo
ruff check . && ruff format --check .
mypy
pytest --cov
```

## Licença

O SDK é distribuído sob a [Apache License 2.0](LICENSE).
