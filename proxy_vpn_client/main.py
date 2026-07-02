#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理VPN客户端
支持 HTTP/SOCKS5代理 + 系统一键代理 + 流量监控
"""

import sys
import os
import tkinter as tk
from tkinter import messagebox

# 添加路径
if getattr(sys, 'frozen', False):
    base_path = os.path.dirname(sys.executable)
else:
    base_path = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, base_path)

from main_gui import ProxyVPNClient


def main():
    """主程序入口"""
    try:
        root = tk.Tk()
        app = ProxyVPNClient(root)
        root.mainloop()
    except Exception as e:
        try:
            messagebox.showerror("错误", f"程序启动失败: {str(e)}")
        except Exception:
            print(f"程序启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
