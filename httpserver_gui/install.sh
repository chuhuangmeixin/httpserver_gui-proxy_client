#!/usr/bin/env bash
# IKEv2 VPN 服务器一键安装脚本
# 适用于 Ubuntu/Debian 系统

set -e

echo "========================================="
echo "  IKEv2 VPN 服务器安装脚本"
echo "========================================="
echo ""

# 检查是否为root用户
if [ "$EUID" -ne 0 ]; then 
    echo "请使用 root 用户运行此脚本"
    echo "使用: sudo bash install.sh"
    exit 1
fi

# 检测系统
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$ID
    OS_VER=$VERSION_ID
else
    echo "无法检测操作系统"
    exit 1
fi

echo "检测到系统: $OS $OS_VER"
echo ""

# 安装依赖
echo "[1/5] 安装系统依赖..."

if [ "$OS" = "ubuntu" ] || [ "$OS" = "debian" ]; then
    apt-get update -qq
    apt-get install -y -qq \
        strongswan \
        strongswan-pki \
        libcharon-extra-plugins \
        libcharon-extauth-plugins \
        libstrongswan-extra-plugins \
        openssl \
        iptables \
        python3 \
        python3-tk \
        python3-pip
else
    echo "不支持的操作系统: $OS"
    echo "请手动安装 strongSwan, openssl, python3-tk"
    exit 1
fi

echo "✓ 依赖安装完成"
echo ""

# 启用IP转发
echo "[2/5] 配置系统网络..."

cat >> /etc/sysctl.conf << EOF
# VPN IP 转发
net.ipv4.ip_forward = 1
net.ipv6.conf.all.forwarding = 1
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
EOF

sysctl -p -q

echo "✓ 网络配置完成"
echo ""

# 配置防火墙
echo "[3/5] 配置防火墙规则..."

# 检测公网接口
PUBLIC_IF=$(ip route | grep default | awk '{print $5}' | head -1)
echo "检测到公网接口: $PUBLIC_IF"

# 保存当前iptables规则
iptables-save > /tmp/iptables.backup

# 允许VPN端口
iptables -I INPUT -p udp --dport 500 -j ACCEPT
iptables -I INPUT -p udp --dport 4500 -j ACCEPT
iptables -I INPUT -p esp -j ACCEPT

# NAT转发
iptables -t nat -I POSTROUTING -s 10.10.10.0/24 -o $PUBLIC_IF -j MASQUERADE
iptables -I FORWARD -s 10.10.10.0/24 -j ACCEPT
iptables -I FORWARD -m state --state RELATED,ESTABLISHED -j ACCEPT

# 保存iptables规则
if command -v iptables-save &> /dev/null; then
    mkdir -p /etc/iptables
    iptables-save > /etc/iptables/rules.v4
fi

echo "✓ 防火墙配置完成"
echo ""

# 创建配置目录
echo "[4/5] 创建配置目录..."

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
mkdir -p "$SCRIPT_DIR/config/certificates"

echo "✓ 配置目录创建完成"
echo ""

# 启动strongSwan
echo "[5/5] 启动服务..."

if command -v systemctl &> /dev/null; then
    systemctl enable strongswan
    systemctl start strongswan
else
    ipsec start
fi

echo "✓ 服务启动完成"
echo ""

echo "========================================="
echo "  安装完成！"
echo "========================================="
echo ""
echo "下一步操作："
echo "1. 运行 GUI 管理工具：python3 $SCRIPT_DIR/main.py"
echo "2. 在 '服务器配置' 中设置你的服务器域名"
echo "3. 点击 '生成自签名证书' 生成测试证书"
echo "4. 在 '用户管理' 中添加VPN用户"
echo "5. 点击顶部 '启动服务' 启动VPN服务"
echo ""
echo "配置文件目录: $SCRIPT_DIR/config"
echo ""
echo "防火墙规则已配置，如需调整请编辑："
echo "  /etc/iptables/rules.v4"
echo ""
