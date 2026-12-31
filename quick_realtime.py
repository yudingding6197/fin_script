#!/usr/bin/env python
# -*- coding:utf-8 -*-
from __future__ import print_function
try:
    unicode  # Python 2
except NameError:
    unicode = str  # Python 3
import sys
import re
import os
import time
import string
import datetime
import platform
import shutil

# 清理所有控制字符（除 \t），防止 chuban/openban 时间里嵌入换行符导致 fmt 输出被切断
def _clean_str(v):
    if v is None:
        return ''
    s = str(v)
    # 去掉 \r \n 和其他 0x00-0x1F 的控制字符，保留 \t
    return re.sub(r'[\x00-\x08\x0a-\x1f]', '', s).strip()

def _disp_width(s):
    """GBK 显示宽度: 全角字符(W/F)按 2, 半角按 1"""
    import unicodedata
    return sum(2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1 for c in s)

def _pad_name(name, width=11):
    """按显示宽度填充 name 列, 使中英混合(如 ST/*ST)名与 4 字中文名对齐"""
    return name + ' ' * max(0, width - _disp_width(name))
import getopt
import chardet
import pandas as pd

from internal.handle_realtime import *
from internal.output_general import *
from internal.trade_date import *
from internal.update_tday_db import *
from internal.analyze_realtime import *
from internal.compare_realtime import *
from internal.tingfupai import * 
from internal.url_dfcf.dc_hq_push import * 

class Logger_IO(object): 
	def __init__(self, filename="Default.log"):
		self.terminal = sys.stdout
		self.log = open(filename, "w", encoding='gbk')

	def write(self, message):
		if isinstance(message, bytes):
			msg = message.decode('utf-8', errors='replace')
		elif isinstance(message, str):
			msg = message
		else:
			msg = str(message)
		self.terminal.write(msg)
		self.log.write(msg)

	def flush(self):
		self.log.flush()
		self.terminal.flush()

def _fmt_vol(v):
	"""成交量格式化：万手为单位，智能选 W/Y，固定宽度7
	<1亿手  →  W 整数   3万手→"    3W"  1123万手→" 1123W"
	1~1000亿手 → Y 1位小数  110460万手→"  11.0Y"
	≥1000亿手  → Y 无小数   2500000万手→"   250Y"
	"""
	try:
		v = float(v)
		if v >= 1000000:    # ≥1000亿手 → 千亿级，无小数
			s = "%dY" % round(v / 10000.0)
		elif v >= 10000:    # 1~1000亿手 → 亿手，1位小数
			s = "%.1fY" % (v / 10000.0)
		else:               # <1亿手 → 万手，整数
			s = "%dW" % round(v)
		return "%7s" % s
	except:
		return "     -  "

def _fmt_amt(a):
	"""成交额格式化：亿元为单位，智能选 Y，固定宽度8
	<1亿    → 两位小数  0.35亿→"    0.35"
	1~1000亿 → Y 1位小数  11.05亿→"    11.0Y"
	≥1000亿  → Y 无小数   5000亿→"    5000Y"
	"""
	try:
		a = float(a)
		if a >= 1000:       # ≥1000亿 → 千亿级，无小数
			s = "%dY" % round(a)
		elif a >= 1:        # 1~1000亿 → 1位小数 + Y
			s = "%.1fY" % a
		else:               # <1亿 → 两位小数
			s = "%.2f" % a
		return "%8s" % s
	except:
		return "     -   "

#和show_zt_info 合并, 通过 desc in ['DT','ZT']来区分判断
def show_zt_info(zt_list, desc, fmt, outstr, pconfig):
	number = len(zt_list)
	endstr = ''
	if number<=0:
		return
	elif pconfig['NotAllInfo']==0:
		number = 10000
	elif number>30:
		number = 30
		if desc=="ZTHL":
			number = 10
		endstr = '......'

	print(outstr)
	df = pd.DataFrame(zt_list)
	if pconfig['SortByTime']==1:
		if desc in ["ZT","ZTHL"]:
			df = df.sort_values(by=[9,7], ascending=True)
		else:
			df = df.sort_values(by=[7], ascending=True)
	else:
		if desc in ["ZT","YZZT"]:
			df = df.sort_values(by=[7,9], ascending=[False,True])
		elif desc=="ZTHL":
			df = df.sort_values(by=[2,7], ascending=False)
	i = 1
	for index,itm_lst in df.iterrows():
		L = len(itm_lst)
		cxFlag = ''
		try:
			if float(itm_lst[8]) < CX_DAYS:
				cxFlag = 'CX'
		except:
			pass
		
		# 根据 list 长度推断 volume/amount 索引
		# len=11: YZZT/C_YZZT  → vol[9], amt[10]
		# len=14: CZL_ZT/DT     → vol[12], amt[13]  (无 openban)
		# len=15: ZT/ZTHL/DTFT  → vol[13], amt[14]  (有 openban)
		if L == 11:
			vol_idx, amt_idx = 9, 10
		elif L == 14:
			vol_idx, amt_idx = 12, 13
		else:
			vol_idx, amt_idx = 13, 14
		
		vol = _fmt_vol(float(itm_lst[vol_idx])/10000.0)
		amt = _fmt_amt(float(itm_lst[amt_idx])/1e8)
		
		if desc=="YZZT":
			s = fmt % (i,_clean_str(itm_lst[0]),_pad_name(_clean_str(itm_lst[1])),itm_lst[2],itm_lst[3],vol,amt,itm_lst[4],itm_lst[5],itm_lst[6],itm_lst[7],cxFlag)
		elif desc=="ZT":
			chuban_time = _clean_str(itm_lst[9])
			s = fmt % (i,_clean_str(itm_lst[0]),_pad_name(_clean_str(itm_lst[1])),itm_lst[2],itm_lst[3],vol,amt,itm_lst[4],itm_lst[5],itm_lst[6],itm_lst[7],cxFlag,chuban_time)
		elif desc=="ZTHL":
			chuban_time = _clean_str(itm_lst[9])
			openban_time = _clean_str(itm_lst[10]) if L >= 15 else ''
			s = fmt % (i,_clean_str(itm_lst[0]),_pad_name(_clean_str(itm_lst[1])),itm_lst[2],itm_lst[3],vol,amt,itm_lst[4],itm_lst[5],itm_lst[6],itm_lst[7],cxFlag,chuban_time,openban_time)

		print(s)
		i += 1
		if i>number:
			break
	print(endstr)

