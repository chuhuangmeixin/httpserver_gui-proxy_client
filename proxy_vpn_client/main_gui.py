#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理VPN客户端 - 主界面
支持 HTTP/SOCKS5 代理 + 系统一键代理 + 流量监控
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import time
import queue
from datetime import datetime

from config_manager import ConfigManager
from proxy_tester import ProxyTester
from system_proxy import SystemProxyManager


class ProxyVPNClient:
    """代理VPN客户端主应用"""

    def __init__(self, root):
        self.root = root
        self.root.title("代理VPN客户端 - 一键代理")
        self.root.geometry("650x720")
        self.root.minsize(600, 680)

        self.config_manager = ConfigManager()
        self.proxy_tester = ProxyTester()
        self.system_proxy = SystemProxyManager()

        self._test_queue = queue.Queue()
        self._testing = False
        self._proxy_enabled = False
        self._traffic_monitoring = False
        self._last_traffic = None

        self._setup_style()
        self._create_widgets()
        self._load_current_profile()
        self._check_system_proxy_status()
        self._process_queue()
        self._start_traffic_monitor()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_style(self):
        style = ttk.Style()
        available_themes = style.theme_names()
        if 'vista' in available_themes:
            style.theme_use('vista')
        elif 'clam' in available_themes:
            style.theme_use('clam')

        style.configure('TLabel', font=('Microsoft YaHei', 10))
        style.configure('TButton', font=('Microsoft YaHei', 10), padding=6)
        style.configure('TEntry', font=('Microsoft YaHei', 10))
        style.configure('TCombobox', font=('Microsoft YaHei', 10))
        style.configure('TNotebook.Tab', font=('Microsoft YaHei', 10), padding=[12, 8])
        style.configure('TLabelFrame.Label', font=('Microsoft YaHei', 10, 'bold'))
        style.configure('Big.TButton', font=('Microsoft YaHei', 14, 'bold'), padding=15)
        style.configure('Status.TLabel', font=('Microsoft YaHei', 11, 'bold'))

    def _create_widgets(self):
        # 顶部状态栏
        status_bar = tk.Frame(self.root, bg='#2c3e50', height=70)
        status_bar.pack(fill=tk.X)
        status_bar.pack_propagate(False)

        self.status_icon = tk.Label(status_bar, text="●", font=('Arial', 24),
                                     bg='#2c3e50', fg='#e74c3c')
        self.status_icon.pack(side=tk.LEFT, padx=(20, 10), pady=15)

        status_info = tk.Frame(status_bar, bg='#2c3e50')
        status_info.pack(side=tk.LEFT, pady=12)

        self.status_title = tk.Label(status_info, text="代理未连接",
                                      font=('Microsoft YaHei', 14, 'bold'),
                                      bg='#2c3e50', fg='white')
        self.status_title.pack(anchor=tk.W)

        self.status_detail = tk.Label(status_info, text="点击下方按钮连接代理",
                                       font=('Microsoft YaHei', 9),
                                       bg='#2c3e50', fg='#bdc3c7')
        self.status_detail.pack(anchor=tk.W, pady=(2, 0))

        # 一键连接按钮
        self.connect_btn = tk.Button(
            status_bar, text="一键连接",
            font=('Microsoft YaHei', 13, 'bold'),
            bg='#27ae60', fg='white',
            activebackground='#2ecc71', activeforeground='white',
            relief=tk.FLAT, padx=25, pady=8, cursor='hand2',
            command=self._toggle_proxy
        )
        self.connect_btn.pack(side=tk.RIGHT, padx=20, pady=15)

        # 主内容区
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 选项卡1: 代理设置
        self.settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.settings_frame, text="代理设置")
        self._create_settings_tab(self.settings_frame)

        # 选项卡2: 连接测试
        self.test_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.test_frame, text="连接测试")
        self._create_test_tab(self.test_frame)

        # 选项卡3: 流量监控
        self.traffic_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.traffic_frame, text="流量监控")
        self._create_traffic_tab(self.traffic_frame)

        # 底部状态栏
        bottom_bar = ttk.Frame(self.root)
        bottom_bar.pack(fill=tk.X, side=tk.BOTTOM)

        self.info_label = ttk.Label(bottom_bar, text="就绪", anchor=tk.W)
        self.info_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=15, pady=5)

        self.system_proxy_label = ttk.Label(bottom_bar, text="系统代理: 未启用", anchor=tk.E)
        self.system_proxy_label.pack(side=tk.RIGHT, padx=15, pady=5)

    def _create_settings_tab(self, parent):
        """创建代理设置选项卡"""
        # 配置文件选择
        profile_frame = ttk.LabelFrame(parent, text="配置文件", padding=10)
        profile_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(profile_frame, text="选择配置:").pack(side=tk.LEFT)
        self.profile_var = tk.StringVar()
        self.profile_combo = ttk.Combobox(
            profile_frame, textvariable=self.profile_var, width=18, state='readonly')
        self.profile_combo.pack(side=tk.LEFT, padx=5)
        self.profile_combo.bind('<<ComboboxSelected>>', self._on_profile_change)

        ttk.Button(profile_frame, text="保存", command=self._save_profile, width=8).pack(side=tk.RIGHT, padx=3)
        ttk.Button(profile_frame, text="另存为", command=self._save_as_profile, width=8).pack(side=tk.RIGHT, padx=3)
        ttk.Button(profile_frame, text="删除", command=self._delete_profile, width=8).pack(side=tk.RIGHT, padx=3)

        # 代理设置
        config_frame = ttk.LabelFrame(parent, text="代理服务器设置", padding=15)
        config_frame.pack(fill=tk.X, padx=10, pady=5)

        # 代理类型
        ttk.Label(config_frame, text="代理类型:").grid(row=0, column=0, sticky=tk.W, pady=8)
        self.proxy_type_var = tk.StringVar(value='HTTP')
        type_frame = ttk.Frame(config_frame)
        type_frame.grid(row=0, column=1, columnspan=3, sticky=tk.W, pady=8, padx=5)

        ttk.Radiobutton(type_frame, text="HTTP / HTTPS 代理",
                        variable=self.proxy_type_var, value='HTTP').pack(side=tk.LEFT, padx=(0, 20))
        ttk.Radiobutton(type_frame, text="SOCKS5 代理",
                        variable=self.proxy_type_var, value='SOCKS5').pack(side=tk.LEFT)

        # 服务器地址
        ttk.Label(config_frame, text="服务器地址:").grid(row=1, column=0, sticky=tk.W, pady=8)
        self.host_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.host_var, width=25).grid(
            row=1, column=1, sticky=tk.W, pady=8, padx=5)

        ttk.Label(config_frame, text="端口:").grid(row=1, column=2, sticky=tk.E, pady=8)
        self.port_var = tk.StringVar(value='8080')
        ttk.Entry(config_frame, textvariable=self.port_var, width=10).grid(
            row=1, column=3, sticky=tk.W, pady=8, padx=5)

        # 用户名
        ttk.Label(config_frame, text="用户名:").grid(row=2, column=0, sticky=tk.W, pady=8)
        self.username_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.username_var, width=25).grid(
            row=2, column=1, sticky=tk.W, pady=8, padx=5)

        # 密码
        ttk.Label(config_frame, text="密码:").grid(row=2, column=2, sticky=tk.E, pady=8)
        password_frame = ttk.Frame(config_frame)
        password_frame.grid(row=2, column=3, sticky=tk.W, pady=8, padx=5)
        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(password_frame, textvariable=self.password_var, width=13, show='*')
        self.password_entry.pack(side=tk.LEFT)
        self.show_pwd_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(password_frame, text="显示", variable=self.show_pwd_var,
                        command=self._toggle_password).pack(side=tk.LEFT, padx=5)

        # 代理模式
        mode_frame = ttk.LabelFrame(parent, text="代理模式", padding=15)
        mode_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(mode_frame, text="应用范围:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.proxy_mode_var = tk.StringVar(value='system')
        mode_radio_frame = ttk.Frame(mode_frame)
        mode_radio_frame.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)

        ttk.Radiobutton(mode_radio_frame, text="系统全局代理",
                        variable=self.proxy_mode_var, value='system').pack(side=tk.LEFT, padx=(0, 15))
        ttk.Radiobutton(mode_radio_frame, text="仅浏览器",
                        variable=self.proxy_mode_var, value='browser').pack(side=tk.LEFT)

        # 例外地址
        ttk.Label(mode_frame, text="例外地址:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.bypass_var = tk.StringVar(value='localhost;127.0.0.1;<local>')
        ttk.Entry(mode_frame, textvariable=self.bypass_var, width=50).grid(
            row=1, column=1, sticky=tk.W, pady=5, padx=5)
        ttk.Label(mode_frame, text="（不使用代理的地址，用分号分隔）",
                  foreground='gray').grid(row=2, column=1, sticky=tk.W, padx=5)

        # 快速操作
        action_frame = ttk.LabelFrame(parent, text="快速操作", padding=10)
        action_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(action_frame, text="测试连接", command=self._test_and_switch, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="测试下载速度", command=self._test_speed, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="恢复系统默认", command=self._reset_system_proxy, width=15).pack(side=tk.RIGHT, padx=5)

    def _create_test_tab(self, parent):
        """创建连接测试选项卡"""
        # 测试设置
        test_setup_frame = ttk.LabelFrame(parent, text="测试设置", padding=10)
        test_setup_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(test_setup_frame, text="测试地址:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.test_url_var = tk.StringVar(value='www.baidu.com')
        ttk.Entry(test_setup_frame, textvariable=self.test_url_var, width=25).grid(
            row=0, column=1, sticky=tk.W, pady=5, padx=5)
        ttk.Label(test_setup_frame, text="（测试连通性）", foreground='gray').grid(
            row=0, column=2, sticky=tk.W, pady=5)

        ttk.Label(test_setup_frame, text="超时时间:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.timeout_var = tk.StringVar(value='10')
        ttk.Entry(test_setup_frame, textvariable=self.timeout_var, width=10).grid(
            row=1, column=1, sticky=tk.W, pady=5, padx=5)
        ttk.Label(test_setup_frame, text="秒", foreground='gray').grid(
            row=1, column=2, sticky=tk.W, pady=5)

        ttk.Button(test_setup_frame, text="开始测试", command=self._test_connection, width=15).grid(
            row=0, column=3, rowspan=2, padx=20)

        self.test_progress = ttk.Progressbar(test_setup_frame, mode='indeterminate', length=150)
        self.test_progress.grid(row=0, column=4, rowspan=2, padx=10)

        # 测试结果
        result_frame = ttk.LabelFrame(parent, text="测试结果", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # 结果状态
        result_status_frame = ttk.Frame(result_frame)
        result_status_frame.pack(fill=tk.X, pady=(0, 5))

        self.result_status_label = ttk.Label(result_status_frame, text="等待测试",
                                              font=('Microsoft YaHei', 12, 'bold'),
                                              foreground='#999')
        self.result_status_label.pack(side=tk.LEFT)

        self.result_time_label = ttk.Label(result_status_frame, text="", foreground='#666')
        self.result_time_label.pack(side=tk.RIGHT)

        # 详细信息
        self.details_text = tk.Text(result_frame, height=12, font=('Consolas', 10),
                                     bg='#f5f5f5', relief=tk.FLAT, wrap=tk.WORD)
        details_scrollbar = ttk.Scrollbar(result_frame, orient=tk.VERTICAL,
                                           command=self.details_text.yview)
        self.details_text.configure(yscrollcommand=details_scrollbar.set)

        self.details_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        details_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def _create_traffic_tab(self, parent):
        """创建流量监控选项卡"""
        # 流量统计
        stats_frame = ttk.LabelFrame(parent, text="流量统计", padding=15)
        stats_frame.pack(fill=tk.X, padx=10, pady=10)

        cards_frame = ttk.Frame(stats_frame)
        cards_frame.pack(fill=tk.X)

        self.upload_card = self._create_stat_card(cards_frame, "上传速度", "0 KB/s", "#3498db")
        self.upload_card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        self.download_card = self._create_stat_card(cards_frame, "下载速度", "0 KB/s", "#27ae60")
        self.download_card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        self.total_up_card = self._create_stat_card(cards_frame, "总上传", "0 B", "#f39c12")
        self.total_up_card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        self.total_down_card = self._create_stat_card(cards_frame, "总下载", "0 B", "#9b59b6")
        self.total_down_card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        # 网络接口
        interface_frame = ttk.LabelFrame(parent, text="网络接口", padding=10)
        interface_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ('name', 'ip', 'status')
        self.interface_tree = ttk.Treeview(interface_frame, columns=columns, show='headings', height=8)

        self.interface_tree.heading('name', text='接口名称')
        self.interface_tree.heading('ip', text='IP地址')
        self.interface_tree.heading('status', text='状态')

        self.interface_tree.column('name', width=250, anchor=tk.W)
        self.interface_tree.column('ip', width=150, anchor=tk.CENTER)
        self.interface_tree.column('status', width=80, anchor=tk.CENTER)

        if_scrollbar = ttk.Scrollbar(interface_frame, orient=tk.VERTICAL,
                                      command=self.interface_tree.yview)
        self.interface_tree.configure(yscrollcommand=if_scrollbar.set)

        self.interface_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0), pady=5)
        if_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 5), pady=5)

        ttk.Button(parent, text="刷新接口列表", command=self._refresh_interfaces).pack(
            anchor=tk.E, padx=10, pady=(0, 10))

    def _create_stat_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg='white', highlightbackground='#e0e0e0', highlightthickness=1)
        card.pack_propagate(False)
        card.configure(height=70)

        tk.Label(card, text=title, bg='white', fg='#666',
                 font=('Microsoft YaHei', 9)).pack(pady=(10, 0))
        value_label = tk.Label(card, text=value, bg='white', fg=color,
                               font=('Microsoft YaHei', 14, 'bold'))
        value_label.pack(pady=(2, 0))

        card.value_label = value_label
        return card

    def _toggle_password(self):
        self.password_entry.configure(show='' if self.show_pwd_var.get() else '*')

    def _load_current_profile(self):
        name, profile = self.config_manager.get_current_profile()
        self._refresh_profile_list(name)
        if profile:
            self._load_profile_data(profile)

    def _refresh_profile_list(self, current=None):
        profiles = self.config_manager.get_profiles()
        self.profile_combo['values'] = list(profiles.keys())
        if current:
            self.profile_var.set(current)
        elif profiles:
            self.profile_var.set(list(profiles.keys())[0])

    def _on_profile_change(self, event=None):
        name = self.profile_var.get()
        if name:
            profile = self.config_manager.get_profile(name)
            if profile:
                self.config_manager.set_current_profile(name)
                self._load_profile_data(profile)
                self.info_label.configure(text=f"已加载配置: {name}")

    def _load_profile_data(self, profile):
        self.proxy_type_var.set(profile.get('proxy_type', 'HTTP'))
        self.host_var.set(profile.get('host', ''))
        self.port_var.set(str(profile.get('port', 8080)))
        self.username_var.set(profile.get('username', ''))
        self.password_var.set(profile.get('password', ''))
        self.test_url_var.set(profile.get('test_url', 'www.baidu.com'))
        self.timeout_var.set(str(profile.get('timeout', 10)))

    def _get_profile_data(self):
        return {
            'proxy_type': self.proxy_type_var.get(),
            'host': self.host_var.get().strip(),
            'port': int(self.port_var.get()) if self.port_var.get().isdigit() else 8080,
            'username': self.username_var.get().strip(),
            'password': self.password_var.get(),
            'test_url': self.test_url_var.get().strip(),
            'timeout': int(self.timeout_var.get()) if self.timeout_var.get().isdigit() else 10
        }

    def _save_profile(self):
        name = self.profile_var.get()
        if not name:
            self._save_as_profile()
            return
        data = self._get_profile_data()
        if self.config_manager.save_profile(name, data):
            self.info_label.configure(text=f"配置已保存: {name}")
            messagebox.showinfo("成功", f"配置 '{name}' 已保存")
        else:
            messagebox.showerror("错误", "保存配置失败")

    def _save_as_profile(self):
        name = simpledialog.askstring("另存为", "请输入配置名称:")
        if name:
            name = name.strip()
            if not name:
                return
            data = self._get_profile_data()
            if self.config_manager.save_profile(name, data):
                self.config_manager.set_current_profile(name)
                self._refresh_profile_list(name)
                self.info_label.configure(text=f"配置已另存为: {name}")
                messagebox.showinfo("成功", f"配置已保存为 '{name}'")
            else:
                messagebox.showerror("错误", "保存配置失败")

    def _delete_profile(self):
        name = self.profile_var.get()
        if not name:
            return
        if messagebox.askyesno("确认", f"确定要删除配置 '{name}' 吗？"):
            if self.config_manager.delete_profile(name):
                self._refresh_profile_list()
                self._load_current_profile()
                self.info_label.configure(text=f"配置已删除: {name}")
            else:
                messagebox.showerror("错误", "删除配置失败")

    def _validate_input(self):
        host = self.host_var.get().strip()
        port = self.port_var.get().strip()

        if not host:
            messagebox.showerror("错误", "请输入服务器地址")
            return False
        if not port or not port.isdigit() or not (1 <= int(port) <= 65535):
            messagebox.showerror("错误", "请输入有效的端口号 (1-65535)")
            return False
        return True

    def _toggle_proxy(self):
        """一键切换代理"""
        if self._proxy_enabled:
            self._disable_proxy()
        else:
            self._enable_proxy()

    def _enable_proxy(self):
        """启用系统代理"""
        if not self._validate_input():
            return

        host = self.host_var.get().strip()
        port = int(self.port_var.get())
        proxy_type = self.proxy_type_var.get()
        username = self.username_var.get().strip()
        password = self.password_var.get()
        bypass = self.bypass_var.get().strip()

        # 先测试连接
        self.info_label.configure(text="正在测试代理连接...")
        self.connect_btn.configure(state=tk.DISABLED)

        def test_and_enable():
            try:
                if proxy_type == 'HTTP':
                    result = ProxyTester.test_http_proxy(
                        host, port, username or None, password or None,
                        self.test_url_var.get().strip() or 'www.baidu.com',
                        int(self.timeout_var.get()) if self.timeout_var.get().isdigit() else 10
                    )
                else:
                    result = ProxyTester.test_socks5_proxy(
                        host, port, username or None, password or None,
                        self.test_url_var.get().strip() or 'www.baidu.com',
                        int(self.timeout_var.get()) if self.timeout_var.get().isdigit() else 10
                    )

                if result['success']:
                    # 设置系统代理
                    if proxy_type == 'HTTP':
                        success, msg = SystemProxyManager.set_http_proxy(host, port, bypass)
                    else:
                        success, msg = SystemProxyManager.set_socks_proxy(host, port, bypass)

                    self._test_queue.put(('proxy_enabled', (success, msg, result)))
                else:
                    self._test_queue.put(('proxy_test_failed', result))

            except Exception as e:
                self._test_queue.put(('proxy_error', str(e)))

        t = threading.Thread(target=test_and_enable, daemon=True)
        t.start()

    def _disable_proxy(self):
        """关闭系统代理"""
        success, msg = SystemProxyManager.disable_proxy()
        if success:
            self._proxy_enabled = False
            self._update_proxy_ui(False)
            self.info_label.configure(text="系统代理已关闭")
            self._update_system_proxy_label()
        else:
            messagebox.showerror("错误", msg)

    def _test_connection(self):
        if self._testing:
            return
        if not self._validate_input():
            return

        self._testing = True
        self.test_progress.start(15)
        self.result_status_label.configure(text="测试中...", foreground='#f39c12')
        self.details_text.delete('1.0', tk.END)
        self.info_label.configure(text="正在测试连接...")

        t = threading.Thread(target=self._do_test, daemon=True)
        t.start()

    def _do_test(self):
        try:
            proxy_type = self.proxy_type_var.get()
            host = self.host_var.get().strip()
            port = int(self.port_var.get())
            username = self.username_var.get().strip() or None
            password = self.password_var.get() or None
            test_url = self.test_url_var.get().strip() or 'www.baidu.com'
            timeout = int(self.timeout_var.get()) if self.timeout_var.get().isdigit() else 10

            if proxy_type == 'HTTP':
                result = ProxyTester.test_http_proxy(host, port, username, password, test_url, timeout)
            else:
                result = ProxyTester.test_socks5_proxy(host, port, username, password, test_url, timeout)

            history_record = {
                'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'type': proxy_type,
                'host': host,
                'port': port,
                'success': result['success'],
                'message': result['message'],
                'response_time': result['response_time']
            }
            self.config_manager.add_history(history_record)

            self._test_queue.put(('test_result', result))

        except Exception as e:
            self._test_queue.put(('test_error', str(e)))

    def _test_speed(self):
        if self._testing:
            return
        if not self._validate_input():
            return

        self._testing = True
        self.test_progress.start(15)
        self.result_status_label.configure(text="速度测试中...", foreground='#f39c12')
        self.details_text.delete('1.0', tk.END)
        self.info_label.configure(text="正在测试下载速度...")
        self.notebook.select(self.test_frame)

        t = threading.Thread(target=self._do_speed_test, daemon=True)
        t.start()

    def _do_speed_test(self):
        try:
            proxy_type = self.proxy_type_var.get()
            host = self.host_var.get().strip()
            port = int(self.port_var.get())
            username = self.username_var.get().strip() or None
            password = self.password_var.get() or None
            timeout = int(self.timeout_var.get()) if self.timeout_var.get().isdigit() else 10

            result = ProxyTester.test_speed(
                host, port, proxy_type, username, password, timeout=timeout)

            self._test_queue.put(('speed_result', result))

        except Exception as e:
            self._test_queue.put(('test_error', str(e)))

    def _test_and_switch(self):
        self.notebook.select(self.test_frame)
        self._test_connection()

    def _process_queue(self):
        try:
            while not self._test_queue.empty():
                event_type, data = self._test_queue.get_nowait()

                if event_type == 'test_result':
                    self._show_test_result(data)
                elif event_type == 'speed_result':
                    self._show_speed_result(data)
                elif event_type == 'test_error':
                    self._show_test_error(data)
                elif event_type == 'proxy_enabled':
                    success, msg, test_result = data
                    self._handle_proxy_enabled(success, msg, test_result)
                elif event_type == 'proxy_test_failed':
                    self._handle_proxy_test_failed(data)
                elif event_type == 'proxy_error':
                    self._handle_proxy_error(data)

        except queue.Empty:
            pass
        except Exception as e:
            print(f"队列处理错误: {e}")

        self.root.after(100, self._process_queue)

    def _show_test_result(self, result):
        self._testing = False
        self.test_progress.stop()

        success = result.get('success', False)
        message = result.get('message', '')
        resp_time = result.get('response_time', 0)
        proxy_type = result.get('proxy_type', '')

        if success:
            self.result_status_label.configure(text="✓ 连接成功", foreground='#27ae60')
        else:
            self.result_status_label.configure(text="✗ 连接失败", foreground='#e74c3c')

        self.result_time_label.configure(text=f"响应时间: {resp_time} ms")

        self.details_text.delete('1.0', tk.END)
        details = (
            f"代理类型: {proxy_type}\n"
            f"服务器: {self.host_var.get()}:{self.port_var.get()}\n"
            f"测试地址: {self.test_url_var.get()}\n"
            f"状态: {'成功' if success else '失败'}\n"
            f"消息: {message}\n"
            f"响应时间: {resp_time} ms\n"
        )
        if result.get('status_code'):
            details += f"状态码: {result['status_code']}\n"

        self.details_text.insert(tk.END, details)
        self.info_label.configure(text=f"测试完成 - {'成功' if success else '失败'}: {message}")

    def _show_speed_result(self, result):
        self._testing = False
        self.test_progress.stop()

        success = result.get('success', False)
        speed = result.get('speed', 0)
        downloaded = result.get('downloaded', 0)
        elapsed = result.get('time', 0)

        if success and speed > 0:
            speed_str = self._format_speed(speed)
            self.result_status_label.configure(text=f"⚡ 下载速度: {speed_str}", foreground='#27ae60')
        else:
            self.result_status_label.configure(text="✗ 速度测试失败", foreground='#e74c3c')

        self.result_time_label.configure(text=f"耗时: {elapsed}s")

        self.details_text.delete('1.0', tk.END)
        details = (
            f"下载数据量: {self._format_bytes(downloaded)}\n"
            f"耗时: {elapsed} 秒\n"
            f"平均速度: {self._format_speed(speed)}\n"
        )
        if result.get('message'):
            details += f"消息: {result['message']}\n"

        self.details_text.insert(tk.END, details)
        self.info_label.configure(text="速度测试完成")

    def _show_test_error(self, error_msg):
        self._testing = False
        self.test_progress.stop()

        self.result_status_label.configure(text="✗ 测试出错", foreground='#e74c3c')
        self.details_text.delete('1.0', tk.END)
        self.details_text.insert(tk.END, f"错误: {error_msg}\n")
        self.info_label.configure(text=f"测试出错: {error_msg}")

    def _handle_proxy_enabled(self, success, msg, test_result):
        self.connect_btn.configure(state=tk.NORMAL)

        if success:
            self._proxy_enabled = True
            self._update_proxy_ui(True)
            self.info_label.configure(text=f"代理已启用 - {msg}")
            self._update_system_proxy_label()

            # 保存配置
            name = self.profile_var.get() or '快速配置'
            data = self._get_profile_data()
            self.config_manager.save_profile(name, data)
        else:
            messagebox.showerror("错误", f"启用代理失败: {msg}")
            self.info_label.configure(text="代理启用失败")

    def _handle_proxy_test_failed(self, result):
        self.connect_btn.configure(state=tk.NORMAL)
        msg = result.get('message', '未知错误')
        if messagebox.askyesno("连接测试失败",
                               f"代理连接测试失败: {msg}\n\n是否仍然强制启用系统代理？"):
            host = self.host_var.get().strip()
            port = int(self.port_var.get())
            proxy_type = self.proxy_type_var.get()
            bypass = self.bypass_var.get().strip()

            if proxy_type == 'HTTP':
                success, msg = SystemProxyManager.set_http_proxy(host, port, bypass)
            else:
                success, msg = SystemProxyManager.set_socks_proxy(host, port, bypass)

            if success:
                self._proxy_enabled = True
                self._update_proxy_ui(True)
                self.info_label.configure(text="代理已启用（未验证连通性）")
                self._update_system_proxy_label()
            else:
                messagebox.showerror("错误", f"启用失败: {msg}")

    def _handle_proxy_error(self, error_msg):
        self.connect_btn.configure(state=tk.NORMAL)
        messagebox.showerror("错误", f"连接错误: {error_msg}")
        self.info_label.configure(text=f"错误: {error_msg}")

    def _update_proxy_ui(self, enabled):
        if enabled:
            self.status_icon.configure(fg='#27ae60')
            self.status_title.configure(text="代理已连接")
            host = self.host_var.get()
            port = self.port_var.get()
            self.status_detail.configure(text=f"{self.proxy_type_var.get()} - {host}:{port}")
            self.connect_btn.configure(text="断开连接", bg='#e74c3c', activebackground='#c0392b')
        else:
            self.status_icon.configure(fg='#e74c3c')
            self.status_title.configure(text="代理未连接")
            self.status_detail.configure(text="点击按钮连接代理")
            self.connect_btn.configure(text="一键连接", bg='#27ae60', activebackground='#2ecc71')

    def _reset_system_proxy(self):
        if messagebox.askyesno("确认", "确定要恢复系统代理设置为默认（关闭代理）吗？"):
            SystemProxyManager.disable_proxy()
            self._proxy_enabled = False
            self._update_proxy_ui(False)
            self.info_label.configure(text="系统代理已恢复为默认设置")
            self._update_system_proxy_label()

    def _check_system_proxy_status(self):
        status = SystemProxyManager.get_proxy_status()
        if status.get('enabled'):
            self._proxy_enabled = True
            self._update_proxy_ui(True)
            self.status_detail.configure(text=status.get('proxy_server', ''))
        self._update_system_proxy_label()

    def _update_system_proxy_label(self):
        status = SystemProxyManager.get_proxy_status()
        if status.get('enabled'):
            self.system_proxy_label.configure(
                text=f"系统代理: 已启用 ({status.get('proxy_server', '')})",
                foreground='#27ae60')
        else:
            self.system_proxy_label.configure(text="系统代理: 未启用", foreground='#666')

    def _start_traffic_monitor(self):
        self._traffic_monitoring = True
        t = threading.Thread(target=self._traffic_monitor_loop, daemon=True)
        t.start()
        self._refresh_interfaces()

    def _traffic_monitor_loop(self):
        while self._traffic_monitoring:
            try:
                stats = SystemProxyManager.get_traffic_stats()
                if stats and self._last_traffic:
                    sent_diff = stats['bytes_sent'] - self._last_traffic['bytes_sent']
                    recv_diff = stats['bytes_recv'] - self._last_traffic['bytes_recv']

                    if sent_diff >= 0 and recv_diff >= 0:
                        upload_speed = sent_diff  # bytes per second (since we sleep 1s)
                        download_speed = recv_diff

                        self.root.after(0, self._update_traffic_ui,
                                        upload_speed, download_speed,
                                        stats['bytes_sent'], stats['bytes_recv'])

                self._last_traffic = stats
            except Exception:
                pass

            time.sleep(1)

    def _update_traffic_ui(self, upload_speed, download_speed, total_up, total_down):
        try:
            self.upload_card.value_label.configure(text=self._format_speed(upload_speed))
            self.download_card.value_label.configure(text=self._format_speed(download_speed))
            self.total_up_card.value_label.configure(text=self._format_bytes(total_up))
            self.total_down_card.value_label.configure(text=self._format_bytes(total_down))
        except Exception:
            pass

    def _refresh_interfaces(self):
        for item in self.interface_tree.get_children():
            self.interface_tree.delete(item)

        interfaces = SystemProxyManager.get_network_interfaces()
        for iface in interfaces:
            self.interface_tree.insert('', tk.END, values=(
                iface.get('name', ''),
                iface.get('ip', ''),
                '已连接'
            ))

        # 检查TAP驱动
        tap_available, tap_msg = SystemProxyManager.check_tap_driver()
        if tap_available:
            self.interface_tree.insert('', tk.END, values=(
                'TAP虚拟网卡',
                '-',
                '可用'
            ), tags=('tap',))
            self.interface_tree.tag_configure('tap', foreground='#27ae60')

    def _format_bytes(self, bytes_val):
        if bytes_val < 1024:
            return f"{bytes_val} B"
        elif bytes_val < 1024 * 1024:
            return f"{bytes_val / 1024:.2f} KB"
        elif bytes_val < 1024 * 1024 * 1024:
            return f"{bytes_val / (1024 * 1024):.2f} MB"
        else:
            return f"{bytes_val / (1024 * 1024 * 1024):.2f} GB"

    def _format_speed(self, bytes_per_sec):
        if bytes_per_sec < 1024:
            return f"{bytes_per_sec:.1f} B/s"
        elif bytes_per_sec < 1024 * 1024:
            return f"{bytes_per_sec / 1024:.2f} KB/s"
        else:
            return f"{bytes_per_sec / (1024 * 1024):.2f} MB/s"

    def _on_close(self):
        if self._proxy_enabled:
            if messagebox.askyesno("确认", "代理正在运行，是否在退出前关闭系统代理？"):
                SystemProxyManager.disable_proxy()

        self._traffic_monitoring = False
        self.root.destroy()
