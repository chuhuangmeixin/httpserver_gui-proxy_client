#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IKEv2 VPN 服务器管理工具
带GUI界面的IKEv2服务器管理系统
"""

import sys
import os
import tkinter as tk
from tkinter import ttk, messagebox

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.main_window import MainWindow


def main():
    """主程序入口"""
    try:
        root = tk.Tk()
        app = MainWindow(root)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("错误", f"程序启动失败: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
