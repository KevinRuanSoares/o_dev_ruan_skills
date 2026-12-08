#!/usr/bin/env python3
"""Gera a camada de documentacao e contexto de um projeto (CLAUDE.md, .claude/, vault em docs/ ou na raiz).

Uso:
  scaffold.py --dir PASTA --nome "Nome" --descricao "Uma frase" \
      [--vault docs|raiz] [--modulos obsidian,validador,sessoes] [--perfil produto|consultoria] \
      [--tags area,tech,periodo] [--dry-run]

Nunca sobrescreve arquivo existente: pula e avisa. `.claude/settings.json` e `.gitignore` sao mesclados.
Tokens nos templates (.tmpl): {%nome%} {%descricao%} {%data%} {%vault%} {%vault_dir%} {%tipos_tabela%}
{%tags_prefixos%} {%min_links%} {%regras_extras%} {%pastas_lista%} {%depois_escrever%}. Nos caminhos: __VAULT__.
"""
import argparse
import datetime
import json
import pathlib
import re
import shutil
import sys

SKILL = pathlib.Path(__file__).resolve().parents[1]
ASSETS = SKILL / 'assets'
TODAY = datetime.date.today().isoformat()


def load_json(p):
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


def render(text, ctx):
    return re.sub(r'\{%(\w+)%\}', lambda m: str(ctx.get(m.group(1), m.group(0))), text)


def tipos_tabela(tipos):
    rows = ['| type | pasta | nome do arquivo | campos extras |', '|---|---|---|---|']
    for t, s in tipos.items():
        nome = s.get('exemplo') or 'título legível'
        rows.append(f"| {t} | `{s.get('pasta', '-')}/` | {nome} | {', '.join(s.get('campos', [])) or '-'} |")
    return '\n'.join(rows)


