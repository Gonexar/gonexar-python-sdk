# Análises

Uma análise é uma chamada à API com uma ou mais operações. A API roda todas ou nenhuma: se uma operação falha, a requisição inteira falha.

```python
Gonexar.analyze(request: AnalysisRequest, client_request_id: str | None = None) -> AnalysisResult
```

Se a chamada falha, `analyze` lança um [`GonexarError`](erros.md). O `client_request_id` é opcional e serve para achar a chamada nos seus logs: de 1 a 128 caracteres ASCII, sem espaços. Um valor fora disso lança `ValueError`, antes de qualquer chamada.

## `CAR_REGULATORY_ASSESSMENT`

### O que é?

Responde à pergunta **"este imóvel tem incidência ou restrição territorial?"**. Você envia o polígono do imóvel e a API o cruza com três bases, em uma única operação:

| `resource.type` | Base | Visão tipada |
|---|---|---|
| `CONSERVATION_UNITY_BR` | Unidades de conservação | `as_conservation_unit()` |
| `EMBARGOS_ICMBIO` | Embargos do ICMBio | `as_embargo()` |
| `INDIGENOUS_LANDS_BR` | Terras indígenas | `as_indigenous_land()` |

As bases são escolhidas pela própria análise, então não há seleção nem filtro para informar. A interseção é exata, sem faixa de aproximação: um registro vizinho que o polígono não toca não aparece. A resposta nunca traz geometria nem metadados.

Use na triagem de imóveis em análises de crédito, na verificação de embargos e no apoio à conformidade socioambiental.

### 1. Monte e envie a requisição

As coordenadas estão em graus WGS 84. O SDK fecha sozinho um anel cujo último ponto não repete o primeiro.

```python
imovel = Polygon(
    [
        Point(latitude=-23.55, longitude=-46.64),
        Point(latitude=-23.55, longitude=-46.63),
        Point(latitude=-23.54, longitude=-46.63),
        Point(latitude=-23.54, longitude=-46.64),
    ]
)

request = AnalysisRequest(Operations.car_regulatory_assessment(imovel))
result = Gonexar.analyze(request, client_request_id="proposta-42")
```

O SDK envia à API:

```json
{
  "operations": [
    {
      "name": "CAR_REGULATORY_ASSESSMENT",
      "input": {
        "geometry": "POLYGON((-46.64 -23.55, -46.63 -23.55, -46.63 -23.54, -46.64 -23.54, -46.64 -23.55))"
      },
      "selection": { "resource": "MULTI_RESOURCE" }
    }
  ]
}
```

Para um imóvel com áreas internas excluídas, use `Polygon(exterior, holes=[...])`. Para um imóvel em partes separadas, use `MultiPolygon([parte1, parte2])`.

Se o imóvel já está em GeoJSON, lembre que lá a longitude vem primeiro:

```python
def poligono(aneis):
    exterior, *holes = [
        [Point(latitude=lat, longitude=lon) for lon, lat, *_ in anel] for anel in aneis
    ]
    return Polygon(exterior, holes)


if geojson["type"] == "MultiPolygon":
    imovel = MultiPolygon([poligono(aneis) for aneis in geojson["coordinates"]])
else:
    imovel = poligono(geojson["coordinates"])
```

### 2. O que volta

Os campos do registro vêm no próprio match, ao lado de `resource` e `analysis`. O exemplo abaixo tem um registro e omite alguns campos dele:

```json
{
  "results": [
    {
      "operation": "CAR_REGULATORY_ASSESSMENT",
      "value": {
        "matches": [
          {
            "resource": "CONSERVATION_UNITY_BR",
            "ucId": 1793,
            "nomeUc": "APA DA ORLA MARÍTIMA",
            "cdCnuc": "0455.33.1793",
            "situacao": "Ativo",
            "analysis": { "relation": "INTERSECTING", "areaHa": 23.0, "percent": 30.0 }
          }
        ]
      },
      "enrichments": {}
    }
  ]
}
```

Os registros vêm na ordem unidades de conservação, embargos e terras indígenas. Dentro de cada base, a maior sobreposição vem primeiro. Sem nenhum registro, `matches` vem vazio.

### 3. Leia o resultado tipado

```python
car = result.result_of(OperationNames.CAR_REGULATORY_ASSESSMENT)
if car is not None:
    for match in car.interpret(Interpreters.CAR_REGULATORY_ASSESSMENT).matches:
        sobreposicao = f"{match.area_ha} ha ({match.percent}%)"
        if unidade := match.resource.as_conservation_unit():
            print(f"Unidade de conservação {unidade.nome_uc}: {sobreposicao}")
        elif embargo := match.resource.as_embargo():
            print(f"Embargo {embargo.numero_emb} de {embargo.data}: {sobreposicao}")
        elif terra := match.resource.as_indigenous_land():
            print(f"Terra indígena {terra.terrai_nom}: {sobreposicao}")
```

| Campo do match | O que é |
|---|---|
| `relation` | Sempre `INTERSECTING`. |
| `area_ha` | A área da interseção entre o imóvel e o registro, em hectares. |
| `percent` | Quanto `area_ha` representa da área do imóvel, de 0 a 100. |
| `resource` | O registro: `type`, `fields` (todos os campos, como a API enviou) e as visões tipadas. |

Cada visão devolve `None` quando o registro é de outra base. Os nomes dos campos são os da API em `snake_case` (`nomeUc` vira `nome_uc`), e todos podem vir `None`. Datas são as strings da API.

Os percentuais de registros diferentes podem se sobrepor entre si. Por isso, a soma deles não é a parte do imóvel com restrição.

## O resultado bruto

`AnalysisResult` traz um `OperationResult` por operação, na ordem enviada, e o `request_id` que a API deu à chamada (informe-o ao suporte).

`OperationResult.value` é a resposta como a API enviou. Um campo novo da API chega à sua aplicação sem uma versão nova do SDK. Usar um interpretador de outra operação lança `InterpretationError`.

## Operação sem builder

`Operation` pode ser montada à mão, por exemplo quando a geometria já está em WKT. Os campos são enviados como estão:

```python
operation = Operation(
    name=OperationNames.CAR_REGULATORY_ASSESSMENT,
    input={"geometry": wkt},
    selection=MultiResourceSelection().to_json(),
)
```

Você também pode escrever um `Interpreter` próprio para qualquer operação.
