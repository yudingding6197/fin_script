#!/usr/bin/env python
# -*- coding:utf8 -*-
"""
涨跌停规则配置读取模块
从 limit_rules.json 加载板块代码和涨跌停规则
提供统一接口:
    get_market(code)                     → 'main'/'cyb'/'kcb'/'bse'/'st'
    get_limit_pct(code, name, trade_date) → (zt_pct, dt_pct, market)
    get_limit_price(pre_close, zt_pct, dt_pct) → (zt_price, dt_price)
"""
from __future__ import print_function
import json
import os
import time
import datetime as _dt
from decimal import Decimal, ROUND_HALF_UP

# ── 全局缓存 ──────────────────────────────────────────────────
_cfg = None
_cfg_mtime = 0
_check_time = 0         # 上次 mtime 检查时刻 (避免高频 getmtime 系统调用)
_CHECK_INTERVAL = 60    # 每 60 秒才检查一次配置文件是否更新
_code_prefix_map = {}   # {'600':'main', '300':'cyb', ...}
_st_keywords = []
_rules = []             # 按 since 升序排列
_new_market_days = 5


def _load_cfg():
    """加载并缓存配置文件（60 秒窗口内跳过 mtime 检查, 变化时自动重载）"""
    global _cfg, _cfg_mtime, _check_time, _code_prefix_map, _st_keywords, _rules, _new_market_days

    now = time.time()
    if _cfg is not None and now - _check_time < _CHECK_INTERVAL:
        return True
    _check_time = now

    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'limit_rules.json')
    try:
        mtime = os.path.getmtime(cfg_path)
    except OSError:
        print("Warning: limit_rules.json not found at", cfg_path)
        return False

    if _cfg is not None and mtime == _cfg_mtime:
        return True

    with open(cfg_path, 'r', encoding='utf-8') as f:
        _cfg = json.load(f)
    _cfg_mtime = mtime

    # 构建代码前缀 → 板块映射
    _code_prefix_map = {}
    for market, prefixes in _cfg.get('code_prefix', {}).items():
        for p in prefixes:
            _code_prefix_map[p] = market

    # ST 关键词
    _st_keywords = _cfg.get('st_rules', {}).get('name_keywords', ['ST'])

    # 涨跌停规则列表（保持 since 升序）
    _rules = sorted(_cfg.get('limit_rules', []), key=lambda r: r['since'])

    # 特殊参数
    _new_market_days = _cfg.get('special', {}).get('new_market_days', 5)

    return True


def get_market(code, name=None, trade_date=None):
    """
    根据股票代码和名称判断所属板块
    :param code: 6位股票代码 (如 '600519')
    :param name: 股票名称 (如 '*ST茅台')
    :param trade_date: 交易日 (用于创业板 ST 历史规则: 2020-08-24 前 5%)
    :return: 'main' / 'cyb' / 'kcb' / 'bse' / 'st' / 'cyb_st'
    """
    if not _load_cfg():
        return 'main'  # fallback

    # Board rules take precedence; ST on ChiNext/STAR/BSE follows its board limit.
    prefix3 = code[:3]
    if prefix3 in _code_prefix_map:
        market = _code_prefix_map[prefix3]
    else:
        market = None

    if market is None:
        # 北交所前缀匹配 (830-899, 920)
        prefix2 = code[:2]
        market = _code_prefix_map.get(prefix2)

    if market in ('cyb', 'kcb', 'bse'):
        # 创业板 ST 在 2020-08-24 注册制改革前是 5%
        if market == 'cyb' and trade_date is not None and name:
            d = _dt.date.fromisoformat(trade_date) if isinstance(trade_date, str) else (
                trade_date.date() if isinstance(trade_date, _dt.datetime) else trade_date)
            if d < _dt.date(2020, 8, 24):
                for kw in _st_keywords:
                    if kw in name:
                        return 'cyb_st'
        return market

    if name:
        for kw in _st_keywords:
            if kw in name:
                return 'st'

    return market or 'main'


