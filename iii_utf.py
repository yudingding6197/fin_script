#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从上证指数 csv 提取交易日列表，替代旧的 sh000001_json2.txt"""
import sys
import os
import json
import csv

DB_PATH = 'internal/db'

# Main Start:
if __name__ == '__main__':
	print('default encoding:', sys.getdefaultencoding())
	print('stdout encoding:', sys.stdout.encoding)

	# 优先用 trade_date.py 维护的 csv（可能是 sh000001_2.csv 或 sh000001.csv）
	# 找哪个存在就用哪个
	csv_path = None
	for name in ['sh000001_2.csv', 'sh000001.csv']:
		p = os.path.join(DB_PATH, name)
		if os.path.exists(p):
			csv_path = p
			break

	if csv_path is None:
		print('ERROR: 找不到上证指数 csv 文件，请先跑 quick_realtime.py -l 让它自动生成')
		sys.exit(1)

	print('Using:', csv_path)

	dates = []
	with open(csv_path, 'r', encoding='gbk') as f:
		reader = csv.reader(f)
		next(reader)  # skip header
		for row in reader:
			if row and row[0]:
				dates.append(row[0])  # row[0] = '2021-07-09'

	dates.reverse()  # 旧→新 翻转成 新→旧

	out = '_stock_trd_date.txt'
	with open(out, 'w', encoding='utf-8') as f:
		json.dump(dates, f, ensure_ascii=False)

	print(f'写入 {out}: {len(dates)} 个交易日')
	