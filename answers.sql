-- Load delivered, assignment and raw tables using verify.py. All queries SQLite.
CREATE VIEW post AS SELECT * FROM delivered WHERE ist >= '2026-09-28 00:00:00';
CREATE VIEW night AS SELECT * FROM post WHERE hour >= 0 AND hour < 4;

-- Q1
SELECT COUNT(*) AS delivered FROM delivered;

-- Q2
SELECT city, ROUND(SUM(net_gmv),2) AS net_gmv FROM post GROUP BY city ORDER BY net_gmv DESC;

-- Q3
SELECT 100.0*(SELECT COUNT(*) FROM night)/COUNT(*) AS night_share_pct FROM post;

-- Q4
SELECT hour_band, AVG(gmv) AS aov FROM post GROUP BY hour_band ORDER BY hour_band;

-- Q5
SELECT hour_band, 100.0*AVG(on_time) AS on_time_pct FROM post GROUP BY hour_band ORDER BY hour_band;

-- Q6
SELECT hour_band, AVG(cm) AS margin_per_order FROM post GROUP BY hour_band ORDER BY hour_band;

-- Q7
SELECT city, AVG(cm) AS margin_per_order FROM night GROUP BY city ORDER BY margin_per_order ASC LIMIT 1;

-- Q8
SELECT 100.0*AVG(CASE WHEN n >= 2 THEN 1.0 ELSE 0 END) AS repeat_rate FROM (SELECT customer_id,COUNT(*) n FROM night GROUP BY customer_id);

-- Q9
SELECT hour_band,100.0*SUM(refund_gmv)/SUM(gmv) AS refund_pct FROM post GROUP BY hour_band ORDER BY hour_band;

-- Q10
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicates FROM raw;

-- Q11
SELECT COUNT(*) AS utc_rows FROM raw WHERE substr(created_at,-1)='Z';

-- Q12
WITH user_counts AS (SELECT a.customer_id,a.experiment_group,COUNT(n.order_id) AS n FROM assignment a LEFT JOIN night n ON a.customer_id=n.customer_id GROUP BY a.customer_id,a.experiment_group), rates AS (SELECT experiment_group, AVG(n) AS orders_per_user FROM user_counts GROUP BY experiment_group) SELECT (SELECT orders_per_user FROM rates WHERE experiment_group='free_delivery') AS free, (SELECT orders_per_user FROM rates WHERE experiment_group='control') AS control, 100.0*((SELECT orders_per_user FROM rates WHERE experiment_group='free_delivery')/(SELECT orders_per_user FROM rates WHERE experiment_group='control')-1) AS lift_pct;
