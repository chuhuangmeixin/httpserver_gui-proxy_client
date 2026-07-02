#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IP工具模块
"""

import ipaddress
import socket
import re


def is_valid_ip(ip_str):
    """检查是否为有效的IP地址"""
    try:
        ipaddress.ip_address(ip_str)
        return True
    except ValueError:
        return False


def is_valid_cidr(cidr_str):
    """检查是否为有效的CIDR格式"""
    try:
        ipaddress.ip_network(cidr_str, strict=False)
        return True
    except ValueError:
        return False


def is_valid_ip_or_cidr(text):
    """检查是否为有效的IP或CIDR"""
    return is_valid_ip(text) or is_valid_cidr(text)


def get_local_ips():
    """获取本机所有IP地址"""
    ips = []
    try:
        hostname = socket.gethostname()
        local_ips = socket.getaddrinfo(hostname, None)
        for info in local_ips:
            ip = info[4][0]
            if ip not in ips:
                ips.append(ip)
    except Exception:
        pass

    # 也添加localhost
    if '127.0.0.1' not in ips:
        ips.insert(0, '127.0.0.1')

    return ips


def get_public_ip():
    """获取公网IP（需要网络连接）"""
    try:
        import urllib.request
        response = urllib.request.urlopen('https://api.ipify.org', timeout=5)
        return response.read().decode('utf8')
    except Exception:
        return None


def ip_in_network(ip, network):
    """检查IP是否在网络中"""
    try:
        ip_obj = ipaddress.ip_address(ip)
        net_obj = ipaddress.ip_network(network, strict=False)
        return ip_obj in net_obj
    except ValueError:
        return False


def format_bytes(bytes_num):
    """格式化字节数为可读格式"""
    if bytes_num < 1024:
        return f"{bytes_num} B"
    elif bytes_num < 1024 * 1024:
        return f"{bytes_num / 1024:.2f} KB"
    elif bytes_num < 1024 * 1024 * 1024:
        return f"{bytes_num / (1024 * 1024):.2f} MB"
    else:
        return f"{bytes_num / (1024 * 1024 * 1024):.2f} GB"


def is_valid_port(port):
    """检查端口是否有效"""
    try:
        port = int(port)
        return 1 <= port <= 65535
    except (ValueError, TypeError):
        return False


def is_valid_domain(domain):
    """检查域名是否有效"""
    pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$'
    return bool(re.match(pattern, domain))