class Scaffold:
    def __init__(self, a):
        self.a = a
        self.dest = pathlib.Path(a.dir).expanduser().resolve()
        self.vault_dir = 'docs' if a.vault == 'docs' else '.'
        self.vault = self.dest if self.vault_dir == '.' else self.dest / 'docs'
        self.created, self.skipped, self.merged = [], [], []
        self.regras = []
        self.tipos = {}
        self.vault_json = {}

    # ----- config -----
    def collect(self):
        nucleo = load_json(ASSETS / 'nucleo/nucleo.json')
        self.absorb(nucleo)
        for m in self.a.modulos:
            d = ASSETS / 'modulos' / m
            if not d.is_dir():
                sys.exit(f'modulo desconhecido: {m} (existem: {", ".join(p.name for p in (ASSETS / "modulos").iterdir() if p.is_dir() and p.name != "perfis")})')
            self.absorb(load_json(d / 'modulo.json'))
        if self.a.perfil:
            p = ASSETS / 'modulos/perfis' / f'{self.a.perfil}.json'
            if not p.exists():
                sys.exit(f'perfil desconhecido: {self.a.perfil} (existem: {", ".join(x.stem for x in (ASSETS / "modulos/perfis").glob("*.json"))})')
            self.absorb(load_json(p))
        self.vault_json = {
            'nome': self.a.nome,
            'vault': self.vault_dir,
            'tipos': {t: {k: v for k, v in s.items() if k not in ('descricao', 'exemplo')} for t, s in self.tipos.items()},
            'status': ['rascunho', 'ativo', 'concluido', 'superado', 'arquivado'],
            'tags_prefixos': self.a.tags,
            'tags_max': 3,
            'min_links': 1,
            'sem_travessao': False,
            'exigir_fontes': True,
            'auto_index': True,
            'auto_log': True,
            'hot_lembrete': True,
            'hot_dias': 7,
            'hot_gatilho': [t for t in ('decisao', 'projeto') if t in self.tipos],
            'ignorar': self.vault_json.get('ignorar', []),
        }

    def absorb(self, cfg):
        for t, s in (cfg.get('tipos') or {}).items():
            self.tipos.setdefault(t, {}).update(s)
        self.regras += cfg.get('regras', [])
        self.vault_json.setdefault('ignorar', []).extend(cfg.get('ignorar', []))

    def ctx(self):
        vault_prefix = '' if self.vault_dir == '.' else 'docs/'
        base = {
            'nome': self.a.nome, 'descricao': self.a.descricao, 'data': TODAY,
            'vault': vault_prefix, 'vault_dir': self.vault_dir,
            'tipos_tabela': tipos_tabela(self.tipos),
            'pastas_lista': '\n'.join(f"- `{s['pasta']}/`: {s.get('descricao', '')}".rstrip(': ') for s in self.tipos.values() if s.get('pasta')),
            'tags_prefixos': ', '.join(f'`{p}/`' for p in self.a.tags),
            'min_links': self.vault_json['min_links'],
        }
        base['regras_extras'] = '\n'.join(f'- {render(r, base)}' for r in self.regras)
        if 'validador' in self.a.modulos:
            base['depois_escrever'] = (
                '1. Linke a nota de `HOME.md` ou de um hub/irmã, para ela não ficar órfã.\n'
                '2. Index e log da nota nova são feitos pelo hook do validador (a partir do `summary`): não edite à mão. '
                'Atualização relevante ou arquivamento: linha no `_meta/log.md` '
                '(`- AAAA-MM-DD · atualizada|arquivada · [[Nota]] · 1 frase`).\n'
                '3. Mudou o que está em curso? Atualize `_meta/hot.md`. O hook de fim de turno lembra se você esquecer.')
        else:
            base['depois_escrever'] = (
                '1. Linke a nota de `HOME.md` ou de um hub/irmã, para ela não ficar órfã.\n'
                '2. `_meta/index.md`: linha `- [[Nota]] · resumo`.\n'
                '3. `_meta/log.md`: `- AAAA-MM-DD · criada|atualizada|arquivada · [[Nota]] · 1 frase`.\n'
                '4. Mudou o que está em curso? Atualize `_meta/hot.md`.')
        return base

    # ----- escrita -----
    def write(self, rel, content, binary=False):
        p = self.dest / rel
        if p.exists():
            self.skipped.append(rel); return
        self.created.append(rel)
        if self.a.dry_run:
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        if binary:
            shutil.copyfile(content, p)
        else:
            p.write_text(content, encoding='utf-8')

    def keep(self, rel):
        """.gitkeep: cria so se a pasta nao existe ou esta vazia; nao reporta como mantido."""
        d = (self.dest / rel).parent
        if rel in self.created or (d.exists() and any(d.iterdir())):
            return
        self.write(rel, '')

    def merge_settings(self, rel, text):
        p = self.dest / rel
        new = json.loads(text)
        if not p.exists():
            self.write(rel, json.dumps(new, indent=2, ensure_ascii=False) + '\n'); return
        cur = json.loads(p.read_text(encoding='utf-8'))
        hooks = cur.setdefault('hooks', {})
        changed = False
        for ev, entries in new.get('hooks', {}).items():
            lst = hooks.setdefault(ev, [])
            for e in entries:
                if not any(json.dumps(x, sort_keys=True) == json.dumps(e, sort_keys=True) for x in lst):
                    lst.append(e); changed = True
        if changed:
            self.merged.append(rel)
            if not self.a.dry_run:
                p.write_text(json.dumps(cur, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        else:
            self.skipped.append(rel)

    def merge_gitignore(self, rel, text):
        p = self.dest / rel
        lines = [l for l in text.splitlines() if l.strip()]
        if not p.exists():
            self.write(rel, '\n'.join(lines) + '\n'); return
        cur = p.read_text(encoding='utf-8')
        have = {l.strip() for l in cur.splitlines()}
        add = [l for l in lines if l.strip() not in have]
        if add:
            self.merged.append(rel)
            if not self.a.dry_run:
                p.write_text(cur.rstrip('\n') + '\n' + '\n'.join(add) + '\n', encoding='utf-8')
        else:
            self.skipped.append(rel)

    def render_tree(self, files_dir):
        ctx = self.ctx()
        for src in sorted(files_dir.rglob('*')):
            if src.is_dir():
                continue
            rel = src.relative_to(files_dir).as_posix().replace('__VAULT__', self.vault_dir)
            rel = re.sub(r'^\./', '', rel)
            is_tmpl = rel.endswith('.tmpl')
            rel = rel[:-5] if is_tmpl else rel
            if is_tmpl:
                text = render(src.read_text(encoding='utf-8'), ctx)
                if rel.endswith('.claude/settings.json'):
                    self.merge_settings(rel, text)
                elif rel.endswith('.gitignore'):
                    self.merge_gitignore(rel, text)
                else:
                    self.write(rel, text)
            else:
                self.write(rel, src, binary=True)

    def run(self):
        self.collect()
        self.render_tree(ASSETS / 'nucleo/files')
        for m in self.a.modulos:
            d = ASSETS / 'modulos' / m / 'files'
            if d.is_dir():
                self.render_tree(d)
        if 'validador' in self.a.modulos:
            self.write('.claude/skills/nota-vault/scripts/vault.py', SKILL / 'scripts/vault.py', binary=True)
        # pastas por tipo e pastas fixas
        vrel = '' if self.vault_dir == '.' else 'docs/'
        for s in self.tipos.values():
            if s.get('pasta'):
                self.keep(f"{vrel}{s['pasta']}/.gitkeep")
        for fixed in ('_inbox', '_meta/anexos', '_meta/arquivo', '.claude/skills'):
            base = '' if fixed.startswith('.claude') else vrel
            self.keep(f'{base}{fixed}/.gitkeep')
        self.write(f'{vrel}_meta/vault.json', json.dumps(self.vault_json, indent=2, ensure_ascii=False) + '\n')
        # indice gerado a partir das notas que existem
        if not self.a.dry_run:
            sys.path.insert(0, str(SKILL / 'scripts'))
            import vault as vmod  # noqa: E402
            cfg = vmod.load_config(self.vault)
            n = vmod.Vault(self.vault, cfg).write_index()
            self.regen = f'{vrel}_meta/index.md ({n} notas)'
        self.report()

    def report(self):
        tag = '[dry-run] ' if self.a.dry_run else ''
        print(f'{tag}projeto: {self.dest}  vault: {self.vault_dir}  modulos: {",".join(self.a.modulos) or "-"}  perfil: {self.a.perfil or "-"}')
        for r in self.created:
            print(f'  criado   {r}')
        for r in self.merged:
            print(f'  mesclado {r}')
        if getattr(self, 'regen', None):
            print(f'  gerado   {self.regen}')
        for r in self.skipped:
            print(f'  mantido  {r} (ja existia)')
        print(f'== {len(self.created)} criados, {len(self.merged)} mesclados, {len(self.skipped)} mantidos')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dir', default='.')
    ap.add_argument('--nome', required=True)
    ap.add_argument('--descricao', default='(preencher: uma frase sobre o que e este projeto)')
    ap.add_argument('--vault', choices=['docs', 'raiz'], default='docs')
    ap.add_argument('--modulos', default='', help='lista separada por virgula: obsidian,validador,sessoes')
    ap.add_argument('--perfil', default='')
    ap.add_argument('--tags', default='area,tech,periodo', help='prefixos de tag permitidos')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    a.modulos = [m.strip() for m in a.modulos.split(',') if m.strip()]
    a.tags = [t.strip() for t in a.tags.split(',') if t.strip()]
    Scaffold(a).run()


if __name__ == '__main__':
    main()
