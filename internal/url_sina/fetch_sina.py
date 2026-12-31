#!/usr/bin/env python
# -*- coding:utf8 -*-
from __future__ import print_function
import sys
import json
import re
import getopt
import zlib
try:
    import urllib2
except ImportError:
    import urllib.request as _ur_req
    import urllib.error as _ur_err
    class _RespShim:
        def __init__(self, resp): self._r = resp
        def read(self):
            raw = self._r.read()
            if isinstance(raw, bytes):
                for e in ('utf-8', 'gbk'):
                    try: raw = raw.decode(e); break
                    except UnicodeDecodeError: pass
                else: raw = raw.decode('utf-8', errors='replace')
            return raw
        def readlines(self):
            data = self.read()
            return data.splitlines() if isinstance(data, str) else data
        def info(self): return self._r.info()
        def geturl(self): return self._r.geturl()
        def __getattr__(self, n): return getattr(self._r, n)
    def _urlopen(*a, **kw):
        return _RespShim(_ur_req.urlopen(*a, **kw))
    class _urllib2_shim:
        urlopen = staticmethod(_urlopen)
        Request = staticmethod(_ur_req.Request)
        HTTPError = _ur_err.HTTPError
        URLError = _ur_err.URLError
    urllib2 = _urllib2_shim()
import time
import gzip
try:
    from StringIO import StringIO
except ImportError:
    from io import StringIO

# The fucking SINA, need add "Referer":"http://finance.sina.com.cn", otherwise will occur error!
common_sn_fetch = {
	'Connection': 'keep-alive',
	'Cache-Control': 'max-age=0',
	'Referer':'http://finance.sina.com.cn',
	'Upgrade-Insecure-Requests': 1,
	'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.77 Safari/537.36',
	'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9',
	'Accept-Language': 'zh-CN,zh;q=0.9'
}

#对数据解析
def get_sina_lastday():
	#return '2022-01-21'
	param = 'sh000001'
	stockData = ''
	url = "http://hq.sinajs.cn/?_=0.7577027725009173&list=" + param
	'''
	try:
		stockData = urllib2.urlopen(url).read()
	except:
		print("URL timeout")
		return
	'''
	LOOP_COUNT  = 0
	# https://hq.sinajs.cn/?_=0.7577027725009173&list=sh000001,sz300855
	#print "sina lastDay", url
	while LOOP_COUNT<3:
		try:
			req = urllib2.Request(url, headers=common_sn_fetch)
			stockData = urllib2.urlopen(req, timeout=3).read()
		except Exception as e:
			LOOP_COUNT += 1
			time.sleep(0.5)
			if LOOP_COUNT==2:
				print("Error:", e)
		else:
			break
	#print "===",stockData

	prestr = "var hq_str_" + param
	objs = re.match(r'^' + prestr + '=\"(.*)\"', stockData)
	if objs is None:
		print("Not find mathed item")

	obj = objs.group(1).split(',')
	#for i,val in enumerate(obj): print(i, val)

	return obj[30]

def get_realtime_data(st_list):
	param = ",".join(i for i in st_list)
	#print (param)

	url = "http://hq.sinajs.cn/?_=0.7577027725009173&list=" + param
	stockData = None
	LOOP_COUNT=0
	while LOOP_COUNT<3:
		try:
			stockData = urllib2.urlopen(url).read()
		except:
			LOOP_COUNT += 1
			continue
		else:
			break
	if stockData is None:
		print("Get sina data fail", url)
		return
	print(stockData[:100])
	return

	
	prestr = "var hq_str_" + param
	objs = re.match(r'^' + prestr + '=\"(.*)\"', stockData)
	if objs is None:
		print("Not find mathed item")

	obj = objs.group(1).split(',')
	#for i,val in enumerate(obj): print(i, val)

	return obj[30]

def get_price_list(code):
	url = "https://vip.stock.finance.sina.com.cn/quotes_service/view/cn_price.php?symbol=" + code
	stockData = None
	LOOP_COUNT=0
	print ("get_prc_lst=", url)
	while LOOP_COUNT<3:
		try:
			stockData = urllib2.urlopen(url).read()
		except:
			LOOP_COUNT += 1
			continue
		else:
			break
	if stockData is None:
		print("Get sina data fail", url)
		return
	print(stockData[:100])
	return

total_headers = {
    'Accept'            : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
    'Accept-Language'   : 'zh-CN,zh;q=0.9',
    'Cache-Control'     : 'max-age=0',
    'User-Agent'        : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36'
}

def get_stk_total_num_bySina():
	u_param = "node=hs_a"
	url_req = "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeStockCount"
	url = "%s?%s" %(url_req, u_param)
	#print("SNu=", url)
	req = urllib2.Request(url, headers=total_headers)
	LOOP_COUNT = 0
	while LOOP_COUNT<3:
		try:
			resp   = urllib2.urlopen(req, timeout=10)
			raw    = resp.read()           # 此时是 str（2.7 里的 bytes 和 str 不区分）
			num_str = json.loads(raw)      # 返回的如果是纯数字，data 就是 int/long
			data = json.loads(num_str)
			#print('total num:', repr(data), type(data))
			return data
		except Exception as e:
			if LOOP_COUNT==2:
				print("Error:", e)
			LOOP_COUNT += 1
			continue
		else:
			break
	print("Get Sina total num fail")
	return -1

