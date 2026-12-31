#!/usr/bin/env python
# -*- coding:utf8 -*-
from __future__ import print_function
import os
import io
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
import sys
sys.path.append('.')
from internal.realtime_obj import *
from internal.trade_date import *

REALTM_PRE_FD = "../data/"

def get_rt_props(f, dtObj, verObj, bTrade=False, expected_date=None):
	text = f.read()
	time_matches = list(re.finditer(r"(?m)^TIME: ([^\r\n]+)", text))
	selected = None

	for index, time_match in enumerate(time_matches):
		try:
			dt = datetime.datetime.strptime(time_match.group(1).strip(), "%Y-%m-%d %H:%M")
		except ValueError:
			continue

		if dt.hour < 15 and not bTrade:
			continue

		block_end = time_matches[index + 1].start() if index + 1 < len(time_matches) else len(text)
		block = text[time_match.end():block_end]
		date_match = re.search(r"(?m)^(\d{4}-\d{2}-\d{2})[ \t]*$", block)
		if date_match is None:
			# 老版本(2017/2018)块内无独立日期行, 用 TIME 自身日期验证
			if expected_date is not None and time_match.group(1).strip()[:10] != expected_date:
				continue
		elif expected_date is not None and date_match.group(1) != expected_date:
			continue

		previous_text = text[:time_match.start()].rstrip("\r\n")
		head_line = previous_text.splitlines()[-1] if previous_text else ""
		selected = (time_match, dt, head_line)
		# 盘中模式取最新有效快照块(文件全天追加); 收盘模式保持选第一个>=15点块不变
		if not bTrade:
			break

	if selected is None:
		return -1

	time_match, dt, head_line = selected
	dtObj.append(dt)
	if verObj is not None:
		value = head_line[5:7]
		verObj.append('V1' if value == "##" else value)
	f.seek(time_match.end())
	return 0

#找到显示日期那一行，然后就可以处理统计数据了
def match_rt_date(f):
	line = f.readline()
	while line:
		objs = re.match("(\d+)-(\d+)-(\d+)", line)
		if objs is not None:
			#print "date line", line
			return 0
		line = f.readline()
	return -1
	
