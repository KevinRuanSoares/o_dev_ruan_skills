# O Dev Ruan · skills para Claude Code

Skills e prompts que eu uso no dia a dia com o [Claude Code](https://docs.claude.com/claude-code), abertos para quem acompanha o conteúdo: Instagram [@o_devruan](https://www.instagram.com/o_devruan/) e TikTok [@odevruan](https://www.tiktok.com/@odevruan).

## setup-projeto

Monta em qualquer projeto a estrutura que faz o Claude lembrar do projeto de uma conversa para a outra: um `CLAUDE.md` com as regras e um vault (pasta de notas em Markdown, que abre no Obsidian) onde o Claude registra decisões, pesquisas e guias, mais um "contexto corrente" que entra sozinho em toda sessão nova.

Serve para projeto de código e para pasta só de documentos (conteúdo, estudo, consultoria).

### Jeito 1: colar um prompt (mais fácil)

Não precisa instalar nada.

1. Abra o [setup-projeto/PROMPT.md](setup-projeto/PROMPT.md) e copie o bloco.
2. Cole no Claude Code e mande. Ele instala o comando `/setup-projeto` e pergunta se você quer montar a estrutura já.

### Jeito 2: skill completa

Traz um validador em Python que confere cada nota e hooks que mantêm o índice e o log sozinhos. Precisa de git e Python 3 (só a biblioteca padrão).

Cole no Claude Code:

```text
Instale a skill setup-projeto do repositório https://github.com/KevinRuanSoares/o_dev_ruan_skills: clone numa pasta temporária e copie a pasta setup-projeto para ~/.claude/skills/. Se ~/.claude/skills/setup-projeto já existir, não sobrescreva: me pergunte antes.
```

Ou rode no terminal (macOS e Linux):

```bash
git clone https://github.com/KevinRuanSoares/o_dev_ruan_skills.git
mkdir -p ~/.claude/skills && cp -R o_dev_ruan_skills/setup-projeto ~/.claude/skills/
```

No Windows, a pasta de destino é `%USERPROFILE%\.claude\skills\`.

Depois feche e abra o Claude Code, entre na pasta do projeto e digite `/setup-projeto`.

### Qual escolher

| | Prompt | Skill completa |
|---|---|---|
| Precisa instalar | nada | git e Python 3 |
| Estrutura do vault | igual | igual |
| Índice e log das notas | o Claude mantém pelas regras | hook automático |
| Validação das notas | o Claude confere no fim | script, a cada nota |
| Módulos e perfis extras | não | sim (sessões, produto, consultoria) |

### O que ela cria

```
CLAUDE.md                  regras de trabalho, carrega o contexto corrente
.claude/skills/nota-vault/ skill que ensina o Claude a registrar notas
docs/  (ou a raiz, se a pasta não tem código)
├── HOME.md                porta de entrada
├── _meta/hot.md           contexto corrente: o que está em curso
├── _meta/index.md         catálogo, uma linha por nota
├── _meta/log.md           histórico
├── _meta/templates/       modelo de cada tipo de nota
├── _inbox/                o que ainda não tem lugar
└── decisoes/  pesquisa/  guias/  referencia/  projetos/
```

## Segurança

- Nada aqui pede chave, senha ou token, e nada manda dado para fora: tudo roda na sua máquina.
- A skill nunca sobrescreve nem apaga arquivo seu e não faz commit.
- É texto e Python simples: leia antes de rodar, como qualquer coisa que você baixa da internet.

## Licença

[MIT](LICENSE): pode usar, mudar e repassar. Sem garantia: confira o que foi criado antes de versionar.
