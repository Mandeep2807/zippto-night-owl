"""Create a paginated, presentation-quality PDF report and standalone CFO memo."""
from pathlib import Path
import json
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'outputs'; REPORT=ROOT/'report'
W,H=A4
GREEN='#176b4a'; DARK='#17372b'; INK='#183129'; MUTED='#62756c'; LIGHT='#eef5ee'; BORDER='#dce6df'; RED='#b14246'; LIME='#c5f36b'
def col(v):return HexColor(v)
def fmt(v,d=2):return f'{v:,.{d}f}'
def money(v,d=2):return 'INR '+fmt(v,d)
def pval(v):return f'{v:.3g}'
def text(c,x,y,s,size=11,color=INK,bold=False):c.setFillColor(col(color));c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,str(s))
def wrap(s,width,font='Helvetica',size=10):
    lines=[];line=''
    for word in str(s).split():
        test=(line+' '+word).strip()
        if pdfmetrics.stringWidth(test,font,size)>width and line:
            lines.append(line);line=word
        else:line=test
    if line:lines.append(line)
    return lines
def para(c,x,y,s,width=500,size=11,leading=15,color=INK,bold=False):
    font='Helvetica-Bold' if bold else 'Helvetica'
    for line in wrap(s,width,font,size):
        text(c,x,y,line,size,color,bold);y-=leading
    return y
def box(c,x,y,w,h,fill=LIGHT,stroke=None,r=10):
    c.setFillColor(col(fill));c.setStrokeColor(col(stroke or fill));c.roundRect(x,y,w,h,r,fill=1,stroke=bool(stroke))
def page(c,n,kicker,title,sub):
    c.setFillColor(col(DARK));c.rect(0,H-116,W,116,fill=1,stroke=0)
    text(c,36,H-30,'ZIPPTO  /  NIGHT OWL',11,LIME,True)
    text(c,36,H-51,kicker.upper(),9,'#b5cebd',True)
    text(c,36,H-82,title,25,'#ffffff',True)
    text(c,36,H-103,sub,10,'#dce9df')
    c.setStrokeColor(col(BORDER));c.line(36,35,W-36,35)
    text(c,36,20,'Zippto Night Owl v1.1  |  28 Sep - 22 Nov 2026  |  IST  |  INR',8,MUTED)
    c.setFillColor(col(MUTED));c.setFont('Helvetica',8);c.drawRightString(W-36,20,str(n))
    return H-142
def heading(c,y,s):text(c,36,y,s,15,GREEN,True);return y-22
def block(c,y,title,body):
    text(c,36,y,title,12,INK,True);return para(c,36,y-17,body,W-72,10.5,14)-12
def table(c,y,headers,rows,widths,size=9,leading=12):
    x=36;rh=26
    c.setFillColor(col(DARK));c.rect(x,y-rh,sum(widths),rh,fill=1,stroke=0)
    xx=x
    for h,w in zip(headers,widths):para(c,xx+6,y-15,h,w-12,8.7,10,'#ffffff',True);xx+=w
    y-=rh
    for i,row in enumerate(rows):
        lines=[wrap(v,w-12,'Helvetica',size) for v,w in zip(row,widths)]
        height=max(25,max(map(len,lines))*leading+10)
        c.setFillColor(col('#f1f6f2' if i%2==0 else '#ffffff'));c.rect(x,y-height,sum(widths),height,fill=1,stroke=0)
        xx=x
        for ls,w in zip(lines,widths):
            for j,l in enumerate(ls):text(c,xx+6,y-14-j*leading,l,size,INK)
            xx+=w
        y-=height
    return y-17
def bars(c,y,items,format_value,limit=300):
    maxval=max(abs(v) for _,v in items) or 1
    for label,v in items:
        text(c,36,y+3,label,10,INK,True);box(c,157,y,limit,12,'#e9efea',r=3)
        box(c,157,y,max(1,limit*abs(v)/maxval),12,RED if v<0 else GREEN,r=3)
        text(c,467,y+3,format_value(v),9,RED if v<0 else GREEN,True);y-=27
    return y-10