def parse_summary_info(f, stcsItem, rt_ver='V1'):
	line = f.readline()
	#这是强制找到匹配的第一行
	'''
	while line:
		objs = re.match(".*ST\((\d+) ZT (\d+) DT\)(.*)", line)
		#print(line, objs)
		if objs is not None:
			break
		line = f.readline()
	'''

	#print("parse_summary_info", line, rt_ver)
	objs = None
	while line:
		objs = re.match(".*ST\((\d+) ZT (\d+) DT\)(.*)", line)
		#print(line, objs)
		if objs is not None:
			break
		
		#判断访问超时导致的错误信息
		if line[:2]=="['":
			pass
		elif line[:4]=="<url":
			pass
		elif line[:6]=="timed ":
			pass
		elif line[:6]=="Check ":
			pass
		elif line.strip()=="":
			pass
		elif re.match(r"^\s*\d+\.\d+\(", line):
			pass
		else:
			print("Error: Get ZT DT fail", line, file=sys.__stderr__)
			return -1
		line = f.readline()
	stcsItem.s_st_yzzt = int(objs.group(1))
	stcsItem.s_st_yzdt = int(objs.group(2))
	
	com_str = objs.group(3)
	#print "l_sum", com_str
	if ':' in com_str and ',' not in com_str.split('===')[0]:
		# 早期版本格式: DTKP:2 YZDT:1 DTDK:2 (冒号式)
		for tname, value in re.findall(r'(\w+):(\d+)', com_str):
			value = int(value)
			if tname[:4]=='DTKP':
				stcsItem.s_open_dt = value
			elif tname[:4]=='YZDT':
				stcsItem.s_yzdt = value
			elif tname[:4]=='DTDK':
				stcsItem.s_open_dt_dk = value
			elif tname[:4]=='DaoT':
				stcsItem.s_dt_daoT = value
		if rt_ver=='V2':
			pass
		return 0
	if rt_ver=='V1':
		objs = com_str.split(',')
		#print(len(objs), objs[0])
	elif rt_ver=='V2':
		part2Obj = com_str.split('===')
		objs = part2Obj[0].split(',')
	for i in range(0, len(objs)):
		items = re.match('[\t ]+(\d+)[\t ]+(.*)', objs[i])
		#print(i, objs[i], items.groups())
		value = int(items.group(1))
		tname = items.group(2)
		#print "ggget", value, tname
		if tname[:4]=='DTKP':
			stcsItem.s_open_dt = value
		elif tname[:4]=='YZDT':
			stcsItem.s_yzdt = value
		elif tname[:4]=='DTDK':
			stcsItem.s_open_dt_dk = value
		elif tname[:4]=='DaoT':
			stcsItem.s_dt_daoT = value
		else:
			print("Warning: ======== unknown", items.groups());
	if rt_ver=='V2':
		for i in range(0, len(objs)):
			items = re.match('[\t ]+(\d+)[\t ]+(.*)', objs[i])
			#print(i, objs[i], items.groups())
			value = int(items.group(1))
			tname = items.group(2)
			#print "ggget", value, tname
			if tname[:4]=='DTKP':
				stcsItem.s_large_open_dt = value
			elif tname[:4]=='YZDT':
				stcsItem.s_large_yzdt = value
			elif tname[:4]=='DTDK':
				stcsItem.s_large_open_dt_dk = value
			elif tname[:4]=='DaoT':
				stcsItem.s_large_dt_daoT = value
			else:
				print("Warning: ======== unknown", items.groups());
	
	line = f.readline()
	while line:
		objs = re.match(".*(\d+)\-ZT[\t ]+(\d+)\-DT[\t ]+(\d+)\-X[\t ]+(\d+)--(.*)", line)
		#print(line, objs)
		if objs is None:
			print("Error: parse fail1", line)
			return -1
		stcsItem.s_zt = int(objs.group(1))
		stcsItem.s_dt = int(objs.group(2))
		stcsItem.s_new = int(objs.group(3))
		stcsItem.s_yzzt = int(objs.group(4))
		
		line = objs.group(5)
		cond = r"\((\d+)\+(\d+)\)[\t ]+\[(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\][\t ]+(\d+)\s+\S+,[\t ]*(\d+)\s+\S+"
		objs = re.match(cond, line)
		if objs is None:
			cond = r"\((\d+)\+(\d+)\)[\t ]+\[(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\][\t ]+(\d+)\s+\S+,[\t ]*(\d+)\s+\S+"
			objs = re.match(cond, line)
			#print('BB', line, objs)
		if objs is None:
			print("Error: parse fail2", line)
			return -1
		stcsItem.s_cx_yz = int(objs.group(1))
		stcsItem.s_non_cx_yz = int(objs.group(2))
		stcsItem.s_open_zt = int(objs.group(3))
		stcsItem.s_close_zt = int(objs.group(4))
		stcsItem.s_open_T_zt = int(objs.group(5))
		stcsItem.s_dk_zt = int(objs.group(6))
		stcsItem.s_sw_zt = int(objs.group(7))
		stcsItem.s_xw_zt = int(objs.group(8))
		#print stcsItem.s_cx_yz,stcsItem.s_non_cx_yz,stcsItem.s_open_zt,stcsItem.s_close_zt
		break

	if rt_ver=="V2":
		line = f.readline()
		while line:
			objs = re.match(".*(\d+)\-ZT[\t ]+(\d+)\-DT[\t ]+(\d+)--(.*)", line)
			#print(line, objs)
			if objs is None:
				print("Error: parse fail1", line)
				return -1
			stcsItem.s_large_zt = int(objs.group(1))
			stcsItem.s_large_dt = int(objs.group(2))
			stcsItem.s_large_yzzt = int(objs.group(3))
			
			line = objs.group(4).strip()
			cond = r"\[(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\][\t ]+(\d+)\s+\S+,[\t ]*(\d+)\s+\S+"
			objs = re.match(cond, line)
			#if objs is None:
			#	cond = "\((\d+)\+(\d+)\)[\t ]+\[(\d+) (\d+) (\d+) (\d+)\][\t ]+(\d+) 上,[\t ]*(\d+) 下"
			#	objs = re.match(cond, line)
			#	#print('BB', line, objs)
			if objs is None:
				print("Error: parse fail2", line)
				return -1
			stcsItem.s_large_open_zt = int(objs.group(1))
			stcsItem.s_large_close_zt = int(objs.group(2))
			stcsItem.s_large_open_T_zt = int(objs.group(3))
			stcsItem.s_large_dk_zt = int(objs.group(4))
			stcsItem.s_large_sw_zt = int(objs.group(5))
			stcsItem.s_large_xw_zt = int(objs.group(6))
			break
	
	line = f.readline()
	while line:
		cond = ".*(\d+)\-CG\((\d+)\)[\t ]+(\d+)\-FT\((\d+)\)[\t ]+(\d+)\-YIN  KD:\[(.*)\]"
		objs = re.match(cond, line)
		#print(line, objs)
		if objs is None:
			# KD 名单可能存在编码损伤(UTF-8 混入 GBK 导致 ']' 被吞), 容错跳过
			print("Warning: parse fail3 skipped", line[:80])
			break
		stcsItem.s_zthl = int(objs.group(1))
		#stcsItem.s_kd  not defined, only lst_kd
		stcsItem.s_dtft = int(objs.group(3))
		#stcsItem.s_ftq  not defined, only lst_dtft
		stcsItem.s_zt_o_gt_c = int(objs.group(5))
		#_____ TODO: KD stocks
		if objs.group(6)=="":
			break
		objs = objs.group(5).split(',')
		for item in objs:
			stcsItem.lst_kd.append(item)
			stcsItem.lst_full_kd.append(objs)
		break

	if rt_ver=="V2":
		line = f.readline()
		while line:
			cond = ".*(\d+)\-CG\((\d+)\)[\t ]+(\d+)\-FT\((\d+)\)[\t ]+(\d+)\-YIN  KD:\[(.*)\]"
			objs = re.match(cond, line)
			#print(line, objs)
			if objs is None:
				print("Error: parse fail3", line)
				return -1
			break

	line = f.readline()
	while line:
		#cond = "[ ]+(\d+)\([ ]+(\d+)\)[\t ]+ZERO:[\t ]+(\d+)[\t ]+(\d+)[\t ]+\([\t ]+(\d+)\)"
		cond  = "[ ]*(\d+)\([ ]*(\d+)\)[\t ]*ZERO:[\t ]*(\d+)[\t ]*(\d+)[\t ]*\([\t ]*(\d+)\)"
		objs = re.match(cond, line)
		#line=line.strip();
		#print(line, objs)
		if objs is None:
			print("Error: parse fail4", line)
			return -1
		stcsItem.s_open_sz = int(objs.group(1))
		stcsItem.s_open_dz = int(objs.group(2))
		stcsItem.s_open_pp = int(objs.group(3))
		stcsItem.s_open_xd = int(objs.group(4))
		stcsItem.s_open_dd = int(objs.group(5))
		break

	line = f.readline()
	while line:
		cond  = "[ ]*(\d+)\([ ]*(\d+)\)[\t ]*ZERO:[\t ]+(\d+)[\t ]*(\d+)[\t ]*\([\t ]*(\d+)\)"
		objs = re.match(cond, line)
		#print(line, objs)
		if objs is None:
			print("Error: parse fail5", line)
			return -1
		stcsItem.s_close_sz = int(objs.group(1))
		stcsItem.s_close_dz = int(objs.group(2))
		stcsItem.s_close_pp = int(objs.group(3))
		stcsItem.s_close_xd = int(objs.group(4))
		stcsItem.s_close_dd = int(objs.group(5))
		break

	line = f.readline()
	while line:
		cond = "4\%:[ ]*(\d+)[\t ]+(\d+)"
		objs = re.match(cond, line)
		#print(line, objs)
		if objs is None:
			print("Error: parse fail6", line)
			return -1
		stcsItem.s_high_zf = int(objs.group(1))
		stcsItem.s_low_df = int(objs.group(2))
		break

	return 0

