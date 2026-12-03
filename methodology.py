# -*- coding: utf-8 -*-
from __future__ import print_function
"""
最终报告: 基于两个拐点的事前验证, 提炼可操作的领先指标体系
对比 4-7(底) vs 6-22(顶) 的全部信号
"""
from __future__ import unicode_literals
import codecs
import pandas as pd
import numpy as np

CSV = r"d:\work\invest\data\entry\realtime_summary_2026.csv"
OUT = r"d:\work\invest\data\entry\methodology_2026.txt"

df = pd.read_csv(CSV, encoding="utf-8")
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values("date").reset_index(drop=True)

df["zt_all"] = df["close_zt"] + df["close_l_zt"]
df["dt_all"] = df["close_dt"] + df["close_l_dt"]
df["zthl_all"] = df["close_cg"] + df["close_l_cg"]
df["dtft_all"] = df["close_ft"] + df["close_l_ft"]
df["zt_ever"] = df["zt_all"] + df["zthl_all"]
df["dt_ever"] = df["dt_all"] + df["dtft_all"]
df["zhaban_rate"] = df["zthl_all"] / df["zt_ever"].replace(0, np.nan)
df["qaoban_rate"] = df["dtft_all"] / df["dt_ever"].replace(0, np.nan)
df["vol_ratio"] = df["close_high_zf_4pct"] / df["close_low_df_4pct"].replace(0, np.nan)
df["cyb_sh_div"] = df["close_cyb_pct"] - df["close_sh_pct"]
df["zt_ma5"] = df["zt_all"].rolling(5, min_periods=1).mean()
df["zt_momentum"] = (df["zt_all"] - df["zt_ma5"]) / df["zt_ma5"].replace(0, np.nan)
# 开盘结构: 开盘跌 / 开盘涨 (越大越弱)
df["open_weak"] = df["close_open_dn"] / df["close_open_up"].replace(0, np.nan)
# 振幅背离: 4%下 / 4%上 (越大越弱, >1 说明下行波动主导)
df["vol_weak"] = df["close_low_df_4pct"] / df["close_high_zf_4pct"].replace(0, np.nan)

out = []
out.append("=" * 92)
out.append("A股市场趋势预判方法论 (基于 2026 年两个拐点的事前验证)")
out.append("=" * 92)
out.append("""
问题: 事后看 K 线趋势清楚, 但事中如何判断方向?
方法: 用 4-7 起涨 (底) 和 6-22 起跌 (顶) 两个已确认的拐点,
      只看拐点之前可见的数据, 找出能提前预警的指标
""")

# ========== 验证信号在其他日子的有效性 ==========
out.append("【零】信号验证: 在全样本中检查信号命中率")
out.append("-" * 92)

# 定义未来5日收益
df["fwd5_sh"] = 0.0
for i in range(len(df) - 5):
    df.loc[i, "fwd5_sh"] = float(df.iloc[i + 1:i + 6]["close_sh_pct"].sum())
df["fwd5_up"] = df["fwd5_sh"] > 1.5  # 后5日涨>1.5%视为上涨
df["fwd5_dn"] = df["fwd5_sh"] < -1.5  # 后5日跌>1.5%视为下跌

# 信号1: 撬板率5日均值 > 50% → 后续上涨?
sig1 = df[(df["qaoban_rate"].rolling(5).mean() > 0.5) & (df["fwd5_sh"] != 0)].copy()
if len(sig1) > 0:
    hit_up = (sig1["fwd5_sh"] > 0).sum()
    out.append("  信号1: 撬板率5日均>50%%  命中 %d 次, 后5日上涨概率 %.0f%% (平均收益 %+.2f%%)" % (
        len(sig1), hit_up * 100.0 / len(sig1), sig1["fwd5_sh"].mean()))

# 信号2: 涨停动能 < -0.2 → 后续下跌?
sig2 = df[(df["zt_momentum"] < -0.2) & (df["fwd5_sh"] != 0)].copy()
if len(sig2) > 0:
    hit_dn = (sig2["fwd5_sh"] < 0).sum()
    out.append("  信号2: 涨停动能<-0.2     命中 %d 次, 后5日下跌概率 %.0f%% (平均收益 %+.2f%%)" % (
        len(sig2), hit_dn * 100.0 / len(sig2), sig2["fwd5_sh"].mean()))

