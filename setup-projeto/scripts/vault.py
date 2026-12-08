#!/usr/bin/env python3
"""Validador e indexador generico de um vault de documentacao (Obsidian + Claude Code).

Le as regras de `<vault>/_meta/vault.json` (tipos, pastas, prefixos, tags, campos extras).
Nao tem nada de projeto hardcoded: o mesmo script serve qualquer vault gerado pela skill setup-projeto.

Uso:
  vault.py check [--vault DIR] [arquivo.md ...]   valida as notas dadas (ou todas). Sai com 2 se houver erro.
  vault.py index [--vault DIR]                    regenera _meta/index.md a partir dos summaries.
  vault.py hook  [--vault DIR]                    modo PostToolUse: le o JSON do Claude Code no stdin,
                                                  valida o .md tocado, mantem index e log da nota nova
                                                  sozinho e devolve erros (exit 2) ou lembretes.
  vault.py inicio [--vault DIR]                   modo SessionStart: marca o inicio da sessao, injeta o
                                                  hot.md se o CLAUDE.md nao o importa e avisa se esta velho.
  vault.py fim   [--vault DIR]                    modo Stop: se nasceu nota ou mudou DEC/PRJ nesta sessao e o
                                                  hot.md ficou para tras, pede (uma vez) o refresh do hot.

Descoberta do vault, quando --vault nao e dado: sobe a partir do script ate achar a raiz do projeto
(pasta que contem `.claude/`), e procura `_meta/vault.json` nela ou em `docs/`.
"""
import datetime
import unicodedata
import json
import os
import pathlib
import re
import sys
import time

TODAY = datetime.date.today().isoformat()
BAD_CHARS = re.compile(r'[:/\\#^\[\]|]')
LINK = re.compile(r'\[\[([^\]|#]+)(?:[#|][^\]]*)?\]\]')
DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
REQUIRED = ('type', 'status', 'created', 'updated', 'tags', 'summary')
DEFAULT_IGNORE = ['.git', '.obsidian', '.claude', 'node_modules', '.venv', 'venv', 'dist', 'build',
                  '__pycache__', '.playwright-mcp', '_meta/arquivo', '_meta/templates', '_meta/anexos']
DEFAULT_META = ['_meta/index.md', '_meta/log.md', '_meta/hot.md', '_meta/fechamentos.md']
STATE = '.claude/.nota-vault-sessao.json'
HOT_MAX_PALAVRAS = 500


# ---------- descoberta e configuracao ----------

def find_project_root(start):
    for p in [start] + list(start.parents):
        if (p / '.claude').is_dir() or (p / '.git').is_dir():
            return p
    return start


def find_vault(arg):
    if arg:
        v = pathlib.Path(arg).expanduser()
        v = v if v.is_absolute() else pathlib.Path.cwd() / v
        if not (v / '_meta/vault.json').exists():
            sys.exit(f'vault.py: nao achei _meta/vault.json em {v}')
        return v.resolve()
    here = pathlib.Path(__file__).resolve().parent
    root = find_project_root(here)
    for cand in (root, root / 'docs', pathlib.Path.cwd(), pathlib.Path.cwd() / 'docs'):
        if (cand / '_meta/vault.json').exists():
            return cand.resolve()
    sys.exit('vault.py: nao achei _meta/vault.json (use --vault DIR)')


def load_config(vault):
    cfg = json.loads((vault / '_meta/vault.json').read_text(encoding='utf-8'))
    cfg.setdefault('tipos', {})
    cfg.setdefault('status', ['rascunho', 'ativo', 'concluido', 'superado', 'arquivado'])
    cfg.setdefault('tags_prefixos', [])
    cfg.setdefault('tags_max', 3)
    cfg.setdefault('min_links', 1)
    cfg.setdefault('ignorar', [])
    cfg.setdefault('sem_travessao', False)
    cfg.setdefault('exigir_fontes', True)
    cfg.setdefault('auto_index', True)        # hook regenera _meta/index.md a cada nota escrita
    cfg.setdefault('auto_log', True)          # hook escreve a linha "criada" no log quando a nota nasce
    cfg.setdefault('hot_lembrete', True)      # Stop pede refresh do hot quando o trabalho da sessao o deixou velho
    cfg.setdefault('hot_dias', 7)             # SessionStart avisa se o hot passou disso sem atualizacao
    cfg.setdefault('hot_gatilho', ['decisao', 'projeto'])  # tipos cuja edicao (nao so criacao) pede refresh
    cfg['ignorar'] = list(dict.fromkeys(DEFAULT_IGNORE + cfg['ignorar'] + ['CLAUDE.md']))
    cfg['meta'] = DEFAULT_META
    return cfg


