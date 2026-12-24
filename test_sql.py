from prepare import *
import sqlite3
db=sqlite3.connect(':memory:')
db.executescript(Path('schema.sql').read_text())
for k,r in normalize(seed()):
    db.execute('INSERT INTO '+k+' VALUES ('+','.join(['?']*(len(r)+1))+')',['demo']+r)
db.execute("INSERT INTO payments VALUES ('demo','partial','5021','Cash',100)")
assert db.execute("SELECT total,paid,balance FROM ledger WHERE id='5021'").fetchone()==(1000,450,550)
db.executescript(Path('reports.sql').read_text())
