#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理服务器管理器
支持 HTTP/HTTPS 代理和 SOCKS5 代理
纯Python实现，无需外部依赖
"""

import socket
import threading
import time
import select
import struct
import hashlib
import base64
from datetime import datetime


class ProxyServerManager:
    """代理服务器管理器"""

    def __init__(self, config_manager):
        self.config_manager = config_manager
        self._running = False
        self._server_threads = []
        self._clients = []  # 已连接客户端列表
        self._clients_lock = threading.Lock()
        self._total_download = 0
        self._total_upload = 0
        self._total_connections = 0

    def get_service_status(self):
        """获取服务状态"""
        return {
            'running': self._running,
            'connections': len(self._clients),
            'total_download': self._total_download,
            'total_upload': self._total_upload,
            'total_connections': self._total_connections,
            'message': '运行中' if self._running else '已停止'
        }

    def start_service(self):
        """启动代理服务"""
        if self._running:
            return False, "服务已在运行"

        try:
            config = self.config_manager.get_server_config()
            listen_addr = config.get('listen_address', '0.0.0.0')

            # 启动HTTP代理
            http_port = config.get('http_proxy_port', 8080)
            if config.get('enable_http_proxy', True):
                http_thread = threading.Thread(
                    target=self._run_http_proxy,
                    args=(listen_addr, http_port),
                    daemon=True
                )
                http_thread.start()
                self._server_threads.append(http_thread)

            # 启动SOCKS5代理
            socks_port = config.get('socks_proxy_port', 1080)
            if config.get('enable_socks_proxy', True):
                socks_thread = threading.Thread(
                    target=self._run_socks5_proxy,
                    args=(listen_addr, socks_port),
                    daemon=True
                )
                socks_thread.start()
                self._server_threads.append(socks_thread)

            self._running = True
            return True, "代理服务启动成功"
        except Exception as e:
            return False, f"启动失败: {str(e)}"

    def stop_service(self):
        """停止代理服务"""
        if not self._running:
            return False, "服务未运行"

        self._running = False

        # 关闭所有客户端连接
        with self._clients_lock:
            for client in self._clients:
                try:
                    client['client_sock'].close()
                except Exception:
                    pass
            self._clients.clear()

        return True, "代理服务已停止"

    def restart_service(self):
        """重启服务"""
        self.stop_service()
        time.sleep(1)
        return self.start_service()

    def reload_config(self):
        """重新加载配置"""
        # 配置实时生效，无需特殊处理
        return True, "配置已重新加载"

    def get_connected_clients(self):
        """获取已连接客户端列表"""
        with self._clients_lock:
            return list(self._clients)

    def _add_client(self, client_info):
        """添加客户端"""
        with self._clients_lock:
            self._clients.append(client_info)
            self._total_connections += 1

    def _remove_client(self, client_id):
        """移除客户端"""
        with self._clients_lock:
            self._clients = [c for c in self._clients if c['id'] != client_id]

    def _update_client_traffic(self, client_id, bytes_in=0, bytes_out=0):
        """更新客户端流量"""
        with self._clients_lock:
            for client in self._clients:
                if client['id'] == client_id:
                    client['bytes_in'] += bytes_in
                    client['bytes_out'] += bytes_out
                    break
        self._total_download += bytes_in
        self._total_upload += bytes_out

    def _authenticate(self, username, password):
        """用户认证"""
        return self.config_manager.authenticate_user(username, password)

    def _is_ip_allowed(self, ip):
        """检查IP是否被允许"""
        return self.config_manager.is_ip_allowed(ip)

    # ==================== HTTP/HTTPS 代理 ====================

    def _run_http_proxy(self, host, port):
        """运行HTTP代理服务器"""
        try:
            server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_sock.bind((host, port))
            server_sock.listen(100)
            server_sock.settimeout(1)

            print(f"HTTP代理服务器已启动: {host}:{port}")

            client_counter = 0
            while self._running:
                try:
                    client_sock, client_addr = server_sock.accept()

                    # IP限制检查
                    if not self._is_ip_allowed(client_addr[0]):
                        client_sock.close()
                        continue

                    client_counter += 1
                    client_id = f"http-{client_counter}"

                    client_info = {
                        'id': client_id,
                        'username': '未认证',
                        'remote_ip': client_addr[0],
                        'remote_port': client_addr[1],
                        'virtual_ip': '-',
                        'status': '已连接',
                        'protocol': 'HTTP',
                        'connected_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        'bytes_in': 0,
                        'bytes_out': 0,
                        'client_sock': client_sock
                    }
                    self._add_client(client_info)

                    # 处理客户端
                    t = threading.Thread(
                        target=self._handle_http_client,
                        args=(client_sock, client_addr, client_id),
                        daemon=True
                    )
                    t.start()

                except socket.timeout:
                    continue
                except Exception as e:
                    if self._running:
                        print(f"HTTP代理接受连接错误: {e}")

            server_sock.close()
            print("HTTP代理服务器已停止")

        except Exception as e:
            print(f"HTTP代理启动失败: {e}")

    def _handle_http_client(self, client_sock, client_addr, client_id):
        """处理HTTP客户端请求"""
        try:
            client_sock.settimeout(30)

            # 读取请求
            request = b''
            while True:
                try:
                    data = client_sock.recv(4096)
                    if not data:
                        break
                    request += data
                    if b'\r\n\r\n' in request:
                        break
                except socket.timeout:
                    break

            if not request:
                self._remove_client(client_id)
                client_sock.close()
                return

            # 解析请求行
            request_line = request.split(b'\r\n')[0].decode('utf-8', errors='ignore')
            parts = request_line.split()

            if len(parts) < 3:
                self._remove_client(client_id)
                client_sock.close()
                return

            method = parts[0]
            url = parts[1]

            # 检查认证
            config = self.config_manager.get_server_config()
            if config.get('proxy_auth_required', False):
                auth_success = False
                auth_header = None

                # 查找Authorization头
                for line in request.split(b'\r\n'):
                    if line.lower().startswith(b'proxy-authorization:'):
                        auth_header = line.split(b':', 1)[1].strip()
                        break

                if auth_header and auth_header.startswith(b'Basic '):
                    try:
                        auth_data = base64.b64decode(auth_header[6:]).decode('utf-8')
                        username, password = auth_data.split(':', 1)
                        if self._authenticate(username, password):
                            auth_success = True
                            # 更新用户名
                            with self._clients_lock:
                                for c in self._clients:
                                    if c['id'] == client_id:
                                        c['username'] = username
                                        break
                    except Exception:
                        pass

                if not auth_success:
                    # 返回认证要求
                    response = (
                        b'HTTP/1.1 407 Proxy Authentication Required\r\n'
                        b'Proxy-Authenticate: Basic realm="Proxy Server"\r\n'
                        b'Content-Length: 0\r\n'
                        b'\r\n'
                    )
                    client_sock.send(response)
                    self._remove_client(client_id)
                    client_sock.close()
                    return

            # 处理CONNECT请求（HTTPS）
            if method == 'CONNECT':
                self._handle_connect(client_sock, url, client_id)
            else:
                # 处理普通HTTP请求
                self._handle_http_request(client_sock, request, method, url, client_id)

        except Exception as e:
            pass
        finally:
            self._remove_client(client_id)
            try:
                client_sock.close()
            except Exception:
                pass

    def _handle_connect(self, client_sock, url, client_id):
        """处理HTTPS CONNECT请求"""
        try:
            # 解析目标地址
            if ':' in url:
                host, port = url.rsplit(':', 1)
                port = int(port)
            else:
                host = url
                port = 443

            # 连接目标服务器
            remote_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            remote_sock.settimeout(30)
            remote_sock.connect((host, port))

            # 发送连接成功响应
            response = b'HTTP/1.1 200 Connection Established\r\n\r\n'
            client_sock.send(response)

            # 双向转发数据
            self._tunnel_data(client_sock, remote_sock, client_id)

        except Exception as e:
            try:
                client_sock.send(b'HTTP/1.1 502 Bad Gateway\r\n\r\n')
            except Exception:
                pass

    def _handle_http_request(self, client_sock, request, method, url, client_id):
        """处理普通HTTP请求"""
        try:
            # 解析URL获取目标主机
            from urllib.parse import urlparse
            parsed = urlparse(url)
            host = parsed.hostname
            port = parsed.port or 80

            # 构建新的请求（去掉主机名前缀）
            path = parsed.path or '/'
            if parsed.query:
                path += '?' + parsed.query

            # 修改请求行
            lines = request.split(b'\r\n')
            lines[0] = f"{method} {path} HTTP/1.1".encode()

            # 移除Proxy-Connection头
            new_lines = []
            for line in lines:
                if not line.lower().startswith(b'proxy-'):
                    new_lines.append(line)
            new_request = b'\r\n'.join(new_lines)

            # 连接目标服务器
            remote_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            remote_sock.settimeout(30)
            remote_sock.connect((host, port))
            remote_sock.send(new_request)

            # 转发响应
            self._tunnel_data(client_sock, remote_sock, client_id)

        except Exception as e:
            try:
                client_sock.send(b'HTTP/1.1 502 Bad Gateway\r\n\r\n')
            except Exception:
                pass

    def _tunnel_data(self, sock1, sock2, client_id):
        """双向隧道转发数据"""
        try:
            sock1.setblocking(False)
            sock2.setblocking(False)

            while self._running:
                try:
                    r, _, _ = select.select([sock1, sock2], [], [], 1)
                    if not r:
                        continue

                    if sock1 in r:
                        data = sock1.recv(4096)
                        if not data:
                            break
                        sock2.send(data)
                        self._update_client_traffic(client_id, bytes_in=len(data))

                    if sock2 in r:
                        data = sock2.recv(4096)
                        if not data:
                            break
                        sock1.send(data)
                        self._update_client_traffic(client_id, bytes_out=len(data))

                except (BlockingIOError, InterruptedError):
                    continue
                except Exception:
                    break

        except Exception:
            pass
        finally:
            try:
                sock1.close()
            except Exception:
                pass
            try:
                sock2.close()
            except Exception:
                pass

    # ==================== SOCKS5 代理 ====================

    def _run_socks5_proxy(self, host, port):
        """运行SOCKS5代理服务器"""
        try:
            server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_sock.bind((host, port))
            server_sock.listen(100)
            server_sock.settimeout(1)

            print(f"SOCKS5代理服务器已启动: {host}:{port}")

            client_counter = 0
            while self._running:
                try:
                    client_sock, client_addr = server_sock.accept()

                    # IP限制检查
                    if not self._is_ip_allowed(client_addr[0]):
                        client_sock.close()
                        continue

                    client_counter += 1
                    client_id = f"socks-{client_counter}"

                    client_info = {
                        'id': client_id,
                        'username': '未认证',
                        'remote_ip': client_addr[0],
                        'remote_port': client_addr[1],
                        'virtual_ip': '-',
                        'status': '已连接',
                        'protocol': 'SOCKS5',
                        'connected_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        'bytes_in': 0,
                        'bytes_out': 0,
                        'client_sock': client_sock
                    }
                    self._add_client(client_info)

                    t = threading.Thread(
                        target=self._handle_socks5_client,
                        args=(client_sock, client_addr, client_id),
                        daemon=True
                    )
                    t.start()

                except socket.timeout:
                    continue
                except Exception as e:
                    if self._running:
                        print(f"SOCKS5代理接受连接错误: {e}")

            server_sock.close()
            print("SOCKS5代理服务器已停止")

        except Exception as e:
            print(f"SOCKS5代理启动失败: {e}")

    def _handle_socks5_client(self, client_sock, client_addr, client_id):
        """处理SOCKS5客户端"""
        try:
            client_sock.settimeout(30)

            # 握手阶段
            version = client_sock.recv(1)
            if not version or version[0] != 5:
                self._remove_client(client_id)
                client_sock.close()
                return

            nmethods = client_sock.recv(1)[0]
            methods = client_sock.recv(nmethods)

            # 检查是否需要认证
            config = self.config_manager.get_server_config()
            require_auth = config.get('proxy_auth_required', False)

            if require_auth:
                # 选择用户名密码认证 (0x02)
                client_sock.send(b'\x05\x02')

                # 接收认证信息
                auth_version = client_sock.recv(1)
                if not auth_version:
                    self._remove_client(client_id)
                    client_sock.close()
                    return

                ulen = client_sock.recv(1)[0]
                username = client_sock.recv(ulen).decode('utf-8', errors='ignore')
                plen = client_sock.recv(1)[0]
                password = client_sock.recv(plen).decode('utf-8', errors='ignore')

                if self._authenticate(username, password):
                    # 认证成功
                    client_sock.send(b'\x01\x00')
                    # 更新用户名
                    with self._clients_lock:
                        for c in self._clients:
                            if c['id'] == client_id:
                                c['username'] = username
                                break
                else:
                    # 认证失败
                    client_sock.send(b'\x01\x01')
                    self._remove_client(client_id)
                    client_sock.close()
                    return
            else:
                # 无需认证
                client_sock.send(b'\x05\x00')

            # 请求阶段
            version = client_sock.recv(1)
            if not version or version[0] != 5:
                self._remove_client(client_id)
                client_sock.close()
                return

            cmd = client_sock.recv(1)[0]
            client_sock.recv(1)  # reserved
            atyp = client_sock.recv(1)[0]

            # 解析目标地址
            if atyp == 1:  # IPv4
                addr = socket.inet_ntoa(client_sock.recv(4))
            elif atyp == 3:  # 域名
                alen = client_sock.recv(1)[0]
                addr = client_sock.recv(alen).decode('utf-8', errors='ignore')
            elif atyp == 4:  # IPv6
                addr = socket.inet_ntop(socket.AF_INET6, client_sock.recv(16))
            else:
                self._remove_client(client_id)
                client_sock.close()
                return

            port = struct.unpack('!H', client_sock.recv(2))[0]

            # 处理CONNECT命令
            if cmd == 1:  # CONNECT
                try:
                    remote_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    remote_sock.settimeout(30)
                    remote_sock.connect((addr, port))

                    # 获取绑定地址
                    bind_addr = remote_sock.getsockname()
                    bind_ip = socket.inet_aton(bind_addr[0])
                    bind_port = struct.pack('!H', bind_addr[1])

                    # 发送成功响应
                    response = b'\x05\x00\x00\x01' + bind_ip + bind_port
                    client_sock.send(response)

                    # 转发数据
                    self._tunnel_data(client_sock, remote_sock, client_id)

                except Exception as e:
                    # 发送失败响应
                    response = b'\x05\x05\x00\x01\x00\x00\x00\x00\x00\x00'
                    client_sock.send(response)
                    self._remove_client(client_id)
                    client_sock.close()
                    return
            else:
                # 不支持的命令
                response = b'\x05\x07\x00\x01\x00\x00\x00\x00\x00\x00'
                client_sock.send(response)
                self._remove_client(client_id)
                client_sock.close()
                return

        except Exception as e:
            pass
        finally:
            self._remove_client(client_id)
            try:
                client_sock.close()
            except Exception:
                pass

    def disconnect_client(self, client_id):
        """断开指定客户端"""
        with self._clients_lock:
            for client in self._clients:
                if client['id'] == client_id:
                    try:
                        client['client_sock'].close()
                    except Exception:
                        pass
                    return True
        return False

    # ==================== IKEv2配置生成（保留） ====================

    def generate_ipsec_conf(self):
        """生成ipsec.conf配置（保留用于Linux部署）"""
        config = self.config_manager.get_server_config()
        users = self.config_manager.get_users()

        listen_addr = config.get('listen_address', '0.0.0.0')
        virtual_ip_pool = config.get('virtual_ip_pool', '10.10.10.0/24')
        dns_servers = config.get('dns_servers', ['8.8.8.8', '8.8.4.4'])
        ike_enc = config.get('ike_encryption', 'aes256-sha256-modp2048')
        esp_enc = config.get('esp_encryption', 'aes256-sha256-modp2048')
        server_domain = config.get('server_domain', 'vpn.example.com')

        conf = f"""# IKEv2 VPN Server Configuration
