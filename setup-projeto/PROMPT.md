# Prompt: instalar o /setup-projeto no seu Claude Code

Jeito mais fácil de instalar a skill, sem Python e sem baixar nada:

1. Copie o bloco abaixo inteiro (botão de copiar no canto do bloco).
2. Abra o Claude Code em qualquer pasta, cole e mande.
3. Ele instala o comando `/setup-projeto` e pergunta se você quer montar a estrutura já, na pasta em que está.

Isso é feito uma vez só. Depois, em qualquer projeto, novo ou que já existe: abra o Claude Code na pasta e digite `/setup-projeto`.

Esta é a versão leve: o próprio Claude cuida do índice e do log das notas. A versão completa, com validador automático e hooks, está nesta mesma pasta (veja o [README](README.md)).

````text
Instale no meu Claude Code uma skill pessoal chamada setup-projeto. Passos:

1. Crie o arquivo `~/.claude/skills/setup-projeto/SKILL.md` (a pasta `.claude` fica na minha pasta de usuário; no Windows, `%USERPROFILE%\.claude\skills\setup-projeto\SKILL.md`). Se esse arquivo já existir, não sobrescreva: me avise e pare.
2. O conteúdo do arquivo é todo o texto entre a linha "INÍCIO DA SKILL" e a linha "FIM DA SKILL" lá embaixo, copiado literalmente: sem resumir, sem traduzir, sem mudar nada e sem as duas linhas marcadoras. O arquivo tem de começar com `---`.
3. Confira lendo o arquivo de volta: o frontmatter tem `name: setup-projeto` e `description`, e o texto termina no "Passo 4: feche".
4. Me responda em até 3 linhas: onde a skill ficou; que, nas próximas vezes, o comando /setup-projeto aparece depois de fechar e abrir o Claude Code; e como usar (abrir o Claude Code na pasta de um projeto e digitar /setup-projeto).
5. Na mesma resposta, pergunte se quero montar a estrutura agora, nesta pasta, sem precisar reabrir nada. Se eu disser sim, leia o SKILL.md que você acabou de criar e siga as instruções dele aqui.

Não instale mais nada, não faça commit e não mexa em nenhum outro arquivo.

---------------------------- INÍCIO DA SKILL ----------------------------
---
name: setup-projeto
description: "Monta a documentação e o contexto de um projeto para o Claude Code, com um CLAUDE.md na raiz e um vault Obsidian (em docs/ ou na raiz) com hot, index, log, templates e pastas de decisões, pesquisa, guias, referência e projetos. Use quando o usuário digitar /setup-projeto ou pedir para fazer o setup do projeto, criar o CLAUDE.md, montar o vault ou organizar a documentação. Nunca sobrescreve nem apaga o que já existe."
---

# setup-projeto

Você vai montar a camada de documentação e contexto deste projeto: um CLAUDE.md na raiz e um "vault" (uma pasta de notas em Markdown, que dá para abrir no Obsidian) que você consulta antes de decidir e alimenta enquanto trabalha. O objetivo: toda sessão nova começa sabendo o que está em curso, o que já foi decidido e por quê, sem o usuário precisar explicar de novo.

Se a pasta já tem `_meta/hot.md` (em `docs/`, `notas/` ou na raiz), o setup já foi feito: diga o que existe e crie só o que faltar.

## Regras desta tarefa

- Nunca sobrescreva nem apague arquivo que já existe. Se já houver CLAUDE.md, acrescente as seções novas no fim, sem mexer no que está lá.
- Não faça commit nem push, e não instale nada.
- Tudo em português do Brasil.

## Passo 1: olhe a pasta antes de perguntar

Liste a pasta. Veja se há código (package.json, pyproject.toml, requirements.txt, go.mod, Cargo.toml, Makefile, src/), se já existem CLAUDE.md, README.md, docs/ ou .obsidian/, e quais arquivos .md estão soltos (não contam README, CHANGELOG, LICENSE, CONTRIBUTING, AGENTS e CLAUDE.md).

- Tem código: o vault fica em `docs/`. Se `docs/` já existe e é de outra ferramenta (site do MkDocs, Docusaurus, documentação gerada), sugira `notas/` no lugar.
- Só documentos: o vault fica na raiz.

