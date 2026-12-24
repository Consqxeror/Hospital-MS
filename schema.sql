CREATE TABLE patients (sid VARCHAR(36), id VARCHAR(36), name VARCHAR(80) NOT NULL, age INT NOT NULL, PRIMARY KEY(sid,id));
CREATE TABLE doctors (sid VARCHAR(36), id VARCHAR(36), name VARCHAR(80), department VARCHAR(60), fee INT, PRIMARY KEY(sid,id));
CREATE TABLE visits (sid VARCHAR(36), id VARCHAR(36), patient VARCHAR(36), doctor VARCHAR(36), slot VARCHAR(16), status VARCHAR(24), PRIMARY KEY(sid,id), UNIQUE(sid,doctor,slot), UNIQUE(sid,patient,slot), FOREIGN KEY(sid,patient) REFERENCES patients(sid,id), FOREIGN KEY(sid,doctor) REFERENCES doctors(sid,id));
CREATE TABLE charges (sid VARCHAR(36), id VARCHAR(36), visit VARCHAR(36), label VARCHAR(80), amount INT CHECK(amount>0), PRIMARY KEY(sid,id), FOREIGN KEY(sid,visit) REFERENCES visits(sid,id) ON DELETE CASCADE);
CREATE TABLE payments (sid VARCHAR(36), id VARCHAR(36), visit VARCHAR(36), method VARCHAR(20), amount INT CHECK(amount>0), PRIMARY KEY(sid,id), FOREIGN KEY(sid,visit) REFERENCES visits(sid,id) ON DELETE CASCADE);
CREATE TABLE tasks (sid VARCHAR(36),id VARCHAR(36),kind VARCHAR(30),label VARCHAR(80),patient VARCHAR(36),qty INT, PRIMARY KEY(sid,id),FOREIGN KEY(sid,patient) REFERENCES patients(sid,id));
CREATE VIEW ledger AS
WITH c AS (SELECT sid,visit,SUM(amount) billed FROM charges GROUP BY sid,visit),
m AS (SELECT sid,visit,SUM(amount) paid FROM payments GROUP BY sid,visit)
SELECT v.*,p.name,d.name consultant,d.department,COALESCE(billed,0) total,COALESCE(paid,0) paid,COALESCE(billed,0)-COALESCE(paid,0) balance,
ROW_NUMBER() OVER(PARTITION BY v.sid,v.patient ORDER BY slot) visit_no
FROM visits v JOIN patients p ON p.sid=v.sid AND p.id=v.patient JOIN doctors d ON d.sid=v.sid AND d.id=v.doctor
LEFT JOIN c ON c.sid=v.sid AND c.visit=v.id LEFT JOIN m ON m.sid=v.sid AND m.visit=v.id;
