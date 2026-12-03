#!/usr/bin/env python
# -*- coding:utf8 -*-
from __future__ import print_function
import sys
import re
import os
import time
import string
import datetime

def spc_round2(value,bit):
	# Python 3: / 是浮点除法，原来依赖 Python 2 整数除法
	# 改成 // 保持整数除法语义
	b = int(value*10000)
	b1 = b+51
	j = b1//100
	rd_val = float(j)/100
	return rd_val
	
if __name__=="__main__":
	print("Math")