def parse_kb_cx(line, stcsItem):
	cond = '(.*?)\((\d+),(.*?)\),(.*)'
	obj = re.match(cond, line)
	while obj:
		left = obj.group(4)
		name = obj.group(1).strip()
		ilist = [name, obj.group(2), obj.group(3).strip()]
		#print obj.group(1),"#",obj.group(2),"#",obj.group(3)
		#print "left", left
		stcsItem.lst_kbcx.append(ilist)

		obj = re.match(cond, left)
	return
		
	
#获得开班CX的信息
def parse_cixin_item(f, stcsItem, rt_ver='V1'):
	line = f.readline()
	while line:
		if line=="CXKB:\n":
			#line = f.readline()
			#break
			pass
		elif line=="CXKB:=====\n":
			#break
			pass
		elif line=="\n":
			#line = f.readline()
			break
		elif len(line)>10 and line[:5]=="#####":
			break
		else:
			line = line.strip()
			parse_kb_cx(line, stcsItem)
			#print ("%d: '%s'" % (len(line), line))
		line = f.readline()
	return 0

def parse_total_line(fl, line, stcsItem):
	#tol_str = "Total( %d = %d + %d	YZ: %d=%d(%d)+%d   %d CXZT,%d CXDT ):"
	#tol_str%( stcsItem.s_zt, stcsItem.s_zt-non_cx, non_cx, stcsItem.s_yzzt, cx_yz, stcsItem.s_cx_yzzt, non_cx_yz, stcsItem.s_cxzt, stcsItem.s_cxdt)
	cond = r"Total\( (\d+) = (\d+) \+ (\d+)[\t ]+YZ: (\d+)=(\d+)\((\d+)\)\+(\d+)"
	objs = re.match(cond, line)
	if objs is None:
		print("Error, Total line", line)
		return -1
	# 早期版本 Total 行无 CXZT/CXDT 后缀
	m2 = re.search(r"(\d+) CXZT,(\d+) CXDT \)", line)
	if m2 is None and not line.rstrip().endswith('):'):
		print("Error, Total line", line)
		return -1
	#print("parse22_total_line", line)
	stcsItem.s_zt = int(objs.group(1))
	#已经保存该值，注册制下CX没有YZZT
	#print("parse_total1_line",stcsItem.s_yzzt,objs.group(2),objs.group(4))
	if stcsItem.s_yzzt!=int(objs.group(2)):
		#print("Error: CX_YZ1",stcsItem.s_yzzt,objs.group(2),fl.name)
		pass
	#stcsItem.s_non_cx_zt = int(objs.group(3))
	if stcsItem.s_yzzt!=int(objs.group(4)):
		print("Error: CX_YZ2",stcsItem.s_yzzt,objs.group(4),getattr(fl,"name",""), file=sys.__stderr__)
	#stcsItem.s_yzzt = int(objs.group(4))
	if getattr(stcsItem, 's_cx_yz', 0) != int(objs.group(5)):
		print("Error: CX_YZ3",getattr(stcsItem,'s_cx_yz',0),objs.group(5),getattr(fl,"name",""), file=sys.__stderr__)
	#stcsItem.s_cx_yz = int(objs.group(5))
	stcsItem.s_cx_yzzt = int(objs.group(6))
	#stcsItem.non_cx_yz = int(objs.group(7))
	# 2017 主 Total 行的 YZZT 数量, 用于无 header 老格式的段落判定
	stcsItem.total_yzzt = int(objs.group(4))
	# 早期版本 Total 行无 CXZT/CXDT 后缀
	stcsItem.s_cxzt = int(m2.group(1)) if m2 else 0
	stcsItem.s_cxdt = int(m2.group(2)) if m2 else 0
	return 0

