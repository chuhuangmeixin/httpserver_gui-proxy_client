#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理器
负责管理服务器配置的读写
"""

import json
import os
import shutil
from datetime import datetime


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_dir=None):
        if config_dir is None:
            # 默认配置目录
            self.config_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                'config'
            )
        else:
            self.config_dir = config_dir

        # 确保配置目录存在
        os.makedirs(self.config_dir, exist_ok=True)

        # 配置文件路径
        self.server_config_file = os.path.join(self.config_dir, 'server_config.json')
        self.users_file = os.path.join(self.config_dir, 'users.json')
        self.ip_whitelist_file = os.path.join(self.config_dir, 'ip_whitelist.json')
        self.ip_blacklist_file = os.path.join(self.config_dir, 'ip_blacklist.json')

        # 初始化默认配置
        self._init_default_config()

    def _init_default_config(self):
        """初始化默认配置"""
        # 服务器配置
        if not os.path.exists(self.server_config_file):
            default_server_config = {
                'server_domain': 'proxy.example.com',
                'listen_address': '0.0.0.0',
                'enable_http_proxy': True,
                'http_proxy_port': 8080,
                'enable_socks_proxy': True,
                'socks_proxy_port': 1080,
                'proxy_auth_required': True,
                'ike_port': 500,
                'natt_port': 4500,
                'virtual_ip_pool': '10.10.10.0/24',
                'dns_servers': ['8.8.8.8', '8.8.4.4'],
                'enable_proxy': False,
                'proxy_address': '',
                'proxy_port': 8080,
                'enable_ip_restriction': False,
                'ip_restriction_mode': 'whitelist',
                'internal_subnets': ['192.168.1.0/24'],
                'enable_nat': True,
                'ike_encryption': 'aes256-sha256-modp2048',
                'esp_encryption': 'aes256-sha256-modp2048',
                'cert_file': '',
                'key_file': '',
                'ca_cert_file': '',
                'auto_start': False,
                'server_mode': 'proxy'
            }
            self._save_json(self.server_config_file, default_server_config)

        # 用户配置
        if not os.path.exists(self.users_file):
            self._save_json(self.users_file, {'users': []})

        # IP白名单
        if not os.path.exists(self.ip_whitelist_file):
            self._save_json(self.ip_whitelist_file, {'ips': []})

        # IP黑名单
        if not os.path.exists(self.ip_blacklist_file):
            self._save_json(self.ip_blacklist_file, {'ips': []})

    def _load_json(self, filepath):
        """加载JSON文件"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载配置文件失败 {filepath}: {e}")
            return {}

    def _save_json(self, filepath, data):
        """保存JSON文件"""
        try:
            # 先备份
            if os.path.exists(filepath):
                backup = filepath + '.bak'
                shutil.copy2(filepath, backup)

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存配置文件失败 {filepath}: {e}")
            return False

    # ==================== 服务器配置 ====================

    def get_server_config(self):
        """获取服务器配置"""
        return self._load_json(self.server_config_file)

    def save_server_config(self, config):
        """保存服务器配置"""
        return self._save_json(self.server_config_file, config)

    def update_server_config(self, key, value):
        """更新单个配置项"""
        config = self.get_server_config()
        config[key] = value
        return self.save_server_config(config)

    # ==================== 用户管理 ====================

    def get_users(self):
        """获取所有用户"""
        data = self._load_json(self.users_file)
        return data.get('users', [])

    def add_user(self, username, password, description='', enabled=True):
        """添加用户"""
        users = self.get_users()

        # 检查用户是否已存在
        for user in users:
            if user['username'] == username:
                return False, '用户已存在'

        user = {
            'username': username,
            'password': password,
            'description': description,
            'enabled': enabled,
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'last_login': '',
            'total_connections': 0
        }
        users.append(user)
        return self._save_json(self.users_file, {'users': users}), '用户添加成功'

    def delete_user(self, username):
        """删除用户"""
        users = self.get_users()
        users = [u for u in users if u['username'] != username]
        return self._save_json(self.users_file, {'users': users})

    def update_user(self, username, **kwargs):
        """更新用户信息"""
        users = self.get_users()
        for user in users:
            if user['username'] == username:
                for key, value in kwargs.items():
                    user[key] = value
                return self._save_json(self.users_file, {'users': users})
        return False

    def authenticate_user(self, username, password):
        """验证用户"""
        users = self.get_users()
        for user in users:
            if user['username'] == username and user['password'] == password and user['enabled']:
                # 更新登录信息
                user['last_login'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                user['total_connections'] = user.get('total_connections', 0) + 1
                self._save_json(self.users_file, {'users': users})
                return True
        return False

    # ==================== IP限制 ====================

    def get_ip_whitelist(self):
        """获取IP白名单"""
        data = self._load_json(self.ip_whitelist_file)
        return data.get('ips', [])

    def add_ip_whitelist(self, ip):
        """添加IP到白名单"""
        ips = self.get_ip_whitelist()
        if ip not in ips:
            ips.append(ip)
            return self._save_json(self.ip_whitelist_file, {'ips': ips})
        return True

    def remove_ip_whitelist(self, ip):
        """从白名单移除IP"""
        ips = self.get_ip_whitelist()
        ips = [i for i in ips if i != ip]
        return self._save_json(self.ip_whitelist_file, {'ips': ips})

    def get_ip_blacklist(self):
        """获取IP黑名单"""
        data = self._load_json(self.ip_blacklist_file)
        return data.get('ips', [])

    def add_ip_blacklist(self, ip):
        """添加IP到黑名单"""
        ips = self.get_ip_blacklist()
        if ip not in ips:
            ips.append(ip)
            return self._save_json(self.ip_blacklist_file, {'ips': ips})
        return True

    def remove_ip_blacklist(self, ip):
        """从黑名单移除IP"""
        ips = self.get_ip_blacklist()
        ips = [i for i in ips if i != ip]
        return self._save_json(self.ip_blacklist_file, {'ips': ips})

    def is_ip_allowed(self, ip):
        """检查IP是否被允许"""
        config = self.get_server_config()
        if not config.get('enable_ip_restriction', False):
            return True

        mode = config.get('ip_restriction_mode', 'whitelist')
        if mode == 'whitelist':
            whitelist = self.get_ip_whitelist()
            return self._ip_in_list(ip, whitelist)
        else:
            blacklist = self.get_ip_blacklist()
            return not self._ip_in_list(ip, blacklist)

    def _ip_in_list(self, ip, ip_list):
        """检查IP是否在列表中（支持CIDR）"""
        import ipaddress
        try:
            ip_obj = ipaddress.ip_address(ip)
            for entry in ip_list:
                try:
                    if '/' in entry:
                        network = ipaddress.ip_network(entry, strict=False)
                        if ip_obj in network:
                            return True
                    else:
                        if ip == entry:
                            return True
                except ValueError:
                    continue
        except ValueError:
            pass
        return False