Daqui em diante, V é a pasta do vault. Em todo caminho, `V/` e `V` viram `docs/` (ou `notas/`): `V/HOME.md` vira `docs/HOME.md`, `V_meta/hot.md` vira `docs/_meta/hot.md`. Com o vault na raiz, `V/` e `V` somem do caminho (`_meta/hot.md`); nas frases do CLAUDE.md escreva "vive na raiz do projeto" e o título vira `## Documentação (raiz do projeto)`. CLAUDE.md e README.md nunca contam como nota do vault, mesmo com o vault na raiz.

## Passo 2: uma rodada de perguntas, com sugestão pronta

Pergunte tudo de uma vez, já com a sua sugestão para o usuário só confirmar:

1. Nome do projeto (sugira o do manifesto ou o da pasta).
2. Uma frase dizendo para que ele serve (sugira a partir do README, se houver).
3. Onde fica o vault (sua sugestão do passo 1).
4. Se achou .md soltos: posso mover para `V/_inbox/`? (mostre a lista; o conteúdo não muda)

Se o usuário já disse isso ao chamar a skill, não pergunte.

## Passo 3: crie a estrutura

```
CLAUDE.md                      regras de trabalho (raiz do projeto)
.claude/skills/nota-vault/SKILL.md
V/HOME.md                      porta de entrada para humanos
V/_meta/hot.md                 contexto corrente, carregado em toda sessão
V/_meta/index.md               catálogo: uma linha por nota
V/_meta/log.md                 histórico, só acrescenta
V/_meta/templates/             um modelo por tipo de nota
V/_meta/anexos/                imagens, PDFs, binários
V/_meta/arquivo/               notas aposentadas (nota nunca é apagada)
V/_inbox/                      o que ainda não tem lugar
V/decisoes/  V/pesquisa/  V/guias/  V/referencia/  V/projetos/
```

- Ponha um `.gitkeep` em cada pasta que ficar vazia, para ela não sumir no git.
- Crie `V/.obsidian/templates.json` com `{"folder": "_meta/templates"}`, para o Obsidian achar os modelos.
- No `.gitignore` (crie ou acrescente, sem apagar nada): `V/.obsidian/workspace.json`.
- Se o usuário disse sim no Passo 2, mova os .md soltos para `V/_inbox/` agora, sem mudar o conteúdo. Nota em `_inbox/` pode ficar sem frontmatter até ser classificada.

### Tipos de nota

| type | pasta | nome do arquivo | campos extras |
|---|---|---|---|
| decisao | decisoes/ | DEC AAAA-MM Título.md | decisor, supersedes |
| pesquisa | pesquisa/ | ANL AAAA-MM Título.md | periodo, fonte_dados |
| guia | guias/ | título legível (Como fazer deploy.md) | - |
| referencia | referencia/ | título legível (Arquitetura.md) | - |
| projeto | projetos/ | PRJ Título.md | inicio, fim, meta |

### Frontmatter de toda nota

```yaml
---
type: decisao | pesquisa | guia | referencia | projeto
status: rascunho | ativo | concluido | superado | arquivado
created: AAAA-MM-DD
updated: AAAA-MM-DD
tags: [area/exemplo]
aliases: []
summary: "uma frase concreta, com os termos que alguém buscaria"
---
```

Mais os campos extras do tipo. Tags: de 1 a 3, no formato `prefixo/valor`, com os prefixos `area/`, `tech/` e `periodo/`.

As notas de sistema (HOME, hot, index, log) usam `type: referencia`, `status: ativo`, `tags: []` e dispensam Fontes. Os templates são modelos: `status: rascunho`, datas `{{date}}`, `tags: []`, `summary: ""`, e ficam fora das regras de nota.

### CLAUDE.md

Crie com o conteúdo abaixo, trocando NOME, FRASE e V. Na linha que começa com @, use `@docs/_meta/hot.md` se o vault está em docs/, ou `@_meta/hot.md` se está na raiz. Essa linha precisa ficar sozinha: é ela que faz o Claude Code carregar o hot em toda sessão.

~~~markdown
# NOME: regras para Claude

FRASE

Idioma: português do Brasil. Este arquivo tem as regras de trabalho; o conhecimento do projeto vive em `V` (vault Obsidian, legível também como texto puro).

## Contexto corrente

Carregado sozinho em toda sessão (máximo 500 palavras, só o período corrente). Se estiver velho ou contradizer o que o usuário diz, pergunte antes de seguir.

@V_meta/hot.md

## Como rodar e testar

- Instalar: (preencher)
- Rodar: (preencher)
- Testar: (preencher)

## Quando usar o vault

