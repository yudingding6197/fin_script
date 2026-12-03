#!/usr/bin/env python
# -*- coding:utf8 -*-
from __future__ import print_function

g_shcd = ['600', '601', '603', '605', '688', '689']
g_szcd = ['000', '001', '002', '003', '300','301']
# 大波动板块代码（20%涨跌停）— 已废弃，改从 limit_rules.json 动态读取
# 之前版本写漏了 300/301（创业板），写重了 777！
G_LARGE_FLUC = ['300', '301', '688', '689']

PRE_DAYS = 33
CX_DAYS = 200
PRE_FIVE_DAYS = 5
CYB_REFORM_DT = '2020-08-24'