def show_dt_info(dt_list, desc, fmt, outstr, pconfig):
	number = len(dt_list)
	endstr = ''
	s = "%s  [%d]:" % (outstr, number)
	if number<=0:
		return
	elif pconfig['NotAllInfo']==0:
		number = 10000
	elif number>30:
		number = 30
		endstr = '......'

	df = pd.DataFrame(dt_list)
	if pconfig['SortByTime']==1:
		if desc in ["DT","DTFT"]:
			df = df.sort_values(by=[9,7], ascending=True)
		else:
			df = df.sort_values(by=[7], ascending=True)
	else:
		if desc in ["DT","YZDT"]:
			df = df.sort_values(by=[7,9], ascending=[False,True])
		elif desc=="DTFT":
			df = df.sort_values(by=[2,7], ascending=False)
	i = 1

	print(s)
	for index,itm_lst in df.iterrows():
		L = len(itm_lst)
		cxFlag = ''
		try:
			if float(itm_lst[8]) < CX_DAYS:
				cxFlag = 'CX'
		except:
			pass
		
		# 根据 list 长度推断 volume/amount 索引（和 show_zt_info 完全对称）
		if L == 11:
			vol_idx, amt_idx = 9, 10
		elif L == 14:
			vol_idx, amt_idx = 12, 13
		else:
			vol_idx, amt_idx = 13, 14
		
		vol = _fmt_vol(float(itm_lst[vol_idx])/10000.0)
		amt = _fmt_amt(float(itm_lst[amt_idx])/1e8)
		
		if desc=="YZDT":
			s = fmt % (i,_clean_str(itm_lst[0]),_pad_name(_clean_str(itm_lst[1])),itm_lst[2],itm_lst[3],vol,amt,itm_lst[4],itm_lst[5],itm_lst[6],itm_lst[7],cxFlag)
		elif desc=="DT":
			chuban_time = _clean_str(itm_lst[9])
			s = fmt % (i,_clean_str(itm_lst[0]),_pad_name(_clean_str(itm_lst[1])),itm_lst[2],itm_lst[3],vol,amt,itm_lst[4],itm_lst[5],itm_lst[6],itm_lst[7],cxFlag,chuban_time)
		elif desc=="DTFT":
			chuban_time = _clean_str(itm_lst[9])
			openban_time = _clean_str(itm_lst[10]) if L >= 15 else ''
			s = fmt % (i,_clean_str(itm_lst[0]),_pad_name(_clean_str(itm_lst[1])),itm_lst[2],itm_lst[3],vol,amt,itm_lst[4],itm_lst[5],itm_lst[6],itm_lst[7],cxFlag,chuban_time,openban_time)

		print(s)
		i += 1
		if i>number:
			break
	print(endstr)

#fmt1 = "%2d %6s %s	%8.2f %8.2f %8.2f %8.2f %8.2f %4d %3s"
def show_tuishi_info(tuis_list, fmt):
	number=len(tuis_list)
	
	desc = "TUISHI [%d]"%(number)
	print(desc)

	for i in range(len(tuis_list)):
		props = tuis_list[i]
		#print props
		
		high = round(float(props[11]),2)
		low = round(float(props[12]),2)
		open = round(float(props[10]),2)
		price = round(float(props[3]),2)
		pre_close = round(float(props[9]),2)
		volume = int(props[8])
		
		o_percent = (open-pre_close)*100/pre_close
		c_percent = (price-pre_close)*100/pre_close
		h_percent = (high-pre_close)*100/pre_close
		l_percent = (low-pre_close)*100/pre_close
		open_percent = spc_round2(o_percent,2)
		change_percent = spc_round2(c_percent,2)
		high_zf_percent = spc_round2(h_percent,2)
		low_df_percent = spc_round2(l_percent,2)
		
		stk_list = [0, 0]
		count = 0
		stat = ''
		if high==low:
			if price>pre_close:
				count = get_zf_days(props[1], 1, trade_date, 1, stk_list)
				stat = 'YZZT'
			else:
				count = get_zf_days(props[1], 2, trade_date, 1, stk_list)
				stat = 'YZDT'

		desc = fmt % (i+1,props[1],props[2],change_percent,price,o_percent,high_zf_percent,low_df_percent,count,stat)
		print(desc)
	print("")
	
def filter_dtft(dtft_list, perc):
	if len(dtft_list)==0:
		return 0
	count = 0
	for item in dtft_list:
		if item[2]>perc:
			#print item[0],item[2]
			count += 1
	return count

def handle_gainian_dfcf(trade_date):
	dcFolder = "../data/entry/gainian"+"/"+trade_date[:4]
	if not os.path.exists(dcFolder):
		os.makedirs(dcFolder)
	
	dcGaiNian = dcFolder+"/gnbk_"+trade_date+".txt"
	#print(dcGaiNian)
	if os.path.exists(dcGaiNian):
		return

	content = fetch_dfcf_hangqing_data(0)
	obj = json.loads(content)
	if obj["data"]["total"]<100:
		print("Get DFCF GaiNian fail")
		return
	file = open(dcGaiNian, "w+", encoding='gbk')
	file.write(content)
	file.close()
	
def handle_argument():
	optlist, args = getopt.getopt(sys.argv[1:], 'ldtaqes')
	for option, value in optlist:
		if option in ["-l","--nolog"]:
			param_config["NoLog"] = 1
		elif option in ["-d","--nodetail"]:
			param_config["NoDetail"] = 1
		elif option in ["-t","--sbtime"]:
			param_config["SortByTime"] = 1
		elif option in ["-a","--all"]:
			param_config["NotAllInfo"] = 1
		elif option in ["-q","--tuishi"]:
			param_config["TuiShi"] = 1
		elif option in ["-e","--exchange"]:
			param_config["Exchange"] = 1
		elif option in ["-s","--statistic"]:
			param_config["StatMode"] = 1
	#print param_config

