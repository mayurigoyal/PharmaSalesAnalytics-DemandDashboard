-- Monthly sales, units and unique transaction count
SELECT
    strftime('%Y-%m', date) AS month,
    ROUND(SUM(sales_amount), 2) AS total_sales,
    SUM(units_sold) AS total_units,
    COUNT(DISTINCT transaction_id) AS transactions
FROM pharma_sales
GROUP BY strftime('%Y-%m', date)
ORDER BY month;
