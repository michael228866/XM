// Forward capture of the USD economic calendar (MetaQuotes calendar inside MT5). No trading functions at all.
// Every 5 minutes reads the window [now - 3 days, now + 10 days] and appends a row whenever a value is first seen
// or any field changed (forecast, actual, previous, revised_previous, scheduled time, revision, impact).
// capture_utc / capture_server record WHEN this terminal saw the value, so forecasts are known-before-release
// and revisions get vintages. Times in the calendar itself are trade-server epoch seconds.
// Output: Common\Files\calendar_capture_v1\usd_YYYYMMDD.csv (UTC capture date), UTF-8, append-only.
// Also (v1.01) per-minute spread statistics of the chart symbol from every tick: tick count, min/mean/max spread in
// points, last bid/ask -> Common\Files\calendar_capture_v1\spread_<symbol>_YYYYMMDD.csv. History M1 keeps only the
// minute's minimum spread. The file name stays CalendarCaptureV1 because the profile chart refers to it.
// v1.02 adaptive: calendar every InpIntervalSeconds normally, every InpHotSeconds from 10 min before to 30 min after
// a USD event of importance >= 2. Around importance-3 events [-30 min, +60 min] every tick is saved with
// CopyTicksRange (continuing from the last saved time_msc, so none are skipped) to event_ticks_<symbol>_YYYYMMDD.csv;
// copied_utc is when this terminal copied the tick, so ticks recovered after a disconnect show a large lag
// and must not be treated as captured live.
#property strict
#property version "1.02"

input int InpIntervalSeconds = 300;
input int InpBackDays = 3;
input int InpAheadDays = 10;
input int InpHotSeconds = 10;

string g_keys[];
datetime g_min = 0;          // current minute (server time) being aggregated
int g_n = 0;
double g_smin = 0, g_smax = 0, g_ssum = 0, g_bid = 0, g_ask = 0;
datetime g_last_capture = 0;
datetime g_ev_time[];        // scheduled server times of USD events with importance >= 2
int g_ev_imp[];
long g_tick_msc = 0;         // last tick time_msc written to the event tick file
string g_sigs[];

string Val(long v) { return v == LONG_MIN ? "" : DoubleToString(v / 1000000.0, 6); }

int FindKey(const string key)
{
   for(int i = ArraySize(g_keys) - 1; i >= 0; i--)
      if(g_keys[i] == key) return i;
   return -1;
}

int OnInit()
{
   FolderCreate("calendar_capture_v1", FILE_COMMON);
   EventSetTimer(5);
   Capture();
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason) { FlushSpread(); EventKillTimer(); }

void OnTimer()
{
   datetime now = TimeTradeServer();
   if(g_min > 0 && now - g_min >= 120) FlushSpread();   // no ticks for a while: write the last minute
   int every = InWindow(now, 2, 600, 1800) ? InpHotSeconds : InpIntervalSeconds;
   if(now - g_last_capture >= every) Capture();
   if(InWindow(now, 3, 1800, 3600)) SaveEventTicks(now); else g_tick_msc = 0;
}

bool InWindow(datetime now, int min_imp, int before, int after)
{
   for(int i = ArraySize(g_ev_time) - 1; i >= 0; i--)
      if(g_ev_imp[i] >= min_imp && now >= g_ev_time[i] - before && now <= g_ev_time[i] + after) return true;
   return false;
}

datetime WindowStart(datetime now)
{
   datetime st = now;
   for(int i = ArraySize(g_ev_time) - 1; i >= 0; i--)
      if(g_ev_imp[i] >= 3 && now >= g_ev_time[i] - 1800 && now <= g_ev_time[i] + 3600) st = MathMin(st, g_ev_time[i] - 1800);
   return st;
}

void SaveEventTicks(datetime now)
{
   long from = g_tick_msc > 0 ? g_tick_msc + 1 : (long)WindowStart(now) * 1000;
   MqlTick ticks[];
   int n = CopyTicksRange(_Symbol, ticks, COPY_TICKS_ALL, (ulong)from, 0);
   if(n <= 0) return;
   MqlDateTime t; TimeToStruct(TimeGMT(), t);
   string name = StringFormat("calendar_capture_v1\\event_ticks_%s_%04d%02d%02d.csv", _Symbol, t.year, t.mon, t.day);
   bool fresh = !FileIsExist(name, FILE_COMMON);
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ, ',', CP_UTF8);
   if(h == INVALID_HANDLE) { Print("tick FileOpen failed: ", GetLastError()); return; }
   FileSeek(h, 0, SEEK_END);
   if(fresh) FileWrite(h, "time_msc_server", "bid", "ask", "flags", "copied_utc");
   string copied = TimeToString(TimeGMT(), TIME_DATE | TIME_SECONDS);
   for(int i = 0; i < n; i++)
      FileWrite(h, IntegerToString(ticks[i].time_msc), DoubleToString(ticks[i].bid, _Digits),
                DoubleToString(ticks[i].ask, _Digits), (int)ticks[i].flags, copied);
   FileClose(h);
   g_tick_msc = ticks[n - 1].time_msc;
}