param_config = {
	"NoLog":0,
	"NoDetail":0,
	"SortByTime":0,
	"NotAllInfo":0,
	"TuiShi":0,
	"Exchange":0,
	"StatMode":0,
}
REAL_PRE_FD = "../data/"


def is_trading_time(dt=None):
	"""判断是否在交易时间内
	交易时间: 周一到周五 9:30-11:30, 13:0o0-15:0o0
	午休 11:30-13:0o0 也不允许执行 -a
	周末任意时间都可以执行 -a
	法定节假日(非交易日)任意时间都可以执行 -a
	"""
	if dt is None:
		dt = datetime.datetime.now()
	hour = dt.hour
	minute = dt.minute
	weekday = dt.weekday()  # 0=周一, 4=周五, 5=周六, 6=周日

	# 周末: 任意时间都允许
	if weekday >= 5:
		return False

	# 法定节假日(非交易日): 任意时间都允许
	try:
		init_trade_list()
		if is_trade_date('%d-%02d-%02d' % (dt.year, dt.month, dt.day)) is False:
			return False
	except:
		pass
	# 工作日: 判断是否在交易时段内
	# 上午交易: 9:30-11:30
	morning_start = datetime.time(9, 30)
	morning_end = datetime.time(11, 30)
	# 下午交易: 13:0-15:00
	afternoon_start = datetime.time(13, 0)
	afternoon_end = datetime.time(15, 0)
	
	current_time = datetime.time(hour, minute)
	
	# 上午交易时间
	if morning_start <= current_time <= morning_end:
		return True
	# 下午交易时间
	if afternoon_start <= current_time <= afternoon_end:
		return True
	# 午休时间 (11:30-13:0) 也视为交易时段内不允许执行
	if morning_end <= current_time < afternoon_start:
		return True
	# 其他时间 (如 9:30 之前, 15:0 之后)
	return False


def collect_data(trade_date):
	"""收集所有股票数据，返回 (stcsItem, today_open, preStatItem, st_dict, sysstr)"""
	global G_LARGE_FLUC
	
	sysstr = platform.system()

	pre_date = get_preday(1, trade_date)
	pre_QQ_date = get_QQ_preday(1, trade_date)
	if pre_date is None and pre_QQ_date is None:
		print("WY and QQ date is None, tradt=%s"%(trade_date))
		exit(0)
	if pre_date is None:
		pre_date = pre_QQ_date
		sync163FromQQ()
	elif pre_date<pre_QQ_date:
		pre_date = pre_QQ_date
		sync163FromQQ()

	init_trade_list(trade_date)
	log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
	
	trdDt = datetime.datetime.strptime(trade_date, '%Y-%m-%d').date()
	cybDt = datetime.datetime.strptime(CYB_REFORM_DT, '%Y-%m-%d').date()
	if (trdDt-cybDt).days>=0:
		G_LARGE_FLUC[1] = '300'
		G_LARGE_FLUC[3] = '301'
	new_st_list = []
	new_st_code_list = []
	non_kb_list = []
	get_new_market_stock(trade_date, new_st_list, non_kb_list, new_st_code_list)
	log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)

	fp_list = []
	fp_code_list = []
	pickup_fupai_item(trade_date, fp_list, fp_code_list)
	log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
	
	preFlag = 1
	preStatItem = statisticsItem()
	ret = parse_realtime_his_file(pre_date, preStatItem)
	if ret == -1:
		preFlag = 0
		print("Error:No find matched item", pre_date)
		exit(0)
	
	log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
	debug = 0
	today_open = []
	
	st_all_list = []
	ret = get_all_stock_data_list(st_all_list, 'sina')
	log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
	if ret==-1:
		exit(0)

	st_dict = {}
	st_dict['fup_stk'] = fp_code_list
	st_dict['new_stk'] = new_st_code_list
	st_dict['all_stk'] = st_all_list
	st_dict['nkb_stk'] = non_kb_list
	st_dict['tui_stk'] = []

	stcsItem=statisticsItem()
	log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
	status = collect_all_stock_data(st_dict, today_open, stcsItem, preStatItem, trade_date, debug)
	if status==-1:
		exit(0)

	release_trade_list()
	
	return (stcsItem, today_open, preStatItem, st_dict, sysstr)


