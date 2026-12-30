-- P68 quarantine counts by reason (SAMPLE).
SELECT quarantine_reason, COUNT(*) AS rows_quarantined
FROM quarantine
GROUP BY quarantine_reason
ORDER BY quarantine_reason;
SELECT (SELECT COUNT(*) FROM save_cases) AS clean_rows,
       (SELECT COUNT(*) FROM quarantine) AS quarantine_rows;
