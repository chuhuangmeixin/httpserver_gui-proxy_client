#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
服务器配置界面
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os

from utils.ip_utils import is_valid_ip, is_valid_port, is_valid_domain, get_local_ips


class ServerConfigFrame(ttk.Frame):
    """服务器配置面板"""

    def __init__(self, master, config_manager, server_manager):
        super().__init__(master)
        self.config_manager = config_manager
        self.server_manager = server_manager
        self._create_widgets()
        self._load_config()

    def _create_widgets(self):
        canvas = tk.Canvas(self, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=canvas.yview)
        self.scrollable_frame = ttk.Frame(canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10), pady=10)

        self._create_basic_settings()
        self._create_proxy_settings()
        self._create_cert_settings()
        self._create_save_buttons()

    def _create_basic_settings(self):
        frame = ttk.LabelFrame(self.scrollable_frame, text="基本设置", padding=10)
        frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(frame, text="服务器域名:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.domain_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.domain_var, width=30).grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        ttk.Label(frame, text="（服务器域名或公网IP）", foreground='gray').grid(row=0, column=2, sticky=tk.W, pady=5)

        ttk.Label(frame, text="监听地址:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.listen_var = tk.StringVar()
        listen_frame = ttk.Frame(frame)
        listen_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=5)

        self.listen_combo = ttk.Combobox(
            listen_frame, textvariable=self.listen_var, width=27,
            values=['0.0.0.0', '127.0.0.1'] + get_local_ips()
        )
        self.listen_combo.pack(side=tk.LEFT)
        ttk.Label(frame, text="（0.0.0.0 表示所有地址都可访问）", foreground='gray').grid(row=1, column=2, sticky=tk.W, pady=5)

    def _create_proxy_settings(self):
        frame = ttk.LabelFrame(self.scrollable_frame, text="代理服务设置", padding=10)
        frame.pack(fill=tk.X, padx=5, pady=5)

        self.enable_http_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="启用 HTTP/HTTPS 代理", variable=self.enable_http_var).grid(
            row=0, column=0, sticky=tk.W, pady=5, padx=5)

        ttk.Label(frame, text="HTTP代理端口:").grid(row=0, column=1, sticky=tk.E, pady=5)
        self.http_port_var = tk.StringVar(value='8080')
        ttk.Entry(frame, textvariable=self.http_port_var, width=10).grid(row=0, column=2, sticky=tk.W, pady=5, padx=5)

        self.enable_socks_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="启用 SOCKS5 代理", variable=self.enable_socks_var).grid(
            row=1, column=0, sticky=tk.W, pady=5, padx=5)

        ttk.Label(frame, text="SOCKS5端口:").grid(row=1, column=1, sticky=tk.E, pady=5)
        self.socks_port_var = tk.StringVar(value='1080')
        ttk.Entry(frame, textvariable=self.socks_port_var, width=10).grid(row=1, column=2, sticky=tk.W, pady=5, padx=5)

        self.enable_auth_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="启用用户认证（需要用户名密码）", variable=self.enable_auth_var).grid(
            row=2, column=0, columnspan=3, sticky=tk.W, pady=5, padx=5)

        ttk.Label(frame, text="提示：HTTP代理支持浏览器直接配置使用，SOCKS5支持更多应用场景",
                  foreground='gray').grid(row=3, column=0, columnspan=3, sticky=tk.W, pady=5, padx=5)

    def _create_cert_settings(self):
        frame = ttk.LabelFrame(self.scrollable_frame, text="IKEv2证书设置（可选，用于Linux部署）", padding=10)
        frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(frame, text="服务器证书:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.cert_file_var = tk.StringVar()
        cert_frame = ttk.Frame(frame)
        cert_frame.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        ttk.Entry(cert_frame, textvariable=self.cert_file_var, width=35).pack(side=tk.LEFT)
        ttk.Button(cert_frame, text="浏览", command=lambda: self._browse_file(self.cert_file_var)).pack(side=tk.LEFT, padx=5)

        ttk.Label(frame, text="私钥文件:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.key_file_var = tk.StringVar()
        key_frame = ttk.Frame(frame)
        key_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=5)
        ttk.Entry(key_frame, textvariable=self.key_file_var, width=35).pack(side=tk.LEFT)
        ttk.Button(key_frame, text="浏览", command=lambda: self._browse_file(self.key_file_var)).pack(side=tk.LEFT, padx=5)

        ttk.Button(frame, text="生成自签名证书", command=self._generate_certificates).grid(
            row=2, column=0, columnspan=2, sticky=tk.W, pady=10, padx=5)

        ttk.Label(frame, text="（用于部署到Linux的strongSwan服务器）", foreground='gray').grid(
            row=2, column=2, sticky=tk.W, pady=10)

    def _create_save_buttons(self):
        btn_frame = ttk.Frame(self.scrollable_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=15)

        ttk.Button(btn_frame, text="保存配置", command=self._save_config, width=20).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="重置", command=self._load_config, width=15).pack(side=tk.RIGHT, padx=5)

    def _browse_file(self, var):
        filename = filedialog.askopenfilename(
            title="选择文件",
            filetypes=[("PEM文件", "*.pem"), ("所有文件", "*.*")]
        )
        if filename:
            var.set(filename)

    def _load_config(self):
        config = self.config_manager.get_server_config()

        self.domain_var.set(config.get('server_domain', 'proxy.example.com'))
        self.listen_var.set(config.get('listen_address', '0.0.0.0'))
        self.enable_http_var.set(config.get('enable_http_proxy', True))
        self.http_port_var.set(str(config.get('http_proxy_port', 8080)))
        self.enable_socks_var.set(config.get('enable_socks_proxy', True))
        self.socks_port_var.set(str(config.get('socks_proxy_port', 1080)))
        self.enable_auth_var.set(config.get('proxy_auth_required', True))
        self.cert_file_var.set(config.get('cert_file', ''))
        self.key_file_var.set(config.get('key_file', ''))

    def _save_config(self):
        try:
            domain = self.domain_var.get().strip()
            if domain and not is_valid_domain(domain) and not is_valid_ip(domain):
                messagebox.showerror("错误", "服务器域名格式不正确")
                return

            listen = self.listen_var.get().strip()
            if listen and not is_valid_ip(listen):
                messagebox.showerror("错误", "监听地址格式不正确")
                return

            http_port = self.http_port_var.get().strip()
            if self.enable_http_var.get() and not is_valid_port(http_port):
                messagebox.showerror("错误", "HTTP代理端口格式不正确")
                return

            socks_port = self.socks_port_var.get().strip()
            if self.enable_socks_var.get() and not is_valid_port(socks_port):
                messagebox.showerror("错误", "SOCKS5端口格式不正确")
                return

            config = self.config_manager.get_server_config()
            config['server_domain'] = domain
            config['listen_address'] = listen
            config['enable_http_proxy'] = self.enable_http_var.get()
            config['http_proxy_port'] = int(http_port) if http_port else 8080
            config['enable_socks_proxy'] = self.enable_socks_var.get()
            config['socks_proxy_port'] = int(socks_port) if socks_port else 1080
            config['proxy_auth_required'] = self.enable_auth_var.get()
            config['cert_file'] = self.cert_file_var.get().strip()
            config['key_file'] = self.key_file_var.get().strip()

            if self.config_manager.save_server_config(config):
                self.server_manager.deploy_config()
                messagebox.showinfo("成功", "配置已保存\n\n如服务正在运行，新配置将在下次启动时生效")
            else:
                messagebox.showerror("错误", "保存配置失败")

        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败: {str(e)}")

    def _generate_certificates(self):
        domain = self.domain_var.get().strip()
        if not domain:
            messagebox.showerror("错误", "请先填写服务器域名")
            return

        if messagebox.askyesno("确认", f"将为域名 {domain} 生成自签名证书？\n\n仅用于部署到Linux strongSwan服务器"):
            success, msg = self.server_manager.generate_certificates(domain)
            if success:
                cert_dir = os.path.join(self.config_manager.config_dir, 'certificates')
                self.cert_file_var.set(os.path.join(cert_dir, 'server-cert.pem'))
                self.key_file_var.set(os.path.join(cert_dir, 'server-key.pem'))
                self._save_config()
                messagebox.showinfo("成功", msg)
            else:
                messagebox.showerror("错误", msg)