O vault só vale se for consultado e alimentado. Faça sem esperar pedido:

- **Antes de propor ou decidir algo**: busque em `V_meta/index.md` e com Grep (título e sinônimos) se já foi decidido, pesquisado ou tentado. Achou? Siga a nota ou diga explicitamente que vai contrariá-la.
- **Decidiu algo e descartou uma alternativa** (biblioteca, arquitetura, formato, regra de negócio): vira `DEC`.
- **Pesquisou ou comparou** opções, ferramentas, dados: vira `ANL`.
- **Descobriu como fazer algo que não é óbvio** (comando, armadilha, passo de deploy, erro e solução): vira guia, ou entra no guia que já existe.
- **Fato estável do projeto** (arquitetura, integração, glossário): vira referência.
- **Trabalho com começo, fim e meta**: vira `PRJ`; o hot aponta para ele.
- **Fim de um bloco de trabalho**: atualize `V_meta/hot.md` (o que está em curso, próximo passo, o que espera alguém).
- Na dúvida se vale registrar, pergunte em uma linha ("registro isso como DEC?"). O usuário disse "anota", "registra", "documenta"? Registre.

## Documentação (`V`)

- `HOME.md`: entrada humana. `_meta/index.md`: catálogo, 1 linha por nota (LEIA antes de criar nota). `_meta/log.md`: só acrescenta. `_meta/hot.md`: contexto corrente.
- `_inbox/`: o que ainda não tem lugar; sai na mesma sessão ou na seguinte. `_meta/arquivo/`: nota nunca é apagada, vem para cá com `status: arquivado`. `_meta/anexos/`: binários. `_meta/templates/`: modelo de cada tipo.
- Tipos: (cole aqui a tabela de tipos)

### Antes de criar nota

1. Leia `_meta/index.md` e busque pelo título e por sinônimos. Já existe nota equivalente? Atualize a existente; nunca crie variante. Nome novo é sinônimo? Vai para `aliases`.
2. Não escreva `[[wikilink]]` para nota que não existe. Sem lugar claro? `_inbox/`, nunca a raiz.

### Ao escrever

- Frontmatter obrigatório: `type, status, created, updated, tags, aliases, summary` (+ campos extras do tipo).
- `summary` é o que aparece no index e é o que o próximo agente lê para decidir se abre a nota: uma frase concreta.
- Tags: 1 a 3, `prefixo/valor`, prefixos `area/`, `tech/`, `periodo/`.
- Nome do arquivo = título legível e único; datas em ISO. Sem `: / \ # ^ [ ] |`.
- Nota autocontida: 2 ou 3 frases de contexto no início. Densa e curta, sem seção vazia. Pelo menos 1 wikilink para outra nota e **Fontes** no fim (caminho, URL ou "conversa Claude Code AAAA-MM-DD").
- Decisão mudou? Nova `DEC` com `supersedes: "[[antiga]]"`, a antiga vira `superado`.
- Explicar o jargão na primeira vez que aparece.

### Depois de escrever (mesmo turno)

1. Linke a nota de `HOME.md` ou de uma nota irmã, para ela não ficar solta.
2. Acrescente a linha dela em `_meta/index.md`, na seção da pasta: `- [[Nome da nota]]: summary`.
3. Acrescente no `_meta/log.md`: `- AAAA-MM-DD · criada|atualizada|arquivada · [[Nota]] · 1 frase`.
4. Mudou o que está em curso? Atualize `_meta/hot.md` e o `updated:` dele.

## Regras invioláveis

- Nunca commit, push ou deploy sem pedido explícito na mensagem.
- Segredos (chaves, senhas, tokens) nunca entram em arquivo versionado nem em nota. Cite só o nome da variável.
- Nunca apague nota: `status: arquivado` e mova para `_meta/arquivo/`.
- Dados pessoais de terceiros: só o público e o necessário.
~~~

### V/_meta/hot.md

Frontmatter de nota de sistema (summary: "Contexto do período corrente, máximo 500 palavras, carregado em toda sessão") e quatro seções: `## Agora`, `## Próximo passo`, `## Em espera`, `## Decisões a confirmar`. No topo, um aviso: "Só o período corrente, máximo 500 palavras. O que foi concluído sai daqui. Aponte para as notas com wikilink em vez de repetir o conteúdo." Preencha com o estado real do projeto que você viu no passo 1 (inclua o que foi para `_inbox/`).

### V/HOME.md

