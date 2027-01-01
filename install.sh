#!/usr/bin/env bash
set -euo pipefail

# ZeroVM Headless / Server / Homelab Installer (Ubuntu Server, Debian, Arch, Fedora, openSUSE, Alpine)

INSTALL_DIR="/opt/zerovm"
WEB_PORT="8090"
WITH_SERVICE="ask"
UNINSTALL=0
PURGE=0
AUTO_YES=0
ZEROVM_HOME_CUSTOM=""
ENGINE=""
REPO_RAW="https://raw.githubusercontent.com/burakceyy/zero-vm/main"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --with-service) WITH_SERVICE="yes"; shift ;;
        --no-service)   WITH_SERVICE="no"; shift ;;
        --auto|-y|--yes) AUTO_YES=1; [[ "$WITH_SERVICE" == "ask" ]] && WITH_SERVICE="yes"; shift ;;
        --port)         WEB_PORT="${2:-8090}"; shift 2 ;;
        --dir)          INSTALL_DIR="${2:-/opt/zerovm}"; shift 2 ;;
        --engine)       ENGINE="${2:-}"; shift 2 ;;
        --home)         ZEROVM_HOME_CUSTOM="${2:-}"; shift 2 ;;
        --uninstall)    UNINSTALL=1; shift ;;
        --purge)        PURGE=1; shift ;;
        -h|--help)
            cat <<'EOF'
ZeroVM Server / Homelab Installer

Usage:
  sudo ./install.sh [options]
  curl -fsSL https://raw.githubusercontent.com/burakceyy/zero-vm/main/install.sh | sudo bash

Options:
  --auto, -y, --yes  Fully automatic non-interactive install (enables web service)
  --with-service     Install and enable zerovm-web systemd service (LAN Web UI)
  --no-service       Skip systemd service installation
  --port <port>      Port for zerovm-web service (default: 8090)
  --dir <path>       Install directory (default: /opt/zerovm)
  --engine <name>    docker (default, all systems), qemu (no Docker; BSD, Android, .iso) or both
  --home <path>      Data directory for VMs (ZEROVM_HOME)
  --uninstall        Remove ZeroVM binaries, aliases and systemd service
  --purge            With --uninstall, also remove all VMs, containers, images and data
EOF
            exit 0
            ;;
        *)
            echo "[!] Unknown option: $1"
            exit 1
            ;;
    esac
done

if [[ "$(uname -s)" == "Darwin" ]]; then
    echo "[!] install.sh supports Linux and Termux only. On macOS run: python3 zerovm.py"
    exit 1
fi

IS_TERMUX=0
if [[ -n "${TERMUX_VERSION:-}" || -d "/data/data/com.termux/files/usr" ]]; then
    IS_TERMUX=1
    BIN_DIR="${PREFIX:-/data/data/com.termux/files/usr}/bin"
    [[ "$INSTALL_DIR" == "/opt/zerovm" ]] && INSTALL_DIR="${PREFIX:-/data/data/com.termux/files/usr}/opt/zerovm"
else
    BIN_DIR="/usr/local/bin"
fi

if [[ "$IS_TERMUX" -eq 0 && "$(id -u)" -ne 0 ]]; then
    if command -v sudo >/dev/null 2>&1 && [[ -f "${0:-}" ]]; then
        exec sudo -E bash "$0" "$@"
    fi
    echo "[!] Please run as root or with sudo."
    exit 1
fi

if [[ "$IS_TERMUX" -eq 1 ]]; then
    TARGET_USER="$(id -un)"
    TARGET_HOME="$HOME"
else
    TARGET_USER="${SUDO_USER:-root}"
    TARGET_HOME="$(getent passwd "$TARGET_USER" | cut -d: -f6)"
    if [[ -z "$TARGET_HOME" ]]; then
        TARGET_HOME="/root"
    fi
