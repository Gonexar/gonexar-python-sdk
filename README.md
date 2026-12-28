# Gonexar Python SDK

O SDK facilita a integração da sua aplicação Python com a API de análise geoespacial do Gonexar. Ele cuida da autenticação, monta as requisições, converte as respostas em objetos tipados e transforma cada falha em uma exceção própria.

As análises da API chegam ao SDK aos poucos. Nesta versão **beta**, a primeira disponível é a `CAR_REGULATORY_ASSESSMENT`, que cruza o polígono de um imóvel rural com unidades de conservação, embargos do ICMBio e terras indígenas e devolve cada registro encontrado, com a área sobreposta em hectares e o percentual do imóvel.

O SDK só fala com a API do Gonexar (`https://api.gonexar.com/v1/`) e nunca decide o que perguntar. A sua aplicação monta cada requisição e recebe cada resultado.

As análises são um **apoio à decisão**: mostram o que foi encontrado e não aprovam nem reprovam nada. A decisão é sempre do cliente.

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

```bash
pip install gonexar
```

Enquanto o SDK for beta, uma versão `0.x` nova pode mudar a API pública. Fixe a versão no seu projeto, por exemplo `gonexar==0.1.1`.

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
