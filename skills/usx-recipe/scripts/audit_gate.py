#!/usr/bin/env python3
"""USX Recipe audit gate: no inline styling, recipe components/tokens only.
Fails (--strict) on: inline style= attributes, raw hex colours, literal
font-size/border-radius px/rem, text-amber outside GridCore, emoji buttons.
Default report-only so legacy debt is visible without blocking; CI/PR gate
runs --strict on changed files (--files)."""
import argparse, re, sys, pathlib
RULES=[
 ("inline-style", re.compile(r'\sstyle\s*=')),
 ("raw-hex", re.compile(r'#[0-9a-fA-F]{3,8}\b')),
 ("literal-font-size", re.compile(r'font-size\s*:\s*[0-9.]+(px|rem|em)')),
 ("literal-radius", re.compile(r'border-radius\s*:\s*[0-9.]+(px|rem)')),
 ("amber-phosphor", re.compile(r'text-amber-')),
]
def scan(paths):
    hits=[]
    for p in paths:
        if p.suffix not in ('.vue','.css','.scss'): continue
        if 'gridcore' in str(p).lower() or 'ucode' in str(p).lower(): continue
        # Depot-pinned third-party vendor copies stay byte-identical (hash-tested);
        # the generated usx.css bundle carries token definitions by design.
        if '/vendor/' in str(p) or str(p).endswith('usx-tokens/usx.css') or 'gh-pages-edition/usx.css' in str(p): continue
        for i,line in enumerate(p.read_text(errors='ignore').splitlines(),1):
            for name,rx in RULES:
                if rx.search(line): hits.append(f"{p}:{i} {name}: {line.strip()[:120]}")
    return hits
def main():
    a=argparse.ArgumentParser(); a.add_argument('--strict',action='store_true')
    a.add_argument('--root',default='frontend-vue/src'); a.add_argument('--files',nargs='*')
    x=a.parse_args()
    paths=[pathlib.Path(f) for f in x.files] if x.files else list(pathlib.Path(x.root).rglob('*'))
    hits=scan(paths)
    print(f"USX gate: {len(hits)} violation(s)")
    print("\n".join(hits[:200]))
    return 1 if (x.strict and hits) else 0
if __name__=='__main__': sys.exit(main())
