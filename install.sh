#!/usr/bin/env bash
set -euo pipefail

# ZeroVM Headless / Server / Homelab Installer (Ubuntu Server, Debian, Arch, Fedora, openSUSE, Alpine)

INSTALL_DIR="/opt/zerovm"
WEB_PORT="8090"
WITH_SERVICE="ask"
UNINSTALL=0
ZEROVM_HOME_CUSTOM=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --with-service) WITH_SERVICE="yes"; shift ;;
        --no-service)   WITH_SERVICE="no"; shift ;;
        --port)         WEB_PORT="${2:-8090}"; shift 2 ;;
        --dir)          INSTALL_DIR="${2:-/opt/zerovm}"; shift 2 ;;
        --home)         ZEROVM_HOME_CUSTOM="${2:-}"; shift 2 ;;
        --uninstall)    UNINSTALL=1; shift ;;
        -h|--help)
            cat <<'EOF'
ZeroVM Server / Homelab Installer

Usage:
  sudo ./install.sh [options]

Options:
  --with-service     Install and enable zerovm-web systemd service (LAN Web UI)
  --no-service       Skip systemd service installation
  --port <port>      Port for zerovm-web service (default: 8090)
  --dir <path>       Install directory (default: /opt/zerovm)
  --home <path>      Data directory for VMs (ZEROVM_HOME)
  --uninstall        Remove ZeroVM binaries and systemd service (keeps VM data)
EOF
            exit 0
            ;;
        *)
            echo "[!] Unknown option: $1"
            exit 1
            ;;
    esac
done

if [[ "$(id -u)" -ne 0 ]]; then
    if command -v sudo >/dev/null 2>&1; then
        exec sudo -E bash "$0" "$@"
    fi
    echo "[!] Please run as root or with sudo."
    exit 1
fi

if [[ "$UNINSTALL" -eq 1 ]]; then
    echo "[*] Removing ZeroVM server installation..."
    if command -v systemctl >/dev/null 2>&1; then
        systemctl disable --now zerovm-web.service 2>/dev/null || true
        rm -f /etc/systemd/system/zerovm-web.service
        systemctl daemon-reload 2>/dev/null || true
    fi
    rm -f /usr/local/bin/zerovm /usr/local/bin/zerovm-web
    rm -rf "$INSTALL_DIR" /etc/zerovm
    echo "[+] Uninstalled ZeroVM binaries and service (VM data folder was kept)."
    exit 0
fi

TARGET_USER="${SUDO_USER:-root}"
TARGET_HOME="$(getent passwd "$TARGET_USER" | cut -d: -f6)"
if [[ -z "$TARGET_HOME" ]]; then
    TARGET_HOME="/root"
fi
ZEROVM_HOME_VAL="${ZEROVM_HOME_CUSTOM:-$TARGET_HOME/ZeroVM}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

detect_distro() {
    if [[ -f /etc/os-release ]]; then
        . /etc/os-release
        echo "${ID:-unknown}" | tr '[:upper:]' '[:lower:]'
    else
        echo "unknown"
    fi
}

DISTRO="$(detect_distro)"
echo "[*] Detected Linux distribution: $DISTRO"
echo "[*] Target user: $TARGET_USER | Data dir: $ZEROVM_HOME_VAL"

install_packages() {
    case "$DISTRO" in
        ubuntu|debian|linuxmint|pop)
            export DEBIAN_FRONTEND=noninteractive
            apt-get update
            apt-get install -y python3 curl ca-certificates docker.io qemu-kvm qemu-utils || \
                apt-get install -y python3 curl ca-certificates docker.io qemu-system-x86 qemu-utils
            ;;
        arch|manjaro|endeavouros|cachyos)
            pacman -Sy --noconfirm python curl docker qemu-base
            ;;
        fedora|rhel|centos|rocky|almalinux)
            dnf install -y python3 curl docker qemu-kvm qemu-img || dnf install -y python3 curl moby-engine qemu-kvm
            ;;
        opensuse*|sles)
            zypper install -y python3 curl docker qemu-kvm
            ;;
        alpine)
            local qpkg="qemu-system-x86_64"
            [[ "$(uname -m)" == "aarch64" ]] && qpkg="qemu-system-aarch64"
            apk add --no-cache python3 curl docker "$qpkg" qemu-img
            ;;
        *)
            echo "[!] Unsupported distro '$DISTRO' for auto-install. Ensure python3 and docker are installed."
            ;;
    esac
}

echo "[*] Installing headless server dependencies (Python 3, Docker, QEMU/KVM)..."
install_packages

if ! command -v python3 >/dev/null 2>&1; then
    echo "[!] python3 not found. Aborting."
    exit 1
fi
if ! command -v docker >/dev/null 2>&1; then
    echo "[!] docker not found. Aborting."
    exit 1
fi

echo "[*] Enabling and starting Docker..."
if command -v systemctl >/dev/null 2>&1; then
    systemctl enable --now docker
elif command -v rc-service >/dev/null 2>&1; then
    rc-update add docker default || true
    rc-service docker start || true
fi

