#!/usr/bin/env python
# -*- coding:utf8 -*-
from __future__ import print_function
import os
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
from internal.realtime_obj import *
from internal.trade_date import *

'''
lst_non_yzcx_yzzt		lst_non_yzcx_zt		lst_non_yzcx_zthl
lst_yzdt				lst_dt				lst_dtft
'''

def get_zt_data(stcsItem, zt_dict):
	for i in stcsItem.lst_non_yzcx_yzzt:
		zt_dict[i[0]] = [i[1], i[7], 'YZZT', '']
		#print "lst_non_yzcx_yzzt", i[0], i[1], i
	for i in stcsItem.lst_non_yzcx_zt:
		zt_dict[i[0]] = [i[1], i[7], ' ZT ', '']
		#print "lst_non_yzcx_zt", i[0], i[1], i
	for i in stcsItem.lst_large_non_yzcx_yzzt:
		zt_dict[i[0]] = [i[1], i[7], 'CZL_YZZT', '']
		#print "lst_non_yzcx_yzzt", i[0], i[1], i
	for i in stcsItem.lst_large_non_yzcx_zt:
		zt_dict[i[0]] = [i[1], i[7], 'CZL_ZT', '']
		#print "lst_non_yzcx_zt", i[0], i[1], i

def get_dt_data(stcsItem, dt_dict):
	for i in stcsItem.lst_yzdt:
		dt_dict[i[0]] = [i[1], i[7], 'YZDT', '']
		#print "lst_non_yzdt", i[0], i[1]
	for i in stcsItem.lst_dt:
		dt_dict[i[0]] = [i[1], i[7], ' DT ', '']
		#print "lst_non_dt", i[0], i[1]
	for i in stcsItem.lst_large_yzdt:
		dt_dict[i[0]] = [i[1], i[7], 'CZL_YZDT', '']
		#print "lst_non_yzdt", i[0], i[1]
	for i in stcsItem.lst_large_dt:
		dt_dict[i[0]] = [i[1], i[7], 'CZL_DT', '']
		#print "lst_non_dt", i[0], i[1]

def compare_qiangruo(todayItem, ysdayItem, q_dict, r_dict, flag=''):
	y_zt_dict = {}
	y_dt_dict = {}
	t_zt_dict = {}
	t_dt_dict = {}
	
	get_zt_data(ysdayItem, y_zt_dict)
	get_dt_data(todayItem, t_dt_dict)
	#print json.dumps(y_zt_dict, ensure_ascii=False)
	#print ""
	#print json.dumps(t_dt_dict, ensure_ascii=False)

	#print("===== today ZT, ytoday DT=====")
	get_zt_data(todayItem, t_zt_dict)
	get_dt_data(ysdayItem, y_dt_dict)
	
	#print(todayItem.s_date)
	#for k in t_zt_dict.keys(): print k
	#print("=====DT\n")
	#for k in y_dt_dict.keys(): print k
	#for k in t_dt_dict.keys(): print k
	
	for i in t_dt_dict.keys():
		#print("code:", i)
		if i in y_zt_dict.keys():
			if flag=='' or flag=='R':
				r_dict[i] = y_zt_dict[i]
				r_dict[i][2] = y_zt_dict[i][2] + '-' + t_dt_dict[i][2]
				#print("ZRZT, JRDT RRRRR", i, r_dict[i])
	#还有开板的CX
	#r_dict[i] = 
	
	#print("R_Dic",r_dict)
	for i in t_zt_dict.keys():
		#print("code:", i)
		if i in y_dt_dict.keys():
			if flag=='' or flag=='Q':
				q_dict[i] = y_dt_dict[i]
				q_dict[i][2] = y_dt_dict[i][2] + '-' + t_zt_dict[i][2]
				#print("ZRDT, JRZT QQQQQ", i)
	#print("Q_Dic",q_dict)
	
	
#Main
if __name__=='__main__':
	pass
