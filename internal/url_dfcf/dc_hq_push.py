#!/usr/bin/env python
# -*- coding=utf-8 -*-
from __future__ import print_function
import sys
import os
import re
import datetime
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
import json
import zlib
import time

urlall = ""
send_headers = {
 'Host':'nufm.dfcfw.com',
 'User-Agent':'User-Agent: Mozilla/5.0 (Windows NT 6.3; WOW64; rv:53.0) Gecko/20100101 Firefox/53.0',
 'Accept':'*/*',
 'Accept-Language':'zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3',
 'DNT':'1',
 'Connection':'keep-alive'
}

send_push_headers = {
	'Host': '85.push2.eastmoney.com',
	'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/60.0.3112.101 Safari/537.36',
	'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
	'DNT': 1,
	'Accept-Encoding': 'gzip, deflate',
	'Accept-Language': 'zh-CN,zh;q=0.8'
}

def get_stk_push_max_page(curpage, st='A', sr=-1, ps=80):
	link = "http://push2.eastmoney.com/api/qt/clist/get?"
	key1 = "cb=%s&pn=%d&pz=%d&po=%d&fs=m:0+t:6,m:0+t:13,m:0+t:80,m:1+t:2,m:1+t:23&fields=%s&_=1605696197667"
	urlfmt = link + key1
	jq = 'jQuery112402337896881202678_1605696197666'
	fileds = 'f1,f2,f3'
	send_headers = {
	'Host': 'push2.eastmoney.com',
	'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/60.0.3112.101 Safari/537.36',
	#'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) Gecko/20100101 Firefox/144.0',
	'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
	'DNT': 1,
	'Accept-Encoding': 'gzip, deflate',
	'Accept-Language': 'zh-CN,zh;q=0.8',
	'Cache-Control': 'max-age=0',
	'Connection': 'keep-alive',
	'Upgrade-Insecure-Requests': '1',
	# 添加Cookie信息
	#'Cookie': 'qgqp_b_id=2503efb53539739e0f429c1f2172940c; st_nvi=L9ivIzCnC7DDaZ9GgPEYycf7a; nid=0d329536f2c1c13bbc5a8c251ef26f4c; nid_create_time=1760449265379; gvi=MHk2Z5b-oEQMKsP-fesgza3d8; gvi_create_time=1760449265379; mtp=1; ct=aM0MYkxEjRwJbIzX27hlAM-id2ExtkV8Ts4b4HBuzDntmOQrnJPBb1Li9N8ugYOLeIupJqfqMgc4opDeCkJWvQ21W5qneCjn2BWGsHi6ahYYownILNhfbDPxqy8sv7DZIea6FXBLFbRv6LOjtuCMHkmrVF9Ym2feP8lXv-YKi8A; ut=FobyicMgeV49XUj9B_m01U44h6chReWJ-_KXt5RM7c9yX8ghIRMDK43ptCo7Pzh9Pcie2j6q4bwxYXso7Ck--2kVdc4OV3pQYAQ6Ltz4ua5OcxInfn4eP3kJ5uGx8JKgQ2G1GV1Zp7dwFpi6uYxK1zqPVRlz0jmluXsmP3lquHevK7ITDi9zcr7p4oMBiEIAvDABrgh8VGDzcI0Td07cUb3HHXkaBR9H-C3WiCKvwb6cawv1H9Xg3fkABwY0ChejD2Q9asVrx7jiLdWCm2ydoRusSMTVdnNh; pi=6100112247957528%3Byudingding6197%3Bgoutou%3By2zolpxtr%2F%2FkpYQ4k0bYElQB8OzNvOu19WbfSfim7qbRVwnoDP40Sx%2BJKHEMMoxA3dfm2t2JAXjO5eZvabHjgri%2FFHEUY7XocCW6x7nvrBtdhKJUqBxTHihx%2FrVCoRv4kqudb9kR%2FqoFK0wvzVdl6jGk6tLMFt99Aw6GUH6UHMTIUV%2BGKvxn50Ntem5rQxeI8vmTSbK7%3BvZ4RRjyqkORvhx3865EA1N%2BWBqEGpT%2BjsywCxQwh488rxBsf1N4xcak13KNJn%2FUjr%2FrySvG1jIDhRJ2jO2LCWC8WwilIWesK3Ie%2BmNCWQ4TuO6frJGXj3lIv09RWRlho5jr1Np6H5RigEQ1JzcEjzGuYUFbJ6g%3D%3D; uidal=6100112247957528goutou; sid=4725419; vtpst=|; websitepoptg_api_time=1760631305796; fullscreengg=1; fullscreengg2=1; st_si=56772316201127; st_asi=delete; wsc_checkuser_ok=1; st_pvi=16993610300324; st_sp=2025-10-14%2021%3A41%3A12; st_inirUrl=https%3A%2F%2Fpassport2.eastmoney.com%2F; st_sn=5; st_psi=20251017095440642-113200301321-0662309624'
	'Cookie': 'qgqp_b_id=2503efb53539739e0f429c1f2172940c; st_nvi=L9ivIzCnC7DDaZ9GgPEYycf7a; nid=0d329536f2c1c13bbc5a8c251ef26f4c; nid_create_time=1760449265379; gvi=MHk2Z5b-oEQMKsP-fesgza3d8; gvi_create_time=1760449265379; mtp=1; sid=4725419; vtpst=|; fullscreengg=1; fullscreengg2=1; st_si=15437514101073; st_asi=delete; st_pvi=16993610300324; st_sp=2025-10-14%2021%3A41%3A12; st_inirUrl=https%3A%2F%2Fpassport2.eastmoney.com%2F; st_sn=8; st_psi=20251031092821654-113200301321-2673455646'
	}
	LOOP_COUNT = 0
	response = None
	dfcf_url = urlfmt % (jq, ps, 1, 1, fileds)
	print(dfcf_url)
	while LOOP_COUNT<5:
		try:
			req = urllib2.Request(dfcf_url, headers=send_headers)
			response = urllib2.urlopen(req, timeout=5)
		except:
			LOOP_COUNT += 1
			time.sleep(0.5)
			#print("URL request timeout ", dfcf_url)
		else:
			break
	if response is None:
		print("Please check data from DongCai5 at", curpage)
		return -1

	content = response._r.read()
	respInfo = response.info()
	if( ("Content-Encoding" in respInfo) and (respInfo['Content-Encoding'] == "gzip")):
		#print "Content compressed"
		line = zlib.decompress(content, 16+zlib.MAX_WBITS);
		line = line.decode('utf-8', errors='replace')
	else:
		line = content

	#line = line.decode('utf8')
	#print line
	
	obj = re.match(r'(.*)\{"total":(\d+),(.*)', line)
	if obj is None:
		print("11Not find matched content at", curpage)
		return -1

	totalNumber = int(obj.group(2))
	totalpage = totalNumber/ps
	if totalNumber%ps!=0:
		totalpage += 1

	return totalpage

