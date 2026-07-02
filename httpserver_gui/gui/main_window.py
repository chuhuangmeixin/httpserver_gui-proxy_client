#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import queue

from core.config_manager import ConfigManager
from core.proxy_server_manager import ProxyServerManager
from gui.user_management import UserManagementFrame
from gui.server_config import ServerConfigFrame
from gui.connection_monitor import ConnectionMonitorFrame
from gui.ip_restriction import IPRestrictionFrame
from gui.proxy_config import ProxyConfigFrame


class MainWindow:
    """主窗口类"""

    def __init__(self, root):
        self.root = root
        self.root.title("代理服务器管理工具")
        self.root.geometry("1000x700")
        self.root.minsize(900, 600)

        self.config_manager = ConfigManager()
        self.server_manager = ProxyServerManager(self.config_manager)

        self._status_queue = queue.Queue()
        self._monitoring = False

        self._setup_style()
        self._create_widgets()
        self._start_status_monitor()
        self._process_status_queue()

    def _setup_style(self):
        style = ttk.Style()
        available_themes = style.theme_names()
        if 'vista' in available_themes:
            style.theme_use('vista')
        elif 'clam' in available_themes:
            style.theme_use('clam')

        style.configure('TLabel', font=('Microsoft YaHei', 10))
        style.configure('TButton', font=('Microsoft YaHei', 10), padding=5)
        style.configure('TEntry', font=('Microsoft YaHei', 10))
        style.configure('TCombobox', font=('Microsoft YaHei', 10))
        style.configure('Treeview', font=('Microsoft YaHei', 9), rowheight=28)
        style.configure('Treeview.Heading', font=('Microsoft YaHei', 10, 'bold'))
        style.configure('TNotebook.Tab', font=('Microsoft YaHei', 10), padding=[15, 8])
        style.configure('TLabelFrame.Label', font=('Microsoft YaHei', 10, 'bold'))

    def _create_widgets(self):
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill=tk.X, padx=10, pady=(10, 5))

        title_label = ttk.Label(top_frame, text="代理服务器管理工具",
                                 font=('Microsoft YaHei', 18, 'bold'))
        title_label.pack(side=tk.LEFT, padx=5)

        self.status_label = ttk.Label(top_frame, text="● 服务已停止",
                                       foreground='#e74c3c',
                                       font=('Microsoft YaHei', 11, 'bold'))
        self.status_label.pack(side=tk.RIGHT, padx=5)

        btn_frame = ttk.Frame(top_frame)
        btn_frame.pack(side=tk.RIGHT, padx=10)

        self.start_btn = ttk.Button(btn_frame, text="启动服务", command=self._start_service)
        self.start_btn.pack(side=tk.LEFT, padx=3)

        self.stop_btn = ttk.Button(btn_frame, text="停止服务", command=self._stop_service, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=3)

        self.restart_btn = ttk.Button(btn_frame, text="重启服务", command=self._restart_service, state=tk.DISABLED)
        self.restart_btn.pack(side=tk.LEFT, padx=3)

        ttk.Separator(self.root, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=10, pady=5)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.proxy_config_frame = ProxyConfigFrame(self.notebook, self.config_manager, self.server_manager)
        self.user_frame = UserManagementFrame(self.notebook, self.config_manager, self.server_manager)
        self.server_frame = ServerConfigFrame(self.notebook, self.config_manager, self.server_manager)
        self.monitor_frame = ConnectionMonitorFrame(self.notebook, self.config_manager, self.server_manager)
        self.ip_frame = IPRestrictionFrame(self.notebook, self.config_manager, self.server_manager)

        self.notebook.add(self.proxy_config_frame, text="代理设置")
        self.notebook.add(self.user_frame, text="用户管理")
        self.notebook.add(self.server_frame, text="服务器配置")
        self.notebook.add(self.monitor_frame, text="连接监控")
        self.notebook.add(self.ip_frame, text="IP限制")

        status_bar = ttk.Frame(self.root)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        self.info_label = ttk.Label(status_bar, text="就绪", anchor=tk.W)
        self.info_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=3)

        self.connections_label = ttk.Label(status_bar, text="连接数: 0", anchor=tk.E)
        self.connections_label.pack(side=tk.RIGHT, padx=10, pady=3)

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _start_status_monitor(self):
        self._monitoring = True
        self._monitor_thread = threading.Thread(target=self._monitor_status, daemon=True)
        self._monitor_thread.start()

    def _process_status_queue(self):
        try:
            while not self._status_queue.empty():
                status = self._status_queue.get_nowait()
                self._update_status_ui(status)
        except queue.Empty:
            pass
        except Exception as e:
            print(f"状态队列处理错误: {e}")

        if self._monitoring:
            self.root.after(1000, self._process_status_queue)

    def _monitor_status(self):
        while self._monitoring:
            try:
                status = self.server_manager.get_service_status()
                self._status_queue.put(status)
            except Exception as e:
                print(f"状态监控错误: {e}")

            time.sleep(3)

    def _update_status_ui(self, status):
        running = status.get('running', False)
        connections = status.get('connections', 0)
        message = status.get('message', '')

        if running:
            self.status_label.configure(text="● 服务运行中", foreground='#27ae60')
            self.start_btn.configure(state=tk.DISABLED)
            self.stop_btn.configure(state=tk.NORMAL)
            self.restart_btn.configure(state=tk.NORMAL)
        else:
            self.status_label.configure(text="● 服务已停止", foreground='#e74c3c')
            self.start_btn.configure(state=tk.NORMAL)
            self.stop_btn.configure(state=tk.DISABLED)
            self.restart_btn.configure(state=tk.DISABLED)

        self.connections_label.configure(text=f"连接数: {connections}")

    def _deploy_config(self):
        success, msg = self.server_manager.deploy_config()
        if not success:
            messagebox.showerror("错误", f"部署配置失败: {msg}")
        return success

    def _start_service(self):
        if not self._deploy_config():
            return

        success, msg = self.server_manager.start_service()
        if success:
            self.info_label.configure(text="服务启动成功")
            messagebox.showinfo("成功", msg)
        else:
            messagebox.showerror("错误", msg)

    def _stop_service(self):
        if messagebox.askyesno("确认", "确定要停止服务吗？"):
            success, msg = self.server_manager.stop_service()
            if success:
                self.info_label.configure(text="服务已停止")
                messagebox.showinfo("成功", msg)
            else:
                messagebox.showerror("错误", msg)

    def _restart_service(self):
        if messagebox.askyesno("确认", "确定要重启服务吗？"):
            self._deploy_config()
            success, msg = self.server_manager.restart_service()
            if success:
                self.info_label.configure(text="服务已重启")
                messagebox.showinfo("成功", msg)
            else:
                messagebox.showerror("错误", msg)

    def _on_close(self):
        if self.server_manager.get_service_status().get('running', False):
            if not messagebox.askyesno("确认", "服务正在运行，确定要退出吗？"):
                return
            self.server_manager.stop_service()

        self._monitoring = False
        self.root.destroy()