# ---------- parsing ----------

def frontmatter(text):
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    if not m:
        return None, text
    fm = {}
    for line in m.group(1).splitlines():
        mm = re.match(r'^([A-Za-z_]+):\s*(.*)$', line)
        if mm:
            fm[mm.group(1)] = mm.group(2).strip()
    return fm, text[m.end():]


def parse_list(v):
    v = (v or '').strip()
    if v.startswith('['):
        return [x.strip().strip('"\'') for x in v[1:-1].split(',') if x.strip()]
    return [v.strip('"\'')] if v else []


def strip_code(text):
    out, fence = [], None
    for line in text.splitlines():
        m = re.match(r'^\s*(`{3,})', line)
        if fence is None and m:
            fence = len(m.group(1)); continue
        if fence is not None:
            if m and len(m.group(1)) >= fence:
                fence = None
            continue
        out.append(line)
    return re.sub(r'`[^`\n]*`', '', '\n'.join(out))


def nfc(s):
    """Nome na forma composta. Disco FAT32/exFAT no macOS devolve nome acentuado decomposto (NFD) e o link da nota vem composto."""
    return unicodedata.normalize('NFC', s)


def oculto(p):
    """Arquivo `._nome` que o macOS cria em disco FAT32/exFAT para guardar atributos: nao e nota."""
    return p.name.startswith('._')


def links_in(text):
    out = []
    for m in LINK.finditer(strip_code(text)):
        t = m.group(1).strip()
        if t.endswith('.md'):
            t = t[:-3]
        out.append(nfc(t.split('/')[-1]))
    return out


# ---------- vault ----------

