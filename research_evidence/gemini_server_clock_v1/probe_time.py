# read-only MT5 time-semantics probe: no order functions are called
import time, MetaTrader5 as mt5
from datetime import datetime, timedelta, timezone
assert mt5.initialize()
ti=mt5.terminal_info(); print("terminal", ti.path, "connected", ti.connected)
now=time.time(); tk=mt5.symbol_info_tick("GOLD#")
print("tick.time - time.time() =", tk.time-now, "s")
r=mt5.copy_rates_from_pos("GOLD#", mt5.TIMEFRAME_M1, 0, 1)
print("forming M1 bar time - time.time() =", int(r[0]["time"])-now, "s")
u=datetime.now(timezone.utc)
for lab,(a,b) in {"aware utc 14d":(u-timedelta(days=14),u),"aware utc+1d":(u-timedelta(days=14),u+timedelta(days=1)),
                  "naive local":(datetime.now()-timedelta(days=14),datetime.now())}.items():
    ds=mt5.history_deals_get(a,b) or ()
    ds=[d for d in ds if d.symbol=="GOLD#"]
    print(lab, len(ds), "last deal epoch-now(s)=", (ds[-1].time-now) if ds else None,
          datetime.fromtimestamp(ds[-1].time,timezone.utc) if ds else None)
ds=mt5.history_deals_get(u-timedelta(days=60),u+timedelta(days=1)) or ()
ds=[d for d in ds if d.symbol=="GOLD#"]
for d in ds[-4:]:
    print("deal",d.ticket,"time",datetime.fromtimestamp(d.time,timezone.utc),"msc",d.time_msc,"entry",d.entry,"magic",d.magic)
ps=mt5.positions_get(symbol="GOLD#") or ()
for p in ps: print("pos",p.ticket,"time-now(s)",p.time-now)
mt5.shutdown()
