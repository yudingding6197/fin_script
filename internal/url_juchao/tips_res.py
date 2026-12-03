#!/usr/bin/env python
# -*- coding:gbk -*-
from __future__ import print_function
import sys
import re
import os
try:
    import urllib
    import urllib2
except ImportError:
    import urllib.parse as _up
    import urllib.request as _ur_req
    import urllib.error as _ur_err
    class _urllib_shim:
        urlencode = staticmethod(_up.urlencode)
        quote = staticmethod(_up.quote)
        unquote = staticmethod(_up.unquote)
        HTTPError = _ur_err.HTTPError
    urllib = _urllib_shim()
    class _RespShim:
        def __init__(self, resp): self._r = resp
        def info(self): return self._r.info()
        def __getattr__(self, n): return getattr(self._r, n)
    def _urlopen(*a, **kw):
        return _RespShim(_ur_req.urlopen(*a, **kw))
    class _urllib2_shim:
        urlopen = staticmethod(_urlopen)
        Request = staticmethod(_ur_req.Request)
        HTTPError = _ur_err.HTTPError
        URLError = _ur_err.URLError
    urllib2 = _urllib2_shim()
import json
import zlib

#from global_var import g_shcd
#from global_var import g_szcd

'''
#
{u'obModtime0111': 1595424980000L, 
u'obIsvalid0111': u'1', 
u'obRectime0111': 1595424980000L, 
u'f010v0111': u'Delisting Risk Warning Removal Announcement/Delisting Risk Warning Removal/Risk Warning', 
u'obSeqId': 6115954884L, 
u'lastMtime': 1595424984000L, 
u'obSeccode0111': u'000611', 
u'f004v0111': u'\u505c\u724c1\u5929', 
u'f001d0111': 1595467800000L, 
u'f006v0111': u'A\u80a1', 
u'f002d0111': 1595554200000L, 
u'tradeType': None, 
u'f005v0111': u'\u64a4\u9500\u9000\u5e02\u98ce\u9669\u8b66\u793a\u516c\u544a', 
u'f009v0111': u'Trading Suspension for 1 Day', u'obMemo0111': None, 
u'obSecname0111': u'*ST\u5929\u9996', 
u'f007v0111': u'001001', 
u'obObjectId': 1001126068
}
{
"date":"2020-07-24",
"error":null,
"szshSRTbTrade0111":
	{
	"suspensionTbTrades":[
		{"f001d0111":1595554200000,"obSeccode0111":"002473","obSecname0111":"ʥ","f002d0111":1595813400000,"f004v0111":"ͣ1","f005v0111":"ʵվʾ","obMemo0111":null,"obRectime0111":1595513775000,"obModtime0111":1595513775000,"obIsvalid0111":"1","obObjectId":1002380879,"f006v0111":"A","f007v0111":"001001","obSeqId":6123826506,"f009v0111":"Trading Suspension for 1 Day","f010v0111":"Risk Warning","lastMtime":1595513778000,"tradeType":null},
		{"f001d0111":1595554201000,"obSeccode0111":"300853","obSecname0111":"N","f002d0111":1595556002000,"f004v0111":null,"f005v0111":"ʱͣ","obMemo0111":null,"obRectime0111":1595555057000,"obModtime0111":1595555057000,"obIsvalid0111":"1","obObjectId":1002792209,"f006v0111":"A","f007v0111":"001001","obSeqId":6127218036,"f009v0111":null,"f010v0111":null,"lastMtime":1595555062000,"tradeType":null},
	"resumptionTbTrades":[
		{
		"f001d0111":1595467800000,
		"obSeccode0111":"000611",
		"obSecname0111":"*ST",
		"f002d0111":1595554200000,
		"f004v0111":"ͣ1",
		"f005v0111":"зվʾ",
		"obMemo0111":null,
		"obRectime0111":1595424980000,
		"obModtime0111":1595424980000,
		"obIsvalid0111":"1",
		"obObjectId":1001126068,
		"f006v0111":"A",
		"f007v0111":"001001",
		"obSeqId":6115954884,
		"f009v0111":"Trading Suspension for 1 Day",
		"f010v0111":"Delisting Risk Warning Removal Announcement/Delisting Risk Warning Removal/Risk Warning",
		"lastMtime":1595424984000,
		"tradeType":null
		}
		],
	"keepSuspensionTbTrades":null
	},
'''
jc_headers = {
'Host': 'www.cninfo.com.cn',
'Content-Length': 0,
'Accept': 'application/json, text/plain, */*',
'Accept-Encoding': 'gzip, deflate',
'Origin': 'http://www.cninfo.com.cn',
'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/60.0.3112.101 Safari/537.36',
'Referer': 'http://www.cninfo.com.cn/new/commonUrl?url=disclosure/tradingTips',
'Accept-Language': 'zh-CN,zh;q=0.8',
'Cookie': 'JSESSIONID=B9E1E85A37F271B92760CF1FCD7ED182; _sp_ses.2141=*; \
UC-JSESSIONID=340076282D503D578A949A08D2C2E1E4; \
_sp_id.2141=e928beb2-1d59-40f9-92d7-b8405ba01a70.1555939861.43.1596898781.1596870082.83e1d89f-5881-4648-a7f9-47e7150b6197',
}
def get_trade_tips(curdate):
	url = "http://www.cninfo.com.cn/new/information/memoQuery?queryDate="
	urlall = url + curdate
	dict = {}
	data = urllib.urlencode(dict)
	if isinstance(data, str):
		data = data.encode('utf-8')

	LOOP_COUNT = 0
	res_data=None
	#print('get_trade_tips', urlall)
	#POST
	while LOOP_COUNT<3:
		try:
			req = urllib2.Request(urlall, data, headers=jc_headers)
			res_data = urllib2.urlopen(req)
		except Exception as e:
			if LOOP_COUNT == 2:
				print("Error", sys._getframe().f_code.co_name, type(e).__name__, e)
			LOOP_COUNT = LOOP_COUNT+1
		else:
			break
	if res_data is None:
		return None

	content = res_data._r.read()
	respInfo = res_data.info()
	if( ("Content-Encoding" in respInfo) and (respInfo['Content-Encoding'] == "gzip")):
		#print "Content compressed"
		content = zlib.decompress(content, 16+zlib.MAX_WBITS)
		content = content.decode('utf-8', errors='replace')
	#print content
	return content

