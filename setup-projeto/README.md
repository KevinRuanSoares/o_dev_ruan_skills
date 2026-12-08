# setup-projeto

Skill do Claude Code que monta, numa passada, a documentação e o contexto de qualquer projeto: um `CLAUDE.md` na raiz e um vault do Obsidian (uma pasta de notas em Markdown) que o Claude lê antes de agir. No vault ficam decisões, pesquisas, guias, referências e projetos, cada tipo na sua pasta, mais um "contexto corrente" que entra sozinho em toda sessão nova.

Serve para projeto de código ou só de documentos (conteúdo, consultoria, estudo).

## O que precisa

- [Claude Code](https://docs.claude.com/claude-code) instalado.
- Python 3 (só a biblioteca padrão, nada para instalar).
- Obsidian é opcional: o vault é texto puro e funciona sem ele.

## Instalar

1. Copie esta pasta `setup-projeto` para `~/.claude/skills/` (no Windows, `%USERPROFILE%\.claude\skills\`). Deve ficar `~/.claude/skills/setup-projeto/SKILL.md`. O passo a passo está no [README do repositório](../README.md).
2. Feche e abra o Claude Code, entre na pasta do projeto e digite `/setup-projeto`.

Sem Python? Use o [PROMPT.md](PROMPT.md): você cola no Claude Code e ele instala uma versão leve da mesma skill.

## O que acontece

1. A skill olha a pasta (tem código? já tem `CLAUDE.md`? já tem `.md` solto?).
2. Faz uma rodada de perguntas com respostas sugeridas: nome, propósito, onde fica o vault, módulos e perfil.
3. Mostra a lista do que vai criar e só então cria. **Nunca sobrescreve nem apaga arquivo seu**, e não faz commit.
4. Valida o vault (zero erros) e diz como abrir no Obsidian (File > Open vault).

Módulos: `obsidian` (configuração do Obsidian), `validador` (hooks que validam cada nota e mantêm índice e log sozinhos), `sessoes` (nota de fim de sessão). Perfis opcionais: `produto` (entregas, incidentes, runbooks) e `consultoria` (clientes, comercial, conteúdo, pessoas).

Os hooks do módulo `validador` só começam a valer na sessão seguinte do Claude Code naquela pasta.

## Licença

MIT (arquivo `LICENSE`): pode usar, mudar e repassar. Sem garantia: confira o que a skill cria antes de versionar.
