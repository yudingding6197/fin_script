#!/usr/bin/python
from __future__ import print_function
from struct import *

def exactStock(fileName):
	ofile = open(fileName,'rb')
	buf=ofile.read()
	ofile.close()
	num=len(buf)
	no=num/32
	b=0
	e=32
	items = list() 
	for i in range(int(no)):
		a=unpack('IIIIIfII',buf[b:e])
		year = int(a[0]/10000);
		m = int((a[0]%10000)/100);
		month = str(m);
		if m <10 :
			month = "0" + month;
		d = (a[0]%10000)%100;
		day=str(d);
		if d< 10 :
			day = "0" + str(d);
		dd = str(year)+"-"+month+"-"+day
		openPrice = a[1]/100.0
		high = a[2]/100.0
		low =  a[3]/100.0
		close = a[4]/100.0
		amount = a[5]/10.0
		vol = a[6]
		unused = a[7]
		if i == 0:
			preClose = close
		ratio = round((close - preClose)/preClose*100, 2)
		preClose = close
		item=[fileName[2:8], dd, str(openPrice), str(high), str(low), str(close), str(ratio), str(amount), str(vol)]
		print(item)
		items.append(item)
		b=b+32
		e=e+32
	return items

exactStock('sz300562.day')
