#!/usr/bin/env python
# -*- coding:utf8 -*-
from __future__ import print_function
import sys
import re
import os
import time
import string
import datetime
import platform
import shutil
import getopt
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
import datetime
import threading
import random

from internal.url_dfcf.dc_hangqing import *
from internal.url_dfcf.dc_hq_push import *
from internal.url_163.service_163 import *
from internal.global_var import *
from internal.trade_date import *

TS_FLAG = 1

#通过不同的链接获取信息
URL_TYPE = 2

#分析时间得到ZT时间，上午or下午
# TODO:
def zt_time_analyze(code, chuban, stcsItem):
	timeObj = re.match(r'(\d{2}):(\d{2})', str(chuban))
	if timeObj is None:
		return
	hour = int(timeObj.group(1))
	minute = int(timeObj.group(2))
	#print code, chuban
	if code[:3] in G_LARGE_FLUC:
		if hour<=11:
			stcsItem.s_large_sw_zt += 1
		else:
			stcsItem.s_large_xw_zt += 1
	else:
		if hour<=11:
			stcsItem.s_sw_zt += 1
		else:
			stcsItem.s_xw_zt += 1

def get_price_list(code, price_dict, src='163'):
	if src=='' or src=='163':
		get_price_list_163(code, price_dict)
	elif src=='sina':
		sn_code = sina_code(code)
		#get_price_list(sn_code, price_dict)
	else:
		print("WIP", src)
	return

#如果是YZZT，确定是不是还没有开板的CX
def check_YZ_not_kb(non_kaiban_list, code):
	for item in non_kaiban_list:
		if code==item['securitycode']:
			print("TODO:Need check")
			#print item['securitycode'],item['securityshortname']
			return 1
	return 0

# 判断新股第一天是否YZZT
def check_YZ_new_market(code, stcsItem):
	price_dict = {}
	get_price_list(code, price_dict)
	p_len = len(price_dict)
	if p_len==0:
		#print ("Error: no price", code)
		return 0
	elif p_len>3:
		return -1
	#print(price_dict)
	stcsItem.s_cx_yzzt += 1
	return 1

def searchInList(code, src_list, desc):
	bPreZt = 0
	count = 0
	for item in src_list:
		if item[0]==code:
			#print "Find ", desc, code, item[7], item[8]
			bPreZt = 1
			count = int(item[7])
			break
	return bPreZt, count
	
#type:
# 0: ZT
# 1: DT
#获得之前涨跌停的天数，解析前一天的txt记录的票子信息
#查找当前的代码是否在前一天txt中有记录。
#如果是复牌个股没有前一天的记录，需要通过服务器获取数据
def getPreZDtDays(code, type, preStat):
	bPreZt = 0
	if type==0:
		if code[:3] in G_LARGE_FLUC:
			bPreZt, count = searchInList(code, preStat.lst_large_non_yzcx_yzzt, "yzzt1")
			if bPreZt==0:
				bPreZt, count = searchInList(code, preStat.lst_large_non_yzcx_zt, "zt1")
		else:
			bPreZt, count = searchInList(code, preStat.lst_non_yzcx_yzzt, "yzzt1")
			if bPreZt==0:
				bPreZt, count = searchInList(code, preStat.lst_non_yzcx_zt, "zt1")
	elif type==1:
		if code[:3] in G_LARGE_FLUC:
			bPreZt, count = searchInList(code, preStat.lst_large_yzdt, "yzdt1")
			if bPreZt==0:
				bPreZt, count = searchInList(code, preStat.lst_large_dt, "dt1")
		else:
			bPreZt, count = searchInList(code, preStat.lst_yzdt, "yzdt1")
			if bPreZt==0:
				bPreZt, count = searchInList(code, preStat.lst_dt, "dt1")
	else:
		print ("Invalid type", type, code)
		return -1

	if bPreZt==0:
		count = 0
	return count

#上市日期和交易日大约1年前的时间对比
def verify_one_year_cx(market_date, pre300_date, type, stk_list):
	#propLen = len(props)
	#market_date = props[propLen-1]
	mkDt = datetime.datetime.strptime(market_date, '%Y-%m-%d').date()
	pre300Dt = datetime.datetime.strptime(pre300_date, '%Y-%m-%d').date()
	if (pre300Dt-mkDt).days<=0:
		stk_list[0] = CX_DAYS-50
	else:
		stk_list[0] = CX_DAYS+50
	return

#type:
# 0: ZT
# 1: DT
#复牌STK需要通过服务器获取以前的涨跌停数量
#退市STK，通过名字判断，退市票通过服务器获取以前的涨跌停数量
#其他STK可以通过前一天txt找到涨跌停的天数
def checkZDTInfo(code, name, fpFlag, type, preStat):
	if fpFlag==1:
		#print "FuPai YZZT", code, name.encode('gbk')
		bGetDays = 1
		return bGetDays, -1
	elif TS_FLAG==1:
		if name[:2]==u'退市':
			#print code, name.encode('gbk'), "ZT"
			count = -1
		elif name[-1:]==u'退':
			#print code, name.encode('gbk'), "ZT"
			count = -1
		else:
			count = getPreZDtDays(code, type, preStat)
	else:
		count = getPreZDtDays(code, type, preStat)
	return 0,count

def query_stk_dfcf(index, qryArgs, pageNum, qLock, st, sr, ps):
	pageStr = index*pageNum + 1
	pageEnd = pageStr + pageNum - 1
	
	debug = 0
	if debug==1:
		qLock.acquire()
		print(index, pageNum, pageStr, pageEnd)
		qLock.release()

	curpage = pageStr
	for curpage in range(int(pageStr), int(pageEnd)+1):
		if URL_TYPE==1:
			bnext = get_each_page_data1(qryArgs, curpage, st, sr, ps)
		elif URL_TYPE==2:
			bnext = get_each_page_push_data1(qryArgs, curpage, st, sr, ps)
		else:
			break
		if bnext==0:
			break
		time.sleep(0.5)
	#print("query_stk dfcf quit", index);
	return
	
