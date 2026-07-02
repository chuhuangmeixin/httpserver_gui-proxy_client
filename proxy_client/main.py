#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理连接工具
支持 HTTP/HTTPS 代理和 SOCKS5 代理连接测试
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

from main_gui import ProxyClientApp


def main():
    """主程序入口"""
    try:
        root = tk.Tk()
        app = ProxyClientApp(root)
        root.mainloop()
    except Exception as e:
        try:
            messagebox.showerror("错误", f"程序启动失败: {str(e)}")
        except Exception:
            print(f"程序启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
