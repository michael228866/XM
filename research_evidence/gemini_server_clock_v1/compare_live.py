# Read-only before/after comparison: real MT5 history_deals_get only; no order functions.
import sys, json, importlib.util
from datetime import datetime, timedelta, timezone
sys.path.insert(0, r"D:\XM\數據_dailyloss")
import gemini as new
spec = importlib.util.spec_from_file_location("gemini_orig", sys.argv[1]); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
mt5 = new.mt5; assert mt5.initialize()
HOST = timezone(timedelta(hours=8))
def at(t):
    class FixedDT(datetime):
        @classmethod
        def now(cls, tz=None): return t.astimezone(tz) if tz else t.astimezone(HOST).replace(tzinfo=None)
    return FixedDT
out = []
for label, t in [("3 min after the 12-04 exit (+13.68) (true 01:30Z)", datetime(2026,12,4,1,30,tzinfo=timezone.utc)),
                 ("server day start 12-04 + 30 min (true 22:30Z 12-03)", datetime(2026,12,3,22,30,tzinfo=timezone.utc)),
                 ("12-03 exit + 5 min (true 02:19Z 12-03)", datetime(2026,12,3,2,19,tzinfo=timezone.utc))]:
    old.datetime = at(t); new.utc_now = lambda t=t: t
    old.utc_now = lambda t=t: t
    r = {"case": label, "true_utc": t.isoformat()}
    r["old_daily_pnl"] = round(old.get_daily_realized_pnl(), 2); r["new_daily_pnl"] = round(new.get_daily_realized_pnl(), 2)
    r["old_entries"] = old.get_daily_entry_count(); r["new_entries"] = new.get_daily_entry_count()
    oe = old.utc_now(); os_ = oe - timedelta(days=14)
    od = [d for d in (mt5.history_deals_get(os_, oe) or ()) if d.magic == new.MAGIC_NUMBER]
    ne = new.server_clock_now() + new.SERVER_CLOCK_MARGIN
    nd = [d for d in (mt5.history_deals_get(ne - timedelta(days=14), ne) or ()) if d.magic == new.MAGIC_NUMBER]
    r["old_sync_last_deal"] = str(datetime.fromtimestamp(od[-1].time, timezone.utc)) if od else None
    r["new_sync_last_deal"] = str(datetime.fromtimestamp(nd[-1].time, timezone.utc)) if nd else None
    out.append(r)
mt5.shutdown()
print(json.dumps(out, indent=1, ensure_ascii=False))
