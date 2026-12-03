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

from internal.url_163.service_163 import *

DB_PATH = './internal/db'

def update_latest_trade(latest_day):
	if latest_day=='':
		print("Invalid day", latest_day)
		return -1
	#print(latest_day)
	
	filenm = 'sh000001'
	if not os.path.exists(DB_PATH):
		os.mikedirs(DB_PATH)
		return get_index_history_byNetease(filenm)

	location = DB_PATH + '/' + filenm + '.csv'
	if not os.path.isfile(location):
		return get_index_history_byNetease(filenm)

	fl = open(location, 'r')
	line = fl.readline()
	line = fl.readline()
	file_day = line.split(',')[0]
	print("_____ upd_trd", file_day,latest_day)

	if latest_day != file_day:
		return get_index_history_byNetease(filenm)
	#else:
	#	print("Already the latest")
	return 0
		
'''
if __name__=='__main__':
	latest_day = get_lastday()
	print(latest_day)
	
	filenm = 'sh000001'
	if not os.path.exists(DB_PATH):
		os.mikedirs(DB_PATH)
		get_index_history_byNetease(filenm)
		exit()

	location = DB_PATH + '/' + filenm + '.csv'
	fl = open(location, 'r')
	lines = fl.readlines(5)
	file_day = lines[1].split(',')[0]
	print(file_day)
	
	if latest_day != file_day:
		get_index_history_byNetease(filenm)
'''
