-- How far the home-market score misses, for customers with and without local credit history.
SELECT CASE WHEN thin_file THEN 'Little local credit history' ELSE 'Established credit history' END AS history,
       COUNT(*) AS loans,
       AVG(home_score) AS predicted_default_rate,
       AVG(defaulted::INT) AS actual_default_rate,
       AVG(defaulted::INT) / AVG(home_score) AS actual_vs_predicted
FROM book
WHERE approved
GROUP BY history
ORDER BY history;
