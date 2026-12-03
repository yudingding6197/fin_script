#!/usr/bin/env python
# -*- coding:utf8 -*-
from __future__ import print_function
import sys
import json
import re
import time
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
from bs4 import BeautifulSoup
from bs4 import element

#对数据解析
def parse_price_list(priceListPage, price_dict):
	#soup = BeautifulSoup(content, 'lxml', from_encoding='utf8')
	soup = BeautifulSoup(priceListPage, 'lxml')
	#print(soup.prettify())
	for item in soup.table.children:
		if type(item)!=element.Tag:
			continue
		if item.name!='tr':
			continue;
		index=0
		for tdObj in item.children:
			if type(tdObj)==element.NavigableString:
				continue
			if index==0:
				key = tdObj.string
			elif index==1:
				#超过1000的时候，用','分割，去掉','
				vol = tdObj.string.replace(',','')
				value = int(vol)
			else:
				break
			index += 1
		#print (key, value)
		price_dict[key] = value
	#print(soup.table)
	return
	
def get_price_list_163(code, price_dict, sort='PRICE', order=-1):
	urlfmt = "http://quotes.money.163.com/service/fenjia_table.html?symbol=%s&sort=%s&order=%d"
	url = urlfmt %(code, sort, order)
	#print ("fenjiabiao=",url)
	# TODO: 临时忽略
	price_dict[1]=2
	price_dict[2]=2	
	return

	priceListPage = None
	LOOP_COUNT=0
	while LOOP_COUNT<3:
		try:
			priceListPage = urllib2.urlopen(url).read()
		except:
			LOOP_COUNT += 1
			continue
		else:
			break
	if priceListPage is None:
		print("Get 163 price list fail", url)
		return
	parse_price_list(priceListPage, price_dict)
	#print(price_dict)
	return

def fetch_kday_page(url):  #获取页面数据
	req=urllib2.Request(url,headers={
		'Connection': 'Keep-Alive',
		'Accept': 'text/html, application/xhtml+xml, */*',
		'Accept-Language':'zh-CN,zh;q=0.8',
		'User-Agent': 'Mozilla/5.0 (Windows NT 6.3; WOW64; Trident/7.0; rv:11.0) like Gecko'
	})
	LOOP_COUNT = 0
	opener = None
	while LOOP_COUNT<3:
		try:
			opener=urllib2.urlopen(req)
		except:
			LOOP_COUNT += 1
			time.sleep(1)
		else:
			break
	if opener is None:
		return ''
	
	content = opener._r.read()
	respInfo = opener.info()
	if( ("Content-Encoding" in respInfo) and (respInfo['Content-Encoding'] == "gzip")):
		#print "Content compressed"
		content = zlib.decompress(content, 16+zlib.MAX_WBITS);
		content = content.decode('utf-8', errors='replace')
	return content

def get_index_history_byNetease(index_temp):
	"""
	:param index_temp: for example, 'sh000001' 上证指数
	:return:
	"""
	index_type=index_temp[0:2]
	index_id=index_temp[2:]
	if index_type=='sh':
		index_id='0'+index_id
	if index_type=="sz":
		index_id='1'+index_id
	#url='http://quotes.money.163.com/service/chddata.html?code=%s&start=19900101&
	#end=%s&fields=TCLOSE;HIGH;LOW;TOPEN;LCLOSE;CHG;PCHG;VOTURNOVER;VATURNOVER'%(index_id,time.strftime("%Y%m%d"))
	url='http://quotes.money.163.com/service/chddata.html?code=%s'%(index_id)
	#print('netease', url)

	page=fetch_kday_page(url)#.decode('gb2312')

	if page=='':
		return -1
	with open("./internal/db/"+index_temp+".csv", "wb") as code:     
		code.write(page)
	#page.to_csv('_a.csv')
	return 0