class Vault:
    def __init__(self, root, cfg):
        self.root, self.cfg = root, cfg
        self.names, self.texts, self.fms = {}, {}, {}
        for p, rel in self.all_notes():
            text = p.read_text(encoding='utf-8', errors='replace')
            self.texts[rel] = text
            fm, _ = frontmatter(text)
            self.fms[rel] = fm or {}
            self.names[nfc(p.stem)] = rel
            for a in parse_list((fm or {}).get('aliases', '')):
                self.names.setdefault(nfc(a), rel)
        tpl = root / '_meta/templates'
        if tpl.is_dir():
            for p in tpl.glob('*.md'):
                if not oculto(p):
                    self.names.setdefault(nfc(p.stem), '_meta/templates/' + nfc(p.name))
        self.names.setdefault('CLAUDE', 'CLAUDE.md')
        self.index_text = strip_code(self.texts.get('_meta/index.md', ''))
        self.log_text = self.texts.get('_meta/log.md', '')
        # quem linka para quem (para detectar nota orfa)
        self.inbound = {}
        for rel, text in self.texts.items():
            if rel in self.cfg['meta']:
                continue
            for l in set(links_in(text)):
                self.inbound.setdefault(l, set()).add(rel)

    def rel_of(self, p):
        return nfc(p.resolve().relative_to(self.root).as_posix())

    def skipped(self, rel):
        return any(rel == s or rel.startswith(s.rstrip('/') + '/') for s in self.cfg['ignorar'])

    def all_notes(self):
        for p in sorted(self.root.rglob('*.md')):
            if oculto(p):
                continue
            rel = self.rel_of(p)
            if not self.skipped(rel):
                yield p, rel

    def folder_of_type(self, t):
        return (self.cfg['tipos'].get(t) or {}).get('pasta')

    def check(self, rel):
        cfg = self.cfg
        errors, warns = [], []
        text = self.texts.get(rel)
        if text is None:
            if self.skipped(rel):
                return [], ['fora do escopo do validador (pasta ignorada em vault.json)']
            return ['arquivo nao encontrado no vault'], []
        stem = pathlib.Path(rel).stem
        top = rel.split('/')[0] if '/' in rel else ''
        fm, body = frontmatter(text)
        inbox = top == '_inbox'

        if BAD_CHARS.search(stem):
            errors.append('nome de arquivo com caractere proibido (: / \\ # ^ [ ] |)')
        if fm is None:
            (warns if inbox else errors).append('sem frontmatter (--- no inicio)')
            return errors, warns
        for k in REQUIRED:
            if k not in fm:
                errors.append(f'falta a chave `{k}` no frontmatter')
        t = fm.get('type')
        spec = cfg['tipos'].get(t)
        if spec is None:
            errors.append(f'type invalido: {t!r} (validos: {", ".join(sorted(cfg["tipos"]))})')
        if fm.get('status') not in cfg['status']:
            errors.append(f"status invalido: {fm.get('status')!r}")
        for k in ('created', 'updated'):
            if k in fm and not DATE.match(fm[k].strip('"')):
                errors.append(f'`{k}` fora do formato AAAA-MM-DD: {fm[k]}')
        tags = parse_list(fm.get('tags', ''))
        if not tags and rel not in cfg['meta'] and rel != 'HOME.md':
            warns.append('sem tags')
        if len(tags) > cfg['tags_max']:
            errors.append(f'mais de {cfg["tags_max"]} tags ({len(tags)})')
        if cfg['tags_prefixos']:
            for tag in tags:
                if tag.split('/')[0] not in cfg['tags_prefixos'] or '/' not in tag:
                    errors.append(f'tag fora da convencao `prefixo/valor` ({", ".join(cfg["tags_prefixos"])}): {tag}')
        if not fm.get('summary', '').strip('"\' '):
            errors.append('summary vazio')
        if spec:
            for k in spec.get('campos', []):
                if k not in fm:
                    errors.append(f'`{t}` sem a chave `{k}`')
            exp = spec.get('pasta')
            if exp and top not in (exp, '_meta', '_inbox') and rel != 'HOME.md':
                errors.append(f'nota do tipo `{t}` deveria estar em `{exp}/`, esta em `{top or "(raiz)"}/`')
            pre = spec.get('prefixo')
            if pre and top == exp and not re.match(pre, stem):
                # nota de apoio dentro da pasta do tipo (subpasta) so avisa
                (warns if '/' in rel[len(exp) + 1:] or spec.get('prefixo_opcional') else errors).append(
                    f'nome deveria casar com o prefixo do tipo `{t}` ({pre})')
            if spec.get('imutavel') and fm.get('status') == 'superado' and not fm.get('supersedes', '').strip('"'):
                pass  # a nova e que aponta supersedes
        if rel == '_meta/hot.md':
            n = len(strip_code(body).split())
            if n > HOT_MAX_PALAVRAS:
                warns.append(f'hot.md com {n} palavras (maximo {HOT_MAX_PALAVRAS}): tire o que ja foi concluido')
        if rel in cfg['meta']:
            return errors, warns

        links = links_in(body)
        if len(set(links)) < cfg['min_links']:
            (warns if inbox else errors).append(f'so {len(set(links))} wikilink(s) de saida; minimo {cfg["min_links"]}')
        broken = sorted({l for l in links if l not in self.names})
        if broken:
            errors.append('wikilink para nota inexistente: ' + ', '.join(f'[[{b}]]' for b in broken))
        if cfg['sem_travessao'] and '—' in strip_code(body):
            warns.append('travessao "—" no corpo; use dois-pontos, virgula ou " - "')
        if cfg['exigir_fontes'] and rel != 'HOME.md' and not inbox \
                and not re.search(r'(^#+\s*Fontes|\*\*Fontes)', body, re.M | re.I):
            warns.append('sem secao **Fontes** (caminho, URL ou "conversa Claude Code AAAA-MM-DD")')
        if fm.get('status') == 'arquivado' and not rel.startswith('_meta/arquivo/') and '/arquivados/' not in rel:
            errors.append('status arquivado mas a nota nao esta em _meta/arquivo/')

        if rel != '_meta/index.md' and f'[[{stem}]]' not in self.index_text:
            (warns if inbox else errors).append('nao esta listada em _meta/index.md')
        if rel != 'HOME.md' and not inbox and stem not in self.inbound and top not in ('_meta', 'sessoes'):
            warns.append('nota orfa: nenhuma outra nota (HOME, hub, irma) linka para ela')
        if f'[[{stem}]]' not in self.log_text:
            warns.append('nenhuma linha em _meta/log.md cita esta nota')
        return errors, warns

    def write_index(self):
        tipos_order = [s.get('pasta') for s in self.cfg['tipos'].values() if s.get('pasta')]
        order = ['_meta'] + tipos_order + ['_inbox']
        groups = {}
        for rel, fm in self.fms.items():
            if rel == '_meta/index.md':
                continue
            top = rel.split('/')[0] if '/' in rel else '(raiz)'
            groups.setdefault(top, []).append((pathlib.Path(rel).stem, fm.get('summary', '').strip('"')))
        old = self.fms.get('_meta/index.md', {})
        lines = ['---', 'type: referencia', 'status: ativo', f"created: {old.get('created', TODAY)}",
                 f'updated: {TODAY}', 'tags: []', 'aliases: [Catálogo, Catálogo de notas, index]',
                 'summary: "Catálogo do vault: uma linha por nota, com resumo. Ler antes de criar nota."', '---', '',
                 '# Catálogo de notas', '',
                 'Uma linha por nota: `[[Nota]] · resumo` (o resumo vem do `summary` do frontmatter). '
                 'Gerado pelo hook do validador a cada nota escrita, ou à mão com `vault.py index`: '
                 'não edite este arquivo, edite o `summary` da nota.', '']
        keys = ['(raiz)'] + [k for k in order if k in groups] + sorted(k for k in groups if k not in order and k != '(raiz)')
        for k in keys:
            if k not in groups:
                continue
            lines += [f'## {k}', '']
            for stem, summ in sorted(groups[k], key=lambda x: x[0].lower()):
                lines.append(f'- [[{stem}]] · {summ or "(sem resumo)"}')
            lines.append('')
        new = '\n'.join(lines).rstrip() + '\n'
        p = self.root / '_meta/index.md'
        old_text = p.read_text(encoding='utf-8') if p.exists() else None
        # so reescreve se mudou algo alem da data (evita tocar o arquivo a cada edicao)
        same = old_text is not None and re.sub(r'^updated: .*$', '', old_text, flags=re.M) == \
            re.sub(r'^updated: .*$', '', new, flags=re.M)
        self.index_changed = not same
        if not same:
            p.write_text(new, encoding='utf-8')
        return sum(len(v) for v in groups.values())


