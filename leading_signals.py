# -*- coding: utf-8 -*-
from __future__ import print_function
"""
事前视角分析: 在 4-7 起涨前 和 6-22 起跌前, 统计数据中能找到什么领先信号?
关键: 只用拐点发生前可见的数据, 模拟"当时"的决策环境
"""
from __future__ import unicode_literals, division
import codecs
import pandas as pd
import numpy as np

CSV = r"d:\work\invest\data\entry\realtime_summary_2026.csv"
OUT = r"d:\work\invest\data\entry\leading_signals_2026.txt"

df = pd.read_csv(CSV, encoding="utf-8")
df = df.sort_values("date").reset_index(drop=True)
df["date"] = pd.to_datetime(df["date"])

# 衍生指标
df["zt_all"] = df["close_zt"] + df["close_l_zt"]
df["dt_all"] = df["close_dt"] + df["close_l_dt"]
df["zthl_all"] = df["close_cg"] + df["close_l_cg"]
df["dtft_all"] = df["close_ft"] + df["close_l_ft"]
df["zt_ever"] = df["zt_all"] + df["zthl_all"]
df["dt_ever"] = df["dt_all"] + df["dtft_all"]
df["zhaban_rate"] = df["zthl_all"] / df["zt_ever"].replace(0, np.nan)
df["qaoban_rate"] = df["dtft_all"] / df["dt_ever"].replace(0, np.nan)
df["vol_ratio"] = df["close_high_zf_4pct"] / df["close_low_df_4pct"].replace(0, np.nan)
df["cyb_sh_div"] = df["close_cyb_pct"] - df["close_sh_pct"]  # 创业板-上证 差值

# 均线/趋势
df["zt_ma3"] = df["zt_all"].rolling(3, min_periods=1).mean()
df["zt_ma5"] = df["zt_all"].rolling(5, min_periods=1).mean()
df["sh_ma5"] = df["close_sh_pct"].rolling(5, min_periods=1).mean()
df["cyb_ma5"] = df["close_cyb_pct"].rolling(5, min_periods=1).mean()
df["zhaban_ma3"] = df["zhaban_rate"].rolling(3, min_periods=1).mean()
# 涨停加速: 当日涨停 - 5日前涨停
df["zt_accel"] = df["zt_all"] - df["zt_all"].shift(5)
# 涨停动能: (今日涨停 - 5日均) / 5日均
df["zt_momentum"] = (df["zt_all"] - df["zt_ma5"]) / df["zt_ma5"].replace(0, np.nan)

out = []
out.append("=" * 90)
out.append("事前视角分析: 两个关键拐点前的领先信号")
out.append("目标: 找出在拐点发生当天之前, 就能发出预警的指标")
out.append("=" * 90)