#sort mode：
#'A' stock code
#'B' 股价
#'C' 涨幅
def get_stk_code_by_dfcf(new_st_list, st='C', sr=-1, ps=80):
	curpage = 1
	#items_list = []
	totalpage = -1
	if URL_TYPE==1:
		totalpage = get_stk_max_page(0, st, sr, ps)
	elif URL_TYPE==2:
		totalpage = get_stk_push_max_page(0, st, sr, ps)

	if totalpage==-1:
		return totalpage
	print("Max Page", totalpage)
	
	thrdNum = 4
	pageNum = totalpage/thrdNum + 1
	threadIdx = 0
	threads = []
	qryThread = [[] for i in range(thrdNum)]
	lock = threading.Lock()

	#print "lll=", len(qryThread[0]),len(qryThread[1])
	threadIdx = 0
	for threadIdx in range(len(qryThread)):
		qryArgs = qryThread[threadIdx]
		t = threading.Thread(target=query_stk_dfcf, args=(threadIdx, qryArgs, pageNum, lock, st, sr, ps))
		threads.append(t)

	for item in threads:
		item.start()
	for item in threads:
		item.join()
	
	threadIdx = 0
	# 去重: 4线程并发翻页时东财排序字段实时变化, 页间可能重复
	seen_codes = set()
	for threadIdx in range(len(qryThread)):
		if qryThread[threadIdx] == []:
			print ("Warning: Empty data")
			exit(0)
		for item in qryThread[threadIdx]:
			# line 格式: "rank,code,name,...", props[1]=code
			code = item.split(',')[1] if ',' in item else item
			if code in seen_codes:
				continue
			seen_codes.add(code)
			new_st_list.append(item)
	'''
	while 1:
		bnext = get_each_page_data1(new_st_list, curpage, st, sr, ps)
		exit(0)
		if bnext==0:
			break
		elif bnext==-1:
			continue
		curpage += 1
	#for item in items_list:
	#	new_st_list.append(item[0:6])
	'''
	return 0

def query_stk_sina(index, qryArgs, pageStr, pageEnd, numPerPage, sortVal, upDown, qLock):
	debug = 0
	if debug==1:
		qLock.acquire()
		print(index, pageNum, pageStr, pageEnd)
		qLock.release()

	curpage = pageStr
	for curpage in range(int(pageStr), int(pageEnd)+1):
		time.sleep(random.uniform(2.0, 3.5))
		bnext, dicJson = fetch_each_page_data_bySina(curpage, numPerPage, sortVal, upDown)
		if bnext==0:
			break
		handle_fetched_stk_data_bySina(qryArgs, dicJson)
		#if curpage==10:
		#	break
	#if index>=0:
	#	print(index, qryArgs)
	#print("query_stk sina quit", index);
	return

#src: 指定网站源，目前sina
def get_all_stock_data_list(new_st_list, src='sina'):
	totalStk = 0
	numPerPage = 80
	maxPageNum = 0

	if src=='sina':
		totalStk = get_stk_total_num_bySina()
		numPerPage = 80
		# 双斜杠不是注释，实现达到向上取整目的
		maxPageNum = (totalStk + numPerPage - 1) // numPerPage
	else:
		print("Unknown source:'%s'" % (src))
	if totalStk == -1:
		exit(1)

	thrdNum = 1
	#每个线程查询页的数量，例如总共36，4个线程就是9；37/38/39，4个都是9
	thrdPageNum = maxPageNum / thrdNum
	threadIdx = 0
	threads = []
	qryThread = [[] for i in range(thrdNum)]
	lock = threading.Lock()

	#print("Get Page Info ", maxPageNum, thrdPageNum)
	st = sr = ps = 0
	'''
	qryArgs作为参数传入，线程将查询的结果作为list放到 qryArgs中
	计算每个线程起始页号，结束页号，页号从1开始，
	通过任务平衡模式，每个任务最多多1个页面，假如
	总数12，4个线程分别查询: [1-3], [4-6], [7-9], [10-12]，每个都是3页面
	总数13，4个线程分别查询: [1-4], [5-7], [8-10], [11-13]，第1个是4页面，其余是3
	总数14，4个线程分别查询: [1-4], [5-8], [9-11], [12-14]，第1、2是4页面，其余是3
	'''
	threadIdx = 0
	headPage = tailPage = 1
	for threadIdx in range(len(qryThread)):
		qryArgs = qryThread[threadIdx]
		tailPage = headPage + (thrdPageNum-1)
		#有余数，从第[0]个线程开始多加1个页
		if maxPageNum%thrdNum > threadIdx:
			tailPage += 1
		t = threading.Thread(target=query_stk_sina, args=(threadIdx, qryArgs, headPage, tailPage, numPerPage, 'symbol', 1, lock))
		#从结束页面的下一个作为新的起始页面
		headPage = tailPage + 1
		threads.append(t)

	for item in threads:
		item.start()
	for item in threads:
		item.join()
	
	threadIdx = 0
	for threadIdx in range(len(qryThread)):
		if qryThread[threadIdx] == []:
			print(f"Warning: thread {threadIdx} Empty data, skipping")
			continue
		new_st_list.extend(qryThread[threadIdx])

	if len(new_st_list) == 0:
		print("Error: get_all_stock_data_list got no data from any thread")
		return

	#名称修正：新浪接口对部分股票返回注册全称，用腾讯简称替换
	fix_short_names_byTX(new_st_list)
	return

if __name__=="__main__":
	print("Realtime Common Interface")
	
