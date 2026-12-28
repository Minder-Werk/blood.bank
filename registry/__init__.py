"""Local read model built from immutable source inventories."""
import csv
from pathlib import Path
import re
from .type import facts
from .proof import identity
from .guard import compact

HERE = Path(__file__).parent
REV = '6dd66d6154a1513bfb869f224e97d36e70cdfd83'


def ingest(db, filename):
    with open(filename,encoding='utf8',newline='') as stream, db:
        rows = list(csv.reader(stream,delimiter='\t'))
        if not rows:
            raise ValueError('empty inventory')
        projects = {}
        for project,rev,*_ in rows:
            if projects.setdefault(project,rev) != rev:
                raise ValueError('mixed revisions')
        for project in projects:
            db.execute('DELETE FROM observed WHERE project=?',(project,))
        for row in rows:
            project,rev,file,line,path,vis,sig = row
            if not re.fullmatch('[a-f0-9]{40}',rev) or not line.isdigit() or not path:
                raise ValueError('invalid declaration')
            fn = path.split('.')[-1]
            db.execute('INSERT INTO observed VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                       (identity(row),*row,fn,*facts(sig)))


def install(db):
    db.executescript("""
    CREATE TABLE lexicon(topic TEXT PRIMARY KEY, guidance TEXT, revision TEXT);
    CREATE TABLE observed(id TEXT PRIMARY KEY, project TEXT, revision TEXT, file TEXT,
       line INTEGER, path TEXT, visibility TEXT, signature TEXT, function_name TEXT,
       needs TEXT, fails TEXT, UNIQUE(project,file,line));
    CREATE INDEX by_path ON observed(path,id);
    CREATE INDEX by_name ON observed(function_name,path,id);
    CREATE VIEW proposals AS SELECT v.* FROM vocabulary v
       WHERE NOT EXISTS (SELECT 1 FROM observed o WHERE o.function_name=v.function_name)
       AND NOT EXISTS (SELECT 1 FROM history h WHERE h.symbol=v.symbol AND h.status IN ('claimed','registered'));
    """)
    parts = (HERE/'naming.md').read_text(encoding='utf8').split('\n## ')
    for part in parts:
        title,body = part.split('\n',1)
        db.execute('INSERT INTO lexicon VALUES (?,?,?)',(title.lstrip('# '),body.strip(),REV))
    ingest(db,HERE/'std.tsv')
    db.execute('PRAGMA user_version=3')


def query(db,op,key):
    if op=='resolve':
        field = 'path' if '.' in key else 'function_name'
        return compact(db.execute('SELECT path,id,visibility FROM observed WHERE '+field+
                                  '=? ORDER BY path,id LIMIT 3',(key,)))
    if op=='detail':
        if not re.fullmatch('[a-f0-9]{16,64}',key):
            raise ValueError('expected record id')
        rows = db.execute('SELECT * FROM observed WHERE id>=? AND id<? LIMIT 2',(key,key+'g')).fetchall()
        if len(rows)!=1:
            raise ValueError('missing or ambiguous id')
        return dict(rows[0], evidence='declaration')
    if op=='rule':
        row = db.execute('SELECT guidance FROM lexicon WHERE topic=?',(key,)).fetchone()
        return row[0] if row else None
    if op=='suggest':
        return [r[0] for r in db.execute("""SELECT function_name FROM proposals
                 WHERE instr(function_name,lower(?)) OR instr(lower(purpose),lower(?))
                 ORDER BY purpose='Unassigned root',function_name LIMIT 3""",(key,key))]
    raise ValueError('unknown operation')


def resolve(db, key, known=None):
    """Use only against an immutable source snapshot."""
    hits = query(db,'resolve',key)
    if len(hits)==1 and hits[0][1]==known:
        return None
    return hits
