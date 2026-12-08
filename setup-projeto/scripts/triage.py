#!/usr/bin/env python3
"""Triagem de .md soltos: move para `<vault>/_inbox/` e registra no index e no log. Nunca reescreve conteudo.

Uso:
  triage.py --dir PASTA [--vault docs|raiz] [--apply] [--incluir CAMINHO ...] [--excluir CAMINHO ...]

Sem --apply e so um relatorio (dry-run). Com --apply, move com `git mv` quando o arquivo esta versionado,
senao com rename comum. Conflito de nome: o nome ganha o prefixo da pasta de origem.

O que entra na triagem: todo .md do projeto que (a) nao esta dentro de uma pasta de tipo do vault,
(b) nao e CLAUDE.md, README.md, CHANGELOG.md, LICENSE.md, CONTRIBUTING.md, AGENTS.md e
(c) nao esta em pasta ignorada (.git, node_modules, .venv, .claude, .obsidian, dist, build).
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import sys

TODAY = datetime.date.today().isoformat()
KEEP = {'CLAUDE.md', 'README.md', 'CHANGELOG.md', 'LICENSE.md', 'CONTRIBUTING.md', 'AGENTS.md', 'HOME.md'}
IGNORE = {'.git', 'node_modules', '.venv', 'venv', '.claude', '.obsidian', 'dist', 'build', '__pycache__', '.playwright-mcp'}


def git_tracked(root, p):
    try:
        r = subprocess.run(['git', '-C', str(root), 'ls-files', '--error-unmatch', str(p.relative_to(root))],
                           capture_output=True, text=True)
        return r.returncode == 0
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dir', default='.')
    ap.add_argument('--vault', choices=['docs', 'raiz'], default=None, help='padrao: detecta pelo _meta/vault.json')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--incluir', nargs='*', default=[], help='so estes caminhos (relativos ao projeto)')
    ap.add_argument('--excluir', nargs='*', default=[], help='nunca estes caminhos ou pastas')
    a = ap.parse_args()

    root = pathlib.Path(a.dir).expanduser().resolve()
    if a.vault is None:
        a.vault = 'docs' if (root / 'docs/_meta/vault.json').exists() else 'raiz'
    vault = root / 'docs' if a.vault == 'docs' else root
    cfg_p = vault / '_meta/vault.json'
    if not cfg_p.exists():
        sys.exit(f'triage.py: rode o scaffold antes; nao achei {cfg_p}')
    cfg = json.loads(cfg_p.read_text(encoding='utf-8'))
    vault_folders = {s['pasta'] for s in cfg['tipos'].values() if s.get('pasta')} | {'_meta', '_inbox'}
    inbox = vault / '_inbox'
    excl = [root / e for e in a.excluir]

    cands = []
    for p in sorted(root.rglob('*.md')):
        rel = p.relative_to(root)
        parts = rel.parts
        if any(x in IGNORE for x in parts) or p.name in KEEP:
            continue
        if any(p == e or e in p.parents for e in excl):
            continue
        if a.incluir and not any(rel.as_posix() == i or rel.as_posix().startswith(i.rstrip('/') + '/') for i in a.incluir):
            continue
        # dentro do vault e ja numa pasta de tipo? fica
        try:
            vrel = p.relative_to(vault)
            if vrel.parts and vrel.parts[0] in vault_folders:
                continue
        except ValueError:
            pass
        cands.append(p)

    if not cands:
        print('== nada para triar'); return 0

    plan, used = [], {x.name for x in inbox.glob('*.md')} if inbox.exists() else set()
    for p in cands:
        name = p.name
        if name in used:
            name = f'{p.parent.name} - {p.name}' if p.parent != root else f'raiz - {p.name}'
        used.add(name)
        plan.append((p, inbox / name))

    tag = '' if a.apply else '[dry-run] '
    print(f'{tag}{len(plan)} arquivo(s) -> {inbox.relative_to(root)}/')
    for src, dst in plan:
        print(f'  {src.relative_to(root)}  ->  _inbox/{dst.name}')
    if not a.apply:
        print('== rode com --apply para mover (confirme com o usuario antes)'); return 0

    inbox.mkdir(parents=True, exist_ok=True)
    moved = []
    for src, dst in plan:
        if git_tracked(root, src):
            subprocess.run(['git', '-C', str(root), 'mv', str(src.relative_to(root)), str(dst.relative_to(root))], check=True)
        else:
            src.rename(dst)
        moved.append((src.relative_to(root).as_posix(), dst.stem))

    # index e log
    idx = vault / '_meta/index.md'
    text = idx.read_text(encoding='utf-8') if idx.exists() else ''
    if '## _inbox' not in text:
        text = text.rstrip('\n') + '\n\n## _inbox\n\n'
    lines = [f'- [[{stem}]] · (triagem pendente; veio de `{orig}`)' for orig, stem in moved if f'[[{stem}]]' not in text]
    text = text.rstrip('\n') + '\n' + '\n'.join(lines) + '\n'
    idx.write_text(text, encoding='utf-8')
    log = vault / '_meta/log.md'
    entry = f'- {TODAY} · triagem · ' + ', '.join(f'[[{s}]]' for _, s in moved) + ' · movidos para _inbox pela skill setup-projeto; classificar e dar frontmatter.\n'
    log.write_text((log.read_text(encoding='utf-8') if log.exists() else '').rstrip('\n') + '\n' + entry, encoding='utf-8')
    print(f'== {len(moved)} movidos; index e log atualizados. Proximo passo: classificar cada nota de _inbox (tipo, pasta, frontmatter).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
