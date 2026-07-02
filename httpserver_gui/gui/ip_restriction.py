#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IP限制界面
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from utils.ip_utils import is_valid_ip_or_cidr


class IPRestrictionFrame(ttk.Frame):
    """IP限制面板"""

    def __init__(self, master, config_manager, server_manager):
        super().__init__(master)
        self.config_manager = config_manager
        self.server_manager = server_manager
        self._create_widgets()
        self._load_data()

    def _create_widgets(self):
        settings_frame = ttk.LabelFrame(self, text="IP访问限制设置", padding=10)
        settings_frame.pack(fill=tk.X, padx=10, pady=10)

        self.enable_var = tk.BooleanVar()
        ttk.Checkbutton(
            settings_frame,
            text="启用IP访问限制",
            variable=self.enable_var,
            command=self._on_enable_change
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=5)

        ttk.Label(settings_frame, text="限制模式:").grid(row=1, column=0, sticky=tk.W, pady=10)
        self.mode_var = tk.StringVar(value='whitelist')
        mode_frame = ttk.Frame(settings_frame)
        mode_frame.grid(row=1, column=1, sticky=tk.W, pady=10, padx=5)

        ttk.Radiobutton(
            mode_frame, text="白名单模式（仅允许列表内IP）",
            variable=self.mode_var, value='whitelist'
        ).pack(side=tk.LEFT, padx=(0, 20))

        ttk.Radiobutton(
            mode_frame, text="黑名单模式（禁止列表内IP）",
            variable=self.mode_var, value='blacklist'
        ).pack(side=tk.LEFT)

        ttk.Button(settings_frame, text="保存设置", command=self._save_settings).grid(
            row=0, column=2, rowspan=2, padx=20)

        list_container = ttk.Frame(self)
        list_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        whitelist_frame = ttk.LabelFrame(list_container, text="IP白名单", padding=5)
        whitelist_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        wl_toolbar = ttk.Frame(whitelist_frame)
        wl_toolbar.pack(fill=tk.X, pady=(0, 5))

        self.wl_add_btn = ttk.Button(wl_toolbar, text="添加", command=self._add_whitelist)
        self.wl_add_btn.pack(side=tk.LEFT, padx=2)

        self.wl_del_btn = ttk.Button(wl_toolbar, text="删除", command=self._remove_whitelist)
        self.wl_del_btn.pack(side=tk.LEFT, padx=2)

        self.wl_clear_btn = ttk.Button(wl_toolbar, text="清空", command=self._clear_whitelist)
        self.wl_clear_btn.pack(side=tk.LEFT, padx=2)

        self.whitelist_tree = ttk.Treeview(whitelist_frame, columns=('ip', 'type'), show='headings', height=15)
        self.whitelist_tree.heading('ip', text='IP地址/网段')
        self.whitelist_tree.heading('type', text='类型')
        self.whitelist_tree.column('ip', width=150, anchor=tk.W)
        self.whitelist_tree.column('type', width=80, anchor=tk.CENTER)

        wl_scrollbar = ttk.Scrollbar(whitelist_frame, orient=tk.VERTICAL, command=self.whitelist_tree.yview)
        self.whitelist_tree.configure(yscrollcommand=wl_scrollbar.set)

        self.whitelist_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        wl_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 5))

        blacklist_frame = ttk.LabelFrame(list_container, text="IP黑名单", padding=5)
        blacklist_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))

        bl_toolbar = ttk.Frame(blacklist_frame)
        bl_toolbar.pack(fill=tk.X, pady=(0, 5))

        self.bl_add_btn = ttk.Button(bl_toolbar, text="添加", command=self._add_blacklist)
        self.bl_add_btn.pack(side=tk.LEFT, padx=2)

        self.bl_del_btn = ttk.Button(bl_toolbar, text="删除", command=self._remove_blacklist)
        self.bl_del_btn.pack(side=tk.LEFT, padx=2)

        self.bl_clear_btn = ttk.Button(bl_toolbar, text="清空", command=self._clear_blacklist)
        self.bl_clear_btn.pack(side=tk.LEFT, padx=2)

        self.blacklist_tree = ttk.Treeview(blacklist_frame, columns=('ip', 'type'), show='headings', height=15)
        self.blacklist_tree.heading('ip', text='IP地址/网段')
        self.blacklist_tree.heading('type', text='类型')
        self.blacklist_tree.column('ip', width=150, anchor=tk.W)
        self.blacklist_tree.column('type', width=80, anchor=tk.CENTER)

        bl_scrollbar = ttk.Scrollbar(blacklist_frame, orient=tk.VERTICAL, command=self.blacklist_tree.yview)
        self.blacklist_tree.configure(yscrollcommand=bl_scrollbar.set)

        self.blacklist_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        bl_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 5))

        info_frame = ttk.LabelFrame(self, text="使用说明", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=(5, 10))

        info_text = (
            "支持单个IP地址（如 192.168.1.100）或CIDR网段（如 192.168.1.0/24）\n"
            "白名单模式：只有列表中的IP可以连接代理服务器\n"
            "黑名单模式：列表中的IP无法连接代理服务器，其他IP都可以连接\n"
            "IP限制实时生效，无需重启服务"
        )
        ttk.Label(info_frame, text=info_text, foreground='#666').pack(anchor=tk.W)

    def _load_data(self):
        config = self.config_manager.get_server_config()
        self.enable_var.set(config.get('enable_ip_restriction', False))
        self.mode_var.set(config.get('ip_restriction_mode', 'whitelist'))
        self._refresh_whitelist()
        self._refresh_blacklist()
        self._on_enable_change()

    def _refresh_whitelist(self):
        for item in self.whitelist_tree.get_children():
            self.whitelist_tree.delete(item)
        ips = self.config_manager.get_ip_whitelist()
        for ip in ips:
            ip_type = "网段" if '/' in ip else "IP"
            self.whitelist_tree.insert('', tk.END, values=(ip, ip_type))

    def _refresh_blacklist(self):
        for item in self.blacklist_tree.get_children():
            self.blacklist_tree.delete(item)
        ips = self.config_manager.get_ip_blacklist()
        for ip in ips:
            ip_type = "网段" if '/' in ip else "IP"
            self.blacklist_tree.insert('', tk.END, values=(ip, ip_type))

    def _on_enable_change(self):
        enabled = self.enable_var.get()
        state = tk.NORMAL if enabled else tk.DISABLED

        self.wl_add_btn.configure(state=state)
        self.wl_del_btn.configure(state=state)
        self.wl_clear_btn.configure(state=state)
        self.bl_add_btn.configure(state=state)
        self.bl_del_btn.configure(state=state)
        self.bl_clear_btn.configure(state=state)

        if not enabled:
            for item in self.whitelist_tree.get_children():
                self.whitelist_tree.item(item, tags=('disabled',))
            for item in self.blacklist_tree.get_children():
                self.blacklist_tree.item(item, tags=('disabled',))
        else:
            for item in self.whitelist_tree.get_children():
                self.whitelist_tree.item(item, tags=())
            for item in self.blacklist_tree.get_children():
                self.blacklist_tree.item(item, tags=())

        self.whitelist_tree.tag_configure('disabled', foreground='#95a5a6')
        self.blacklist_tree.tag_configure('disabled', foreground='#95a5a6')

    def _save_settings(self):
        config = self.config_manager.get_server_config()
        config['enable_ip_restriction'] = self.enable_var.get()
        config['ip_restriction_mode'] = self.mode_var.get()

        if self.config_manager.save_server_config(config):
            self.server_manager.deploy_config()
            messagebox.showinfo("成功", "IP限制设置已保存，实时生效")
        else:
            messagebox.showerror("错误", "保存设置失败")

    def _add_whitelist(self):
        ip = simpledialog.askstring("添加白名单", "请输入IP地址或网段（如 192.168.1.0/24）:")
        if ip:
            ip = ip.strip()
            if not is_valid_ip_or_cidr(ip):
                messagebox.showerror("错误", "IP地址或网段格式不正确")
                return
            if self.config_manager.add_ip_whitelist(ip):
                self._refresh_whitelist()
                messagebox.showinfo("成功", "已添加到白名单，实时生效")
            else:
                messagebox.showerror("错误", "添加失败")

    def _remove_whitelist(self):
        selected = self.whitelist_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要删除的IP")
            return
        ips_to_remove = [self.whitelist_tree.item(item, 'values')[0] for item in selected]
        if messagebox.askyesno("确认", f"确定要删除选中的 {len(ips_to_remove)} 个IP吗？"):
            for ip in ips_to_remove:
                self.config_manager.remove_ip_whitelist(ip)
            self._refresh_whitelist()

    def _clear_whitelist(self):
        if messagebox.askyesno("确认", "确定要清空白名单吗？"):
            for ip in self.config_manager.get_ip_whitelist():
                self.config_manager.remove_ip_whitelist(ip)
            self._refresh_whitelist()

    def _add_blacklist(self):
        ip = simpledialog.askstring("添加黑名单", "请输入IP地址或网段（如 192.168.1.0/24）:")
        if ip:
            ip = ip.strip()
            if not is_valid_ip_or_cidr(ip):
                messagebox.showerror("错误", "IP地址或网段格式不正确")
                return
            if self.config_manager.add_ip_blacklist(ip):
                self._refresh_blacklist()
                messagebox.showinfo("成功", "已添加到黑名单，实时生效")
            else:
                messagebox.showerror("错误", "添加失败")

    def _remove_blacklist(self):
        selected = self.blacklist_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要删除的IP")
            return
        ips_to_remove = [self.blacklist_tree.item(item, 'values')[0] for item in selected]
        if messagebox.askyesno("确认", f"确定要删除选中的 {len(ips_to_remove)} 个IP吗？"):
            for ip in ips_to_remove:
                self.config_manager.remove_ip_blacklist(ip)
            self._refresh_blacklist()

    def _clear_blacklist(self):
        if messagebox.askyesno("确认", "确定要清空黑名单吗？"):
            for ip in self.config_manager.get_ip_blacklist():
                self.config_manager.remove_ip_blacklist(ip)
            self._refresh_blacklist()