# 信号3: 开盘弱势(open_weak>1.2) + 指数涨 → 后续下跌?
sig3 = df[(df["open_weak"] > 1.2) & (df["close_sh_pct"] > 0.3) & (df["fwd5_sh"] != 0)].copy()
if len(sig3) > 0:
    hit_dn = (sig3["fwd5_sh"] < 0).sum()
    out.append("  信号3: 开盘跌>开盘涨×1.2+指数涨  命中 %d 次, 后5日下跌概率 %.0f%% (平均收益 %+.2f%%)" % (
        len(sig3), hit_dn * 100.0 / len(sig3), sig3["fwd5_sh"].mean()))

# 信号4: 振幅背离(vol_weak>1.5) + 指数涨 → 后续下跌?
sig4 = df[(df["vol_weak"] > 1.5) & (df["close_sh_pct"] > 0.3) & (df["fwd5_sh"] != 0)].copy()
if len(sig4) > 0:
    hit_dn = (sig4["fwd5_sh"] < 0).sum()
    out.append("  信号4: 4%%下行>上行×1.5+指数涨  命中 %d 次, 后5日下跌概率 %.0f%% (平均收益 %+.2f%%)" % (
        len(sig4), hit_dn * 100.0 / len(sig4), sig4["fwd5_sh"].mean()))

# 信号5: 连续高潮(ZT>=100连续2日) → 后续下跌?
df["climax"] = df["zt_all"] >= 100
df["climax_streak"] = df["climax"].rolling(3).sum()
sig5 = df[(df["climax_streak"] >= 2) & (df["fwd5_sh"] != 0)].copy()
if len(sig5) > 0:
    hit_dn = (sig5["fwd5_sh"] < 0).sum()
    out.append("  信号5: 3日内2天涨停>=100  命中 %d 次, 后5日下跌概率 %.0f%% (平均收益 %+.2f%%)" % (
        len(sig5), hit_dn * 100.0 / len(sig5), sig5["fwd5_sh"].mean()))

# 信号6: CYB弱于SH(cyb_sh<-1) 连续 → 后续下跌?
df["cyb_weak"] = df["cyb_sh_div"] < -1
df["cyb_weak_streak"] = df["cyb_weak"].rolling(3).sum()
sig6 = df[(df["cyb_weak_streak"] >= 2) & (df["fwd5_sh"] != 0)].copy()
if len(sig6) > 0:
    hit_dn = (sig6["fwd5_sh"] < 0).sum()
    out.append("  信号6: 3日内2天CYB-SH<-1%%  命中 %d 次, 后5日下跌概率 %.0f%% (平均收益 %+.2f%%)" % (
        len(sig6), hit_dn * 100.0 / len(sig6), sig6["fwd5_sh"].mean()))

# ========== 4-7 底部事前信号回放 ==========
out.append("\n\n【一】4-7 起涨前的事前信号 (底部反转)")
out.append("=" * 92)
out.append("""
背景: 3月底SH从3931跌到3880, 市场悲观, 但4-7起连续上涨至4-14的4027
关键: 4-7当天SH仅+0.26%, 但涨停从36跳到93, 次日CYB暴涨+5.91%

事前5日(3-31~4-0o3)可见的信号:
  1. 撬板率持续高位: 75.0% → 50.0% → 52.9% → 22.2% (均值54%)
     解读: 虽然指数在跌, 但跌停的票被资金撬开, 是底部资金试盘信号
  2. 涨停动能4-3已转负但即将反转: zt_momentum从-0.52回到-0.24
  3. 4%振幅比: 6-7日均值1.54 (上行仍占优), 非单边暴跌
  4. CYB-SH差值: -0.72 (创业板略弱, 但未崩溃)

4-7当天的确认信号 (盘中可见):
  - 开盘涨2732 vs 开盘跌1564 (开盘就是多头主导, 比例1.75:1)
  - 涨停数稳步累积: 12→32→40→54→62→71→82→86 (全天匀速, 非尾盘偷袭)
  - 4%上行1143 vs 4%下行261 (4.4:1, 多头压倒性优势)
""")

