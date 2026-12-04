-- The approval rule test: each applicant was randomly given one of three rules.
-- Compare the rules per 1,000 applications so the arms are on the same footing.
SELECT arm,
       COUNT(*) AS applications,
       AVG(approved::INT) AS approval_rate,
       SUM(approved::INT) AS loans,
       SUM(COALESCE(amount, 0)) AS amount_lent,
       SUM(COALESCE(merchant_fee + interest, 0)) AS revenue,
       SUM(COALESCE(loss, 0)) AS losses,
       SUM(COALESCE(loss, 0)) / SUM(COALESCE(amount, 0)) AS loss_rate,
       SUM(loan_profit) - SUM(credit_check_cost) AS profit,
       1000 * (SUM(loan_profit) - SUM(credit_check_cost)) / COUNT(*) AS profit_per_1000_apps,
       1000 * SUM(COALESCE(amount, 0)) / COUNT(*) AS lent_per_1000_apps
FROM book
GROUP BY arm
ORDER BY CASE arm WHEN 'Strict' THEN 1 WHEN 'Middle' THEN 2 ELSE 3 END;