if [[ "$TARGET_USER" != "root" ]]; then
    usermod -aG docker "$TARGET_USER" 2>/dev/null || true
    if getent group kvm >/dev/null 2>&1; then
        usermod -aG kvm "$TARGET_USER" 2>/dev/null || true
    fi
fi

echo "[*] Installing ZeroVM files to $INSTALL_DIR..."
mkdir -p "$INSTALL_DIR"
cp "$SCRIPT_DIR/zerovm_core.py" "$SCRIPT_DIR/zerovm.py" "$SCRIPT_DIR/zerovm_gui.py" "$INSTALL_DIR/"
[[ -f "$SCRIPT_DIR/README.md" ]] && cp "$SCRIPT_DIR/README.md" "$INSTALL_DIR/"
[[ -f "$SCRIPT_DIR/LICENSE" ]] && cp "$SCRIPT_DIR/LICENSE" "$INSTALL_DIR/"
chmod 644 "$INSTALL_DIR/"*.py

mkdir -p "$ZEROVM_HOME_VAL"
touch "$ZEROVM_HOME_VAL/.env_ready"
if [[ "$TARGET_USER" != "root" ]]; then
    chown -R "$TARGET_USER:$TARGET_USER" "$ZEROVM_HOME_VAL"
fi

cat > /usr/local/bin/zerovm <<EOF
#!/usr/bin/env bash
export ZEROVM_HOME="\${ZEROVM_HOME:-$ZEROVM_HOME_VAL}"
if [[ -z "\${DISPLAY:-}" && -z "\${WAYLAND_DISPLAY:-}" ]]; then
    export ZEROVM_HEADLESS="\${ZEROVM_HEADLESS:-1}"
fi
exec python3 "$INSTALL_DIR/zerovm.py" "\$@"
EOF
chmod 755 /usr/local/bin/zerovm

cat > /usr/local/bin/zerovm-web <<EOF
#!/usr/bin/env bash
export ZEROVM_HOME="\${ZEROVM_HOME:-$ZEROVM_HOME_VAL}"
if [[ -z "\${DISPLAY:-}" && -z "\${WAYLAND_DISPLAY:-}" ]]; then
    export ZEROVM_HEADLESS="\${ZEROVM_HEADLESS:-1}"
fi
exec python3 "$INSTALL_DIR/zerovm_gui.py" "\$@"
EOF
chmod 755 /usr/local/bin/zerovm-web

if [[ "$WITH_SERVICE" == "ask" ]] && command -v systemctl >/dev/null 2>&1; then
    if [[ -t 0 ]]; then
        read -r -p "[?] Install and start zerovm-web systemd service on port $WEB_PORT (0.0.0.0)? [Y/n]: " ans
        if [[ -z "$ans" || "$ans" =~ ^[YyEe]$ ]]; then
            WITH_SERVICE="yes"
        else
            WITH_SERVICE="no"
        fi
    else
        WITH_SERVICE="no"
    fi
fi

if [[ "$WITH_SERVICE" == "yes" ]] && command -v systemctl >/dev/null 2>&1; then
    mkdir -p /etc/zerovm
    TOKEN_VAL="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
    cat > /etc/zerovm/zerovm-web.env <<EOF
ZEROVM_HEADLESS=1
ZEROVM_HOME=$ZEROVM_HOME_VAL
ZEROVM_WEB_HOST=0.0.0.0
ZEROVM_WEB_PORT=$WEB_PORT
ZEROVM_WEB_TOKEN=$TOKEN_VAL
EOF
    chmod 600 /etc/zerovm/zerovm-web.env
    [[ "$TARGET_USER" != "root" ]] && chown "$TARGET_USER:$TARGET_USER" /etc/zerovm/zerovm-web.env

    cat > /etc/systemd/system/zerovm-web.service <<EOF
[Unit]
Description=ZeroVM Web Dashboard (Headless / Homelab)
After=network-online.target docker.service
Wants=network-online.target

[Service]
Type=simple
User=$TARGET_USER
EnvironmentFile=/etc/zerovm/zerovm-web.env
ExecStart=/usr/bin/python3 $INSTALL_DIR/zerovm_gui.py --host 0.0.0.0 --port $WEB_PORT --no-browser --headless
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

    if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -qi "active"; then
        ufw allow "$WEB_PORT/tcp" >/dev/null 2>&1 || true
    fi

    systemctl daemon-reload
    systemctl enable --now zerovm-web.service

    LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
    [[ -z "$LAN_IP" ]] && LAN_IP="<server-ip>"
    echo ""
    echo "[+] zerovm-web.service is active!"
    echo "    Web UI : http://$LAN_IP:$WEB_PORT/?token=$TOKEN_VAL"
    echo "    Config : /etc/zerovm/zerovm-web.env"
fi

echo ""
echo "[+] ZeroVM installed successfully!"
echo "    TTY Menu : zerovm"
echo "    CLI List : zerovm --list"
echo "    Web UI   : zerovm-web --host 0.0.0.0 --port $WEB_PORT --no-browser"
if [[ "$TARGET_USER" != "root" ]]; then
    echo "    Note     : Log out and back in (or run 'newgrp docker') for docker/kvm group permissions."
fi