fi
ZEROVM_HOME_VAL="${ZEROVM_HOME_CUSTOM:-$TARGET_HOME/ZeroVM}"

# True if the folder holds anything ZeroVM did not create.
home_is_shared() {
    local entry
    [[ -d "$1" ]] || return 1
    while IFS= read -r entry; do
        case "$entry" in
            vms|shared|snapshots|backups|icons|tools|novnc|activity|web-cert.pem|web-key.pem|registry.json*|.env_ready|.welcome_done|settings.json|.macos_certs.pem|.DS_Store|*.tmp) ;;
            *) return 0 ;;
        esac
    done < <(ls -A "$1")
    return 1
}

# Never take over (chown, purge) a folder that already holds the user's own files.
if [[ "$UNINSTALL" -eq 0 && -n "$ZEROVM_HOME_CUSTOM" && ! -f "$ZEROVM_HOME_VAL/.env_ready" && ! -f "$ZEROVM_HOME_VAL/registry.json" ]] \
    && home_is_shared "$ZEROVM_HOME_VAL"; then
    ZEROVM_HOME_VAL="${ZEROVM_HOME_VAL%/}/ZeroVM"
fi

if [[ "$UNINSTALL" -eq 1 ]]; then
    echo "[*] Removing ZeroVM server installation..."
    if [[ "$IS_TERMUX" -eq 0 && "$INSTALL_DIR" == "/opt/zerovm" && -f "$BIN_DIR/zerovm" ]]; then
        DETECTED_DIR="$(sed -n 's|^exec python3 "\(.*\)/zerovm\.py".*|\1|p' "$BIN_DIR/zerovm" | head -n1)"
        [[ -n "$DETECTED_DIR" ]] && INSTALL_DIR="$DETECTED_DIR"
    fi
    if [[ -z "$ZEROVM_HOME_CUSTOM" && -f /etc/zerovm/zerovm-web.env ]]; then
        ENV_HOME="$(sed -n 's|^ZEROVM_HOME=||p' /etc/zerovm/zerovm-web.env | head -n1)"
        [[ -n "$ENV_HOME" ]] && ZEROVM_HOME_VAL="$ENV_HOME"
    fi
    OLD_PORT=""
    if [[ -f /etc/zerovm/zerovm-web.env ]]; then
        OLD_PORT="$(sed -n 's|^ZEROVM_WEB_PORT=||p' /etc/zerovm/zerovm-web.env | head -n1)"
    fi
    if command -v systemctl >/dev/null 2>&1; then
        systemctl disable --now zerovm-web.service 2>/dev/null || true
        rm -f /etc/systemd/system/zerovm-web.service
        systemctl daemon-reload 2>/dev/null || true
    fi
    if [[ -n "$OLD_PORT" ]]; then
        if command -v ufw >/dev/null 2>&1 && grep -qi '^Status: active' <<<"$(LC_ALL=C ufw status 2>/dev/null)"; then
            ufw delete allow "$OLD_PORT/tcp" >/dev/null 2>&1 || true
        elif command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
            firewall-cmd --permanent --remove-port="$OLD_PORT/tcp" >/dev/null 2>&1 || true
            firewall-cmd --reload >/dev/null 2>&1 || true
        fi
    fi
    rm -f "$BIN_DIR/zerovm" "$BIN_DIR/zerovm-web"
    [[ "$IS_TERMUX" -eq 0 ]] && rm -f /etc/profile.d/zerovm.sh && rm -rf /etc/zerovm
    for f in zerovm.py zerovm_core.py zerovm_gui.py install.sh README.md LICENSE __pycache__; do
        rm -rf "${INSTALL_DIR:?}/$f"
    done
    rmdir "$INSTALL_DIR" 2>/dev/null || true
    for rc_file in "$TARGET_HOME/.bashrc" "$TARGET_HOME/.zshrc" "$TARGET_HOME/.profile"; do
        if [[ -f "$rc_file" ]] && grep -qE "alias (zerovm|zerovm-web|zvm)=" "$rc_file" 2>/dev/null; then
            sed -i.bak -E '/^alias (zerovm|zerovm-web|zvm)=/d' "$rc_file" && rm -f "${rc_file}.bak"
        fi
    done

    if [[ "$PURGE" -eq 0 && "$AUTO_YES" -eq 0 && -t 0 ]]; then
        read -r -p "[?] Also remove all VMs, Docker containers/images, and data folder ($ZEROVM_HOME_VAL)? [y/N]: " ans
        if [[ "$ans" =~ ^[YyEe]$ ]]; then
            PURGE=1
        fi
    fi
    if [[ "$PURGE" -eq 1 ]]; then
        echo "[*] Removing all ZeroVM containers, images, and data ($ZEROVM_HOME_VAL)..."
        if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
            docker ps -a --filter "name=zerovm-" --format "{{.Names}}" | xargs -r docker rm -f >/dev/null 2>&1 || true
            docker rmi -f dockurr/macos:latest dockurr/windows:latest dockurr/windows-arm:latest qemux/qemu:latest qemux/qemu-arm:latest sickcodes/docker-osx:latest >/dev/null 2>&1 || true
        fi
        rm -f "$TARGET_HOME/.zerovm_home"
        if home_is_shared "$ZEROVM_HOME_VAL"; then
            rm -f "$ZEROVM_HOME_VAL/registry.json" "$ZEROVM_HOME_VAL/settings.json" "$ZEROVM_HOME_VAL/.env_ready"
            echo "[!] $ZEROVM_HOME_VAL also holds files that are not ZeroVM's, so it was kept."
            echo "    Remove the ZeroVM folders inside it (vms, shared, snapshots, backups) by hand."
        else
            rm -rf "$ZEROVM_HOME_VAL"
            echo "[+] Completely removed ZeroVM, service, containers, images, and VM data."
        fi
    else
        echo "[+] Uninstalled ZeroVM binaries and service (VM data folder kept: $ZEROVM_HOME_VAL)."
    fi
    exit 0
