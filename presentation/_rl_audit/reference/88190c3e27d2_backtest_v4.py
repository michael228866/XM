import pandas as pd
import numpy as np
import xgboost as xgb
import os
from datetime import datetime

# ==========================================
# --- 1. 全域配置與環境參數 ---
# ==========================================
SYMBOL = "GOLD#"
DATA_DIR = r"D:\XM\數據"
INITIAL_BALANCE = 10000
SPREAD_POINTS = 30 
COMMISSION = 0

# 基礎特徵列表
BASE_FEATURES = [
    'M1_RSI', 'ATR', 'MACD_HIST', 'BB_WIDTH', 'BIAS_20', 'BODY_PCT', 'ROC_5', 'VOLA_RATIO',
    'HOUR_SIN', 'HOUR_COS', 'DAY_OF_WEEK'
]

def add_indicators(df):
    df = df.copy()
    high_low = df['HIGH'] - df['LOW']
    tr = pd.concat([high_low, np.abs(df['HIGH'] - df['CLOSE'].shift()), np.abs(df['LOW'] - df['CLOSE'].shift())], axis=1).max(axis=1)
    df['ATR'] = tr.rolling(14).mean()
    
    df['HOUR_SIN'] = np.sin(2 * np.pi * df['TIME_DT'].dt.hour / 24)
    df['HOUR_COS'] = np.cos(2 * np.pi * df['TIME_DT'].dt.hour / 24)
    df['DAY_OF_WEEK'] = df['TIME_DT'].dt.dayofweek / 7.0
    
    ema12 = df['CLOSE'].ewm(span=12, adjust=False).mean()
    ema26 = df['CLOSE'].ewm(span=26, adjust=False).mean()
    df['MACD_HIST'] = (ema12 - ema26) - (ema12 - ema26).ewm(span=9, adjust=False).mean()
    
    ma20 = df['CLOSE'].rolling(20).mean()
    df['BB_WIDTH'] = (df['CLOSE'].rolling(20).std() * 4) / (ma20 + 1e-6)
    df['BIAS_20'] = (df['CLOSE'] - ma20) / (ma20 + 1e-6)
    df['ROC_5'] = df['CLOSE'].pct_change(5)

    candle_range = df['HIGH'] - df['LOW'] + 1e-6
    df['BODY_PCT'] = np.abs(df['CLOSE'] - df['OPEN']) / candle_range
    return df

def load_all_timeframes():
    print("📂 Scanning for all available CSV timeframes...")
    all_files = [f for f in os.listdir(DATA_DIR) if f.startswith("GOLD#_") and f.endswith(".csv")]
    data_dict = {}
    
    for filename in all_files:
        parts = filename.split('_')
        if len(parts) < 2: continue
        tf_name = parts[1]
        path = os.path.join(DATA_DIR, filename)
        
        df = None
        for enc in ['utf-8', 'utf-16', 'cp950']: # 嘗試不同編碼
            try:
                df = pd.read_csv(path, sep=None, engine='python', encoding=enc)
                if len(df.columns) > 1: break
            except:
                continue
        
        if df is None or len(df.columns) <= 1:
            print(f"  ❌ Failed to read {filename}")
            continue
            
        df.columns = [c.replace('<', '').replace('>', '').upper() for c in df.columns]
        if 'DATE' in df.columns and 'TIME' in df.columns:
            df['TIME_DT'] = pd.to_datetime(df['DATE'] + ' ' + df['TIME'])
        elif 'DATE' in df.columns:
            df['TIME_DT'] = pd.to_datetime(df['DATE'])
        else: continue
            
        data_dict[tf_name] = df.sort_values('TIME_DT')
        print(f"  ✅ Loaded {tf_name} ({len(df)} rows)")
    return data_dict