def report(vault, rels):
    n_err = 0
    for rel in rels:
        errors, warns = vault.check(rel)
        n_err += len(errors)
        if errors or warns:
            print(rel)
            for e in errors:
                print(f'  ERRO  {e}')
            for w in warns:
                print(f'  aviso {w}')
    print(f'== {len(rels)} nota(s), {n_err} erro(s)')
    return n_err


def main(argv):
    args = argv[1:]
    vault_arg = None
    if '--vault' in args:
        i = args.index('--vault')
        vault_arg = args[i + 1]
        del args[i:i + 2]
    cmd = args[0] if args else 'check'
    root = find_vault(vault_arg)
    cfg = load_config(root)

    if cmd == 'index':
        n = Vault(root, cfg).write_index()
        print(f'== {root / "_meta/index.md"} regenerado com {n} notas')
        return 0
    if cmd == 'check':
        v = Vault(root, cfg)
        if len(args) > 1:
            rels = []
            for a in args[1:]:
                p = pathlib.Path(a)
                p = p if p.is_absolute() else pathlib.Path.cwd() / p
                try:
                    rels.append(v.rel_of(p))
                except ValueError:
                    print(f'{a}: fora do vault {root}'); return 2
        else:
            rels = list(v.texts)
        return 2 if report(v, rels) else 0
    if cmd == 'hook':
        try:
            data = json.load(sys.stdin)
        except Exception:
            return 0
        fp = (data.get('tool_input') or {}).get('file_path') or (data.get('tool_response') or {}).get('filePath') or ''
        if not fp.endswith('.md'):
            return 0
        v = Vault(root, cfg)
        try:
            rel = v.rel_of(pathlib.Path(fp))
        except ValueError:
            return 0
        if v.skipped(rel) or not (root / rel).exists():
            return 0
        auto = auto_index(v, rel)
        if auto:
            v = Vault(root, cfg)
        errors, warns = v.check(rel)
        # a linha do log so entra quando a nota passa no schema: nota quebrada nao deixa rastro no log
        if not errors and auto_log(v, rel):
            auto.append('log')
            v = Vault(root, cfg)
            errors, warns = v.check(rel)
        feito = f' (feito sozinho: {", ".join(auto)}; não edite index/log à mão)' if auto else ''
        if errors:
            msg = [f'nota-vault: `{rel}` viola as regras do vault (CLAUDE.md / _meta/vault.json){feito}. Corrija antes de seguir:']
            msg += [f'- ERRO: {e}' for e in errors] + [f'- aviso: {w}' for w in warns]
            print('\n'.join(msg), file=sys.stderr)
            return 2
        if warns or auto:
            ctx = f'nota-vault: `{rel}` passou no schema{feito}.'
            if warns:
                ctx += ' Pendencias: ' + '; '.join(warns)
            print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse', 'additionalContext': ctx}}))
        return 0
    if cmd == 'inicio':
        return cmd_inicio(root, cfg)
    if cmd == 'fim':
        return cmd_fim(root, cfg)
    print(__doc__)
    return 1