def show_report(stcsItem, today_open, st_dict, sysstr, trade_date, beginTm, config):
	"""根据配置展示报告"""
	non_cx_yz = len(stcsItem.lst_non_yzcx_yzzt)
	cx_yz = stcsItem.s_yzzt-non_cx_yz

	up_dw_fmt = u"[%d %d %d %d] %3d 上,%3d 下"
	str_opn = up_dw_fmt % (stcsItem.s_open_zt,stcsItem.s_close_zt,stcsItem.s_open_T_zt,stcsItem.s_dk_zt, stcsItem.s_sw_zt, stcsItem.s_xw_zt)
	str_opn_lrg = up_dw_fmt % (stcsItem.s_large_open_zt,stcsItem.s_large_close_zt,stcsItem.s_large_open_T_zt,stcsItem.s_large_dk_zt, stcsItem.s_large_sw_zt, stcsItem.s_large_xw_zt)

	str_dt = "%d DTKP" % (stcsItem.s_open_dt)
	if stcsItem.s_yzdt>0:
		str_dt = "%s, %d YZDT" % (str_dt, stcsItem.s_yzdt)
	if stcsItem.s_open_dt_dk>0:
		str_dt = "%s, %d DTDK" % (str_dt, stcsItem.s_open_dt_dk)
	DaoT = stcsItem.s_open_dt-stcsItem.s_yzdt-stcsItem.s_open_dt_dk
	if DaoT>0:
		str_dt = "%s, %d DaoT " % (str_dt, DaoT)

	str_dt_lrg = "%d DTKP" % (stcsItem.s_large_open_dt)
	if stcsItem.s_large_yzdt>0:
		str_dt_lrg = "%s, %d YZDT" % (str_dt_lrg, stcsItem.s_large_yzdt)
	if stcsItem.s_large_open_dt_dk>0:
		str_dt_lrg = "%s, %d DTDK" % (str_dt_lrg, stcsItem.s_large_open_dt_dk)
	DaoT_lrg = stcsItem.s_large_open_dt-stcsItem.s_large_yzdt-stcsItem.s_large_open_dt_dk
	if DaoT_lrg>0:
		str_dt_lrg = "%s, %d DaoT " % (str_dt_lrg, DaoT_lrg)
	print("			ST(%d ZT %d DT)		%s === %s" % (stcsItem.s_st_yzzt, stcsItem.s_st_yzdt, str_dt, str_dt_lrg))

	print("%4d-ZT		%4d-DT		%d-X %d--(%d+%d) %s" % (stcsItem.s_zt,stcsItem.s_dt,stcsItem.s_new,stcsItem.s_yzzt, cx_yz, non_cx_yz, str_opn))
	print("%4d-ZT		%4d-DT		%d--%s" % (stcsItem.s_large_zt,stcsItem.s_large_dt,stcsItem.s_large_yzzt, str_opn_lrg))
	
	dtft_qiang = filter_dtft(stcsItem.lst_dtft, -3)
	kd_str = ''
	kd_items = sorted(stcsItem.lst_full_kd, reverse=True, key=lambda x:(x[2]))
	for tmp_item in kd_items:
		kd_str += ',' + tmp_item[1]
	if len(kd_str)>0:
		kd_str = kd_str[1:]
	print("%4d-CG(%d)	%4d-FT(%d)	%2d-YIN  KD:[%s]" %(stcsItem.s_zthl,len(stcsItem.lst_kd),stcsItem.s_dtft,dtft_qiang,stcsItem.s_zt_o_gt_c,kd_str))

	dtft_qiang_lrg = filter_dtft(stcsItem.lst_large_dtft, -6)
	kd_str_lrg = ','.join(stcsItem.lst_large_kd)
	print("%4d-CG(%d)	%4d-FT(%d)	%2d-YIN  KD:[%s]" %(stcsItem.s_large_zthl,len(stcsItem.lst_large_kd),stcsItem.s_large_dtft,dtft_qiang_lrg,stcsItem.s_large_zt_o_gt_c,kd_str_lrg))

	print("%4d(%4d)	ZERO:%4d	%4d(%4d)" %(stcsItem.s_open_sz, stcsItem.s_open_dz, stcsItem.s_open_pp, stcsItem.s_open_xd, stcsItem.s_open_dd))
	print("%4d(%4d)	ZERO:%4d	%4d(%4d)" %(stcsItem.s_close_sz, stcsItem.s_close_dz, stcsItem.s_close_pp, stcsItem.s_close_xd, stcsItem.s_close_dd))
	print("4%%:%4d	%4d" %(stcsItem.s_high_zf,stcsItem.s_low_df))

	s = ''
	list = today_open
	if len(list)>0:
		print("CXKB:")
		for i in range(0, len(list)):
			itm_lst = list[i]
			if itm_lst[2]>9.9:
				str1 = "%s(%d, ZT), " % (itm_lst[1], itm_lst[4])
			elif itm_lst[2]<-9.9:
				str1 = "%s(%d, DT), " % (itm_lst[1], itm_lst[4])
			else:
				str1 = "%s(%d, %.2f%%), " % (itm_lst[1], itm_lst[4],itm_lst[2])
			s += str1
		print(s)
	else:
		print("CXKB:=====")
	print('')

	zf_total = stcsItem.s_zhenfu + stcsItem.s_large_zhenfu + stcsItem.s_large_5day_cx
	fmt_zf = "ZFD: (%d=%d+%d+%d),(%d+%d),(%d+%d)"
	desc_zf = fmt_zf %(zf_total,stcsItem.s_zhenfu,stcsItem.s_large_zhenfu,stcsItem.s_large_5day_cx,
			stcsItem.s_zhenfu_zt,stcsItem.s_zhenfu_dt,stcsItem.s_large_zhenfu_zt,stcsItem.s_large_zhenfu_dt)
	print(desc_zf)
	print('')

	lst_zt_sort = sorted(stcsItem.lst_zt_nb, reverse=True, key=lambda x:x[4])
	lst_not_zt_sort = sorted(stcsItem.lst_non_zt_nb, reverse=True, key=lambda x:x[2])
	s = ''
	if len(stcsItem.lst_nb)>0:
		print("NB:")
		for itm_lst in lst_zt_sort:
			str1 = "%s(%.2f%%, %.2f%%), " % (itm_lst[1], itm_lst[2], itm_lst[4])
			s += str1
		for itm_lst in lst_not_zt_sort:
			str1 = "%s(%.2f%%, %.2f%%), " % (itm_lst[1], itm_lst[2], itm_lst[4])
			s += str1
		print(s)

	lst_dt_sort = sorted(stcsItem.lst_dt_jc, reverse=True, key=lambda x:x[4])
	lst_not_dt_sort = sorted(stcsItem.lst_non_dt_jc, reverse=False, key=lambda x:x[2])
	s = ''
	if len(stcsItem.lst_jc)>0:
		print("JC:")
		for itm_lst in lst_dt_sort:
			str1 = "%s(%.2f%%, %.2f%%), " % (itm_lst[1], itm_lst[2], itm_lst[4])
			s += str1
		for itm_lst in lst_not_dt_sort:
			str1 = "%s(%.2f%%, %.2f%%), " % (itm_lst[1], itm_lst[2], itm_lst[4])
			s += str1
		print(s)

	if config["NoDetail"]==0:
		non_cx = len(stcsItem.lst_non_yzcx_yzzt)+len(stcsItem.lst_non_yzcx_zt)
		tol_str = "Total( %d = %d + %d	YZ: %d=%d(%d)+%d   %d CXZT,%d CXDT ):"
		print(tol_str % (stcsItem.s_zt, len(stcsItem.lst_non_yzcx_yzzt), len(stcsItem.lst_non_yzcx_zt),
			stcsItem.s_yzzt, cx_yz, stcsItem.s_cx_yzzt, non_cx_yz, stcsItem.s_cxzt, stcsItem.s_cxdt))
		print("id %6s %-11s	%-10s %-9s %7s %8s %-8s %-8s %-8s %-8s" % ("code","name","change","price","vol","amt","opn_p","hgh_p","low_p","z_d"))

		fmt1 = "%2d %6s %s	%8.2f %8.2f %7s %8s %8.2f %8.2f %8.2f %4d %3s"
		fmt2 = "%2d %6s %s	%8.2f %8.2f %7s %8s %8.2f %8.2f %8.2f %4d %3s %9s"
		fmt3 = "%2d %6s %s	%8.2f %8.2f %7s %8s %8.2f %8.2f %8.2f %4d %3s %9s %9s"
		fmt_dw = "Total DT (%d)		DTFT (%d)==(%d)================================="

		outstr = "YZZT  [%d]:" % (len(stcsItem.lst_non_yzcx_yzzt))
		show_zt_info(stcsItem.lst_non_yzcx_yzzt, "YZZT", fmt1, outstr, config)
		outstr = "CZL_YZZT  [%d]:" % (len(stcsItem.lst_large_non_yzcx_yzzt))
		show_zt_info(stcsItem.lst_large_non_yzcx_yzzt, "YZZT", fmt1, outstr, config)
		if config["Exchange"]==0:
			outstr = "ZT  [%d+%d]:" % (stcsItem.s_sw_zt, stcsItem.s_xw_zt)
			show_zt_info(stcsItem.lst_non_yzcx_zt, "ZT", fmt2, outstr, config)
			outstr = "CZL_ZT  [%d+%d]:" % (stcsItem.s_large_sw_zt, stcsItem.s_large_xw_zt)
			show_zt_info(stcsItem.lst_large_non_yzcx_zt, "ZT", fmt2, outstr, config)
			outstr = "ZTHL [%d]:" % (stcsItem.s_zthl)
			show_zt_info(stcsItem.lst_non_yzcx_zthl, "ZTHL", fmt3, outstr, config)
			outstr = "CZL_ZTHL [%d]:" % (stcsItem.s_large_zthl)
			show_zt_info(stcsItem.lst_large_non_yzcx_zthl, "ZTHL", fmt3, outstr, config)

			print(fmt_dw %(len(stcsItem.lst_yzdt)+len(stcsItem.lst_dt), len(stcsItem.lst_dtft), len(stcsItem.lst_yzdt)+len(stcsItem.lst_dt)+len(stcsItem.lst_dtft)))
			show_dt_info(stcsItem.lst_yzdt, "YZDT", fmt1, "YZDT", config)
			show_dt_info(stcsItem.lst_large_yzdt, "YZDT", fmt1, "CZL_YZDT", config)
			show_dt_info(stcsItem.lst_dt, "DT", fmt2, "DT", config)
			show_dt_info(stcsItem.lst_large_dt, "DT", fmt2, "CZL_DT", config)
			show_dt_info(stcsItem.lst_dtft, "DTFT", fmt3, "DTFT", config)
			show_dt_info(stcsItem.lst_large_dtft, "DTFT", fmt3, "CZL_DTFT", config)
		else:
			outstr = "ZT  [%d+%d]:" % (stcsItem.s_sw_zt, stcsItem.s_xw_zt)
			show_zt_info(stcsItem.lst_non_yzcx_zt, "ZT", fmt2, outstr, config)
			outstr = "ZTHL [%d]:" % (stcsItem.s_zthl)
			show_zt_info(stcsItem.lst_non_yzcx_zthl, "ZTHL", fmt3, outstr, config)
			outstr = "CZL_ZT  [%d+%d]:" % (stcsItem.s_large_sw_zt, stcsItem.s_large_xw_zt)
			show_zt_info(stcsItem.lst_large_non_yzcx_zt, "ZT", fmt2, outstr, config)
			outstr = "CZL_ZTHL [%d]:" % (stcsItem.s_large_zthl)
			show_zt_info(stcsItem.lst_large_non_yzcx_zthl, "ZTHL", fmt3, outstr, config)

			print(fmt_dw %(len(stcsItem.lst_yzdt)+len(stcsItem.lst_dt), len(stcsItem.lst_dtft), len(stcsItem.lst_yzdt)+len(stcsItem.lst_dt)+len(stcsItem.lst_dtft)))
			show_dt_info(stcsItem.lst_yzdt, "YZDT", fmt1, "YZDT", config)
			show_dt_info(stcsItem.lst_large_yzdt, "YZDT", fmt1, "CZL_YZDT", config)
			show_dt_info(stcsItem.lst_dt, "DT", fmt2, "DT", config)
			show_dt_info(stcsItem.lst_dtft, "DTFT", fmt3, "DTFT", config)
			show_dt_info(stcsItem.lst_large_dt, "DT", fmt2, "CZL_DT", config)
			show_dt_info(stcsItem.lst_large_dtft, "DTFT", fmt3, "CZL_DTFT", config)

		if config["TuiShi"]==1:
			show_tuishi_info(st_dict['tui_stk'], fmt1)
	
	return beginTm


