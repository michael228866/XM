"""僅重算保存的平倉帳本；不連 MT5、不載入策略、不模擬或執行交易。"""
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
from datetime import datetime
import csv
import hashlib
import json
import numpy as np

OUT = Path(__file__).resolve().parent
SEED = 20261205
REPEATS = 20000
D = Decimal


def total(rows):
    return sum((D(r['net_pnl']) for r in rows), D(0))


def week(row):
    dt = datetime.fromisoformat(row['exit_time_utc'])
    assert dt.utcoffset().total_seconds() == 0
    y, w, _ = dt.isocalendar()
    return f'{y}-W{w:02}'


def cluster_interval(sums, counts):
    """重抽有成交的 UTC ISO 曆週；同週 position 一起抽，不是勝率假設檢定。"""
    if len(sums) < 2:
        return None
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(sums), size=(REPEATS, len(sums)))
    means = np.asarray(sums)[idx].sum(axis=1) / np.asarray(counts)[idx].sum(axis=1)
    return [round(float(x), 4) for x in np.quantile(means, [.025, .975])]


def summarize(rows):
    rows = sorted(rows, key=lambda r: (r['exit_time_utc'], r['position_id']))
    pnls = sorted(D(r['net_pnl']) for r in rows)
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    by_week = defaultdict(list)
    for r in rows:
        by_week[week(r)].append(r)
    weekly = [{'week': k, 'n': len(v), 'net_usd': str(total(v))} for k, v in sorted(by_week.items())]
    avg_win = sum(wins) / len(wins) if wins else D(0)
    avg_loss = -sum(losses) / len(losses) if losses else D(0)
    mid = len(rows) // 2
    best = sorted(rows, key=lambda r: D(r['net_pnl']), reverse=True)[:3]
    return {
        'n': len(rows), 'net_usd': str(total(rows)),
        'wins': len(wins), 'losses': len(losses), 'flat': len(rows)-len(wins)-len(losses),
        'win_rate': len(wins)/len(rows),
        'profit_factor': float(sum(wins)/-sum(losses)) if losses else None,
        'mean_usd': float(total(rows)/len(rows)), 'median_usd': float(np.median([float(p) for p in pnls])),
        'average_win_usd': float(avg_win), 'average_loss_magnitude_usd': float(avg_loss),
        'historical_payoff_breakeven_win_rate_excluding_flat': float(avg_loss/(avg_win+avg_loss)) if avg_win+avg_loss else None,
        'without_largest_winner_usd': str(total(rows)-(wins[-1] if wins else D(0))),
        'without_three_largest_winners_usd': str(total(rows)-sum(wins[-3:])),
        'fixed_001_lot_reweight_usd': str(sum((D(r['net_pnl'])/D(r['entry_volume'])*D('.01') for r in rows), D(0)).quantize(D('.01'))),
        'min_lot': min(float(r['entry_volume']) for r in rows), 'max_lot': max(float(r['entry_volume']) for r in rows),
        'active_exit_days': len({r['exit_time_utc'][:10] for r in rows}), 'active_exit_weeks': len(weekly),
        'first_entry_utc': min(r['entry_time_utc'] for r in rows), 'last_exit_utc': rows[-1]['exit_time_utc'],
        'chronological_trade_halves': [{'n': len(x), 'net_usd': str(total(x))} for x in [rows[:mid], rows[mid:]]],
        'weekly': weekly,
        'exploratory_week_cluster_95pct_mean_usd': cluster_interval([float(x['net_usd']) for x in weekly], [x['n'] for x in weekly]),
        'top_three_positions': [{k: r[k] for k in ['position_id','opening_magic','opening_comments','entry_time_utc','exit_time_utc','entry_volume','net_pnl']} for r in best],
    }


def table(headers, rows):
    return '\n'.join(['|'+'|'.join(headers)+'|', '|'+'|'.join(['---']*len(headers))+'|']+['|'+'|'.join(map(str,r))+'|' for r in rows])