def get_limit_pct(code, name, trade_date):
    """
    查询某只股票在某个交易日的涨跌停百分比
    :param code: 股票代码
    :param name: 股票名称
    :param trade_date: 交易日 'YYYY-MM-DD' 或 datetime.date
    :return: (zt_pct, dt_pct, market)
    """
    if not _load_cfg():
        return 10.0, 10.0, 'main'

    # 统一日期格式
    if isinstance(trade_date, str):
        d = _dt.date.fromisoformat(trade_date)
    elif isinstance(trade_date, _dt.datetime):
        d = d.date()
    else:
        d = trade_date

    market = get_market(code, name, d)

    for rule in _rules:
        since = _dt.date.fromisoformat(rule['since'])
        till = _dt.date.fromisoformat(rule['till'])
        if rule['market'] == market and since <= d <= till:
            return float(rule['zt_pct']), float(rule['dt_pct']), market

    # fallback: 主板 10%
    return 10.0, 10.0, market


def get_limit_price(pre_close, zt_pct, dt_pct):
    """
    计算涨跌停价（交易所规则: 按分四舍五入 ROUND_HALF_UP）
    注: 不能用 round(v+0.005,2) —— 对 0.801 这类值会错算成 0.81（应 0.80）
    """
    def _round2(v):
        return float(Decimal(str(v)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

    zt_price = _round2(pre_close * (1 + zt_pct / 100.0))
    dt_price = _round2(pre_close * (1 - dt_pct / 100.0))
    return zt_price, dt_price


def get_new_market_days():
    """新股/次新股不设涨跌停的天数"""
    _load_cfg()
    return _new_market_days


def is_large_fluc_market(code, name, trade_date):
    """
    是否为大波动板块（创业板/科创板/北交所）
    用于 price_limit.py 里 19.8% 判定
    """
    zt_pct, _, _ = get_limit_pct(code, name, trade_date)
    return zt_pct > 10.0


def get_include_main_st():
    """开关: 主板 ST 涨跌停是否加入 YZZT/ZT/ZTHL/YZDT/DT/DTFT 统计
    (创业板/科创板 ST 始终统计; 开关配置于 limit_rules.json special.include_main_st)"""
    _load_cfg()
    try:
        return bool(_cfg.get('special', {}).get('include_main_st', False))
    except Exception:
        return False


# ── 兼容旧代码的快捷函数 ──────────────────────────────────────
def zt_price(pre_close, code, name, trade_date):
    """直接算涨停价（兼容旧代码）"""
    zt_pct, _, _ = get_limit_pct(code, name, trade_date)
    z, _ = get_limit_price(pre_close, zt_pct, 0)
    return z


def dt_price(pre_close, code, name, trade_date):
    """直接算跌停价"""
    _, dt_pct, _ = get_limit_pct(code, name, trade_date)
    _, d = get_limit_price(pre_close, 0, dt_pct)
    return d


# ── 自测 ──────────────────────────────────────────────────────
if __name__ == '__main__':
    print("=== 板块识别 ===")
    tests = [
        ('600519', '贵州茅台', '2026-12-01'),
        ('300750', '宁德时代', '2026-12-01'),
        ('688981', '中芯国际', '2026-12-01'),
        ('830799', '艾融软件', '2026-12-01'),
        ('002122', '*ST 汇洲', '2026-12-01'),
        ('002122', '*ST 汇洲', '2023-04-19'),
        ('002122', '*ST 汇洲', '2023-04-20'),
        ('300001', '特锐德', '2020-08-23'),
        ('300001', '特锐德', '2020-08-24'),
    ]
    for code, name, td in tests:
        zt, dt, m = get_limit_pct(code, name, td)
        zp, dp = get_limit_price(10.0, zt, dt)
        print(f"  {td} {code} {name:10s} → {m:5s} 涨停{zt:5.1f}%={zp:.2f}  跌停{dt:5.1f}%={dp:.2f}")