def fetch_each_page_data_bySina(curpage, numPerPage=80, sortVal='symbol', upDown=1):
	u_param = "page=%d&num=%d&sort=%s&asc=%d&node=hs_a&symbol=&_s_r_a=page"
	url_req = "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData"
	url = (url_req + '?' + u_param) % (curpage, numPerPage, sortVal, upDown)
	#print("SNu2=", url)
	req = urllib2.Request(url)
	req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
	req.add_header('Accept', '*/*')
	req.add_header('Accept-Encoding', 'gzip, deflate')
	req.add_header('Accept-Language', 'zh-CN,zh;q=0.9')

	raw = b''
	resp = None
	LOOP_COUNT = 0
	while LOOP_COUNT<3:
		try:
			resp   = urllib2.urlopen(req, timeout=10)
			raw    = resp._r.read()  # 拿原始 bytes
		except Exception as e:
			if LOOP_COUNT==2:
				print("Error:", e)
			LOOP_COUNT += 1
			time.sleep(2)
			continue
		else:
			break
	if resp is None:
		print("Please check data from Sina1 at", curpage)
		exit(1)

	try:
		if resp.info().get('Content-Encoding') == 'gzip':
			raw = zlib.decompress(raw, 16+zlib.MAX_WBITS)
		if isinstance(raw, bytes):
			raw = raw.decode('utf-8', errors='replace')
		dic = json.loads(raw)
		return 1, dic
	except Exception as e:
		print("Error:pg=", curpage, e)
		return 0, None
	return 0, None

'''
#这个接口应该放到另外文件，处理JSON格式数据
#一次获取80只个股的数据, JSON格式
symbol			股票代码（带市场前缀）
code			股票代码（纯数字）
name			股票名称
trade			最新成交价
pricechange		涨跌额
changepercent	涨跌幅（%）
buy				买一价
sell			卖一价
settlement		昨日收盘价
open			今日开盘价
high			今日最高价
low				今日最低价
volume			成交量
amount			成交额
ticktime		最新成交时间
per				市盈率（PE Ratio）
pb				市净率（PB Ratio）
mktcap			总市值
nmc				流通市值
turnoverratio	换手率（%）
'''
#腾讯行情接口简称修正：新浪(列表及hq接口)对部分股票返回注册全称而非交易简称，
#例如 688292 返回"浩瀚深度信息技术"、688175 返回"珠海高凌信息"，
#腾讯接口返回标准交易简称, 如 688292 -> "浩瀚深度"、688175 -> "高凌信息"
def fix_short_names_byTX(st_list):
	code_dict = {}
	for props in st_list:
		code = props[1]
		if code not in code_dict:
			code_dict[code] = props
	if len(code_dict)==0:
		return
	code_list = []
	for code in code_dict:
		if code[0]=='6':
			code_list.append('sh'+code)
		else:
			code_list.append('sz'+code)
	url_req = "http://qt.gtimg.cn/q="
	batch_num = 600
	for bgn in range(0, len(code_list), batch_num):
		batch = code_list[bgn:bgn+batch_num]
		url = url_req + ','.join(batch)
		req = urllib2.Request(url)
		req.add_header('User-Agent', common_sn_fetch['User-Agent'])
		raw = None
		LOOP_COUNT = 0
		while LOOP_COUNT<3:
			try:
				raw = urllib2.urlopen(req, timeout=15)._r.read()
			except Exception as e:
				if LOOP_COUNT==2:
					print("Error:fix_short_names_byTX:", e)
				LOOP_COUNT += 1
				time.sleep(2)
				continue
			else:
				break
		if raw is None:
			continue
		try:
			content = raw.decode('gbk', 'ignore')
			for line in content.split(';'):
				if '=' not in line or 'none_match' in line:
					continue
				fields = line.split('~')
				if len(fields)<3:
					continue
				#v_shXXXXXX="1~简称~code~...
				props = code_dict.get(fields[2])
				if props is not None and len(fields[1])>0:
					props[2] = fields[1]
		except Exception as e:
			print("Parse TX name fail:", e)
		time.sleep(0.3)
	return

def handle_fetched_stk_data_bySina(new_st_list, dicJson):
	#diffObj = dicJson['data']['diff']
	for item in dicJson:
		props = [''] * 26
		#code = props[1]
		#pre_close = props[9]
		#line = array[i][2:]
		#new_st_list.append(line.encode('gbk'))
		if item['symbol'][:2]=='bj':
			continue

		#值为0.00，停牌阶段
		if item['buy']==u'0.000' and item['sell']==u'0.000' and item['open']==u'0.000':
			#print "FFFFFFF", item
			continue
		props[0] = '?'
		props[1] = item['symbol'][2:]
		props[2] = item['name']
		props[3] = item['trade']
		props[4] = item.get('amount', '0')   # 成交额（元），之前是空的
		props[8] = item['volume']            # 成交量（手）
		props[9] = item['settlement']
		props[10] = item['open']
		props[11] = item['high']
		props[12] = item['low']
		props[25] = "2000-01-01"  # 占位，analyze_status 已用 trade_date 参数覆盖
		#if props[1] in ["603014","603118","603843","688588","000407","000851","300018","300131","300353"]:
		#	print item

		#if debug:
		#	print props[1], props[25], type(item['f26'])
		
		#TODO: debug, can remove it
		#if i==11:
		#	if array[i]=='-':
		#		print rank
		#TODO: END
		
		new_st_list.append(props)
	return
	
if __name__ == "__main__":
	pass