def memo(c,meta,band,city,exp,weekly,breaks):
    y=page(c,1,'CFO memo  |  decision in one page','Keep the pilot. Change the economics.','Recommendation: stop blanket free delivery; run a controlled redesign.')
    n=band.loc['Night'];d=band.loc['Day'];e=exp.loc['Night orders / assigned user'];m=exp.loc['Night variable CM / assigned user']
    cards=[('NIGHT CM / ORDER',money(n.cm_per_order),RED),('NIGHT REPEAT',fmt(n.repeat_pct)+'%',GREEN),('FREQUENCY LIFT','+'+fmt(e.lift_pct)+'%',GREEN)]
    for i,(label,value,cc) in enumerate(cards):
        x=36+i*176;box(c,x,y-74,165,74);text(c,x+11,y-19,label,9,MUTED,True);text(c,x+11,y-46,value,19,cc,True)
    y-=104
    y=heading(c,y,'Three pieces of evidence')
    y=block(c,y,'01  |  Nights have positive variable contribution, negative total CM.',f'{int(n.orders):,} night orders generated {money(n.cm+n.store_cost,0)} before fixed store costs, but the full {money(n.store_cost,0)} calendar cost created a {money(-n.cm,0)} loss. Day earns {money(d.cm_per_order)} per order.')
    y=block(c,y,'02  |  The habit signal is real; the subsidy economics are not.',f'Night repeat is {fmt(n.repeat_pct)}% and on-time is {fmt(n.on_time_pct)}%. Free delivery raises frequency by {fmt(e.lift_pct)}% (difference {e.difference:.4f} orders/user; 95% CI {e.ci_low:.4f} to {e.ci_high:.4f}), but variable CM/user falls {money(-m.difference)}. The week-16 lift is essentially zero.')
    y=block(c,y,'03  |  The network should not be treated as one market.',f'Bengaluru is near break-even at {money(city.loc["Bengaluru","cm_per_order"])} per night order; Hyderabad is worst at {money(city.loc["Hyderabad","cm_per_order"])}. Test capacity consolidation in the two weakest cities and targeted fees in the strongest.')
    y=heading(c,y,'Action and guardrails')
    y=para(c,36,y,'Next 4 weeks: randomize a capped or threshold-based offer against current fees; pilot fewer overlapping store hours only after checking demand, coverage and delivery SLAs. Gate expansion on nonnegative incremental CM/user, positive fully allocated night CM/order, and no material deterioration in on-time delivery or refunds.',W-72,10.5,15)-12
    y=heading(c,y,'Risks to the decision')
    y=para(c,36,y,'Only eight launch weeks; calendar and spillover effects can change demand. Pre-launch active rate and tenure are slightly imbalanced; adjusted results are directionally consistent. Assigned fixed cost is accounting allocation, not causal marginal cost. Cost sheet excludes explicit refund deductions; refund sensitivity makes nights worse.',W-72,10.5,15)
    assert y>45,y
    c.showPage()
