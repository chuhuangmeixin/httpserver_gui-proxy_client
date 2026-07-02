#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统代理管理模块
通过修改Windows注册表实现系统代理一键开关
"""

import sys
import os
import subprocess
import winreg


class SystemProxyManager:
    """Windows系统代理管理器"""

    INTERNET_SETTINGS_KEY = r'Software\Microsoft\Windows\CurrentVersion\Internet Settings'

    @classmethod
    def is_windows(cls):
        """判断是否为Windows系统"""
        return sys.platform.startswith('win')

    @classmethod
    def get_proxy_status(cls):
        """获取当前系统代理状态"""
        if not cls.is_windows():
            return {
                'enabled': False,
                'proxy_server': '',
                'bypass_list': '',
                'message': '仅支持Windows系统'
            }

        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, cls.INTERNET_SETTINGS_KEY)
            proxy_enable, _ = winreg.QueryValueEx(key, 'ProxyEnable')
            proxy_server = ''
            bypass_list = ''

            try:
                proxy_server, _ = winreg.QueryValueEx(key, 'ProxyServer')
            except FileNotFoundError:
                pass

            try:
                bypass_list, _ = winreg.QueryValueEx(key, 'ProxyOverride')
            except FileNotFoundError:
                pass

            winreg.CloseKey(key)

            return {
                'enabled': bool(proxy_enable),
                'proxy_server': proxy_server,
                'bypass_list': bypass_list,
                'message': '代理已启用' if proxy_enable else '代理未启用'
            }

        except Exception as e:
            return {
                'enabled': False,
                'proxy_server': '',
                'bypass_list': '',
                'message': f'读取失败: {str(e)}'
            }

    @classmethod
    def enable_proxy(cls, proxy_server, bypass_list='localhost;127.0.0.1;<local>'):
        """启用系统代理"""
        if not cls.is_windows():
            return False, '仅支持Windows系统'

        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                cls.INTERNET_SETTINGS_KEY,
                0,
                winreg.KEY_SET_VALUE
            )

            winreg.SetValueEx(key, 'ProxyEnable', 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, 'ProxyServer', 0, winreg.REG_SZ, proxy_server)
            winreg.SetValueEx(key, 'ProxyOverride', 0, winreg.REG_SZ, bypass_list)

            winreg.CloseKey(key)

            # 刷新系统代理设置
            cls._refresh_internet_settings()

            return True, '系统代理已启用'

        except Exception as e:
            return False, f'启用失败: {str(e)}'

    @classmethod
    def disable_proxy(cls):
        """关闭系统代理"""
        if not cls.is_windows():
            return False, '仅支持Windows系统'

        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                cls.INTERNET_SETTINGS_KEY,
                0,
                winreg.KEY_SET_VALUE
            )

            winreg.SetValueEx(key, 'ProxyEnable', 0, winreg.REG_DWORD, 0)

            winreg.CloseKey(key)

            cls._refresh_internet_settings()

            return True, '系统代理已关闭'

        except Exception as e:
            return False, f'关闭失败: {str(e)}'

    @classmethod
    def _refresh_internet_settings(cls):
        """刷新Internet设置，使代理立即生效"""
        try:
            # 使用WinINet API刷新设置
            import ctypes
            from ctypes import wintypes

            INTERNET_OPTION_SETTINGS_CHANGED = 39
            INTERNET_OPTION_REFRESH = 37

            try:
                wininet = ctypes.windll.wininet
                wininet.InternetSetOptionW(0, INTERNET_OPTION_SETTINGS_CHANGED, 0, 0)
                wininet.InternetSetOptionW(0, INTERNET_OPTION_REFRESH, 0, 0)
            except Exception:
                pass

        except Exception:
            pass

    @classmethod
    def set_http_proxy(cls, host, port, bypass_list='localhost;127.0.0.1;<local>'):
        """设置HTTP代理（同时用于HTTP和HTTPS）"""
        proxy_server = f'http={host}:{port};https={host}:{port}'
        return cls.enable_proxy(proxy_server, bypass_list)

    @classmethod
    def set_socks_proxy(cls, host, port, bypass_list='localhost;127.0.0.1;<local>'):
        """设置SOCKS代理"""
        proxy_server = f'socks={host}:{port}'
        return cls.enable_proxy(proxy_server, bypass_list)

    @classmethod
    def get_network_interfaces(cls):
        """获取网络接口列表"""
        interfaces = []
        try:
            import socket
            hostname = socket.gethostname()
            local_ips = socket.gethostbyname_ex(hostname)[2]
            for ip in local_ips:
                interfaces.append({
                    'name': f'本地连接 ({ip})',
                    'ip': ip,
                    'type': 'ethernet'
                })
        except Exception:
            pass

        # 使用ipconfig获取更多信息
        try:
            result = subprocess.run(['ipconfig'], capture_output=True, text=True, timeout=5)
            lines = result.stdout.split('\n')
            current_adapter = None
            for line in lines:
                line = line.strip()
                if line.endswith(':') and '适配器' in line:
                    current_adapter = line.rstrip(':')
                elif current_adapter and 'IPv4' in line and ':' in line:
                    ip = line.split(':')[-1].strip()
                    exists = any(i['ip'] == ip for i in interfaces)
                    if not exists:
                        interfaces.append({
                            'name': current_adapter,
                            'ip': ip,
                            'type': 'ethernet'
                        })
        except Exception:
            pass

        return interfaces

    @classmethod
    def get_traffic_stats(cls):
        """获取网络流量统计（简单实现）"""
        try:
            import psutil
            stats = psutil.net_io_counters()
            return {
                'bytes_sent': stats.bytes_sent,
                'bytes_recv': stats.bytes_recv,
                'packets_sent': stats.packets_sent,
                'packets_recv': stats.packets_recv
            }
        except ImportError:
            return None
        except Exception:
            return None

    @classmethod
    def check_tap_driver(cls):
        """检查是否安装了TAP虚拟网卡驱动"""
        if not cls.is_windows():
            return False, '仅支持Windows系统'

        try:
            result = subprocess.run(
                ['ipconfig', '/all'],
                capture_output=True, text=True, timeout=5
            )
            tap_found = False
            tap_names = []

            lines = result.stdout.split('\n')
            current_adapter = None

            for line in lines:
                line = line.strip()
                if line.endswith(':') and ('适配器' in line or 'adapter' in line.lower()):
                    current_adapter = line.rstrip(':')
                if current_adapter and ('TAP' in current_adapter.upper() or 'TUN' in current_adapter.upper()):
                    tap_found = True
                    tap_names.append(current_adapter)

            if tap_found:
                return True, f'检测到TAP虚拟网卡: {", ".join(tap_names)}'
            else:
                return False, '未检测到TAP虚拟网卡驱动'

        except Exception as e:
            return False, f'检测失败: {str(e)}'
