# -*- coding: utf-8 -*-
"""
Created on 2021-12-13 16:29:25
---------
@summary: 股票代码 code 格式化
---------
@author: yangyx01
"""
import re


def format_stock_code(x, special=""):
    """
    股票代码 code 格式化
    @param x:
    @param special:
    @return:
    """
    x = str(x)
    x = "".join(filter(str.isdigit, x))

    stock_len = 6
    if special:
        if "行业" in special or "概念" in special:
            return '%s.TI' % x.zfill(stock_len)
        elif special == "港股":
            match = re.search(r"(\d+)", x, re.S | re.M)
            return '%s.HK' % match.group(1).zfill(5) if match else x
        elif special == "场外基金" or special == "热基":
            return '%s.OF' % x.zfill(stock_len)
        elif special == "可转债":
            if x.startswith('11'):
                return '%s.SH' % x.zfill(stock_len)
            if x.startswith('12'):
                return '%s.SZ' % x.zfill(stock_len)
    if not x[0].isdigit():
        return x.upper()
    if x.startswith(('920', '8', '4')):
        return '%s.BJ' % x.zfill(stock_len)
    if x.startswith(('5', '6', '900')):
        return '%s.SH' % x.zfill(stock_len)
    return '%s.SZ' % x.zfill(stock_len)

def a_symbol_verify(x):
    parts = str(x).upper().split(".")
    return not x[-1].isdigit() or len(parts) == 2


def symbol_verify(x):
    ss = x.split(",")
    if len(ss) > 1:
        if a_symbol_verify(ss[0]):
            return x
        else:
            raise '请按照 "000001.SZ,000001.SZ,000001.SZ" 格式传入symbol'
    else:
        if a_symbol_verify(x):
            return x
        else:
            raise '请按照 "000001.SZ" 格式传入symbol'


def verify_stock_or_index(x):
    """
    判断代码是否是 股票 True  指数 False
    @param x:
    @return:
    """
    x = str(x).upper()
    if x.startswith(('39', '30')) and x.endswith('SZ'):
        return True
    elif x.startswith('0') and x.endswith('SH'):
        return False
    elif x.startswith('0') and x.endswith('SZ'):
        return True
    elif x.endswith("SH"):
        return False
    # elif x.startswith('6') and x.endswith('SH'):
    #     return True
    return not (x.startswith('9') and x.endswith('CSI'))


if __name__ == '__main__':
    # s = symbol_verify("13.SH")
    # # s = symbol_verify("sh13")
    # s = symbol_verify("sz000001")
    # s = symbol_verify("000001.SZ")
    # s = symbols_f("000001", special="港股")
    # s = verify_stock_or_index(x="399005.SZ")
    s = format_stock_code(x="sz92052")
    print(s)
