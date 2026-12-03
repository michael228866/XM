import pandas as pd
import numpy as np

# ================= 策略參數 (XM Micro 黃金) =================
filename = 'GOLD_MICRO.csv'         # 請確認你的 MT5 匯出檔名
target_timeframe = '1h'             # 鎖定 1小時線抓趨勢

initial_capital = 350.0             # 本金 $350 (極限操作)
account_leverage = 1000.0           # 槓桿 1000倍
min_lot_size = 0.1                  # 限制: 最低 0.1 手
contract_size = 100.0               # 1手 = 100 oz (請確認你的合約規格)
                                    # 0.1手 = 10 oz = 跳動 $1 賺賠 $10

spread = 0.40                       # 預設點差 $0.40 (若 MT5 資料有 spread 欄位會優先使用)
stop_loss_pct = 0.02                # 2% 移動停利 (黃金波動 $50 美金就出場)
commission = 0.0                    # 免手續費
# ==========================================================

print(f"🚀 啟動 XM Micro 黃金機器人 (MT5 數據版)...")
print(f"   本金: ${initial_capital} | 槓桿: {account_leverage}x | 最低: {min_lot_size} Lot")

# 1. 智慧讀取資料 (支援 MT5 格式)
try:
    # 嘗試讀取 CSV
    df_raw = pd.read_csv(filename)
    
    # 清理欄位名稱 (移除 < > 並轉小寫)
    df_raw.columns = [c.replace('<', '').replace('>', '').lower() for c in df_raw.columns]
    
    # 判斷是否為 MT5 格式 (有 date 和 time 兩欄)
    if 'date' in df_raw.columns and 'time' in df_raw.columns:
        print("   偵測到 MT5 格式，正在合併日期時間...")
        df_raw['datetime'] = pd.to_datetime(df_raw['date'] + ' ' + df_raw['time'])
        df_raw.set_index('datetime', inplace=True)
        # 刪除多餘欄位
        df_raw.drop(columns=['date', 'time'], inplace=True)
    elif 'date' in df_raw.columns:
        # 一般格式
        df_raw['date'] = pd.to_datetime(df_raw['date'])
        df_raw.set_index('date', inplace=True)
    else:
        print("❌ 錯誤：CSV 格式無法識別 (找不到 date 欄位)")
        exit()
        
    # 檢查是否有 spread 欄位 (MT5 有時候會匯出)
    has_real_spread = 'spread' in df_raw.columns
    if has_real_spread:
        print("   ✅ 成功讀取真實點差數據！")
    
    # 2. 轉換週期 (Resample) -> 1H
    ohlc_dict = {
        'open': 'first', 
        'high': 'max', 
        'low': 'min', 
        'close': 'last'
    }
    # 如果有 spread，取平均值
    if has_real_spread:
        ohlc_dict['spread'] = 'mean'
        
    df = df_raw.resample(target_timeframe).agg(ohlc_dict)
    df.dropna(inplace=True)
    print(f"   資料處理完成: {len(df)} 筆 K棒 [{target_timeframe}]")

except FileNotFoundError:
    print(f"❌ 找不到 {filename}，請確認是否已從 MT5 匯出並存檔！")
    exit()

# 3. 計算指標
df['EMA_12'] = df['close'].ewm(span=12, adjust=False).mean()
df['EMA_26'] = df['close'].ewm(span=26, adjust=False).mean()
df['MACD_Line'] = df['EMA_12'] - df['EMA_26']
df['MACD_Signal'] = df['MACD_Line'].ewm(span=9, adjust=False).mean()
df['EMA_200'] = df['close'].ewm(span=200, adjust=False).mean()

# 4. 回測變數
balance = initial_capital
position_lots = 0.0
entry_price = 0.0
highest_price = 0.0
margin_used = 0.0

trade_count = 0
win_count = 0
bust = False 

print("\n" + "="*95)
print(f"{'日期':<20} {'動作':<10} {'價格':<8} {'手數':<8} {'槓桿':<6} {'點差':<6} {'損益($)':<10} {'餘額'}")
print("="*95)