def parse_zhenfu_item(f, stcsItem, rt_ver='V1'):
	ret = 0
	#cond = "ZFD: \((\d+)\+[\d]+\+[\d]),([\d]+\+[\d]+),([\d]+\+[\d]+)"
	cond = "ZFD: \((\d+)\=(\d+)\+(\d+)\+(\d+)\),\((\d+)\+(\d+)\),\((\d+)\+(\d+)\)"
	line = f.readline()
	while line:
		if len(line)<3:
			line = f.readline()
			continue
		if line[:3]!="ZFD":
			return (1,line)
		#包含ZFD的项目
		line = line.strip()
		objs = re.match(cond, line)
		if objs is None:
			return (1, line)
		stcsItem.s_zhenfu = objs.group(2)
		stcsItem.s_large_zhenfu = objs.group(2)
		stcsItem.s_large_5day_cx = objs.group(3)
		stcsItem.s_zhenfu_zt = objs.group(5)
		stcsItem.s_zhenfu_dt = objs.group(6)
		stcsItem.s_large_zhenfu_zt = objs.group(7)
		stcsItem.s_large_zhenfu_dt = objs.group(8)
		line = f.readline()
		break
	return (0,'')

def parse_nb_jc_item(f, stcsItem, rt_ver='V1', firstLn=''):
	ret = 0
	if firstLn=='':
		line = f.readline()
	else:
		line = firstLn
	while line:
		if line=="NB:\n":
			line = f.readline()
			#break
		elif line=="JC:\n":
			line = f.readline()
			pass
		elif line[:5]=="Total":
			#print("parse_nb_jc1_item",line)
			#print("line is EMPTY")
			ret = parse_total_line(f, line, stcsItem)
			break
		elif len(line)>10 and line[:5]=="#####":
			break
		elif line.startswith("YZZT  [") or line.startswith("ZT  [") or line.startswith("ZTHL [") \
			or line.startswith("CZL_YZZT") or line.startswith("CZL_ZT") or line.startswith("CZL_ZTHL"):
			break
		else:
			# 不是 NB:/JC:/Total/#####/ZT section header，跳过继续找
			pass
		line = f.readline()
	return ret

