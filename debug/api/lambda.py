#!/usr/bin/env python
# -*- coding:utf8 -*-
#多种内嵌函数

import sys
import re
import os

if __name__=='__main__':
	qdict = {
		'123':['nan', 3, 'tes'],
		'235':['val', 7, 'tes'],
		'112':['thk', 5, 'tes'],
		'512':['dsa', 3, 'tes'],
		'358':['cal', 9, 'tes'],
	}
	#字典value是列表，选择列表中第2列排序，如果没有reverse就是从小到大排列
	s_qd=sorted(qdict.items(), key=lambda d:d[1][1], reverse=True)
	for itm in s_qd:
		print itm[0],itm[1][0],itm[1][1],itm[1][2]
	print('END \n')

	#字典key的排序，如果没有reverse就是从小到大排列
	s_qd=sorted(qdict.items(), key=lambda d:d[0], reverse=True)
	for itm in s_qd:
		print itm[0],itm[1][0],itm[1][1],itm[1][2]
	print('END \n')

	a = {
		'flavor15': {'cpu': '2', 'memory': 4}, 
		'flavor14': {'cpu': '2', 'memory': 2},
		'flavor8': {'cpu': '1', 'memory': 1},
		'flavor13': {'cpu': '1', 'memory': 4},
		'flavor12': {'cpu': 2, 'memory': 2}
	}
	#按照多个键值进行排序，先按照cpu，然后按照money
	mm = sorted(a.items(),key=lambda item:(int(item[1]["cpu"]), int(item[1]["memory"])),reverse=True)
	for itm in mm:
		print itm
	print('END \n')
	
