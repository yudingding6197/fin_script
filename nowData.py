#!/usr/bin/env python
# -*- coding=utf-8 -*-
import sys
import re
import os
import string
import datetime
import urllib
from internal._py2shims import *
import urllib2
import getopt
from openpyxl import Workbook
from openpyxl.reader.excel  import  load_workbook
import internal.common
import internal.ts_common
import time
import ctypes
from internal.global_var import g_shcd
from internal.global_var import g_szcd

ALERT_HIGH = 0
COND_COUNT = 0
slpTime=1
ZT_BUY_VOL = 0
DT_SELL_VOL = 0

def currentIndexData(url, code):
	urllink = url + code
	try:
		req = urllib2.Request(urllink)
		stockData = urllib2.urlopen(req, timeout=2).read()
	except:
		print("URL timeout")
	else:
		stockObj = stockData.split(',')
		if len(stockObj)<3:
			return
		idxVal = "%.02f"%(float(stockObj[1]))
		print("%10s	%s%%(%s)" % (idxVal, stockObj[3], stockObj[2]))
	return

def currentSinaData(url, code, sleepTime):
	global COND_COUNT
	global ALERT_HIGH
	global ZT_BUY_VOL
	global DT_SELL_VOL

	urllink = url + code
	buy = []
	buyVol = []
	sell = []
	sellVol = []
	try:
		#print urllink
		req = urllib2.Request(urllink)
		stockData = urllib2.urlopen(req, timeout=2).read()
	except:
		print("URL timeout")
	else:
		stockObj = stockData.split(',')
		stockLen = len(stockObj)
		if stockLen<10:
			return
		#for i in range(0, stockLen):
		#	print "%02d:	%s" % (i, stockObj[i])

		curPrice = stockObj[3]
		highPrice = stockObj[4]
		lowPrice = stockObj[5]
		lastPrice = stockObj[2]
		jingmaijia = stockObj[6]
		#variation = stockObj[43]
		zhangdiejia = 0.0
		if float(curPrice)==0:
			zhangdiejia = float(jingmaijia) - float(lastPrice)
		else:
			zhangdiejia = float(curPrice) - float(lastPrice)
		zhangdiefu = zhangdiejia*100/float(lastPrice)
		volume = stockObj[8]
		amount = stockObj[9]
		
		index = 11
		for i in range(0, 5):
			buy.append(stockObj[index+i*2])
		index = 10
		for i in range(0, 5):
			buyVol.append(int(stockObj[index+i*2])/100)
		index = 21
		for i in range(0, 5):
			sell.append(stockObj[index+i*2])
		index = 20
		for i in range(0, 5):
			sellVol.append(int(stockObj[index+i*2])/100)
		print("---------------------")
		print("[%s]	[%s	%s]" % (curPrice, highPrice, lowPrice))
		index = 4
		for i in range(0, 5):
			print("%s	%8s" %(sell[index], sellVol[index]))
			index -= 1
		print("===%s (%.02f%%)" %(curPrice,zhangdiefu))
		index = 0
		for i in range(0, 5):
			print("%s	%8s" %(buy[index], buyVol[index]))
			index += 1

		highIntP = int(float(highPrice)*1000)
		lowIntP = int(float(lowPrice)*1000)
		curIntP = int(float(curPrice)*1000)
		lastIntP = int(float(lastPrice)*1000)
		highPercent = (highIntP-lastIntP)*10000/lastIntP
		lowPercent = (lowIntP-lastIntP)*10000/lastIntP

		#����ZT
		if (sellVol[0]==0 and sellVol[1]==0 and sellVol[2]==0 and sellVol[3]==0):
			dltVol = ZT_BUY_VOL - buyVol[0]
			if dltVol<0:
				ZT_BUY_VOL = buyVol[0]
			elif dltVol>=100000:
				msgstr = u'ZZ Quickly Change %d,%d'%(ZT_BUY_VOL, buyVol[0])
				ZT_BUY_VOL = buyVol[0]
				ctypes.windll.user32.MessageBoxW(0, msgstr, '', 0)
		#����DT
		elif (buyVol[0]==0 and buyVol[1]==0 and buyVol[2]==0 and buyVol[3]==0):
			dltVol = DT_SELL_VOL - sellVol[0]
			if dltVol<0:
				DT_SELL_VOL = sellVol[0]
			elif dltVol>=100000:
				msgstr = u'DD Quickly Change %d,%d'%(DT_SELL_VOL, sellVol[0])
				DT_SELL_VOL = sellVol[0]
				ctypes.windll.user32.MessageBoxW(0, msgstr, '', 0)

		#����Ƿ��ٷֱ�������������Ƿ��ٷֱ� 0.5%(תΪ����λ50)
		if (highIntP-curIntP)<15 and (highPercent-lowPercent)>50:
			#����DT
			if (buyVol[0]==0 and buyVol[1]==0 and buyVol[2]==0 and buyVol[3]==0):
				pass
			#����ZT
			elif (sellVol[0]==0 and sellVol[1]==0 and sellVol[2]==0 and sellVol[3]==0):
				pass
			else:
				print(highIntP, curIntP)
				if ALERT_HIGH<curIntP:
					ALERT_HIGH = curIntP
					ctypes.windll.user32.MessageBoxW(0, u'High! Have a rest', '', 0)
				if COND_COUNT<=0:
					COND_COUNT = 60
				else:
					COND_COUNT -= sleepTime
	return