fi

SCRIPT_DIR=""
if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]:-}" ]]; then
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

detect_distro() {
    if [[ "$IS_TERMUX" -eq 1 ]]; then
        echo "termux"
    elif [[ -f /etc/os-release ]]; then
        . /etc/os-release
        echo "${ID:-unknown}" | tr '[:upper:]' '[:lower:]'
    else
        echo "unknown"
    fi
}

DISTRO="$(detect_distro)"
echo "[*] Detected Linux distribution: $DISTRO"
echo "[*] Target user: $TARGET_USER | Data dir: $ZEROVM_HOME_VAL"

install_qemu_packages() {
    local arm=0
    [[ "$(uname -m)" == "aarch64" ]] && arm=1
    case "$DISTRO" in
        ubuntu|debian|linuxmint|pop|raspbian)
            if [[ "$arm" -eq 1 ]]; then
                apt-get install -y qemu-system-arm qemu-efi-aarch64 qemu-utils
            else
                apt-get install -y qemu-system-x86 qemu-utils
                apt-get install -y qemu-system-ppc qemu-system-misc || true
            fi
            apt-get install -y novnc websockify || echo "[!] noVNC/websockify not installed (VNC only)."
            ;;
        arch|manjaro|endeavouros|cachyos)
            pacman -S --noconfirm --needed qemu-base
            pacman -S --noconfirm --needed python-websockify || true
            ;;
        fedora|rhel|centos|rocky|almalinux)
            dnf install -y qemu-kvm qemu-img
            dnf install -y novnc python3-websockify || echo "[!] noVNC/websockify not installed (VNC only)."
            ;;
        opensuse*|sles)
            zypper install -y qemu-kvm qemu-tools
            zypper install -y novnc python3-websockify || echo "[!] noVNC/websockify not installed (VNC only)."
            ;;
        alpine)
            if [[ "$arm" -eq 1 ]]; then
                apk add --no-cache qemu-system-aarch64 qemu-img
            else
                apk add --no-cache qemu-system-x86_64 qemu-img
            fi
            apk add --no-cache novnc websockify || echo "[!] noVNC/websockify not installed (VNC only)."
            ;;
        *)
            echo "[!] Unsupported distro '$DISTRO' for auto-install. Ensure qemu-system and qemu-img are installed."
            ;;
    esac
}