'''
pn: 页数
pz: 
po: 
np: 序号是否存在
fltt=2&invt=2:小数点处理
'''
def get_each_page_push_data1(new_st_list, curpage, st='A', sr=-1, ps=80):
	link = "http://push2.eastmoney.com/api/qt/clist/get?"
	key1 = "cb=%s&pn=%d&pz=%d&po=%d&np=%d&fltt=2&invt=2&fid=%s&fs=%s&fields=%s&_=1605696197667"
	urlfmt = link + key1
	
	jq = 'jQuery11240233789688120261_1605696197666'
	fid = 'f12'
	field1 = 'f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20'
	field2 = 'f21,f23,f24,f25,f26,f22,f11,f62'
	fields = field1 + ',' + field2
	fs = 'm:0+t:6,m:0+t:13,m:0+t:80,m:1+t:2,m:1+t:23'
	pn = curpage
	pz = ps

	send_headers = {
	'Host': 'push2.eastmoney.com',
	'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/60.0.3112.101 Safari/537.36',
	#'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) Gecko/20100101 Firefox/144.0',
	'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
	'Accept-Encoding': 'gzip, deflate, br, zstd',
	'Accept-Language': 'zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2',
	'Connection': 'keep-alive',
	# 添加Cookie信息
	'Cookie': 'ct=aM0MYkxEjRwJbIzX27hlAM-id2ExtkV8Ts4b4HBuzDntmOQrnJPBb1Li9N8ugYOLeIupJqfqMgc4opDeCkJWvQ21W5qneCjn2BWGsHi6ahYYownILNhfbDPxqy8sv7DZIea6FXBLFbRv6LOjtuCMHkmrVF9Ym2feP8lXv-YKi8A; ut=FobyicMgeV49XUj9B_m01U44h6chReWJ-_KXt5RM7c9yX8ghIRMDK43ptCo7Pzh9Pcie2j6q4bwxYXso7Ck--2kVdc4OV3pQYAQ6Ltz4ua5OcxInfn4eP3kJ5uGx8JKgQ2G1GV1Zp7dwFpi6uYxK1zqPVRlz0jmluXsmP3lquHevK7ITDi9zcr7p4oMBiEIAvDABrgh8VGDzcI0Td07cUb3HHXkaBR9H-C3WiCKvwb6cawv1H9Xg3fkABwY0ChejD2Q9asVrx7jiLdWCm2ydoRusSMTVdnNh; sid=4725419'
	#'Cookie': 'qgqp_b_id=b880843742742a7f49a576c11a728230; st_nvi=87e-w8oYaqJ7x6e27GsNye7a5; nid=0ad6accfad522419bfd1e654fa68a91c; nid_create_time=1755509130949; gvi=lduyfvyT0zodjw805yzhD88ac; gvi_create_time=1755509130949; st_si=68975128604512; fullscreengg=1; fullscreengg2=1; st_sn=6; st_psi=20251031101008350-113200301321-7829543169; st_asi=delete; st_pvi=84552216549066; st_sp=2025-08-18%2017%3A25%3A29; st_inirUrl=https%3A%2F%2Fcn.bing.com%2F'
	}
	LOOP_COUNT = 0
	response = None
	dfcf_url = urlfmt % (jq, pn, pz, 0, 1, fid, fs, fields)
	#自定义条件，进行打印调试
	debug = (curpage==1)
	#if debug==1:
	#	print(dfcf_url)
	content = ''
	while LOOP_COUNT<5:
		try:
			req = urllib2.Request(dfcf_url, headers=send_headers)
			response = urllib2.urlopen(req, timeout=5)
			content = response.read()
		except:
			LOOP_COUNT += 1
			time.sleep(0.5)
			#print("URL request timeout ", dfcf_url)
		else:
			break
		time.sleep(0.5)
	if response is None:
		#print(dfcf_url)
		print("Please check data from DongCai6 at", curpage)
		exit(1)

	respInfo = response.info()
	if( ("Content-Encoding" in respInfo) and (respInfo['Content-Encoding'] == "gzip")):
		#print "Content compressed"
		line = zlib.decompress(content, 16+zlib.MAX_WBITS);
		line = line.decode('utf-8', errors='replace')
	else:
		line = content

	dictStr = line[len(jq)+1:-2]
	#if debug==1:
	#	print dictStr

	try:
		dic = json.loads(dictStr)
	except Exception as e:
		print("Invalid data in page", curpage)
		return -1

	if dic['data'] is None:
		return 0

	#line = line.decode('utf8')
	#if debug==1:
	#	print dic['data']['diff'][1]

	'''
	0:?
	1:code
	2:name
	'''
	diffObj = dic['data']['diff']
	for item in diffObj:
		props = [''] * 26
		#code = props[1]
		#pre_close = props[9]
		rt_price = item['f2']
		market_dt = item['f26']

		#print(line)
		#还未上市
		if market_dt=='-':
			continue
		#上市停牌
		if rt_price=='-':
			continue
		#line = array[i][2:]
		#new_st_list.append(line.encode('gbk'))
		props[0] = '?'
		props[1] = item['f12']
		props[2] = item['f14']
		props[3] = item['f2']
		props[8] = item['f5']
		props[9] = item['f18']
		props[10] = item['f17']
		props[11] = item['f15']
		props[12] = item['f16']
		market_dt = "%d" % (item['f26'])
		props[25] = market_dt[:4] + '-' + market_dt[4:6] + '-' + market_dt[6:]

		#if debug:
		#	print props[1], props[25], type(item['f26'])
		
		#TODO: debug, can remove it
		#if i==11:
		#	if array[i]=='-':
		#		print rank
		#TODO: END
		
		new_st_list.append(props)
	return 1