# ---------- manutencao automatica e ciclo da sessao ----------

def _summary(v, rel):
    return (v.fms.get(rel) or {}).get('summary', '').strip('"\' ')


def _automatizavel(v, rel):
    return rel not in v.cfg['meta'] and not rel.startswith('_meta/') and bool(_summary(v, rel))


def auto_index(v, rel):
    """Depois de um Write/Edit numa nota: index sempre em dia (so reescreve se mudou)."""
    if not v.cfg['auto_index'] or not _automatizavel(v, rel):
        return []  # sem summary o check ja acusa; nao poluir o index
    v.write_index()
    return ['index'] if getattr(v, 'index_changed', False) else []


def auto_log(v, rel):
    """Primeira linha do log de uma nota: 'criada' se nasceu hoje, senao 'atualizada'."""
    stem = pathlib.Path(rel).stem
    log = v.root / '_meta/log.md'
    if not v.cfg['auto_log'] or not _automatizavel(v, rel) or f'[[{stem}]]' in v.log_text or not log.exists():
        return False
    verbo = 'criada' if (v.fms.get(rel) or {}).get('created', '').strip('"') == TODAY else 'atualizada'
    cur = log.read_text(encoding='utf-8')
    log.write_text(cur.rstrip('\n') + f'\n- {TODAY} · {verbo} · [[{stem}]] · {_summary(v, rel)}\n', encoding='utf-8')
    return True


def project_dir(vault, cfg):
    env = os.environ.get('CLAUDE_PROJECT_DIR')
    if env:
        return pathlib.Path(env)
    return vault.parent if cfg.get('vault') == 'docs' else vault


def vault_prefix(vault, proj):
    try:
        rel = vault.resolve().relative_to(proj.resolve()).as_posix()
    except ValueError:
        return str(vault) + '/'
    return '' if rel == '.' else rel + '/'


def iter_notes(vault, cfg):
    v = Vault.__new__(Vault)
    v.root, v.cfg = vault, cfg
    return v.all_notes()