#解析history realtm文件中指定每一行数据
def parse_zdt_item(f, stcsItem, zdt_type):
	#fmt1 = "%2d %6s %-7s	%8.2f %8.2f %8.2f %8.2f %8.2f %4d %3s"
	#fmt2 = "%2d %6s %-7s	%8.2f %8.2f %8.2f %8.2f %8.2f %4d %3s %9s"
	#fmt3 = "%2d %6s %-7s	%8.2f %8.2f %8.2f %8.2f %8.2f %4d %3s %9s %9s"
	head = "[ ]*(\d+) ([^\t]+)[\t ]+"
	lprice = "[\-]?(\d+\.\d+)[ ]*(\d+\.\d+)([ ]*[\d.]+[WY][ ]*\S+)?[ ]*[\-]?(\d+\.\d+)[ ]*[\-]?(\d+\.\d+)[ ]*[\-]?(\d+\.\d+)[ ]*"
	line = f.readline()
	while line:
		#print(zdt_type, line)
		stkList = []
		if line=="\n":
			break
		# 遇到下一个 section header / Total / #####，提前退出
		# 注意：f.readline() 已经把指针移到了 line 末尾，需要回退让调用方重新读
		if line.startswith("YZZT  [") or line.startswith("ZT  [") or line.startswith("ZTHL [") \
			or line.startswith("CZL_YZZT") or line.startswith("CZL_ZT") or line.startswith("CZL_ZTHL") \
			or line.startswith("YZDT  [") or line.startswith("DT  [") or line.startswith("DTFT  [") \
			or line.startswith("CZL_YZD") or line.startswith("CZL_DT ") or line.startswith("CZL_DTF") \
			or line.startswith("Total") or line.startswith("#####") or line.startswith("TUISHI"):
			# 回退指针到当前 line 开头，让调用方重新读
			try:
				f.seek(f.tell() - len(line))
			except (AttributeError, OSError):
				pass
			break

		if zdt_type==1:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_non_yzcx_yzzt
		elif zdt_type==2:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_non_yzcx_zt
		elif zdt_type==3:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_non_yzcx_zthl
		elif zdt_type==4:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_yzdt
		elif zdt_type==5:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_dt
		elif zdt_type==6:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_dtft
		elif zdt_type==11:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_large_non_yzcx_yzzt
		elif zdt_type==12:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_large_non_yzcx_zt
		elif zdt_type==13:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_large_non_yzcx_zthl
		elif zdt_type==14:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_large_yzdt
		elif zdt_type==15:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_large_dt
		elif zdt_type==16:
			cond = head + lprice + "(\d+)[ ]?(.*)"
			stkList = stcsItem.lst_large_dtft
		else:
			line = f.readline()
			continue
		#line = line.strip()
		objs = re.match(cond, line)
		#print "rtlne:",line
		if objs is None:
			# 调试信息走 stderr: quick_realtime 运行时 stdout 被 Logger_IO 写入 rt 文件, 避免污染数据
			print(objs, line, cond, file=sys.__stderr__)
			return -1
		code = objs.group(2)[:6]
		name = objs.group(2)[7:].replace(" ", "").replace("\t","").strip()
		change_percent = float(objs.group(3))
		price = float(objs.group(4))
		open_percent = float(objs.group(6))
		high_zf_percent = float(objs.group(7))
		low_df_percent = float(objs.group(8))
		count = int(objs.group(9))
		desc = objs.group(10)
		#print ("here-'%s','%s'"%(count,desc))
		item = [code, name, change_percent, price, open_percent, high_zf_percent, low_df_percent, count, desc]
		# 老版本(2017) ZT 段无独立 ZTHL header, count==0 的行是炸板股
		if zdt_type==2 and count==0:
			stcsItem.lst_non_yzcx_zthl.append(item)
		else:
			stkList.append(item)
		#print "zdt anly", zdt_type, code,name,count
		#if zdt_type==12:
		#	print "zdt anly", code,name,count
		line = f.readline()
	return 0

