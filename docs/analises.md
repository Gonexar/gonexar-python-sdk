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

## Análises de ponto e de rota

| Builder | Pergunta | Distância |
|---|---|---|
| `Operations.location_intersects(location, radius_detection, selection)` | Quais registros contêm o ponto ou estão a até `radius_detection` metros dele | 50 a 500 m, de 50 em 50 |
| `Operations.location_proximity(location, threshold, selection)` | Quais registros estão a até `threshold` metros do ponto, a que distância e de que lado | 50 a 500 m, de 50 em 50 |
| `Operations.route_intersects(route, radius_detection, selection)` | Quais registros a rota cruza ou dos quais passa a até `radius_detection` metros | 50 a 500 m, de 50 em 50 |

As distâncias aceitas estão em `DETECTION_DISTANCES_METERS`. Qualquer outra lança `ValueError`, antes de qualquer chamada. O plano da chave pode limitar mais; nesse caso, a API responde com `PlanRestrictionError`.

### Seleção: qual recurso consultar

Cada operação consulta um recurso. Para consultar mais de um, envie uma operação para cada na mesma requisição.

| Seleção | Recurso | Filtros |
|---|---|---|
| `AreaSelection` | `AREA` | `classifications`, `ownerships`. **Pelo menos um é obrigatório.** |
| `PrisonSelection` | `PRISON` | `establishment_types`, `target_sexes` |
| `ConservationUnitSelection` | `CONSERVATION_UNITY_BR` | `ufs`, `esferas`, `grupos`, `categorias` |
| `EmbargoSelection` | `EMBARGOS_ICMBIO` | `ufs`, `anos`, `tipos_infracao`, `origens` |
| `IndigenousLandSelection` | `INDIGENOUS_LANDS_BR` | `ufs`, `etnias`, `fases`, `modalidades` |
| `SigefSelection` | `SIGEF` | `naturezas`, `situacoes`, `statuses`, `tipos_envio`. **Pelo menos um é obrigatório.** |

```python
AreaSelection(
    classifications=[AreaClassifications.MILITARY, AreaClassifications.CRITICAL_INFRASTRUCTURE],
    ownerships=[AreaOwnerships.FEDERAL_GOVERNMENT],
)
ConservationUnitSelection(grupos=["Proteção Integral"])
SigefSelection(naturezas=["PARTICULAR"])
```

Dentro de um filtro, basta o registro ter um dos valores. Entre filtros diferentes, ele precisa atender a todos.

Áreas e presídios têm valores fixos, com constantes em `AreaClassifications`, `AreaOwnerships`, `PrisonEstablishmentTypes` e `PrisonTargetSexes`. Nos outros recursos, os valores são os textos da fonte oficial, comparados por inteiro: `ufs=["AM"]` não encontra uma terra que também está em outro estado.

### Opções

- `configuration=ResultConfiguration(include_geometry=True, include_metadata=True)` traz o polígono (GeoJSON) e os metadados de cada registro. Peça só o que for usar, porque eles aumentam a resposta.
- `enrichments=[Enrichment(EnrichmentNames.AREA, MeasurementUnits.SQUARE_KILOMETER)]` calcula uma medida de cada registro, que chega em `resource.measurements`. `AREA` usa unidades quadradas e `PERIMETER`, lineares.

### O registro encontrado

As três análises devolvem `matches`, e cada match tem as medidas da análise e um `resource`:

| Campo | O que é |
|---|---|
| `type` | O recurso (`ResourceTypes`). A API não o informa nestas análises, então o SDK o reconhece pelos campos do registro. Vem `UNKNOWN` quando o recurso é novo para o SDK. |
| `resource_id` | A identidade do registro. |
| `title` | O nome do registro. |
| `fields` | Todos os campos, como a API enviou, inclusive `polygon` e `metadata` quando pedidos. |
| `measurements` | Os enrichments calculados, por nome: `Measurement(value, unit)`. |

As visões tipadas são `as_area()`, `as_prison()`, `as_conservation_unit()`, `as_embargo()`, `as_indigenous_land()` e `as_sigef_parcel()`. Cada uma devolve `None` quando o registro é de outro recurso. Um campo que não está na visão, como `grupo` de uma unidade de conservação, está em `fields`.