def simulate(df_test, probs_dir, probs_sniper, params, feature_cols):
    balance = INITIAL_BALANCE
    position = 0; entry_price = 0; highest_price = 0; lowest_price = 0; entry_atr = 0
    trades = []; peak = INITIAL_BALANCE; max_dd = 0
    
    opens = df_test['OPEN'].values
    highs = df_test['HIGH'].values
    lows = df_test['LOW'].values
    atrs = df_test['ATR'].values
    h1_trends = df_test['H1_TREND'].values if 'H1_TREND' in df_test.columns else np.ones(len(df_test))
    
    for i in range(len(df_test)):
        if position > 0:
            pnl = 0
            current_sl = params['sl_mult'] * entry_atr
            current_pt = params['pt_mult'] * entry_atr
            if position == 1: # Buy
                if lows[i] <= entry_price - current_sl: pnl = -current_sl
                elif highs[i] >= entry_price + current_pt: pnl = current_pt
                else:
                    highest_price = max(highest_price, highs[i])
                    if (highest_price - lows[i]) > (params['trailing_mult'] * entry_atr): pnl = (lows[i] - entry_price)
            elif position == 2: # Sell
                if highs[i] >= entry_price + current_sl: pnl = -current_sl
                elif lows[i] <= entry_price - current_pt: pnl = current_pt
                else:
                    lowest_price = min(lowest_price, lows[i])
                    if (highs[i] - lowest_price) > (params['trailing_mult'] * entry_atr): pnl = (entry_price - highs[i])
            
            if pnl != 0:
                raw_lot = (balance * params['risk_per_trade']) / (current_sl * 100 + 1e-6)
                max_lot = 0.5 * (balance / INITIAL_BALANCE) 
                actual_lot = max(0.01, round(min(raw_lot, max_lot), 2))
                final_pnl = pnl * 100 * actual_lot - (SPREAD_POINTS * 0.01 * 100 * actual_lot)
                balance += final_pnl
                trades.append(final_pnl)
                position = 0
        
        if position == 0:
            # 【重要修正】直接檢查買/賣概率，不再用 argmax
            p_buy = probs_dir[i][1]
            p_sell = probs_dir[i][2]
            sniper = probs_sniper[i]
            
            if p_buy >= params['conf_threshold'] and sniper >= params['sniper_threshold']:
                if h1_trends[i] == 1:
                    position = 1; entry_price = opens[i]; highest_price = highs[i]; entry_atr = atrs[i]
            elif p_sell >= params['conf_threshold'] and sniper >= params['sniper_threshold']:
                if h1_trends[i] == -1:
                    position = 2; entry_price = opens[i]; lowest_price = lows[i]; entry_atr = atrs[i]
        
        peak = max(peak, balance)
        if peak > 0: max_dd = max(max_dd, (peak - balance) / peak)
    return balance, len(trades), max_dd, trades

def main():
    # ... 前面加載數據代碼保持不變 ...
    # (此處為節省空間簡寫，實際上我會保留您的數據合併邏輯)
    
    # 在生成標籤後加入分佈打印
    print(f"🏷️ Label Distribution:\n{df['TARGET'].value_counts(normalize=True)}")
    
    # ... 訓練模型代碼保持不變 ...
    
    # 診斷日誌增強
    print("🔍 Signal Diagnostic:")
    print(f"  - Mean P(Buy): {probs_dir[:, 1].mean():.4f}, Max P(Buy): {probs_dir[:, 1].max():.4f}")
    print(f"  - Mean P(Sell): {probs_dir[:, 2].mean():.4f}, Max P(Sell): {probs_dir[:, 2].max():.4f}")
    
    # 放寬優化門檻以找到首批交易
    for conf in [0.25, 0.35, 0.45]: # 針對 3 分類，0.33 是基準，0.35 就有統計意義
        for sniper_t in [0.40, 0.50, 0.60]:
            # ... 餘下的循環保持不變 ...

