from pathlib import Path
import pandas as pd
import json
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'outputs'
def build_dashboard(p,exp,forecast,meta):
    # No customer identifiers are exposed: integer tokens are pseudonymous and used only
    # to compute exact unique/repeat counts across any selected slice.
    codes,_=pd.factorize(p.customer_id,sort=True)
    p=p.assign(token=codes)
    rows=[]
    for (city,week,hour,group),g in p.groupby(['city','week','hour','experiment_group']):
        counts=g.token.value_counts()
        rows.append([city,int(week),int(hour),group,len(g),round(g.gmv.sum(),2),round(g.net_gmv.sum(),2),round(g.net_revenue.sum(),4),round(g.rider_cost.sum(),2),round(g.packaging_cost.sum(),2),round(g.store_cost.sum(),4),round(g.cm.sum(),4),int(g.on_time.sum()),round(g.refund_gmv.sum(),2),[[int(k),int(v)] for k,v in counts.items()]])
    data={'rows':rows,'experiment':json.loads(exp.to_json(orient='records')),'weekly':json.loads(pd.read_csv(OUT/'experiment_weekly.csv').to_json(orient='records')),'forecast':json.loads(forecast.to_json(orient='records')),'answers':json.loads(pd.read_csv(OUT/'12_answers.csv').to_json(orient='records')),'audit':meta,'checks':json.loads((OUT/'experiment_checks.json').read_text()),'break_even':json.loads(pd.read_csv(OUT/'break_even.csv').to_json(orient='records'))}
    html=(ROOT/'dashboard_template.html').read_text().replace('/*__DATA__*/',json.dumps(data,separators=(',',':')).replace('</','<\\/'))
    (ROOT/'dashboard.html').write_text(html)
