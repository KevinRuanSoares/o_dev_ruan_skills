---
name: setup-projeto
description: Planta a camada de documentação e contexto de QUALQUER pasta de projeto (código, dados ou só documentos): CLAUDE.md na raiz, .claude/ com hook e skill local, e um vault Obsidian (em docs/ ou na raiz) com HOME, _meta (index, log, hot, templates, vault.json), _inbox e pastas por tipo (decisões, pesquisa, guias, referência, projetos). Use quando o usuário pedir para "fazer o setup do projeto", "criar o CLAUDE.md", "estruturar a documentação", "organizar os .md", "montar o vault", "preparar a pasta para o Claude" ou abrir uma pasta nova sem CLAUDE.md. Nunca sobrescreve o que já existe.
disable-model-invocation: true
allowed-tools: Bash, Read, Glob, Grep, Edit, Write, AskUserQuestion
---

# setup-projeto: documentação e contexto de um projeto em uma passada

Scripts em `scripts/` ao lado deste arquivo; templates em `assets/`; detalhes em `references/`.
Tudo roda com `python3 -I` e só a biblioteca padrão. Caminho da skill: `~/.claude/skills/setup-projeto`.

## Regra de ouro

**Nunca sobrescrever, nunca apagar, nunca commitar.** O scaffold pula arquivo que já existe e mescla `.claude/settings.json` e `.gitignore`. A triagem só move arquivos com `--apply`, depois de o usuário confirmar a lista. Commit só se o usuário pedir na mensagem.

## Passo 1: detectar o terreno (sem perguntar nada ainda)

```bash
cd <pasta>; ls -la; git status --short 2>/dev/null | head; cat CLAUDE.md 2>/dev/null | head -20
ls package.json pyproject.toml requirements.txt go.mod Cargo.toml Makefile docker-compose.yml 2>/dev/null
find . -name "*.md" -not -path "*/node_modules/*" -not -path "*/.git/*" -not -path "*/.venv/*" | head -40
ls -d docs .obsidian docs/.obsidian .claude 2>/dev/null
```

Classifique:
- **Tem código** (manifesto de build, `src/`, `Makefile` com alvos): vault em `docs/`.
- **Só documentos** (apenas `.md`, PDF, imagens): vault na raiz.
- **Já tem vault** (`_meta/vault.json` em `docs/` ou na raiz): não rode o setup do zero. Diga o que existe e ofereça a seção "Atualizar um projeto já configurado" (abaixo), que traz o hot importado, os hooks de sessão e a rotina "Quando usar o vault". O scaffold é idempotente: cria só o que falta.
- **Tem `CLAUDE.md`**: será mantido. Avise que as seções "Contexto corrente" (com a linha `@<vault>_meta/hot.md`), "Quando usar o vault" e "Documentação" terão de ser acrescentadas à mão (Edit) a partir do template em `assets/nucleo/files/CLAUDE.md.tmpl`.
- Leia `references/layouts.md` em caso de dúvida (monorepo, código ao lado de um vault na raiz).

## Passo 2: uma rodada de perguntas, com defaults

Use AskUserQuestion uma única vez, com tudo que não estiver óbvio. Defaults prontos para o usuário só confirmar:

| pergunta | default |
|---|---|
| Nome do projeto | `name` do manifesto ou nome da pasta |
| Uma frase do propósito | pedir, se não houver README |
| Onde fica o vault | `docs/` se tem código; raiz se só documentos |
| Módulos | `obsidian,validador` ligados; `sessoes` só se o usuário trabalha em sessões longas com o Claude |
| Perfil | nenhum. `produto` (entregas, incidentes, runbooks) para software em produção; `consultoria` (clientes, comercial, conteúdo, pessoas) para prestação de serviço |
| Prefixos de tag | `area,tech,periodo` |

Se o usuário já deu nome, descrição e layout na mensagem, não pergunte: siga.

## Passo 3: gerar

Primeiro em `--dry-run`, mostre a lista ao usuário em uma linha ("vou criar N arquivos, nada existente será tocado"), depois rode de verdade:

```bash
python3 -I ~/.claude/skills/setup-projeto/scripts/scaffold.py --dir "<pasta>" \
  --nome "<Nome>" --descricao "<frase>" --vault docs|raiz \
  --modulos obsidian,validador,sessoes --perfil produto --dry-run
```

O que sai: `CLAUDE.md` (importa o hot com `@<vault>_meta/hot.md` e traz a rotina "Quando usar o vault"), `.gitignore` (mesclado), `.claude/settings.json` (hooks mesclados), `.claude/skills/nota-vault/` (skill local + `vault.py`), `<vault>/HOME.md`, `_meta/` (vault.json, index, log, hot, templates, anexos, arquivo, Catálogo.base), `.obsidian/`, `_inbox/` e uma pasta por tipo. O índice é gerado a partir das notas reais.

### Por que cada peça existe (é o que faz o agente usar o vault de verdade)

- **Hot importado no `CLAUDE.md`**: o `CLAUDE.md` é o único arquivo que o Claude Code carrega sozinho. Com a linha `@...hot.md`, o contexto corrente chega em toda sessão sem depender de o agente lembrar de ler.
- **"Quando usar o vault"**: as regras antigas diziam *como* escrever uma nota, não *quando*. Sem gatilho, o agente não registra.
- **Hooks do módulo validador**: `SessionStart` (`vault.py inicio`) avisa se o hot está velho ou se há `_inbox` pendente e injeta o hot se o `CLAUDE.md` não o importa. `PostToolUse` (`vault.py hook`) valida a nota e mantém index e log da nota nova sozinho, o que tira dois passos manuais de cada nota. `Stop` (`vault.py fim`) pede o refresh do hot uma vez por ciclo quando o trabalho da sessão o deixou para trás (nota nova ou `DEC`/`PRJ` alterado). Tudo isso pode ser desligado em `vault.json`: `auto_index`, `auto_log`, `hot_lembrete`, `hot_dias`, `hot_gatilho`.

