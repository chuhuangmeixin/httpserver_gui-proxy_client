#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
连接监控界面
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import queue

from utils.ip_utils import format_bytes


class ConnectionMonitorFrame(ttk.Frame):
    """连接监控面板"""

    def __init__(self, master, config_manager, server_manager):
        super().__init__(master)
        self.config_manager = config_manager
        self.server_manager = server_manager

        self._monitoring = True
        self._clients = []
        self._update_queue = queue.Queue()

        self._create_widgets()
        self._start_monitor()
        self._process_queue()

    def _create_widgets(self):
        """创建界面组件"""
        info_frame = ttk.Frame(self)
        info_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(info_frame, text="连接监控", font=('Microsoft YaHei', 14, 'bold')).pack(side=tk.LEFT)

        stats_frame = ttk.Frame(info_frame)
        stats_frame.pack(side=tk.RIGHT)

        self.online_label = ttk.Label(stats_frame, text="在线用户: 0",
                                       font=('Microsoft YaHei', 11, 'bold'), foreground='#27ae60')
        self.online_label.pack(side=tk.LEFT, padx=10)

        ttk.Button(stats_frame, text="立即刷新", command=self._refresh_clients).pack(side=tk.LEFT, padx=5)

        traffic_frame = ttk.LabelFrame(self, text="流量统计", padding=10)
        traffic_frame.pack(fill=tk.X, padx=10, pady=5)
        self._create_traffic_cards(traffic_frame)

        list_frame = ttk.LabelFrame(self, text="在线用户列表", padding=5)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        toolbar = ttk.Frame(list_frame)
        toolbar.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(toolbar, text="搜索:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self._filter_clients())
        ttk.Entry(toolbar, textvariable=self.search_var, width=25).pack(side=tk.LEFT, padx=5)

        ttk.Button(toolbar, text="断开选中用户", command=self._disconnect_client).pack(side=tk.RIGHT, padx=5)

        columns = ('username', 'remote_ip', 'protocol', 'status', 'connected_time', 'bytes_in', 'bytes_out')
        self.tree = ttk.Treeview(list_frame, columns=columns, show='headings')

        self.tree.heading('username', text='用户名')
        self.tree.heading('remote_ip', text='客户端IP')
        self.tree.heading('protocol', text='协议')
        self.tree.heading('status', text='状态')
        self.tree.heading('connected_time', text='连接时间')
        self.tree.heading('bytes_in', text='下载')
        self.tree.heading('bytes_out', text='上传')

        self.tree.column('username', width=120, anchor=tk.CENTER)
        self.tree.column('remote_ip', width=130, anchor=tk.CENTER)
        self.tree.column('protocol', width=80, anchor=tk.CENTER)
        self.tree.column('status', width=80, anchor=tk.CENTER)
        self.tree.column('connected_time', width=140, anchor=tk.CENTER)
        self.tree.column('bytes_in', width=100, anchor=tk.E)
        self.tree.column('bytes_out', width=100, anchor=tk.E)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 5))

        log_frame = ttk.LabelFrame(self, text="连接日志", padding=5)
        log_frame.pack(fill=tk.X, padx=10, pady=5)

        self.log_text = tk.Text(log_frame, height=6, font=('Consolas', 9))
        log_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)

        self.log_text.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 5))

        self._add_log("系统启动，开始监控连接...")

    def _create_traffic_cards(self, parent):
        cards_frame = ttk.Frame(parent)
        cards_frame.pack(fill=tk.X)

        download_card = self._create_stat_card(cards_frame, "总下载流量", "0 B", "#3498db")
        download_card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        upload_card = self._create_stat_card(cards_frame, "总上传流量", "0 B", "#27ae60")
        upload_card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        connections_card = self._create_stat_card(cards_frame, "当前连接数", "0", "#f39c12")
        connections_card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        total_card = self._create_stat_card(cards_frame, "总连接次数", "0", "#9b59b6")
        total_card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        self.download_label = download_card.winfo_children()[1]
        self.upload_label = upload_card.winfo_children()[1]
        self.connections_label = connections_card.winfo_children()[1]
        self.total_label = total_card.winfo_children()[1]

    def _create_stat_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg='white', highlightbackground='#e0e0e0', highlightthickness=1)
        card.pack_propagate(False)
        card.configure(height=60)

        tk.Label(card, text=title, bg='white', fg='#666', font=('Microsoft YaHei', 9)).pack(pady=(8, 0))
        tk.Label(card, text=value, bg='white', fg=color, font=('Microsoft YaHei', 14, 'bold')).pack(pady=(2, 0))

        return card

    def _start_monitor(self):
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()

    def _process_queue(self):
        try:
            while not self._update_queue.empty():
                clients = self._update_queue.get_nowait()
                self._update_clients(clients)
        except queue.Empty:
            pass
        except Exception as e:
            print(f"队列处理错误: {e}")

        if self._monitoring:
            self.after(1000, self._process_queue)

    def _monitor_loop(self):
        while self._monitoring:
            try:
                clients = self.server_manager.get_connected_clients()
                self._update_queue.put(clients)
            except Exception as e:
                print(f"监控错误: {e}")

            time.sleep(3)

    def _update_clients(self, clients):
        old_usernames = {(c['username'], c['remote_ip']) for c in self._clients}
        new_usernames = {(c['username'], c['remote_ip']) for c in clients}

        for c in clients:
            key = (c['username'], c['remote_ip'])
            if key not in old_usernames:
                self._add_log(f"用户 {c['username']} ({c.get('remote_ip', '未知')}) 已连接 [{c.get('protocol', 'HTTP')}]")

        for c in self._clients:
            key = (c['username'], c['remote_ip'])
            if key not in new_usernames:
                self._add_log(f"用户 {c['username']} 已断开连接")

        self._clients = clients
        self._refresh_tree()
        self._update_stats(clients)

    def _refresh_tree(self):
        search_text = self.search_var.get().lower()

        for item in self.tree.get_children():
            self.tree.delete(item)

        for client in self._clients:
            username = client.get('username', '未知')
            remote_ip = client.get('remote_ip', '-')
            protocol = client.get('protocol', '-')
            status = client.get('status', '已连接')
            connected_time = client.get('connected_time', '-')
            bytes_in = client.get('bytes_in', 0)
            bytes_out = client.get('bytes_out', 0)

            if search_text:
                if search_text not in username.lower() and search_text not in remote_ip:
                    continue

            self.tree.insert('', tk.END, values=(
                username, remote_ip, protocol, status, connected_time,
                format_bytes(bytes_in), format_bytes(bytes_out)
            ), iid=client.get('id', ''))

        self.online_label.configure(text=f"在线用户: {len(self._clients)}")

    def _filter_clients(self):
        self._refresh_tree()

    def _refresh_clients(self):
        try:
            clients = self.server_manager.get_connected_clients()
            self._update_clients(clients)
        except Exception as e:
            messagebox.showerror("错误", f"刷新失败: {str(e)}")

    def _update_stats(self, clients):
        status = self.server_manager.get_service_status()
        total_in = status.get('total_download', 0)
        total_out = status.get('total_upload', 0)
        total_conn = status.get('total_connections', 0)

        self.download_label.configure(text=format_bytes(total_in))
        self.upload_label.configure(text=format_bytes(total_out))
        self.connections_label.configure(text=str(len(clients)))
        self.total_label.configure(text=str(total_conn))

    def _disconnect_client(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一个用户")
            return

        client_id = selected[0]
        item_values = self.tree.item(selected[0], 'values')
        username = item_values[0]

        if messagebox.askyesno("确认", f"确定要断开用户 '{username}' 的连接吗？"):
            try:
                self.server_manager.disconnect_client(client_id)
                self._add_log(f"已强制断开用户 {username}")
                self._refresh_clients()
            except Exception as e:
                messagebox.showerror("错误", f"断开失败: {str(e)}")

    def _add_log(self, message):
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_line = f"[{timestamp}] {message}\n"

        self.log_text.insert(tk.END, log_line)
        self.log_text.see(tk.END)

        lines = self.log_text.get('1.0', tk.END).count('\n')
        if lines > 500:
            self.log_text.delete('1.0', f'{lines - 500}.0')

    def destroy(self):
        self._monitoring = False
        super().destroy()
