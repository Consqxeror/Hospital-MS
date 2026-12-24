import os
import requests
url=os.getenv('ASTERWELL_URL','http://127.0.0.1:8000')
s=requests.Session()
def call(op='',code=200,**kw):
    r=s.post(url+'/api',json=dict(op=op,**kw),headers={'Origin':url},timeout=25)
    print(op,r.status_code,r.text[:65],flush=True)
    assert r.status_code==code
    return r.json()
d=call()
assert len(d['ledger'])==16
slot=dict(patient='1042',doctor='0',slot='2030-01-01T10:30')
v=call('book',**slot)['ledger'][-1]['id']
call('book',409,**slot)
call('charge',id=v,label='Test',amount=100)
call('pay',id=v,label='Cash',amount=250)
call('pay',409,id=v,label='Cash',amount=501)
d=call('pay',id=v,label='UPI',amount=500)
assert d['ledger'][-1]['balance']==0
call('advance',id=v)
call('adjust',id='a',qty=-1)
call('patient',label='Example',age=28)
