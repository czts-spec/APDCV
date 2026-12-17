#!/usr/bin/env python3
"""Generate a GitHub wiki from the markdown files of this repository (stdlib only).

  python3 tools/wiki_sync.py [outdir=wiki]

- every *.md becomes a page (README.md -> Home); identical copies are collapsed into one page
- relative links are rewritten: .md -> wiki page, images -> raw URL, other files -> blob URL
- secrets (tokens, API keys) are masked
- exclusions: .wikiignore (one glob per line, # comments); defaults below
- sidebar: Home, Files, one group per top-level folder
"""
import os, re, sys, hashlib, fnmatch, subprocess, shutil
from urllib.parse import quote, unquote

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else 'wiki')
REPO = os.environ.get('GITHUB_REPOSITORY') or ''
if not REPO:
    try:
        u = subprocess.run(['git', '-C', ROOT, 'remote', 'get-url', 'origin'], capture_output=True, text=True).stdout.strip()
        REPO = re.sub(r'(\.git)?$', '', re.sub(r'^.*github\.com[:/]', '', u))
    except Exception: REPO = ''
BRANCH = os.environ.get('GITHUB_REF_NAME') or 'main'
BLOB = f'https://github.com/{REPO}/blob/{BRANCH}/'
RAW = f'https://raw.githubusercontent.com/{REPO}/{BRANCH}/'
DEFAULT_IGNORE = ['.git/*', '.github/*', 'wiki/*', 'node_modules/*', '.cache/*', '*/.cache/*', 'raw/*', '*/raw/*', 'LICENSE.md']
SECRETS = [(re.compile(r'gh[pousr]_[A-Za-z0-9]{20,}'), 'gh***'), (re.compile(r'github_pat_[A-Za-z0-9_]{20,}'), 'github_pat_***'),
           (re.compile(r'AIza[0-9A-Za-z_\-]{25,}'), 'AIza***'), (re.compile(r'sk-[A-Za-z0-9]{20,}'), 'sk-***'),
           (re.compile(r'AQ\.Ab8R[A-Za-z0-9_\-]+'), 'AQ.***'), (re.compile(r'AKIA[0-9A-Z]{16}'), 'AKIA***'),
           (re.compile(r'((?:API_KEY|TOKEN|SECRET|PASSWORD)\s*[=:]\s*)[^\s`"\']{12,}', re.I), r'\1***')]
IMG = ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp')

ign = list(DEFAULT_IGNORE)
if os.path.exists(os.path.join(ROOT, '.wikiignore')):
    for l in open(os.path.join(ROOT, '.wikiignore'), encoding='utf-8'):
        l = l.strip()
        if l and not l.startswith('#'): ign.append(l.rstrip('/') + ('/*' if l.endswith('/') else ''))
def ignored(rp): return any(fnmatch.fnmatch(rp, g) for g in ign)

files = []
for d, dirs, fs in os.walk(ROOT):
    dirs[:] = [x for x in dirs if x != '.git']
    for f in fs:
        rp = os.path.relpath(os.path.join(d, f), ROOT).replace('\\', '/')
        if not ignored(rp): files.append(rp)
files.sort()
mds = [f for f in files if f.lower().endswith('.md')]

def slug(rp):
    s = re.sub(r'\.md$', '', rp, flags=re.I)
    s = re.sub(r'[\\/]+', '-', s)
    s = re.sub(r'[^\w.\-]+', '-', s, flags=re.U).strip('-')
    return s[:110] or 'page'

pages, path2page, dupes = {}, {}, []
seen_hash = {}
for rp in mds:
    raw = open(os.path.join(ROOT, rp), encoding='utf-8', errors='replace').read()
    h = hashlib.md5(raw.encode('utf-8')).hexdigest()
    if h in seen_hash: dupes.append((rp, seen_hash[h])); path2page[rp] = path2page[seen_hash[h]]; continue
    name = 'Home' if rp == 'README.md' else slug(rp)
    base, k = name, 2
    while name in pages: name = f'{base}-{k}'; k += 1
    seen_hash[h] = rp; path2page[rp] = name; pages[name] = (rp, raw)

def mask(t):
    for rx, rep in SECRETS: t = rx.sub(rep, t)
    return t

