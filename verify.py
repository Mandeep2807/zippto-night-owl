"""Independent SQL cross-check against the materialized delivered facts and raw IDs."""
import sqlite3, json, math
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'outputs'
def main():
    d=pd.read_csv(OUT/'clean_orders.csv.gz',usecols=['order_id','customer_id','city','ist','hour','hour_band','gmv','net_gmv','refund_gmv','on_time','cm','store_cost','experiment_group'])
    a=pd.read_csv(ROOT/'data/raw/experiment_assignment.csv')
    raw=pd.read_csv(ROOT/'data/raw/orders.csv',usecols=['order_id','created_at'])
    cx=sqlite3.connect(':memory:');d.to_sql('delivered',cx,index=False);a.to_sql('assignment',cx,index=False);raw.to_sql('raw',cx,index=False)
    cx.execute("CREATE VIEW post AS SELECT * FROM delivered WHERE ist >= '2026-09-28 00:00:00'")
    cx.execute("CREATE VIEW night AS SELECT * FROM post WHERE hour >= 0 AND hour < 4")
    queries=[
    "SELECT COUNT(*) AS delivered FROM delivered",
    "SELECT city, ROUND(SUM(net_gmv),2) AS net_gmv FROM post GROUP BY city ORDER BY net_gmv DESC",
    "SELECT 100.0*(SELECT COUNT(*) FROM night)/COUNT(*) AS night_share_pct FROM post",
    "SELECT hour_band, AVG(gmv) AS aov FROM post GROUP BY hour_band ORDER BY hour_band",
    "SELECT hour_band, 100.0*AVG(on_time) AS on_time_pct FROM post GROUP BY hour_band ORDER BY hour_band",
    "SELECT hour_band, AVG(cm) AS margin_per_order FROM post GROUP BY hour_band ORDER BY hour_band",
    "SELECT city, AVG(cm) AS margin_per_order FROM night GROUP BY city ORDER BY margin_per_order ASC LIMIT 1",
    "SELECT 100.0*AVG(CASE WHEN n >= 2 THEN 1.0 ELSE 0 END) AS repeat_rate FROM (SELECT customer_id,COUNT(*) n FROM night GROUP BY customer_id)",
    "SELECT hour_band,100.0*SUM(refund_gmv)/SUM(gmv) AS refund_pct FROM post GROUP BY hour_band ORDER BY hour_band",
    "SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicates FROM raw",
    "SELECT COUNT(*) AS utc_rows FROM raw WHERE substr(created_at,-1)='Z'",
    """WITH user_counts AS (SELECT a.customer_id,a.experiment_group,COUNT(n.order_id) AS n FROM assignment a LEFT JOIN night n ON a.customer_id=n.customer_id GROUP BY a.customer_id,a.experiment_group), rates AS (SELECT experiment_group, AVG(n) AS orders_per_user FROM user_counts GROUP BY experiment_group) SELECT (SELECT orders_per_user FROM rates WHERE experiment_group='free_delivery') AS free, (SELECT orders_per_user FROM rates WHERE experiment_group='control') AS control, 100.0*((SELECT orders_per_user FROM rates WHERE experiment_group='free_delivery')/(SELECT orders_per_user FROM rates WHERE experiment_group='control')-1) AS lift_pct"""
    ]
    results=[pd.read_sql_query(q,cx) for q in queries]
    meta=json.loads((OUT/'audit.json').read_text());b=pd.read_csv(OUT/'economics_band.csv').sort_values('hour_band')
    exp=pd.read_csv(OUT/'experiment.csv').set_index('metric').loc['Night orders / assigned user'];city=pd.read_csv(OUT/'economics_city.csv').query("hour_band=='Night'").sort_values('cm_per_order')
    assert results[0].iloc[0,0]==meta['delivered']==316981
    assert results[1].city.tolist()==['Bengaluru','Mumbai','Gurugram','Hyderabad']
    assert math.isclose(results[1].net_gmv.sum(),b.net_gmv.sum(),abs_tol=.02)
    assert math.isclose(results[2].iloc[0,0],100*b.iloc[1].orders/b.orders.sum())
    for qi,k in [(3,'aov'),(4,'on_time_pct'),(5,'cm_per_order'),(8,'refund_pct')]:
        assert all(math.isclose(x,y,abs_tol=1e-7) for x,y in zip(results[qi].iloc[:,1],b[k]))
    assert results[6].iloc[0,0]==city.iloc[0].city=='Hyderabad'
    assert math.isclose(results[6].iloc[0,1],city.iloc[0].cm_per_order)
    assert math.isclose(results[7].iloc[0,0],b.iloc[1].repeat_pct)
    assert results[9].iloc[0,0]==meta['duplicates']==3702
    assert results[10].iloc[0,0]==meta['raw_utc']==102224
    for x,y in zip(results[11].iloc[0],[exp.free_delivery,exp.control,exp.lift_pct]):assert math.isclose(x,y)
    expected_night=(d.hour<4);assert expected_night.eq(d.hour_band.eq('Night')).all()
    assert d.order_id.is_unique
    assert math.isclose(d.store_cost.sum(),meta['store_cost'],abs_tol=1e-5)
    assert meta['raw_rows']-meta['duplicates']-meta['tests']-meta['cancelled']-meta['refund_rows']==meta['delivered']
    assert d.ist.max()<'2026-11-23' and meta['store_nights']==16*56
    (ROOT/'answers.sql').write_text("-- Load delivered, assignment and raw tables using verify.py. All queries SQLite.\nCREATE VIEW post AS SELECT * FROM delivered WHERE ist >= '2026-09-28 00:00:00';\nCREATE VIEW night AS SELECT * FROM post WHERE hour >= 0 AND hour < 4;\n\n"+'\n\n'.join(f'-- Q{i+1}\n{q};' for i,q in enumerate(queries))+'\n')
    (OUT/'sql_verification.txt').write_text('All 12 independent SQLite checks passed.\n\n'+'\n\n'.join(f'Q{i+1}\n{r.to_string(index=False)}' for i,r in enumerate(results)))
    print('PASS: 12 independent SQL queries, raw ledger, timezone hour band, store-night reconciliation')
if __name__=='__main__':main()