# docker.io conflicts with Docker's own packages (docker-ce), so only install it when Docker is missing.
install_packages() {
    local docker_pkg=""
    case "$DISTRO" in
        ubuntu|debian|linuxmint|pop|raspbian)
            export DEBIAN_FRONTEND=noninteractive
            apt-get update
            apt-get install -y python3 curl ca-certificates
            [[ "$ENGINE" != "qemu" ]] && ! command -v docker >/dev/null 2>&1 && docker_pkg="docker.io"
            ;;
        arch|manjaro|endeavouros|cachyos)
            pacman -Sy --noconfirm --needed python curl
            [[ "$ENGINE" != "qemu" ]] && ! command -v docker >/dev/null 2>&1 && docker_pkg="docker"
            ;;
        fedora|rhel|centos|rocky|almalinux)
            dnf install -y python3 curl
            [[ "$ENGINE" != "qemu" ]] && ! command -v docker >/dev/null 2>&1 && docker_pkg="moby-engine"
            ;;
        opensuse*|sles)
            zypper install -y python3 curl
            [[ "$ENGINE" != "qemu" ]] && ! command -v docker >/dev/null 2>&1 && docker_pkg="docker"
            ;;
        alpine)
            apk add --no-cache python3 curl
            [[ "$ENGINE" != "qemu" ]] && ! command -v docker >/dev/null 2>&1 && docker_pkg="docker"
            ;;
        termux)
            pkg update -y
            pkg install -y python curl qemu-system-x86-64-headless qemu-system-aarch64-headless qemu-system-arm-headless qemu-utils
            return
            ;;
        *)
            echo "[!] Unsupported distro '$DISTRO' for auto-install. Ensure python3 is installed."
            ;;
    esac
    if [[ -n "$docker_pkg" ]]; then
        case "$DISTRO" in
            ubuntu|debian|linuxmint|pop|raspbian) apt-get install -y "$docker_pkg" ;;
            arch|manjaro|endeavouros|cachyos) pacman -S --noconfirm --needed "$docker_pkg" ;;
            fedora|rhel|centos|rocky|almalinux) dnf install -y "$docker_pkg" ;;
            opensuse*|sles) zypper install -y "$docker_pkg" ;;
            alpine) apk add --no-cache "$docker_pkg" ;;
        esac
    fi
    if [[ "$ENGINE" != "docker" ]]; then
        install_qemu_packages
    fi
}

if [[ "$IS_TERMUX" -eq 1 ]]; then
    ENGINE="qemu"
elif [[ -z "$ENGINE" ]]; then
    ENGINE="docker"
    # Also asks under "curl ... | sudo bash", where stdin is the script itself.
    if [[ "$AUTO_YES" -eq 0 ]] && { : </dev/tty; } 2>/dev/null; then
        echo ""
        echo "Sanallaştırma motoru / Virtualization engine:"
        echo "  [1] Docker  (tüm sistemler / all systems, incl. Windows & macOS)"
        echo "  [2] QEMU    (Docker gerekmez / no Docker: BSD, Android, .iso)"
        echo "  [3] İkisi / Both"
        read -r -p "[?] Seçim / Choice [1-3, default 1]: " ans </dev/tty || ans=""
        case "$ans" in 2) ENGINE="qemu" ;; 3) ENGINE="both" ;; esac
    fi
