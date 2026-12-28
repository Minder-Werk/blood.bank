"""Search Blood Bank or create a fresh, writable SQLite copy."""
import argparse
from pathlib import Path
import sqlite3

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', nargs='?', default='')
    parser.add_argument('--scope', choices=['fabric','function','model','undecided','project','registry'])
    parser.add_argument('--build', type=Path, help='create a new database without overwriting an existing one')
    parser.add_argument('--ready', action='store_true', help='functions with a proposed use')
    args = parser.parse_args()
    if args.build:
        args.build.touch(exist_ok=False)
    db = sqlite3.connect(args.build or ':memory:')
    db.executescript(Path(__file__).with_name('bank.sql').read_text(encoding='utf-8'))
    if args.build and not (args.query or args.scope or args.ready):
        return
    rows = db.execute("""
        SELECT scope,name,symbol,dutch,purpose FROM names
        WHERE (? IS NULL OR scope=?)
          AND (NOT ? OR (scope='function' AND purpose!='Unassigned root'))
          AND instr(lower(name||' '||ifnull(symbol,'')||' '||ifnull(dutch,'')||' '||purpose),lower(?))
        ORDER BY origin='generated',purpose='Unassigned root',name
    """, (args.scope,args.scope,args.ready,args.query))
    for row in rows:
        print('\t'.join(x or '-' for x in row))

if __name__ == '__main__':
    main()
