# Publicação

| Origem | Versão | Destino |
|---|---|---|
| Pull request | `X.Y.Z.devN` | Só o artefato do workflow, para conferir o pacote |
| `developer` | `X.Y.Z.devN` | Só o artefato do workflow (o GitHub Packages não tem registro de pacotes Python) |
| `master` | `X.Y.Z` | GitHub Release e, quando habilitado, PyPI |

## Habilitar o PyPI

O job `pypi` usa [Trusted Publishing](https://docs.pypi.org/trusted-publishers/): o PyPI aceita o token OIDC do GitHub Actions, sem nenhum secret guardado. Enquanto a configuração abaixo não existir, o job é pulado e a GitHub Release sai normalmente.

1. No PyPI, cadastre um *pending publisher* em **Your account > Publishing**:
   - PyPI Project Name: `gonexar`
   - Owner: `Gonexar`
   - Repository name: `gonexar-python-sdk`
   - Workflow name: `publish.yml`
   - Environment name: `pypi`
2. No GitHub, crie o environment `pypi` em **Settings > Environments**.
3. No GitHub, crie a variável de repositório `PYPI_ENABLED` com o valor `true` em **Settings > Secrets and variables > Actions > Variables**.

Uma versão publicada no PyPI nunca pode ser substituída, mesmo depois de apagada.

A página do projeto no PyPI é o `docs/pypi.md`. Ela aponta para a documentação do repositório, com links absolutos para a `master`, que só abrem para o público se o repositório for público. O wheel e o sdist publicados são públicos e trazem o código-fonte do SDK.

## Página no site

Cada release na `master` também registra a versão na API do Gonexar, no job `site` do `publish.yml`, depois do PyPI e da GitHub Release. A versão entra como pendente e só aparece no site depois que alguém a aprova no admin (`/admin/sdks`).

O script `scripts/ci/sdk_publication_payload.py` monta o que é enviado:

| Dado | Fonte |
|---|---|
| Versão e assinatura das análises | O pacote `gonexar` da release |
| Canal (`BETA`, `STABLE`...) e versões do Python | `classifiers` do `pyproject.toml` |
| Data de publicação | PyPI |
| Textos, traduções e links | `publication/sdk-page.json` |

Ao criar, renomear ou remover uma análise em `Operations`, ou um parâmetro dela, atualize `publication/sdk-page.json` no mesmo PR. A CI falha se os dois não baterem.

A autenticação usa o token OIDC do GitHub Actions, sem secret. Se o envio falhar, o pacote já está publicado: re-execute só o job `site`. Um 403 quer dizer que a API em produção ainda não autoriza este repositório (`sdk-publication.ci.sources` no `geo-sentinel-api`): corrija lá antes de re-executar.

## Versões

O SDK segue o [Semantic Versioning](https://semver.org/lang/pt-BR/). Enquanto for beta, a versão é `0.x`: uma `MINOR` pode mudar a API pública, e o CHANGELOG traz o que mudar.

A API pública é o que `gonexar` exporta em `__all__`. Módulos que começam com `_` são internos.