jc_tfp_headers = {
'Host': 'www.cninfo.com.cn',
'Content-Length': 0,
'Accept': 'application/json, text/plain, */*',
'Accept-Encoding': 'gzip, deflate',
'Origin': 'http://www.cninfo.com.cn',
'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/60.0.3112.101 Safari/537.36',
'Referer': 'http://www.cninfo.com.cn/new/commonUrl?url=disclosure/tradingTips',
'Accept-Language': 'zh-CN,zh;q=0.8',
'Cookie': 'JSESSIONID=CD404DC90F006BFD36D176D9DCBF0816; _sp_ses.2141=*;\
 _sp_id.2141=0f67e811-5fd8-439a-90ed-6ad30ab84d28.1623653028.9.1627615498.1627610987.e12823e3-b8e4-4d7a-aedf-023ff7368bd2',
}

def get_tingfupai_res(curdate):
	url = "http://www.cninfo.com.cn/new/information/getSuspensionResumptions?queryDate="
	urlall = url + curdate
	dict = {}
	data = urllib.urlencode(dict)
	if isinstance(data, str):
		data = data.encode('utf-8')

	LOOP_COUNT = 0
	res_data=None
	#print('tingfup', urlall)
	#POST
	while LOOP_COUNT<3:
		try:
			req = urllib2.Request(urlall, data, headers=jc_tfp_headers)
			res_data = urllib2.urlopen(req)
		except Exception as e:
			if LOOP_COUNT==2:
				import traceback
				print("Error", sys._getframe().f_code.co_name, type(e).__name__, e)
				traceback.print_exc()
			LOOP_COUNT = LOOP_COUNT+1
		else:
			break
	#⣺żȻjuchaoվ޷
	if res_data is None:
		return None
	content = res_data._r.read()
	respInfo = res_data.info()
	if( ("Content-Encoding" in respInfo) and (respInfo['Content-Encoding'] == "gzip")):
		#print "Content compressed"
		content = zlib.decompress(content, 16+zlib.MAX_WBITS)
	if isinstance(content, bytes):
		content = content.decode('utf-8', errors='replace')
	#print "CONTTTT", content
	return content

if __name__=="__main__":
	plen=len(sys.argv)
	if plen<=1:
		td = '2020-08-16'
	else:
		td = sys.argv[1]
	print("tradate", td)
	
	cnt = get_trade_tips(td)
	print(cnt)
	dict = json.loads(cnt)
	print(dict['clusterSRTbTrade0112']['queryDate'])
	print(dict['clusterSRTbTrade0112']['srTbTrade0112s'])
	
	#file = open("_test.log", 'w')
	#json.dump(dict['clusterSRTbTrade0112']['srTbTrade0112s'], file)
	#file.close()