def main():
    # 小型算術及抽樣自檢，與策略、行情、交易無關。
    assert cluster_interval([2., 4.], [1, 2]) == [2., 2.]
    assert D('20')/D('.2')*D('.01') == D('1')
    source = OUT/'broker_closed_positions_20261203.csv'
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    audit = json.loads((OUT/'gemini_broker_pnl_20261203.json').read_text(encoding='utf-8'))
    expected = next(x for x in audit['published_detail_files'] if x['file'] == source.name)
    assert source_hash == expected['sha256']
    with source.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 639 and total(rows) == D('-3489.33')
    assert len({r['position_id'] for r in rows}) == len(rows)
    assert all(r['accounting_state']=='complete' and D(r['entry_volume'])>0 for r in rows)
    assert all(D(r['net_pnl']) == sum((D(r[k]) for k in ['profit','commission','swap','fee']), D(0)) for r in rows)
    groups = {m: summarize([r for r in rows if r['opening_magic']==m]) for m in sorted({r['opening_magic'] for r in rows}, key=int)}
    assert sum(g['n'] for g in groups.values()) == 639
    assert sum((D(g['net_usd']) for g in groups.values()), D(0)) == D('-3489.33')
    months = defaultdict(list)
    comments = defaultdict(list)
    for r in rows:
        months[r['exit_time_utc'][:7]].append(r)
        comments[(r['opening_magic'], r['opening_comments'])].append(r)
    result = {
        'analysis_date_taipei': '2026-12-05', 'snapshot_queried_at_utc': audit['queried_at_utc'],
        'source_file': source.name, 'source_sha256': source_hash,
        'scope': 'Saved closed-position ledger only; no strategy replay, new quote data, MT5 connection or training.',
        'bootstrap': {'seed': SEED, 'repeats': REPEATS, 'unit': 'active UTC ISO exit week', 'statistic': 'sum sampled weekly net USD / sum sampled weekly position count', 'interval': 'exploratory percentile 2.5% to 97.5%', 'assumptions': 'Active weeks are treated as exchangeable independent clusters; regime changes and cross-week dependence violate this. Not a probability of skill or luck; not an OOS certification.'},
        'all': summarize(rows), 'by_opening_magic': groups,
        'explicit_gemini_lineage': summarize([r for r in rows if r['opening_magic'] in {'20260510','20260514'}]),
        'by_exit_month': {k: {'n': len(v), 'net_usd': str(total(v))} for k,v in sorted(months.items())},
        'by_opening_comment': [{'magic': k[0], 'comment': k[1], 'n': len(v), 'net_usd': str(total(v))} for k,v in sorted(comments.items())],
        'checks': {'source_hash_verified': True, 'unique_complete_positions': 639, 'group_totals_reconcile': True, 'per_position_cost_reconciliation': True, 'arithmetic_and_cluster_self_checks': 'PASS'},
    }
    jp = OUT/'saved_trade_outcomes_20261205.json'
    jp.write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
    def ci(g):
        interval = g['exploratory_week_cluster_95pct_mean_usd']
        return '無法估計（僅1週）' if interval is None else f'{interval[0]:.2f} ～ {interval[1]:.2f}'
    lines = ['## 17. 為什麼有些交易紀錄是正的？保存成交的事後診斷（2026-12-05）',
    '**結論：部分歷史區間確實賺錢，但目前不足以證明有穩定、可重複的交易優勢；也無法證明它們「純粹靠運氣」。** V8 的正額高度集中在一筆大贏單；現行 Gemini 則有超過一半交易獲利、整體仍虧損的現象。這是已成交帳本的事後重算，不是以新行情重跑策略的歷史回測。',
    '### 17.1 範圍、來源與計算口徑',
    '使用第16節同一份 Demo 快照：查詢於 **2026-12-03 10:17:47 UTC（台灣18:17:47）**，最新成交為12月3日04:14:29 UTC。不是12月5日即時帳戶損益，也沒有新增查詢 MT5。完整639筆 position、淨損益 **−3,489.33 USD**，不把入金或 SetCustomBalance 當收益。每筆淨損益 = profit + commission + swap + fee；broker已包含在成交價中的 spread 不再重複扣除，也未新增假設成本。',
    '歸屬以開倉 magic 分組，包含其他 magic 代平的出場。magic、comment 不能單獨證明執行的是哪一份程式／模型；同組可能混有版本修改。所有時間分組使用 UTC 平倉時間，第一／後半依平倉順序切分，不是事先留出的測試集。',
    f'資料：[639筆原始平倉帳本](_rl_audit/{source.name})（CSV第2–640行）；SHA-256 `{source_hash}`。明細統計及每組前三大獲利 position：[計算JSON](_rl_audit/{jp.name})。可重算：[唯讀帳本分析程式](_rl_audit/analyze_saved_trade_outcomes.py)；需要既有 NumPy，不會連交易終端或載入策略。',
    '### 17.2 所有分組一起揭露，不只挑正收益',
    table(['開倉magic','筆數','淨額USD','勝率','PF','成交日／週','每筆均值USD的探索性95%區間'], [[m,g['n'],g['net_usd'],f"{g['win_rate']:.1%}", '-' if g['profit_factor'] is None else f"{g['profit_factor']:.3f}",f"{g['active_exit_days']}／{g['active_exit_weeks']}",ci(g)] for m,g in groups.items()]),
    '週數是有平倉的不同 UTC ISO 曆週，不是獨立實驗次數。多組僅1–4週，同日／同週交易受相同行情影響，不能把110筆當成110次獨立驗證。表中的區間是探索工具，細節與限制見17.6。',
    '### 17.3 V8 為何帳面賺錢，仍不能直接判定有效',
    '開倉 magic `20260410` 的110筆淨賺 **139.49 USD**，只有11個平倉日。最大一筆賺 **265.30 USD**，大於整組淨利；若單純移除這筆，其他109筆合計 **−125.81 USD**。移除前三大獲利後為 **−215.16 USD**。這是獲利集中度敏感度分析，不是可以事後刪交易的新策略績效；少數大贏本身也不能否定趨勢型策略。',
    table(['position ID','comment','開倉UTC','平倉UTC','lot','淨額USD'], [[r['position_id'],r['opening_comments'],r['entry_time_utc'],r['exit_time_utc'],r['entry_volume'],r['net_pnl']] for r in groups['20260410']['top_three_positions']]),
    f"該組逐筆損益中位數 **−1.92 USD**，倉位從0.01到0.10 lot。將每筆已發生損益按 `淨額÷原lot×0.01` 描述性重加權，總和為 **−99.28 USD**。依平倉時間前55筆為 **{groups['20260410']['chronological_trade_halves'][0]['net_usd']} USD**，後55筆為 **{groups['20260410']['chronological_trade_halves'][1]['net_usd']} USD**；不能由一個總額判定每個時段都有效。",
    '固定lot重加權只回答「若以相同價格及線性縮放，損益構成如何變化」。沒有重建當時保證金、可成交價格、初始停損、資金風控及持倉互動，**不是固定倉位策略的可執行回測，也不是等風險R績效**。可以確認倉位與大贏單影響了這段帳面結果，不能從這裡確認因果或證明完全沒選時能力。',
    '同一 magic 各開倉標籤如下；它們可能反映不同版本或參數，但comment不是完整版本識別：',
    table(['開倉標籤','筆數','淨額USD'], [[x['comment'] or '（空白）',x['n'],x['net_usd']] for x in result['by_opening_comment'] if x['magic']=='20260410']),
    '### 17.4 Gemini 為何常看到贏單，總帳仍虧',
    f"現行 `20260514 / BarrierLive` 共215筆，123勝、92負，勝率 **57.21%**，但淨虧 **172.91 USD**、PF **0.914**。平均贏單 **{groups['20260514']['average_win_usd']:.2f} USD**，平均輸單 **{groups['20260514']['average_loss_magnitude_usd']:.2f} USD**；以這份歷史平均盈虧比換算，不含平手的損益兩平勝率約 **{groups['20260514']['historical_payoff_breakeven_win_rate_excluding_flat']:.2%}**。這個門檻由同一資料估出，不是未來固定常數。",
    '逐筆中位數為 **+8.24 USD**，表示常見交易可賺錢，但尾端虧損及倉位足以吃掉多次小賺。固定0.01 lot的描述性重加權是 **+12.14 USD**，與實際−172.91方向相反；只能說金額加權對結果有實質影響，不能宣稱改成0.01 lot就會賺。明確Gemini舊版加現版244筆仍合計 **−444.53 USD**。',
    '### 17.5 正月份與時間切分：有賺錢時段，不代表完整期間賺錢',
    table(['平倉月UTC','全帳筆數','全帳淨額USD'], [[m,g['n'],g['net_usd']] for m,g in result['by_exit_month'].items()]),
    '以上每月混合當月實際交易的各種策略與倉位，並非固定策略逐月比較。正月份是已確認的歷史獲利；是否來自行情有利、策略能力、倉位或隨機波動，單憑本帳本不能拆解。不能挑出賺錢月份、最佳版本後，再把相同樣本稱為樣本外驗證。',
    table(['開倉magic','前半筆數／淨額USD','後半筆數／淨額USD'], [[m,f"{g['chronological_trade_halves'][0]['n']}／{g['chronological_trade_halves'][0]['net_usd']}",f"{g['chronological_trade_halves'][1]['n']}／{g['chronological_trade_halves'][1]['net_usd']}"] for m,g in groups.items()]),
    '這是按筆數切半，兩半日曆長度可能不同；小組樣本過少時只留作完整披露，不比較優劣。整份資料全都已被看過，因此不能把後半段稱為真正未見資料。',
    '### 17.6 這是不是運氣？統計能說與不能說的事',
    f'本次使用**有成交的 UTC ISO 平倉週為群集**，同一週的交易整批保留，抽回相同數目的週群集；每次計算「抽到的總淨額÷總筆數」，重複{REPEATS:,}次，seed={SEED}，取2.5%及97.5%分位。只有一週不估區間。這比把同週每一筆都視為獨立更能保留週內共同波動，但仍假設各週可交換、彼此獨立，**無法保留跨週行情依賴或消除版本變更、少數極端值的影響**。只抽有交易的週，不代表無交易週或資金報酬。',
    f"V8 的探索性每筆均值區間為 **{ci(groups['20260410'])} USD**，現行Gemini為 **{ci(groups['20260514'])} USD**。區間與0的關係僅描述此抽樣模型下的不確定性；特別是少數週，不能拿漂亮端點做可靠顯著性認證。",
    '95%信賴區間不是「有95%機率策略有效」，也不是「剩下5%是運氣」。這裡沒有指定能代表「無能力」的完整行情／交易生成模型，沒有可據以計算的「純運氣機率」。不能用50%硬幣勝率檢定，因為贏輸金額不同；也不能打亂相同交易順序後用不變的總損益當獲利檢定。',
    '方法參考：[SciPy bootstrap 官方說明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html) 說明重抽樣與percentile區間；本次以NumPy自行實作週群集，並非呼叫SciPy。[arch 時間序列 bootstrap 官方說明](https://arch.readthedocs.io/en/latest/bootstrap/timeseries-bootstraps.html) 提供保留時間依賴的block方法，與本次週群集不是同一個實作；此處據以指出跨週依賴仍需處理。[NIST 信賴區間說明](https://www.itl.nist.gov/div898/handbook/prc/section1/prc14.htm) 解釋重複抽樣涵蓋率及小樣本限制。',
    '### 17.7 下一步應如何分辨可重複優勢',
    '1. 先固定策略程式／模型／參數hash與倉位規則，將各版本帳本分開，事前決定評估窗口，完整保留不交易時段及全部成本；不要在結果出來後只選最佳版本。\n2. 補齊每筆原始訊號、初始停損、風險額度及當時可知行情，才能比較等R、等曝險，而不是直接用不同lot的美元損益比較模型。\n3. 用相同窗口、方向限制、持倉時間、曝險與成本的基準，區分金價／市場狀態有利和真正選時能力；現有帳本欠缺反事實行情及完整訊號，無法完成這個比較。\n4. 之後由使用者按專案手動流程啟動正式歷史驗證，並以前瞻未見資料確認；記錄所有失敗候選，評估多次選模與時間相依。此次沒有啟動這類工作，也不修改策略。',
    '**目前判定**：V8曾賺錢是事實，證據高度依賴大贏單與倉位、有效日曆樣本短；現行Gemini常有贏單也是事實，但全期帳面為負。兩者都不能支持「已確認穩定會贏」。證據不足與純運氣不是同一個結論。',
    ]
    (OUT/'saved_trade_outcomes_section_20261205.md').write_bytes(('\n\n'.join(lines)+'\n').encode('utf-8'))
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    print(json.dumps({'checks':result['checks'], 'v8': groups['20260410'], 'gemini':groups['20260514']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
