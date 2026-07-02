#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理连接工具 - GUI主界面
支持 HTTP/HTTPS 代理和 SOCKS5 代理连接测试
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import time
import queue
from datetime import datetime

from config_manager import ConfigManager
from proxy_tester import ProxyTester


class ProxyClientApp:
    """代理客户端主应用"""

    def __init__(self, root):
        self.root = root
        self.root.title("代理连接工具 - HTTP / SOCKS5")
        self.root.geometry("600x650")
        self.root.minsize(550, 600)

        self.config_manager = ConfigManager()
        self.tester = ProxyTester()

        self._test_queue = queue.Queue()
        self._testing = False

        self._setup_style()
        self._create_widgets()
        self._load_current_profile()
        self._process_queue()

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
        style.configure('TNotebook.Tab', font=('Microsoft YaHei', 10), padding=[15, 8])
        style.configure('TLabelFrame.Label', font=('Microsoft YaHei', 10, 'bold'))

    def _create_widgets(self):
        # 标题
        title_frame = ttk.Frame(self.root)
        title_frame.pack(fill=tk.X, padx=15, pady=(15, 5))

        ttk.Label(title_frame, text="代理连接工具",
                  font=('Microsoft YaHei', 18, 'bold')).pack(side=tk.LEFT)

        ttk.Label(title_frame, text="HTTP / SOCKS5",
                  font=('Microsoft YaHei', 12),
                  foreground='#666').pack(side=tk.LEFT, padx=10, pady=(8, 0))

        ttk.Separator(self.root, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=15, pady=5)

        # 配置文件选择
        profile_frame = ttk.LabelFrame(self.root, text="配置文件", padding=10)
        profile_frame.pack(fill=tk.X, padx=15, pady=5)

        ttk.Label(profile_frame, text="选择配置:").pack(side=tk.LEFT)
        self.profile_var = tk.StringVar()
        self.profile_combo = ttk.Combobox(
            profile_frame, textvariable=self.profile_var, width=20, state='readonly')
        self.profile_combo.pack(side=tk.LEFT, padx=5)
        self.profile_combo.bind('<<ComboboxSelected>>', self._on_profile_change)

        ttk.Button(profile_frame, text="保存", command=self._save_profile, width=8).pack(side=tk.RIGHT, padx=3)
        ttk.Button(profile_frame, text="另存为", command=self._save_as_profile, width=8).pack(side=tk.RIGHT, padx=3)
        ttk.Button(profile_frame, text="删除", command=self._delete_profile, width=8).pack(side=tk.RIGHT, padx=3)

        # 代理设置
        config_frame = ttk.LabelFrame(self.root, text="代理设置", padding=15)
        config_frame.pack(fill=tk.X, padx=15, pady=5)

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

        # 测试设置
        test_frame = ttk.LabelFrame(self.root, text="测试设置", padding=15)
        test_frame.pack(fill=tk.X, padx=15, pady=5)

        ttk.Label(test_frame, text="测试地址:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.test_url_var = tk.StringVar(value='www.baidu.com')
        ttk.Entry(test_frame, textvariable=self.test_url_var, width=25).grid(
            row=0, column=1, sticky=tk.W, pady=5, padx=5)
        ttk.Label(test_frame, text="（测试连通性用的目标地址）",
                  foreground='gray').grid(row=0, column=2, sticky=tk.W, pady=5)

        ttk.Label(test_frame, text="超时时间:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.timeout_var = tk.StringVar(value='10')
        ttk.Entry(test_frame, textvariable=self.timeout_var, width=10).grid(
            row=1, column=1, sticky=tk.W, pady=5, padx=5)
        ttk.Label(test_frame, text="秒", foreground='gray').grid(row=1, column=2, sticky=tk.W, pady=5)

        # 测试按钮
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill=tk.X, padx=15, pady=10)

        self.test_btn = ttk.Button(btn_frame, text="测试连接", command=self._test_connection, width=20)
        self.test_btn.pack(side=tk.LEFT)

        ttk.Button(btn_frame, text="测试下载速度", command=self._test_speed, width=15).pack(side=tk.LEFT, padx=10)

        self.progress = ttk.Progressbar(btn_frame, mode='indeterminate', length=150)
        self.progress.pack(side=tk.RIGHT, pady=5)

        # 测试结果
        result_frame = ttk.LabelFrame(self.root, text="测试结果", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(5, 10))

        # 结果状态
        status_frame = ttk.Frame(result_frame)
        status_frame.pack(fill=tk.X, pady=(0, 5))

        self.result_status_label = ttk.Label(status_frame, text="等待测试",
                                              font=('Microsoft YaHei', 12, 'bold'),
                                              foreground='#999')
        self.result_status_label.pack(side=tk.LEFT)

        self.result_time_label = ttk.Label(status_frame, text="", foreground='#666')
        self.result_time_label.pack(side=tk.RIGHT)

        # 详细信息
        details_frame = ttk.Frame(result_frame)
        details_frame.pack(fill=tk.X, pady=5)

        self.details_text = tk.Text(details_frame, height=8, font=('Consolas', 10),
                                     bg='#f5f5f5', relief=tk.FLAT, wrap=tk.WORD)
        details_scrollbar = ttk.Scrollbar(details_frame, orient=tk.VERTICAL,
                                           command=self.details_text.yview)
        self.details_text.configure(yscrollcommand=details_scrollbar.set)

        self.details_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        details_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 状态栏
        status_bar = ttk.Frame(self.root)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        self.status_label = ttk.Label(status_bar, text="就绪", anchor=tk.W)
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=15, pady=5)

        self.history_count_label = ttk.Label(status_bar, text="历史: 0", anchor=tk.E)
        self.history_count_label.pack(side=tk.RIGHT, padx=15, pady=5)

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
                self.status_label.configure(text=f"已加载配置: {name}")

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
            self.status_label.configure(text=f"配置已保存: {name}")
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
                self.status_label.configure(text=f"配置已另存为: {name}")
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
                self.status_label.configure(text=f"配置已删除: {name}")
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

    def _test_connection(self):
        if self._testing:
            return
        if not self._validate_input():
            return

        self._testing = True
        self.test_btn.configure(state=tk.DISABLED, text="测试中...")
        self.progress.start(15)
        self.result_status_label.configure(text="测试中...", foreground='#f39c12')
        self.details_text.delete('1.0', tk.END)
        self.status_label.configure(text="正在测试连接...")

        # 后台线程测试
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
                result = ProxyTester.test_http_proxy(
                    host, port, username, password, test_url, timeout)
            else:
                result = ProxyTester.test_socks5_proxy(
                    host, port, username, password, test_url, timeout)

            # 添加历史记录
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
        self.test_btn.configure(state=tk.DISABLED)
        self.progress.start(15)
        self.result_status_label.configure(text="速度测试中...", foreground='#f39c12')
        self.details_text.delete('1.0', tk.END)
        self.status_label.configure(text="正在测试下载速度...")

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

        except queue.Empty:
            pass
        except Exception as e:
            print(f"队列处理错误: {e}")

        self.root.after(100, self._process_queue)

    def _show_test_result(self, result):
        self._testing = False
        self.test_btn.configure(state=tk.NORMAL, text="测试连接")
        self.progress.stop()

        success = result.get('success', False)
        message = result.get('message', '')
        resp_time = result.get('response_time', 0)
        proxy_type = result.get('proxy_type', '')

        if success:
            self.result_status_label.configure(text="✓ 连接成功", foreground='#27ae60')
        else:
            self.result_status_label.configure(text="✗ 连接失败", foreground='#e74c3c')

        self.result_time_label.configure(text=f"响应时间: {resp_time} ms")

        # 详细信息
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

        self.status_label.configure(text=f"测试完成 - {'成功' if success else '失败'}: {message}")
        self._update_history_count()

    def _show_speed_result(self, result):
        self._testing = False
        self.test_btn.configure(state=tk.NORMAL, text="测试连接")
        self.progress.stop()

        success = result.get('success', False)
        speed = result.get('speed', 0)
        downloaded = result.get('downloaded', 0)
        elapsed = result.get('time', 0)

        if success and speed > 0:
            speed_kb = speed / 1024
            if speed_kb > 1024:
                speed_str = f"{speed_kb / 1024:.2f} MB/s"
            else:
                speed_str = f"{speed_kb:.2f} KB/s"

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
        self.status_label.configure(text="速度测试完成")

    def _show_test_error(self, error_msg):
        self._testing = False
        self.test_btn.configure(state=tk.NORMAL, text="测试连接")
        self.progress.stop()

        self.result_status_label.configure(text="✗ 测试出错", foreground='#e74c3c')
        self.details_text.delete('1.0', tk.END)
        self.details_text.insert(tk.END, f"错误: {error_msg}\n")
        self.status_label.configure(text=f"测试出错: {error_msg}")

    def _format_bytes(self, bytes_val):
        if bytes_val < 1024:
            return f"{bytes_val} B"
        elif bytes_val < 1024 * 1024:
            return f"{bytes_val / 1024:.2f} KB"
        else:
            return f"{bytes_val / (1024 * 1024):.2f} MB"

    def _format_speed(self, bytes_per_sec):
        if bytes_per_sec < 1024:
            return f"{bytes_per_sec:.2f} B/s"
        elif bytes_per_sec < 1024 * 1024:
            return f"{bytes_per_sec / 1024:.2f} KB/s"
        else:
            return f"{bytes_per_sec / (1024 * 1024):.2f} MB/s"

    def _update_history_count(self):
        history = self.config_manager.get_history()
        self.history_count_label.configure(text=f"历史: {len(history)}")