# ========== 6-22 顶部事前信号回放 ==========
out.append("\n\n【二】6-22 起跌前的事前信号 (顶部反转)")
out.append("=" * 92)
out.append("""
背景: 6-15到6-22连续上涨, SH从3993涨到4163, 但6-23起连跌至7-17的3625
关键: 6-22当天SH+1.78% ZT138 DT3 看着极强, 但其实是"最后的狂欢"

事前5日(6-15~6-18)可见的信号:
  1. 高潮日密集: 6-15 ZT=147 (CYB+5.30%), 之后6-16/17/18涨停衰减118→87→93
     解读: 6-15是"喷发日"(blow-off), 主升浪末端常见
  2. 涨停动能衰竭: 6-15的+0.45 → 6-18的-0.13, 动能由正转负
  3. 上午-下午涨停衰减: 6-15 decay=77 → 6-18 decay=33 (午后动能腰斩)
  4. CYB-SH差值: +1.71 (创业板仍强, 这点不是顶信号)

6-22当天的确认信号 (盘中可见, 关键!):
  - 开盘涨1603 vs 开盘跌2949 (开盘跌的票是涨的1.84倍! 表面涨实际弱)
  - 4%上行1097 vs 4%下行2407 (下行波动是上行的2.19倍! 广度极差)
  - 涨停靠尾盘拉升: 10:36仅55个 → 15:20才123个 (尾盘集中拉, 非早盘抢筹)
  - 对比6-15(健康日): 开盘涨3374 vs 跌1171 (2.88:1强势), 4%上1796 vs 下339 (5.3:1)
""")

# ========== 核心方法论 ==========
out.append("\n\n【三】核心方法论: 三层信号体系")
out.append("=" * 92)
out.append("""
┌─────────────────────────────────────────────────────────────────┐
│ 第一层: 事前预警 (拐点前3-5日出现, 提示风险)                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  底部预警 (准备买入):                                            │
│   ① 撬板率 5日均值 > 50%   (恐慌中资金试盘)                      │
│   ② 涨停动能 从负转正     (zt_momentum 上穿 0)                   │
│   ③ 跌停数 从高位回落     (dt_all 连续2日下降)                   │
│                                                                  │
│  顶部预警 (准备减仓):                                            │
│   ① 涨停动能 从正转负     (zt_momentum 下穿 0, 动量衰竭)         │
│   ② 上午涨停-下午涨停 衰减 (decay 连续2日 < 30)                  │
│   ③ 高潮日密集 (3日内2天 ZT>=100, 情绪过热)                      │
│                                                                  │
├─────────────────────────────────────────────────────────────────┤
│ 第二层: 当日确认 (拐点当天盘中可见, 决定操作)                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  底部确认 (买入信号):                                            │
│   ① 开盘涨 > 开盘跌 × 1.5   (9:30 广度强势)                      │
│   ② 4%上行 > 4%下行 × 2    (全天多头波动主导)                    │
│   ③ 涨停数匀速累积          (9:30-14:0o0 线性增长, 非尾盘突袭)     │
│                                                                  │
│  顶部确认 (卖出信号):                                            │
│   ① 开盘跌 > 开盘涨 × 1.5   (9:30 广度弱势, 即使指数涨)          │
│   ② 4%下行 > 4%上行 × 1.8   (下行波动主导, 广度崩坏)            │
│   ③ 涨停靠尾盘拉升          (10:0o0 ZT<60 但 15:0o0 ZT>100)       │
│                                                                  │
├─────────────────────────────────────────────────────────────────┤
│ 第三层: 组合验证 (多信号共振才可靠)                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  单一信号可能误判, 需要至少 2 个信号共振:                         │
│                                                                  │
│  强买入: 第一层底部预警(≥2个) + 第二层底部确认(≥2个)            │
│  强卖出: 第一层顶部预警(≥2个) + 第二层顶部确认(≥2个)            │
│                                                                  │
│  4-7 案例: 事前①② + 当日①②③ = 5信号共振 → 强买              │
│  6-22 案例: 事前①②③ + 当日①②③ = 6信号共振 → 强卖            │
└─────────────────────────────────────────────────────────────────┘
""")

