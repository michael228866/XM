import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime

# ================= 🔧 均值回歸回測參數 =================
SYMBOL = "GOLD#"  
TIMEFRAME = mt5.TIMEFRAME_M15    # 👉 M15 級別：雜訊少，且每天都有極端偏離的機會
INITIAL_BALANCE = 1000.0         
RISK_PER_TRADE = 0.02            # 👉 單筆風險 2% (因為勝率高，可以稍微放大本金利用率)

# 盈虧比設定 (高勝率的秘密：TP 距離 < SL 距離)
TP_ATR = 1.0                     # 停利：賺 1 倍 ATR 就跑 (快進快出)
SL_ATR = 1.5                     # 停損：給 1.5 倍 ATR 的防守空間避免洗盤

def calculate_rsi(series, periods=14):
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1/periods, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/periods, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def run_backtest():
    print(f"🔄 正在連線 MT5 並自動抓取 {SYMBOL} M15 歷史數據...")
    if not mt5.initialize():
        print("❌ MT5 初始化失敗")
        return

    # 抓取最近 10000 根 M15 K線 (大約 100 天)
    rates = mt5.copy_rates_from_pos(SYMBOL, TIMEFRAME, 0, 10000)
    if rates is None or len(rates) == 0:
        print("❌ 無法獲取 M15 數據，請確認 MT5 有開啟 GOLD# 圖表！")
        mt5.shutdown()
        return
        
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    actual_days = (df['time'].iloc[-1] - df['time'].iloc[0]).days
    print(f"✅ 成功抓取 {len(df)} 根 K 線，約涵蓋過去 {actual_days} 天的行情。")
    
    # ⚙️ 核心均值回歸指標計算
    print("⚙️ 正在計算極端值指標 (Bollinger Bands, RSI, EMA200)...")
    
    # 1. 大趨勢過濾線
    df['ema_200'] = df['close'].ewm(span=200, adjust=False).mean()
    
    # 2. 布林通道 (20週期, 2.5 個標準差，專抓極端偏離)
    df['sma_20'] = df['close'].rolling(20).mean()
    df['std_20'] = df['close'].rolling(20).std()
    df['bb_upper'] = df['sma_20'] + (2.5 * df['std_20'])
    df['bb_lower'] = df['sma_20'] - (2.5 * df['std_20'])
    
    # 3. 動能指標與波幅
    df['rsi'] = calculate_rsi(df['close'])
    tr = pd.concat([df['high']-df['low'], abs(df['high']-df['close'].shift()), abs(df['low']-df['close'].shift())], axis=1).max(axis=1)
    df['atr'] = tr.rolling(14).mean()

    print(f"🚀 開始回測 V9 高勝率均值回歸版...")
    
    balance = INITIAL_BALANCE
    trades_history = []
    
    in_trade = False
    entry_price = 0
    sl_price = 0
    tp_price = 0
    trade_dir = 0 
    lot_size = 0
    spread = 0.3 
    
    for i in range(200, len(df)-1):
        # ==========================================
        # 🛡️ 1. 持倉管理：撞停損或撞停利
        # ==========================================
        if in_trade:
            curr_high = df.loc[i, 'high']
            curr_low = df.loc[i, 'low']
            
            if trade_dir == 1: # 多單
                if curr_low <= sl_price:
                    pnl = -(entry_price - sl_price) * lot_size * 100
                    balance += pnl
                    trades_history.append({'time': df.loc[i, 'time'], 'type': 'BUY', 'pnl': pnl, 'result': 'LOSS'})
                    in_trade = False
                elif curr_high >= tp_price:
                    pnl = (tp_price - entry_price) * lot_size * 100
                    balance += pnl
                    trades_history.append({'time': df.loc[i, 'time'], 'type': 'BUY', 'pnl': pnl, 'result': 'WIN'})
                    in_trade = False
                    
            elif trade_dir == -1: # 空單
                if curr_high >= sl_price:
                    pnl = -(sl_price - entry_price) * lot_size * 100
                    balance += pnl
                    trades_history.append({'time': df.loc[i, 'time'], 'type': 'SELL', 'pnl': pnl, 'result': 'LOSS'})
                    in_trade = False
                elif curr_low <= tp_price:
                    pnl = (entry_price - tp_price) * lot_size * 100
                    balance += pnl
                    trades_history.append({'time': df.loc[i, 'time'], 'type': 'SELL', 'pnl': pnl, 'result': 'WIN'})
                    in_trade = False
            continue 

        # ==========================================
        # 🎯 2. 尋找極端值進場點 (空倉狀態下)
        # ==========================================
        curr_close = df.loc[i, 'close']
        prev_close = df.loc[i-1, 'close']
        prev_low = df.loc[i-1, 'low']
        prev_high = df.loc[i-1, 'high']
        
        curr_ema200 = df.loc[i, 'ema_200']
        prev_bb_lower = df.loc[i-1, 'bb_lower']
        prev_bb_upper = df.loc[i-1, 'bb_upper']
        curr_bb_lower = df.loc[i, 'bb_lower']
        curr_bb_upper = df.loc[i, 'bb_upper']
        
        prev_rsi = df.loc[i-1, 'rsi']
        curr_atr = df.loc[i, 'atr']
        
        # 🟢 極端做多：長期多頭 + 刺穿下軌 + 收回通道 + RSI超賣
        if curr_close > curr_ema200: # 順大勢
            pierced_lower = prev_low < prev_bb_lower # 上一根K線刺穿下軌
            recovered_inside = curr_close > curr_bb_lower # 當前K線收回通道內
            is_oversold = prev_rsi < 35 # RSI 超賣確認
            
            if pierced_lower and recovered_inside and is_oversold:
                entry_price = df.loc[i+1, 'open'] + spread
                
                # 計算停損與停利 (SL > TP 造就高勝率)
                sl_dist = curr_atr * SL_ATR
                tp_dist = curr_atr * TP_ATR
                
                sl_price = entry_price - sl_dist
                tp_price = entry_price + tp_dist
                
                # 計算手數
                lot_size = (balance * RISK_PER_TRADE) / (sl_dist * 100)
                if lot_size < 0.01: lot_size = 0.01
                
                in_trade = True
                trade_dir = 1
                
        # 🔴 極端做空：長期空頭 + 刺穿上軌 + 收回通道 + RSI超買
        elif curr_close < curr_ema200: 
            pierced_upper = prev_high > prev_bb_upper 
            recovered_inside = curr_close < curr_bb_upper 
            is_overbought = prev_rsi > 65 
            
            if pierced_upper and recovered_inside and is_overbought:
                entry_price = df.loc[i+1, 'open'] - spread
                
                sl_dist = curr_atr * SL_ATR
                tp_dist = curr_atr * TP_ATR
                
                sl_price = entry_price + sl_dist
                tp_price = entry_price - tp_dist
                
                lot_size = (balance * RISK_PER_TRADE) / (sl_dist * 100)
                if lot_size < 0.01: lot_size = 0.01
                
                in_trade = True
                trade_dir = -1

    mt5.shutdown()
    
    # ==========================================
    # 📊 3. 產出報告
    # ==========================================
    print("\n" + "="*45)
    print("📊 V9 高勝率均值回歸版 (M15) 回測報告")
    print("="*45)
    print(f"測試涵蓋天數: 約 {actual_days} 天")
    print(f"初始本金: ${INITIAL_BALANCE:.2f}")
    print(f"最終本金: ${balance:.2f}")
    
    total_trades = len(trades_history)
    if total_trades > 0:
        win_trades = [t for t in trades_history if t['result'] == 'WIN']
        loss_trades = [t for t in trades_history if t['result'] == 'LOSS']
        
        win_rate = (len(win_trades) / total_trades * 100)
        net_profit = balance - INITIAL_BALANCE
        
        print(f"總進場次數: {total_trades} 次 (平均每天 {total_trades/max(1, actual_days):.1f} 次)")
        print(f"✅ 獲利次數 (吃一口就跑): {len(win_trades)} 次")
        print(f"❌ 虧損次數 (極端行情沒回頭): {len(loss_trades)} 次")
        print("-" * 45)
        print(f"🔥 超高勝率面板: {win_rate:.2f}%")
        print(f"淨利潤: ${net_profit:.2f} (報酬率: {(net_profit/INITIAL_BALANCE)*100:.2f}%)")
    else:
        print("期間內沒有觸發任何交易！")
    print("="*45)

if __name__ == "__main__":
    run_backtest()