#解析ZT(YZZT ZT ZTHL), DT(YZDT DT DTFT) 6种ZDT数据
def parse_zt_dt_stcs(f, stcsItem, rt_ver='V1'):
	line = f.readline()
	objs = re.match("id[ ]+code(.*)", line)
	if objs is None:
		print("Error: desc error", line)
		return -1
	
	line = f.readline()
	first_dash = True
	while line:
		if line.strip() == '':
			line = f.readline()
			continue
		if line[:3]=="===" or line[:2]=="--":
			if line[:2]=="--":
				first_dash = False
			line = f.readline()
			continue
		if line[:7]=="YZZT  [":
			parse_zdt_item(f, stcsItem, 1)
			pass
		elif line[:5]=="ZT  [":
			parse_zdt_item(f, stcsItem, 2)
			pass
		elif line[:6]=="ZTHL [":
			parse_zdt_item(f, stcsItem, 3)
			pass
		elif line[:8]=="CZL_YZZT":
			parse_zdt_item(f, stcsItem, 11)
			pass
		elif line[:8]=="CZL_ZT  ":
			parse_zdt_item(f, stcsItem, 12)
			pass
		elif line[:8]=="CZL_ZTHL":
			parse_zdt_item(f, stcsItem, 13)
			pass
		elif line[:5]=="Total":
			break
		elif line.startswith("YZDT  [") or line.startswith("YZDT [") or line[:5]=="DT  [" or line[:4]=="DT [" or line.startswith("DTFT [") or line.startswith("DTFT  [") \
			or line[:7]=="CZL_YZD" or line[:7]=="CZL_DT " or line[:6]=="CZL_D" \
			or line.startswith("TUISHI") or line.startswith("#####"):
			# 回退让第二循环重新读 header
			try:
				f.seek(f.tell() - len(line))
			except (AttributeError, OSError):
				pass
			break
		else:
			# 老版本(2017) ZT 区无 section header: 第一个'----'分隔行前是 YZZT, 之后是 ZT
			try:
				f.seek(f.tell() - len(line))
			except (AttributeError, OSError):
				pass
			if re.match(r"[ ]*\d+ \d{6}[^\t]*\t", line):
				ztype = 1 if (first_dash and getattr(stcsItem, 'total_yzzt', 0) > 0) else 2
				parse_zdt_item(f, stcsItem, ztype)
			else:
				print("Error: ZT issue", line)
				return -1
		line = f.readline()

	line = f.readline()
	cur_type = None
	while line:
		if line.strip() == '':
			line = f.readline()
			continue
		if line[:3]=="===" or line[:2]=="--":
			line = f.readline()
			continue
		if line.startswith("YZDT  [") or line.startswith("YZDT ["):
			cur_type = 4
			line = f.readline()
			continue
		elif line[:5]=="DT  [" or line.startswith("DT ["):
			cur_type = 5
			line = f.readline()
			continue
		elif line.startswith("DTFT  [") or line.startswith("DTFT ["):
			cur_type = 6
			line = f.readline()
			continue
		elif line[:7]=="CZL_YZD":
			cur_type = 14
			line = f.readline()
			continue
		elif line[:7]=="CZL_DT ":
			cur_type = 15
			line = f.readline()
			continue
		elif line[:7]=="CZL_DTF":
			cur_type = 16
			line = f.readline()
			continue
		elif line[:5]=="Total" or line.startswith("TUISHI") or line[:5]=="#####":
			break
		else:
			# 数据行: 用当前 section 的 type 收集
			if cur_type is not None:
				try:
					f.seek(f.tell() - len(line))
				except (AttributeError, OSError):
					pass
				parse_zdt_item(f, stcsItem, cur_type)
			else:
				break
		line = f.readline()
	return 0

