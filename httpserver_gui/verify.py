#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速验证脚本 - 验证程序能否正常启动
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 测试导入所有模块
print("测试导入模块...")
try:
    from core.config_manager import ConfigManager
    from core.strongswan_manager import StrongSwanManager
    from utils.ip_utils import is_valid_ip, is_valid_port
    print("  核心模块: OK")
except Exception as e:
    print(f"  核心模块: 失败 - {e}")
    sys.exit(1)

try:
    import tkinter as tk
    from tkinter import ttk
    print("  Tkinter: OK")
except Exception as e:
    print(f"  Tkinter: 失败 - {e}")
    sys.exit(1)

try:
    from gui.main_window import MainWindow
    from gui.user_management import UserManagementFrame
    from gui.server_config import ServerConfigFrame
    from gui.connection_monitor import ConnectionMonitorFrame
    from gui.ip_restriction import IPRestrictionFrame
    from gui.proxy_config import ProxyConfigFrame
    print("  GUI模块: OK")
except Exception as e:
    print(f"  GUI模块: 失败 - {e}")
    sys.exit(1)

# 测试配置管理器
print("\n测试配置管理器...")
try:
    cm = ConfigManager()
    users = cm.get_users()
    config = cm.get_server_config()
    print(f"  用户数: {len(users)}")
    print(f"  服务器域名: {config.get('server_domain')}")
    print("  配置管理: OK")
except Exception as e:
    print(f"  配置管理: 失败 - {e}")
    sys.exit(1)

# 测试配置生成
print("\n测试配置生成...")
try:
    sm = StrongSwanManager(cm)
    ipsec_conf = sm.generate_ipsec_conf()
    secrets = sm.generate_ipsec_secrets()
    print(f"  ipsec.conf: {len(ipsec_conf)} 字节")
    print(f"  ipsec.secrets: {len(secrets)} 字节")
    print("  配置生成: OK")
except Exception as e:
    print(f"  配置生成: 失败 - {e}")
    sys.exit(1)

print("\n" + "=" * 50)
print("  所有验证通过！程序可以正常运行。")
print("=" * 50)
print()
print("提示：")
print("  - 双击 IKEv2 VPN Manager.exe 启动GUI界面")
print("  - 配置文件将生成在程序同目录的 config 文件夹中")
print("  - 实际VPN服务需要在Linux服务器上部署strongSwan")