#http://hq.sinajs.cn/list=sh000001,sz399001,sz399005,sz399006,sz399678

#Main Start:
if __name__=='__main__':
	beginTm = datetime.datetime.now()
	sysstr = platform.system()

	flname = REAL_PRE_FD + "realtime.txt"
	#TODO: open the comment
	if os.path.isfile(flname):
		os.remove(flname)
	sys.stdout = Logger_IO(flname)
	#调试等级为0，所以需要更改为非0值
	log_set(0)

	handle_argument()
	
	if param_config["StatMode"]==1:
		if is_trading_time():
			print(u"ERROR: -s 参数只能在交易时间之外执行!")
			print(u"交易时间: 周一至周五 9:30-11:30, 13:0o0-15:00")
			print(u"午休时间(11:30-13:00)也不允许执行 -s")
			print(u"周末任意时间可以执行 -s")
			exit(1)
	
	trade_date = get_lastday()
	tdate = datetime.datetime.strptime(trade_date, '%Y-%m-%d')
	delta = beginTm - tdate
	if delta.days<0:
		print("Please check date", delta.days)
		exit(0)

	if param_config["StatMode"]==1:
		stcsItem, today_open, preStatItem, st_dict, sysstr = collect_data(trade_date)
		
		show_idx = ['000001', '399001', '399005', '399006','399678']
		rt_path = '../data/entry/realtime/'
		rt_flname = rt_path + "rt_" + trade_date + ".txt"
		
		for idx, mode in enumerate([('q', {"TuiShi":1, "SortByTime":0, "Exchange":0, "NoDetail":0, "NoLog":0, "NotAllInfo":0}),
		                            ('qt', {"TuiShi":1, "SortByTime":1, "Exchange":0, "NoDetail":0, "NoLog":0, "NotAllInfo":0}),
		                            ('e', {"TuiShi":0, "SortByTime":0, "Exchange":1, "NoDetail":0, "NoLog":0, "NotAllInfo":0})]):
			suffix, mode_config = mode
			report_time = beginTm + datetime.timedelta(minutes=idx)
			
			# Reset log file for this mode
			sys.stdout.log.close()
			sys.stdout.log = open(flname, "w", encoding='gbk')
			
			# Output: TIME, index, date, report (same as separate execution)
			t_fmt = '%d-%02d-%02d %02d:%02d'
			fmt_time = t_fmt %(report_time.year, report_time.month, report_time.day, report_time.hour, report_time.minute)
			print("TIME:",fmt_time)
			
			show_real_index(show_idx)
			
			print(trade_date)
			
			show_report(stcsItem, today_open, st_dict, sysstr, trade_date, report_time, mode_config)
			
			# Save to rt file with separator (same as separate execution)
			if param_config["NoLog"]==0:
				sys.stdout.flush()
				log = open(flname, 'r', encoding='gbk')
				content = log.read()
				log.close()
				baklog = open(rt_flname, 'a', encoding='gbk')
				baklog.write('#####V2#######################################################\n')
				baklog.write(content.rstrip('\r\n') + '\n')
				baklog.close()
		
		if param_config["NoLog"]==0:
			tmp_file = rt_path + "b_rt.txt"
			if os.path.exists(rt_flname):
				shutil.copy(rt_flname, tmp_file)
		
		endTm = datetime.datetime.now()
		handle_gainian_dfcf(trade_date)
		print("END ", (endTm-beginTm))
	else:
		t_fmt = '%d-%02d-%02d %02d:%02d'
		fmt_time = t_fmt %(beginTm.year, beginTm.month, beginTm.day, beginTm.hour, beginTm.minute)
		print("TIME:",fmt_time)

		show_idx = ['000001', '399001', '399005', '399006','399678']
		show_real_index(show_idx)
		log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)

		pre_date = get_preday(1, trade_date)
		pre_QQ_date = get_QQ_preday(1, trade_date)
		if pre_date is None and pre_QQ_date is None:
			print("WY and QQ date is None, tradt=%s"%(trade_date))
			exit(0)
		if pre_date is None:
			pre_date = pre_QQ_date
			sync163FromQQ()
		elif pre_date<pre_QQ_date:
			pre_date = pre_QQ_date
			sync163FromQQ()

		init_trade_list(trade_date)
		log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
		
		trdDt = datetime.datetime.strptime(trade_date, '%Y-%m-%d').date()
		cybDt = datetime.datetime.strptime(CYB_REFORM_DT, '%Y-%m-%d').date()
		if (trdDt-cybDt).days>=0:
			G_LARGE_FLUC[1] = '300'
			G_LARGE_FLUC[3] = '301'
		new_st_list = []
		new_st_code_list = []
		non_kb_list = []
		get_new_market_stock(trade_date, new_st_list, non_kb_list, new_st_code_list)
		log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)

		fp_list = []
		fp_code_list = []
		pickup_fupai_item(trade_date, fp_list, fp_code_list)
		log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
		
		preFlag = 1
		preStatItem = statisticsItem()
		ret = parse_realtime_his_file(pre_date, preStatItem)
		if ret == -1:
			preFlag = 0
			print("Error:No find matched item", pre_date)
			exit(0)
		
		log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
		debug = 0
		today_open = []
		
		st_all_list = []
		ret = get_all_stock_data_list(st_all_list, 'sina')
		log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
		if ret==-1:
			exit(0)

		st_dict = {}
		st_dict['fup_stk'] = fp_code_list
		st_dict['new_stk'] = new_st_code_list
		st_dict['all_stk'] = st_all_list
		st_dict['nkb_stk'] = non_kb_list
		st_dict['tui_stk'] = []

		stcsItem=statisticsItem()
		log_output(sys._getframe().f_code.co_name,sys._getframe().f_lineno)
		print(trade_date)
		status = collect_all_stock_data(st_dict, today_open, stcsItem, preStatItem, trade_date, debug)
		if status==-1:
			exit(0)

		release_trade_list()
		
		non_cx_yz = len(stcsItem.lst_non_yzcx_yzzt)
		cx_yz = stcsItem.s_yzzt-non_cx_yz

		up_dw_fmt = u"[%d %d %d %d] %3d 上,%3d 下"
		str_opn = up_dw_fmt % (stcsItem.s_open_zt,stcsItem.s_close_zt,stcsItem.s_open_T_zt,stcsItem.s_dk_zt, stcsItem.s_sw_zt, stcsItem.s_xw_zt)
		str_opn_lrg = up_dw_fmt % (stcsItem.s_large_open_zt,stcsItem.s_large_close_zt,stcsItem.s_large_open_T_zt,stcsItem.s_large_dk_zt, stcsItem.s_large_sw_zt, stcsItem.s_large_xw_zt)

		str_dt = "%d DTKP" % (stcsItem.s_open_dt)
		if stcsItem.s_yzdt>0:
			str_dt = "%s, %d YZDT" % (str_dt, stcsItem.s_yzdt)
		if stcsItem.s_open_dt_dk>0:
			str_dt = "%s, %d DTDK" % (str_dt, stcsItem.s_open_dt_dk)
		DaoT = stcsItem.s_open_dt-stcsItem.s_yzdt-stcsItem.s_open_dt_dk
		if DaoT>0:
			str_dt = "%s, %d DaoT " % (str_dt, DaoT)

		str_dt_lrg = "%d DTKP" % (stcsItem.s_large_open_dt)
		if stcsItem.s_large_yzdt>0:
			str_dt_lrg = "%s, %d YZDT" % (str_dt_lrg, stcsItem.s_large_yzdt)
		if stcsItem.s_large_open_dt_dk>0:
			str_dt_lrg = "%s, %d DTDK" % (str_dt_lrg, stcsItem.s_large_open_dt_dk)
		DaoT_lrg = stcsItem.s_large_open_dt-stcsItem.s_large_yzdt-stcsItem.s_large_open_dt_dk
		if DaoT_lrg>0:
			str_dt_lrg = "%s, %d DaoT " % (str_dt_lrg, DaoT_lrg)
		print("			ST(%d ZT %d DT)		%s === %s" % (stcsItem.s_st_yzzt, stcsItem.s_st_yzdt, str_dt, str_dt_lrg))

		print("%4d-ZT		%4d-DT		%d-X %d--(%d+%d) %s" % (stcsItem.s_zt,stcsItem.s_dt,stcsItem.s_new,stcsItem.s_yzzt, cx_yz, non_cx_yz, str_opn))
		print("%4d-ZT		%4d-DT		%d--%s" % (stcsItem.s_large_zt,stcsItem.s_large_dt,stcsItem.s_large_yzzt, str_opn_lrg))
		
		dtft_qiang = filter_dtft(stcsItem.lst_dtft, -3)
		kd_str = ''
		kd_items = sorted(stcsItem.lst_full_kd, reverse=True, key=lambda x:(x[2]))
		for tmp_item in kd_items:
			kd_str += ',' + tmp_item[1]
		if len(kd_str)>0:
			kd_str = kd_str[1:]
		print("%4d-CG(%d)	%4d-FT(%d)	%2d-YIN  KD:[%s]" %(stcsItem.s_zthl,len(stcsItem.lst_kd),stcsItem.s_dtft,dtft_qiang,stcsItem.s_zt_o_gt_c,kd_str))

		dtft_qiang_lrg = filter_dtft(stcsItem.lst_large_dtft, -6)
		kd_str_lrg = ','.join(stcsItem.lst_large_kd)
		print("%4d-CG(%d)	%4d-FT(%d)	%2d-YIN  KD:[%s]" %(stcsItem.s_large_zthl,len(stcsItem.lst_large_kd),stcsItem.s_large_dtft,dtft_qiang_lrg,stcsItem.s_large_zt_o_gt_c,kd_str_lrg))

		print("%4d(%4d)	ZERO:%4d	%4d(%4d)" %(stcsItem.s_open_sz, stcsItem.s_open_dz, stcsItem.s_open_pp, stcsItem.s_open_xd, stcsItem.s_open_dd))
		print("%4d(%4d)	ZERO:%4d	%4d(%4d)" %(stcsItem.s_close_sz, stcsItem.s_close_dz, stcsItem.s_close_pp, stcsItem.s_close_xd, stcsItem.s_close_dd))
		print("4%%:%4d	%4d" %(stcsItem.s_high_zf,stcsItem.s_low_df))

		s = ''
		list = today_open
		if len(list)>0:
			print("CXKB:")
			for i in range(0, len(list)):
				itm_lst = list[i]
				if itm_lst[2]>9.9:
					str1 = "%s(%d, ZT), " % (itm_lst[1], itm_lst[4])
				elif itm_lst[2]<-9.9:
					str1 = "%s(%d, DT), " % (itm_lst[1], itm_lst[4])
				else:
					str1 = "%s(%d, %.2f%%), " % (itm_lst[1], itm_lst[4],itm_lst[2])
				s += str1
			print(s)
		else:
			print("CXKB:=====")
		print('')

		zf_total = stcsItem.s_zhenfu + stcsItem.s_large_zhenfu + stcsItem.s_large_5day_cx
		fmt_zf = "ZFD: (%d=%d+%d+%d),(%d+%d),(%d+%d)"
		desc_zf = fmt_zf %(zf_total,stcsItem.s_zhenfu,stcsItem.s_large_zhenfu,stcsItem.s_large_5day_cx,
				stcsItem.s_zhenfu_zt,stcsItem.s_zhenfu_dt,stcsItem.s_large_zhenfu_zt,stcsItem.s_large_zhenfu_dt)
		print(desc_zf)
		print('')

		lst_zt_sort = sorted(stcsItem.lst_zt_nb, reverse=True, key=lambda x:x[4])
		lst_not_zt_sort = sorted(stcsItem.lst_non_zt_nb, reverse=True, key=lambda x:x[2])
		s = ''
		if len(stcsItem.lst_nb)>0:
			print("NB:")
			for itm_lst in lst_zt_sort:
				str1 = "%s(%.2f%%, %.2f%%), " % (itm_lst[1], itm_lst[2], itm_lst[4])
				s += str1
			for itm_lst in lst_not_zt_sort:
				str1 = "%s(%.2f%%, %.2f%%), " % (itm_lst[1], itm_lst[2], itm_lst[4])
				s += str1
			print(s)

		lst_dt_sort = sorted(stcsItem.lst_dt_jc, reverse=True, key=lambda x:x[4])
		lst_not_dt_sort = sorted(stcsItem.lst_non_dt_jc, reverse=False, key=lambda x:x[2])
		s = ''
		if len(stcsItem.lst_jc)>0:
			print("JC:")
			for itm_lst in lst_dt_sort:
				str1 = "%s(%.2f%%, %.2f%%), " % (itm_lst[1], itm_lst[2], itm_lst[4])
				s += str1
			for itm_lst in lst_not_dt_sort:
				str1 = "%s(%.2f%%, %.2f%%), " % (itm_lst[1], itm_lst[2], itm_lst[4])
				s += str1
			print(s)

		if param_config["NoDetail"]==0:
			non_cx = len(stcsItem.lst_non_yzcx_yzzt)+len(stcsItem.lst_non_yzcx_zt)
			tol_str = "Total( %d = %d + %d	YZ: %d=%d(%d)+%d   %d CXZT,%d CXDT ):"
			print(tol_str % (stcsItem.s_zt, len(stcsItem.lst_non_yzcx_yzzt), len(stcsItem.lst_non_yzcx_zt),
				stcsItem.s_yzzt, cx_yz, stcsItem.s_cx_yzzt, non_cx_yz, stcsItem.s_cxzt, stcsItem.s_cxdt))
			print("id %6s %-11s	%-10s %-9s %7s %8s %-8s %-8s %-8s %-8s" % ("code","name","change","price","vol","amt","opn_p","hgh_p","low_p","z_d"))
			print('')

			fmt1 = "%2d %6s %s	%8.2f %8.2f %7s %8s %8.2f %8.2f %8.2f %4d %3s"
			fmt2 = "%2d %6s %s	%8.2f %8.2f %7s %8s %8.2f %8.2f %8.2f %4d %3s %9s"
			fmt3 = "%2d %6s %s	%8.2f %8.2f %7s %8s %8.2f %8.2f %8.2f %4d %3s %9s %9s"
			fmt_dw = "Total DT (%d)		DTFT (%d)==(%d)================================="

			outstr = "YZZT  [%d]:" % (len(stcsItem.lst_non_yzcx_yzzt))
			show_zt_info(stcsItem.lst_non_yzcx_yzzt, "YZZT", fmt1, outstr, param_config)
			outstr = "CZL_YZZT  [%d]:" % (len(stcsItem.lst_large_non_yzcx_yzzt))
			show_zt_info(stcsItem.lst_large_non_yzcx_yzzt, "YZZT", fmt1, outstr, param_config)
			if param_config["Exchange"]==0:
				outstr = "ZT  [%d+%d]:" % (stcsItem.s_sw_zt, stcsItem.s_xw_zt)
				show_zt_info(stcsItem.lst_non_yzcx_zt, "ZT", fmt2, outstr, param_config)
				outstr = "CZL_ZT  [%d+%d]:" % (stcsItem.s_large_sw_zt, stcsItem.s_large_xw_zt)
				show_zt_info(stcsItem.lst_large_non_yzcx_zt, "ZT", fmt2, outstr, param_config)
				outstr = "ZTHL [%d]:" % (stcsItem.s_zthl)
				show_zt_info(stcsItem.lst_non_yzcx_zthl, "ZTHL", fmt3, outstr, param_config)
				outstr = "CZL_ZTHL [%d]:" % (stcsItem.s_large_zthl)
				show_zt_info(stcsItem.lst_large_non_yzcx_zthl, "ZTHL", fmt3, outstr, param_config)

				print(fmt_dw %(len(stcsItem.lst_yzdt)+len(stcsItem.lst_dt), len(stcsItem.lst_dtft), len(stcsItem.lst_yzdt)+len(stcsItem.lst_dt)+len(stcsItem.lst_dtft)))
				show_dt_info(stcsItem.lst_yzdt, "YZDT", fmt1, "YZDT", param_config)
				show_dt_info(stcsItem.lst_large_yzdt, "YZDT", fmt1, "CZL_YZDT", param_config)
				show_dt_info(stcsItem.lst_dt, "DT", fmt2, "DT", param_config)
				show_dt_info(stcsItem.lst_large_dt, "DT", fmt2, "CZL_DT", param_config)
				show_dt_info(stcsItem.lst_dtft, "DTFT", fmt3, "DTFT", param_config)
				show_dt_info(stcsItem.lst_large_dtft, "DTFT", fmt3, "CZL_DTFT", param_config)
			else:
				outstr = "ZT  [%d+%d]:" % (stcsItem.s_sw_zt, stcsItem.s_xw_zt)
				show_zt_info(stcsItem.lst_non_yzcx_zt, "ZT", fmt2, outstr, param_config)
				outstr = "ZTHL [%d]:" % (stcsItem.s_zthl)
				show_zt_info(stcsItem.lst_non_yzcx_zthl, "ZTHL", fmt3, outstr, param_config)
				outstr = "CZL_ZT  [%d+%d]:" % (stcsItem.s_large_sw_zt, stcsItem.s_large_xw_zt)
				show_zt_info(stcsItem.lst_large_non_yzcx_zt, "ZT", fmt2, outstr, param_config)
				outstr = "CZL_ZTHL [%d]:" % (stcsItem.s_large_zthl)
				show_zt_info(stcsItem.lst_large_non_yzcx_zthl, "ZTHL", fmt3, outstr, param_config)

				print(fmt_dw %(len(stcsItem.lst_yzdt)+len(stcsItem.lst_dt), len(stcsItem.lst_dtft), len(stcsItem.lst_yzdt)+len(stcsItem.lst_dt)+len(stcsItem.lst_dtft)))
				show_dt_info(stcsItem.lst_yzdt, "YZDT", fmt1, "YZDT", param_config)
				show_dt_info(stcsItem.lst_large_yzdt, "YZDT", fmt1, "CZL_YZDT", param_config)
				show_dt_info(stcsItem.lst_dt, "DT", fmt2, "DT", param_config)
				show_dt_info(stcsItem.lst_dtft, "DTFT", fmt3, "DTFT", param_config)
				show_dt_info(stcsItem.lst_large_dt, "DT", fmt2, "CZL_DT", param_config)
				show_dt_info(stcsItem.lst_large_dtft, "DTFT", fmt3, "CZL_DTFT", param_config)

			if param_config["TuiShi"]==1:
				show_tuishi_info(st_dict['tui_stk'], fmt1)
		if param_config["NoLog"]==0:
			sys.stdout.flush()
			log = open(flname, 'r', encoding='gbk')
			content = log.read()
			log.close()

			path = '../data/entry/realtime/'
			flname = path + "rt_" + trade_date + ".txt"
			baklog = open(flname, 'a', encoding='gbk')
			baklog.write('#####V2#######################################################\n')
			baklog.write(content.rstrip('\r\n') + '\n')
			baklog.close()

			tmp_file = path + "b_rt.txt"
			shutil.copy(flname, tmp_file)

		endTm = datetime.datetime.now()

		if param_config["Exchange"]==1:
			handle_gainian_dfcf(trade_date)

		print("END ", (endTm-beginTm))
