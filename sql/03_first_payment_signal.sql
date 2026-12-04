-- Does a missed first payment warn of a default months later?
SELECT missed_first_payment,
       COUNT(*) AS loans,
       AVG(defaulted::INT) AS default_rate,
       SUM(loss) AS losses
FROM book
WHERE approved
GROUP BY missed_first_payment
ORDER BY missed_first_payment DESC;
