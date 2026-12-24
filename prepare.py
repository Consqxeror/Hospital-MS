"""Generate a demo cohort or normalize exported demo data for MySQL 8."""
import json,sys,os,datetime as dt
from pathlib import Path
cols=dict(patients='id name age',doctors='id name department fee',visits='id patient doctor slot status',charges='id visit label amount',payments='id visit method amount',tasks='id kind label patient qty')
def seed():
    data={k:[] for k in cols}
    for i,n in enumerate(['A. Joshi','S. Roy','N. Rao','P. Shah']):
        data['doctors'].append([str(i),'Dr '+n,['Cardiology','General medicine','Orthopaedics','Dermatology'][i],[650,500,850,700][i]])
    for i,n in enumerate('Meera Shah,Arjun Das,Riya Patil,Varun Jain,Sara Khan,Nita Bose,Dev Singh,Tara Nair,Aarav Rao,Anita Jain,Karan Mehta,Neha Desai,Manav Singh,Rohan Bose,Asha Patil,Deep Shah'.split(',')):
        p=str(1042+i)
        data['patients'].append([p,n,22+i*7%48])
        v=str(5021+i)
        data['visits'].append([v,p,str(i%4),'TODAYT%02d:%02d'%(8+i//2,(i%2)*30),('Completed' if i<4 else 'Checked in' if i<7 else 'Scheduled')])
        fee=data['doctors'][i%4][-1]
        data['charges'].append([v,v,'Consultation',fee])
        if i<5:data['payments'].append([v,v,'UPI',fee if i else 350])
    data['charges'].append(['extra','5021','ECG',350])
    data['tasks']=[['a','Pharmacy','Saline bags',None,34],['b','Pharmacy','Gauze packs',None,6],['c','Laboratory','Blood count','1042',1],['d','Wards','General • 01','1043',1]]
    return data
def normalize(data):
    for table,fields in cols.items():
        seen=set()
        for row in data[table]:
            if isinstance(row,dict): row=[row[f] for f in fields.split()]
            row=[' '.join(x.split()) if isinstance(x,str) else x for x in row]
            if row[0] in seen or len(row)!=len(fields.split()):raise ValueError(table)
            seen.add(row[0])
            if table=='visits':row[3]=dt.datetime.fromisoformat(row[3].replace('TODAY',dt.date.today().isoformat())).isoformat(timespec='minutes')
            if table in ('payments','charges') and int(row[-1])<=0:raise ValueError('Amount')
            yield table,row
if __name__=='__main__':
    if len(sys.argv)==1:Path('seed.json').write_text(json.dumps(seed(),ensure_ascii=False))
    else:
        import mysql.connector
        db=mysql.connector.connect(host=os.getenv('MYSQL_HOST','localhost'),user=os.environ['MYSQL_USER'],password=os.environ['MYSQL_PASSWORD'],database=os.environ['MYSQL_DATABASE'])
        cur=db.cursor()
        try:
            for table,row in normalize(json.loads(Path(sys.argv[1]).read_text())):
                cur.execute('INSERT INTO '+table+' VALUES ('+','.join(['%s']*(1+len(row)))+')',['demo']+row)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:db.close()