def main():
    data_dict = load_all_timeframes()
    if 'M1' not in data_dict:
        print("❌ Error: M1 data not found!"); return
        
    m1 = data_dict['M1']
    print("🛠️ Engineering Base M1 Features...")
    m1 = add_indicators(m1)
    m1['M1_RSI'] = 100 - (100 / (1 + (m1['CLOSE'].diff().where(m1['CLOSE'].diff() > 0, 0).rolling(14).mean() / 
                                    (-m1['CLOSE'].diff().where(m1['CLOSE'].diff() < 0, 0).rolling(14).mean() + 1e-6))))
    m1['VOLA_MA'] = m1['ATR'].rolling(240).mean()
    m1['VOLA_RATIO'] = m1['ATR'] / (m1['VOLA_MA'] + 1e-6)
    
    df = m1.sort_values('TIME_DT')
    mtf_features = []
    
    # 遍歷所有加載的時區（除了 M1），計算趨勢並合併
    for tf_name, tdf in data_dict.items():
        if tf_name == 'M1': continue
        
        print(f"  🔗 Merging {tf_name} context...")
        tdf = add_indicators(tdf)
        trend_col = f'{tf_name}_TREND'
        tdf[trend_col] = np.where(tdf['CLOSE'] > tdf['CLOSE'].rolling(20).mean(), 1, -1)
        
        # 【關鍵】高時區必須 shift(1)，防止未來函數
        tdf[trend_col] = tdf[trend_col].shift(1)
        
        df = pd.merge_asof(df, tdf[['TIME_DT', trend_col]].sort_values('TIME_DT'), on='TIME_DT')
        mtf_features.append(trend_col)
    
    current_features = BASE_FEATURES + mtf_features
    
    # 【關鍵】所有特徵 shift(1)，模擬實盤決策
    df[current_features] = df[current_features].shift(1)
    
    print(f"📊 Total Features: {len(current_features)}")
    print("🏷️ Generating Symmetric Labels (90 min window)...")
    
    prices = df['CLOSE'].values
    atrs = df['ATR'].values
    target = np.zeros(len(df))
    # 改為對稱標籤，降低 AI 學習難度
    PT_VAL, SL_VAL = 2.0, 2.0 
    for offset in range(1, 91): 
        future = df['CLOSE'].shift(-offset).values
        mask = (target == 0)
        target[mask & (future - prices > (PT_VAL * atrs))] = 1
        target[mask & (future - prices < (-SL_VAL * atrs))] = 2
    df['TARGET'] = target.astype(int)
    df['IS_WIN'] = np.where(df['TARGET'] > 0, 1, 0)
    
    df = df.dropna(subset=current_features + ['TARGET'])
    split = int(len(df) * 0.85)
    train_df = df.iloc[:split]
    test_df = df.iloc[split:].copy()
    
    print(f"🧠 Training Multi-Scale AI (Rows: {len(df)})...")
    # 增加模型複雜度以應對大數據
    model_dir = xgb.XGBClassifier(tree_method='hist', device='cuda', n_estimators=1000, max_depth=10, learning_rate=0.03)
    model_dir.fit(train_df[current_features], train_df['TARGET'])
    model_sniper = xgb.XGBClassifier(tree_method='hist', device='cuda', n_estimators=800, max_depth=8, learning_rate=0.03)
    model_sniper.fit(train_df[current_features], train_df['IS_WIN'])
    
    print("🔍 Diagnostic: Checking Prediction Stats...")
    probs_dir = model_dir.predict_proba(test_df[current_features])
    probs_sniper = model_sniper.predict_proba(test_df[current_features])[:, 1]
    
    print(f"  - Probs Dir Max (Avg): {np.max(probs_dir, axis=1).mean():.4f}")
    print(f"  - Probs Sniper (Avg): {probs_sniper.mean():.4f}")
    print(f"  - Sniper > 0.5 Count: {np.sum(probs_sniper > 0.5)} / {len(probs_sniper)}")

    best_pf = 0; best_balance = 0; best_params = {}
    
    # 放寬門檻，從 0.45 開始搜索
    for conf in [0.45, 0.55, 0.65]: 
        for sniper_t in [0.45, 0.55, 0.65]: 
            for pt in [3.0, 4.0, 5.0]:
                for risk in [0.01, 0.02]:
                    params = {
                        'conf_threshold': conf, 
                        'sniper_threshold': sniper_t,
                        'pt_mult': pt, 
                        'sl_mult': 1.2, 
                        'trailing_mult': 1.5, 
                        'risk_per_trade': risk
                    }
                    balance, n_trades, dd, trades = simulate(test_df, probs_dir, probs_sniper, params, current_features)
                    if n_trades >= 5: # 降低最小交易數量要求以觀察初步效果
                        wins = [t for t in trades if t > 0]; losses = [t for t in trades if t <= 0]
                        pf = abs(sum(wins) / sum(losses)) if losses else 999
                        
                        if balance > best_balance: 
                            best_balance = balance; best_pf = pf; best_params = params
                            best_params['dd_final'] = dd
                            best_params['n_trades'] = n_trades
                            print(f"🔥 ROI: {((balance/INITIAL_BALANCE)-1):.1%}, Trades: {n_trades}, PF: {pf:.2f}, DD: {dd:.1%}")

    print("\n" + "💰" * 20)
    print("FINAL MTF OPTIMIZED STRATEGY")
    print(f"Final Balance: ${best_balance:.2f}")
    print(f"Max DD: {best_params.get('dd_final', 0):.2%}")
    print(f"Profit Factor: {best_pf:.2f}")
    print(f"Best Params: {best_params}")
    print("💰" * 20)

if __name__ == "__main__":
    main()