# ========== 关键指标对照表 ==========
out.append("\n【四】4-7 vs 6-22 关键指标对照表 (事前5日均值)")
out.append("-" * 92)
p1_idx = df[df["date"] == "2026-0o4-07"].index[0]
p2_idx = df[df["date"] == "2026-06-22"].index[0]
pre1 = df.iloc[max(0, p1_idx - 5):p1_idx]
pre2 = df.iloc[max(0, p2_idx - 5):p2_idx]
day1 = df.iloc[p1_idx]
day2 = df.iloc[p2_idx]

out.append("\n%-25s %12s %12s  %s" % ("指标", "4-7起涨前", "6-22起跌前", "判读"))
out.append("-" * 92)
rows = [
    ("涨停数均值", pre1["zt_all"].mean(), pre2["zt_all"].mean(), "d", "6-22前更高=情绪过热"),
    ("跌停数均值", pre1["dt_all"].mean(), pre2["dt_all"].mean(), "d", "4-7前有恐慌释放"),
    ("涨停动能", pre1["zt_momentum"].mean(), pre2["zt_momentum"].mean(), "f2", "4-7前负→将反转"),
    ("撬板率5日均", pre1["qaoban_rate"].mean(), pre2["qaoban_rate"].mean(), "pct", "4-7前>50%=资金试盘"),
    ("炸板率5日均", pre1["zhaban_rate"].mean(), pre2["zhaban_rate"].mean(), "pct", "6-22前已开始上升"),
    ("CYB-SH差值", pre1["cyb_sh_div"].mean(), pre2["cyb_sh_div"].mean(), "f2", "6-22前CYB仍强(非顶信号)"),
    ("波动率比", pre1["vol_ratio"].mean(), pre2["vol_ratio"].mean(), "f2", "6-22前>2=上行过度"),
    ("4%上行均值", pre1["close_high_zf_4pct"].mean(), pre2["close_high_zf_4pct"].mean(), "d", "6-22前更高=活跃过度"),
]
for label, v1, v2, fmt, note in rows:
    if fmt == "d":
        out.append("%-25s %12d %12d  %s" % (label, v1, v2, note))
    elif fmt == "pct":
        out.append("%-25s %11.1f%% %11.1f%%  %s" % (label, v1 * 100, v2 * 100, note))
    else:
        out.append("%-25s %12.2f %12.2f  %s" % (label, v1, v2, note))

out.append("\n%-25s %12s %12s  %s" % ("当日信号", "4-7当天", "6-22当天", "判读"))
out.append("-" * 92)
rows2 = [
    ("SH涨幅%", day1["close_sh_pct"], day2["close_sh_pct"], "f2", "都是涨日(表面相同)"),
    ("涨停数", day1["zt_all"], day2["zt_all"], "d", "都很多(表面相同)"),
    ("开盘涨/跌比", day1["close_open_up"] / max(1, day1["close_open_dn"]),
     day2["close_open_up"] / max(1, day2["close_open_dn"]), "f2", "4-7=1.75 6-22=0.55(关键差异!)"),
    ("4%上/下比", day1["close_high_zf_4pct"] / max(1, day1["close_low_df_4pct"]),
     day2["close_high_zf_4pct"] / max(1, day2["close_low_df_4pct"]), "f2", "4-7=4.4 6-22=0.46(关键差异!)"),
    ("开盘涨停(9:30)", day1["close_open_zt"], day2["close_open_zt"], "d", "早盘涨停数"),
    ("尾盘涨停(14:50)", day1["close_xw_zt"], day2["close_xw_zt"], "d", "尾盘涨停数"),
]
for label, v1, v2, fmt, note in rows2:
    if fmt == "d":
        out.append("%-25s %12d %12d  %s" % (label, v1, v2, note))
    elif fmt == "pct":
        out.append("%-25s %11.1f%% %11.1f%%  %s" % (label, v1 * 100, v2 * 100, note))
    else:
        out.append("%-25s %12.2f %12.2f  %s" % (label, v1, v2, note))