# Generated by IKEv2 GUI Manager
# DO NOT EDIT MANUALLY

config setup
    charondebug="ike 1, knl 1, cfg 0"
    uniqueids=no
    interfaces={{ {listen_addr} }}

conn ikev2-vpn
    auto=add
    compress=no
    type=tunnel
    keyexchange=ikev2
    fragmentation=yes
    forceencaps=yes
    dpdaction=clear
    dpddelay=300s
    rekey=no
    left=%any
    leftid={server_domain}
    leftcert=server-cert.pem
    leftsendcert=always
    leftsubnet=0.0.0.0/0
    right=%any
    rightid=%any
    rightauth=eap-mschapv2
    rightsourceip={virtual_ip_pool}
    rightdns={','.join(dns_servers)}
    rightsendcert=never
    eap_identity=%identity
    ike={ike_enc}
    esp={esp_enc}
"""
        internal_subnets = config.get('internal_subnets', [])
        if internal_subnets:
            conf += f"\nconn ikev2-internal\n"
            conf += f"    also=ikev2-vpn\n"
            conf += f"    leftsubnet={','.join(internal_subnets)}\n"
            conf += f"    auto=add\n"

        return conf

    def generate_ipsec_secrets(self):
        """生成ipsec.secrets配置"""
        users = self.config_manager.get_users()
        config = self.config_manager.get_server_config()
        server_domain = config.get('server_domain', 'vpn.example.com')

        secrets = f"""# IKEv2 VPN Secrets
