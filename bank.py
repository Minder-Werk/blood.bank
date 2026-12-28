"""Blood Bank v3. Local catalog and JSON Lines agent protocol."""
import registry
import argparse
import hashlib
import json
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import time

SEED = Path(__file__).with_name('bank.sql')
PART = r'[a-z][a-z0-9]*(?:_[a-z0-9]+)*'


def connect(path=None, build=False):
    if build:
        Path(path).touch(mode=0o600, exist_ok=False)
    target = Path(path).resolve().as_uri() + '?mode=rw' if path else ':memory:'
    db = sqlite3.connect(target, uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    if build or not path:
        db.executescript(SEED.read_text(encoding='utf8'))
        registry.install(db)
    if db.execute('PRAGMA user_version').fetchone()[0] != 3:
        raise ValueError('Expected v3. Build a fresh database and retain the original.')
    return db


def required(data, key, limit=1000):
    value = data.get(key)
    if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
        raise ValueError('invalid ' + key)
    return value.strip()


def search(db, query='', scope=None, ready=False, limit=50):
    rows = db.execute("""
        SELECT n.scope,n.name,v.function_name,n.purpose,n.origin FROM names n
        LEFT JOIN vocabulary v ON v.symbol=n.symbol
        WHERE (? IS NULL OR n.scope=?)
          AND (NOT ? OR (n.scope='function' AND n.purpose!='Unassigned root'))
          AND instr(lower(n.name||' '||ifnull(n.symbol,'')||' '||n.purpose),lower(?))
        ORDER BY v.function_name IS ? DESC,n.origin='generated',n.purpose='Unassigned root',n.name
        LIMIT ?
    """, (scope,scope,ready,query,query,limit))
    return [dict(row) for row in rows]


def status(db, path):
    row = db.execute('SELECT * FROM history WHERE path=? ORDER BY id DESC LIMIT 1', (path,)).fetchone()
    if row and row['status'] in ('claimed','registered'):
        return dict(row)
    return {'path':path, 'status':'available'}


def handle(db, request):
    if not isinstance(request, dict):
        raise ValueError('expected object')
    op = required(request, 'op', 16)
    if op == 'resolve':
        return registry.resolve(db,required(request,'query',200),request.get('known'))
    if op in ('detail','rule','suggest'):
        return registry.query(db,op,required(request,'query',200))
    if op == 'search':
        return search(db, required(request, 'query', 120), 'function')
    if op == 'lookup':
        term = required(request, 'query', 120)
        return [dict(row) for row in db.execute("""
            SELECT * FROM history WHERE status IN ('registered','claimed')
            AND instr(lower(path||' '||description||' '||ifnull(signature,'')),lower(?))
            ORDER BY status DESC,path LIMIT 50""",(term,))]
    path = required(request, 'path', 200)
    if not re.fullmatch(r'blood\.' + PART + r'(?:\.' + PART + ')+', path):
        raise ValueError('expected blood.module.function_name')
    module, fn = path.split('.')[-2:]
    if any(p in ('mut','move') for p in path.split('.')):
        raise ValueError('reserved path component')
    if fn.startswith(('blood_', module + '_')):
        raise ValueError('omit repeated namespace')
    row = db.execute('SELECT symbol FROM vocabulary WHERE function_name=?', (fn,)).fetchone()
    if not row:
        raise ValueError('unknown candidate')
    if op == 'status':
        return status(db, path)
    if op == 'history':
        return [dict(r) for r in db.execute('SELECT * FROM history WHERE path=? ORDER BY id', (path,))]
    if op not in ('claim','renew','release','register'):
        raise ValueError('unknown operation')
    agent = required(request, 'agent', 100)
    ttl = request.get('ttl', 1800)
    if type(ttl) is not int or not 1 <= ttl <= 86400:
        raise ValueError('ttl must be 1..86400 seconds')
    with db:
        db.execute('BEGIN IMMEDIATE')
        now = int(time.time())
        db.execute("""UPDATE claims SET status='expired',receipt_hash=NULL
                      WHERE status='claimed' AND expires<=?""", (now,))
        if op == 'claim':
            if db.execute('SELECT 1 FROM observed WHERE path=?',(path,)).fetchone():
                raise ValueError('path already exists in source')
            description = required(request, 'description')
            if status(db,path)['status'] != 'available':
                raise ValueError('path unavailable')
            receipt = secrets.token_hex(32)
            digest = hashlib.sha256(receipt.encode()).hexdigest()
            db.execute("""INSERT INTO claims(path,symbol,agent,description,status,started,expires,receipt_hash)
                          VALUES (?,?,?,?,'claimed',?,?,?)""",
                       (path,row['symbol'],agent,description,now,now+ttl,digest))
            return dict(status(db,path),receipt=receipt)
        digest = hashlib.sha256(required(request,'receipt',128).encode()).hexdigest()
        owner = db.execute("""SELECT id FROM claims WHERE path=? AND agent=? AND receipt_hash=?
                              AND status='claimed' AND expires>?""",(path,agent,digest,now)).fetchone()
        if not owner:
            raise ValueError('live claim and matching receipt required')
        key = owner['id']
        if op == 'renew':
            db.execute('UPDATE claims SET expires=? WHERE id=?',(now+ttl,key))
        elif op == 'release':
            db.execute("UPDATE claims SET status='released',receipt_hash=NULL WHERE id=?",(key,))
        else:
            signature = required(request,'signature')
            source = required(request,'source')
            if not re.match(r'(?:pub )?fn '+re.escape(fn)+r'(?:<[^>]+>)?\s*\(',signature) or ')' not in signature:
                raise ValueError('signature must match the claimed name')
            db.execute("""UPDATE claims SET status='registered',receipt_hash=NULL,
                          signature=?,source=? WHERE id=?""",(signature,source,key))
        return dict(db.execute('SELECT * FROM history WHERE id=?',(key,)).fetchone())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', nargs='?', default='')
    parser.add_argument('--scope', choices=['fabric','function','model','undecided','project','registry'])
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--build', type=Path)
    group.add_argument('--db', type=Path)
    parser.add_argument('--serve', action='store_true')
    parser.add_argument('--ready', action='store_true')
    parser.add_argument('--inventory',type=Path,action='append',default=[])
    args = parser.parse_args()
    if args.inventory and not args.build:
        parser.error('use --inventory with --build')
    if args.serve and not args.db:
        parser.error('--serve requires --db')
    db = connect(args.build or args.db, bool(args.build))
    for filename in args.inventory:
        registry.ingest(db,filename)
    if args.serve:
        for line in sys.stdin:
            try:
                reply = {'ok':True,'result':handle(db,json.loads(line))}
            except (ValueError, sqlite3.Error) as exc:
                reply = {'ok':False,'error':str(exc)}
            print(json.dumps(reply),flush=True)
    elif not args.build or args.query or args.scope or args.ready:
        for row in search(db,args.query,args.scope,args.ready,-1):
            print('\t'.join(x or '-' for x in row.values()))


if __name__ == '__main__':
    main()