fi
if [[ "$ENGINE" != "docker" && "$ENGINE" != "qemu" && "$ENGINE" != "both" ]]; then
    echo "[!] --engine must be 'docker', 'qemu' or 'both'."
    exit 1
fi

echo "[*] Installing headless server dependencies (engine: $ENGINE)..."
install_packages

if ! command -v python3 >/dev/null 2>&1; then
    echo "[!] python3 not found. Aborting."
    exit 1
fi
if [[ "$IS_TERMUX" -eq 0 && "$ENGINE" != "qemu" ]]; then
    if ! command -v docker >/dev/null 2>&1; then
        echo "[!] docker not found. Aborting."
        exit 1
    fi

    echo "[*] Enabling and starting Docker..."
    # systemctl exists but fails on WSL / containers without a running systemd.
    if [[ -d /run/systemd/system ]]; then
        systemctl enable --now docker || echo "[!] Could not start Docker; start it manually."
    elif command -v rc-service >/dev/null 2>&1; then
        rc-update add docker default || true
        rc-service docker start || true
    elif command -v service >/dev/null 2>&1; then
        service docker start || echo "[!] Could not start Docker; start it manually."
    else
        echo "[!] No service manager found; start dockerd manually."
    fi

    if [[ "$TARGET_USER" != "root" ]]; then
        usermod -aG docker "$TARGET_USER" 2>/dev/null || true
    fi
fi
if [[ "$ENGINE" != "docker" ]] && { ! command -v qemu-img >/dev/null 2>&1 ||
    { ! command -v qemu-system-x86_64 >/dev/null 2>&1 && ! command -v qemu-system-aarch64 >/dev/null 2>&1; }; }; then
    echo "[!] QEMU emulator or qemu-img not found. Aborting."
    exit 1
fi
if [[ "$IS_TERMUX" -eq 0 && "$TARGET_USER" != "root" ]] && getent group kvm >/dev/null 2>&1; then
    usermod -aG kvm "$TARGET_USER" 2>/dev/null || true
fi

echo "[*] Installing ZeroVM files to $INSTALL_DIR..."
mkdir -p "$INSTALL_DIR"
if [[ -n "$SCRIPT_DIR" && -f "$SCRIPT_DIR/zerovm_core.py" && -f "$SCRIPT_DIR/zerovm.py" && -f "$SCRIPT_DIR/zerovm_gui.py" ]]; then
    cp "$SCRIPT_DIR/zerovm_core.py" "$SCRIPT_DIR/zerovm.py" "$SCRIPT_DIR/zerovm_gui.py" "$INSTALL_DIR/"
    [[ -f "$SCRIPT_DIR/install.sh" ]] && cp "$SCRIPT_DIR/install.sh" "$INSTALL_DIR/" && chmod 755 "$INSTALL_DIR/install.sh"
    [[ -f "$SCRIPT_DIR/README.md" ]] && cp "$SCRIPT_DIR/README.md" "$INSTALL_DIR/"
    [[ -f "$SCRIPT_DIR/LICENSE" ]] && cp "$SCRIPT_DIR/LICENSE" "$INSTALL_DIR/"
else
    echo "[*] Downloading ZeroVM source files from GitHub..."
    for f in zerovm_core.py zerovm.py zerovm_gui.py install.sh; do
        curl -fsSL "$REPO_RAW/$f" -o "$INSTALL_DIR/$f"
    done
    curl -fsSL "$REPO_RAW/README.md" -o "$INSTALL_DIR/README.md" 2>/dev/null || true
    curl -fsSL "$REPO_RAW/LICENSE" -o "$INSTALL_DIR/LICENSE" 2>/dev/null || true
    chmod 755 "$INSTALL_DIR/install.sh"
fi
chmod 644 "$INSTALL_DIR/"*.py

