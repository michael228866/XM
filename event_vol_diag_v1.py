"""Descriptive GOLD# volatility and M1 spread around USD importance-3 releases (development data only).

    python -B event_vol_diag_v1.py > research_evidence/event_vol_diag_v1.txt

Inputs: the MT5 historical calendar export (Common/Files/usd_calendar_values_v2_20261120_124740.csv) and the
E-039 archived replay_m1.csv.gz (server clock, incl. warm-up from 2025-08; all before E-039 read_until 2026-12-17, already examined). Forecast values are
not vintage-qualified, so the surprise correlation is descriptive only, not evidence of an edge.
"""
import pandas as pd, numpy as np
from scipy.stats import spearmanr
c=pd.read_csv(r"C:/Users/User/AppData/Roaming/MetaQuotes/Terminal/Common/Files/usd_calendar_values_v2_20261120_124740.csv")
m=pd.read_csv("training_runs/20261219T113026Z_research_e039_exp_gemini_cost_gate_v1/replay_m1.csv.gz",parse_dates=["TIME_DT"])
m["t"]=m.TIME_DT.dt.tz_localize(None); m=m.set_index("t"); m["rng"]=m.HIGH-m.LOW
e=c[(c.importance==3)].copy(); e["t"]=pd.to_datetime(e.scheduled_time,unit="s")
e=e[(e.t>m.index.min()+pd.Timedelta(hours=1))&(e.t<m.index.max()-pd.Timedelta(hours=1))]
# one row per release minute (several values can share a time); keep the event names together
rows=[]
for t,g in e.groupby("t"):
    pre=m.loc[t-pd.Timedelta(minutes=30):t-pd.Timedelta(minutes=1)]; post=m.loc[t:t+pd.Timedelta(minutes=29)]
    if len(pre)<25 or len(post)<25: continue
    a=g.dropna(subset=["actual","forecast"])
    rows.append({"t":t,"names":"|".join(sorted(g.name.unique()))[:40],"n_vals":len(g),
                 "vol_ratio":post.rng.mean()/pre.rng.mean(),"sp_pre":pre.SPREAD.mean(),"sp_post":post.SPREAD.mean(),
                 "sp_post_max":post.SPREAD.max(),"rng_first5":post.rng.iloc[:5].mean()/pre.rng.mean()})
r=pd.DataFrame(rows)
print("release minutes:",len(r), r.t.min(), r.t.max())
print("vol ratio post/pre: median %.2f p25 %.2f p75 %.2f; first-5-min ratio median %.2f"%(r.vol_ratio.median(),r.vol_ratio.quantile(.25),r.vol_ratio.quantile(.75),r.rng_first5.median()))
print("spread pts median pre %.1f post %.1f, post max median %.1f p90 %.1f"%(r.sp_pre.median(),r.sp_post.median(),r.sp_post_max.median(),r.sp_post_max.quantile(.9)))
top=r.assign(k=r.names.str.split("|").str[0]).groupby("k").agg(n=("vol_ratio","size"),vol_ratio=("vol_ratio","median"),first5=("rng_first5","median"),sp_max=("sp_post_max","median"))
print(top[top.n>=8].sort_values("vol_ratio",ascending=False).head(12).round(2).to_string())
# descriptive surprise link (forecast NOT qualified): standardized |actual-forecast| within event type
e2=e.dropna(subset=["actual","forecast"]).copy(); e2["s"]=(e2.actual-e2.forecast).abs()
e2["z"]=e2.groupby("event_id").s.transform(lambda s:s/(s.median() if s.median()>0 else np.nan))
z=e2.groupby("t").z.max()
j=r.set_index("t").join(z,how="inner").dropna(subset=["z"])
rho,p=spearmanr(j.z,j.vol_ratio); print("spearman(|surprise| scaled, vol_ratio) = %.3f p=%.4f n=%d (forecast unqualified; descriptive only)"%(rho,p,len(j)))
