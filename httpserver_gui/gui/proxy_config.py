#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理设置界面
"""

import tkinter as tk
from tkinter import ttk, messagebox


class ProxyConfigFrame(ttk.Frame):
    """代理设置面板"""

    def __init__(self, master, config_manager, server_manager):
        super().__init__(master)
        self.config_manager = config_manager
        self.server_manager = server_manager
        self._create_widgets()
        self._load_config()

    def _create_widgets(self):
        proxy_frame = ttk.LabelFrame(self, text="代理服务状态", padding=15)
        proxy_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(proxy_frame, text="服务状态:", foreground='#666').grid(
            row=0, column=0, sticky=tk.W, pady=5)
        self.service_status_label = ttk.Label(proxy_frame, text="已停止", foreground='#e74c3c',
                                               font=('Microsoft YaHei', 10, 'bold'))
        self.service_status_label.grid(row=0, column=1, sticky=tk.W, pady=5)

        ttk.Label(proxy_frame, text="HTTP代理端口:", foreground='#666').grid(
            row=1, column=0, sticky=tk.W, pady=5)
        self.http_port_label = ttk.Label(proxy_frame, text="8080")
        self.http_port_label.grid(row=1, column=1, sticky=tk.W, pady=5)

        ttk.Label(proxy_frame, text="SOCKS5代理端口:", foreground='#666').grid(
            row=2, column=0, sticky=tk.W, pady=5)
        self.socks_port_label = ttk.Label(proxy_frame, text="1080")
        self.socks_port_label.grid(row=2, column=1, sticky=tk.W, pady=5)

        ttk.Label(proxy_frame, text="用户认证:", foreground='#666').grid(
            row=3, column=0, sticky=tk.W, pady=5)
        self.auth_status_label = ttk.Label(proxy_frame, text="已启用")
        self.auth_status_label.grid(row=3, column=1, sticky=tk.W, pady=5)

        ttk.Label(proxy_frame, text="监听地址:", foreground='#666').grid(
            row=4, column=0, sticky=tk.W, pady=5)
        self.listen_label = ttk.Label(proxy_frame, text="0.0.0.0")
        self.listen_label.grid(row=4, column=1, sticky=tk.W, pady=5)

        ttk.Label(proxy_frame, text="IP限制:", foreground='#666').grid(
            row=5, column=0, sticky=tk.W, pady=5)
        self.ip_restrict_label = ttk.Label(proxy_frame, text="未启用")
        self.ip_restrict_label.grid(row=5, column=1, sticky=tk.W, pady=5)

        # 快速操作
        action_frame = ttk.LabelFrame(self, text="快速操作", padding=15)
        action_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(action_frame, text="启动代理服务", command=self._start_service).pack(
            side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="停止代理服务", command=self._stop_service).pack(
            side=tk.LEFT, padx=5)

        # 使用说明
        help_frame = ttk.LabelFrame(self, text="使用说明", padding=15)
        help_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        help_text = """代理服务器使用说明：

HTTP/HTTPS 代理：
  支持浏览器直接配置使用，可以访问HTTP和HTTPS网站
  浏览器设置：代理类型选择HTTP，填写服务器IP和端口

SOCKS5 代理：
  支持更多应用场景，如游戏、聊天工具等
  代理类型选择SOCKS5，填写服务器IP和端口

用户认证：
  启用后连接代理需要输入用户名和密码
  在「用户管理」中添加和管理用户账号

IP限制：
  在「IP限制」页面配置白名单或黑名单
  实时生效，无需重启服务

连接监控：
  在「连接监控」页面查看当前在线用户和流量统计
  可以手动断开指定用户连接

注意：
  代理服务需要在「服务器配置」中设置端口并启动服务
  修改配置后需要重启服务才能生效"""

        help_text_widget = tk.Text(help_frame, height=15, wrap=tk.WORD,
                                    font=('Microsoft YaHei', 9),
                                    foreground='#666', bg='#f5f5f5',
                                    relief=tk.FLAT)
        help_text_widget.insert(tk.END, help_text)
        help_text_widget.configure(state=tk.DISABLED)
        help_text_widget.pack(fill=tk.BOTH, expand=True)

        # 定期更新状态
        self._update_status()

    def _update_status(self):
        """更新服务状态显示"""
        try:
            status = self.server_manager.get_service_status()
            running = status.get('running', False)

            if running:
                self.service_status_label.configure(text="运行中", foreground='#27ae60')
            else:
                self.service_status_label.configure(text="已停止", foreground='#e74c3c')

            config = self.config_manager.get_server_config()
            self.http_port_label.configure(
                text=str(config.get('http_proxy_port', 8080))
                if config.get('enable_http_proxy', True) else "未启用")
            self.socks_port_label.configure(
                text=str(config.get('socks_proxy_port', 1080))
                if config.get('enable_socks_proxy', True) else "未启用")
            self.auth_status_label.configure(
                text="已启用" if config.get('proxy_auth_required', True) else "未启用")
            self.listen_label.configure(text=config.get('listen_address', '0.0.0.0'))
            self.ip_restrict_label.configure(
                text="已启用" if config.get('enable_ip_restriction', False) else "未启用")
        except Exception:
            pass

        self.after(2000, self._update_status)

    def _load_config(self):
        pass

    def _start_service(self):
        success, msg = self.server_manager.start_service()
        if success:
            messagebox.showinfo("成功", msg)
        else:
            messagebox.showerror("错误", msg)

    def _stop_service(self):
        if messagebox.askyesno("确认", "确定要停止代理服务吗？"):
            success, msg = self.server_manager.stop_service()
            if success:
                messagebox.showinfo("成功", msg)
            else:
                messagebox.showerror("错误", msg)
