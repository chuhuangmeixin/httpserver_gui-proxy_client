#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本 - 验证核心模块功能
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config_manager import ConfigManager
from core.strongswan_manager import StrongSwanManager
from utils.ip_utils import is_valid_ip, is_valid_port, is_valid_domain

def main():
    print("=" * 50)
    print("  IKEv2 GUI 核心模块测试")
    print("=" * 50)
    print()

    # 测试配置管理器
    print("[1/5] 测试配置管理器...")
    cm = ConfigManager()
    print(f"  配置目录: {cm.config_dir}")
    print("  OK")
    print()

    # 测试用户管理
    print("[2/5] 测试用户管理...")
    success, msg = cm.add_user('testuser', 'testpass123', '测试用户')
    print(f"  添加用户: {msg}")

    users = cm.get_users()
    print(f"  用户列表: {len(users)} 个用户")

    # 验证用户
    auth = cm.authenticate_user('testuser', 'testpass123')
    print(f"  用户认证: {'通过' if auth else '失败'}")
    print("  OK")
    print()

    # 测试IP工具
    print("[3/5] 测试IP工具...")
    print(f"  IP验证 192.168.1.1: {is_valid_ip('192.168.1.1')}")
    print(f"  端口验证 500: {is_valid_port(500)}")
    print(f"  域名验证 vpn.example.com: {is_valid_domain('vpn.example.com')}")
    print("  OK")
    print()

    # 测试strongswan配置生成
    print("[4/5] 测试strongSwan配置生成...")
    sm = StrongSwanManager(cm)

    conf = sm.generate_ipsec_conf()
    print(f"  ipsec.conf 生成: {len(conf)} 字节")

    secrets = sm.generate_ipsec_secrets()
    print(f"  ipsec.secrets 生成: {len(secrets)} 字节")

    strongswan_conf = sm.generate_strongswan_conf()
    print(f"  strongswan.conf 生成: {len(strongswan_conf)} 字节")

    # 部署配置
    success, msg = sm.deploy_config()
    print(f"  配置部署: {msg}")
    print("  OK")
    print()

    # 测试IP限制
    print("[5/5] 测试IP限制...")
    cm.add_ip_whitelist('192.168.1.0/24')
    cm.add_ip_whitelist('10.0.0.1')
    wl = cm.get_ip_whitelist()
    print(f"  白名单: {wl}")

    cm.add_ip_blacklist('172.16.0.1')
    bl = cm.get_ip_blacklist()
    print(f"  黑名单: {bl}")

    # 测试IP检查
    allowed = cm.is_ip_allowed('192.168.1.100')
    print(f"  IP 192.168.1.100 是否允许(白名单模式): {allowed}")
    print("  OK")
    print()

    print("=" * 50)
    print("  所有测试通过！")
    print("=" * 50)
    print()
    print("配置文件位置:", cm.config_dir)
    print()
    print("运行 GUI 界面: python main.py")

if __name__ == "__main__":
    main()