Frontmatter de nota de sistema. Título com o nome do projeto, a frase, um link para [[hot]], uma linha por pasta dizendo o que vive nela, e links para [[index]], [[log]] e para os templates.

### V/_meta/index.md e V/_meta/log.md

Frontmatter de nota de sistema nos dois. O index não lista a si mesmo e tem estas seções, nesta ordem, cada linha no formato `- [[Nota]]: summary`: `## Entrada` (HOME), `## _meta` (hot, log), `## _meta/templates`, `## decisoes`, `## pesquisa`, `## guias`, `## referencia`, `## projetos`, `## _inbox`. Seção sem nota fica com `- (vazio)`. Template entra como `- [[Template decisão]]: modelo de nota de decisão` (e assim por diante). Arquivo do `_inbox/` sem summary entra como `- [[nome]]: a classificar`. O log começa com a linha de hoje: `- AAAA-MM-DD · criada · [[HOME]] · estrutura inicial do vault` (cite ali os arquivos que foram para `_inbox/`).

### V/_meta/templates/

Um arquivo por tipo (`Template decisão.md`, `Template pesquisa.md`, `Template projeto.md`, `Template nota.md`), com o frontmatter do tipo e o esqueleto do corpo:

- decisao: contexto em 2 ou 3 frases, **Decisão** (1 frase), **Porquê** (bullets), **Consequências**, **Fontes**.
- pesquisa: contexto, **Achados** (com número e fonte), **Implicações**, **Fontes**.
- projeto: o que é e por quê agora, **Estado atual**, **Plano** (checklist), **Decisões e notas ligadas**, **Histórico** (`AAAA-MM-DD: evento`), **Fontes**.
- nota (guia e referência): `type:` vazio para preencher, contexto em 2 ou 3 frases, seções densas, **Fontes**.

Use `{{date}}` e `{{title}}` nos templates: o plugin Templates do Obsidian preenche sozinho.

### .claude/skills/nota-vault/SKILL.md

Uma skill local para o hábito de registrar não depender de memória:

~~~markdown
---
name: nota-vault
description: Criar, editar, mover ou arquivar qualquer nota .md do vault deste projeto, e consultar o vault antes de decidir. Use SEMPRE antes de escrever um .md ali; quando o usuário disser "anota", "registra", "documenta", "salva isso", "lembra disso"; quando surgir uma decisão com alternativa descartada, uma pesquisa ou comparação, ou uma descoberta não óbvia (comando, armadilha, erro e solução); e no fim de um bloco de trabalho, para atualizar o hot.
---

# nota-vault

As regras completas estão no CLAUDE.md da raiz. Passo a passo:

1. Antes: leia `_meta/index.md` e busque título e sinônimos. Existe? Atualize. Nunca crie variante.
2. Escolha o tipo pela tabela do CLAUDE.md; ele define pasta e nome. Sem lugar claro: `_inbox/`.
3. Escreva a partir do modelo em `_meta/templates/`: frontmatter completo, contexto no início, 1 wikilink no mínimo, Fontes no fim.
4. Depois, no mesmo turno: link de HOME ou de nota irmã, linha no index, linha no log, hot atualizado se mudou o que está em curso.
5. Antes de dizer que terminou: todo wikilink aponta para nota que existe e toda nota está no index.
~~~

## Passo 4: feche

1. Preencha "Como rodar e testar" no CLAUDE.md com o que encontrou (scripts do package.json, Makefile, README). Projeto sem código: "Instalar: nada", "Rodar: abrir a pasta do vault no Obsidian" e "Testar: nada". O que não der para saber fica "(preencher)".
2. Confira: toda nota fora de `_inbox/` e de `_meta/templates/` tem frontmatter completo, todo `[[wikilink]]` aponta para nota que existe, e o index lista todas as notas.
3. Termine com um resumo de até 5 linhas: o que foi criado, como abrir no Obsidian (File > Open vault > pasta V), o que ficou "(preencher)", quantos arquivos foram para `_inbox/`, e que nada foi commitado. Avise que o CLAUDE.md passa a valer na próxima sessão do Claude Code nesta pasta.

----------------------------- FIM DA SKILL ------------------------------
````

Licença MIT, sem garantia: confira o que foi criado antes de fazer commit. Feito por O Dev Ruan (Instagram [@o_devruan](https://www.instagram.com/o_devruan/), TikTok [@odevruan](https://www.tiktok.com/@odevruan)).
