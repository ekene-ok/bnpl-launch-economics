-- Does the winning rule hold in both halves of the test?
SELECT launch_period, arm,
       COUNT(*) AS applications,
       1000 * (SUM(loan_profit) - SUM(credit_check_cost)) / COUNT(*) AS profit_per_1000_apps
FROM book
GROUP BY launch_period, arm
ORDER BY launch_period, CASE arm WHEN 'Strict' THEN 1 WHEN 'Middle' THEN 2 ELSE 3 END;