def build_reports(q,meta):
    REPORT.mkdir(exist_ok=True)
    band=pd.read_csv(OUT/'economics_band.csv').set_index('hour_band')
    city=pd.read_csv(OUT/'economics_city.csv').query("hour_band=='Night'").set_index('city')
    exp=pd.read_csv(OUT/'experiment.csv').set_index('metric')
    weekly=pd.read_csv(OUT/'experiment_weekly.csv');breaks=pd.read_csv(OUT/'break_even.csv').set_index('city')
    checks=json.loads((OUT/'experiment_checks.json').read_text());nov=json.loads((OUT/'novelty_contrast.json').read_text());adj=pd.read_csv(OUT/'experiment_adjusted.csv').set_index('metric')
    c=canvas.Canvas(str(REPORT/'Zippto_CFO_Memo.pdf'),pagesize=A4);c.setTitle('Zippto Night Owl | CFO Memo');memo(c,meta,band,city,exp,weekly,breaks);c.save()
    c=canvas.Canvas(str(REPORT/'Zippto_Night_Owl_Report.pdf'),pagesize=A4);c.setTitle('Zippto Night Owl | Evidence-led decision report')
    memo(c,meta,band,city,exp,weekly,breaks)
    y=page(c,2,'01  |  data quality','Trust the denominator','One row per delivered order; refunds linked to the original IST order.')
    y=heading(c,y,'Raw-to-clean reconciliation')
    audit=pd.read_csv(OUT/'data_quality.csv')
    ar=audit.iloc[[0,4,5,6,7]][['issue','before','affected','after']]
    y=table(c,y,['Stage','Before','Removed','Remaining'],[[r.issue,fmt(r.before,0),fmt(r.affected,0),fmt(r.after,0)] for r in ar.itertuples()],[205,105,105,108])
    y=heading(c,y,'Planted issues and validation')
    y=block(c,y,'Timezone & city normalization',f'{meta["raw_utc"]:,} raw legacy_pos timestamps carry Z; convert UTC +05:30 only for those rows. 17,710 raw UTC records switch day/night classification after conversion. {meta["city_changes"]:,} city values mapped from aliases or whitespace; 4 canonical cities; delivered store/city agrees.')
    y=block(c,y,'Duplicates and test orders',f'{meta["duplicates"]:,} duplicate order IDs removed, but only {meta["exact_duplicates"]:,} identical raw rows. Normalize first, ensure values agree across duplicate IDs, then retain one. Test flags exclude {meta["tests"]:,} unique rows (917 raw).')
    y=block(c,y,'Refunds, cancellation and missingness',f'{meta["refund_rows"]:,} negative REFUNDED rows mapped by stripping -R; all match eligible delivered orders. Preserve original-order city, hour, and launch cohort, including 36 raw refund rows after the last delivery date. Exclude {meta["cancelled"]:,} cancelled rows. No missing delivered durations; 280,899 blank raw promo codes are valid.')
    y=para(c,36,y,'Verification: key uniqueness, timestamp parsing, canonical duplicate equivalence, delivery duration completeness, assignment and dimension joins, date coverage, and exact store-cost reconciliation are asserted in run.py.',W-72,10,14,MUTED)
    assert y>45,y;c.showPage()
    y=page(c,3,'02  |  unit economics','The hidden fixed-cost bill','Cost-sheet margin is the primary definition; refund-adjusted sensitivity is separate.')
    n=band.loc['Night'];d=band.loc['Day'];y=heading(c,y,'Margin bridge per delivered order')
    rows=[]
    for label,key in [('Gross GMV / order','aov'),('Contribution from goods after discount + fee','net_revenue'),('Rider cost','rider'),('Packaging','packaging'),('Fixed night store cost','store_cost'),('Contribution margin','cm'),('Refund-adjusted CM sensitivity','refund_adjusted_cm')]:
        vals=[v[key] if key=='aov' else v[key]/v.orders for v in [n,d]]
        rows.append([label,money(vals[0]),money(vals[1])])
    y=table(c,y,['Component','Night','Day'],rows,[263,130,130])
    y=heading(c,y,'Night CM per order by city')
    y=bars(c,y,[(i,float(r.cm_per_order)) for i,r in city.sort_values('cm_per_order',ascending=False).iterrows()],lambda v:fmt(v))
    y=block(c,y,'Cost completeness, including zero-order nights',f'16 enabled stores x 56 nights x INR 2,300 = {money(meta["store_cost"],0)}. The complete store-night calendar has {meta["empty_store_nights"]} empty nights; the pipeline nevertheless carries empty-night expense into city-week allocation so it can never disappear. Hour and group slices inherit proportional fixed-cost accounting.')
    y=para(c,36,y,'Formula: 0.22 x (GMV - discount) + delivery fee - rider(hour) - INR 7 packaging - allocated store-night cost. Q2/Q9 use actual refunded GMV; sensitivity subtracts 22% of refunded GMV from CM, not the full refund, because goods margin is 22%. Actual refund costs may differ.',W-72,10.1,14)
    assert y>45,y;c.showPage()
    y=page(c,4,'03  |  randomized experiment','Lift is not a business case','User-level intention-to-treat; all assigned users, including those with zero orders.')
    y=heading(c,y,'Effect estimates (free minus control)')
    metrics=['Night conversion','Night orders / assigned user','Night AOV','Night CM / assigned user','Night CM / order','Night variable CM / assigned user','Day orders / assigned user']
    rows=[]
    for k in metrics:
        r=exp.loc[k];sf=100 if k=='Night conversion' else 1
        label=k+(' (pp)' if sf==100 else '')
        rows.append([label,fmt(r.control*sf,3),fmt(r.free_delivery*sf,3),fmt(r.difference*sf,3),f'[{fmt(r.ci_low*sf,3)}, {fmt(r.ci_high*sf,3)}]',pval(r.p_value)])
    y=table(c,y,['Metric','Control','Free','Delta','95% CI','p'],rows,[161,65,65,67,116,49],8.2,11)
    y=heading(c,y,'Randomization and inference')
    y=para(c,36,y,f'{checks["control"]:,} control / {checks["free"]:,} free; 50:50 exact binomial SRM p={checks["srm_p_value"]:.3f}; city chi-square p={checks["city_balance_p_value"]:.3f}. Pre orders/user p={exp.loc["Pre-launch orders / user","p_value"]:.3f}, but pre-active rate differs by +{100*exp.loc["Pre-launch active rate","difference"]:.2f} pp (p={pval(exp.loc["Pre-launch active rate","p_value"])}) and tenure by {exp.loc["Pre-launch tenure days","difference"]:.2f} days. Both need sensitivity, not ignored balance claims. Fee compliance: all delivered night control orders cost INR 25; all free-delivery orders INR 0.',W-72,10,14)-10
    y=para(c,36,y,f'Adjusted user-level OLS with HC3 robust errors, pre orders, pre-active, tenure and city: frequency delta {adj.loc["Night orders / assigned user","adjusted_difference"]:.4f} (CI {adj.loc["Night orders / assigned user","ci_low"]:.4f} to {adj.loc["Night orders / assigned user","ci_high"]:.4f}); variable CM/user delta {money(adj.loc["Night variable CM / assigned user","adjusted_difference"])}. Unadjusted mean differences use Welch CIs; AOV and CM/order use user-clustered ratio-of-means delta method. Other outcomes are exploratory; p-values unadjusted for multiplicity.',W-72,10,14)-13
    y=block(c,y,'Interpretation','Conversion and AOV effects are not distinguishable from zero. Frequency is higher, but incremental variable margin per assigned user falls. Fixed-store allocation by arm is descriptive; no causal fixed cost is inferred. Assignment may affect operations/network demand through interference; no claim of long-term LTV.')
    assert y>45,y;c.showPage()
    y=page(c,5,'04  |  habit, novelty & forecast','The lift fades; plan cautiously','Bonus: day spillover, four-week demand forecast and break-even planning.')
    y=heading(c,y,'Novelty effect: weekly frequency delta')
    # Live evidence chart: plot point estimates and confidence intervals against zero.
    x0,x1=79,538;top,bottom=y-12,y-135;lo=-.01;hi=.04
    def yy(v):return bottom+(v-lo)/(hi-lo)*(top-bottom)
    for v in [-.01,0,.01,.02,.03,.04]:
        c.setStrokeColor(col(BORDER));c.line(x0,yy(v),x1,yy(v));text(c,36,yy(v)-3,f'{v:.2f}',8,MUTED)
    pts=[]
    for i,r in enumerate(weekly.itertuples()):
        x=x0+i*(x1-x0)/7;c.setStrokeColor(col('#83af95'));c.setLineWidth(2);c.line(x,yy(r.ci_low),x,yy(r.ci_high));pts.append((x,yy(r.difference)));text(c,x-9,bottom-14,f'W{r.week}',8,MUTED)
    c.setStrokeColor(col(GREEN));c.setLineWidth(2)
    for a,b in zip(pts,pts[1:]):c.line(*a,*b)
    for x,v in pts:c.setFillColor(col(GREEN));c.circle(x,v,3,fill=1,stroke=0)
    y=bottom-32
    y=para(c,36,y,f'W9 uplift {weekly.iloc[0].lift_pct:.1f}%; W16 {weekly.iloc[-1].lift_pct:.2f}%. Late (W15-16) minus early (W9-10) weekly treatment effect: {nov["difference"]:.4f} (95% CI {nov["ci_low"]:.4f} to {nov["ci_high"]:.4f}). Strong evidence of a decaying effect; weekly tests are exploratory.',W-72,10,14)-12
    y=heading(c,y,'Does night use spill into daytime?')
    sp=pd.read_csv(OUT/'day_spillover.csv')
    y=para(c,36,y,f'Night users average {sp.iloc[1].day_orders_mean:.3f} day orders vs {sp.iloc[0].day_orders_mean:.3f} for non-night users; pre-launch means were {sp.iloc[1].pre_orders_mean:.3f} vs {sp.iloc[0].pre_orders_mean:.3f}. These cohorts self-select. Randomized free-delivery ITT day frequency delta is {exp.loc["Day orders / assigned user","difference"]:.3f} (95% CI {exp.loc["Day orders / assigned user","ci_low"]:.3f} to {exp.loc["Day orders / assigned user","ci_high"]:.3f}); no strong evidence of a day halo.',W-72,10,14)-12
    y=heading(c,y,'Four-week night demand forecast')
    f=pd.read_csv(OUT/'forecast.csv');cv=pd.read_csv(OUT/'forecast_validation.csv')
    y=table(c,y,['Week starting','Forecast','Approx. planning range'],[[r.week_start,fmt(r.forecast,0),f'{fmt(r.low,0)} - {fmt(r.high,0)}'] for r in f.itertuples()],[178,155,190],9)
    y=para(c,36,y,f'Damped trend wins rolling-origin one-step MAE ({cv.iloc[0].rolling_mae:.1f} vs {cv.iloc[1].rolling_mae:.1f} and {cv.iloc[2].rolling_mae:.1f}; 5 folds). Ranges use t multiplier x residual RMSE x sqrt(h), heuristic only, short history and model-selection uncertainty. No future data used.',W-72,9.7,13)
    assert y>45,y;c.showPage()
    y=page(c,6,'05  |  decision lab & AI judgment','Make the next test pay','Scenario math is not a demand elasticity estimate.')
    y=heading(c,y,'City-level break-even demand at current mix')
    rows=[]
    for k,r in breaks.sort_values('cm_per_order',ascending=False).iterrows():rows.append([k,fmt(r.orders,0),money(r.cm_per_order),fmt(r.break_even_orders,0),fmt(r.incremental_orders_needed,0),money(r.fee_or_cost_gap_per_order)])
    y=table(c,y,['City','Orders','CM/order','Break-even orders','Extra orders','Gap/order'],rows,[100,73,90,93,77,90],8.5)
    y=para(c,36,y,'Break-even orders = ceil(fixed store cost / variable CM per order). Gap/order = max(0, -CM/order). This holds mix and cost fixed and assumes capacity; a higher fee can reduce volume. The interactive decision lab varies volume and net revenue per order.',W-72,10,14)-15
    y=heading(c,y,'Responsible AI use')
    y=block(c,y,'Where AI helped','AI assisted with data profiling, pipeline scaffolding, query construction, statistical analysis, report writing and dashboard design. All results are computed from the supplied data rather than model-generated numbers.')
    y=block(c,y,'Where AI was wrong - and what corrected it','Initial exact-row deduplication identified only 1,133 duplicates, but IDs revealed 3,702 duplicate order rows. Some duplicates differed solely in city aliases and UTC/IST representations. Normalizing city and time, then asserting canonical duplicate equality, corrected the undercount. This is an actual observed discrepancy, not a hypothetical anecdote.')
    y=block(c,y,'How the computation was checked','Raw-to-clean row reconciliation; city/store consistency; time-zone and boundary checks; unique IDs; refund linkage; full store-night ledger; independent SQLite answer validation; user-level confidence intervals; pre-treatment adjustment. The dashboard reaggregates the audited order facts and exact repeat counts.')
    y=block(c,y,'Ask the data: constrained by design','The interactive dashboard includes a deterministic local question router grounded in selected aggregates and experiment results. It is not an LLM and does not fabricate answers. Unsupported questions receive a clear fallback.')
    y=para(c,36,y,'Walkthrough: explain why same ID with different raw timestamps is not a new order; show the store-night calendar; distinguish assigned users from observed buyers; discuss novelty, imbalance and interference.',W-72,10,14,MUTED)
    assert y>45,y;c.showPage()
    for i,(start,end) in enumerate([(0,6),(6,12)],7):
        y=page(c,i,'06  |  answer key','Twelve business questions',f'Answers {start+1}-{end}  |  executable pandas queries use the frames in run.py.')
        for r in q.iloc[start:end].itertuples():
            text(c,36,y,f'{r.number:02d}  {r.question}',12,GREEN,True); y-=17
            y=para(c,36,y,r.answer,W-72,11,14,INK,True)-4
            y=para(c,36,y,'Query: '+r.pandas_query,W-72,9.1,12,MUTED)-13
            c.setStrokeColor(col(BORDER));c.line(36,y+10,W-36,y+10);y-=6
        y=para(c,36,57,'Definitions: d = clean delivered all weeks; p = post-launch; n = post-launch night; a = assignment; raw = original orders.',W-72,8.4,10,MUTED)
        c.showPage()
    c.save()
