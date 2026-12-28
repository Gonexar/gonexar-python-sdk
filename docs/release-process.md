# Processo de release

Mesmo processo do SDK Android (`gonexar-android-sdk`), da API (`geo-sentinel-api`), do gateway e do site. A única entrada manual é o nome da branch `release/X.Y.Z`. A versão do SDK (`version` em `pyproject.toml`), a tag `vX.Y.Z` e a GitHub Release saem dela.

## Fluxo

1. Feature e correção: PR para `developer`. Cada merge gera o pacote `X.Y.Z.devN` como artefato do workflow.
2. **Abrir a release:** criar `release/X.Y.Z` a partir de `developer` (botão de branch do GitHub ou `git push origin developer:refs/heads/release/X.Y.Z`).
   - O workflow **Release prepare** valida `X.Y.Z` (formato, sem tag, maior que a última `v*`) e grava a versão em `pyproject.toml` com um commit `chore(release): versao X.Y.Z` na própria branch.
   - Nome inválido ou versão repetida: o workflow falha e nada é gravado. Apague a branch e crie outra com o nome certo.
   - Espere o workflow terminar antes de abrir o PR para `master`: o commit dele é feito com o `GITHUB_TOKEN`, que não dispara os checks do PR.
3. Correções da release: PR para `release/X.Y.Z` (os testes rodam nesses PRs). Atualize o `CHANGELOG.md` aqui, na seção da versão.
4. **PR `release/X.Y.Z` -> `master`.** O job `version-check` reprova o PR se a versão não for nova, não for maior que a última tag ou não bater com o nome da branch.
5. **Merge em `master`:** o workflow **Publish SDK** testa, gera o wheel e o sdist, publica no PyPI (quando habilitado; veja [Publicação](PUBLISHING.md)), cria a tag `vX.Y.Z` no commit do merge e a GitHub Release com notas geradas, com os pacotes anexados. Por fim, registra a versão na API, para aprovação no admin do site. Re-executar é seguro.
6. Back-merge: PR `release/X.Y.Z` -> `developer`.

Nunca edite a versão à mão: ela vem do nome da branch.

## Peças

- `scripts/ci/release.sh prepare|check|publish`: a mesma implementação dos outros repositórios, que aqui também reconhece `pyproject.toml`.
- `.github/workflows/ci.yml`: lint, tipos e testes (Python 3.10 a 3.14) nos PRs para `developer` e `release/**`; `version-check` nos PRs para `master`.
- `.github/workflows/release-prepare.yml`: push em `release/**`.
- `.github/workflows/publish.yml`: pacotes, PyPI, tag, GitHub Release e registro no site.
- Para bloquear o merge de verdade, marque os checks como obrigatórios na proteção de `developer` e `master`.
