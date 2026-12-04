-- One row per application, with the loan's results where it was approved.
-- Profit per loan = merchant fee + interest - funding cost - processing cost - loss
CREATE OR REPLACE VIEW apps AS SELECT * FROM read_csv_auto('data/applications.csv');
CREATE OR REPLACE VIEW loans AS SELECT * FROM read_csv_auto('data/loans.csv');
CREATE OR REPLACE VIEW book AS
SELECT a.*, l.product, l.amount, l.merchant_fee, l.interest, l.funding_cost, l.processing_cost, l.loss,
       l.missed_first_payment, l.defaulted,
       COALESCE(l.merchant_fee + l.interest - l.funding_cost - l.processing_cost - l.loss, 0) AS loan_profit,
       COALESCE(l.merchant_fee + l.interest - l.funding_cost - l.processing_cost, 0) AS profit_before_loss,
       CASE WHEN month(a.app_date) <= 9 THEN 'Months 1 to 3' ELSE 'Months 4 to 6' END AS launch_period
FROM apps a LEFT JOIN loans l USING (app_id);