Nos exemplos abaixo há duas áreas militares: o Quartel Central, onde o ponto está, e o Depósito Militar Norte, cerca de 377 m ao norte do ponto.

```python
militares = AreaSelection(classifications=[AreaClassifications.MILITARY])
ponto = Point(latitude=-23.5489, longitude=-46.6388)
```

### `LOCATION_INTERSECTS`

Responde à pergunta **"este ponto está dentro?"**.

```python
request = AnalysisRequest(
    Operations.location_intersects(ponto, radius_detection=400, selection=militares)
)
result = Gonexar.analyze(request)

operacao = result.result_of(OperationNames.LOCATION_INTERSECTS)
if operacao is not None:
    for match in operacao.interpret(Interpreters.LOCATION_INTERSECTS).matches:
        print(f"{match.resource.title}: {'dentro' if match.is_inside else 'perto'}")
# Quartel Central: dentro
# Depósito Militar Norte: perto
```

`relation` é `INTERSECTING` quando o ponto está dentro do registro e `WITHIN_RADIUS` quando só o raio o alcança. O raio decide quem aparece na resposta, não se o ponto está dentro. Para saber a distância, use `LOCATION_PROXIMITY`.

### `LOCATION_PROXIMITY`

Responde à pergunta **"o que está perto deste ponto?"**.

```python
request = AnalysisRequest(Operations.location_proximity(ponto, threshold=500, selection=militares))
result = Gonexar.analyze(request)

operacao = result.result_of(OperationNames.LOCATION_PROXIMITY)
if operacao is not None:
    for match in operacao.interpret(Interpreters.LOCATION_PROXIMITY).matches:
        print(match.resource.title, match.distance_meters, match.side)
# Quartel Central 0.0 NORTHEAST
# Depósito Militar Norte 376.6 SOUTH
```

| Campo do match | O que é |
|---|---|
| `distance_meters` | A distância mínima até o registro. É `0.0` quando o ponto está dentro dele. |
| `side` | Onde o ponto está, visto do centro do registro, em oito rumos (`NORTH`, `NORTHEAST`... `NORTHWEST`). Vem `None` quando o ponto está exatamente no centro. |

A lista não vem ordenada por distância.

### `ROUTE_INTERSECTS`

Responde à pergunta **"este trajeto passa por onde?"**. A rota é uma `Route`: `Route.of(pontos)` para uma linha só ou `Route([linha1, linha2])` para várias.

```python
rota = Route.of(
    [Point(latitude=-23.549, longitude=-46.642), Point(latitude=-23.549, longitude=-46.636)]
)
request = AnalysisRequest(
    Operations.route_intersects(rota, radius_detection=400, selection=militares)
)
result = Gonexar.analyze(request)

operacao = result.result_of(OperationNames.ROUTE_INTERSECTS)
if operacao is not None:
    for match in operacao.interpret(Interpreters.ROUTE_INTERSECTS).matches:
        if match.intersected:
            print(f"{match.resource.title}: {match.percent_route_inside}% da rota")
        else:
            print(f"{match.resource.title}: passa a {match.distance_meters} m")
# Quartel Central: 50.0% da rota
# Depósito Militar Norte: passa a 387.6 m
```

| Campo do match | O que é |
|---|---|
| `intersected` | `True` quando a rota cruza o registro, `False` quando só passa perto. |
| `distance_meters` | A distância mínima entre a rota e o registro. Zero quando ela cruza. |
| `closest_point_wkt` | O ponto da rota mais próximo do registro, em WKT. |
| `intersection_geometry_wkt` | O trecho da rota dentro do registro, em WKT. Vem vazio ou `None` quando ela não cruza. |
| `intersection_length_meters` | A extensão desse trecho. |
| `route_length_meters` | A extensão total da rota. |
| `percent_route_inside` | Quanto da rota está dentro do registro, de 0 a 100. |
| `bearing_at_closest_point` | A direção da rota no ponto mais próximo, em graus a partir do norte (90 é leste). |

A análise avalia o trajeto informado. Ela não sugere desvio nem decide se a rota pode ser feita.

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
