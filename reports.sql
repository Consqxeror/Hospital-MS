SELECT patient, name, visit_no, slot, consultant, total, paid, balance,
 LAG(slot) OVER(PARTITION BY sid,patient ORDER BY slot) AS prior_visit
FROM ledger WHERE sid='demo' ORDER BY patient,slot;
WITH daily AS (
 SELECT SUBSTR(slot,1,10) AS visit_day, department, COUNT(*) AS appointments,
 SUM(total) AS billed, SUM(paid) AS collected, SUM(balance) AS outstanding
 FROM ledger WHERE sid='demo' GROUP BY SUBSTR(slot,1,10),department
)
SELECT daily.*, DENSE_RANK() OVER(PARTITION BY visit_day ORDER BY collected DESC) AS revenue_rank
FROM daily ORDER BY visit_day,revenue_rank;
