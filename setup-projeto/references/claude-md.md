# O que entra num bom CLAUDE.md

O scaffold gera o esqueleto com a seção "Documentação" pronta e a seção "Como rodar e testar" com `(preencher)`. Esta referência diz o que preencher, por tipo de projeto, e o que NÃO colocar.

## Regras gerais

- Curto: o arquivo inteiro cabe em uma tela e meia (até ~150 linhas). O que for longo vai para `guias/` ou `referencia/` no vault, com um link aqui.
- Imperativo e concreto: "Rode `make test` antes de dizer que terminou", não "é bom testar".
- Só o que o modelo não descobre sozinho lendo o código: convenções implícitas, comandos, armadilhas, o que nunca fazer.
- Nada de segredo, nada de URL interna com token, nada de dado pessoal.

## Seção "Como rodar e testar", por tipo de projeto

Detecte e preencha a partir do que existe. Confirme com o usuário só o que não estiver óbvio.

| sinal na pasta | instalar | rodar | testar |
|---|---|---|---|
| `package.json` | `npm ci` / `pnpm i` / `yarn` (ver lockfile) | script `dev` ou `start` | script `test`; lint se houver |
| `pyproject.toml` / `requirements.txt` | `uv sync` / `pip install -r requirements.txt` (ver `.venv`, `uv.lock`, `poetry.lock`) | ponto de entrada (`main.py`, `manage.py runserver`, `uvicorn ...`) | `pytest` |
| `Makefile` | alvo `install`/`setup` | alvo `run`/`dev` | alvo `test` |
| `go.mod` | `go mod download` | `go run .` | `go test ./...` |
| `Cargo.toml` | - | `cargo run` | `cargo test` |
| `*.tf` | `terraform init` | `terraform plan` (nunca `apply` sem pedido) | `terraform validate` |
| `docker-compose.yml` | - | `docker compose up` | - |
| só `.md` | - | abrir no Obsidian | `vault.py check` |

Acrescente, quando existir: variáveis de ambiente necessárias (só o NOME), portas usadas, como gerar dados de teste, o que é lento.

## Seções extras que valem a pena

- **Arquitetura em 5 linhas**: as 3 a 5 pastas que importam e o que cada uma faz. Detalhe vai para `referencia/Arquitetura.md`.
- **Convenções**: estilo de commit, nome de branch, onde ficam migrações, como versionar API.
- **Armadilhas**: o que já deu errado e como evitar (um bullet cada, com link para a `DEC` ou o `INC`).
- **Deploy**: quem dispara, de onde, o que nunca fazer sem pedido.

## O que NÃO colocar

- Lista de todos os arquivos (o modelo lê a árvore).
- Histórico do projeto (vai para `projetos/` e `decisoes/`).
- Contexto da semana (vai para `_meta/hot.md`, que o `CLAUDE.md` importa com `@<vault>_meta/hot.md`).
- Explicação de ferramenta pública (o que é Terraform, como funciona React).

## Pasta `.claude/`

- `settings.json`: hooks e permissões do projeto, versionado. `settings.local.json`: só desta máquina, no `.gitignore`.
- `skills/`: skills locais do projeto (uma pasta com `SKILL.md` cada). O módulo validador instala `nota-vault` aqui.
- Skill global (todos os projetos desta máquina) fica em `~/.claude/skills/`, como a própria `setup-projeto`.