def handle_price(priceList):
	#ѭ���õ����ݺ��ж������Ƿ�����
	maxValue = priceList[3]
	minValue = priceList[2]
	curValue = priceList[1]
	curValue0 = priceList[0]
	if ((maxValue-minValue) >= deltaV):
		#print maxValue-int(curValue*100)
		#print int(curValue*100)-minValue
		bMatched = 0
		if (maxValue-curValue)<=deltaTg:
			print("Increase: %.02f (%d	%d)"%(curValue0, maxValue, minValue))
			for j in range(0, len(alertPrice)):
				if curValue==alertPrice[j]:
					bMatched = 1
					break
			if bMatched==0:
				alertPrice.append(curValue)
				ctypes.windll.user32.MessageBoxW(0, u'High value', '', 0)
		elif (curValue-minValue)<=deltaTg:
			print("Decrease: %.02f (%d	%d)"%(curValue0, maxValue, minValue))
			for j in range(0, len(alertPrice)):
				if curValue==alertPrice[j]:
					bMatched = 1
					break
			if bMatched==0:
				alertPrice.append(curValue)
				ctypes.windll.user32.MessageBoxW(0, u'Low value', '', 0)
	return

#Main
param_config = {
	"Code":'',
	"Time":0,
	"Delta":0,
	"Analyze":0,
}

optlist, args = getopt.getopt(sys.argv[2:], 'c:t:d:a')
for option, value in optlist:
	if option in ["-a","--analyze"]:
		print(2)
		param_config["Analyze"] = 1
	elif option in ["-t","--time"]:
		print(3)
		param_config["Time"] = int(value)
	elif option in ["-d","--delta"]:
		print(4)
		param_config["Delta"] = int(value)

curdate = '2017-3-5'
idx_date = datetime.datetime.strptime(curdate, '%Y-%m-%d').date()
		
code = sys.argv[1]
if (len(code) != 6):
	sys.stderr.write("Len should be 6\n")
	exit(1);

flag = 0
shcd = g_shcd + ['204']
szcd = g_szcd + ['131']
head3 = code[0:3]
if head3 in szcd:
	code = "sz" + code
	flag = 1
elif head3 in shcd:
	code = "sh" + code
	flag = 1

bbond=0
if flag==0:
	shbond = ['11']
	szbond = ['12']
	head3 = code[0:2]
	if head3 in szbond:
		code = "sz" + code
		flag = 1
		bbond = 1
	elif head3 in shbond:
		code = "sh" + code
		flag = 1
		bbond = 1
	
if flag==0:
	print("�Ƿ�����:" +code+ "\n")
	exit(1);

if param_config["Time"]!=0:
	slpTime = param_config["Time"]

deltaV = 6
deltaTg = 2

idxCount=0
exgCount=0
sarr = ''
url = "http://hq.sinajs.cn/list="
exUrl = "http://vip.stock.finance.sina.com.cn/quotes_service/view/vMS_tradedetail.php"
#exUrl = "http://vip.stock.finance.sina.com.cn/quotes_service/view/vMS_tradehistory.php"

priceList = [0, 0, 0, 0]
#���۸����������ʱ������
alertPrice = []
#�������󵥳���ʱ����
contPrice = []

#��ʱ�����������Թ�ծ��ع�
head5 = code[0:5]
bBigChange = (cmp(head5, "sz131")==0) or (cmp(head5, "sh204")==0)
if bbond==1:
	bBigChange = True

while True:
	now = datetime.datetime.now()
	hour = now.hour
	minute = now.minute

	print("---------------------[%02d:%02d:%02d]"%(hour, minute,now.second))
	currentIndexData(url, "s_sh000001")
	if idxCount>=2:
		currentIndexData(url, "s_sz399001")
		currentIndexData(url, "s_sz399005")
		idxCount = 0
	else:
		idxCount += slpTime
	currentIndexData(url, "s_sz399006")
	currentSinaData(url, code, slpTime)

	bAnalyze = 0
	if ((hour==9 and minute>=30) or hour==10 or (hour==11 and minute<=30)):
		bAnalyze = 1
	elif (hour==13 or hour==14):
		bAnalyze = 1
	if bAnalyze==1:
		if param_config['Analyze']==0:
			bAnalyze = 0

	value = 0
	if bAnalyze==1:
		if exgCount==0:
			if not bBigChange:
				value = internal.ts_common.ts_analyze_data(exUrl, code, sarr, priceList, contPrice)
				if value==-1:
					time.sleep(slpTime)
					continue
				handle_price(priceList)
			exgCount += slpTime
		elif exgCount>=30:
			exgCount = 0
		else:
			exgCount += slpTime
	print("~~~~~~~~~~~~~~~~~~~~~\n")

	if (hour<9 or hour>15 or hour==12):
		break
	elif (hour==9 and minute<15):
		break
	elif (hour==15 and minute>0):
		break
	elif (hour==11 and minute>30):
		break

	time.sleep(slpTime)
