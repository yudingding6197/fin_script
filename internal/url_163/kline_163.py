#!/usr/bin/env python
# -*- coding:utf8 -*-
from __future__ import print_function
import sys
import json
import re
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
import zlib
#sys.path.append('.')
from internal.format_parse import *

def get_kday_163(code, year):
	urlfmt = "http://img1.money.126.net/data/hs/kline/day/history/%s/%s.json"
	ret, code_wy = parseCode(code, 'wy')
	if ret==-1:
		print("Invalid code", code)
		return None
	url = urlfmt %(year, code_wy)
	#print ("163 kday=",url)

	res_data = None
	LOOP_COUNT=0
	while LOOP_COUNT<3:
		try:
			res_data = urllib2.urlopen(url)
		except:
			LOOP_COUNT += 1
			continue
		else:
			break
	if res_data is None:
		return None

	content = res_data._r.read()
	respInfo = res_data.info()
	if( ("Content-Encoding" in respInfo) and (respInfo['Content-Encoding'] == "gzip")):
		#print "Content compressed"
		content = zlib.decompress(content, 16+zlib.MAX_WBITS);
	#print content.decode('utf8')
	
	#parse_price_list(priceListPage, price_dict)
	#print(price_dict)
	#print "c",content[:32]
	return content

if __name__ == "__main__":
	get_kday_163('000029', '2019')
	pass