void OnTick()
{
   MqlTick k;
   if(!SymbolInfoTick(_Symbol, k) || k.bid <= 0 || k.ask <= 0) return;
   datetime m = (datetime)(k.time - k.time % 60);
   if(m != g_min) { FlushSpread(); g_min = m; }
   double sp = (k.ask - k.bid) / _Point;
   if(g_n == 0) { g_smin = sp; g_smax = sp; g_ssum = 0; }
   g_smin = MathMin(g_smin, sp); g_smax = MathMax(g_smax, sp); g_ssum += sp; g_n++;
   g_bid = k.bid; g_ask = k.ask;
}

void FlushSpread()
{
   if(g_n == 0 || g_min == 0) return;
   MqlDateTime t; TimeToStruct(TimeGMT(), t);
   string name = StringFormat("calendar_capture_v1\\spread_%s_%04d%02d%02d.csv", _Symbol, t.year, t.mon, t.day);
   bool fresh = !FileIsExist(name, FILE_COMMON);
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ, ',', CP_UTF8);
   if(h == INVALID_HANDLE) { Print("spread FileOpen failed: ", GetLastError()); return; }
   FileSeek(h, 0, SEEK_END);
   if(fresh) FileWrite(h, "minute_server", "flush_utc", "ticks", "spread_min_pts", "spread_mean_pts", "spread_max_pts", "bid_last", "ask_last");
   FileWrite(h, TimeToString(g_min, TIME_DATE | TIME_MINUTES), TimeToString(TimeGMT(), TIME_DATE | TIME_SECONDS), g_n,
             DoubleToString(g_smin, 1), DoubleToString(g_ssum / g_n, 2), DoubleToString(g_smax, 1),
             DoubleToString(g_bid, _Digits), DoubleToString(g_ask, _Digits));
   FileClose(h);
   g_n = 0;
}

void Capture()
{
   datetime server_now = TimeTradeServer();
   datetime utc_now = TimeGMT();
   MqlCalendarValue values[];
   ResetLastError();
   int n = CalendarValueHistory(values, server_now - InpBackDays * 86400, server_now + InpAheadDays * 86400, NULL, "USD");
   if(n < 0) { Print("CalendarValueHistory failed: ", GetLastError()); return; }

   MqlDateTime t; TimeToStruct(utc_now, t);
   string name = StringFormat("calendar_capture_v1\\usd_%04d%02d%02d.csv", t.year, t.mon, t.day);
   bool fresh = !FileIsExist(name, FILE_COMMON);
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ, ',', CP_UTF8);
   if(h == INVALID_HANDLE) { Print("FileOpen failed: ", GetLastError()); return; }
   FileSeek(h, 0, SEEK_END);
   if(fresh)
      FileWrite(h, "capture_utc", "capture_server", "value_id", "event_id", "importance", "scheduled_server",
                "period", "revision", "actual", "forecast", "previous", "revised_previous", "impact_type", "name");

   g_last_capture = server_now;
   ArrayResize(g_ev_time, 0); ArrayResize(g_ev_imp, 0);
   int written = 0;
   for(int i = 0; i < n; i++)
   {
      MqlCalendarEvent ev;
      if(!CalendarEventById(values[i].event_id, ev)) continue;
      if(ev.importance >= CALENDAR_IMPORTANCE_MODERATE)
      {
         int j = ArraySize(g_ev_time);
         ArrayResize(g_ev_time, j + 1); ArrayResize(g_ev_imp, j + 1);
         g_ev_time[j] = values[i].time;
         g_ev_imp[j] = ev.importance == CALENDAR_IMPORTANCE_HIGH ? 3 : 2;
      }
      string sig = StringFormat("%I64d|%d|%s|%s|%s|%s|%d", (long)values[i].time, values[i].revision,
                                Val(values[i].actual_value), Val(values[i].forecast_value),
                                Val(values[i].prev_value), Val(values[i].revised_prev_value), values[i].impact_type);
      string key = IntegerToString((long)values[i].id);
      int k = FindKey(key);
      if(k >= 0 && g_sigs[k] == sig) continue;
      if(k < 0)
      {
         k = ArraySize(g_keys);
         ArrayResize(g_keys, k + 1);
         ArrayResize(g_sigs, k + 1);
         g_keys[k] = key;
      }
      g_sigs[k] = sig;
      FileWrite(h, TimeToString(utc_now, TIME_DATE | TIME_SECONDS), TimeToString(server_now, TIME_DATE | TIME_SECONDS),
                key, IntegerToString((long)values[i].event_id), (int)ev.importance,
                TimeToString(values[i].time, TIME_DATE | TIME_MINUTES), TimeToString(values[i].period, TIME_DATE),
                values[i].revision, Val(values[i].actual_value), Val(values[i].forecast_value),
                Val(values[i].prev_value), Val(values[i].revised_prev_value), values[i].impact_type, ev.name);
      written++;
   }
   FileClose(h);
   if(written > 0) PrintFormat("calendar capture: %d values read, %d rows written to %s", n, written, name);
}
