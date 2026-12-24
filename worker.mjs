import seed from './seed.json' with {type:'json'}
import html from './index.html'
export default {async fetch(r,{DB}){
const u=new URL(r.url),uuid=()=>crypto.randomUUID(),headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"}
if(u.pathname==='/')return new Response(html,{headers:{...headers,'Content-Type':'text/html;charset=utf-8'}})
if(u.pathname!='/api'||r.method!='POST'||r.headers.get('Origin')!==u.origin||r.headers.get('Content-Type')!='application/json')return new Response(null,{status:403})
const reply=(v,status=200)=>Response.json(v,{headers,status})
let sid=r.headers.get('Cookie')?.match(/(?:^|; )__Host-aw=([a-f0-9-]{36})(?:;|$)/)?.[1]
const q=(sql,...args)=>DB.prepare(sql).bind(sid,...args),insert=(table,...row)=>q('INSERT INTO '+table+' VALUES (?'+',?'.repeat(row.length)+')',...row)
try{
const {op,id,label,age,patient,doctor,slot,amount,kind,qty}=await r.json()
const today=new Date(Date.now()+19800000).toISOString().slice(0,10)
if(!sid||op==='reset'){
sid=uuid()
headers['Set-Cookie']='__Host-aw='+sid+'; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=604800'
await DB.batch(Object.entries(seed).flatMap(([k,rows])=>rows.map(row=>insert(k,...row.map(x=>typeof x==='string'?x.replace('TODAY',today):x)))))
}
const valid=typeof label==='string'&&/^[\p{L}\p{M}\d ._-]{1,70}$/u.test(label)&&label.trim()
const money=Number.isInteger(amount)&&amount>0&&amount<=1000000
let s
if(op==='patient'&&valid&&Number.isInteger(age)&&age>=0&&age<=120)s=insert('patients',uuid().slice(0,8),label,age)
if(op==='doctor'&&valid&&money&&typeof kind==='string'&&/^[a-zA-Z ]{2,50}$/.test(kind))s=insert('doctors',uuid().slice(0,8),label,kind,amount)
if(op==='book'&&/^\d{4}-\d\d-\d\dT(0[8-9]|1[0-8]):(00|15|30|45)$/.test(slot)&&slot>=today&&new Date(slot+'Z').toISOString().slice(0,16)===slot){
const v=uuid().slice(0,8)
await DB.batch([insert('visits',v,patient,doctor,slot,'Scheduled'),q("INSERT INTO charges SELECT ?,?,?,'Consultation',fee FROM doctors WHERE sid=? AND id=?",uuid(),v,sid,doctor)])
}else if(op==='book')return reply('Choose a valid date and quarter-hour slot',400)
if(op==='advance')s=q("UPDATE visits SET status=CASE status WHEN 'Scheduled' THEN 'Checked in' WHEN 'Checked in' THEN 'In consultation' ELSE 'Completed' END WHERE sid=? AND id=? AND status!='Completed'",id)
if(op==='cancel')s=q("DELETE FROM visits WHERE sid=? AND id=? AND status='Scheduled' AND NOT EXISTS(SELECT 1 FROM payments WHERE sid=visits.sid AND visit=visits.id)",id)
if(op==='charge'&&valid&&money)s=insert('charges',uuid(),id,label,amount)
if(op==='pay'&&['UPI','Cash','Card'].includes(label)&&money)s=q("INSERT INTO payments SELECT ?,?,?,?,? WHERE EXISTS(SELECT 1 FROM ledger WHERE sid=? AND id=? AND balance>=?)",uuid(),id,label,amount,sid,id,amount)
if(op==='task'&&valid&&['Laboratory','Wards','Pharmacy','Prescriptions'].includes(kind)&&Number.isInteger(qty)&&qty>0&&qty<=9999)s=insert('tasks',uuid(),kind,label,kind==='Pharmacy'?null:patient,qty)
if(op==='adjust'&&[1,-1].includes(qty))s=q("UPDATE tasks SET qty=qty+? WHERE sid=? AND id=? AND qty+?>=0".replace("qty+? WHERE sid=?","qty+"+qty+" WHERE sid=?"),id,qty)
if(s){if(!(await s.run()).meta.changes)return reply('No change. Check the balance or status.',409)}
else if(op&&!['book','reset'].includes(op))return reply('Check the form fields.',400)
let keys=[...Object.keys(seed),'ledger']
let results=await DB.batch(keys.map(k=>q('SELECT * FROM '+k+' WHERE sid=?'+(k==='ledger'?' ORDER BY slot':''))))
return reply(Object.fromEntries(keys.map((k,i)=>[k,results[i].results.map(({sid,...rest})=>rest)])))
}catch(e){return reply('Unable to save. Check the slot, patient and form values.',409)}
}}
