#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理客户端核心模块
支持 HTTP/HTTPS 代理和 SOCKS5 代理连接测试
"""

import socket
import struct
import base64
import time
import threading


class ProxyTester:
    """代理连接测试器"""

    @staticmethod
    def test_http_proxy(host, port, username=None, password=None, test_url='www.baidu.com', timeout=10):
        """测试HTTP代理连接"""
        result = {
            'success': False,
            'message': '',
            'response_time': 0,
            'status_code': None,
            'proxy_type': 'HTTP'
        }

        start_time = time.time()
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            sock.connect((host, int(port)))

            # 构建CONNECT请求（测试HTTPS连接能力）
            request = f"CONNECT {test_url}:443 HTTP/1.1\r\n"
            request += f"Host: {test_url}:443\r\n"

            if username and password:
                auth = base64.b64encode(f"{username}:{password}".encode()).decode()
                request += f"Proxy-Authorization: Basic {auth}\r\n"

            request += "\r\n"

            sock.send(request.encode())

            # 读取响应
            response = b''
            while True:
                data = sock.recv(4096)
                if not data:
                    break
                response += data
                if b'\r\n\r\n' in response:
                    break

            elapsed = time.time() - start_time
            result['response_time'] = round(elapsed * 1000, 2)

            if response:
                first_line = response.split(b'\r\n')[0].decode('utf-8', errors='ignore')
                parts = first_line.split()
                if len(parts) >= 2:
                    result['status_code'] = parts[1]

                if b'200' in response:
                    result['success'] = True
                    result['message'] = '连接成功'
                elif b'407' in response:
                    result['success'] = False
                    result['message'] = '认证失败：用户名或密码错误'
                elif b'403' in response:
                    result['success'] = False
                    result['message'] = '访问被拒绝'
                elif b'502' in response:
                    result['success'] = False
                    result['message'] = '代理服务器无法连接目标'
                else:
                    result['success'] = False
                    result['message'] = f'代理返回: {first_line}'
            else:
                result['success'] = False
                result['message'] = '无响应数据'

            sock.close()

        except socket.timeout:
            elapsed = time.time() - start_time
            result['response_time'] = round(elapsed * 1000, 2)
            result['message'] = '连接超时'
        except ConnectionRefusedError:
            result['message'] = '连接被拒绝：代理服务器端口未开放'
        except socket.gaierror:
            result['message'] = '域名解析失败：无法解析代理服务器地址'
        except Exception as e:
            result['message'] = f'连接错误: {str(e)}'

        return result

    @staticmethod
    def test_socks5_proxy(host, port, username=None, password=None, test_url='www.baidu.com', timeout=10):
        """测试SOCKS5代理连接"""
        result = {
            'success': False,
            'message': '',
            'response_time': 0,
            'status_code': None,
            'proxy_type': 'SOCKS5'
        }

        start_time = time.time()
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            sock.connect((host, int(port)))

            # SOCKS5 握手
            if username and password:
                # 支持用户名密码认证
                sock.send(b'\x05\x02\x00\x02')  # VER=5, NMETHODS=2, METHODS=NOAUTH, USERNAME/PASSWORD
            else:
                sock.send(b'\x05\x01\x00')  # VER=5, NMETHODS=1, METHOD=NOAUTH

            # 读取方法选择响应
            response = sock.recv(2)
            if len(response) < 2:
                result['message'] = 'SOCKS5握手失败：响应不完整'
                sock.close()
                return result

            ver, method = response[0], response[1]

            if ver != 5:
                result['message'] = '不是有效的SOCKS5服务器'
                sock.close()
                return result

            if method == 0x02:
                # 需要用户名密码认证
                if not username or not password:
                    result['success'] = False
                    result['message'] = '需要用户名密码认证'
                    sock.close()
                    return result

                # 发送认证请求
                auth_req = b'\x01'  # VER=1
                auth_req += bytes([len(username)]) + username.encode()
                auth_req += bytes([len(password)]) + password.encode()
                sock.send(auth_req)

                # 读取认证响应
                auth_resp = sock.recv(2)
                if len(auth_resp) < 2 or auth_resp[1] != 0:
                    result['success'] = False
                    result['message'] = '认证失败：用户名或密码错误'
                    sock.close()
                    return result

            elif method != 0x00:
                result['success'] = False
                result['message'] = '不支持的认证方式'
                sock.close()
                return result

            # 发送CONNECT请求
            target_host = test_url
            target_port = 443

            request = b'\x05\x01\x00'  # VER=5, CMD=CONNECT, RSV=0

            # ATYP=3 (域名)
            request += b'\x03' + bytes([len(target_host)]) + target_host.encode()
            request += struct.pack('!H', target_port)

            sock.send(request)

            # 读取响应
            resp = sock.recv(10)
            if len(resp) < 4:
                result['message'] = 'SOCKS5响应不完整'
                sock.close()
                return result

            reply = resp[1]

            elapsed = time.time() - start_time
            result['response_time'] = round(elapsed * 1000, 2)

            if reply == 0x00:
                result['success'] = True
                result['message'] = '连接成功'
            elif reply == 0x01:
                result['message'] = 'SOCKS5通用故障'
            elif reply == 0x02:
                result['message'] = '连接不允许（规则禁止）'
            elif reply == 0x03:
                result['message'] = '网络不可达'
            elif reply == 0x04:
                result['message'] = '主机不可达'
            elif reply == 0x05:
                result['message'] = '连接被拒绝'
            elif reply == 0x06:
                result['message'] = 'TTL超时'
            elif reply == 0x07:
                result['message'] = '命令不支持'
            elif reply == 0x08:
                result['message'] = '地址类型不支持'
            else:
                result['message'] = f'未知错误代码: {reply}'

            sock.close()

        except socket.timeout:
            elapsed = time.time() - start_time
            result['response_time'] = round(elapsed * 1000, 2)
            result['message'] = '连接超时'
        except ConnectionRefusedError:
            result['message'] = '连接被拒绝：代理服务器端口未开放'
        except socket.gaierror:
            result['message'] = '域名解析失败：无法解析代理服务器地址'
        except Exception as e:
            result['message'] = f'连接错误: {str(e)}'

        return result

    @staticmethod
    def test_speed(host, port, proxy_type='HTTP', username=None, password=None, test_url='http://speed.cloudflare.com/__down?bytes=102400', timeout=30):
        """测试代理下载速度（简单测试）"""
        result = {
            'success': False,
            'speed': 0,
            'downloaded': 0,
            'time': 0
        }

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)

            if proxy_type == 'HTTP':
                sock.connect((host, int(port)))

                from urllib.parse import urlparse
                parsed = urlparse(test_url)
                target_host = parsed.hostname
                target_port = parsed.port or 80
                path = parsed.path or '/'
                if parsed.query:
                    path += '?' + parsed.query

                # 使用CONNECT建立隧道
                request = f"CONNECT {target_host}:{target_port} HTTP/1.1\r\n"
                request += f"Host: {target_host}:{target_port}\r\n"

                if username and password:
                    auth = base64.b64encode(f"{username}:{password}".encode()).decode()
                    request += f"Proxy-Authorization: Basic {auth}\r\n"

                request += "\r\n"
                sock.send(request.encode())

                # 读取CONNECT响应
                response = b''
                while True:
                    data = sock.recv(4096)
                    response += data
                    if b'\r\n\r\n' in response:
                        break

                if b'200' not in response:
                    result['message'] = '代理连接失败'
                    return result

                # 发送HTTP请求
                http_request = f"GET {path} HTTP/1.1\r\n"
                http_request += f"Host: {target_host}\r\n"
                http_request += "Connection: close\r\n\r\n"
                sock.send(http_request.encode())

            elif proxy_type == 'SOCKS5':
                sock.connect((host, int(port)))

                # SOCKS5握手
                if username and password:
                    sock.send(b'\x05\x02\x00\x02')
                else:
                    sock.send(b'\x05\x01\x00')

                resp = sock.recv(2)
                if resp[1] == 0x02 and username and password:
                    auth_req = b'\x01'
                    auth_req += bytes([len(username)]) + username.encode()
                    auth_req += bytes([len(password)]) + password.encode()
                    sock.send(auth_req)
                    sock.recv(2)

                # CONNECT
                from urllib.parse import urlparse
                parsed = urlparse(test_url)
                target_host = parsed.hostname
                target_port = parsed.port or 80
                path = parsed.path or '/'
                if parsed.query:
                    path += '?' + parsed.query

                request = b'\x05\x01\x00\x03'
                request += bytes([len(target_host)]) + target_host.encode()
                request += struct.pack('!H', target_port)
                sock.send(request)

                sock.recv(10)  # 读取响应

                # 发送HTTP请求
                http_request = f"GET {path} HTTP/1.1\r\n"
                http_request += f"Host: {target_host}\r\n"
                http_request += "Connection: close\r\n\r\n"
                sock.send(http_request.encode())

            # 下载数据并计算速度
            start_time = time.time()
            total_bytes = 0
            header_skipped = False

            while True:
                try:
                    data = sock.recv(4096)
                    if not data:
                        break

                    if not header_skipped:
                        if b'\r\n\r\n' in data:
                            header_skipped = True
                            data = data.split(b'\r\n\r\n', 1)[1]
                        else:
                            continue

                    total_bytes += len(data)

                    # 最多测试5秒或1MB
                    if time.time() - start_time > 5 or total_bytes > 1024 * 1024:
                        break

                except socket.timeout:
                    break

            elapsed = time.time() - start_time
            result['downloaded'] = total_bytes
            result['time'] = round(elapsed, 2)

            if elapsed > 0 and total_bytes > 0:
                result['speed'] = round(total_bytes / elapsed, 2)
                result['success'] = True

            sock.close()

        except Exception as e:
            result['message'] = f'速度测试错误: {str(e)}'

        return result