## Passo 4: preencher o CLAUDE.md

O template deixa "Como rodar e testar" com `(preencher)`. Preencha a partir do que detectou no passo 1 (tabela em `references/claude-md.md`). Com `CLAUDE.md` pré-existente, acrescente as seções "Contexto corrente" (com a linha `@<vault>_meta/hot.md` sozinha numa linha), "Quando usar o vault", "Documentação" e "Regras invioláveis" sem apagar o que o usuário escreveu. Mantenha o arquivo curto; o que for longo vira nota em `guias/` ou `referencia/`.

## Passo 5: triar o que já existia

Só se o passo 1 achou `.md` soltos (fora de `CLAUDE.md`, `README.md`, `CHANGELOG.md`, `LICENSE.md`, `CONTRIBUTING.md`, `AGENTS.md`):

```bash
python3 -I ~/.claude/skills/setup-projeto/scripts/triage.py --dir "<pasta>"          # relatório
python3 -I ~/.claude/skills/setup-projeto/scripts/triage.py --dir "<pasta>" --apply  # só depois do OK do usuário
```

Mostre a lista e peça confirmação. `--excluir` tira pastas que devem ficar onde estão (ex.: `docs/api/` gerado por ferramenta). Os arquivos vão para `_inbox/` com o conteúdo intacto, entram no index e no log. A classificação (tipo, pasta, frontmatter) é trabalho de sessão própria: não faça agora, a menos que sejam poucos e o usuário peça.

## Passo 6: validar e fechar

```bash
python3 -I <pasta>/.claude/skills/nota-vault/scripts/vault.py check        # com módulo validador
python3 -I ~/.claude/skills/setup-projeto/scripts/vault.py check --vault "<vault>"   # sem o módulo
```

Zero erros é o critério. Avisos de `_inbox` são esperados. Escreva o `hot.md` de verdade antes de fechar (o que é o projeto agora, o próximo passo): é a primeira coisa que a próxima sessão vai ler. Termine com um resumo de 5 linhas: o que foi criado, onde abrir o vault no Obsidian (File > Open vault > pasta do vault), o que ficou `(preencher)`, quantos arquivos em `_inbox/`, e que nada foi commitado. Avise que os hooks novos só passam a valer a partir da próxima sessão do Claude Code nesta pasta.

## Atualizar um projeto já configurado

Para trazer um vault gerado por uma versão anterior desta skill para a atual, sem sobrescrever nada do usuário:

1. Rode o scaffold de novo com os mesmos nome, layout e módulos (`--dry-run` primeiro). Ele só cria o que falta e mescla os hooks novos (`SessionStart`, `Stop`) e a linha nova do `.gitignore`.
2. Copie o validador: `cp ~/.claude/skills/setup-projeto/scripts/vault.py <pasta>/.claude/skills/nota-vault/scripts/vault.py` (o script não tem nada específico do projeto).
3. `CLAUDE.md`: com Edit, acrescente a seção "Contexto corrente" com a linha `@<vault>_meta/hot.md` e a seção "Quando usar o vault", e troque o bloco "Depois de escrever" pela versão do template. Não apague o resto.
4. `.claude/skills/nota-vault/SKILL.md`: compare com o template renderizado (`assets/modulos/validador/files/.claude/skills/nota-vault/SKILL.md.tmpl`) e aplique as seções novas (description, "0. Quando registrar", passo 3) com Edit, preservando os tipos que o projeto acrescentou.
5. `_meta/vault.json`: acrescente as chaves `auto_index`, `auto_log`, `hot_lembrete`, `hot_dias`, `hot_gatilho` (sem elas valem os defaults: tudo ligado, 7 dias, `decisao` e `projeto`).
6. `vault.py index` uma vez (o index passa a ser gerado) e `vault.py check` com zero erros.

## Ajustes depois do setup

- Tipo novo: adicione em `<vault>/_meta/vault.json` → `tipos` (pasta, prefixo opcional, campos), crie a pasta e acrescente a linha na tabela do `CLAUDE.md` e do `SKILL.md` local. O validador lê o JSON; não precisa mexer no script.
- Vocabulário fechado de tags (em vez de prefixos abertos): troque `tags_prefixos` por uma lista de prefixos curta e descreva os valores permitidos no `CLAUDE.md`. Para validação por valor, estenda `vault.py` no projeto.
- Código ao lado de um vault na raiz: pasta em `vault.json` → `ignorar` e em `.obsidian/app.json` → `userIgnoreFilters`.
- Proibir o travessão "—" no texto das notas (vira aviso do validador): `"sem_travessao": true` em `vault.json`.
- Atualizar o validador de um projeto para a versão da skill: copie `~/.claude/skills/setup-projeto/scripts/vault.py` sobre `.claude/skills/nota-vault/scripts/vault.py` (o script não tem nada específico do projeto).

## O que a skill NÃO faz

- Não reescreve, resume ou classifica documentos existentes (só move para `_inbox/` com confirmação).
- Não cria MOCs por domínio: `HOME.md` é o único mapa até o vault passar de ~40 notas; a partir daí, crie `MOC Domínio.md` em `referencia/` e linke do HOME.
- Não faz commit, push, deploy nem instala plugins de Obsidian de comunidade.