def rewrite(t, rp):
    base = os.path.dirname(rp)
    def fix(m):
        bang, label, url = m.group(1), m.group(2), m.group(3)
        if re.match(r'^(https?:|mailto:|#|data:)', url): return m.group(0)
        anchor = ''
        if '#' in url: url, anchor = url.split('#', 1); anchor = '#' + anchor
        tgt = os.path.normpath(os.path.join(base, unquote(url))).replace('\\', '/')
        if tgt.startswith('..'): return label if not bang else ''
        if tgt in path2page: return f'[{label}]({path2page[tgt]}{anchor})'
        if tgt.lower().endswith(IMG) and bang: return f'![{label}]({RAW}{quote(tgt)})'
        return f'{bang}[{label}]({BLOB}{quote(tgt)}{anchor})' if not bang else f'![{label}]({RAW}{quote(tgt)})'
    return re.sub(r'(!?)\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)', fix, t)

out = {}
for name, (rp, raw) in pages.items():
    t = rewrite(mask(raw), rp)
    t = re.sub(r'^---\n.*?\n---\n', '', t, count=1, flags=re.S) if t.startswith('---\n') else t
    out[name] = f'> Источник: [`{rp}`]({BLOB}{quote(rp)}) · страница генерируется автоматически, правки вносить в файл репозитория.\n\n' + t

# ---- Files page
tops = {}
for f in files: tops.setdefault(f.split('/')[0] if '/' in f else '(корень)', []).append(f)
fl = ['# Файлы репозитория\n', f'Всего файлов: {len(files)}, из них markdown: {len(mds)}. Исходники и данные открываются на GitHub; вики показывает только текстовые документы.\n']
for top in sorted(tops):
    fs = tops[top]; ext = {}
    for f in fs: ext[os.path.splitext(f)[1].lower() or '(без расш.)'] = ext.get(os.path.splitext(f)[1].lower() or '(без расш.)', 0) + 1
    link = f'[{top}/]({BLOB.replace("/blob/", "/tree/")}{quote(top)})' if top != '(корень)' else '(корень)'
    fl.append(f'- {link} — {len(fs)} файлов: ' + ', '.join(f'{k} ×{v}' for k, v in sorted(ext.items(), key=lambda kv: -kv[1])[:6]))
if dupes:
    fl.append('\n## Идентичные копии документов (в вики показана одна)\n')
    for a, b in dupes: fl.append(f'- `{a}` = `{b}`')
out['Files'] = '\n'.join(fl) + '\n'

# ---- Home fallback
if 'Home' not in out:
    lst = '\n'.join(f'- [{rp}]({n})' for n, (rp, _) in sorted(pages.items(), key=lambda kv: kv[1][0]))
    out['Home'] = f'# {REPO.split("/")[-1] if REPO else "Репозиторий"}\n\n' + ('Документов в формате markdown пока нет. Вики заполнится автоматически после первого коммита с `.md`-файлами.\n' if not lst else 'README.md в корне не найден; список документов:\n\n' + lst + '\n') + '\nСм. также [Files](Files).\n'

# ---- Sidebar
groups = {}
for n, (rp, _) in pages.items():
    if n == 'Home': continue
    groups.setdefault(rp.split('/')[0] if '/' in rp else '(корень)', []).append((rp, n))
sb = ['**[Home](Home)**', '', '[Files](Files)', '']
for g in sorted(groups):
    sb.append(f'**{g}**')
    for rp, n in sorted(groups[g])[:25]:
        lab = os.path.splitext(os.path.basename(rp))[0]
        if lab.lower() in ('readme', 'index', 'changelog') and '/' in rp: lab = os.path.basename(os.path.dirname(rp)) + '/' + lab
        sb.append(f'- [{lab[:46] + ("…" if len(lab) > 46 else "")}]({n})')
    if len(groups[g]) > 25: sb.append(f'- … ещё {len(groups[g]) - 25} (см. [Files](Files))')
    sb.append('')
out['_Sidebar'] = '\n'.join(sb) + '\n'

shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
for n, t in out.items(): open(os.path.join(OUT, n + '.md'), 'w', encoding='utf-8').write(t)
bad = [(n, m.group(1)) for n, t in out.items() for m in re.finditer(r'\]\(([\w.\-]+)(#[^)]*)?\)', t) if m.group(1) not in out and not m.group(1).startswith('http')]
print(f'{REPO}: wiki pages {len(out)} (md files {len(mds)}, collapsed copies {len(dupes)}), broken links {len(bad)}')
for b in bad[:10]: print('  BROKEN', b)
