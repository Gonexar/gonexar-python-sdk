# Changelog

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/)
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [Unreleased]

## [0.2.0] - 2026-12-28

### Added
- Análises `LOCATION_INTERSECTS`, `LOCATION_PROXIMITY` e `ROUTE_INTERSECTS`: `Operations.location_intersects`, `Operations.location_proximity` e `Operations.route_intersects`, com um `Interpreter` para cada uma. O SDK confere antes do envio a geometria, a distância (`DETECTION_DISTANCES_METERS`) e o filtro obrigatório.
- Geometria `Route`, com uma ou mais linhas.
- Seleção do recurso consultado: `AreaSelection`, `PrisonSelection`, `ConservationUnitSelection`, `EmbargoSelection`, `IndigenousLandSelection` e `SigefSelection`, com constantes para os valores fixos do catálogo.
- `Resource` ganha `resource_id`, `title`, `measurements` (os enrichments `AREA` e `PERIMETER`) e as visões `as_area()`, `as_prison()` e `as_sigef_parcel()`.
- Exemplos completos de cada análise em `docs/analises.md`, com a requisição enviada e a resposta da API.

### Changed
- A página do PyPI lista as análises disponíveis e aponta para o repositório e a documentação no GitHub.

## [0.1.1] - 2026-12-27

### Added
- Cada release registra a versão na API do Gonexar, para aparecer no site depois de aprovada.

### Changed
- A descrição do pacote apresenta o SDK como a integração com a API do Gonexar, e não como um SDK só do CAR.

## [0.1.0] - 2026-12-27

### Added
- Primeira versão beta do SDK, com a mesma arquitetura do SDK Android: `Gonexar.initialize(GonexarConfig)` e `Gonexar.analyze(request, client_request_id)`.
- Análise `CAR_REGULATORY_ASSESSMENT`: `Operations.car_regulatory_assessment(geometry)`, com `Polygon` e `MultiPolygon`, e `Interpreters.CAR_REGULATORY_ASSESSMENT`. Cada match traz `relation`, `area_ha`, `percent` e um `Resource` com as visões `as_conservation_unit()`, `as_embargo()` e `as_indigenous_land()`.
- Request declarativo (`AnalysisRequest`, `Operation`) e resultado bruto (`AnalysisResult`, `OperationResult`), com `Interpreter` para leitura tipada.
- Hierarquia `GonexarError`, com `error_code` e `http_status` da API.
- Guia de integração para quem incorpora o SDK em uma aplicação (`docs/integracao.md`).
- Pacote `gonexar` no PyPI.
- CI de testes e workflows de release e publicação.