#解析history 生成的realtm文件
def parse_realtime_his_file(trade_day, stcsItem, bTrade=False):
	#print "ps rt", trade_day, bTrade
	filename = get_path_by_tdate(trade_day)
	if filename=='':
		return -1

	if not os.path.isfile(filename):
		print("Error: not find ",filename)
		return -1
	
	#print("realtime file", filename)
	with open(filename, 'rb') as report_file:
		report_data = report_file.read()
	report_lines = []
	for raw_line in report_data.splitlines():
		try:
			report_lines.append(raw_line.decode('utf-8'))
		except UnicodeDecodeError:
			try:
				report_lines.append(raw_line.decode('gbk'))
			except UnicodeDecodeError:
				report_lines.append(raw_line.decode('utf-8', errors='replace'))
	report_text = '\n'.join(report_lines)
	if report_data.endswith((b'\n', b'\r')):
		report_text += '\n'
	f = io.StringIO(report_text)

	dtObj = []
	verObj = []
	# 收盘后(>=15点)即使当天运行也按收盘方式选块, 避免选中早盘快照导致数据不完整
	curTm = datetime.datetime.now()
	ret = get_rt_props(f, dtObj, verObj, bTrade and curTm.hour<15, trade_day)
	if ret==-1:
		print ("Not find matched rt time/date, Re-get latest realtime", trade_day, file=sys.__stderr__)
		return -1
	#print(len(dtObj), dtObj)

	pos_date = f.tell()
	ret = match_rt_date(f)
	if ret==-1:
		# 老版本(2017/2018 早期)无独立日期行, 日期已由 get_rt_props 的 TIME 行验证
		print("No report date line, skip (old version)", filename, file=sys.__stderr__)
		f.seek(pos_date)
	stcsItem.s_date = trade_day

	ret = parse_summary_info(f, stcsItem, verObj[0])
	if ret==-1:
		return ret

	ret = parse_cixin_item(f, stcsItem, verObj[0])
	if ret==-1:
		return ret

	#以前版本没有ZFD，告诉以前版本刚开始是否读取第一行
	ret,firstLn = parse_zhenfu_item(f, stcsItem, verObj[0])
	if ret==-1:
		return ret

	ret = parse_nb_jc_item(f, stcsItem, verObj[0], firstLn)
	if ret==-1:
		return ret

	ret = parse_zt_dt_stcs(f, stcsItem, verObj[0])
	if ret==-1:
		return ret

	#再继续读取，理论上还有最后一次按照时间排序的数据
	#两者后面时间将进行对比
	#此时，最后参数强行设置为False
	ret = get_rt_props(f, dtObj, None, False)
	#print(len(dtObj), dtObj)

	f.close()

	if bTrade==True:
		curTm = datetime.datetime.now()
		if curTm.hour<15:
			return 0
	
	if len(dtObj)==0:
		print("Error: no matched time", filename)
		return -1
	elif len(dtObj)==1:
		print("Warning: only time0", filename)
	if dtObj[0].hour<15:
		print("Warning: time0 < 15", filename, dtObj[0].hour, dtObj[0].minute)
	if len(dtObj)>1:
		if dtObj[1].hour<15:
			print("Warning: time1 < 15", filename, dtObj[1].hour, dtObj[1].minute)
		if (dtObj[1]-dtObj[0]).seconds<0:
			print("Warning: time issue", filename)
	return 0

