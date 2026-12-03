#!/usr/bin/env python
# -*- coding: utf-8 -*-
import time, random, io
from internal._py2shims import *
import urllib2, gzip, StringIO, json


def em_listing_date(page=1, page_size=100):
    """
    东方财富 /qt/clist/get 封装
    返回 list[{'code':..., 'name':..., 'list_date':...}]
    """
    # 1. 构造 URL
    url = ('https://push2.eastmoney.com/api/qt/clist/get'
           '?pn={pn}&pz={pz}&po=0&np=1&fltt=2&invt=2&fid=f12'
           '&fs=m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23'
           '&fields=f12,f14,f26').format(pn=page, pz=page_size)

    # 2. 构造请求头（复用你的字段）
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) Gecko/20100101 Firefox/144.0',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Connection': 'keep-alive',
        #'Cookie': 'qgqp_b_id=b880843742742a7f49a576c11a728230; st_nvi=87e-w8oYaqJ7x6e27GsNye7a5; nid=0ad6accfad522419bfd1e654fa68a91c; nid_create_time=1755509130949; gvi=lduyfvyT0zodjw805yzhD88ac; gvi_create_time=1755509130949; st_si=43873508154114; fullscreengg=1; fullscreengg2=1; st_sn=4; st_psi=20251101235601163-113200301321-5318610075; st_asi=delete; st_pvi=84552216549066; st_sp=2025-08-18%2017%3A25%3A29; st_inirUrl=https%3A%2F%2Fcn.bing.com%2F'
		'Cookie': 'qgqp_b_id=2503efb53539739e0f429c1f2172940c; st_nvi=L9ivIzCnC7DDaZ9GgPEYycf7a; nid=0d329536f2c1c13bbc5a8c251ef26f4c; nid_create_time=1760449265379; gvi=MHk2Z5b-oEQMKsP-fesgza3d8; gvi_create_time=1760449265379; mtp=1; ct=aM0MYkxEjRwJbIzX27hlAM-id2ExtkV8Ts4b4HBuzDntmOQrnJPBb1Li9N8ugYOLeIupJqfqMgc4opDeCkJWvQ21W5qneCjn2BWGsHi6ahYYownILNhfbDPxqy8sv7DZIea6FXBLFbRv6LOjtuCMHkmrVF9Ym2feP8lXv-YKi8A; ut=FobyicMgeV49XUj9B_m01U44h6chReWJ-_KXt5RM7c9yX8ghIRMDK43ptCo7Pzh9Pcie2j6q4bwxYXso7Ck--2kVdc4OV3pQYAQ6Ltz4ua5OcxInfn4eP3kJ5uGx8JKgQ2G1GV1Zp7dwFpi6uYxK1zqPVRlz0jmluXsmP3lquHevK7ITDi9zcr7p4oMBiEIAvDABrgh8VGDzcI0Td07cUb3HHXkaBR9H-C3WiCKvwb6cawv1H9Xg3fkABwY0ChejD2Q9asVrx7jiLdWCm2ydoRusSMTVdnNh; pi=6100112247957528%3Byudingding6197%3Bgoutou%3By2zolpxtr%2F%2FkpYQ4k0bYElQB8OzNvOu19WbfSfim7qbRVwnoDP40Sx%2BJKHEMMoxA3dfm2t2JAXjO5eZvabHjgri%2FFHEUY7XocCW6x7nvrBtdhKJUqBxTHihx%2FrVCoRv4kqudb9kR%2FqoFK0wvzVdl6jGk6tLMFt99Aw6GUH6UHMTIUV%2BGKvxn50Ntem5rQxeI8vmTSbK7%3BvZ4RRjyqkORvhx3865EA1N%2BWBqEGpT%2BjsywCxQwh488rxBsf1N4xcak13KNJn%2FUjr%2FrySvG1jIDhRJ2jO2LCWC8WwilIWesK3Ie%2BmNCWQ4TuO6frJGXj3lIv09RWRlho5jr1Np6H5RigEQ1JzcEjzGuYUFbJ6g%3D%3D; uidal=6100112247957528goutou; sid=4725419; vtpst=|; websitepoptg_api_time=1760631305796; fullscreengg=1; fullscreengg2=1; st_si=56772316201127; st_asi=delete; wsc_checkuser_ok=1; st_pvi=16993610300324; st_sp=2025-10-14%2021%3A41%3A12; st_inirUrl=https%3A%2F%2Fpassport2.eastmoney.com%2F; st_sn=5; st_psi=20251017095440642-113200301321-0662309624'
   }

    # 3. 发请求
    data = ''
    resp = None
    LOOP_COUNT = 0
    while LOOP_COUNT<3:
        try:
            req = urllib2.Request(url, headers=headers)
            resp = urllib2.urlopen(req, timeout=10)
            data = resp.read()
        except Exception as e:
            if LOOP_COUNT==2:
                print("Error:", e)
            LOOP_COUNT += 1
            time.sleep(1)
            continue
        else:
            break
    if resp is None:
        print("DFCF get listdate fail", curpage)
        exit(1)
    # 4. 解压 gzip（服务器几乎必然返回 gzip）
    if resp.headers.get('Content-Encoding') == 'gzip':
        data = gzip.GzipFile(fileobj=StringIO.StringIO(data)).read()

    # 5. 解析 json
    j = json.loads(data)
    if j['data'] is None:
        return -1, None
    diff = j['data']['diff']
    #return 0, diff
    clean = [d for d in diff if d.get('f26') != '-']
    return 0, [{'code': d['f12'], 'name': d['f14'], 'list_date': d['f26']} for d in clean]

# 6. 演示
if __name__ == '__main__':
	all_data = []
	start = 10
	fn = "_shangshi_%d_%d.json" %(start+1, start+5)
	for i in range(1, 6):
		idx = i+start
		print("fetch dfcf i=", idx)
		ret, lst = em_listing_date(page=idx, page_size=100)
		if ret==-1:
			break
		all_data.extend(lst)
		time.sleep(random.uniform(13.0, 15.2))
		#print i

	#file = open('shangshi.json','w',encoding='utf-8')
	#json.dump(lst,file)
	with io.open(fn, 'w', encoding='utf-8') as f:
		f.write(json.dumps(all_data, ensure_ascii=False, indent=2))
	#for item in lst:
	#	print item['f12'], item['f14'], item['f26']