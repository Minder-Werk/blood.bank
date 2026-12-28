import sqlite3,re
db=sqlite3.connect(':memory:')
db.executescript(open('bank.sql').read())
def count(table):
    return db.execute('select count(*) from '+table).fetchone()[0]
print(count('names'),count('functions'),count('fabric'),db.execute('select count(dutch) from names').fetchone())
assert (count('names'),count('functions'),count('fabric'))==(1206,1187,16)
assert db.execute('pragma integrity_check').fetchone()==('ok',)
assert all(re.fullmatch('[a-z][a-z_]*',s) for s, in db.execute('select symbol from functions'))
assert db.execute("select name from names where dutch='bloedgang'").fetchone()==('BloodRush',)
db.execute("insert into bindings values ('blood_value','blood.metrics.blood_value')")
assert count('available')==1186
for key in ('blood_value','blood_core','missing'):
    try: db.execute("insert into bindings values (?, 'blood.other.' || ?)",(key,key))
    except sqlite3.IntegrityError: continue
    raise AssertionError(key)
for path in ('blood-link.blood_cell','blood.link.blood.cell','blood.link.blood_value','blood.Link.blood_cell','blood.link.extra.blood_cell'):
    try: db.execute("insert into bindings values ('blood_cell',?)",(path,))
    except sqlite3.IntegrityError: continue
    raise AssertionError(path)
print('OK')