for i in range(200, len(df)):
    if bust: break

    today = df.iloc[i]
    yesterday = df.iloc[i-1]
    current_price = today['close']
    current_time = df.index[i]
    
    # 動態獲取當前點差 (如果有數據)
    current_spread = (today['spread'] * 0.01) if has_real_spread else spread
    # MT5 的 spread 單位通常是 point (0.01)，例如 40 points = $0.40
    
    # --- 持倉狀態檢查 ---
    if position_lots > 0:
        # 更新最高價
        if current_price > highest_price:
            highest_price = current_price
            
        # 1. 爆倉檢查 (XM 強制平倉 20%)
        # 淨值 = 餘額 + 未平倉損益
        unrealized_pnl = (current_price - entry_price) * position_lots * contract_size
        equity = balance + unrealized_pnl
        
        if equity <= (margin_used * 0.2): 
            print(f"💥 {str(current_time)} 爆倉 (Stop Out)! 價格:{current_price:.2f} 殘值:{equity:.2f}")
            balance = 0
            bust = True
            break
            
        # 2. 出場條件: 2% 移動停利 或 MACD 死亡交叉
        stop_price = highest_price * (1 - stop_loss_pct)
        is_stop_loss = current_price < stop_price
        is_dead_cross = (yesterday['MACD_Line'] > yesterday['MACD_Signal']) and \
                        (today['MACD_Line'] < today['MACD_Signal'])
        
        if is_stop_loss or is_dead_cross:
            reason = "Stop" if is_stop_loss else "MACD"
            
            # 計算成本 (點差)
            spread_cost = position_lots * contract_size * current_spread
            
            # 結算損益
            # 獲利 = (價差 * 手數 * 合約大小) - 點差成本
            realized_pnl = ((current_price - entry_price) * position_lots * contract_size) - spread_cost
            
            balance += realized_pnl
            if realized_pnl > 0: win_count += 1
            
            # 顯示
            real_lev = (position_lots * contract_size * current_price) / balance if balance > 0 else 0
            print(f"{str(current_time):<20} SELL({reason}) {current_price:<8.2f} {position_lots:<8.2f} {real_lev:<6.1f} {current_spread:<6.2f} {realized_pnl:>+10.2f} {balance:.2f}")
            
            position_lots = 0
            margin_used = 0
            trade_count += 1
            continue

    # --- 進場訊號 ---
    is_gold_cross = (yesterday['MACD_Line'] < yesterday['MACD_Signal']) and \
                    (today['MACD_Line'] > today['MACD_Signal'])
    
    if is_gold_cross and (current_price > today['EMA_200']) and (position_lots == 0):
        
        # 資金管理：黃金微型帳戶策略
        # 嘗試使用 5倍 實際槓桿 (黃金波動性較小，5倍約等於 20% 波動才會爆倉)
        # 但必須守住 "0.1手" 的底線
        
        target_value = balance * 5.0 # 目標倉位價值
        
        # 計算手數 = 總價值 / (現價 * 合約大小)
        calculated_lots = target_value / (current_price * contract_size)
        
        # 取小數點後2位，且不得低於 0.1
        lots_to_buy = max(round(calculated_lots, 2), min_lot_size)
        
        # 計算保證金
        position_value = lots_to_buy * contract_size * current_price
        required_margin = position_value / account_leverage
        
        if balance > required_margin:
            position_lots = lots_to_buy
            entry_price = current_price
            highest_price = current_price
            margin_used = required_margin
            
            # 實際槓桿
            effective_lev = position_value / balance
            
            print(f"{str(current_time):<20} BUY        {current_price:<8.2f} {position_lots:<8.2f} {effective_lev:<6.1f} {'-':<6} {'-':^10} {balance:.2f}")

# 4. 結算
if position_lots > 0:
    spread_cost = position_lots * contract_size * ((df.iloc[-1]['spread'] * 0.01) if has_real_spread else spread)
    pnl = ((df.iloc[-1]['close'] - entry_price) * position_lots * contract_size) - spread_cost
    balance += pnl

roi = (balance - initial_capital) / initial_capital * 100
win_rate = (win_count / trade_count * 100) if trade_count > 0 else 0

print("="*95)
if bust:
    print("💀 帳戶已爆倉！")
else:
    print(f"🏆 回測結束")
    print(f"最終資產 : ${balance:.2f}")
    print(f"總報酬率 : {roi:.2f}%")
    print(f"交易次數 : {trade_count} 筆")
    print(f"勝率     : {win_rate:.2f}%")
print("="*95)