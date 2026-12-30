"""Build an upload directory containing only the cited BibTeX records and used figures."""
from pathlib import Path
import re, shutil, sys
root=Path(__file__).resolve().parents[1]
m=root/'manuscript'
dst=Path(sys.argv[1] if len(sys.argv)>1 else root/'release/latex_submission')
dst.mkdir(parents=True,exist_ok=True)
def expand(t):
    return re.sub(r'\\input\{([^}]+)\}',lambda a:expand((m/(a[1]+'.tex')).read_text(encoding='utf-8').strip()),t)
tex=expand((m/'main.tex').read_text(encoding='utf-8')).replace(r'\graphicspath{{../figures/}{figures/}}',r'\graphicspath{{./}}')
assert not re.search(r'@[A-Z0-9_]+@|\\input\{',tex)
(dst/'main.tex').write_text(tex,encoding='utf-8')
figs=set(re.findall(r'\\includegraphics(?:\[.*?\])?\{([^}]+)\}',tex))
for f in figs:shutil.copy2(root/'figures'/f,dst/f)
for f in ('sn-basic.bst','sn-jnl.cls','main.bbl'):shutil.copy2(m/f,dst/f)
keys=set(k.strip() for c in re.findall(r'\\cite\w*(?:\[.*?\])?\{([^}]+)\}',tex) for k in c.split(','))
entries=re.split(r'(?m)(?=^@\w+\{)',(m/'references.bib').read_text(encoding='utf-8'))
record={e.split('{',1)[1].split(',',1)[0]:e.strip() for e in entries if e.startswith('@')}
assert keys<=record.keys(),keys-record.keys()
(dst/'references.bib').write_text('\n\n'.join(v for k,v in record.items() if k in keys)+'\n',encoding='utf-8')
print(len(keys),'references,',len(figs),'figures')