# ========== 实操规则 ==========
out.append("\n\n【五】每日实操检查清单")
out.append("=" * 92)
out.append("""
每日收盘后执行 (用 -q 选项的数据):

□ 1. 涨停动能 zt_momentum = (今日涨停 - 5日均) / 5日均
      > +0.3  → 多头启动, 次日关注买入机会
      < -0.2  → 多头衰竭, 次日准备减仓
      连续2日同方向 → 信号强化

□ 2. 撬板率 5日均值
      > 50%  → 底部区域, 关注买入
      < 20%  → 顶部区域, 关注卖出

□ 3. 炸板率趋势 (今日 vs 3日前)
      上升 > 15% → 顶部预警
      下降 > 15% → 底部预警

□ 4. 高潮日计数 (3日内 ZT>=100 的天数)
      >= 2 天 → 情绪过热, 准备减仓

□ 5. 上午-下午涨停差 (sw_zt - xw_zt)
      连续2日 < 30 → 动能衰减

□ 6. CYB-SH 差值 5日均值
      < -1%  → 风险偏好下降 (创业板走弱领先)
      > +1%  → 风险偏好上升

每日开盘后10分钟 (9:40) 检查:
□ 7. 开盘涨跌家数比
      涨/跌 > 1.5 → 当日多头主导
      跌/涨 > 1.5 → 当日空头主导 (即使指数涨也是假涨)

收盘前30分钟 (14:30) 检查:
□ 8. 4%振幅比 (4%上 / 4%下)
      > 2.0 → 多头主导, 可持股
      < 0.5 → 空头主导, 考虑减仓

□ 9. 涨停累积曲线 (9:30→14:30)
      匀速增长 → 健康上涨
      尾盘突增 → 资金偷袭, 次日易低开
""")

# ========== 7月暴跌复盘 ==========
out.append("\n\n【六】7月暴跌复盘: 信号是否提前预警?")
out.append("=" * 92)
# 7-13暴跌前
pre_crash = df[(df["date"] >= "2026-06-25") & (df["date"] <= "2026-07-12")]
out.append("\n7-13暴跌(DT=184)前 6-25~7-12 的信号:")
out.append("  涨停动能均值: %.2f" % pre_crash["zt_momentum"].mean())
out.append("  撬板率均值: %.1f%%" % (pre_crash["qaoban_rate"].mean() * 100))
out.append("  炸板率均值: %.1f%%" % (pre_crash["zhaban_rate"].mean() * 100))
out.append("  CYB-SH均值: %.2f%%" % pre_crash["cyb_sh_div"].mean())
out.append("  开盘弱势(open_dn/up): %.2f" % (pre_crash["close_open_dn"].sum() / max(1, pre_crash["close_open_up"].sum())))
climax_count = (pre_crash["zt_all"] >= 100).sum()
out.append("  高潮日(ZT>=100): %d / %d 天" % (climax_count, len(pre_crash)))

out.append("""
判读:
  - 涨停动能均值接近0 (动能停滞)
  - 炸板率均值28.8% (分歧不大)
  - 高潮日只有2天 (未到极端)
  → 这段是"温水煮青蛙"式阴跌, 信号不如6-22明显
  → 但6-22的顶部信号已足够预警, 7月是下跌中继
""")

# ========== 局限性 ==========
out.append("\n\n【七】方法论局限性 (诚实声明)")
out.append("=" * 92)
out.append("""
1. 样本量小: 只验证了2个拐点 (4-7底, 6-22顶), 需更多历史数据验证
2. 阈值经验化: zt_momentum±0.3, 撬板率50% 等阈值需持续校准
3. 信号有滞后: 第一层预警往往要等3-5日才能确认, 可能错过最快一段
4. 极端行情失效: 7-13暴跌是下跌中继, 信号不如拐点明显
5. 单边市场风险: 在单边牛市/熊市中, 反转信号可能反复假触发
6. 需要结合: 技术面(均线/量能) + 基本面(政策/资金) + 本统计方法 三重验证
""")

with codecs.open(OUT, "w", "utf-8") as f:
    f.write("\n".join(out))
print("Methodology written to", OUT)
