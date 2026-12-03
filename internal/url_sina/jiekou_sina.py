#!/usr/bin/env python
# -*- coding=utf-8 -*-
from __future__ import print_function
import sys
import re
import os
import string
import datetime
try:
    import urllib
    if not hasattr(urllib, 'urlencode'):
        import urllib.parse as _up
        import urllib.error as _ue
        urllib.urlencode = _up.urlencode
        urllib.quote = _up.quote
        urllib.unquote = _up.unquote
        urllib.HTTPError = _ue.HTTPError
except ImportError:
    import urllib.parse as _up
    import urllib.error as _ue
    class _urllib_shim:
        urlencode = staticmethod(_up.urlencode)
        quote = staticmethod(_up.quote)
        unquote = staticmethod(_up.unquote)
        HTTPError = _ue.HTTPError
    urllib = _urllib_shim()
from internal.common_inf import *
#包含中文

'''
0：”DAQIN_TL”， 名字；
1：”27.55″，今日开盘价；
2：”27.25″，昨日收盘价；
3：”26.91″，当前价格；
4：”27.55″，今日最高价；
5：”26.20″，今日最低价；
6：”26.91″，竞买价，即“买一”报价；
7：”26.92″，竞卖价，即“卖一”报价；
8：”22114263″，成交的股票数，由于股票交易以一百股为基本单位，所以在使用时，通常把该值除以一百；
9：”589824680″，成交金额，单位为“元”，为了一目了然，通常以“万元”为成交金额的单位，所以通常把该值除以一万；
10：”4695″，“买一”申请4695股，即47手；
11：”26.91″，“买一”报价；
12：”57590″，“买二”
13：”26.90″，“买二”
14：”14700″，“买三”
15：”26.89″，“买三”
16：”14300″，“买四”
17：”26.88″，“买四”
18：”15100″，“买五”
19：”26.87″，“买五”
20：”3100″，“卖一”申报3100股，即31手；
21：”26.92″，“卖一”报价
(22,
23), (24, 25), (26,27), (28,
29)分别为“卖二”至“卖四的情况”
30：”2008-01-11″，日期；
31：”15:05:32″，时间；
'''


# Main
url = "http://hq.sinajs.cn/list="
code = ''
pindex = len(sys.argv)
if pindex==1:
	code = '000001'
elif pindex==2:
	code = sys.argv[1]
	if (len(code) != 6):
		sys.stderr.write("Len should be 6\n")
		exit(1);
else:
	sys.stderr.write("Too much param\n")
	exit(1)

ncode = sina_code(code)
urllink = url + ncode
#支持同时查询多个
#urllink = url + "sz000001,sh600006,sz000520"
print("url=" + urllink)
try:
	req = urllib2.Request(urllink)
	stockData = urllib2.urlopen(req, timeout=2).read()
except:
	print("URL timeout")
else:
	stockObj = stockData.split(',')
	stockLen = len(stockObj)
	if stockLen<10:
		print("Not find data")
		exit(0)

	for i in range(0, stockLen):
		sobj = stockObj[i].decode('gbk')
		print(u"%02d:	%s" % (i, sobj))
