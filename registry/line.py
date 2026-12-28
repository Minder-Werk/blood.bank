"""Offline declaration inventory. No source is executed."""
import csv
from pathlib import Path
import re
import sys


def scan(root, project, revision):
    root = Path(root)
    if not re.fullmatch('[a-z0-9._/-]+',project) or not re.fullmatch('[0-9a-f]{40}',revision):
        raise ValueError('expected project and full revision')
    for file in sorted(root.rglob('*.blood')):
        if file.is_symlink() or file.name in ('package.blood','workspace.blood'):
            continue
        ns = ''
        lines = file.read_text(encoding='utf8').splitlines()
        for i,line in enumerate(lines):
            n = re.match(r'^namespace ([\w#.]+)',line)
            if n:
                ns = n[1]
            m = re.match(r'^(?:(pub|priv) )?fn ([\w#.]+)',line)
            if not m:
                continue
            name = m[2]
            path = name if not ns or name.startswith(ns+'.') else ns+'.'+name
            sig = ''
            for part in lines[i:i+32]:
                sig += ' '+part.split('//')[0].strip()
                # Skip effect sets while locating a body.
                head = re.search(r'(?<!from )(?<!needs )(?<!fails )\{| = @|;$',sig)
                if head:
                    sig = sig[:head.start()]
                    break
            else:
                raise ValueError((file,i+1))
            yield project,revision,file.relative_to(root).as_posix(),i+1,path,m[1] or 'default',' '.join(sig.split())


if __name__ == '__main__':
    csv.writer(sys.stdout,delimiter='\t',lineterminator='\n').writerows(scan(*sys.argv[1:]))
