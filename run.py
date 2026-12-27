"""Rebuild every result, dashboard and report from the supplied v1.1 data."""
from pathlib import Path
import json, hashlib, math
import numpy as np
import pandas as pd
from scipy import stats
ROOT=Path(__file__).resolve().parent
RAW=ROOT/'data/raw'; OUT=ROOT/'outputs'
LAUNCH=pd.Timestamp('2026-09-28'); END=pd.Timestamp('2026-11-23'); START=pd.Timestamp('2026-08-03')
CITY={'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru','mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}
GROUPS=['control','free_delivery']
def pct(x): return f'{100*x:.2f}%'
def ru(x): return f'INR {x:,.2f}'
def dump(name, data): (OUT/name).write_text(json.dumps(data,indent=2,default=str,allow_nan=False))
def clean():
    raw=pd.read_csv(RAW/'orders.csv'); stores=pd.read_csv(RAW/'stores.csv'); customers=pd.read_csv(RAW/'customers.csv'); assignment=pd.read_csv(RAW/'experiment_assignment.csv'); costs=json.loads((RAW/'cost_sheet.json').read_text())
    x=raw.copy()
    x['city']=x.city.str.strip().str.lower().map(CITY)
    assert x.city.notna().all()
    utc=x.source_system.eq('legacy_pos')
    assert utc.equals(x.created_at.str.endswith('Z'))
    # Parse strings uniformly, then add the offset only to the UTC rows.
    parsed=pd.to_datetime(x.created_at,format='mixed',utc=True).dt.tz_localize(None)
    x['ist']=parsed+pd.to_timedelta(utc.astype(int)*330,unit='min')
    canonical=x.drop(columns=['created_at','source_system'])
    dup=x.duplicated('order_id')
    assert not canonical[canonical.order_id.duplicated(False)].groupby('order_id').nunique(dropna=False).gt(1).any().any(), 'Conflicting duplicate IDs'
    u=x.drop_duplicates('order_id').copy()
    clean=u[~u.is_test].copy()
    delivered=clean[clean.status.eq('DELIVERED')].copy()
    refunds=clean[clean.status.eq('REFUNDED')].copy()
    refunds['parent_id']=refunds.order_id.str.replace(r'-R$','',regex=True)
    assert refunds.gmv.lt(0).all()
    refund_by=refunds.groupby('parent_id').gmv.sum().mul(-1)
    delivered['refund_gmv']=delivered.order_id.map(refund_by).fillna(0)
    delivered['net_gmv']=delivered.gmv-delivered.refund_gmv
    store_city=stores.set_index('store_id').city
    assert delivered.city.eq(delivered.store_id.map(store_city)).all()
    assert delivered.customer_id.isin(customers.customer_id).all()
    assert delivered.rider_id.isin(pd.read_csv(RAW/'riders.csv').rider_id).all()
    assert delivered.delivered_minutes.notna().all() and delivered.gmv.gt(0).all()
    assert delivered.order_id.is_unique and assignment.customer_id.is_unique
    delivered['experiment_group']=delivered.customer_id.map(assignment.set_index('customer_id').experiment_group)
    assert delivered.experiment_group.notna().all()
    delivered['date']=delivered.ist.dt.normalize()
    delivered['week']=((delivered.date-START).dt.days//7+1).astype(int)
    delivered['hour']=delivered.ist.dt.hour
    delivered['hour_band']=np.where(delivered.hour.lt(4),'Night','Day')
    delivered['on_time']=delivered.delivered_minutes.le(delivered.promised_minutes).astype(int)
    delivered['rider_cost']=delivered.hour.map(pd.read_csv(RAW/'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order)
    assert delivered.rider_cost.notna().all()
    delivered['packaging_cost']=costs['packaging_cost_per_order']
    delivered['net_revenue']=costs['gross_margin_on_goods']*(delivered.gmv-delivered.discount)+delivered.delivery_fee
    delivered['variable_cm']=delivered.net_revenue-delivered.rider_cost-delivered.packaging_cost
    delivered['store_cost']=0.
    # Complete store-night calendar, including zero orders. Restrict operational dates to 56 nights.
    nights=pd.date_range(LAUNCH,END-pd.Timedelta(days=1))
    enabled=stores[stores.night_enabled][['store_id','city']]
    cal=enabled.merge(pd.DataFrame({'date':nights}),how='cross')
    post_night=delivered.ist.ge(LAUNCH)&delivered.hour_band.eq('Night')
    counts=delivered.loc[post_night].groupby(['store_id','date']).size().rename('orders')
    cal=cal.merge(counts,on=['store_id','date'],how='left');cal.orders=cal.orders.fillna(0).astype(int)
    cal['cost']=costs['night_store_cost_per_store_per_night_inr']
    cal['week']=((cal.date-START).dt.days//7+1).astype(int)
    assert delivered.loc[post_night,'store_id'].isin(enabled.store_id).all()
    keys=pd.MultiIndex.from_frame(delivered.loc[post_night,['store_id','date']])
    delivered.loc[post_night,'store_cost']=cal.set_index(['store_id','date']).cost.reindex(keys).to_numpy()/counts.reindex(keys).to_numpy()
    # Empty-night expense is real. Allocate to remaining orders in city-week so filtered totals reconcile.
    empty=cal[cal.orders.eq(0)].groupby(['city','week']).cost.sum()
    cw=delivered.loc[post_night].groupby(['city','week']).size()
    assert empty.index.isin(cw.index).all(), 'Zero-demand city-week requires separate ledger'
    keys=pd.MultiIndex.from_frame(delivered.loc[post_night,['city','week']])
    delivered.loc[post_night,'store_cost']+=empty.reindex(keys,fill_value=0).to_numpy()/cw.reindex(keys).to_numpy()
    delivered['cm']=delivered.variable_cm-delivered.store_cost
    delivered['refund_adjusted_cm']=delivered.cm-costs['gross_margin_on_goods']*delivered.refund_gmv
    assert np.isclose(delivered.store_cost.sum(),cal.cost.sum())
    assert delivered.ist.lt(END).all() and delivered.ist.ge(START).all()
    raw_ref=raw.status.eq('REFUNDED')
    unmatched=refunds[~refunds.parent_id.isin(delivered.order_id)]
    audit=[
      ['Raw input',len(raw),0,len(raw),'All raw rows, including refunds'],
      ['City aliases / whitespace',len(raw),int(raw.city.ne(x.city).sum()),len(x),'Map spelling variants to four canonical cities; cross-check stores'],
      ['UTC timestamps',len(raw),int(utc.sum()),len(x),'Convert only legacy_pos UTC +05:30; app is already IST'],
      ['UTC hour-band switches',len(raw),int((utc & (parsed.dt.hour.lt(4)!=x.ist.dt.hour.lt(4))).sum()),len(x),'Diagnostic: date/hour classification changes after timezone correction'],
      ['Duplicate IDs',len(x),int(dup.sum()),len(u),f'Canonical ID deduplication; {raw.duplicated().sum()} exact raw duplicates; zero canonical conflicts'],
      ['Test rows',len(u),int(u.is_test.sum()),len(clean),'Exclude test orders after deduplication'],
      ['Cancelled orders',len(clean),int(clean.status.eq("CANCELLED").sum()),len(clean)-int(clean.status.eq("CANCELLED").sum()),'Exclude from delivered denominator'],
      ['Refund rows',len(clean)-int(clean.status.eq("CANCELLED").sum()),len(refunds),len(delivered),f'Link -R suffix to parent; {len(unmatched)} unmatched refund rows excluded'],
      ['Delivered duration missing',len(delivered),int(delivered.delivered_minutes.isna().sum()),len(delivered),'No imputation needed; blanks on non-delivered rows are expected'],
      ['Promo code blanks',len(raw),int(raw.promo_code.isna().sum()),len(raw),'Not a quality failure: means no recorded promotion'],
    ]
    pd.DataFrame(audit,columns=['issue','before','affected','after','fix']).to_csv(OUT/'data_quality.csv',index=False)
    pd.DataFrame({'raw_city':raw.city,'canonical_city':x.city}).value_counts().rename('rows').reset_index().to_csv(OUT/'city_mapping.csv',index=False)
    cal.to_csv(OUT/'store_nights.csv',index=False)
    audit_meta={'raw_rows':len(raw),'duplicates':int(dup.sum()),'raw_utc':int(utc.sum()),'exact_duplicates':int(raw.duplicated().sum()),'tests':int(u.is_test.sum()),'cancelled':int(clean.status.eq('CANCELLED').sum()),'refund_rows':len(refunds),'unmatched_refund_rows':len(unmatched),'matched_refund_rows':len(refunds)-len(unmatched),'delivered':len(delivered),'city_changes':int(raw.city.ne(x.city).sum()),'store_nights':len(cal),'empty_store_nights':int(cal.orders.eq(0).sum()),'store_cost':float(cal.cost.sum()),'empty_cost':float(cal.loc[cal.orders.eq(0),'cost'].sum())}
    dump('audit.json',audit_meta)
    return delivered,cal,customers,assignment,audit_meta

def summary(f,by):
    g=f.groupby(by,observed=True)
    s=g.agg(orders=('order_id','size'),gmv=('gmv','sum'),discount=('discount','sum'),delivery_fee=('delivery_fee','sum'),refund_gmv=('refund_gmv','sum'),net_gmv=('net_gmv','sum'),net_revenue=('net_revenue','sum'),rider=('rider_cost','sum'),packaging=('packaging_cost','sum'),store_cost=('store_cost','sum'),cm=('cm','sum'),refund_adjusted_cm=('refund_adjusted_cm','sum'),on_time=('on_time','sum'),customers=('customer_id','nunique')).reset_index()
    for k,n in [('aov','gmv'),('cm_per_order','cm'),('refund_adjusted_cm_per_order','refund_adjusted_cm'),('on_time_pct','on_time')]: s[k]=s[n]/s.orders*(100 if k=='on_time_pct' else 1)
    s['refund_pct']=100*s.refund_gmv/s.gmv
    s['repeat_pct']=g.customer_id.apply(lambda z:100*z.value_counts().ge(2).mean()).to_numpy()
    return s

def questions(d,a,meta):
    p=d[d.ist.ge(LAUNCH)].copy(); n=p[p.hour_band.eq('Night')]; b=summary(p,['hour_band']).set_index('hour_band'); city=summary(n,['city']).sort_values('cm_per_order')
    c=p.groupby('city').net_gmv.sum().sort_values(ascending=False)
    exp=n.groupby('experiment_group').size().reindex(GROUPS)/a.experiment_group.value_counts().reindex(GROUPS)
    def pair(k,fmt): return 'Night: '+fmt(b.loc['Night',k])+' | Day: '+fmt(b.loc['Day',k])
    rows=[
       ('Delivered orders, all 16 weeks',f'{len(d):,}',"len(d)"),
       ('Ranked city net GMV since launch','; '.join(f'{i+1}. {k}: {ru(v)}' for i,(k,v) in enumerate(c.items())),"p.groupby('city').net_gmv.sum().sort_values(ascending=False)"),
       ('Night share since launch',pct(len(n)/len(p)),"100*len(n)/len(p)"),
       ('GMV AOV',pair('aov',ru),"p.groupby('hour_band').gmv.mean()"),
       ('On-time delivery',pair('on_time_pct',lambda v:f'{v:.2f}%'),"p.groupby('hour_band').on_time.mean()*100"),
       ('Contribution margin / order',pair('cm_per_order',ru),"p.groupby('hour_band').cm.mean()  # full store-night cost included"),
       ('Worst night city',f"{city.iloc[0].city}: {ru(city.iloc[0].cm_per_order)}","n.groupby('city').cm.mean().sort_values().head(1)"),
       ('Night repeat rate',pct(n.customer_id.value_counts().ge(2).mean()),"n.customer_id.value_counts().ge(2).mean()*100"),
       ('Refund rate',pair('refund_pct',lambda v:f'{v:.2f}%'),"p.groupby('hour_band').refund_gmv.sum()/p.groupby('hour_band').gmv.sum()*100"),
       ('Duplicate order rows removed',f"{meta['duplicates']:,}","raw.duplicated('order_id').sum()"),
       ('Raw UTC rows',f"{meta['raw_utc']:,}","raw.created_at.str.endswith('Z').sum()"),
       ('Night orders / assigned user and lift',f"Free: {exp.free_delivery:.5f} | Control: {exp.control:.5f} | Lift: {pct(exp.free_delivery/exp.control-1)}","r=n.groupby('experiment_group').size()/a.experiment_group.value_counts(); 100*(r['free_delivery']/r['control']-1)"),
    ]
    q=pd.DataFrame(rows,columns=['question','answer','pandas_query']);q.insert(0,'number',range(1,13));q.to_csv(OUT/'12_answers.csv',index=False)
    for by,name in [(['hour_band'],'economics_band'),(['city','hour_band'],'economics_city'),(['hour'],'economics_hour'),(['week','hour_band'],'weekly'),(['city','week','hour_band'],'city_week')]: summary(p,by).to_csv(OUT/(name+'.csv'),index=False)
    return p,n,q

def comparison(users,numer,denom=None):
    """User-level Welch/delta method CI (ratio-of-means if denom given)."""
    vals=[]; vars=[]; ns=[]
    for group in GROUPS:
        v=users[users.experiment_group.eq(group)]; y=v[numer].to_numpy(float)
        ns.append(len(v))
        if denom:
            x=v[denom].to_numpy(float); theta=y.mean()/x.mean(); inf=(y-theta*x)/x.mean()
        else: theta=y.mean(); inf=y
        vals.append(float(theta)); vars.append(float(np.var(inf,ddof=1)/len(v)))
    delta=vals[1]-vals[0]; se=math.sqrt(sum(vars)); df=(sum(vars)**2)/sum(v*v/(n-1) for v,n in zip(vars,ns)) if se else 1
    crit=stats.t.ppf(.975,df)
    return {'control':vals[0],'free_delivery':vals[1],'difference':delta,'ci_low':delta-crit*se,'ci_high':delta+crit*se,'p_value':float(2*stats.t.sf(abs(delta/se),df)) if se else 1.,'lift_pct':(100*delta/vals[0]) if vals[0]!=0 else None,'n_control':ns[0],'n_free':ns[1]}

def experiment(d,p,n,customers,a):
    u=a.merge(customers,on='customer_id',validate='1:1').set_index('customer_id')
    pre=d[d.ist.lt(LAUNCH)]
    def add_agg(f,prefix):
        ag=f.groupby('customer_id').agg(orders=('order_id','size'),gmv=('gmv','sum'),cm=('cm','sum'),variable_cm=('variable_cm','sum'))
        for c in ag: u[prefix+c]=ag[c]
    add_agg(pre,'pre_'); add_agg(n,'night_');add_agg(p[p.hour_band.eq('Day')],'day_')
    u=u.fillna(0); u['converted']=u.night_orders.gt(0).astype(int);u['pre_active']=u.pre_orders.gt(0).astype(int)
    u['tenure_days']=(LAUNCH-pd.to_datetime(u.signup_date)).dt.days
    results=[]
    for label,num,denom in [('Night conversion','converted',None),('Night orders / assigned user','night_orders',None),('Night AOV','night_gmv','night_orders'),('Night CM / assigned user','night_cm',None),('Night CM / order','night_cm','night_orders'),('Night variable CM / assigned user','night_variable_cm',None),('Day orders / assigned user','day_orders',None),('Pre-launch orders / user','pre_orders',None),('Pre-launch active rate','pre_active',None),('Pre-launch tenure days','tenure_days',None)]:
        results.append({'metric':label,**comparison(u,num,denom)})
    # Sensitivity: randomized intent-to-treat with pre-treatment covariates only;
    # OLS HC3 sandwich SE (linear probability model for conversion).
    cov=pd.get_dummies(u.city,drop_first=True,dtype=float)
    X=np.column_stack([np.ones(len(u)),u.experiment_group.eq('free_delivery').astype(float),u.pre_orders,u.pre_active,u.tenure_days,cov])
    inv=np.linalg.inv(X.T@X); leverage=np.einsum('ij,jk,ik->i',X,inv,X)
    adjusted=[]
    for label,target in [('Night conversion','converted'),('Night orders / assigned user','night_orders'),('Night CM / assigned user','night_cm'),('Night variable CM / assigned user','night_variable_cm'),('Day orders / assigned user','day_orders')]:
        y=u[target].to_numpy(float); beta=inv@X.T@y; res=y-X@beta
        meat=X.T@((res/(1-leverage))[:,None]**2*X); se=np.sqrt((inv@meat@inv)[1,1])
        adjusted.append({'metric':label,'adjusted_difference':beta[1],'ci_low':beta[1]-1.96*se,'ci_high':beta[1]+1.96*se,'p_value':2*stats.norm.sf(abs(beta[1]/se))})
    pd.DataFrame(adjusted).to_csv(OUT/'experiment_adjusted.csv',index=False)
    n.groupby('experiment_group').delivery_fee.agg(['size','min','max','mean']).to_csv(OUT/'experiment_fee_compliance.csv')
    exp=pd.DataFrame(results)
    exp.to_csv(OUT/'experiment.csv',index=False)
    balance=pd.crosstab(u.city,u.experiment_group)
    chi,pval,_,_=stats.chi2_contingency(balance)
    srm=stats.binomtest(int(a.experiment_group.eq('free_delivery').sum()),len(a),.5).pvalue
    balance.to_csv(OUT/'experiment_balance_city.csv')
    dump('experiment_checks.json',{'srm_p_value':float(srm),'city_balance_p_value':float(pval),'assignment_rows':len(a),'free':int(a.experiment_group.eq('free_delivery').sum()),'control':int(a.experiment_group.eq('control').sum())})
    weekly=[]
    for w in range(9,17):
        u['weekly_orders']=n[n.week.eq(w)].groupby('customer_id').size().reindex(u.index,fill_value=0)
        weekly.append({'week':w,**comparison(u,'weekly_orders')})
    pd.DataFrame(weekly).to_csv(OUT/'experiment_weekly.csv',index=False)
    # Pre-specified early vs late within-user contrast accounts for serial dependence.
    early=n[n.week.le(10)].groupby('customer_id').size().reindex(u.index,fill_value=0)/2
    late=n[n.week.ge(15)].groupby('customer_id').size().reindex(u.index,fill_value=0)/2
    u['early_late']=late-early
    dump('novelty_contrast.json',comparison(u,'early_late'))
    u['night_user']=u.night_orders.gt(0)
    day=u.groupby('night_user').agg(users=('day_orders','size'),day_orders_mean=('day_orders','mean'),pre_orders_mean=('pre_orders','mean'))
    day.to_csv(OUT/'day_spillover.csv')
    return exp,u

def forecast(n):
    y=n.groupby('week').size().reindex(range(9,17),fill_value=0).to_numpy(float)
    models={'last_week':lambda a: a[-1], 'trailing_3':lambda a: np.mean(a[-3:]), 'damped_trend':lambda a: max(0,a[-1]+.5*np.polyfit(np.arange(len(a)),a,1)[0])}
    scores=[]; res={}
    for name,fn in models.items():
        errors=np.array([y[t]-fn(y[:t]) for t in range(3,len(y))]);res[name]=errors
        scores.append({'model':name,'rolling_mae':float(np.abs(errors).mean()),'rolling_rmse':float(np.sqrt(np.mean(errors**2)))})
    cv=pd.DataFrame(scores).sort_values('rolling_mae');cv.to_csv(OUT/'forecast_validation.csv',index=False)
    name=cv.iloc[0].model; fn=models[name]; hist=list(y); err=res[name]; sd=math.sqrt(np.mean(err**2)); out=[]
    for h in range(1,5):
        f=float(fn(np.array(hist))); hist.append(f); width=stats.t.ppf(.975,len(err)-1)*sd*math.sqrt(h)
        out.append({'week':16+h,'week_start':(START+pd.Timedelta(weeks=15+h)).date().isoformat(),'forecast':round(f),'low':max(0,round(f-width)),'high':round(f+width),'model':name})
    pd.DataFrame(out).to_csv(OUT/'forecast.csv',index=False)
    return pd.DataFrame(out)

def main():
    OUT.mkdir(exist_ok=True);d,cal,c,a,meta=clean(); p,n,q=questions(d,a,meta);exp,u=experiment(d,p,n,c,a);f=forecast(n)
    # Loss recovery: threshold per order and per city, under observed mix and fixed store cost.
    s=summary(n,['city']);s['variable_cm_per_order']=(s.cm+s.store_cost)/s.orders
    s['break_even_orders']=np.where(s.variable_cm_per_order>0,np.ceil(s.store_cost/s.variable_cm_per_order),np.nan)
    s['incremental_orders_needed']=np.maximum(0,s.break_even_orders-s.orders)
    s['fee_or_cost_gap_per_order']=np.maximum(0,-s.cm_per_order)
    s.to_csv(OUT/'break_even.csv',index=False)
    d.to_csv(OUT/'clean_orders.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    fingerprints={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(RAW.iterdir()) if p.is_file()}
    dump('raw_sha256.json',fingerprints)
    from dashboard_build import build_dashboard
    from report_build import build_reports
    build_dashboard(p,exp,f,meta)
    build_reports(q,meta)
    print(q.to_string(index=False));print('\nOUTPUTS:',OUT)
if __name__=='__main__': main()