# Generated by IKEv2 GUI Manager
# DO NOT EDIT MANUALLY

: RSA server-key.pem

"""

        for user in users:
            if user.get('enabled', True):
                username = user['username']
                password = user['password']
                secrets += f'{username} : EAP "{password}"\n'

        return secrets

    def generate_strongswan_conf(self):
        """生成strongswan.conf配置"""
        config = self.config_manager.get_server_config()

        conf = f"""# strongSwan configuration
# Generated by IKEv2 GUI Manager

charon {{
    load_modular = yes
    duplicheck.enable = no
    compress = yes

    plugins {{
        include strongswan.d/charon/*.conf
    }}

    dns1 = {config.get('dns_servers', ['8.8.8.8'])[0]}
    dns2 = {config.get('dns_servers', ['8.8.4.4'])[1] if len(config.get('dns_servers', [])) > 1 else '8.8.4.4'}
    nbns1 = {config.get('dns_servers', ['8.8.8.8'])[0]}

    pool {{
        default = {config.get('virtual_ip_pool', '10.10.10.0/24')}
    }}
}}

include strongswan.d/*.conf
"""
        return conf

    def deploy_config(self):
        """部署配置"""
        import os
        try:
            ipsec_conf = self.generate_ipsec_conf()
            ipsec_secrets = self.generate_ipsec_secrets()
            strongswan_conf = self.generate_strongswan_conf()

            config_dir = self.config_manager.config_dir
            with open(os.path.join(config_dir, 'ipsec.conf'), 'w') as f:
                f.write(ipsec_conf)
            with open(os.path.join(config_dir, 'ipsec.secrets'), 'w') as f:
                f.write(ipsec_secrets)
            with open(os.path.join(config_dir, 'strongswan.conf'), 'w') as f:
                f.write(strongswan_conf)

            return True, "配置已生成"
        except Exception as e:
            return False, f"生成配置失败: {str(e)}"

    def generate_certificates(self, server_domain):
        """生成自签名证书"""
        import os
        import subprocess

        try:
            cert_dir = os.path.join(self.config_manager.config_dir, 'certificates')
            os.makedirs(cert_dir, exist_ok=True)

            ca_key = os.path.join(cert_dir, 'ca-key.pem')
            ca_cert = os.path.join(cert_dir, 'ca-cert.pem')
            server_key = os.path.join(cert_dir, 'server-key.pem')
            server_cert = os.path.join(cert_dir, 'server-cert.pem')

            import shutil
            if not shutil.which('openssl'):
                return False, "未检测到openssl，请先安装"

            # 生成CA
            subprocess.run(['openssl', 'genrsa', '-out', ca_key, '4096'], check=True)
            subprocess.run([
                'openssl', 'req', '-x509', '-new', '-nodes',
                '-key', ca_key, '-sha256', '-days', '3650',
                '-out', ca_cert,
                '-subj', f'/CN={server_domain} CA/O=Proxy VPN/C=CN'
            ], check=True)

            # 生成服务器证书
            subprocess.run(['openssl', 'genrsa', '-out', server_key, '4096'], check=True)

            san_ext = os.path.join(cert_dir, 'san.ext')
            with open(san_ext, 'w') as f:
                f.write(f"""subjectAltName = DNS:{server_domain}, IP:0.0.0.0
extendedKeyUsage = serverAuth
keyUsage = digitalSignature, keyEncipherment
""")

            subprocess.run([
                'openssl', 'req', '-new', '-key', server_key,
                '-out', os.path.join(cert_dir, 'server-req.pem'),
                '-subj', f'/CN={server_domain}/O=Proxy VPN/C=CN'
            ], check=True)

            subprocess.run([
                'openssl', 'x509', '-req',
                '-in', os.path.join(cert_dir, 'server-req.pem'),
                '-CA', ca_cert, '-CAkey', ca_key,
                '-CAcreateserial', '-out', server_cert,
                '-days', '3650', '-sha256',
                '-extfile', san_ext
            ], check=True)

            return True, f"证书已生成到 {cert_dir}"
        except Exception as e:
            return False, f"生成证书失败: {str(e)}"
