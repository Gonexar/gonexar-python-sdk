# Erros

Toda chamada à API que falha lança um `GonexarError`. Quando a falha veio da API, `http_status` traz o status HTTP e `error_code` traz o código dela (`KEY-004`, `BUS-102`, `PLAN_NOT_ACTIVE`, `INVALID_GEOMETRY`...), quando ela informa um.

| Exceção | Quando | Repetir resolve? |
|---|---|---|
| `InvalidApiKeyError` | A API recusou a chave (`KEY-*`, HTTP 401, ou 403 com chave revogada). | Não. Corrija a chave. |
| `PlanRestrictionError` | O plano do dono da chave não permite a chamada (`BUS-*`, `PLAN_NOT_ACTIVE`, `*_LIMIT`). | Não, até o plano mudar. |
| `InvalidRequestError` | A requisição foi recusada como inválida (outras respostas 4xx). `fields` lista os campos apontados, quando a API informa. | Não. Corrija a requisição. |
| `RateLimitedError` | O limite de chamadas da API foi atingido (HTTP 429). `retry_after_seconds` traz a espera pedida no header `Retry-After`, quando veio em segundos. | Sim, mais tarde. |
| `ServerError` | A API falhou (HTTP 5xx). | Sim, mais tarde. |
| `NetworkError` | Nenhuma resposta chegou: sem conexão, tempo esgotado ou falha de TLS. A causa original está em `__cause__`. | Sim. |
| `InterpretationError` | Uma resposta chegou, mas sem o formato esperado, ou o interpretador é de outra operação. | Não, sem uma correção na aplicação ou no SDK. |

Erros de programação não são `GonexarError`:

- `ValueError` vem de um valor inválido: API key em branco, coordenada fora do intervalo, anel com menos de três pontos diferentes, rota com menos de dois, distância fora da lista aceita, `AreaSelection` ou `SigefSelection` sem filtro, requisição vazia ou `client_request_id` inválido.
- `TypeError` vem de uma geometria de outro tipo (por exemplo, um `Point` onde a análise pede um polígono), de uma seleção que não indica um recurso ou de um filtro passado como texto solto em vez de lista.
- `RuntimeError` vem do SDK sem `initialize`.

```python
try:
    result = Gonexar.analyze(request)
except RateLimitedError as error:
    tentar_de_novo_em(error.retry_after_seconds or 5)
except NetworkError:
    tentar_de_novo_em(5)
except GonexarError as error:
    registrar(error.error_code, error.http_status, error.message)
```

O SDK não repete chamadas sozinho.