def get_index_history_byNetease_js(location, index_temp):
	"""
	:param index_temp: for example, 'sh000001' 上证指数
	:return:
	"""
	index_type=index_temp[0:2]
	index_id=index_temp[2:]
	if index_type=='sh':
		index_id='0'+index_id
	if index_type=="sz":
		index_id='1'+index_id
	#url='http://quotes.money.163.com/service/chddata.html?code=%s&start=19900101&
	#end=%s&fields=TCLOSE;HIGH;LOW;TOPEN;LCLOSE;CHG;PCHG;VOTURNOVER;VATURNOVER'%(index_id,time.strftime("%Y%m%d"))
	url='http://img1.money.126.net/data/hs/kline/day/times/%s.json'%(index_id)
	#print('netease js', url)

	page=fetch_kday_page(url)#.decode('gb2312')
	#print "pp", type(page)
	if page=='':
		return -1

	#print page
	#json.dumps(page.encode('gbk'))
	
	file = open(location, "w", encoding='utf-8')
	json.dump(page, file, ensure_ascii=False)
	file.close()
	
	#with open("./internal/db/"+index_temp+"_json.txt", "wb") as code:     
	#	code.write(page)
	#page.to_csv('_a.csv')
	return 0


def fetch_kday_page2(url):  #获取页面数据
	req=urllib2.Request(url,headers={
		'Connection': 'Keep-Alive',
		'Accept': 'text/html, application/xhtml+xml, */*',
		'Accept-Language':'zh-CN,zh;q=0.8',
		'User-Agent': 'Mozilla/5.0 (Windows NT 6.3; WOW64; Trident/7.0; rv:11.0) like Gecko'
	})
	LOOP_COUNT = 0
	opener = None
	while LOOP_COUNT<3:
		try:
			opener=urllib2.urlopen(req)
		except:
			LOOP_COUNT += 1
			time.sleep(1)
		else:
			break
	if opener is None:
		return ''

	content = opener._r.read()
	respInfo = opener.info()
	if( ("Content-Encoding" in respInfo) and (respInfo['Content-Encoding'] == "gzip")):
		#print "Content compressed"
		content = zlib.decompress(content, 16+zlib.MAX_WBITS);
		content = content.decode('utf-8', errors='replace')
	return content

#获取所有交易日期
# 获取数据链接地址： http://quotes.money.163.com/service/chddata.html?code=0000001
def get_index_history_byNetease_js2(location, index_temp, st_dt=''):
	"""
	:param index_temp: for example, 'sh000001' 上证指数
	:return:
	"""
	index_type=index_temp[0:2]
	index_id=index_temp[2:]
	if index_type=='sh':
		index_id='0'+index_id
	if index_type=="sz":
		index_id='1'+index_id
	#url='http://quotes.money.163.com/service/chddata.html?code=%s&start=19900101&
	#end=%s&fields=TCLOSE;HIGH;LOW;TOPEN;LCLOSE;CHG;PCHG;VOTURNOVER;VATURNOVER'%(index_id,time.strftime("%Y%m%d"))
	#url='http://img1.money.126.net/data/hs/kline/day/times/%s.json'%(index_id)
	url = 'http://quotes.money.163.com/service/chddata.html?code=0000001'
	#print('netease js2', url, location)

	page=fetch_kday_page2(url)
	#print page[:300]
	#print "pp", type(page)
	if page=='':
		return -1
	#print page
	obj = re.split('\r\n', page)
	objLen = len(obj)
	dtObj = []
	for i in range(1, objLen):
		#print obj[i][:10]
		if obj[i][-5:]!=',None':
			if i==(objLen-1) and obj[i]=='':
				continue
			print("Error in line", i, obj[i])
			exit(-1)
		dtObj.append(obj[i][:10])
	file = open(location,'w')
	json.dump(dtObj, file)
	file.close()
	return 0

if __name__ == "__main__":
	p_dict={}
	get_price_list_163('605108', p_dict)
	pass