#获取DFCF所有行情数据，目前看起来通过关键选项 'fs' 进行区分
#去掉了一些选项： ut, fltt, invt, fid
# &ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f14&fs=
# 从2021-08-05获取所有的概念板块信息 gainian
def fetch_dfcf_hangqing_data(curpage, dcTp='gnbk_less',
	p_jq='jQuery112402337896881202678_1605696197666',p_po=0, p_pz=500, srvNum=85):
	host = "%d.push2.eastmoney.com"%(srvNum)
	link = "http://%s/api/qt/clist/get?"
	key1 = "cb=%s&pn=%d&pz=%d&po=%d&np=%d&fid=%s&fs=%s&fields=%s"
	urlfmt = link + key1
	LOOP_COUNT = 0
	response = None
	fs = ''
	fileds = ''
	p_fid = ''
	p_np = 1
	#print("dcTp_s", dcTp)
	if dcTp=='gnbk':
		p_fid = 'f14'
		fs = 'm:90+t:3+f:!50'
		fileds  = "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20"
		fileds += ",f21,f23,f24,f25,f26,f22,f33,f11,f62,f128,f136,f115,f152,f124"
		fileds += ",f107,f104,f105,f140,f141,f207,f208,f209,f222"
	elif dcTp=='gnbk_less':
		p_fid = 'f14'
		fs = 'm:90+t:3+f:!50'
		fileds = 'f1,f2,f3,f4,f12,f13,f14'
	else:
		print("Unkown type", dcTp)
		return

	send_push_headers['Host'] = host
	dfcf_url = urlfmt % (host, p_jq, 1, p_pz, p_po, p_np, p_fid, fs, fileds)
	#print(dfcf_url)
	while LOOP_COUNT<3:
		try:
			req = urllib2.Request(dfcf_url, headers=send_push_headers)
			response = urllib2.urlopen(req, timeout=5)
		except:
			LOOP_COUNT += 1
			#print("URL request timeout ", dfcf_url)
		else:
			break
	if response is None:
		print("Please check data from DongCai7 at", curpage)
		return -1

	content = response._r.read()
	respInfo = response.info()
	if( ("Content-Encoding" in respInfo) and (respInfo['Content-Encoding'] == "gzip")):
		#print "Content compressed"
		content = zlib.decompress(content, 16+zlib.MAX_WBITS);
		content = content.decode('utf-8', errors='replace')
	content = content[len(p_jq)+1:-2]
	
	if 1==0:
		file = open("__dbg.txt", "w+")
		file.write(content)
		file.close()
	return content

