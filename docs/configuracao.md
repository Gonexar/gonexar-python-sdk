# Configuração

O SDK é configurado uma vez, com `Gonexar.initialize(config)`, quando a aplicação inicia.

```python
import os

from gonexar import Gonexar, GonexarConfig, HttpLogLevel

Gonexar.initialize(
    GonexarConfig(
        api_key=os.environ["GONEXAR_API_KEY"],
        timeout_seconds=15.0,
        http_log_level=HttpLogLevel.NONE,
    )
)
```

## `GonexarConfig`

| Campo | Padrão | O que é |
|---|---|---|
| `api_key` | obrigatório | A API key do Gonexar, enviada no header `X-API-KEY`. Uma chave em branco, com espaço ou com quebra de linha lança `ValueError`. |
| `timeout_seconds` | `15.0` | A espera máxima em cada etapa de rede da chamada: conectar, enviar e receber dados. Não é um limite para a soma delas. Quando estoura, a chamada falha como `NetworkError`. |
| `http_log_level` | `NONE` | O que vai para o logger `gonexar.http`: `NONE`, `BASIC`, `HEADERS` ou `BODY`. |

O endereço da API (`https://api.gonexar.com/v1/`) é fixo no SDK e não faz parte da configuração.

Leia a chave de uma variável de ambiente ou de um cofre de segredos, nunca do código-fonte. O `repr()` da configuração mascara a chave.

## O que `initialize` faz

- Não chama a API. Uma chave inválida só aparece como `InvalidApiKeyError` na primeira chamada.
- Chamar de novo troca a configuração das chamadas seguintes. As que já estão em andamento terminam com a anterior.

Antes do `initialize`, `Gonexar.analyze` e `Gonexar.config` lançam `RuntimeError`. `Gonexar.is_initialized` diz se ele já foi chamado.

## Threads, processos e asyncio

`Gonexar` pode ser usado de várias threads ao mesmo tempo. Em servidores que criam processos com `fork` (gunicorn com `--preload`, `multiprocessing`), chame `initialize` dentro de cada processo filho.

`analyze` bloqueia a thread atual. Em código asyncio, use:

```python
result = await asyncio.to_thread(Gonexar.analyze, request)
```

## Logs

Os logs saem com nível `INFO` no logger `gonexar.http`, então a aplicação precisa habilitá-lo:

```python
logging.basicConfig(level=logging.INFO)
```

O header `X-API-KEY` é sempre mascarado. Use `BODY` só para depurar: ele registra as coordenadas enviadas e as respostas.
