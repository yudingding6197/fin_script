#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""大盘 + 松芝股份(002454) 走势分析（数据源：东方财富K线接口）"""
from __future__ import print_function
import json
import urllib.request
import datetime

# ==================== 配置 ====================
# 标的列表：(名称, 6位代码, 市场ID)
# 上交所(个股+指数): market=1；深交所(个股+指数): market=0
TARGETS = [
    ('上证指数', '000001', '1'),
    ('深证成指', '399001', '0'),
    ('创业板指', '399006', '0'),
    ('松芝股份', '002454', '0'),
]
# 分析周期：最近N个交易日
ANALYSIS_DAYS = 60  # 约3个月

# ==================== 数据获取 ====================
def fetch_kline(code, market, beg_date=None, end_date=None):
    """拉取某标的的日线数据（东方财富接口）"""
    # 默认取最近6个月
    if not end_date:
        end_date = datetime.date.today().strftime('%Y%m%d')
    if not beg_date:
        beg_date = (datetime.date.today() - datetime.timedelta(days=180)).strftime('%Y%m%d')
    
    secid = f"{market}.{code}"
    url = f"http://push2his.eastmoney.com/api/qt/stock/kline/get?" \
          f"secid={secid}&fields1=f1,f2,f3,f4,f5,f6&" \
          f"fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&" \
          f"klt=101&fqt=0&beg={beg_date}&end={end_date}"
    
    try:
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'http://quote.eastmoney.com/'
        })
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            if data.get('rc') != 0 or not data.get('data'):
                print(f"⚠️  {code} 返回异常: rc={data.get('rc')}")
                return None
            return data['data']
    except Exception as e:
        print(f"⚠️  {code} 拉取失败: {e}")
        return None

# ==================== 技术指标计算 ====================
def calc_ma(close_list, period):
    """计算简单均线，返回列表（前面填充None）"""
    ma = []
    for i in range(len(close_list)):
        if i < period - 1:
            ma.append(None)
        else:
            ma.append(sum(close_list[i-period+1:i+1]) / period)
    return ma

def calc_macd(close_list, fast=12, slow=26, signal=9):
    """计算MACD"""
    def ema(data, period):
        result = []
        k = 2 / (period + 1)
        for i in range(len(data)):
            if i == 0:
                result.append(data[i])
            else:
                result.append(data[i] * k + result[-1] * (1 - k))
        return result
    
    ema_fast = ema(close_list, fast)
    ema_slow = ema(close_list, slow)
    dif = [f - s for f, s in zip(ema_fast, ema_slow)]
    dea = ema(dif, signal)
    macd = [(d - e) * 2 for d, e in zip(dif, dea)]
    return dif, dea, macd

def calc_rsi(close_list, period=14):
    """计算RSI"""
    rsi = []
    for i in range(len(close_list)):
        if i < period:
            rsi.append(None)
        else:
            gains = []
            losses = []
            for j in range(i - period + 1, i + 1):
                diff = close_list[j] - close_list[j-1]
                gains.append(max(diff, 0))
                losses.append(max(-diff, 0))
            avg_gain = sum(gains) / period
            avg_loss = sum(losses) / period
            if avg_loss == 0:
                rsi.append(100)
            else:
                rs = avg_gain / avg_loss
                rsi.append(100 - 100 / (1 + rs))
    return rsi

