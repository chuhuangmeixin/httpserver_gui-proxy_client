#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块
"""

import json
import os
import shutil


class ConfigManager:
    """配置管理器"""

    def __init__(self):
        if getattr(sys, 'frozen', False):
            self.config_dir = os.path.dirname(sys.executable)
        else:
            self.config_dir = os.path.dirname(os.path.abspath(__file__))

        self.config_file = os.path.join(self.config_dir, 'proxy_config.json')
        self._init_config()

    def _init_config(self):
        """初始化默认配置"""
        if not os.path.exists(self.config_file):
            default_config = {
                'current_profile': '默认',
                'profiles': {
                    '默认': {
                        'proxy_type': 'HTTP',
                        'host': '127.0.0.1',
                        'port': 8080,
                        'username': '',
                        'password': '',
                        'test_url': 'www.baidu.com',
                        'timeout': 10
                    }
                },
                'settings': {
                    'auto_test': True,
                    'show_password': False,
                    'theme': 'default'
                },
                'history': []
            }
            self._save_json(self.config_file, default_config)

    def _load_json(self, filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载配置失败: {e}")
            return {}

    def _save_json(self, filepath, data):
        try:
            if os.path.exists(filepath):
                backup = filepath + '.bak'
                shutil.copy2(filepath, backup)

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存配置失败: {e}")
            return False

    def get_config(self):
        return self._load_json(self.config_file)

    def save_config(self, config):
        return self._save_json(self.config_file, config)

    def get_profiles(self):
        config = self.get_config()
        return config.get('profiles', {})

    def get_profile(self, name):
        profiles = self.get_profiles()
        return profiles.get(name, {})

    def save_profile(self, name, profile_data):
        config = self.get_config()
        if 'profiles' not in config:
            config['profiles'] = {}
        config['profiles'][name] = profile_data
        return self.save_config(config)

    def delete_profile(self, name):
        config = self.get_config()
        if 'profiles' in config and name in config['profiles']:
            del config['profiles'][name]
            if config.get('current_profile') == name:
                profiles = list(config['profiles'].keys())
                config['current_profile'] = profiles[0] if profiles else ''
            return self.save_config(config)
        return False

    def get_current_profile(self):
        config = self.get_config()
        current = config.get('current_profile', '')
        if current:
            return current, config.get('profiles', {}).get(current, {})
        profiles = config.get('profiles', {})
        if profiles:
            first = list(profiles.keys())[0]
            return first, profiles[first]
        return '', {}

    def set_current_profile(self, name):
        config = self.get_config()
        config['current_profile'] = name
        return self.save_config(config)

    def add_history(self, record):
        config = self.get_config()
        if 'history' not in config:
            config['history'] = []

        config['history'].insert(0, record)
        if len(config['history']) > 50:
            config['history'] = config['history'][:50]

        return self.save_config(config)

    def get_history(self):
        config = self.get_config()
        return config.get('history', [])

    def clear_history(self):
        config = self.get_config()
        config['history'] = []
        return self.save_config(config)

    def get_settings(self):
        config = self.get_config()
        return config.get('settings', {})

    def save_settings(self, settings):
        config = self.get_config()
        config['settings'] = settings
        return self.save_config(config)


import sys