mkdir -p "$ZEROVM_HOME_VAL"
touch "$ZEROVM_HOME_VAL/.env_ready"
python3 - "$ZEROVM_HOME_VAL/settings.json" "$ENGINE" <<'PY'
import json, sys
try:
    with open(sys.argv[1], encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        data = {}
except (OSError, ValueError):
    data = {}
data["engine"] = sys.argv[2]
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(data, f, indent=4)
PY
if [[ "$IS_TERMUX" -eq 0 && "$TARGET_USER" != "root" ]]; then
    chown -R "$TARGET_USER:" "$ZEROVM_HOME_VAL"
fi

cat > "$BIN_DIR/zerovm" <<EOF
#!/usr/bin/env bash
export ZEROVM_HOME="\${ZEROVM_HOME:-$ZEROVM_HOME_VAL}"
if [[ -z "\${DISPLAY:-}" && -z "\${WAYLAND_DISPLAY:-}" ]]; then
    export ZEROVM_HEADLESS="\${ZEROVM_HEADLESS:-1}"
fi
exec python3 "$INSTALL_DIR/zerovm.py" "\$@"
EOF
chmod 755 "$BIN_DIR/zerovm"

cat > "$BIN_DIR/zerovm-web" <<EOF
#!/usr/bin/env bash
export ZEROVM_HOME="\${ZEROVM_HOME:-$ZEROVM_HOME_VAL}"
if [[ -z "\${DISPLAY:-}" && -z "\${WAYLAND_DISPLAY:-}" ]]; then
    export ZEROVM_HEADLESS="\${ZEROVM_HEADLESS:-1}"
fi
exec python3 "$INSTALL_DIR/zerovm_gui.py" "\$@"
EOF
chmod 755 "$BIN_DIR/zerovm-web"

if [[ "$WITH_SERVICE" != "no" && ! -d /run/systemd/system ]]; then
    echo "[i] systemd is not running; skipping the web service. Start it with: zerovm-web"
    WITH_SERVICE="no"
fi

if [[ "$WITH_SERVICE" == "ask" ]] && command -v systemctl >/dev/null 2>&1; then
    if [[ "$AUTO_YES" -eq 0 && -t 0 ]]; then
        read -r -p "[?] Install and start zerovm-web systemd service on port $WEB_PORT (0.0.0.0)? [Y/n]: " ans
        if [[ -z "$ans" || "$ans" =~ ^[YyEe]$ ]]; then
            WITH_SERVICE="yes"
        else
            WITH_SERVICE="no"
        fi
    else
        WITH_SERVICE="yes"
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
    [[ "$TARGET_USER" != "root" ]] && chown "$TARGET_USER:" /etc/zerovm/zerovm-web.env

    PYTHON_BIN="$(command -v python3)"
    cat > /etc/systemd/system/zerovm-web.service <<EOF
[Unit]
Description=ZeroVM Web Dashboard (Headless / Homelab)
After=network-online.target docker.service
Wants=network-online.target

[Service]
Type=simple
User=$TARGET_USER
EnvironmentFile=/etc/zerovm/zerovm-web.env
ExecStart=$PYTHON_BIN $INSTALL_DIR/zerovm_gui.py --host 0.0.0.0 --port $WEB_PORT --no-browser --headless
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

    if command -v ufw >/dev/null 2>&1 && grep -qi '^Status: active' <<<"$(LC_ALL=C ufw status 2>/dev/null)"; then
        ufw allow "$WEB_PORT/tcp" >/dev/null 2>&1 || true
    elif command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
        firewall-cmd --permanent --add-port="$WEB_PORT/tcp" >/dev/null 2>&1 || true
        firewall-cmd --reload >/dev/null 2>&1 || true
    fi

    systemctl daemon-reload
    systemctl enable --now zerovm-web.service

    LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
    [[ -z "$LAN_IP" ]] && LAN_IP="<server-ip>"
    echo ""
    echo "[+] zerovm-web.service is active!"
    echo "    Web UI : https://$LAN_IP:$WEB_PORT/?token=$TOKEN_VAL"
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
