# -*- coding:utf-8 -*-
"""统一的 Python 2→3 shim 模块，所有脚本只需要 import 这一个"""

import sys, io, urllib.request, urllib.error, urllib.parse, zlib

# === unicode shim ===
try:
    unicode
except NameError:
    unicode = str

# === StringIO shim ===
try:
    import StringIO as _StringIO
except ImportError:
    from io import StringIO as _StringIO
StringIO = _StringIO

# === ConfigParser shim ===
try:
    import ConfigParser as _ConfigParser
except ImportError:
    import configparser as _ConfigParser
ConfigParser = _ConfigParser

# === urllib2 shim ===
class _RespShim:
    """模拟 urllib2 的 HTTPResponse 行为"""
    def __init__(self, urlopen_resp, original_url=None):
        self._r = urlopen_resp  # 原始 HTTPResponse (bytes 流)
        self._url = original_url or getattr(urlopen_resp, 'url', '')
        self._headers = dict(getattr(urlopen_resp, 'headers', {}) or {})
    
    def read(self, amt=-1):
        """返回 str（Python 2 兼容）"""
        raw = self._r.read(amt) if hasattr(self._r, 'read') else b''
        if isinstance(raw, bytes):
            # 尝试从 headers 取编码
            enc = self._headers.get('Content-Encoding', '')
            if enc == 'gzip':
                raw = zlib.decompress(raw, 16 + zlib.MAX_WBITS)
            # 尝试 utf-8 解码，失败再试 gbk
            for e in ('utf-8', 'gbk', 'gb2312'):
                try:
                    return raw.decode(e)
                except (UnicodeDecodeError, LookupError):
                    continue
            return raw.decode('utf-8', errors='replace')
        return raw
    
    def info(self):
        return self._headers
    
    def close(self):
        if hasattr(self._r, 'close'):
            self._r.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()

class _Urllib2Shim:
    @staticmethod
    def Request(url, data=None, headers=None, **kw):
        if isinstance(data, str):
            data = data.encode('utf-8')
        return urllib.request.Request(url, data=data, headers=headers or {}, **kw)
    
    @staticmethod
    def urlopen(url, timeout=None, data=None):
        if isinstance(url, urllib.request.Request):
            return _RespShim(urllib.request.urlopen(url, timeout=timeout))
        else:
            kw = {}
            if timeout:
                kw['timeout'] = timeout
            return _RespShim(urllib.request.urlopen(url, data=data, **kw))
    
    @staticmethod
    def build_opener(*args):
        return urllib.request.build_opener(*args)
    
    @staticmethod
    def install_opener(opener):
        urllib.request.install_opener(opener)
    
    HTTPError = urllib.error.HTTPError
    URLError = urllib.error.URLError

urllib2 = _Urllib2Shim()

# === urllib shim ===
class _UrllibShim:
    urlencode = staticmethod(urllib.parse.urlencode)
    quote = staticmethod(urllib.parse.quote)
    unquote = staticmethod(urllib.parse.unquote)
    HTTPError = urllib.error.HTTPError
    URLError = urllib.error.URLError
urllib = _UrllibShim()

# === httplib2 shim ===
class _HttpLib2Shim:
    class Http:
        def request(self, uri, method='GET', body=None, headers=None):
            headers = headers or {}
            req = urllib.request.Request(uri, data=body, headers=headers, method=method)
            try:
                resp = urllib.request.urlopen(req, timeout=30)
                # 模拟 httplib2 返回 (headers_dict, content_bytes)
                h = {}
                for k in resp.headers.keys():
                    h[k] = resp.headers[k]
                return h, resp.read()
            except urllib.error.HTTPError as e:
                h = {}
                if hasattr(e, 'headers') and e.headers:
                    for k in e.headers.keys():
                        h[k] = e.headers[k]
                content = e.read() if hasattr(e, 'read') else b''
                return h, content

try:
    import httplib2 as _httplib2_orig
except ImportError:
    httplib2 = _HttpLib2Shim()

# === 关键！把假模块注册到 sys.modules ===
# 这样任何后续的 `import urllib2` 都会命中这里，而不是去找不存在的文件
for _mod_name, _mod_obj in [
    ('urllib2', urllib2),
    ('urllib', urllib),
    ('ConfigParser', ConfigParser),
    ('httplib2', httplib2),
    ('StringIO', StringIO),
]:
    if _mod_name not in sys.modules:
        sys.modules[_mod_name] = _mod_obj

print('[internal._py2shims] Python 2→3 shims loaded: urllib2, urllib, httplib2, StringIO, ConfigParser, unicode')
