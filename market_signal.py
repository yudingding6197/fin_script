#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
每日市场信号检查工具 (v2 - 配置化 + 20个信号)
用法:
  python market_signal.py              # 分析最新交易日
  python market_signal.py -d 2026-07-21  # 分析指定日期
  python market_signal.py -a            # 全样本回测, 输出信号命中率

配置: signal_config.json (修改阈值无需改代码)

输出: d:\work\invest\data\entry\signal_YYYY-MM-DD.txt
"""
from __future__ import unicode_literals, division
import codecs
import os
import sys
import glob
import json
import re
from datetime import datetime

# 复用 parse_2026 的解析逻辑
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parse_2026 as p26

# UTF-8 输出 (Python2 终端默认 GBK 会乱码)
if sys.stdout.encoding != "utf-8":
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout)

DATA_DIR = r"d:\work\invest\data\entry\realtime"
OUT_DIR = r"d:\work\invest\data\entry"
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "signal_config.json")


def load_config():
    """加载配置文件, 失败则用默认值"""
    defaults = {
        "thresholds": {
            "zt_momentum_buy": 0.3, "zt_momentum_sell": -0.2,
            "qaoban_bottom": 0.5, "zhaban_top": 0.4, "zhaban_trend_chg": 0.15,
            "climax_zt": 100, "climax_days_window": 3, "climax_days_trigger": 2,
            "noon_decay_low": 30, "cyb_sh_strong": 1.0, "cyb_sh_weak": -1.0,
            "open_ratio_strong": 1.5, "open_ratio_weak": 1.2,
            "vol_ratio_strong": 2.0, "vol_ratio_weak": 1.5,
            "yzzt_ratio_strong": 0.15, "yzzt_ratio_weak": 0.03,
            "breadth_strong": 2.0, "breadth_weak": 0.5, "big_move_ratio": 2.0,
            "st_zt_extreme": 10, "st_dt_extreme": 20,
            "zt_dt_ratio_strong": 5.0, "zt_dt_ratio_weak": 0.5,
            "seal_rate_strong": 0.85, "seal_rate_weak": 0.5,
            "volatility_low": 150, "volatility_high": 400,
            "zt_trend_days": 3, "gap_dn_big": 100, "cx_zt_active": 10
        },
        "verdict_rules": {
            "strong_buy_score": 5, "weak_buy_score": 3,
            "strong_sell_score": 5, "weak_sell_score": 3
        },
        "signals_enabled": {}
    }
    try:
        with codecs.open(CONFIG_PATH, "r", "utf-8") as f:
            cfg = json.load(f)
        # 合并: 用户配置覆盖默认值
        for k in ("thresholds", "verdict_rules", "signals_enabled"):
            if k in cfg:
                defaults[k].update(cfg[k])
        return defaults
    except Exception as e:
        print("[WARN] 配置加载失败, 用默认值: %s" % e)
        return defaults


CONFIG = load_config()
THRESHOLDS = {k: v["value"] if isinstance(v, dict) else v for k, v in CONFIG["thresholds"].items()}
VERDICT = {k: v["value"] if isinstance(v, dict) else v for k, v in CONFIG["verdict_rules"].items()}
ENABLED = CONFIG["signals_enabled"]


def sig_enabled(name):
    """信号是否启用"""
    return ENABLED.get(name, True)


def build_dataframe():
    """解析全部 rt 文件, 返回 DataFrame"""
    files = sorted(glob.glob(os.path.join(DATA_DIR, "rt_2026-*.txt")))
    rows = []
    for fp in files:
        date = os.path.basename(fp)[3:13]
        blocks = p26.parse_file(fp)
        if not blocks:
            continue
        close_block = None
        intraday_open = None
        for b in blocks:
            if b["hour"] >= 15:
                close_block = b
            elif intraday_open is None and b["hour"] >= 9:
                intraday_open = b
        if close_block is None:
            close_block = blocks[-1]
        if intraday_open is None:
            intraday_open = blocks[0]
        row = {"date": date}
        for k, v in close_block.items():
            row["close_" + k] = v
        row["n_blocks"] = len(blocks)
        rows.append(row)

    import pandas as pd
    import numpy as np
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    # ===== 基础衍生指标 =====
    df["zt_all"] = df["close_zt"] + df["close_l_zt"]
    df["dt_all"] = df["close_dt"] + df["close_l_dt"]
    df["zthl_all"] = df["close_cg"] + df["close_l_cg"]
    df["dtft_all"] = df["close_ft"] + df["close_l_ft"]
    df["zt_ever"] = df["zt_all"] + df["zthl_all"]
    df["dt_ever"] = df["dt_all"] + df["dtft_all"]
    df["yzzt_all"] = df["close_yzzt"] + df["close_l_yzzt"]
    df["sw_zt_all"] = df["close_sw_zt"] + df["close_l_sw_zt"]
    df["xw_zt_all"] = df["close_xw_zt"] + df["close_l_xw_zt"]

    # ===== 比率指标 =====
    df["zhaban_rate"] = df["zthl_all"] / df["zt_ever"].replace(0, np.nan)
    df["qaoban_rate"] = df["dtft_all"] / df["dt_ever"].replace(0, np.nan)
    df["vol_ratio"] = df["close_high_zf_4pct"] / df["close_low_df_4pct"].replace(0, np.nan)
    df["vol_weak"] = df["close_low_df_4pct"] / df["close_high_zf_4pct"].replace(0, np.nan)
    df["cyb_sh_div"] = df["close_cyb_pct"] - df["close_sh_pct"]
    df["open_ratio"] = df["close_open_up"] / df["close_open_dn"].replace(0, np.nan)
    df["open_weak_ratio"] = df["close_open_dn"] / df["close_open_up"].replace(0, np.nan)

    # ===== 新增比率指标 =====
    df["yzzt_ratio"] = df["yzzt_all"] / df["zt_all"].replace(0, np.nan)  # 一字涨停占比
    df["breadth"] = df["close_close_up"] / df["close_close_dn"].replace(0, np.nan)  # 收盘涨跌比
    df["big_move_ratio"] = df["close_close_up_big"] / df["close_close_dn_big"].replace(0, np.nan)  # 大涨/大跌
    df["zt_dt_ratio"] = df["zt_all"] / df["dt_all"].replace(0, np.nan)  # 涨停/跌停
    df["seal_rate"] = df["zt_all"] / df["zt_ever"].replace(0, np.nan)  # 封板成功率
    df["cx_zt_all"] = df["close_total_cxzt"]  # 次新涨停

    # ===== 均线/趋势 =====
    df["zt_ma5"] = df["zt_all"].rolling(5, min_periods=1).mean()
    df["zt_momentum"] = (df["zt_all"] - df["zt_ma5"]) / df["zt_ma5"].replace(0, np.nan)
    df["qaoban_ma5"] = df["qaoban_rate"].rolling(5, min_periods=1).mean()
    df["zhaban_ma3"] = df["zhaban_rate"].rolling(3, min_periods=1).mean()
    df["cyb_sh_ma5"] = df["cyb_sh_div"].rolling(5, min_periods=1).mean()
    df["zhaban_chg3"] = df["zhaban_rate"] - df["zhaban_rate"].shift(3)
    df["noon_decay"] = df["sw_zt_all"] - df["xw_zt_all"]
    df["volatility_ma3"] = df["close_zfd_total"].rolling(3, min_periods=1).mean()
    df["yzzt_ratio_ma3"] = df["yzzt_ratio"].rolling(3, min_periods=1).mean()

    # ===== 涨停趋势确认 =====
    df["zt_trend_up"] = df["zt_all"] > df["zt_all"].shift(1)
    df["zt_trend_dn"] = df["zt_all"] < df["zt_all"].shift(1)
    df["zt_up_streak"] = 0
    df["zt_dn_streak"] = 0
    for i in range(1, len(df)):
        if df.iloc[i]["zt_trend_up"]:
            df.loc[i, "zt_up_streak"] = df.iloc[i - 1]["zt_up_streak"] + 1
        if df.iloc[i]["zt_trend_dn"]:
            df.loc[i, "zt_dn_streak"] = df.iloc[i - 1]["zt_dn_streak"] + 1

    # ===== 未来5日收益 (回测用) =====
    df["fwd5_sh"] = 0.0
    for i in range(len(df) - 5):
        df.loc[i, "fwd5_sh"] = float(df.iloc[i + 1:i + 6]["close_sh_pct"].sum())
    return df


def pd_notna(v):
    """pandas notna 兼容"""
    try:
        import pandas as pd
        return pd.notna(v)
    except (TypeError, ValueError):
        return False


def check_signals(df, idx):
    """检查第 idx 天的所有信号, 返回 (signals_list, summary)"""
    t = THRESHOLDS
    r = df.iloc[idx]
    date_str = r["date"].strftime("%Y-%m-%d")
    signals = []  # (类型, 方向, 信号名, 描述, 强度)

    def add(sig_type, direction, name, desc, score, enable_key):
        if sig_enabled(enable_key):
            signals.append((sig_type, direction, name, desc, score))

    # ========================================
    # 第一层: 事前预警 (拐点前3-5日可见)
    # ========================================

    # 1. 涨停动能
    if sig_enabled("zt_momentum"):
        mom = r["zt_momentum"]
        if pd_notna(mom):
            if mom > t["zt_momentum_buy"]:
                add("预警", "买", "涨停动能启动",
                    "zt_momentum = %+.2f > +%.1f, 涨停开始加速" % (mom, t["zt_momentum_buy"]), 2, "zt_momentum")
            elif mom < t["zt_momentum_sell"]:
                add("预警", "卖", "涨停动能衰竭",
                    "zt_momentum = %+.2f < %.1f, 涨停动能退潮" % (mom, t["zt_momentum_sell"]), 2, "zt_momentum")

    # 2. 撬板率5日均 (底部信号)
    if sig_enabled("qaoban_bottom"):
        qao_ma5 = r["qaoban_ma5"]
        if pd_notna(qao_ma5) and qao_ma5 > t["qaoban_bottom"]:
            add("预警", "买", "撬板率高位",
                "撬板率5日均 = %.1f%% > %.0f%%, 恐慌中资金试盘" % (qao_ma5 * 100, t["qaoban_bottom"] * 100), 1, "qaoban_bottom")

    # 3. 炸板率趋势
    if sig_enabled("zhaban_trend"):
        zhaban_chg = r["zhaban_chg3"]
        if pd_notna(zhaban_chg):
            if zhaban_chg > t["zhaban_trend_chg"]:
                add("预警", "卖", "炸板率上升",
                    "炸板率3日 +%+.1f%% (now %.1f%%), 资金分歧加大" % (zhaban_chg * 100, r["zhaban_rate"] * 100), 2, "zhaban_trend")
            elif zhaban_chg < -t["zhaban_trend_chg"]:
                add("预警", "买", "炸板率下降",
                    "炸板率3日 %+.1f%% (now %.1f%%), 多头趋于一致" % (zhaban_chg * 100, r["zhaban_rate"] * 100), 1, "zhaban_trend")

    # 4. 高潮日计数
    if sig_enabled("climax_days"):
        if idx >= t["climax_days_window"] - 1:
            climax_count = sum(1 for i in range(t["climax_days_window"])
                               if df.iloc[idx - i]["zt_all"] >= t["climax_zt"])
            if climax_count >= t["climax_days_trigger"]:
                add("预警", "卖", "高潮日密集",
                    "近%d天有%d天涨停>=%d, 情绪过热" % (t["climax_days_window"], climax_count, t["climax_zt"]), 2, "climax_days")

    # 5. 上午-下午涨停衰减
    if sig_enabled("noon_decay"):
        decay = r["noon_decay"]
        if pd_notna(decay) and idx >= 1:
            prev_decay = df.iloc[idx - 1]["noon_decay"]
            if pd_notna(prev_decay) and decay < t["noon_decay_low"] and prev_decay < t["noon_decay_low"]:
                add("预警", "卖", "午后动能衰减",
                    "上午-下午涨停差连续2日 < %d (今 %.0f, 昨 %.0f)" % (t["noon_decay_low"], decay, prev_decay), 1, "noon_decay")

    # 6. CYB-SH 差值
    if sig_enabled("cyb_sh_div"):
        cyb_sh = r["cyb_sh_ma5"]
        if pd_notna(cyb_sh):
            if cyb_sh > t["cyb_sh_strong"]:
                add("预警", "买", "创业板领先",
                    "CYB-SH 5日均 = %+.2f%% > +%.1f%%, 风险偏好上升" % (cyb_sh, t["cyb_sh_strong"]), 1, "cyb_sh_div")
            elif cyb_sh < t["cyb_sh_weak"]:
                add("预警", "卖", "创业板落后",
                    "CYB-SH 5日均 = %+.2f%% < %.1f%%, 风险偏好下降" % (cyb_sh, t["cyb_sh_weak"]), 1, "cyb_sh_div")

    # ===== 新增预警信号 =====

    # 7. 一字涨停占比 (抢筹强度, 新增)
    if sig_enabled("yzzt_ratio"):
        yzzt_ratio = r["yzzt_ratio"]
        if pd_notna(yzzt_ratio) and r["zt_all"] >= 20:
            if yzzt_ratio > t["yzzt_ratio_strong"]:
                add("预警", "买", "一字涨停密集",
                    "一字涨停占比 %.1f%% > %.0f%%, 资金抢筹积极" % (yzzt_ratio * 100, t["yzzt_ratio_strong"] * 100), 2, "yzzt_ratio")
            elif yzzt_ratio < t["yzzt_ratio_weak"]:
                add("预警", "卖", "一字涨停消失",
                    "一字涨停占比 %.1f%% < %.0f%%, 资金不再抢筹" % (yzzt_ratio * 100, t["yzzt_ratio_weak"] * 100), 1, "yzzt_ratio")

    # 8. 封板成功率趋势 (一致性, 新增)
    if sig_enabled("seal_rate"):
        seal_rate = r["seal_rate"]
        seal_ma3 = r["yzzt_ratio_ma3"]  # 复用ma3列位置
        if pd_notna(seal_rate):
            if seal_rate > t["seal_rate_strong"]:
                add("预警", "买", "封板成功率高",
                    "封板成功率 %.1f%% > %.0f%%, 多头一致性强" % (seal_rate * 100, t["seal_rate_strong"] * 100), 2, "seal_rate")
            elif seal_rate < t["seal_rate_weak"]:
                add("预警", "卖", "封板成功率低",
                    "封板成功率 %.1f%% < %.0f%%, 多头分歧严重" % (seal_rate * 100, t["seal_rate_weak"] * 100), 2, "seal_rate")

    # 9. 波动率收缩 (变盘前兆, 新增)
    if sig_enabled("volatility_squeeze"):
        vol_ma3 = r["volatility_ma3"]
        if pd_notna(vol_ma3):
            if vol_ma3 < t["volatility_low"]:
                add("预警", "买", "波动率收缩",
                    "大幅震荡3日均 %.0f < %.0f, 变盘临近(方向待确认)" % (vol_ma3, t["volatility_low"]), 1, "volatility_squeeze")
            elif vol_ma3 > t["volatility_high"]:
                add("预警", "卖", "波动率极端",
                    "大幅震荡3日均 %.0f > %.0f, 极端波动风险" % (vol_ma3, t["volatility_high"]), 1, "volatility_squeeze")

    # 10. 涨停趋势确认 (连续性, 新增)
    # 回测发现: 涨停连续上升命中率仅25%, 因为高潮末期往往连续上升后见顶
    # 改为: 只有在低位(zt<80)时连续上升才是买信号, 高位连续上升是风险
    if sig_enabled("zt_trend_confirm"):
        up_streak = r["zt_up_streak"]
        dn_streak = r["zt_dn_streak"]
        if up_streak >= t["zt_trend_days"] and r["zt_all"] < 80:
            # 低位涨停连续上升 = 趋势启动
            add("预警", "买", "涨停低位连升",
                "涨停数连续 %d 日上升 (ZT<80), 趋势启动" % up_streak, 2, "zt_trend_confirm")
        elif up_streak >= t["zt_trend_days"] and r["zt_all"] >= 120:
            # 高位涨停连续上升 = 高潮过热
            add("预警", "卖", "涨停高位连升",
                "涨停数连续 %d 日上升 (ZT>=120), 高潮过热风险" % up_streak, 2, "zt_trend_confirm")
        elif dn_streak >= t["zt_trend_days"]:
            add("预警", "卖", "涨停连续下降",
                "涨停数连续 %d 日下降, 动能衰退" % dn_streak, 2, "zt_trend_confirm")

    # ========================================
    # 第二层: 当日确认 (盘中可见)
    # ========================================

    # 11. 开盘涨跌比
    if sig_enabled("open_ratio"):
        open_ratio = r["open_ratio"]
        if pd_notna(open_ratio):
            if open_ratio > t["open_ratio_strong"]:
                add("确认", "买", "开盘多头主导",
                    "开盘涨/跌 = %.2f > %.1f, 广度强势" % (open_ratio, t["open_ratio_strong"]), 2, "open_ratio")
            elif r["open_weak_ratio"] > t["open_ratio_weak"]:
                add("确认", "卖", "开盘空头主导",
                    "开盘跌/涨 = %.2f > %.1f, 广度弱势 (即使指数涨)" % (r["open_weak_ratio"], t["open_ratio_weak"]), 3, "open_ratio")

    # 12. 4%振幅比
    if sig_enabled("vol_ratio"):
        vol_ratio = r["vol_ratio"]
        if pd_notna(vol_ratio):
            if vol_ratio > t["vol_ratio_strong"]:
                add("确认", "买", "多头波动主导",
                    "4%%上/下 = %.2f > %.1f, 多头压倒性优势" % (vol_ratio, t["vol_ratio_strong"]), 2, "vol_ratio")
            elif r["vol_weak"] > t["vol_ratio_weak"] and r["close_sh_pct"] < 1.0:
                add("确认", "卖", "空头波动主导",
                    "4%%下/上 = %.2f > %.1f, 下行波动主导 (广度崩坏)" % (r["vol_weak"], t["vol_ratio_weak"]), 3, "vol_ratio")

    # 13. 尾盘涨停占比
    if sig_enabled("tail_rush"):
        if r["zt_all"] > 0 and pd_notna(r["xw_zt_all"]):
            tail_ratio = r["xw_zt_all"] / r["zt_all"]
            if tail_ratio > 0.5 and r["close_open_zt"] + r["close_l_open_zt"] < r["zt_all"] * 0.2:
                if r["close_sh_pct"] < 1.0 and r["dt_all"] < 30:
                    add("确认", "卖", "尾盘偷袭",
                        "尾盘涨停占总涨停 %.0f%%, 早盘涨停占比 < 20%%, 资金尾盘偷袭" % (tail_ratio * 100), 2, "tail_rush")

    # 14. 底部反转 (特殊信号)
    if sig_enabled("bottom_reversal"):
        if (r["zt_all"] >= 80 and r["dt_all"] <= 30 and
                pd_notna(r["qaoban_rate"]) and r["qaoban_rate"] > 0.80 and
                r["close_cyb_pct"] > 3.0):
            add("确认", "买", "底部反转",
                "涨停 %d + 跌停 %d + 撬板率 %.0f%% + CYB %+.2f%%, 底部强反转" % (
                    r["zt_all"], r["dt_all"], r["qaoban_rate"] * 100, r["close_cyb_pct"]), 4, "bottom_reversal")

    # ===== 新增当日确认信号 =====

    # 15. 市场广度 (收盘涨跌家数比, 新增)
    if sig_enabled("market_breadth"):
        breadth = r["breadth"]
        if pd_notna(breadth):
            if breadth > t["breadth_strong"]:
                add("确认", "买", "收盘广度强势",
                    "收盘涨/跌 = %.2f > %.1f, 市场普涨" % (breadth, t["breadth_strong"]), 2, "market_breadth")
            elif breadth < t["breadth_weak"]:
                add("确认", "卖", "收盘广度弱势",
                    "收盘涨/跌 = %.2f < %.1f, 市场普跌" % (breadth, t["breadth_weak"]), 2, "market_breadth")

    # 16. 大涨大跌家数比 (极端广度, 新增)
    if sig_enabled("big_move_div"):
        big_ratio = r["big_move_ratio"]
        if pd_notna(big_ratio):
            if big_ratio > t["big_move_ratio"]:
                add("确认", "买", "大涨家数占优",
                    "大涨家数/大跌家数 = %.2f > %.1f, 极端多头" % (big_ratio, t["big_move_ratio"]), 3, "big_move_div")
            elif big_ratio < 1.0 / t["big_move_ratio"]:
                add("确认", "卖", "大跌家数占优",
                    "大跌家数/大涨家数 = %.2f, 极端空头" % (1.0 / big_ratio if big_ratio > 0 else 0), 3, "big_move_div")

    # 17. ST股极端 (投机温度, 新增)
    if sig_enabled("st_extreme"):
        st_zt = r["close_st_zt"]
        st_dt = r["close_st_dt"]
        if st_zt >= t["st_zt_extreme"]:
            add("确认", "卖", "ST涨停过热",
                "ST涨停 %d >= %.0f, 投机情绪过热" % (st_zt, t["st_zt_extreme"]), 2, "st_extreme")
        if st_dt >= t["st_dt_extreme"]:
            add("确认", "买", "ST跌停冰点",
                "ST跌停 %d >= %.0f, 投机情绪冰点(逆向)" % (st_dt, t["st_dt_extreme"]), 1, "st_extreme")

    # 18. 涨停/跌停比 (强弱比, 新增)
    if sig_enabled("zt_dt_ratio"):
        zt_dt = r["zt_dt_ratio"]
        if pd_notna(zt_dt) and r["dt_all"] >= 5:
            if zt_dt > t["zt_dt_ratio_strong"]:
                add("确认", "买", "涨跌停比极端",
                    "涨停/跌停 = %.1f > %.1f, 多头压倒性优势" % (zt_dt, t["zt_dt_ratio_strong"]), 2, "zt_dt_ratio")
            elif zt_dt < t["zt_dt_ratio_weak"]:
                add("确认", "卖", "涨跌停比极端",
                    "涨停/跌停 = %.2f < %.1f, 空头压倒性优势" % (zt_dt, t["zt_dt_ratio_weak"]), 3, "zt_dt_ratio")

    # 19. 大幅低开 (恐慌出清, 逆向信号 → 买, 新增)
    # 回测发现: 大幅低开后5日20%概率下跌, 80%反弹, 是逆向买信号
    if sig_enabled("gap_down"):
        gap_dn = r["close_open_dn_big"]
        if gap_dn >= t["gap_dn_big"]:
            add("确认", "买", "大幅低开逆向",
                "大幅低开家数 %d >= %.0f, 恐慌出清后反弹概率高" % (gap_dn, t["gap_dn_big"]), 2, "gap_down")

    # 20. 次新情绪 (风险偏好, 新增)
    if sig_enabled("cx_sentiment"):
        cx_zt = r["cx_zt_all"]
        if cx_zt >= t["cx_zt_active"]:
            add("确认", "买", "次新活跃",
                "次新涨停 %d >= %.0f, 风险偏好高" % (cx_zt, t["cx_zt_active"]), 1, "cx_sentiment")

    # ===== 汇总判断 =====
    buy_warn = [s for s in signals if s[1] == "买" and s[0] == "预警"]
    sell_warn = [s for s in signals if s[1] == "卖" and s[0] == "预警"]
    buy_conf = [s for s in signals if s[1] == "买" and s[0] == "确认"]
    sell_conf = [s for s in signals if s[1] == "卖" and s[0] == "确认"]

    buy_score = sum(s[4] for s in buy_warn) + sum(s[4] for s in buy_conf)
    sell_score = sum(s[4] for s in sell_warn) + sum(s[4] for s in sell_conf)

    if sell_score >= VERDICT["strong_sell_score"] and sell_score > buy_score:
        verdict = "强卖出"
    elif sell_score >= VERDICT["weak_sell_score"] and sell_score > buy_score:
        verdict = "偏空减仓"
    elif buy_score >= VERDICT["strong_buy_score"] and buy_score > sell_score:
        verdict = "强买入"
    elif buy_score >= VERDICT["weak_buy_score"] and buy_score > sell_score:
        verdict = "偏多关注"
    else:
        verdict = "观望"

    return signals, {
        "date": date_str,
        "buy_warn": len(buy_warn), "sell_warn": len(sell_warn),
        "buy_conf": len(buy_conf), "sell_conf": len(sell_conf),
        "buy_score": buy_score, "sell_score": sell_score,
        "verdict": verdict,
    }


def report_single_day(df, idx):
    """生成单日报告"""
    r = df.iloc[idx]
    date_str = r["date"].strftime("%Y-%m-%d")
    signals, summary = check_signals(df, idx)

    out = []
    out.append("=" * 90)
    out.append("市场信号检查报告  %s  (20信号 v2)" % date_str)
    out.append("=" * 90)

    # ===== 数据概览 =====
    out.append("\n【数据概览】")
    out.append("-" * 90)
    out.append("  上证: %.2f (%+.2f%%)   深证: %.2f (%+.2f%%)   创业板: %.2f (%+.2f%%)" % (
        r["close_sh_idx"], r["close_sh_pct"],
        r["close_sz_idx"], r["close_sz_pct"],
        r["close_cyb_idx"], r["close_cyb_pct"]))
    out.append("  涨停: %d (一字 %d)   跌停: %d   炸板: %d   撬板: %d   封板率: %.1f%%" % (
        r["zt_all"], r["yzzt_all"],
        r["dt_all"], r["zthl_all"], r["dtft_all"],
        r["seal_rate"] * 100 if pd_notna(r["seal_rate"]) else 0))
    out.append("  涨停动能: %+.2f   撬板率5日均: %.1f%%   炸板率: %.1f%% (3日均 %.1f%%)" % (
        r["zt_momentum"] if pd_notna(r["zt_momentum"]) else 0,
        r["qaoban_ma5"] * 100 if pd_notna(r["qaoban_ma5"]) else 0,
        r["zhaban_rate"] * 100 if pd_notna(r["zhaban_rate"]) else 0,
        r["zhaban_ma3"] * 100 if pd_notna(r["zhaban_ma3"]) else 0))
    out.append("  CYB-SH: %+.2f%% (5日均 %+.2f%%)   4%%上/下: %.2f   涨/跌停: %.1f" % (
        r["cyb_sh_div"], r["cyb_sh_ma5"] if pd_notna(r["cyb_sh_ma5"]) else 0,
        r["vol_ratio"] if pd_notna(r["vol_ratio"]) else 0,
        r["zt_dt_ratio"] if pd_notna(r["zt_dt_ratio"]) else 0))
    out.append("  开盘涨/跌: %d / %d = %.2f   收盘涨/跌: %d / %d = %.2f   大涨/大跌: %d / %d" % (
        r["close_open_up"], r["close_open_dn"],
        r["open_ratio"] if pd_notna(r["open_ratio"]) else 0,
        r["close_close_up"], r["close_close_dn"],
        r["breadth"] if pd_notna(r["breadth"]) else 0,
        r["close_close_up_big"], r["close_close_dn_big"]))
    out.append("  上午涨停: %d  下午涨停: %d (衰减 %+.0f)   一字占比: %.1f%%   ST: 涨%d 跌%d   次新涨停: %d" % (
        r["sw_zt_all"], r["xw_zt_all"], r["noon_decay"] if pd_notna(r["noon_decay"]) else 0,
        r["yzzt_ratio"] * 100 if pd_notna(r["yzzt_ratio"]) else 0,
        r["close_st_zt"], r["close_st_dt"], r["cx_zt_all"]))
    out.append("  大幅震荡: %d (3日均 %.0f)   大幅低开: %d" % (
        r["close_zfd_total"], r["volatility_ma3"] if pd_notna(r["volatility_ma3"]) else 0,
        r["close_open_dn_big"]))

    # ===== 信号列表 =====
    out.append("\n【信号检查】 (%d 个信号触发)" % len(signals))
    out.append("-" * 90)
    if not signals:
        out.append("  (无信号触发)")
    else:
        out.append("%-6s %-4s %-4s %-18s %-4s %s" % ("类型", "方向", "强度", "信号名称", "得分", "说明"))
        out.append("-" * 90)
        for sig_type, direction, name, desc, score in signals:
            star = "*" * score
            out.append("%-6s %-4s %-4s %-18s %-4s %s" % (sig_type, direction, star, name, score, desc))

    # ===== 综合判断 =====
    out.append("\n【综合判断】")
    out.append("-" * 90)
    out.append("  买入信号: 预警 %d 个 (得分 %d) + 确认 %d 个 (得分 %d)" % (
        summary["buy_warn"], sum(s[4] for s in signals if s[1] == "买" and s[0] == "预警"),
        summary["buy_conf"], sum(s[4] for s in signals if s[1] == "买" and s[0] == "确认")))
    out.append("  卖出信号: 预警 %d 个 (得分 %d) + 确认 %d 个 (得分 %d)" % (
        summary["sell_warn"], sum(s[4] for s in signals if s[1] == "卖" and s[0] == "预警"),
        summary["sell_conf"], sum(s[4] for s in signals if s[1] == "卖" and s[0] == "确认")))
    out.append("  ★ 建议: %s" % summary["verdict"])

    # ===== 近5日趋势 =====
    out.append("\n【近5日趋势】")
    out.append("-" * 90)
    out.append("%-12s %6s %6s %5s %5s %6s %6s %7s %6s %6s" % (
        "日期", "SH%", "CYB%", "ZT", "DT", "动能", "撬板率", "CYB-SH", "涨/跌", "封板率"))
    start = max(0, idx - 4)
    for i in range(start, idx + 1):
        d = df.iloc[i]
        out.append("%-12s %+6.2f %+6.2f %5d %5d %+6.2f %5.1f%% %+7.2f %5.1f %5.1f%%" % (
            d["date"].strftime("%Y-%m-%d"),
            d["close_sh_pct"], d["close_cyb_pct"],
            d["zt_all"], d["dt_all"],
            d["zt_momentum"] if pd_notna(d["zt_momentum"]) else 0,
            d["qaoban_rate"] * 100 if pd_notna(d["qaoban_rate"]) else 0,
            d["cyb_sh_div"],
            d["zt_dt_ratio"] if pd_notna(d["zt_dt_ratio"]) else 0,
            d["seal_rate"] * 100 if pd_notna(d["seal_rate"]) else 0))

    return "\n".join(out), summary


def report_backtest(df):
    """全样本回测: 检查每个信号的历史命中率"""
    out = []
    out.append("=" * 90)
    out.append("信号全样本回测报告 (20信号 v2)")
    out.append("=" * 90)
    out.append("\n用未来5日SH累计涨跌验证信号准确性\n")

    results = []
    for i in range(5, len(df)):
        if df.iloc[i]["fwd5_sh"] == 0:
            continue
        signals, summary = check_signals(df, i)
        results.append((i, signals, summary, df.iloc[i]["fwd5_sh"]))

    # ===== 单信号命中率 =====
    from collections import defaultdict
    sig_stats = defaultdict(lambda: {"count": 0, "win": 0, "sum_ret": 0.0, "dir": "买"})

    for idx, signals, summary, fwd5 in results:
        for sig_type, direction, name, desc, score in signals:
            key = "[%s]%s" % (sig_type, name)
            sig_stats[key]["count"] += 1
            sig_stats[key]["sum_ret"] += fwd5
            sig_stats[key]["dir"] = direction
            if (direction == "买" and fwd5 > 0) or (direction == "卖" and fwd5 < 0):
                sig_stats[key]["win"] += 1

    out.append("%-28s %6s %8s %10s %6s %4s" % ("信号名称", "次数", "命中率", "平均收益", "方向", "评级"))
    out.append("-" * 90)
    sorted_stats = sorted(sig_stats.items(), key=lambda x: -x[1]["win"] / max(1, x[1]["count"]))
    for key, st in sorted_stats:
        hit_rate = st["win"] * 100.0 / st["count"]
        avg_ret = st["sum_ret"] / st["count"]
        # 评级: 命中率>65% 优秀, 55-65% 良好, 50-55% 一般, <50% 较差
        if hit_rate >= 65:
            grade = "优"
        elif hit_rate >= 55:
            grade = "良"
        elif hit_rate >= 50:
            grade = "一般"
        else:
            grade = "差"
        out.append("%-28s %6d %7.1f%% %+9.2f%% %6s %4s" % (
            key, st["count"], hit_rate, avg_ret, st["dir"], grade))

    # ===== 综合判断命中率 =====
    out.append("\n\n【综合判断命中率】")
    out.append("-" * 90)
    verdict_stats = defaultdict(lambda: {"count": 0, "win": 0, "sum_ret": 0.0})
    for idx, signals, summary, fwd5 in results:
        v = summary["verdict"]
        verdict_stats[v]["count"] += 1
        verdict_stats[v]["sum_ret"] += fwd5
        if ("买" in v or "多" in v) and fwd5 > 0:
            verdict_stats[v]["win"] += 1
        elif ("卖" in v or "空" in v) and fwd5 < 0:
            verdict_stats[v]["win"] += 1
        elif v == "观望":
            verdict_stats[v]["win"] += 1

    out.append("%-12s %6s %8s %10s %8s" % ("判断", "次数", "命中率", "平均收益", "建议"))
    out.append("-" * 90)
    for v, st in sorted(verdict_stats.items(), key=lambda x: -x[1]["count"]):
        hit = st["win"] * 100.0 / st["count"]
        avg = st["sum_ret"] / st["count"]
        advice = "可操作" if hit >= 55 else "谨慎"
        out.append("%-12s %6d %7.1f%% %+9.2f%% %8s" % (v, st["count"], hit, avg, advice))

    return "\n".join(out)


def main():
    import getopt
    import pandas as pd
    try:
        opts, args = getopt.getopt(sys.argv[1:], "d:a", ["date=", "all"])
    except getopt.GetoptError:
        print(__doc__)
        return

    target_date = None
    do_backtest = False
    for opt, arg in opts:
        if opt in ("-d", "--date"):
            target_date = arg
        elif opt in ("-a", "--all"):
            do_backtest = True

    print("正在解析数据... (配置: signal_config.json)")
    df = build_dataframe()
    print("共 %d 个交易日, 区间 %s ~ %s" % (
        len(df), df.iloc[0]["date"].strftime("%Y-%m-%d"), df.iloc[-1]["date"].strftime("%Y-%m-%d")))

    if do_backtest:
        report = report_backtest(df)
        out_path = os.path.join(OUT_DIR, "signal_backtest.txt")
        with codecs.open(out_path, "w", "utf-8") as f:
            f.write(report)
        print("回测报告已保存: %s" % out_path)
        print("\n" + report[:2000])
        return

    if target_date:
        mask = df["date"] == pd.to_datetime(target_date)
        if not mask.any():
            mask = df["date"].astype(str).str.startswith(target_date[:7])
        idx = df[mask].index[-1] if mask.any() else len(df) - 1
    else:
        idx = len(df) - 1

    report, summary = report_single_day(df, idx)
    date_str = df.iloc[idx]["date"].strftime("%Y-%m-%d")
    out_path = os.path.join(OUT_DIR, "signal_%s.txt" % date_str)
    with codecs.open(out_path, "w", "utf-8") as f:
        f.write(report)
    print("\n" + report)
    print("\n报告已保存: %s" % out_path)


if __name__ == "__main__":
    main()