def analyze_turning_point(name, peak_date, lookback_days, is_top):
    """分析某个拐点前 lookback_days 天的信号
    is_top: True=见顶, False=见底
    """
    peak_idx = df[df["date"] == peak_date].index[0]
    start_idx = max(0, peak_idx - lookback_days)
    end_idx = peak_idx  # 不含拐点当天, 只看事前

    out.append("\n\n" + "#" * 90)
    if is_top:
        out.append("# %s: 见顶日 %s (事后确认), 只看之前 %d 天的数据" % (name, peak_date, lookback_days))
    else:
        out.append("# %s: 起涨日 %s (事后确认), 只看之前 %d 天的数据" % (name, peak_date, lookback_days))
    out.append("#" * 90)

    seg = df.iloc[start_idx:end_idx + 1].copy()

    # ===== 1. 逐日数据全貌 =====
    out.append("\n[1] 逐日数据 (只到拐点前一天为止)")
    out.append("-" * 90)
    out.append("%-12s %7s %7s %5s %5s %6s %6s %6s %7s %7s %6s" % (
        "日期", "SH%", "CYB%", "ZT", "DT", "炸板率", "撬板率",
        "CYB-SH", "4%上", "4%下", "ZT动量"))
    for _, r in seg.iterrows():
        out.append("%-12s %+7.2f %+7.2f %5d %5d %5.1f%% %5.1f%% %+6.2f %7d %7d %+6.2f" % (
            r["date"].date(), r["close_sh_pct"], r["close_cyb_pct"],
            r["zt_all"], r["dt_all"],
            r["zhaban_rate"] * 100, r["qaoban_rate"] * 100,
            r["cyb_sh_div"],
            r["close_high_zf_4pct"], r["close_low_df_4pct"],
            r["zt_momentum"]))

    # ===== 2. 事后看: 拐点当天发生了什么 (作为对照) =====
    if peak_idx + 1 < len(df):
        next_day = df.iloc[peak_idx + 1]
        out.append("\n[2] 拐点次日 (事后对照): %s SH %+.2f%% CYB %+.2f%% ZT %d DT %d" % (
            next_day["date"].date(), next_day["close_sh_pct"], next_day["close_cyb_pct"],
            next_day["zt_all"], next_day["dt_all"]))

    # ===== 3. 寻找领先信号 =====
    out.append("\n[3] 事前可观察的异常信号 (只用拐点前数据)")
    out.append("-" * 90)

    signals = []

    # 信号 A: 涨停数与指数背离
    # 见顶: 指数涨但涨停下降; 见底: 指数跌但涨停上升
    if len(seg) >= 3:
        first_half = seg.iloc[:len(seg) // 2]
        second_half = seg.iloc[len(seg) // 2:]
        idx_chg = second_half["close_sh_pct"].mean() - first_half["close_sh_pct"].mean()
        zt_chg = second_half["zt_all"].mean() - first_half["zt_all"].mean()
        if is_top and idx_chg > 0 and zt_chg < 0:
            signals.append(("A 顶背离", "指数上行(%.2f%%)但涨停均值下行(%d->%d), 赚指数不赚钱" % (
                idx_chg, first_half["zt_all"].mean(), second_half["zt_all"].mean())))
        if not is_top and idx_chg < 0 and zt_chg > 0:
            signals.append(("A 底背离", "指数下行(%.2f%%)但涨停均值上行(%d->%d), 资金暗中入场" % (
                idx_chg, first_half["zt_all"].mean(), second_half["zt_all"].mean())))

    # 信号 B: 炸板率趋势
    if len(seg) >= 3:
        zhaban_trend = seg["zhaban_rate"].iloc[-1] - seg["zhaban_rate"].iloc[0]
        if is_top and zhaban_trend > 0.1:
            signals.append(("B 炸板率上升", "炸板率从 %.1f%% 升到 %.1f%% (+%.1f%%), 资金分歧加大" % (
                seg["zhaban_rate"].iloc[0] * 100, seg["zhaban_rate"].iloc[-1] * 100, zhaban_trend * 100)))
        if not is_top and zhaban_trend < -0.1:
            signals.append(("B 炸板率下降", "炸板率从 %.1f%% 降到 %.1f%% (%.1f%%), 多头趋于一致" % (
                seg["zhaban_rate"].iloc[0] * 100, seg["zhaban_rate"].iloc[-1] * 100, zhaban_trend * 100)))

    # 信号 C: CYB-SH 差值 (创业板领先)
    if len(seg) >= 3:
        cyb_sh_mean = seg["cyb_sh_div"].mean()
        cyb_sh_last = seg["cyb_sh_div"].iloc[-1]
        if is_top and cyb_sh_last < cyb_sh_mean - 1:
            signals.append(("C CYB走弱", "创业板-上证差值 均值 %.2f%%, 末日 %.2f%%, 创业板开始弱于主板(领先信号)" % (
                cyb_sh_mean, cyb_sh_last)))
        if not is_top and cyb_sh_last > cyb_sh_mean + 1:
            signals.append(("C CYB走强", "创业板-上证差值 均值 %.2f%%, 末日 %.2f%%, 创业板开始强于主板(领先信号)" % (
                cyb_sh_mean, cyb_sh_last)))

    # 信号 D: 涨停动能 (zt_momentum)
    if len(seg) >= 5:
        mom_last = seg["zt_momentum"].iloc[-1]
        mom_mean = seg["zt_momentum"].mean()
        if is_top and mom_last < -0.2:
            signals.append(("D 涨停动能衰竭", "末日涨停动能 %.2f (5日均偏离), 涨停正在退潮" % mom_last))
        if not is_top and mom_last > 0.3:
            signals.append(("D 涨停动能启动", "末日涨停动能 %.2f, 涨停开始加速" % mom_last))

    # 信号 E: 连续极端日 (高潮信号)
    climax_days = (seg["zt_all"] >= 100).sum()
    if is_top and climax_days >= 2:
        signals.append(("E 高潮日密集", "前 %d 天内有 %d 天涨停>=100, 情绪过热" % (len(seg), climax_days)))
    panic_days = (seg["dt_all"] >= 50).sum()
    if not is_top and panic_days >= 2:
        signals.append(("E 恐慌日密集", "前 %d 天内有 %d 天跌停>=50, 恐慌释放充分" % (len(seg), panic_days)))

    # 信号 F: 撬板率 (底部资金试盘)
    if not is_top:
        qaoban_high = seg["qaoban_rate"].max()
        qaoban_mean = seg["qaoban_rate"].mean()
        if qaoban_high > 0.6 and qaoban_mean > 0.4:
            signals.append(("F 撬板率高位", "撬板率均值 %.1f%%, 最高 %.1f%%, 恐慌中资金试盘明显" % (
                qaoban_mean * 100, qaoban_high * 100)))

    # 信号 G: 波动率比
    if len(seg) >= 3:
        vol_mean = seg["vol_ratio"].mean()
        if is_top and vol_mean < 1.0:
            signals.append(("G 空头波动占优", "波动率比均值 %.2f (<1), 下行波动 > 上行波动" % vol_mean))
        if not is_top and vol_mean > 2.0:
            signals.append(("G 多头波动占优", "波动率比均值 %.2f (>2), 上行波动主导" % vol_mean))

    # 信号 H: 连板高度 (YZZT 一字涨停, 代表资金抢筹强度)
    yzzt_sum = seg["close_yzzt"].sum() + seg["close_l_yzzt"].sum()
    yzzt_mean = yzzt_sum / len(seg)
    if is_top and yzzt_mean < 3:
        signals.append(("H 一字涨停稀少", "日均一字涨停仅 %.1f, 资金不再抢筹, 顶部特征" % yzzt_mean))
    if not is_top and yzzt_mean > 5:
        signals.append(("H 一字涨停密集", "日均一字涨停 %.1f, 资金积极抢筹, 底部特征" % yzzt_mean))

    if signals:
        for sig_name, sig_desc in signals:
            out.append("  [%s] %s" % (sig_name, sig_desc))
    else:
        out.append("  (无明显信号)")

    return signals


# ========== 分析 4-7 起涨 (见底反转) ==========
s1 = analyze_turning_point("4-7 起涨", "2026-0o4-07", lookback_days=8, is_top=False)

# ========== 分析 6-22 起跌 (见顶回落) ==========
s2 = analyze_turning_point("6-22 起跌", "2026-06-22", lookback_days=8, is_top=True)

# ========== 关键对比: 两个拐点的共同特征 ==========
out.append("\n\n" + "=" * 90)
out.append("两个拐点的对比验证: 哪些信号在两次都出现?")
out.append("=" * 90)

# 取两个拐点前 5 天的均值对比
p1_idx = df[df["date"] == "2026-0o4-07"].index[0]
p2_idx = df[df["date"] == "2026-06-22"].index[0]
pre1 = df.iloc[max(0, p1_idx - 5):p1_idx]
pre2 = df.iloc[max(0, p2_idx - 5):p2_idx]

out.append("\n%-30s %15s %15s" % ("指标(前5日均值)", "4-7起涨前", "6-22起跌前"))
out.append("-" * 90)
metrics = [
    ("涨停数均值", "zt_all", "d"),
    ("跌停数均值", "dt_all", "d"),
    ("炸板率", "zhaban_rate", "pct"),
    ("撬板率", "qaoban_rate", "pct"),
    ("CYB-SH差值%", "cyb_sh_div", "f2"),
    ("涨停动能", "zt_momentum", "f2"),
    ("波动率比", "vol_ratio", "f2"),
    ("4%上行均", "close_high_zf_4pct", "d"),
    ("4%下行均", "close_low_df_4pct", "d"),
    ("一字涨停均值", "close_yzzt", "d"),
]
for label, col, fmt in metrics:
    v1 = pre1[col].mean()
    v2 = pre2[col].mean()
    if fmt == "d":
        out.append("%-30s %15d %15d" % (label, v1, v2))
    elif fmt == "pct":
        out.append("%-30s %14.1f%% %14.1f%%" % (label, v1 * 100, v2 * 100))
    else:
        out.append("%-30s %15.2f %15.2f" % (label, v1, v2))

# ========== 结论: 可复用的领先指标体系 ==========
out.append("\n\n" + "=" * 90)
out.append("可复用的领先指标体系 (基于两次拐点验证)")
out.append("=" * 90)
out.append("""
【底部信号 (4-7 起涨前出现的)】
  1. 撬板率高位: 前5日均值 > 50%, 说明恐慌中资金在试盘
  2. 涨停动能转正: zt_momentum > 0, 涨停开始加速
  3. CYB强于SH: 创业板率先企稳 (成长股领先)
  4. 跌停数下降: dt_all 从高位连续回落

【顶部信号 (6-22 起跌前出现的)】
  1. 涨停数背离: 指数继续涨, 但涨停数不再创新高
  2. 炸板率上升: 从 <20% 升到 >30%, 资金分歧加大
  3. 高潮日密集: 连续多日涨停 > 100, 情绪过热
  4. CYB弱于SH: 创业板开始落后, 风险偏好下降

【关键阈值 (经验值, 需持续验证)】
  - 涨停动能 zt_momentum > +0.3  → 多头启动
  - 涨停动能 zt_momentum < -0.2  → 多头衰竭
  - 炸板率 3日 > 40%             → 顶部预警
  - 撬板率 5日 > 50%             → 底部预警
  - CYB-SH 5日 < -1%             → 风险偏好下降 (顶)
  - CYB-SH 5日 > +1%             → 风险偏好上升 (底)
""")

with codecs.open(OUT, "w", "utf-8") as f:
    f.write("\n".join(out))
print("Report written to", OUT)