#cb=jQuery112409533203989887551_1628206833638&secid=90.BK0989&ut=fa5fd1943c7b386f172d6893dbfba10b&
#fields1=f1%2Cf2%2Cf3%2Cf4%2Cf5&fields2=f51%2Cf52%2Cf53%2Cf54%2Cf55%2Cf56%2Cf57%2Cf58%2Cf59%2Cf60%2Cf61&
#klt=101&fqt=0&beg=19900101&end=20220101&_=1628206833799
#获取DFCF概念板块的K线
def fetch_gn_history_kline(pre_id, bk_id, p_jq='jQuery112409533203989887551_1628206833638',
	p_klt=101, p_fqt=0):
	link = "http://push2his.eastmoney.com/api/qt/stock/kline/get?"
	key1 = "cb=%s&secid=%s&fields1=%s&fields2=%s&klt=%d&fqt=%s&beg=%s&end=%s"
	urlfmt = link + key1
	LOOP_COUNT = 0
	response = None
	fs = ''
	fileds = ''
	p_fid = ''
	p_np = 1
	#print("dcTp_s", dcTp)
	p_fid = 'f14'
	
	fields1 = 'f1%2Cf2%2Cf3%2Cf4%2Cf5'
	fields2 = 'f51%2Cf52%2Cf53%2Cf54%2Cf55%2Cf56%2Cf57%2Cf58%2Cf59%2Cf60%2Cf61'
	beg = '19900101'
	p_end = '20220101'

	dfcf_url = urlfmt % (p_jq, pre_id+'.'+bk_id, fields1, fields2, p_klt, p_fqt, beg, p_end)
	#print(dfcf_url)
	while LOOP_COUNT<3:
		try:
			req = urllib2.Request(dfcf_url, headers=send_push_headers)
			response = urllib2.urlopen(req, timeout=5)
		except:
			LOOP_COUNT += 1
			#print("URL request timeout ", dfcf_url)
		else:
			break
	if response is None:
		print("Please check data from DongCai8 at", curpage)
		return -1

	content = response._r.read()
	respInfo = response.info()
	if( ("Content-Encoding" in respInfo) and (respInfo['Content-Encoding'] == "gzip")):
		#print "Content compressed"
		content = zlib.decompress(content, 16+zlib.MAX_WBITS);
		content = content.decode('utf-8', errors='replace')
	content = content[len(p_jq)+1:-2]
	
	if 1==0:
		file = open("__dbg.txt", "w+")
		file.write(content)
		file.close()
	return content
	