# ==================== 分析 ====================
def analyze(name, code, market):
    """完整分析一个标的"""
    print(f"\n{'='*60}")
    print(f"📊 {name}({code}) 走势分析")
    print(f"{'='*60}")
    
    # 拉数据
    raw = fetch_kline(code, market)
    if not raw or not raw.get('klines'):
        print("❌ 无数据")
        return
    
    # 解析K线
    klines = []
    for line in raw['klines']:
        parts = line.split(',')
        # 字段: 日期,开盘,收盘,最高,最低,成交量(手),成交额,振幅,涨跌幅,涨跌额,换手率
        klines.append({
            'date': parts[0],
            'open': float(parts[1]),
            'close': float(parts[2]),
            'high': float(parts[3]),
            'low': float(parts[4]),
            'volume': float(parts[5]),
            'turnover': float(parts[6]),
            'amplitude': float(parts[7]),
            'change_pct': float(parts[8]),
            'change_amt': float(parts[9]),
            'turnover_rate': float(parts[10]),
        })
    
    # 取最近N个交易日
    data = klines[-min(ANALYSIS_DAYS, len(klines)):]
    print(f"📅 数据范围：{data[0]['date']} ~ {data[-1]['date']}（共{len(data)}个交易日）")
    
    # 拆分字段
    dates = [d['date'] for d in data]
    open_p = [d['open'] for d in data]
    high_p = [d['high'] for d in data]
    low_p = [d['low'] for d in data]
    close_p = [d['close'] for d in data]
    volume = [d['volume'] for d in data]
    turnover = [d['turnover'] for d in data]
    change_pct = [d['change_pct'] for d in data]
    
    # 最新数据
    last = data[-1]
    last_date = last['date']
    last_close = last['close']
    last_change = last['change_pct']
    
    print(f"\n📍 最新收盘（{last_date}）：{last_close:.2f}元（{last_change:+.2f}%）")
    
    # === 均线分析 ===
    ma5 = calc_ma(close_p, 5)
    ma10 = calc_ma(close_p, 10)
    ma20 = calc_ma(close_p, 20)
    ma60 = calc_ma(close_p, 60) if len(close_p) >= 60 else [None]*len(close_p)
    
    last_ma5 = ma5[-1]
    last_ma10 = ma10[-1]
    last_ma20 = ma20[-1]
    last_ma60 = ma60[-1]
    
    print(f"\n📈 均线位置：")
    print(f"  MA5={last_ma5:.2f} | MA10={last_ma10:.2f} | MA20={last_ma20:.2f}", end="")
    if last_ma60:
        print(f" | MA60={last_ma60:.2f}")
    else:
        print(" | MA60=数据不足")
    
    # 均线多空排列
    ma_status = ""
    if last_ma5 > last_ma10 > last_ma20 and (not last_ma60 or last_ma20 > last_ma60):
        ma_status = "🟢 多头排列（MA5>MA10>MA20>MA60）"
    elif last_ma5 < last_ma10 < last_ma20 and (not last_ma60 or last_ma20 < last_ma60):
        ma_status = "🔴 空头排列（MA5<MA10<MA20<MA60）"
    else:
        ma_status = "🟡 均线纠缠（无明确方向）"
    print(f"  形态：{ma_status}")
    
    # 收盘价与均线关系
    pos = "站上" if last_close > last_ma5 else "跌破"
    pos10 = "站上" if last_close > last_ma10 else "跌破"
    pos20 = "站上" if last_close > last_ma20 else "跌破"
    print(f"  收盘位置：{pos}MA5 | {pos10}MA10 | {pos20}MA20")
    
    # === MACD ===
    dif, dea, macd = calc_macd(close_p)
    last_dif = dif[-1]
    last_dea = dea[-1]
    last_macd = macd[-1]
    prev_macd = macd[-2] if len(macd) > 1 else 0
    
    print(f"\n📉 MACD（12,26,9）：")
    print(f"  DIF={last_dif:.3f} | DEA={last_dea:.3f} | MACD柱={last_macd:.3f}")
    
    macd_status = ""
    if last_dif > last_dea and last_macd > prev_macd:
        macd_status = "🟢 多头放大（金叉且红柱加长）"
    elif last_dif > last_dea and last_macd < prev_macd:
        macd_status = "🟡 多头减弱（金叉但红柱缩短）"
    elif last_dif < last_dea and last_macd < prev_macd:
        macd_status = "🔴 空头放大（死叉且绿柱加长）"
    elif last_dif < last_dea and last_macd > prev_macd:
        macd_status = "🟡 空头减弱（死叉但绿柱缩短）"
    else:
        macd_status = "⚪ 震荡"
    print(f"  状态：{macd_status}")
    
    # === RSI ===
    rsi = calc_rsi(close_p, 14)
    last_rsi = rsi[-1]
    print(f"\n🎯 RSI(14)：{last_rsi:.1f}")
    if last_rsi > 70:
        print("  状态：🔴 超买区（>70，注意回调风险）")
    elif last_rsi < 30:
        print("  状态：🟢 超卖区（<30，可能有反弹机会）")
    else:
        print(f"  状态：⚪ 正常区间（30-70）")
    
    # === 成交量 ===
    vol_ma5 = sum(volume[-5:]) / 5
    vol_ma20 = sum(volume[-20:]) / 20
    last_vol = volume[-1]
    vol_ratio = last_vol / vol_ma20 if vol_ma20 > 0 else 1
    
    print(f"\n📊 成交量：")
    print(f"  最新={last_vol/10000:.1f}万手 | MA5={vol_ma5/10000:.1f}万手 | MA20={vol_ma20/10000:.1f}万手")
    print(f"  量比（vs MA20）：{vol_ratio:.2f}倍")
    if vol_ratio > 2:
        print("  状态：🔥 放量（>2倍均量）")
    elif vol_ratio < 0.5:
        print("  状态：🥶 缩量（<0.5倍均量）")
    else:
        print("  状态：⚪ 量能正常")
    
    # === 涨跌幅统计（近N日） ===
    print(f"\n📅 近{len(data)}个交易日统计：")
    
    # 上涨/下跌天数
    up_days = sum(1 for c in change_pct if c > 0)
    down_days = sum(1 for c in change_pct if c < 0)
    flat_days = sum(1 for c in change_pct if c == 0)
    
    # 累计涨幅
    total_change = (close_p[-1] / close_p[0] - 1) * 100
    
    # 最大回撤
    max_drawdown = 0
    peak = close_p[0]
    for c in close_p:
        if c > peak:
            peak = c
        dd = (peak - c) / peak * 100
        if dd > max_drawdown:
            max_drawdown = dd
    
    # 最大单日涨幅/跌幅
    max_up = max(change_pct)
    max_down = min(change_pct)
    
    print(f"  累计涨跌幅：{total_change:+.2f}%")
    print(f"  上涨天数：{up_days} | 下跌天数：{down_days} | 平盘：{flat_days}")
    print(f"  最大回撤：{max_drawdown:.2f}%")
    print(f"  最大单日涨幅：{max_up:+.2f}% | 最大单日跌幅：{max_down:+.2f}%")
    
    # === 近期关键价位 ===
    recent_high = max(high_p[-20:])
    recent_low = min(low_p[-20:])
    print(f"\n🎯 近20日关键价位：")
    print(f"  高点：{recent_high:.2f} | 低点：{recent_low:.2f}")
    print(f"  当前位置：{(last_close - recent_low) / (recent_high - recent_low) * 100:.1f}%（0=低点，100=高点）")
    
    # === 综合判断 ===
    print(f"\n💡 综合判断：")
    signals = []
    # 均线
    if "多头排列" in ma_status:
        signals.append("✅ 均线多头排列，趋势向上")
    elif "空头排列" in ma_status:
        signals.append("❌ 均线空头排列，趋势向下")
    else:
        signals.append("🟡 均线纠缠，无明确趋势")
    
    # MACD
    if "金叉" in macd_status:
        signals.append("✅ MACD金叉，动能转强")
    elif "死叉" in macd_status:
        signals.append("❌ MACD死叉，动能转弱")
    
    # RSI
    if last_rsi > 70:
        signals.append("⚠️ RSI超买，注意回调")
    elif last_rsi < 30:
        signals.append("✅ RSI超卖，有反弹需求")
    else:
        signals.append("⚪ RSI正常区间")
    
    # 量能
    if vol_ratio > 1.5 and "多头" in ma_status:
        signals.append("✅ 放量上涨，量价配合")
    elif vol_ratio > 1.5 and "空头" in ma_status:
        signals.append("⚠️ 放量下跌，抛压沉重")
    elif vol_ratio < 0.7:
        signals.append("🟡 缩量，观望情绪浓")
    else:
        signals.append("⚪ 量能正常")
    
    # 收盘位置
    if last_close > last_ma20:
        signals.append("✅ 收盘站上MA20，中期趋势偏多")
    else:
        signals.append("❌ 收盘跌破MA20，中期趋势偏空")
    
    for s in signals:
        print(f"  {s}")

# ==================== 主流程 ====================
if __name__ == "__main__":
    print("=" * 60)
    print("🚀 A股市场走势分析")
    print(f"⏰ 分析时间：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📊 数据源：东方财富（已验证可用）")
    print("=" * 60)
    
    for name, code, market in TARGETS:
        analyze(name, code, market)
    
    print("\n" + "=" * 60)
    print("⚠️ 免责声明：以上分析仅为技术指标统计，不构成投资建议")
    print("=" * 60)
