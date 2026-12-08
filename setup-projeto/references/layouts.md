# Layouts: vault em `docs/` ou na raiz

A skill gera o mesmo conjunto de arquivos nos dois casos; muda só onde o vault fica e o que o validador ignora.

## Vault em `docs/` (default quando a pasta tem código)

```
<projeto>/
├── CLAUDE.md                regras de trabalho + seção "Documentação (docs/)"
├── .claude/
│   ├── settings.json        hook do validador (módulo validador), com --vault "$CLAUDE_PROJECT_DIR/docs"
│   └── skills/nota-vault/   skill local + scripts/vault.py (módulo validador)
├── docs/                    o Obsidian abre AQUI (File > Open vault > docs/)
│   ├── .obsidian/           (módulo obsidian)
│   ├── HOME.md
│   ├── _meta/ (vault.json, index, log, hot, templates/, anexos/, arquivo/, Catálogo.base)
│   ├── _inbox/
│   └── decisoes/ pesquisa/ guias/ referencia/ projetos/ [sessoes/ ...]
└── (código)
```

- Vantagens: o validador só vê `docs/`; o Obsidian não enxerga `node_modules`; `CLAUDE.md` da raiz continua curto.
- `README.md` da raiz fica como está (é a porta do GitHub); `docs/HOME.md` é a porta do conhecimento.
- Já existe `docs/` com arquivos soltos? O scaffold não mexe neles; `triage.py` move para `docs/_inbox/` só com `--apply` e depois de o usuário confirmar.

## Vault na raiz (`--vault raiz`, para pasta que é só documentação)

```
<projeto>/
├── CLAUDE.md
├── HOME.md
├── .claude/ (hook com --vault "$CLAUDE_PROJECT_DIR/.")
├── .obsidian/
├── _meta/ _inbox/ decisoes/ pesquisa/ guias/ referencia/ projetos/
└── (subpastas de código, se houver, entram em `ignorar` do vault.json e em userIgnoreFilters do Obsidian)
```

- Código ao lado (ex.: `site/`): acrescente a pasta em `_meta/vault.json` → `ignorar` e em `.obsidian/app.json` → `userIgnoreFilters`, e no `.gitignore` do vault se o código tiver repositório próprio.

## O que muda entre os layouts

| arquivo | docs/ | raiz |
|---|---|---|
| caminhos no `CLAUDE.md` | `docs/...` | sem prefixo |
| hook em `.claude/settings.json` | `--vault "$CLAUDE_PROJECT_DIR/docs"` | `--vault "$CLAUDE_PROJECT_DIR/."` |
| `.gitignore` | `docs/.obsidian/workspace.json` | `.obsidian/workspace.json` |
| `.obsidian/` | dentro de `docs/` | na raiz |
| `vault.json` → `vault` | `"docs"` | `"."` |

## Decidir qual usar

- Tem `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `Makefile` com alvo de build, ou pasta `src/`: `docs/`.
- Só `.md`, PDFs e imagens: raiz.
- Monorepo com vários apps: um vault em `docs/` na raiz do monorepo, não um por app.