def get_path_by_tdate(pre_day):
	filename = REALTM_PRE_FD + 'entry/realtime/' + 'rt_' + pre_day + '.txt'
	if os.path.isfile(filename):
		return filename
	syear = pre_day[:4]
	filename = REALTM_PRE_FD + 'entry/realtime/' + syear + '/rt_' + pre_day + '.txt'
	if os.path.isfile(filename):
		return filename
	print("Warning: not find file",pre_day)
	return ''

# 命令行入口: 单文件解析测试
# 用法: python internal/analyze_realtime.py <trade_day> [bTrade]
# 示例: python internal/analyze_realtime.py 2017-10-31
if __name__ == "__main__":
	import sys
	sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
	if len(sys.argv) < 2:
		print("Usage: python internal/analyze_realtime.py <trade_day> [bTrade]")
		print("  trade_day: YYYY-MM-DD, 如 2017-10-31")
		print("  bTrade:    1=盘中模式(选最新盘中快照, 收盘后自动按收盘模式选块), 默认 0=收盘模式")
		sys.exit(1)
	trade_day = sys.argv[1]
	bTrade = (len(sys.argv) > 2 and sys.argv[2] == '1')
	from internal.realtime_obj import statisticsItem
	stcsItem = statisticsItem()
	ret = parse_realtime_his_file(trade_day, stcsItem, bTrade)
	if ret == -1:
		print(f"[FAIL] parse_realtime_his_file({trade_day}) ret=-1")
		sys.exit(1)
	print(f"[OK] {trade_day}:")
	print(f"  YZZT {len(stcsItem.lst_non_yzcx_yzzt):3d}   ZT {len(stcsItem.lst_non_yzcx_zt):3d}   ZTHL {len(stcsItem.lst_non_yzcx_zthl):3d}")
	print(f"  CZL_YZZT {len(stcsItem.lst_large_non_yzcx_yzzt):3d} CZL_ZT {len(stcsItem.lst_large_non_yzcx_zt):3d} CZL_ZTHL {len(stcsItem.lst_large_non_yzcx_zthl):3d}")
	print(f"  YZDT {len(stcsItem.lst_yzdt):3d}   DT {len(stcsItem.lst_dt):3d}   DTFT {len(stcsItem.lst_dtft):3d}")
	print(f"  CZL_YZDT {len(stcsItem.lst_large_yzdt):3d} CZL_DT {len(stcsItem.lst_large_dt):3d} CZL_DTFT {len(stcsItem.lst_large_dtft):3d}")
	for lst, tag in ((stcsItem.lst_non_yzcx_yzzt,'YZZT'), (stcsItem.lst_non_yzcx_zt,'ZT'), (stcsItem.lst_yzdt,'YZDT'), (stcsItem.lst_dt,'DT')):
		if lst:
			print(f"  {tag}[0]: {lst[0][0]} {lst[0][1]} count={lst[0][7]}")
