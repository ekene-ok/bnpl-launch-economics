-- Economics of approved loans by risk band and credit history.
-- predicted = the home-market score's default rate; actual = what happened in Australia.
SELECT band, thin_file,
       COUNT(*) AS loans,
       AVG(home_score) AS predicted_default_rate,
       AVG(defaulted::INT) AS actual_default_rate,
       AVG(defaulted::INT) / AVG(home_score) AS actual_vs_predicted,
       AVG(missed_first_payment::INT) AS first_payment_miss_rate,
       AVG(loan_profit) AS profit_per_loan,
       AVG(profit_before_loss) AS profit_before_loss_per_loan,
       SUM(loss) / NULLIF(SUM(defaulted::INT), 0) AS loss_per_default
FROM book
WHERE approved
GROUP BY band, thin_file
ORDER BY band, thin_file;