def read_stdin_json():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def cmd_inicio(root, cfg):
    data = read_stdin_json()
    proj = project_dir(root, cfg)
    pre = vault_prefix(root, proj)
    state = proj / STATE
    # startup/clear abrem sessao nova; resume/compact continuam a mesma
    if data.get('source', 'startup') in ('startup', 'clear') or not state.exists():
        try:
            state.parent.mkdir(parents=True, exist_ok=True)
            state.write_text(json.dumps({'inicio': time.time(),
                                         'notas': sorted(rel for _, rel in iter_notes(root, cfg))}), encoding='utf-8')
        except OSError:
            pass
    msg = []
    hot = root / '_meta/hot.md'
    if hot.exists():
        fm, body = frontmatter(hot.read_text(encoding='utf-8'))
        claude = proj / 'CLAUDE.md'
        importa = claude.exists() and re.search(r'^@\S*_meta/hot\.md\s*$', claude.read_text(encoding='utf-8'), re.M)
        if not importa:
            msg.append(f'Contexto corrente (`{pre}_meta/hot.md`):\n' + body.strip())
        datas = [datetime.date.fromtimestamp(hot.stat().st_mtime)]
        try:
            datas.append(datetime.date.fromisoformat((fm or {}).get('updated', '').strip('"')))
        except ValueError:
            pass
        dias = (datetime.date.today() - max(datas)).days
        if dias > cfg['hot_dias']:
            msg.append(f'`{pre}_meta/hot.md` está há {dias} dias sem atualização: antes de confiar nele, confirme com '
                       'o usuário o que ainda vale e atualize.')
        n = len(strip_code(body).split())
        if n > HOT_MAX_PALAVRAS:
            msg.append(f'`{pre}_meta/hot.md` tem {n} palavras (máximo {HOT_MAX_PALAVRAS}): tire o que já foi concluído.')
    else:
        msg.append(f'Falta `{pre}_meta/hot.md` (contexto corrente). Crie a partir de `_meta/templates/`.')
    inbox = root / '_inbox'
    n_inbox = len([p for p in inbox.glob('*.md') if not oculto(p)]) if inbox.is_dir() else 0
    if n_inbox:
        msg.append(f'{n_inbox} nota(s) em `{pre}_inbox/` esperando triagem.')
    if msg:
        msg.append(f'Rotina: antes de propor algo, busque em `{pre}_meta/index.md` se já foi decidido; decisão, '
                   'pesquisa ou descoberta não óbvia vira nota (skill nota-vault).')
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'SessionStart',
                                                 'additionalContext': 'nota-vault:\n' + '\n'.join(msg)}}))
    return 0


def cmd_fim(root, cfg):
    data = read_stdin_json()
    if data.get('stop_hook_active') or not cfg['hot_lembrete']:
        return 0  # ja lembrou neste ciclo: nunca prender o Claude em loop
    proj = project_dir(root, cfg)
    try:
        state = json.loads((proj / STATE).read_text(encoding='utf-8'))
        inicio, antes = float(state['inicio']), set(state['notas'])
    except (OSError, ValueError, KeyError, TypeError):
        return 0
    pastas_gatilho = {cfg['tipos'][t].get('pasta') for t in cfg['hot_gatilho'] if t in cfg['tipos']}
    mudou = []
    for p, rel in iter_notes(root, cfg):
        top = rel.split('/')[0] if '/' in rel else ''
        if top in ('_meta', '_inbox') or rel == 'HOME.md':
            continue
        mt = p.stat().st_mtime
        if mt > inicio and (rel not in antes or top in pastas_gatilho):
            mudou.append((mt, rel))
    if not mudou:
        return 0
    hot = root / '_meta/hot.md'
    if hot.exists() and hot.stat().st_mtime >= max(mt for mt, _ in mudou):
        return 0
    pre = vault_prefix(root, proj)
    notas = ', '.join(f'`{r}`' for _, r in sorted(mudou)[-5:])
    reason = (f'nota-vault: nesta sessão nasceram ou mudaram notas que pesam no contexto ({notas}) e '
              f'`{pre}_meta/hot.md` ficou para trás. Atualize o hot agora (Agora / Próximo passo / Em espera / '
              f'Decisões a confirmar, máximo {HOT_MAX_PALAVRAS} palavras, só o período corrente, aponte para as '
              'notas com wikilink). Se o contexto corrente não mudou, só atualize `updated:` no frontmatter. '
              'Depois termine normalmente.')
    print(json.dumps({'decision': 'block', 'reason': reason}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
