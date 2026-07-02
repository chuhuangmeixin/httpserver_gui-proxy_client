#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用户管理界面
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import random
import string


class UserManagementFrame(ttk.Frame):
    """用户管理面板"""

    def __init__(self, master, config_manager, server_manager):
        super().__init__(master)
        self.config_manager = config_manager
        self.server_manager = server_manager

        self._create_widgets()
        self._load_users()

    def _create_widgets(self):
        toolbar = ttk.Frame(self)
        toolbar.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(toolbar, text="用户管理", font=('Microsoft YaHei', 14, 'bold')).pack(side=tk.LEFT)

        btn_frame = ttk.Frame(toolbar)
        btn_frame.pack(side=tk.RIGHT)

        ttk.Button(btn_frame, text="添加用户", command=self._add_user_dialog).pack(side=tk.LEFT, padx=3)
        ttk.Button(btn_frame, text="编辑用户", command=self._edit_user_dialog).pack(side=tk.LEFT, padx=3)
        ttk.Button(btn_frame, text="删除用户", command=self._delete_user).pack(side=tk.LEFT, padx=3)
        ttk.Button(btn_frame, text="重置密码", command=self._reset_password).pack(side=tk.LEFT, padx=3)
        ttk.Button(btn_frame, text="刷新", command=self._load_users).pack(side=tk.LEFT, padx=3)

        search_frame = ttk.Frame(self)
        search_frame.pack(fill=tk.X, padx=10, pady=(0, 5))

        ttk.Label(search_frame, text="搜索:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self._filter_users())
        ttk.Entry(search_frame, textvariable=self.search_var, width=30).pack(side=tk.LEFT, padx=5)

        list_frame = ttk.LabelFrame(self, text="用户列表")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ('username', 'description', 'enabled', 'last_login', 'total_connections', 'created_at')
        self.tree = ttk.Treeview(list_frame, columns=columns, show='headings')

        self.tree.heading('username', text='用户名')
        self.tree.heading('description', text='描述')
        self.tree.heading('enabled', text='状态')
        self.tree.heading('last_login', text='最后登录')
        self.tree.heading('total_connections', text='连接次数')
        self.tree.heading('created_at', text='创建时间')

        self.tree.column('username', width=120, anchor=tk.CENTER)
        self.tree.column('description', width=150, anchor=tk.W)
        self.tree.column('enabled', width=60, anchor=tk.CENTER)
        self.tree.column('last_login', width=140, anchor=tk.CENTER)
        self.tree.column('total_connections', width=80, anchor=tk.CENTER)
        self.tree.column('created_at', width=140, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0), pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 5), pady=5)

        self.tree.bind('<Double-1>', lambda e: self._edit_user_dialog())

        stats_frame = ttk.Frame(self)
        stats_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        self.stats_label = ttk.Label(stats_frame, text="总用户数: 0 | 启用: 0 | 禁用: 0")
        self.stats_label.pack(side=tk.LEFT)

        import_export_frame = ttk.Frame(stats_frame)
        import_export_frame.pack(side=tk.RIGHT)

        ttk.Button(import_export_frame, text="导出用户", command=self._export_users).pack(side=tk.LEFT, padx=3)
        ttk.Button(import_export_frame, text="生成配置", command=self._generate_config).pack(side=tk.LEFT, padx=3)

    def _load_users(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        users = self.config_manager.get_users()
        enabled_count = 0
        disabled_count = 0

        for user in users:
            enabled = user.get('enabled', True)
            if enabled:
                enabled_count += 1
                status_text = "启用"
            else:
                disabled_count += 1
                status_text = "禁用"

            self.tree.insert('', tk.END, values=(
                user['username'],
                user.get('description', ''),
                status_text,
                user.get('last_login', '从未登录'),
                user.get('total_connections', 0),
                user.get('created_at', '')
            ), tags=('enabled' if enabled else 'disabled',))

        self.tree.tag_configure('disabled', foreground='#95a5a6')
        total = len(users)
        self.stats_label.configure(text=f"总用户数: {total} | 启用: {enabled_count} | 禁用: {disabled_count}")

    def _filter_users(self):
        self._load_users()
        search_text = self.search_var.get().lower()
        if search_text:
            items = self.tree.get_children()
            for item in items:
                values = self.tree.item(item, 'values')
                if search_text not in str(values[0]).lower() and search_text not in str(values[1]).lower():
                    self.tree.detach(item)

    def _get_selected_user(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一个用户")
            return None
        return self.tree.item(selected[0], 'values')[0]

    def _add_user_dialog(self):
        dialog = UserDialog(self, "添加用户")
        self.wait_window(dialog)

        if dialog.result:
            username, password, description, enabled = dialog.result
            success, msg = self.config_manager.add_user(username, password, description, enabled)
            if success:
                self._load_users()
                self._apply_config_change()
                messagebox.showinfo("成功", msg)
            else:
                messagebox.showerror("错误", msg)

    def _edit_user_dialog(self):
        username = self._get_selected_user()
        if not username:
            return

        users = self.config_manager.get_users()
        user = None
        for u in users:
            if u['username'] == username:
                user = u
                break
        if not user:
            return

        dialog = UserDialog(self, "编辑用户", user)
        self.wait_window(dialog)

        if dialog.result:
            new_username, password, description, enabled = dialog.result
            self.config_manager.delete_user(username)
            self.config_manager.add_user(new_username, password, description, enabled)
            if new_username != username:
                users = self.config_manager.get_users()
                for u in users:
                    if u['username'] == new_username:
                        u['last_login'] = user.get('last_login', '')
                        u['total_connections'] = user.get('total_connections', 0)
                        u['created_at'] = user.get('created_at', u['created_at'])
                        self.config_manager._save_json(self.config_manager.users_file, {'users': users})
                        break

            self._load_users()
            self._apply_config_change()
            messagebox.showinfo("成功", "用户更新成功")

    def _delete_user(self):
        username = self._get_selected_user()
        if not username:
            return
        if messagebox.askyesno("确认", f"确定要删除用户 '{username}' 吗？"):
            self.config_manager.delete_user(username)
            self._load_users()
            self._apply_config_change()
            messagebox.showinfo("成功", "用户已删除")

    def _reset_password(self):
        username = self._get_selected_user()
        if not username:
            return

        new_password = self._generate_password()
        if messagebox.askyesno("确认", f"将用户 '{username}' 的密码重置为:\n\n{new_password}\n\n确定吗？"):
            self.config_manager.update_user(username, password=new_password)
            self._load_users()
            self._apply_config_change()
            messagebox.showinfo("成功", f"密码已重置为: {new_password}")

    def _generate_password(self, length=12):
        chars = string.ascii_letters + string.digits + '!@#$%^&*'
        return ''.join(random.choice(chars) for _ in range(length))

    def _export_users(self):
        users = self.config_manager.get_users()
        if not users:
            messagebox.showinfo("提示", "没有用户可导出")
            return
        try:
            import os
            export_path = os.path.join(self.config_manager.config_dir, 'users_export.txt')
            with open(export_path, 'w', encoding='utf-8') as f:
                f.write("=== 代理服务器用户列表 ===\n\n")
                for user in users:
                    status = "启用" if user.get('enabled', True) else "禁用"
                    f.write(f"用户名: {user['username']}\n")
                    f.write(f"密码: {user['password']}\n")
                    f.write(f"描述: {user.get('description', '')}\n")
                    f.write(f"状态: {status}\n")
                    f.write(f"最后登录: {user.get('last_login', '从未登录')}\n")
                    f.write(f"连接次数: {user.get('total_connections', 0)}\n")
                    f.write("-" * 40 + "\n")
            messagebox.showinfo("成功", f"用户列表已导出到:\n{export_path}")
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {str(e)}")

    def _generate_config(self):
        success, msg = self.server_manager.deploy_config()
        if success:
            messagebox.showinfo("成功", f"{msg}\n\n配置文件已保存到: {self.config_manager.config_dir}")
        else:
            messagebox.showerror("错误", msg)

    def _apply_config_change(self):
        self.server_manager.deploy_config()


class UserDialog(tk.Toplevel):
    def __init__(self, master, title, user=None):
        super().__init__(master)
        self.title(title)
        self.result = None
        self.geometry("400x350")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        self._create_widgets(user)
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - 400) // 2
        y = master.winfo_rooty() + (master.winfo_height() - 350) // 2
        self.geometry(f"+{x}+{y}")

    def _create_widgets(self, user):
        form = ttk.Frame(self, padding=20)
        form.pack(fill=tk.BOTH, expand=True)

        ttk.Label(form, text="用户名:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.username_var = tk.StringVar(value=user['username'] if user else '')
        ttk.Entry(form, textvariable=self.username_var, width=30).grid(row=0, column=1, pady=5)

        ttk.Label(form, text="密码:").grid(row=1, column=0, sticky=tk.W, pady=5)
        password_frame = ttk.Frame(form)
        password_frame.grid(row=1, column=1, pady=5, sticky=tk.W)
        self.password_var = tk.StringVar(value=user['password'] if user else '')
        self.password_entry = ttk.Entry(password_frame, textvariable=self.password_var, width=22, show='*')
        self.password_entry.pack(side=tk.LEFT)
        self.show_password = tk.BooleanVar(value=False)
        ttk.Checkbutton(password_frame, text="显示", variable=self.show_password,
                        command=self._toggle_password).pack(side=tk.LEFT, padx=5)

        ttk.Button(form, text="生成随机密码", command=self._generate_random_password).grid(
            row=2, column=1, sticky=tk.W, pady=(0, 10))

        ttk.Label(form, text="确认密码:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.confirm_password_var = tk.StringVar(value=user['password'] if user else '')
        ttk.Entry(form, textvariable=self.confirm_password_var, width=30, show='*').grid(row=3, column=1, pady=5)

        ttk.Label(form, text="描述:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.description_var = tk.StringVar(value=user.get('description', '') if user else '')
        ttk.Entry(form, textvariable=self.description_var, width=30).grid(row=4, column=1, pady=5)

        ttk.Label(form, text="状态:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.enabled_var = tk.BooleanVar(value=user.get('enabled', True) if user else True)
        ttk.Checkbutton(form, text="启用该用户", variable=self.enabled_var).grid(row=5, column=1, sticky=tk.W, pady=5)

        btn_frame = ttk.Frame(self, padding=(0, 0, 20, 20))
        btn_frame.pack(fill=tk.X)

        ttk.Button(btn_frame, text="取消", command=self.destroy, width=10).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="确定", command=self._on_ok, width=10).pack(side=tk.RIGHT)

    def _toggle_password(self):
        self.password_entry.configure(show='' if self.show_password.get() else '*')

    def _generate_random_password(self):
        chars = string.ascii_letters + string.digits + '!@#$%^&*'
        password = ''.join(random.choice(chars) for _ in range(12))
        self.password_var.set(password)
        self.confirm_password_var.set(password)

    def _on_ok(self):
        username = self.username_var.get().strip()
        password = self.password_var.get()
        confirm_password = self.confirm_password_var.get()
        description = self.description_var.get().strip()
        enabled = self.enabled_var.get()

        if not username:
            messagebox.showerror("错误", "用户名不能为空")
            return
        if not password:
            messagebox.showerror("错误", "密码不能为空")
            return
        if password != confirm_password:
            messagebox.showerror("错误", "两次输入的密码不一致")
            return
        if len(password) < 6:
            if not messagebox.askyesno("确认", "密码长度建议至少6位，确定继续吗？"):
                return

        self.result = (username, password, description, enabled)
        self.destroy()
