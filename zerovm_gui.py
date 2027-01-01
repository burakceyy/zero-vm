"""ZeroVM web arayüzü (zerovm_core modülüne bağımlıdır)."""
import argparse
import contextlib
import functools
import hashlib
import http.server
import json
import os
import re
import secrets
import shutil
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import zerovm_core as core
from zerovm_core import *


LINUX_PACKAGES = {
    "ubuntu": "apt-get update && apt-get install -y docker.io && (apt-get install -y freerdp3-x11 || apt-get install -y freerdp2-x11 || true)",
    "debian": "apt-get update && apt-get install -y docker.io && (apt-get install -y freerdp3-x11 || apt-get install -y freerdp2-x11 || true)",
    "arch": "pacman -Syu --noconfirm docker freerdp",
    "fedora": "dnf install -y moby-engine freerdp",
    "opensuse": "zypper install -y docker freerdp",
    "alpine": "apk add --no-cache docker freerdp",
}


_NEED_REBOOT = False


def stream(cmd):
    print("$ " + " ".join(cmd[:3]) + " ...")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    proc = subprocess.Popen(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace", creationflags=flags
    )
    bar = progress_state()
    lbl = " ".join(cmd[:2])
    last_pct = -1
    for line in proc.stdout:
        pct = core._update_stream_progress(line, lbl)
        if pct is not None:
            if pct != last_pct and (pct % 10 == 0 or pct == 100):
                last_pct = pct
                print(f"[*] [{core._fmt_bar(pct)}] {pct:3d}%")
        elif line.strip() not in ("", "-", "\\", "|", "/"):
            print(line, end="")
    bar["active"] = False
    return proc.wait()


core.STREAM_FN = stream


def setup_linux():
    distro = get_os_info()[1]
    if distro == "termux":
        if not ensure_termux_qemu():
            _WELCOME_CACHE.clear()
            return
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        print(tr('[+] Termux kurulumu tamamlandı.'))
        return
    headless = is_headless()

    def mark_ready():
        already_ready = os.path.exists(core.ENV_READY_FLAG)
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        _WELCOME_CACHE.clear()
        print(tr('[+] Bağımlılıklar hazır.') if already_ready else tr('[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.'))

    need_qemu = uses_qemu() and not host_qemu_ready()
    need_docker = uses_docker() and not (shutil.which("docker") and docker_running(docker_cmd()))
    # Her şey zaten çalışıyorsa root gerektirmeden kurulumu tamamla.
    if not need_qemu and not need_docker:
        mark_ready()
        return
    steps = []
    if need_qemu:
        script = linux_qemu_script(distro)
        if not script:
            print(tr('[!] QEMU kurulamadı.'))
            return
        steps.append(script)
    if uses_docker() and not shutil.which("docker"):
        if distro not in LINUX_PACKAGES:
            print(tr("[!] {}: otomatik kurulum yok. Docker'ı dağıtımınızın belgelerine göre kurun.").format(distro))
            return
        package = LINUX_PACKAGES[distro]
        if headless and distro in ("ubuntu", "debian"):
            package = "apt-get update && apt-get install -y docker.io"
        elif headless:
            package = package.replace(" freerdp", "")
        steps.append(package)
    install = "export DEBIAN_FRONTEND=noninteractive\n" + "\n".join(steps)
    if not is_admin():
        if not uses_docker() and host_qemu_ready() and not (shutil.which("sudo") and subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0):
            mark_ready()  # yalnızca web ekranı paketleri eksik; VNC ile kullanılabilir
            return
        if is_headless() or not shutil.which("pkexec"):
            if shutil.which("sudo") and subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0:
                cmd_prefix = ["sudo", "-n"]
            else:
                print(tr("[!] Root/sudo yetkisi gerekli. Headless sunucuda 'sudo ./install.sh' veya 'sudo zerovm --setup' çalıştırın."))
                return
        else:
            cmd_prefix = ["pkexec"]
    else:
        cmd_prefix = []
    docker_script = "" if not uses_docker() else """if [ -d /run/systemd/system ]; then systemctl enable --now docker
elif command -v rc-service >/dev/null; then rc-update add docker default; rc-service docker start
else service docker start; fi
usermod -aG docker "$1"
"""
    script = f"""set -e
{install}
{docker_script}if getent group kvm >/dev/null; then usermod -aG kvm "$1"; fi
"""
    cmd = cmd_prefix + ["sh", "-c", script, "sh", getpass.getuser()]
    if stream(cmd) == 0 and (not need_qemu or host_qemu_ready()) and (not need_docker or shutil.which("docker")):
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        _WELCOME_CACHE.clear()
        print(tr("\n[+] Kurulum tamam. Grup izinleri için OTURUMU KAPATIP AÇIN, sonra ZeroVM'i yeniden başlatın."))
    else:
        _WELCOME_CACHE.clear()
        print(tr('\n[!] Kurulum tamamlanamadı.'))


def qemu_only_setup():
    """True: iş bitti (yalnızca QEMU seçili)."""
    ok = install_desktop_qemu() if uses_qemu() else True
    if not ok:
        _WELCOME_CACHE.clear()
        return True
    if uses_docker():
        return False
    if ok:
        already_ready = os.path.exists(core.ENV_READY_FLAG)
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        print(tr('[+] Bağımlılıklar hazır.') if already_ready else tr('[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.'))
    _WELCOME_CACHE.clear()
    return True


def setup_windows(rec_ram, rec_cpu):
    global _NEED_REBOOT
    _NEED_REBOOT = False
    if qemu_only_setup():
        return
    already_ready = os.path.exists(core.ENV_READY_FLAG)
    _ensure_docker_in_path()
    print(tr('[*] Bağımlılıklar kontrol ediliyor...') if already_ready else tr('[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...'))
    config_changed = _ensure_wsl_nested_virtualization(rec_ram, rec_cpu)
    if config_changed:
        print(tr('[*] .wslconfig içine nestedVirtualization=true eklendi; WSL yeniden başlatılıyor...'))

    need_wsl = not _wsl_ready()
    need_docker = not shutil.which("docker")
    docker_inst = _prepare_docker_installer() if need_docker else ""

    ps_lines = []
    if need_wsl:
        ps_lines += [
            "dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart | Out-Null",
            "if ($LASTEXITCODE -eq 3010) { $needReboot = $true }",
            "dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart | Out-Null",
            "if ($LASTEXITCODE -eq 3010) { $needReboot = $true }",
            "wsl.exe --install --no-distribution",
            "if ($LASTEXITCODE -eq 3010) { $needReboot = $true }",
        ]
    if need_docker and docker_inst:
        esc_inst = docker_inst.replace("'", "''")
        ps_lines += [
            f"$dp = Start-Process '{esc_inst}' -ArgumentList 'install','--quiet','--accept-license' -Wait -PassThru",
            "if ($dp.ExitCode -eq 3010) { $needReboot = $true } elseif ($dp.ExitCode -ne 0) { $exitCode = $dp.ExitCode }",
        ]

    need_reboot = False
    if ps_lines:
        print(tr('[*] Tek yönetici onayı ile WSL2 / Docker kurulumu yapılıyor...'))
        ok, reboot_flag = _run_elevated_ps(ps_lines)
        if reboot_flag:
            need_reboot = True
        _ensure_docker_in_path()
        if need_docker and not shutil.which("docker"):
            _ensure_winget_windows()
            if shutil.which("winget"):
                stream(["winget", "install", "-e", "--id", "Docker.DockerDesktop",
                        "--accept-package-agreements", "--accept-source-agreements"])
                _ensure_docker_in_path()
        if not ok and need_docker and not shutil.which("docker"):
            print(tr('[!] Docker Desktop kurulamadı.'))

    if _wsl_ready():
        if config_changed:
            subprocess.run(["wsl", "--shutdown"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
        pass  # WSL içine ayrıca Ubuntu/QEMU kurulmaz
    else:
        need_reboot = True

    exe = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"
    docker_ok = False
    if not need_reboot and (os.path.exists(exe) or shutil.which("docker")):
        docker_ok = ensure_docker(["docker"], timeout=120)
        if not docker_ok and need_docker:
            need_reboot = True

    _enable_docker_autostart_windows()

    if need_reboot:
        _NEED_REBOOT = True
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.WELCOME_DONE_FLAG, "w", encoding="utf-8") as f:
            f.write("reboot")
        _WELCOME_CACHE.clear()
        print(tr('[+] Tüm bileşenler kuruldu! Etkinleşmesi için bilgisayarı şimdi BİR KEZ yeniden başlatın.'))
        return

    if docker_ok:
        already_ready = os.path.exists(core.ENV_READY_FLAG)
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        if os.path.isfile(core.WELCOME_DONE_FLAG):
            try:
                os.remove(core.WELCOME_DONE_FLAG)
            except OSError:
                pass
        _WELCOME_CACHE.clear()
        print(tr('[+] Bağımlılıklar hazır.') if already_ready else tr('[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.'))


def setup_macos():
    if qemu_only_setup():
        return
    _ensure_docker_in_path()
    print(tr('[*] Tüm macOS bağımlılıkları kuruluyor (Homebrew, Docker, QEMU, FreeRDP)...'))
    has_brew = bool(shutil.which("brew"))
    if has_brew:
        if not find_rdp_bin():
            stream(["brew", "install", "freerdp"])
        if not shutil.which("docker") and not os.path.exists("/Applications/Docker.app"):
            print(tr('[*] Homebrew üzerinden Docker Desktop kuruluyor...'))
            stream(["brew", "install", "--cask", "docker"])
            _ensure_docker_in_path()
    if not shutil.which("docker") and not os.path.exists("/Applications/Docker.app"):
        _install_docker_dmg_macos(gui=True)
        _ensure_docker_in_path()
    if not shutil.which("docker") and not os.path.exists("/Applications/Docker.app"):
        print(tr("[!] macOS üzerinde Docker bulunamadı. Homebrew ile 'brew install --cask docker' çalıştırın veya Docker Desktop kurun."))
        return
    if ensure_docker(["docker"], timeout=120):
        already_ready = os.path.exists(core.ENV_READY_FLAG)
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        if os.path.isfile(core.WELCOME_DONE_FLAG):
            try:
                os.remove(core.WELCOME_DONE_FLAG)
            except OSError:
                pass
        _WELCOME_CACHE.clear()
        if check_macos_hvf():
            print(tr('[+] macOS Hypervisor.framework (HVF) AKTİF! kurulu sistemler için yerel QEMU yolunu kullanacak.'))
            if not check_docker_kvm(force=True):
                print(tr('[i] Docker Desktop /dev/kvm sunmuyor; macOS kurulumu yavaş olabilir, sonraki başlatmalarda HVF kullanılır.'))
        print(tr('[+] Bağımlılıklar hazır.') if already_ready else tr('[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.'))


def first_run_setup():
    if os.path.exists(core.ENV_READY_FLAG):
        return
    cpu, ram = get_host_specs()
    if os.name == "nt":
        setup_windows(max(4, ram // 2), max(2, cpu // 2))
    elif sys.platform == "darwin":
        setup_macos()
    else:
        setup_linux()


def docker_running(docker):
    try:
        return subprocess.run(docker + ["info"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _win_docker_proc_running():
    flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    res = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq Docker Desktop.exe", "/NH"],
        capture_output=True, text=True, creationflags=flags
    )
    return "docker desktop.exe" in (res.stdout or "").lower()


def _win_start_docker_desktop(exe):
    flags = (getattr(subprocess, "DETACHED_PROCESS", 0)
             | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    subprocess.Popen([exe], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=flags)


def ensure_docker(docker, timeout=180):
    """Docker kapalıysa başlatır ve hazır olana kadar bekler."""
    if os.name == "nt":
        _ensure_wsl_nested_virtualization()
        _enable_docker_autostart_windows()
    if sys.platform == "darwin":
        _ensure_docker_login_item_macos()
    if docker_running(docker):
        return True
    exe = None
    if os.name == "nt":
        exe = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Docker", "Docker", "Docker Desktop.exe")
        if not os.path.exists(exe):
            print(tr("[!] Docker Desktop bulunamadı. 'Ortamı Kur' düğmesine basın."))
            return False
        print(tr('[*] Docker Desktop başlatılıyor, hazır olması bekleniyor...'))
        _win_start_docker_desktop(exe)
    elif sys.platform == "darwin":
        _ensure_docker_in_path()
        if not os.path.exists("/Applications/Docker.app") and not shutil.which("docker"):
            print(tr("[!] Docker Desktop bulunamadı. 'Ortamı Kur' düğmesine basın."))
            return False
        if os.path.exists("/Applications/Docker.app"):
            print(tr('[*] Docker Desktop başlatılıyor, hazır olması bekleniyor...'))
            subprocess.Popen(["open", "-a", "Docker"])
            # Docker'ı otomatik başlatmaya çalış (kullanıcı girişi sırasında)
            try:
                subprocess.run(["osascript", "-e", 'tell application "System Events" to make login item at end with properties {name:"Docker", path:"/Applications/Docker.app", hidden:false}'],
                             capture_output=True, text=True, timeout=10)
            except Exception:
                pass
        else:
            print(tr("[!] Docker servisi başlatılamadı."))
            return False
    else:
        if not shutil.which("docker"):
            print(tr("[!] Docker kurulu değil. 'Ortamı Kur' düğmesine basın."))
            return False
        if shutil.which("systemctl"):
            active, start = ["systemctl", "is-active", "--quiet", "docker"], ["systemctl", "start", "docker"]
        else:
            active, start = ["rc-service", "docker", "status"], ["rc-service", "docker", "start"]
        try:
            if subprocess.run(active, capture_output=True).returncode == 0:
                print(tr("[!] Docker çalışıyor ama erişim izni yok. 'Ortamı Kur'a basın; kurduysanız oturumu kapatıp açın."))
                return False
            print(tr('[*] Docker servisi başlatılıyor...'))
            if is_admin():
                rc = subprocess.run(start).returncode
            elif is_headless() or not shutil.which("pkexec"):
                rc = subprocess.run(["sudo", "-n"] + start).returncode if shutil.which("sudo") else 1
            else:
                rc = subprocess.run(["pkexec"] + start).returncode
            if rc != 0:
                print(tr('[!] Docker servisi başlatılamadı.'))
                return False
        except OSError as e:
            print(tr('[!] Docker servisi başlatılamadı: {}').format(e))
            return False
    started_at = time.time()
    retried = False
    end = started_at + timeout
    while time.time() < end:
        if docker_running(docker):
            print(tr('[+] Docker hazır!'))
            return True
        if os.name == "nt" and exe and not retried and (time.time() - started_at) >= 20:
            if not _win_docker_proc_running() or (time.time() - started_at) >= 45:
                retried = True
                print(tr('[i] Docker Desktop yanıt vermiyor, yeniden başlatılıyor...'))
                flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
                for proc_name in ("Docker Desktop.exe", "com.docker.backend.exe"):
                    subprocess.run(["taskkill", "/F", "/IM", proc_name],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
                time.sleep(2)
                _win_start_docker_desktop(exe)
        time.sleep(2)
    print(tr('[!] Docker zamanında yanıt vermedi. Docker Desktop penceresini kontrol edip tekrar deneyin.'))
    return False


UI_BASE = r"""
:root{color-scheme:dark;--bg:#0c1019;--side:#111620;--surf:#191f2a;--hover:#242d3e;--line:#ffffff16;--text:#f2f5fc;--mute:#a4aec1;--a:#99caff;--a-ink:#0b1a34;--ok:#57dbb2;--warn:#ffb385;--bad:#ff9191;--mono:"Cascadia Mono",Consolas,monospace;--display:"Segoe UI Variable Display","Segoe UI","Aptos",sans-serif;--body:"Segoe UI Variable Text","Segoe UI","Aptos",sans-serif;--accent:#346fe2;--shadow:0 10px 30px -18px #020611aa}
@media(prefers-color-scheme:light){
 :root{color-scheme:light;--bg:#f3f5f9;--side:#fff;--surf:#fff;--hover:#edf2fa;--line:#dce2ed;--text:#162033;--mute:#5c6980;--a:#245cce;--a-ink:#fff;--ok:#058458;--warn:#a06406;--bad:#c33443;--shadow:0 2px 4px #142b5106}
}
.mark{display:inline-block;width:32px;height:32px;flex:none;background:linear-gradient(150deg,#8ccfff,#3269fb 80%);clip-path:polygon(0 8%,100% 8%,100% 29%,39% 70%,100% 70%,100% 92%,0 92%,0 70%,61% 29%,0 29%)}
""" + core._HORIZON_CSS + r"""
"""

HORIZON = core._HORIZON
LANDSCAPE = core._LANDSCAPE

PAGE = r"""<!doctype html><html lang="__LANG__"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark light"><title>ZeroVM</title>""" + core.WEB_ICON + r"""
<style>""" + UI_BASE + r"""
*{box-sizing:border-box;margin:0}
body{font:14px/1.45 var(--body);background:var(--bg);color:var(--text);display:grid;grid-template-columns:280px minmax(0,1fr);height:100dvh;-webkit-font-smoothing:antialiased}
body.bye{display:grid;grid-template-columns:1fr;place-items:center;color:var(--mute)}
""" + core._END_CSS + r"""
svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;flex:none}
:focus-visible{outline:2px solid var(--a);outline-offset:2px}
[hidden]{display:none!important}

/* kenar çubuğu */
aside{background:var(--side);border-right:1px solid var(--line);padding:18px 12px 12px;display:flex;flex-direction:column;min-height:0}
.brand{display:flex;align-items:center;gap:10px;font-size:16px;font-weight:600;padding:0 6px 16px;letter-spacing:.01em}
aside .wide{width:100%;justify-content:center;flex:none}
aside>.brand,#q{flex:none}
aside{overflow-y:auto}
#q{margin:10px 0 0}
#list{flex:1 1 auto;overflow-y:auto;overflow-x:hidden;margin:10px -4px 0;padding:0 4px;min-height:96px;max-height:42vh}
.vm{display:grid;grid-template-columns:30px minmax(0,1fr);gap:11px;align-items:center;padding:9px 10px;border-radius:7px;cursor:pointer;position:relative}
.vm:hover{background:var(--hover)}
.vm.on{background:var(--hover)}.vm.on::before{content:"";position:absolute;left:0;top:9px;bottom:9px;width:2px;border-radius:2px;background:var(--a)}
.osi{position:relative;display:inline-grid;place-items:center;flex:none;width:30px;height:30px;border-radius:8px;font-weight:700;font-size:13px;line-height:1;color:var(--c);background:color-mix(in srgb,var(--c) 20%,transparent);border:1px solid color-mix(in srgb,var(--c) 38%,transparent);user-select:none}
.osi.lg{width:48px;height:48px;border-radius:12px;font-size:21px}
.osi img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:17%;border-radius:inherit;background:var(--surf)}
.osi.has{color:transparent}
.osi .dot{position:absolute;right:-4px;bottom:-4px;width:11px;height:11px;border:2px solid var(--side)}
.vm:hover .osi .dot,.vm.on .osi .dot{border-color:var(--hover)}
.pick{display:flex;align-items:center;gap:10px;margin-top:4px}.pick select{margin:0;flex:1}.pick:empty{display:none}
.head{display:flex;align-items:center;gap:14px}
.vm b{font-weight:500;display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.vm small{display:flex;justify-content:space-between;gap:8px;color:var(--mute);font-size:12px}
.foot{border-top:1px solid var(--line);margin:8px -12px 0;padding:12px 12px 0;display:flex;flex-direction:column;gap:2px;flex:none}
.restore{display:grid;grid-template-columns:1fr auto;gap:6px;margin-bottom:8px}
.restore select{margin:0}
.lbl{font-size:12px;color:var(--mute);margin:0 2px 5px}
.nav{width:100%;justify-content:flex-start;border-color:transparent;background:transparent;color:var(--mute)}
.nav:not(:disabled):hover{color:var(--text)}
.nav.danger{color:var(--bad)}

/* düğmeler ve alanlar */
button,.btn{display:inline-flex;align-items:center;gap:7px;height:32px;padding:0 12px;border:1px solid var(--line);background:var(--surf);color:var(--text);border-radius:6px;font:inherit;cursor:pointer;text-decoration:none;white-space:nowrap;transition:background .12s,border-color .12s}
button:not(:disabled):hover,.btn:hover{background:var(--hover)}
button:disabled{opacity:.45;cursor:progress}
.primary,.primary:not(:disabled):hover{background:var(--a);border-color:var(--a);color:var(--a-ink);font-weight:600}
.primary:not(:disabled):hover{filter:brightness(1.1)}
.ghost{background:transparent;border-color:transparent}
.danger{color:var(--bad)}
.ghost.danger:not(:disabled):hover{background:color-mix(in srgb,var(--bad) 13%,transparent)}
.ico{width:30px;height:30px;padding:0;justify-content:center;background:transparent;border-color:transparent;color:var(--mute)}
.ico:not(:disabled):hover{color:var(--text)}.ico.danger:not(:disabled):hover{color:var(--bad)}
input,select{width:100%;height:34px;background:var(--bg);color:var(--text);border:1px solid var(--line);border-radius:6px;padding:0 10px;font:inherit;margin-top:4px}
input:focus-visible,select:focus-visible{outline-offset:-1px;border-color:var(--a)}
input[type=file]{display:none}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--mute);opacity:.55;flex:none}
.running{background:var(--ok);opacity:1}.paused,.restarting{background:var(--warn);opacity:1}

/* ana alan */
main{display:flex;flex-direction:column;min-width:0;min-height:0}
.scroll{flex:1;overflow-y:auto;overflow-x:hidden;padding:28px 36px;scroll-behavior:smooth;scrollbar-gutter:stable}
#view{max-width:980px}
.head h2{font-size:24px;font-weight:600;letter-spacing:-.01em;overflow-wrap:anywhere}
.sub{display:flex;align-items:center;flex-wrap:wrap;gap:6px 14px;margin-top:6px;color:var(--mute);font-size:12.5px}
.badge{display:inline-flex;align-items:center;gap:7px;padding:2px 10px 2px 8px;border:1px solid var(--line);border-radius:99px;color:var(--text);background:var(--surf)}
.path{font-family:var(--mono);font-size:12px;overflow-wrap:anywhere}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:20px 0}
.sp{flex:1}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px}
.panel{background:var(--surf);border:1px solid var(--line);border-radius:10px;overflow-wrap:anywhere}
.panel.over{border-color:var(--a)}
.panel>header{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:46px;padding:7px 10px 7px 16px;border-bottom:1px solid var(--line)}
.panel h3{font-size:13.5px;font-weight:600}
.panel .body{padding:4px 16px 14px}
.kv{display:grid;grid-template-columns:116px minmax(0,1fr);column-gap:12px;align-items:baseline}
.kv dt,.kv dd{padding:8px 0;border-top:1px solid var(--line);margin:0;min-width:0;overflow-wrap:anywhere}
.kv dt{color:var(--mute)}.kv dt:first-of-type,.kv dt:first-of-type+dd{border-top:0}
.ports{display:flex;flex-wrap:wrap;gap:2px 16px}.ports code,.mono{font-family:var(--mono);font-size:13px}
.item{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:40px;border-top:1px solid var(--line)}
.item:first-child{border-top:0}
.item .acts{display:flex;flex:none}
.empty{color:var(--mute);padding:12px 0 2px}
.drop{margin-top:10px;border:1px dashed var(--line);border-radius:8px;padding:14px;text-align:center;color:var(--mute)}
.panel.over .drop{border-color:var(--a)}
.drop .btn{margin-top:8px;color:var(--text)}
.help{display:block;margin-top:10px;color:var(--mute);font-size:12.5px;white-space:pre-line}
.tools{margin-top:20px}.tools .bar{margin:8px 0 0;gap:8px;justify-content:flex-start}
.tools .bar .sp{display:none}
.welcome{padding:72px 0;max-width:420px}.welcome h2{font-size:22px;font-weight:600}.welcome p{color:var(--mute);margin:8px 0 20px}
body.onboard{display:block;overflow:auto}
body.onboard aside,body.onboard main{display:none}
#welcome-screen{max-width:960px;margin:0 auto;padding:36px 24px}
#welcome-screen[hidden]{display:none}
#welcome-screen .top{display:flex;align-items:center;gap:14px;margin-bottom:18px}
#welcome-screen .top select{width:auto;min-width:140px}
#w-log{margin-top:16px;background:var(--side);border:1px solid var(--line);border-radius:10px;height:140px}
.pbar{margin:10px 20px 6px;display:flex;flex-direction:column;gap:5px}
.pbar[hidden]{display:none}.pbar.indet .pbar-fill{width:30%!important;animation:indet 1.4s ease-in-out infinite}@keyframes indet{from{transform:translateX(-100%)}to{transform:translateX(340%)}}.spin{width:14px;height:14px;border:2px solid var(--line);border-top-color:#5eead4;border-radius:50%;animation:spin .8s linear infinite;flex:none}@keyframes spin{to{transform:rotate(360deg)}}
#welcome-screen .pbar{margin:14px 0 0}
.pbar-meta{display:flex;justify-content:space-between;font-size:12px;color:var(--mute);font-family:var(--mono)}
.pbar-track{height:8px;border-radius:99px;background:var(--line);overflow:hidden}
.pbar-fill{height:100%;width:0%;background:var(--a);transition:width .25s ease}

/* günlük */
#con{border-top:1px solid var(--line);background:var(--side)}
#con summary{display:flex;align-items:center;gap:10px;list-style:none;cursor:pointer;padding:9px 20px;font-size:13px;font-weight:600;user-select:none}
#con summary::-webkit-details-marker{display:none}
#con summary::before{content:"";width:6px;height:6px;border-right:1.6px solid var(--mute);border-bottom:1.6px solid var(--mute);transform:rotate(-45deg);transition:transform .15s}
#con[open] summary::before{transform:rotate(45deg)}
pre{font:12px/1.55 var(--mono);height:170px;overflow:auto;white-space:pre-wrap;color:var(--mute);padding:4px 20px 14px}
.spin{width:12px;height:12px;border:2px solid var(--line);border-top-color:var(--a);border-radius:50%;animation:s .8s linear infinite}
.spin[hidden]{display:none}@keyframes s{to{transform:rotate(1turn)}}
@media(prefers-reduced-motion:reduce){.spin{animation-duration:3s}}

/* pencere */
dialog{margin:auto;background:var(--surf);color:var(--text);border:1px solid var(--line);border-radius:12px;padding:0;width:min(460px,92vw);max-height:90vh;overflow:auto}
dialog::backdrop{background:#0008}
dialog h3{font-size:16px;font-weight:600;padding:20px 22px 0}
dialog form{padding:6px 22px 20px}
dialog label{display:block;color:var(--mute);font-size:12.5px;margin-top:12px}
dialog [hidden]{display:none}
dialog .trio{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
dialog .duo{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
dialog details.hw{margin-top:14px;border:1px solid var(--line);border-radius:8px;padding:8px 12px}
dialog details.hw summary{cursor:pointer;font-size:13px;font-weight:600;color:var(--text);user-select:none}
dialog .bar{justify-content:flex-end;margin:22px 0 0}

aside{padding:20px 14px 14px}
.brand{font-size:19px;font-weight:700;gap:12px}
button,.btn{height:36px;border-radius:9px;padding:0 14px}
.ico{width:32px;height:32px;padding:0}
input,select{height:38px;border-radius:9px;padding:0 12px}
.primary{box-shadow:0 4px 14px color-mix(in srgb,var(--a) 25%,transparent)}
.vm{border-radius:11px;padding:10px;margin-bottom:4px;border:1px solid transparent}
.vm.on{background:color-mix(in srgb,var(--a) 11%,transparent);border-color:color-mix(in srgb,var(--a) 35%,transparent)}
.vm.on::before{display:none}
.foot details summary{cursor:pointer;color:var(--mute);padding:8px 14px;border-radius:9px}
.foot details summary:hover{background:var(--hover);color:var(--text)}
.foot details{max-height:none;overflow:visible}
.foot details .nav{padding-left:24px}
.nav{height:32px;flex:none}
.scroll{padding:30px clamp(18px,3vw,44px)}
#view{max-width:1120px;margin:0 auto}
.osi.lg{width:60px;height:60px;border-radius:16px;font-size:25px}
.bar{gap:10px}
#view>.bar{padding:10px;background:var(--side);border:1px solid var(--line);border-radius:14px}
.panel{border-radius:16px}
.panel>header{min-height:52px;padding:8px 12px 8px 20px}
.panel h3{font-size:15px}
.panel .body{padding:6px 20px 18px}
.drop{border-width:2px;border-radius:12px;padding:22px}
.panel.over .drop{background:color-mix(in srgb,var(--a) 10%,transparent)}
.welcome{margin:8vh auto;text-align:center;max-width:460px;padding:40px 28px;border:1px dashed var(--line);border-radius:20px}
dialog{border-radius:18px;box-shadow:0 24px 70px #0007}
dialog::backdrop{background:#050814aa;backdrop-filter:blur(4px)}
#con summary{padding:11px 22px}
pre{color:var(--text);opacity:.85}
@media(max-width:760px){body{display:block}.foot details{max-height:none}}
.ports span{padding:3px 10px;border-radius:99px;border:1px solid var(--line);background:var(--bg)}
.ports{gap:6px}
.meter{height:8px;margin-top:8px;border-radius:99px;background:var(--line);overflow:hidden}
.meter i{display:block;height:100%;border-radius:inherit;background:linear-gradient(90deg,#5eead4,#a5b4fc,#f0abfc);box-shadow:0 0 12px #a5b4fc;animation:fill 1s ease-out}
@keyframes fill{from{width:0}}
::-webkit-scrollbar{width:9px;height:9px}::-webkit-scrollbar-thumb{background:color-mix(in srgb,var(--a) 35%,transparent);border-radius:99px}
/* temalar */
:root{--g1:#167b95;--g2:#14b8a6;--g3:#458bad}
:root[data-theme]{color-scheme:dark;--a-ink:#08101c;--text:#f1f3fb;--mute:#a0a8c0;--ok:#4ade80;--warn:#fbbf24;--bad:#fb7185}
:root[data-theme=oled]{--bg:#000;--side:#0a0a0c;--surf:#121216;--hover:#1d1d24;--line:#2b2b35;--a:#e5e7eb;--g1:#333a55;--g2:#1f4a4a;--g3:#3b2148}
:root[data-theme=synth]{--bg:#160a2b;--side:#1f0f3b;--surf:#2a154a;--hover:#3a1e63;--line:#4c2a7d;--a:#ff6ad5;--g1:#ff2fb3;--g2:#00d5ff;--g3:#ff9e2c}
:root[data-theme=forest]{--bg:#07150f;--side:#0c1f16;--surf:#12291e;--hover:#1a3829;--line:#27503b;--a:#86efac;--g1:#16a34a;--g2:#0d9488;--g3:#a3e635}
:root[data-theme=sunset]{--bg:#1c0e10;--side:#271416;--surf:#331a1c;--hover:#452325;--line:#613233;--a:#fdba74;--g1:#f97316;--g2:#e11d48;--g3:#facc15}
:root[data-theme=light]{color-scheme:light;--bg:#eef1f9;--side:#fff;--surf:#fff;--hover:#e6eaf6;--line:#d5dcee;--text:#151b2c;--mute:#5b6785;--a:#4f46e5;--a-ink:#fff;--g1:#a5b4fc;--g2:#99f6e4;--g3:#fbcfe8}
/* yerleşim */
#custom{margin-left:auto}#menu{display:none}
.sw{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.sw button[aria-pressed=true]{border-color:var(--a);box-shadow:0 0 0 2px var(--a)}
.sw i{width:14px;height:14px;border-radius:50%}
.ord{display:flex;align-items:center;gap:6px;margin-top:6px}.ord span{flex:1}
@media(min-width:761px){
 html[data-side=right] body{grid-template-columns:minmax(0,1fr) 280px}
 html[data-side=right] aside{order:2;border-right:0;border-left:1px solid var(--line)}
}
@media(min-width:1060px){
 html[data-log=right] main{flex-direction:row}
 html[data-log=right] .scroll{min-width:0}
 html[data-log=right] #con{width:286px;overflow:auto;border-left:1px solid var(--line)}
 html[data-log=right] #con pre{height:calc(100dvh - 110px)}
}
html[data-log=off] #con{display:none}

html[data-cols="1"] .cols{grid-template-columns:1fr}
@container (min-width:960px){html[data-cols="3"] #view .cols{grid-template-columns:repeat(3,minmax(0,1fr))}}
/* mobil */
@media(max-width:760px){
body{display:block;height:100dvh;padding:8px}
main{display:flex;height:100%;margin:0}
aside{position:fixed;z-index:20;inset:8px auto 8px 8px;width:min(310px,86vw);overflow:auto;transform:translateX(-115%);transition:transform .3s;background:var(--side)}
body.open aside{transform:none}
#list{flex:none;max-height:45vh}
#menu{display:inline-flex;position:fixed;z-index:30;right:18px;top:18px;background:var(--surf)}
.scroll{padding:56px 10px 16px}
.cols{grid-template-columns:minmax(0,1fr)}
#view .head{padding:18px;min-height:0;flex-wrap:wrap}
#view>.bar{justify-content:flex-start;max-width:100%}
#view>.bar button{flex:none}
button,.btn{height:42px}
dialog .duo,dialog .trio{grid-template-columns:1fr}}
body.onboard #menu{display:none}
/* rötuş: efektler seçili temanın renklerini kullanır */
.meter i{background:linear-gradient(90deg,var(--g1),var(--a));box-shadow:none}
::selection{background:color-mix(in srgb,var(--a) 40%,transparent)}
.res{margin-top:12px}.res p{display:flex;justify-content:space-between;gap:10px;font-size:13px}
.res svg.spark{width:100%;height:40px;margin-top:4px;stroke:var(--a);stroke-width:2}
.res.warn .meter i{background:var(--bad)}
/* oran ve hizalama */
#view{max-width:1240px;margin:0 auto;width:100%}
html[data-dock=bottom] #view>.bar{order:9;position:sticky;bottom:0;margin:14px 0 0;background:var(--surf)}
.cols{gap:14px;align-items:start}
.panel>header{min-height:48px;padding:6px 10px 6px 16px}
.panel .body{padding:6px 16px 16px}
.kv{grid-template-columns:116px minmax(0,1fr)}
.ports span{padding:3px 10px;white-space:nowrap}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}

dialog{border-radius:16px;box-shadow:0 30px 80px -20px #000c}dialog::backdrop{background:#05090dbb;backdrop-filter:blur(3px)}
*{scrollbar-width:thin;scrollbar-color:var(--line) transparent}
.me{display:flex;align-items:center;justify-content:flex-start;gap:12px;width:100%;flex:none;margin-top:8px;padding:8px;background:transparent;border-color:transparent}
.av{display:grid;place-items:center;width:38px;height:38px;border-radius:50%;background:var(--hover);border:1px solid var(--line)}.av svg{width:20px;height:20px}
.acc{display:flex;flex-direction:column;gap:10px;padding:22px;width:min(340px,80vw)}.acc label{display:flex;flex-direction:column;gap:4px;color:var(--mute)}
#accerr{color:var(--bad)}.user .admin{display:none}
.foot summary:focus-visible{outline-offset:-2px;border-radius:9px}
/* diyalog kaydırması, araç düğmeleri, ayar bölümleri */
#dlg[open]{display:flex;flex-direction:column;overflow:hidden}
#dlg>h3{flex:none;padding-bottom:8px}
#dlg>form{min-height:0;overflow-y:auto;margin:0 6px 8px 0;padding:0 16px 14px 22px}
#dlg>form>.bar:last-child{position:sticky;bottom:-14px;z-index:2;background:var(--surf);margin:10px 0 -14px;padding:12px 0 14px}
.scroll{container-type:inline-size;padding:24px clamp(20px,3vw,48px) 36px}
@container (max-width:693px){
 #view .cols{grid-template-columns:minmax(0,1fr)}
}
@container (min-width:694px){
 html[data-cols=auto] #view .cols{grid-template-columns:minmax(0,1.12fr) minmax(0,1fr)}
 html[data-cols=auto] #view .cols:not(.reordered)>.panel:first-child{grid-row:span 2}
}
.welcome{width:100%;border:1px solid var(--line);background:radial-gradient(ellipse at top,color-mix(in srgb,var(--a) 12%,transparent),transparent 70%),var(--surf)}
#status{position:fixed;z-index:40;bottom:20px;left:50%;transform:translateX(-50%);background:var(--surf);border:1px solid var(--warn);padding:10px 16px;border-radius:12px;box-shadow:0 8px 26px #0004}
#log:empty{height:0;padding:0}
@media(max-width:760px){
 .scroll{padding:14px}
 #log{height:min(18dvh,130px)}
 #welcome-screen{padding:16px 6px}
 #welcome-screen .top,.panel>header{flex-wrap:wrap}
 #view>.bar{flex-wrap:wrap;overflow:visible}
 #view>.bar button{flex:1 1 44%;justify-content:center}
 .welcome{margin:2vh auto;padding:24px 16px}
 .kv{grid-template-columns:90px minmax(0,1fr)}
}
.tools .bar{display:grid;grid-template-columns:repeat(auto-fill,minmax(175px,1fr))}
.tools .bar>button{width:100%;margin:0;justify-content:center}
.tools .bar>.danger{border:1px solid color-mix(in srgb,var(--bad) 40%,transparent)}
.set{margin-top:12px;padding:12px 14px 14px;border:1px solid var(--line);border-radius:12px}
.set h4{display:flex;align-items:center;gap:8px;margin:0;font-size:13px;font-weight:600}
.set h4 svg{width:16px;height:16px;color:var(--a)}
.set>button{width:100%;justify-content:center;margin-top:10px}
/* hesap paneli */
dialog#acc{position:fixed;inset:auto;margin:0;width:min(340px,calc(100vw - 16px));max-height:calc(100dvh - 90px);border-radius:12px;animation:none}
dialog#acc[open]{animation:rise .18s ease-out}
dialog#acc::backdrop{background:transparent;backdrop-filter:none}
@keyframes rise{from{opacity:0;transform:translateY(10px)}}
.fly header{display:flex;align-items:center;justify-content:space-between;padding:10px 10px 4px 18px}
.fly-brand{display:flex;align-items:center;gap:9px;font-weight:600}.fly-brand .mark{width:17px;height:14px;border-radius:4px}
.fly button{display:flex;align-items:center;justify-content:center;gap:8px}
.who{display:flex;align-items:center;gap:16px;padding:12px 18px 18px}
.who div{display:flex;flex-direction:column;min-width:0;overflow-wrap:anywhere}
.who strong{font-size:19px;font-weight:600}.who span{color:var(--mute);font-size:13px}.who .role,.who .role span{color:var(--a)}
.av.big{width:68px;height:68px;flex:none}.av.big svg{width:34px;height:34px}
.r-u,.user .r-a{display:none}.user .r-u{display:inline}
.fly .row{width:100%;height:46px;padding:0 18px;justify-content:flex-start;gap:14px;background:transparent;border:0;border-top:1px solid var(--line);border-radius:0;text-align:left}
.fly .row span{flex:1}.fly .row:hover{background:var(--hover)}.fly .row:focus-visible{outline-offset:-3px}
dialog#acc form.acc{width:auto;padding:4px 18px 18px;gap:12px}
dialog#acc form.acc[hidden]{display:none}
.acc-top{display:flex;align-items:center;gap:8px;margin-left:-8px}
dialog#acc .acc-top h3{padding:0}
.fly .back{width:32px;height:32px;padding:0}
dialog#acc label{margin:0;gap:5px}
.fld{position:relative;display:block}.fld svg{position:absolute;left:11px;top:50%;transform:translateY(-50%);color:var(--mute);pointer-events:none}
.fld input{width:100%;padding-left:36px}
#accerr:empty,#usererr:empty{display:none}
#usererr{color:var(--bad)}
.fly .row.warn{color:var(--warn)}.me.weak .av{border-color:var(--warn);box-shadow:0 0 0 2px var(--warn)}
#acc-users details{border:1px solid var(--line);border-radius:10px;padding:8px 10px}
#acc-users summary{display:flex;align-items:center;gap:10px;cursor:pointer}#acc-users summary .av{width:32px;height:32px}
#acc-users summary span:not(.av){display:flex;flex-direction:column;line-height:1.25}#acc-users small,.hint{color:var(--mute);font-size:12px}
#acc-users details label{margin:10px 0 6px}.pair{display:flex;gap:8px}.pair button{flex:1}.pair .danger{color:var(--bad)}
.fly .row.acct{height:54px}.row.acct .av{flex:none;width:32px;height:32px;font-weight:600}
.row.acct>span:not(.av){display:flex;flex-direction:column;min-width:0;overflow:hidden;line-height:1.25}
.row.acct small{color:var(--mute);font-size:12px}

/* Workspace */
main{overflow:hidden;background:radial-gradient(ellipse at 82% 12%,color-mix(in srgb,var(--warn) 9%,transparent),transparent 46%),radial-gradient(ellipse at 15% 5%,color-mix(in srgb,var(--a) 11%,transparent),transparent 58%)}
button,.btn,input,select{transition:background-color .18s,border-color .18s,box-shadow .22s,transform .22s}
button,.btn{font-weight:550}
.primary,.primary:not(:disabled):hover{background:linear-gradient(115deg,#487fe8,#2e61cd);color:white;border:1px solid #ffffff26;box-shadow:inset 0 1px #ffffff26,0 4px 12px #164dab28}
.primary{position:relative;overflow:hidden;isolation:isolate}
.primary::after{content:"";position:absolute;inset:0;background:linear-gradient(110deg,transparent 25%,#ffffff40,transparent 75%);transform:translateX(-120%);pointer-events:none}
.primary:enabled:hover::after{transform:translateX(120%);transition:transform .8s ease}
.primary:enabled:hover{box-shadow:0 6px 20px color-mix(in srgb,var(--accent) 30%,transparent)}
button:enabled:active{transform:scale(.97)}
input:focus-visible,select:focus-visible{box-shadow:0 0 0 4px color-mix(in srgb,var(--a) 13%,transparent)}
html[data-theme] .primary{background:var(--a);color:var(--a-ink)}
.brand{font:700 23px var(--display);letter-spacing:-.6px;gap:9px;padding:0 6px 22px}
aside .wide{height:42px}
aside .wide kbd{margin-left:auto}
kbd{font:12px var(--mono);border:1px solid currentColor;border-radius:5px;padding:2px 5px;opacity:.75}
.search{display:flex;align-items:center;margin:16px 0 8px;position:relative;color:var(--mute)}
.search svg,.search kbd{position:absolute;left:12px;pointer-events:none}
.search kbd{left:auto;right:10px;border-color:var(--line)}
.search:focus-within kbd,.search:has(:not(:placeholder-shown)#q) kbd{display:none}
#q{margin:0;padding:0 32px 0 36px}
.section-label,.tools .lbl{display:flex;align-items:center;justify-content:space-between;font-size:11px;letter-spacing:1.3px;text-transform:uppercase;font-weight:700;color:var(--mute);padding:12px 6px 2px}
#list{max-height:none;margin-top:7px}
.vm{grid-template-columns:34px minmax(0,1fr);gap:13px;padding:11px}
.vm b{font-weight:650;margin-bottom:2px}
.vm .osi{width:34px;height:34px}
.vm{transition:background-color .2s,box-shadow .2s}
.vm.on{background:linear-gradient(110deg,color-mix(in srgb,var(--a) 15%,var(--side)),color-mix(in srgb,var(--a) 4%,var(--side)));border-color:color-mix(in srgb,var(--a) 18%,var(--side));box-shadow:inset 3px 0 var(--a)}
.vm.on b{color:var(--a)}
.nav,.foot summary{min-height:36px;gap:12px}
.foot summary{display:flex;align-items:center;list-style:none}
.foot summary::after,.me::after{content:"";width:6px;height:6px;border:solid var(--mute);border-width:0 1.5px 1.5px 0;transform:rotate(45deg);margin-left:auto}
.foot details[open] summary::after,.me::after{transform:rotate(225deg)}
.restore{margin:8px 0}
.me{height:auto;border-top:1px solid var(--line);border-radius:0;padding:14px 10px 3px;font-weight:600}
.me span:last-child{overflow:hidden;text-overflow:ellipsis}
.me .av{color:var(--a);background:color-mix(in srgb,var(--a) 12%,transparent)}
.rail{display:flex;align-items:center;gap:12px;color:var(--mute);font-size:13px;min-height:70px;padding:0 clamp(20px,3vw,48px)}
.rail{margin:-24px calc(-1 * clamp(20px,3vw,48px)) 22px}
.rail strong{font:600 20px var(--display);letter-spacing:-.5px;color:var(--text)}
.rail>svg{display:none}
.rail #total{display:flex;align-items:center;gap:8px;margin-left:auto}
.rail svg{width:18px;height:18px}
.rail #custom{margin-left:0;border:1px solid var(--line)}
#view{display:flex;flex-direction:column;gap:16px}
#view>*{flex:none}
.head,.welcome,.intro{position:relative;isolation:isolate;overflow:hidden;background:#112038;color:#f8fbff;border-radius:22px;box-shadow:0 16px 36px -24px #08142daa}
.head::before,.welcome::before,.intro::before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,#0b162de8,#101b38b8 29%,transparent 70%);box-shadow:inset 0 0 0 1px #ffffff21;border-radius:inherit}
#view .head{min-height:190px;padding:30px 32% 30px 32px;gap:22px}
.head .osi.lg{width:68px;height:68px;color:white;background:linear-gradient(135deg,color-mix(in srgb,var(--c) 64%,#fff),color-mix(in srgb,var(--c) 69%,#101931));font-size:30px;box-shadow:inset 0 1px 2px #ffffff75,0 10px 30px #0b172d55;border:1px solid #ffffff30;border-radius:20px}
.identity{display:contents}
.identity>div{min-width:0}
#view .head:has(.monitor){padding:18px 30px 30px;min-height:218px}
.monitor{position:relative;display:block;flex:none;margin:0 4% 16px auto;width:clamp(220px,26%,308px);color:#c4d7f2;text-decoration:none;isolation:isolate;transition:transform .25s}
.monitor:hover,.monitor:focus-visible{transform:translateY(-3px) scale(1.035)}
.monitor::before,.monitor::after{content:"";position:absolute;z-index:-1;left:50%;transform:translateX(-50%);background:linear-gradient(90deg,#536076,#c2cddd 46%,#606e84)}
.monitor::before{top:98%;height:18px;width:19%;clip-path:polygon(10% 0,90% 0,100% 100%,0 100%)}
.monitor::after{top:calc(100% + 13px);width:43%;height:4px;border-radius:5px 5px 2px 2px;box-shadow:0 3px 8px #0006}
.monitor-shell{display:grid;position:relative;aspect-ratio:16/10;overflow:hidden;background:#05080d;border:6px solid #080c14;border-bottom-width:11px;border-radius:10px;box-shadow:0 0 0 1px #ffffff68,0 12px 28px #0009}
.monitor-screen,.monitor-status{position:absolute;inset:0;display:grid;place-items:center;pointer-events:none}
.monitor-screen{overflow:hidden}.monitor-screen canvas{pointer-events:none}
.monitor-status{font-size:12px;background:#0b1322;text-align:center;padding:8px}
.monitor-pointer{position:absolute;pointer-events:none;background:white;width:7px;height:10px;clip-path:polygon(0 0,100% 70%,48% 70%,0 100%);filter:drop-shadow(1px 1px 1px black)}
.monitor-live{position:absolute;bottom:3px;right:11px;width:5px;height:5px;background:var(--mute);border-radius:50%}
.monitor.ready .monitor-live{background:#57ecb0;box-shadow:0 0 5px #57ecb0}
.monitor-open{position:absolute;right:10px;top:9px;display:grid;place-items:center;border-radius:6px;background:#0a1523cf;color:#fff;padding:6px;opacity:0;transition:opacity .2s}
.monitor:hover .monitor-open,.monitor:focus-visible .monitor-open{opacity:1}
@container (max-width:730px){
 #view .head:has(.monitor){display:grid;grid-template-columns:auto minmax(0,1fr);padding:22px;gap:12px}
 .monitor{grid-column:1/-1;margin:5px auto 30px;width:min(90%,280px)}
}
""" + core._SCENE_CSS + r"""
body{--vm-color:var(--a)}
.vm.on{box-shadow:inset 3px 0 var(--vm-color);background:linear-gradient(100deg,color-mix(in srgb,var(--vm-color) 19%,var(--side)),transparent)}
#view>.bar,#view .panel{border-color:color-mix(in srgb,var(--vm-color) 17%,var(--line))}
#view>.bar{background-image:linear-gradient(100deg,color-mix(in srgb,var(--vm-color) 14%,transparent),transparent 65%)}
.metric:first-child{--tone:color-mix(in srgb,var(--vm-color) 74%,var(--text))}
#view .panel:hover{border-color:color-mix(in srgb,var(--vm-color) 64%,var(--line))}
@container (max-width:730px){
 .scenery{left:87%;height:80%}
 .dust{background-size:100px 92px,70px 76px}
 .ribbon,.pane{animation:none}
 #view .head:has(.scenery)::before{background:linear-gradient(90deg,#071225f5,#101933c9 51%,#08122c35 90%)}
}
.head .osi.has{color:transparent}
.head h2,.intro h2,.welcome h2{font:600 clamp(25px,3.3cqw,39px)/1.18 var(--display);letter-spacing:-.9px;text-shadow:0 2px 15px #0002}
.head .path,.intro p,.welcome p{color:#d7e0f0}
.head .path{display:block;margin-top:8px}
.head .badge{background:#ffffff12;color:#eff5ff;border:1px solid #ffffff24;font:600 12px var(--body);padding:5px 10px}
.head .badge .running{background:#5ee6b2;animation:beacon 3s ease-out infinite}
@keyframes beacon{0%{box-shadow:0 0 0 0 #5ee6b24d}75%,100%{box-shadow:0 0 0 7px transparent}}
.eyebrow{display:flex;align-items:center;gap:12px;font:12px var(--mono);color:#c4d9ff;margin-bottom:9px}
#view>.bar{margin:0;z-index:2;gap:8px;background:color-mix(in srgb,var(--surf) 72%,transparent);backdrop-filter:blur(22px);box-shadow:var(--shadow);flex-wrap:wrap}
html[data-dock=top] #view>.bar{margin:-36px 18px 0}
#view>.bar .sp{display:none}
#view>.bar button{padding:0 13px;font-size:13px;border-radius:10px}
#view>.bar button:not(.primary):not(:hover){background:transparent;border-color:transparent}
#view>.bar button:hover svg,.nav:hover svg{transform:translateY(-1px) scale(1.1)}
button svg{transition:transform .22s}
#view>.bar .danger{margin-left:auto}
.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.metric,.panel{border:1px solid var(--line);background:color-mix(in srgb,var(--surf) 86%,transparent);box-shadow:var(--shadow);border-radius:18px;transition:border-color .28s,box-shadow .28s}
.metric{position:relative;padding:21px 20px;--tone:var(--a);font-variant-numeric:tabular-nums;background:radial-gradient(ellipse at right top,color-mix(in srgb,var(--tone) 11%,transparent),transparent 75%),color-mix(in srgb,var(--surf) 86%,transparent)}
.metric:hover,.panel:hover{border-color:color-mix(in srgb,var(--tone,var(--a)) 40%,transparent);box-shadow:0 10px 28px -18px #07112580}
.metric:nth-child(2){--tone:var(--ok)}.metric:nth-child(3){--tone:var(--warn)}
.metric header{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--mute);font-weight:600}
.metric svg{color:var(--tone);width:18px;height:18px}
.metric strong{display:inline-block;margin:10px 0 4px;font:600 23px var(--display)}
.metric small{color:var(--mute);margin-left:6px;font-size:13px}
.metric .ring{width:58px;height:58px;position:absolute;right:18px;top:50%;transform:translateY(-50%) rotate(-90deg);stroke-width:4;stroke:var(--line);overflow:visible}
.ring .value{stroke:var(--tone);stroke-dasharray:var(--pct) 100;filter:drop-shadow(0 0 4px color-mix(in srgb,var(--tone) 32%,transparent))}
.enter .ring .value{animation:charge .85s cubic-bezier(.22,.72,.27,1) both}
@keyframes charge{from{stroke-dasharray:0 100}}
.metric .meter{display:none}
.panel{overflow:hidden;min-width:0}
.panel>header{padding:9px 14px 9px 18px;min-height:56px;flex-wrap:wrap}
.panel h3{display:flex;align-items:center;gap:9px;font-size:16px}
.panel h3 svg,.panel header .ghost{color:var(--a)}
.panel header .ghost{font-size:13px;padding:0 8px}
.panel .body{padding:8px 18px 16px}
.panel .empty{padding:22px 0;text-align:center}
.panel .drop{padding:18px 10px;border-width:1px;background:var(--bg)}
.tools{margin:0}
#con{background:var(--surf);flex:none}
#con summary{padding:7px 24px}
#log{background:var(--bg);height:min(145px,18dvh);padding-top:12px}
dialog:not(#acc){width:min(530px,94vw);border-radius:18px;max-height:90dvh}
dialog:not(#acc) h3,#dlg>h3{padding:22px;border-bottom:1px solid var(--line);font:600 21px var(--display)}
dialog label{font-size:13px;font-weight:550}
dialog input,dialog select{min-width:0;font-size:14px;height:40px}
dialog .duo>*,dialog .trio>*{min-width:0}
dialog[open],#view.enter>.head{animation:rise .32s ease-out}
.enter .metric,.enter .panel{animation:rise .4s ease-out both}
.enter .metric:nth-child(2){animation-delay:.06s}.enter .metric:nth-child(3){animation-delay:.12s}
.enter .panel{animation-delay:.16s}
.welcome{max-width:850px;padding:clamp(190px,34vh,330px) 30px 48px;margin:4vh auto}
.welcome::before{background:linear-gradient(transparent 26%,#0d193776 53%,#08152bf2)}
.welcome .primary{height:42px;padding:0 24px}
#welcome-screen{max-width:1120px}
#welcome-screen .top{flex-wrap:wrap}
#welcome-screen .top select{min-width:110px;margin:0}
.intro{display:flex;align-items:center;min-height:190px;padding:26px 38% 26px 32px;margin-bottom:18px}
.intro p{margin-top:8px}
#welcome-screen .cols{grid-template-columns:repeat(2,minmax(0,1fr));align-items:stretch}
#welcome-screen .panel:last-child{grid-column:1/-1}
#welcome-screen pre:empty{display:none}
#welcome-screen pre{margin-top:16px;background:var(--side);border-radius:14px;padding:16px}
#w-home{min-width:0}
@container (max-width:940px){
 .metric .ring{display:none}
 .metric .meter{display:block;height:4px;margin-top:12px}
 .metric .meter i{background:var(--tone);box-shadow:none}
 html[data-dock=top] #view>.bar{margin:-30px 10px 0}
}
@container (max-width:730px){
 #view .head{padding:22px;gap:14px}
 .head::before{background:linear-gradient(90deg,#0a1329ed,#0d1939a6 52%,#0a132910 88%)}
 #view>.bar .sp{display:none}
 #view>.bar button{flex:1 1 30%;justify-content:center}
 .metrics{gap:8px}.metric{padding:14px}
 .metric small{display:block;margin:0}
}
@container (max-width:500px){
 #view{gap:12px}
 #view .head{flex-wrap:nowrap;padding:18px 18px 30px;min-height:174px}
 html[data-dock=top] #view>.bar{margin:-30px 6px 0}
 .head .osi.lg{width:46px;height:46px;font-size:20px;border-radius:12px}
 .eyebrow{flex-wrap:wrap;gap:6px;font-size:11px}
 .head .path{font-size:11px}
 .metric{padding:12px 9px}
 .metric header{display:block;font-size:12px}
 .metric header svg{display:block;margin-bottom:6px}
 .metric strong{font-size:18px}.metric small{font-size:11px}
 #view>.bar button{flex:1 1 44%;padding:0 6px;font-size:12px}
 .panel>header{padding:8px 12px}.panel .body{padding:6px 12px 12px}
 .panel h3{font-size:14px}
}
@media(max-width:760px){
 body{padding:0}
 aside{inset:0 auto 0 0;width:min(320px,84vw)}
 body.open main{opacity:.45}
 #menu{left:12px;top:12px;right:auto;width:36px;height:36px;border:1px solid var(--line)}
 body.open #menu{left:auto;right:10px}
 .rail{min-height:60px;padding:0 12px 0 58px;gap:8px;margin:-14px -14px 14px;position:sticky;top:-14px;z-index:4;background:color-mix(in srgb,var(--surf) 85%,transparent);backdrop-filter:blur(18px)}
 .rail>svg{display:none}.rail strong{font-size:14px}.rail #total{font-size:12px}
 #welcome-screen{padding:16px 12px}
 #welcome-screen .cols{grid-template-columns:1fr}
 .intro{padding:30px 22px;min-height:170px}
 .intro::before{background:linear-gradient(90deg,#091932de,#09193266)}
 .intro h2{font-size:24px}
 #welcome-screen .brand{font-size:18px}
 #welcome-screen .top{gap:8px}
 .welcome{margin:2vh auto;padding:210px 18px 34px}
 .foot .nav{height:42px}
}
</style><body class="__ONBOARD__">
""" + LANDSCAPE + r"""<template id="art">""" + HORIZON + r"""</template>
<div id="status" role="status" hidden></div>
<aside inert>
<div class="brand"><span class="mark"></span>ZeroVM</div>
<button class="primary wide" data-i="plus" onclick="newVM()">Yeni sistem<kbd>N</kbd></button>
<label class="search" data-i="search"><input id="q" type="search" placeholder="Sistem ara" aria-label="Sistem ara" oninput="drawList();trDom($('list'))"><kbd>/</kbd></label>
<div class="section-label">Sistemler<span id="machine-count"></span></div>
<div id="list"></div>
<nav class="foot">
 <details><summary data-i="undo">Yedekten geri yükle</summary>
 <div class="restore"><select id="bk" aria-label="Yedek"></select><button onclick="restoreBk()" data-i="undo">Yükle</button></div>
 </details>
 <button class="nav" data-free data-i="save" onclick="openDownloads()">İndirme Paneli <span id="dl-cnt" style="margin-left:auto;font-size:11px;color:var(--a)"></span></button>
 <button id="res-btn" class="admin nav" data-i="chart" onclick="act('stats')">Kaynak kullanımı</button>
 <details><summary data-i="tool">Araçlar</summary>
 <button class="nav" data-free data-i="term" onclick="openActivity()">İşlem kaydı ve otomatik yedek</button>
 <button class="admin nav" data-i="folder" onclick="act('open_home')">ZeroVM klasörü</button>
 <button class="admin nav" data-i="up" onclick="act('fetch_icons')">Logoları indir</button>
 <button class="admin nav" data-i="disc" onclick="act('open_icons')">Logo klasörü</button>
 <button class="admin nav" data-i="trash" onclick="ask('Tüm logolar silinecek (harf rozetine dönülür).')&&act('delete_icons')">Logoları sil</button>
 <button class="admin nav danger" data-i="trash" onclick="confirmUninstall()">Tamamen kaldır</button>
 </details>
 <button class="nav" data-i="sliders" onclick="appSettings()">Ayarlar</button>
 <button class="admin nav" data-i="power" onclick="act('quit')">Çıkış</button>
</nav>
<button type="button" class="me" onclick="openAcc(this)" aria-haspopup="dialog"><span class="av"><svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg></span><span>__DISPLAY__</span></button>
</aside>
<main><div class="scroll"><header class="rail" data-i="monitor"><strong>Sanal makineler</strong><span id="total"></span></header><div id="view"></div></div>
<details id="con" open><summary>Günlük<i id="busy" class="spin" hidden></i><span class="sp"></span><button type="button" class="ghost" style="padding:2px 8px;font-size:12px" onclick="event.preventDefault();event.stopPropagation();act('clear_log')">Temizle</button></summary><div id="pbar" class="pbar" hidden><div class="pbar-meta"><span id="pbar-lbl"></span><span style="display:flex;align-items:center;gap:8px"><span id="pbar-pct"></span><button type="button" data-free class="ghost danger" style="height:22px;padding:0 8px;font-size:11px" onclick="act('stop_download')">Duraklat</button></span></div><div class="pbar-track"><div id="pbar-fill" class="pbar-fill"></div></div></div><pre id="log"></pre></details></main>
<div id="welcome-screen" hidden></div>
<dialog id="acc" aria-label="__T_TITLE__" onclick="if(event.target===this)this.close()" onclose="accReset()"><div class="fly">
<header><span class="fly-brand"><span class="mark"></span>ZeroVM</span><button type="button" class="ghost" onclick="logout()"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4H5v16h5M15 8l4 4-4 4M19 12H9"/></svg>__LOGOUT__</button></header>
<section id="acc-home">
__WEAK__<div class="who"><span class="av big"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg></span><div><strong>__DISPLAY__</strong><span>@__UNAME__</span><span class="role"><span class="r-a">__T_ADMIN__</span><span class="r-u">__T_STD__</span></span></div></div>
__ACCOUNTS__<button type="button" class="row" onclick="accView(true)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/></svg><span>__T_MANAGE__</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>
<button type="button" class="row" onclick="location.href='/signin'"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h5v16h-5M4 12h11M11 8l4 4-4 4"/></svg><span>__T_ADD__</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>
__ADMINROWS__</section>
<form id="acc-edit" class="acc" onsubmit="saveAcc(event)" hidden>
<div class="acc-top"><button type="button" class="ghost back" onclick="accReset()" aria-label="__T_BACK__" title="__T_BACK__"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button><h3>__T_TITLE__</h3></div>
<label>__T_DISPLAY__<span class="fld"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="11" r="2"/><path d="M6 16c.5-1.5 1.6-2 3-2s2.5.5 3 2M15 10h3M15 14h3"/></svg><input name="display" maxlength="40" value="__DISPLAY__"></span></label>
<label>__T_USER__<span class="fld"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M16 8v5.5a2.5 2.5 0 0 0 5 0V12a9 9 0 1 0-4 7.5"/></svg><input name="username" maxlength="32" value="__USER__" autocomplete="username"></span></label>
<label>__T_CUR__<span class="fld"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg><input name="current" type="password" autocomplete="current-password"></span></label>
<label>__T_NEW__<span class="fld"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M14 9l2 2"/></svg><input name="password" type="password" data-strong maxlength="128" autocomplete="new-password"></span></label>
<p id="accerr" role="alert"></p>
<button class="primary"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>__T_SAVE__</button>
</form>
__USERS__
</div></dialog>
<dialog id="dlg"></dialog>
__PWUI__
<script>
const T=__TOKEN__,$=i=>document.getElementById(i);
const LANG="__LANG__";
const EN_JS={"Ekran kartı bulunamadı": "No graphics card found","3D hızlandırma": "3D acceleration","Alt sürüm": "Sub-version","Kontrol ediliyor...": "Checking...","İkisi birden": "Both","Sanallaştırma Motoru": "Virtualization Engine","Docker (tüm sistemler)": "Docker (all systems)","QEMU (Docker gerekmez)": "QEMU (no Docker needed)","QEMU seçeneği BSD, Android ve doğrudan .iso bağlantılı sistemleri kurar. Windows ve macOS için Docker gerekir.": "The QEMU option installs BSD, Android and systems with a direct .iso link. Windows and macOS need Docker.","İşlem kaydı ve otomatik yedek": "Activity log and auto backup","Otomatik yedek": "Auto backup","Kapalı sistemler yedeklenir. Panel açık olmalıdır.": "Powered-off systems are backed up. The panel must be running.","Kaç saatte bir (0 = kapalı)": "Every N hours (0 = off)","Saklanacak kopya": "Copies to keep","İşlem kaydı": "Activity log","Henüz işlem kaydı yok.": "No activity yet.","Temizle": "Clear","Bilgisayarı Yeniden Başlat": "Restart Computer","Bilgisayar yeniden başlatılacak.": "The computer will be restarted.","Kurulum Dizini (isteğe bağlı)": "Install Directory (optional)","Tümü": "All","Akıcı": "Smooth","Yavaş (KVM kapalı / düşük kaynak)": "Slow (KVM off / low resources)","Kısıtlı (16 GB+ RAM & Vulkan GPU önerilir)": "Limited (16 GB+ RAM & Vulkan GPU recommended)","Genel Ayarlar": "General Settings","Varsayılan RAM (GB)": "Default RAM (GB)","Varsayılan CPU": "Default CPU","Başlangıç Web Portu": "Base Web Port","Bağımlılıkları Kontrol Et / Kur": "Check / Install Dependencies","ZeroVM Karşılama ve İlk Kurulum": "ZeroVM Welcome & First-Time Setup","Sistem Özellikleri": "System Specifications","Gerekli Programlar ve Bağımlılıklar": "Required Programs & Dependencies","Akıcı Çalışacak Sanal Makineler": "Smoothly Supported Virtual Machines","Kurulum Konumu": "Installation Directory","ZeroVM Klasörü": "ZeroVM Folder","Klasör Seç...": "Browse...","Eksikleri Kur ve Başla": "Install Missing & Start","Başla": "Start","Kurulum tamamlandığında bu ekran bir daha gösterilmez.": "Once setup completes, this screen will not be shown again.","Yenile": "Refresh","Dil": "Language","İşletim Sistemi": "Operating System","Ekran Kartı": "Graphics (GPU)","Sanallaştırma": "Virtualization","AKTİF": "ACTIVE","KAPALI": "OFF","Bilinmiyor": "Unknown","Yeni sistem": "New system","Sistem ara": "Search systems","Yedekten geri yükle": "Restore from backup","Yedek": "Backup","Yükle": "Restore","ZeroVM klasörü": "ZeroVM folder","Logoları indir": "Download logos","Logo klasörü": "Logo folder","Logoları sil": "Delete logos","Kaynak kullanımı": "Resource usage","Ortamı kur": "Set up environment","Tamamen kaldır": "Uninstall completely","Çıkış": "Exit","Günlük": "Log","Henüz sistem yok.": "No systems yet.","Eşleşen sistem yok.": "No matching systems.","Henüz sistem yok": "No systems yet","Bir işletim sistemi seçerek ilk sanal makinenizi kurun.": "Install your first virtual machine by choosing an operating system.","Çalışıyor": "Running","Duraklatıldı": "Paused","Yeniden başlıyor": "Restarting","Kapalı": "Off","Başlat": "Start","Kapat": "Shut down","Yeniden başlat": "Restart","Devam ettir": "Resume","Duraklat": "Pause","Zorla kapat": "Force shut down","Donanım": "Hardware","Ayarlar": "Settings","Bellek": "Memory","İşlemci": "Processor","Portlar": "Ports","Yönlendirme": "Forwarding","yok": "none","Not": "Note","Anlık görüntüler": "Snapshots","Görüntü al": "Take snapshot","Henüz anlık görüntü yok.": "No snapshots yet.","Geri dön": "Revert","Sil": "Delete","Dosya paylaşımı": "File sharing","Klasörü aç": "Open folder","Dosyaları buraya bırakın": "Drop files here","Dosya seç": "Choose files","İndir": "Download","Araçlar": "Tools","Klonla": "Clone","Yedek al": "Back up","Günlükleri göster": "Show logs","Depolama klasörü": "Storage folder","İmajı güncelle": "Update image","ISO temizle": "Clean up ISO","Sistemi sil": "Delete system","Vazgeç": "Cancel","Kaydet": "Save","Oluştur": "Create","Ad": "Name","Yönlendirme (2222:22)": "Forwarding (2222:22)","Paylaşım": "Sharing","Açık": "On","Platform": "Platform","Özel ISO": "Custom ISO","Sürüm": "Version","Sistem adı": "System name","ISO bağlantısı (URL)": "ISO link (URL)","Web portu": "Web port","RDP portu": "RDP port","VNC portu": "VNC port","Yedek yok": "No backups","Yedek yok.": "No backups.","Anlık görüntü adı": "Snapshot name","Klonun adı": "Name of the clone","Klon": "Clone","ZeroVM kapatıldı. Sekmeyi kapatabilirsiniz.": "ZeroVM has been shut down. You can close this tab.",
"QEMU Donanım": "QEMU Hardware",
"QEMU Donanım Türleri": "QEMU Hardware Types",
"Disk Denetleyici": "Disk Controller",
"Ekran Kartı (VGA)": "Graphics (VGA)",
"Ağ Kartı (NIC)": "Network Adapter (NIC)",
"Önyükleme (Boot)": "Boot Mode",
"Makine / Yonga Seti": "Machine / Chipset",
"CPU Türü": "CPU Type",
"USB Denetleyici": "USB Controller",
"Ses Kartı": "Sound Card",
"Ek QEMU Argümanları": "Extra QEMU Arguments",
"Diğer / Retro": "Other / Retro","Mimari": "Architecture","İndirme Paneli": "Downloads","Duraklat": "Pause","Devam Et": "Resume","Henüz bekleyen veya aktif indirme yok.": "No active or paused downloads.","İndiriliyor": "Downloading","Duraklatıldı / Yarım Kaldı": "Paused / Interrupted","Önyükleme (BIOS / UEFI)": "Boot Mode (BIOS / UEFI)","Otomatik": "Auto","İndirilen bağımlılıkları (Docker / WSL2 / QEMU) da kaldır": "Also remove installed dependencies (Docker / WSL2 / QEMU)","ZeroVM klasöründeki her şey ve tüm kullanıcı hesapları silinecek: sistemler, diskler, anlık görüntüler, paylaşılan dosyalar, yedekler, logolar ve hesaplar.": "Everything in ZeroVM and all user accounts will be deleted: systems, disks, snapshots, shared files, backups, logos, and accounts.","Gereksiz bağımlılıkları kaldır": "Remove unused dependencies","ZeroVM tamamen kaldırıldı. Bu sekmeyi kapatabilirsiniz.": "ZeroVM has been completely uninstalled. You can close this tab.",
"İşlemci": "Processor",
"Bit": "Bits",
"Linux & BSD (ARM64)": "Linux & BSD (ARM64)",
"Windows 11 (ARM64)": "Windows 11 (ARM64)",
"Akıcı (yerel ARM64 KVM)": "Smooth (native ARM64 KVM)",
"Yavaş (TCG çapraz emülasyon / KVM kapalı)": "Slow (TCG cross-emulation / KVM off)",
"Çapraz mimari emülasyonu: Seçilen mimari ana sistemden farklı olduğu için KVM olmadan (TCG) YAVAŞ çalışacaktır.": "Cross-architecture emulation: Because the selected architecture differs from the host, it will run SLOWLY without KVM (TCG).",
"Çapraz mimari (yavaş TCG modu)": "Cross-arch (slow TCG mode)",
"Ağ Erişimi": "Network Access",
"Yalnızca Localhost (127.0.0.1)": "Localhost Only (127.0.0.1)",
"Yerel Ağda Aç (LAN - Aynı modeme bağlı herkes erişebilir)": "Open on Local Network (LAN - anyone on the same router can access)",
"Yerel Ağda Aç (LAN)": "Open on Local Network (LAN)",
"Yerel Ağ": "Local Network",
"Otomatik / Varsayılan": "Auto / Default"," Devam edilsin mi?": " Continue?","için işlem yapılacak.": "will be affected.","ZeroVM klasöründeki her şey silinecek: sistemler, diskler, anlık görüntüler, paylaşılan dosyalar, yedekler ve logolar!": "Everything in the ZeroVM folder will be deleted: systems, disks, snapshots, shared files, backups and logos!","Tüm logolar silinecek (harf rozetine dönülür).": "All logos will be deleted (letter badges return).","Zorla kapatmak veri kaybettirebilir.": "Forcing a shutdown may cause data loss.","Kurulum tamamen bittiyse silin.": "Delete only if the installation has fully finished.","Sistem ve anlık görüntüleri silinecek.": "The system and its snapshots will be deleted."};
Object.assign(EN_JS,{'Varsayılan':'Default','Ekranı aç':'Open screen'});
Object.assign(EN_JS,{'Sistemler':'Systems','Sanal makineler':'Virtual machines','İlk kurulum':'Initial setup',
 'Donanımınızı kontrol edin, kurulum konumunu seçin ve gerekli bileşenleri yükleyin.':'Check your hardware, choose an installation folder and install the required components.',
 'Ayrılan işlemci':'Allocated CPU','Ayrılan bellek':'Allocated RAM','Disk kullanımı':'Disk usage'});
const t=s=>LANG==='en'&&EN_JS[s]!==undefined?EN_JS[s]:s;
const RX=[[/^(\d+) çekirdek$/,'$1 cores'],[/^([\d.]+) GB kullanılıyor, (\d+) GB ayrıldı$/,'$1 GB used, $2 GB allocated']];
function trDom(root){
 if(LANG!=='en')return;
 const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),list=[];
 while(w.nextNode())list.push(w.currentNode);
 for(const n of list){const p=n.parentNode;if(!p||['PRE','SCRIPT','STYLE','TEXTAREA'].includes(p.nodeName))continue;
  const raw=n.nodeValue,s=raw.trim();if(!s)continue;
  let r=EN_JS[s];if(r===undefined)for(const [re,to] of RX)if(re.test(s)){r=s.replace(re,to);break}
  if(r!==undefined)n.nodeValue=raw.replace(s,r)}
 root.querySelectorAll('[placeholder],[title],[aria-label]').forEach(e=>['placeholder','title','aria-label'].forEach(a=>{const v=e.getAttribute(a);if(v!==null&&EN_JS[v]!==undefined)e.setAttribute(a,EN_JS[v])}))}
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const ST={running:'Çalışıyor',paused:'Duraklatıldı',restarting:'Yeniden başlıyor'};
const P={
 search:'<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
 tool:'<path d="M21 7a6 6 0 0 1-8 6L6 20a2 2 0 0 1-3-3l7-7a6 6 0 0 1 7-8l-4 4 4 4 4-4z"/>',
 theme:'<circle cx="12" cy="12" r="9"/><path fill="currentColor" d="M12 3a9 9 0 0 0 0 18Z"/>',
 cpu:'<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3M9 9h6v6H9z"/>',
 ram:'<rect x="2" y="5" width="20" height="13" rx="2"/><path d="M6 9v4m4-4v4m4-4v4m4-4v4M6 18v2m4-2v2m4-2v2m4-2v2"/>',
 disk:'<path d="m2 14 4-10h12l4 10M6 16h.1M10 16h.1"/><rect x="2" y="12" width="20" height="8" rx="3"/>',
 play:'<polygon points="7 4 20 12 7 20 7 4"/>',stop:'<rect x="5" y="5" width="14" height="14" rx="2"/>',
 refresh:'<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',pause:'<rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/>',
 monitor:'<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
 sliders:'<circle cx="12" cy="12" r="3"/><path d="M10.3 2h3.4l.5 2.6 1.7 1 2.5-.9 1.7 3-2 1.700v2.200l2 1.700-1.700 3-2.500-.9-1.700 1-.5 2.600h-3.400l-.5-2.600-1.700-1-2.500.9-1.700-3 2-1.700V9.4l-2-1.7 1.7-3 2.500.9 1.700-1z"/>',
 floppy:'<path d="M4 4h13l3 3v13H4zM8 4v5h8V4M8 20v-6h8v6"/>',
 eject:'<path d="M12 5l7 9H5zM5 19h14"/>',
 copy:'<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
 save:'<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>',up:'<path d="M12 15V4M7 9l5-5 5 5M4 21h16"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',camera:'<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
 folder:'<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 trash:'<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',term:'<path d="M4 17l6-5-6-5M12 19h8"/>',
 chart:'<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',power:'<path d="M12 3v9M6.4 6.4a8 8 0 1 0 11.2 0"/>',
 undo:'<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',box:'<path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
 disc:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/>',drive:'<rect x="3" y="14" width="18" height="6" rx="2"/><path d="M3 14l3-9h12l3 9M7 17h.01"/>'};
const ic=n=>`<svg viewBox="0 0 24 24" aria-hidden="true">${P[n]}</svg>`;
""" + core._SCENE_JS + r"""
function logoKey(k,fam){
 const icons=S.icons||[];
 if(fam==='custom')return 'custom_'+k;
 if(icons.includes(k)&&fam!=='windows')return k;
 if(fam!=='windows')return ['macos','ios','android'].includes(fam)?fam:k;
 const version=k.replace(/^windows_?/,'').split('_')[0].replace(/^nt\d+$/,'nt').replace(/^7u$/,'7').replace(/^10l$/,'10');
 if(icons.includes('windows'+version))return 'windows'+version;
 const group={101:'classic',203:'classic',30:'classic',31:'9x',311:'9x',95:'9x',98:'9x',me:'9x',nt:'9x',2000:'9x',
  xp:'xp',2003:'xp',vista:'7',7:'7',2008:'7','2008r2':'7',8:'10',81:'10',10:'10',2012:'10','2012r2':'10',
  2016:'10',2019:'10',2022:'10',2025:'11',11:'11'}[version];
 return group?'windows'+group:'windows'
}
function fallbackLogo(key,letter){
 if(!key.startsWith('windows'))return esc(letter);
 const classic=key==='windowsclassic',flag=/^windows(7|xp|9x)$/.test(key);
 const panes=classic?'<path fill="#62b8f6" d="M1 3h7v10H1zm9 0h13v10H10zM1 15h7v6H1zm9 0h13v6H10z"/>':
 flag?['#ff663c','#83be35','#40a8ff','#ffca32'].map((color,i)=>`<path transform="translate(${i%2*10+1} ${Math.floor(i/2)*10+2})" fill="${color}" d="M2 1Q6 -1 11 1L9 10Q5 8 0 10Z"/>`).join(''):
 '<path fill="#45acff" d="M2 2h9v9H2zm11 0h9v9h-9zM2 13h9v9H2zm11 0h9v9h-9z"/>';
 return `<svg aria-hidden="true" style="width:100%;height:100%;padding:12%;fill:none;stroke:none;background:var(--surf);border-radius:inherit" viewBox="0 0 24 24">${panes}</svg>`
}
const osi=(id,name,fam,cls='',inner='')=>{
 const {k,color:c,letter:t}=osIdentity(id,name,fam),ik=logoKey(k,fam);
 const img=(S.icons||[]).includes(ik)?`<img src="/icon?key=${encodeURIComponent(ik)}&v=${S.iconv||0}" alt="" onload="this.parentNode.classList.add('has')" onerror="this.remove()">`:'';
 return `<span class="osi ${cls}" style="--c:${c}">${fallbackLogo(ik,t)}${img}${inner}</span>`};
document.querySelectorAll('[data-i]').forEach(e=>e.insertAdjacentHTML('afterbegin',ic(e.dataset.i)));
document.documentElement.lang=LANG;trDom(document.body);
async function openDownloads(){const d=document.createElement('dialog');
 const render=()=>{const list=S.downloads||[];
  const rows=list.length?list.map(x=>`<div class="item" style="padding:10px 0;align-items:flex-start;flex-direction:column;gap:6px">
   <div style="display:flex;width:100%;justify-content:space-between;align-items:center;gap:8px">
    <div><b>${esc(x.vm_name)}</b> <small class="mono" style="color:var(--mute)">(${esc(x.file)})</small></div>
    <span class="badge" style="font-size:11px">${x.active?t('İndiriliyor'):t('Duraklatıldı / Yarım Kaldı')}</span>
   </div>
   <div style="width:100%;display:flex;align-items:center;gap:10px">
    <div class="pbar-track" style="flex:1"><div class="pbar-fill" style="width:${x.total_mb>0?x.pct:20}%"></div></div>
    <small class="mono" style="color:var(--mute)">${x.total_mb>0?`${x.pct}% (${x.done_mb}/${x.total_mb} MB)`:`${x.done_mb} MB`}</small>
   </div>
   <div class="acts" style="gap:6px">
    ${x.active?`<button type="button" data-free class="danger" onclick="act('stop_download').then(()=>setTimeout(render,400))">${ic('pause')}${t('Duraklat')}</button>`
              :`<button type="button" data-free class="primary" onclick="act('resume_download',{file:'${esc(x.file)}'},'${esc(x.vm_id)}');d.close()">${ic('play')}${t('Devam Et')}</button>
                <button type="button" data-free class="ghost danger" onclick="act('delete_download',{file:'${esc(x.file)}'},'${esc(x.vm_id)}').then(()=>setTimeout(render,300))">${ic('trash')}${t('Sil')}</button>`}
   </div>
  </div>`).join(''):`<p class="empty">${t('Henüz bekleyen veya aktif indirme yok.')}</p>`;
  d.innerHTML=`<h3>${t('İndirme Paneli')}</h3><form method="dialog">${rows}<div class="bar"><button data-free>${LANG==='en'?'Close':'Kapat'}</button></div></form>`;
 };
 render();document.body.append(d);const tm=setInterval(()=>{if(d.open)render()},1000);d.onclose=()=>{clearInterval(tm);d.remove()};d.showModal()}
async function openActivity(){try{const r=await api('/api/activity'),d=document.createElement('dialog');
 d.innerHTML=`<h3>${t('Otomatik yedek')}</h3><form method="dialog"><p class="hint">${t('Kapalı sistemler yedeklenir. Panel açık olmalıdır.')}</p><label>${t('Kaç saatte bir (0 = kapalı)')}<input name="h" type="number" min="0" max="720" value="${r.auto.hours}"></label><label>${t('Saklanacak kopya')}<input name="k" type="number" min="1" max="30" value="${r.auto.keep}"></label><div class="bar"><button data-free>${LANG==='en'?'Close':'Kapat'}</button><button type="button" class="primary" data-free data-save>${t('Kaydet')}</button></div><h3 style="padding:0">${t('İşlem kaydı')}</h3><div style="max-height:40vh;overflow:auto;font-size:12px">${r.entries.map(e=>`<div>${esc(e.time)} · <b>${esc(e.action)}</b> ${esc(e.target)} · ${esc(e.status)} ${esc(e.detail||'')}</div>`).join('')||t('Henüz işlem kaydı yok.')}</div></form>`;
 document.body.append(d);d.onclose=()=>d.remove();
 d.querySelector('[data-save]').onclick=async()=>{if(await act('auto_backup',{hours:d.querySelector('[name=h]').value,keep:d.querySelector('[name=k]').value},null))d.close()};
 d.showModal()}catch(x){alert(x.message)}}
let S={vms:[],catalog:[],menu:[],backups:[]},sel=null,last='';
const ask=m=>confirm(t(m)+t(' Devam edilsin mi?'));
async function setLang(l){if(await act('set_lang',{lang:l}))location.reload()}
let ending=false;
async function api(url,opt={}){const r=await fetch(url,{...opt,headers:{'X-Token':T}});if(r.status===403&&!ending)location.reload();const j=await r.json();if(!r.ok)throw Error(j.error);return j}
async function pickHome(targetId='w-home',applyHome=true){try{const el=$(targetId);const r=await api('/api/action',{method:'POST',body:JSON.stringify({action:'pick_home',id:null,data:{current:el?.value||'',apply:applyHome}})});if(r.path&&el)el.value=r.path;if(applyHome)poll()}catch(e){alert(e.message)}}
async function act(action,data,id=sel){
 if(action==='uninstall'||action==='quit')return finishSession(action,data);
 const globalActions=['create','restore','stats','setup','save_app_settings','welcome_install','refresh_welcome','set_engine','cleanup_unused_deps','pick_home','clear_log','stop_download','reboot_pc','quit','open_backups','open_home','open_icons','fetch_icons','delete_icons','set_lang'];
 try{
  await api('/api/action',{method:'POST',body:JSON.stringify({action,id:globalActions.includes(action)?null:id,data})});
  poll();return true
 }catch(e){alert(e.message);return false}
}
""" + core._END_JS + r"""
function farewell(state,detail='',action='uninstall'){
 const en=LANG==='en';
 const [status,title,text]=action==='quit'?{
  pending:en?['In progress','Closing ZeroVM','Waiting for the dashboard to shut down.']:['İşlem sürüyor','ZeroVM kapatılıyor','Yönetim panelinin kapanması bekleniyor.'],
  done:en?['Dashboard offline','See you next time','Your virtual machines have not been deleted. You can close this tab.']:['Yönetim paneli kapalı','Tekrar görüşmek üzere','Sanal makinelerin silinmedi. Bu sekmeyi kapatabilirsin.'],
  error:en?['Check required','Shutdown could not be confirmed','Check the dashboard or terminal.']:['Kontrol gerekli','Kapanış doğrulanamadı','Yönetim panelini veya terminali kontrol et.']
 }[state]:{
  pending:en?['In progress','Removing ZeroVM','Please keep this tab open until removal finishes.']:['İşlem sürüyor','ZeroVM kaldırılıyor','İşlem tamamlanana kadar bu sekmeyi açık tutun.'],
  done:en?['Completed','ZeroVM removed','The dashboard has shut down. You can close this tab.']:['Tamamlandı','ZeroVM kaldırıldı','Yönetim paneli kapatıldı. Bu sekmeyi kapatabilirsiniz.'],
  error:en?['Check required','Removal could not be confirmed','Check the terminal and any remaining files before trying again.']:['Kontrol gerekli','Kaldırma doğrulanamadı','Tekrar denemeden önce terminali ve kalan dosyaları kontrol edin.']
 }[state];
 endCard(state,status,title,text,detail)
}
async function finishSession(action,data){
 if(ending)return;
 ending=true;clearTimeout(pollTimer);requestId++;
 farewell('pending','',action);
 try{
  const result=await api('/api/action',{method:'POST',body:JSON.stringify({action,data})});
  const ok=action==='quit'?result.ok:result.uninstalled;
  farewell(ok?'done':'error',result.error,action);
  return !!ok
 }catch(e){farewell('error',e.message,action);return false}
}
async function logout(){await fetch('/logout',{method:'POST',headers:{'X-Token':T}});location.reload()}
function openAcc(b){const d=$('acc');d.showModal();const r=b.getBoundingClientRect();d.style.left=Math.max(8,Math.min(r.left,innerWidth-d.offsetWidth-8))+'px';d.style.bottom=Math.max(8,innerHeight-r.top+8)+'px'}
function accView(edit){$('acc-home').hidden=edit;$('acc-edit').hidden=!edit;if($('acc-users'))$('acc-users').hidden=true;if(edit)$('acc-edit').display.focus()}
function usersView(){$('acc-home').hidden=true;$('acc-users').hidden=false;$('acc-users').elements.current.focus()}
async function userOp(op,user,btn){const f=$('acc-users'),msg=$('usererr');msg.textContent='';
 if(!f.elements.current.value){msg.textContent=f.dataset.need;f.elements.current.focus();return}
 if(op==='delete'&&!confirm(user+': '+f.dataset.sure))return;
 const password=op==='reset'?btn.closest('details').querySelector('input').value:'';
 try{await api('/users',{method:'POST',body:JSON.stringify({op,user,password,current:f.elements.current.value})});location.reload()}catch(x){msg.textContent=x.message}}
function accReset(){$('acc-users')?.reset();$('acc-edit').reset();$('accerr').textContent='';accView(false)}
async function switchAcc(user){try{await api('/switch',{method:'POST',body:JSON.stringify({user})});location.reload()}catch(x){alert(x.message)}}
async function saveAcc(e){e.preventDefault();try{await api('/account',{method:'POST',body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});location.reload()}catch(x){document.getElementById('accerr').textContent=x.message}}
let pollTimer,requestId=0;
async function poll(){
 if(ending)return;
 clearTimeout(pollTimer);
 const id=++requestId;
 try{
  const state=await api('/api/state');
  if(id!==requestId||!$('status'))return;
  S=state;draw();
  if(!$('status'))return;
  document.querySelector('aside').inert=false;
  $('status').hidden=true;
 }catch(e){
  if(id!==requestId||!$('status'))return;
  console.error(e);last='';
  $('status').textContent=LANG==='en'?'Could not refresh ZeroVM. Retrying…':'ZeroVM yenilenemedi. Yeniden deneniyor…';
  $('status').hidden=false;
 }
 if($('status'))pollTimer=setTimeout(poll,S.busy||(S.first_run&&(!S.welcome?.deps||!S.welcome?.specs))?600:3000)
}
function named(action,title,value){const n=prompt(t(title),value);if(n)act(action,{name:n})}
function restoreBk(){$('bk').value?act('restore',{name:$('bk').value}):alert(t('Yedek yok.'))}
const art=$('art').innerHTML;
const panelIcons={'Donanım':'cpu','Anlık görüntüler':'camera','Dosya paylaşımı':'folder','Sistem Özellikleri':'monitor','Gerekli Programlar ve Bağımlılıklar':'tool','Kurulum Konumu':'folder','Sanallaştırma Motoru':'cpu','Akıcı Çalışacak Sanal Makineler':'chart'};
const panel=(title,action,body,attrs='')=>`<section class="panel" ${attrs}><header><h3>${panelIcons[title]?ic(panelIcons[title]):''}${title}</h3>${action}</header><div class="body">${body}</div></section>`;
function metric(icon,label,value,total,unit){
 const pct=total>0?Math.min(100,Math.max(0,Number(value)/total*100)):0;
 return `<section class="metric" style="--pct:${pct}"><header>${ic(icon)}${t(label)}</header><strong>${esc(value)} ${unit}</strong><small>/ ${esc(total)} ${unit}</small>
 <svg class="ring" viewBox="0 0 52 52" aria-hidden="true"><circle cx="26" cy="26" r="22"/><circle class="value" pathLength="100" cx="26" cy="26" r="22"/></svg>
 <div class="meter"><i style="width:${pct}%"></i></div></section>`
}
function drawProg(p,prefix='pbar'){const box=$(prefix);if(!box)return;if(!p||!p.active){box.hidden=true;return}box.hidden=false;box.classList.toggle('indet',!!p.indeterminate);$(prefix+'-lbl').textContent=p.label||'';$(prefix+'-pct').textContent=p.indeterminate?p.elapsed:p.total_mb>0?`${p.pct}% (${p.done_mb} / ${p.total_mb} MB)`:`${p.done_mb} MB`;$(prefix+'-fill').style.width=(p.total_mb>0?p.pct:35)+'%'}
function updateLog(el){
 if(!el||el.textContent===S.log)return;
 const follow=el.scrollHeight-el.clientHeight-el.scrollTop<8;
 el.textContent=S.log;
 if(follow)el.scrollTop=el.scrollHeight
}
function draw(){
 draw0();
 if(S.busy){
  document.querySelectorAll('button:enabled:not([data-free])').forEach(b=>{b.dataset.busyLock='';b.disabled=true})
 }else{
  document.querySelectorAll('[data-busy-lock]').forEach(b=>{delete b.dataset.busyLock;b.disabled=false})
 }
 trDom(document.body)
}
function draw0(){
 if(S.uninstalled){farewell('done');return}
 updateLog($('log'));$('busy').hidden=!S.busy;
 drawProg(S.progress,'pbar');drawProg(S.progress,'w-pbar');
 updateLog($('w-log'));
 if($('dl-cnt')){$('dl-cnt').textContent=(S.downloads&&S.downloads.length)?`(${S.downloads.length})`:''}
 if(!S.vms.some(v=>v.id===sel))sel=S.vms[0]?.id??null;
 const key=JSON.stringify([S.app_settings?.engine,S.first_run,S.welcome,S.vms,S.backups,S.host,sel,S.icons,S.iconv]);if(key===last)return;last=key;
 document.body.classList.toggle('onboard',!!S.first_run);
 $('welcome-screen').hidden=!S.first_run;
 if(S.first_run&&S.welcome){
  const w=S.welcome,sp=w.specs||{home_dir:S.app_settings.home_dir},allOk=(w.deps||[]).every(d=>d.ok),wait=`<div class="item"><span class="spin"></span><span>${t('Kontrol ediliyor...')}</span></div>`;
  const depRows=!w.deps?wait:w.deps.map(d=>`<div class="item"><span>${esc(d.name)}</span><strong style="color:${d.ok?'#22c55e':'#ef4444'}">${d.ok?'✓':'✗'}</strong></div>`).join('');
  const recRows=w.recs.map(r=>`<div class="item"><span>${esc(r.name)}</span><small style="color:${r.ok?'#22c55e':'#f59e0b'}">${r.ok?'✓':'!'} ${esc(t(r.note))}</small></div>`).join('');
  $('welcome-screen').innerHTML=`<div class="top"><div class="brand" style="padding:0"><span class="mark"></span>ZeroVM</div><span class="sp"></span><select id="lang" aria-label="Dil / Language" onchange="setLang(this.value)"><option value="tr">Türkçe</option><option value="en">English</option></select><button class="ghost" onclick="act('refresh_welcome')">${ic('refresh')}Yenile</button></div>
  <div class="intro"><div><h2>İlk kurulum</h2><p>Donanımınızı kontrol edin, kurulum konumunu seçin ve gerekli bileşenleri yükleyin.</p></div>${art}</div>
  <div class="cols">
   ${panel('Sistem Özellikleri','',!w.specs?wait:`<dl class="kv"><dt>İşletim Sistemi</dt><dd>${esc(sp.os)}</dd><dt>İşlemci</dt><dd>${esc(sp.cpu_name)} (${sp.cpu_cores})</dd><dt>Bellek</dt><dd>${sp.ram_gb} GB</dd><dt>Ekran Kartı</dt><dd>${esc(sp.gpu_name==='Bilinmiyor'?t('Bilinmiyor'):sp.gpu_name)}</dd><dt>Sanallaştırma</dt><dd>${sp.kvm?t('AKTİF'):t('KAPALI')}</dd></dl>`)}
   ${panel('Gerekli Programlar ve Bağımlılıklar','',depRows)}
   ${panel('Akıcı Çalışacak Sanal Makineler','',w.specs?recRows:wait)}
   ${w.engine?panel('Sanallaştırma Motoru','',`<select id="w-engine" style="width:100%" onchange="act('set_engine',{engine:this.value})"><option value="docker" ${w.engine==='docker'?'selected':''}>${t('Docker (tüm sistemler)')}</option><option value="qemu" ${w.engine==='qemu'?'selected':''}>${t('QEMU (Docker gerekmez)')}</option><option value="both" ${w.engine==='both'?'selected':''}>${t('İkisi birden')}</option></select><p class="sub">${t('QEMU seçeneği BSD, Android ve doğrudan .iso bağlantılı sistemleri kurar. Windows ve macOS için Docker gerekir.')}</p>`):''}
   ${panel('Kurulum Konumu','',`<label style="display:block;margin:8px 0">ZeroVM Klasörü<div style="display:flex;gap:8px;margin-top:6px"><input id="w-home" value="${esc(sp.home_dir)}" style="flex:1;margin:0"><button type="button" onclick="pickHome()">${ic('folder')}Klasör Seç...</button></div></label><div class="bar" style="margin:12px 0 0"><button class="primary" ${w.deps?'':'disabled data-free'} onclick="act('welcome_install',{home_dir:$('w-home').value})">${ic('play')}${allOk?'Başla':'Eksikleri Kur ve Başla'}</button>${w.need_reboot?`<button class="ghost" onclick="ask('Bilgisayar yeniden başlatılacak.')&&act('reboot_pc')">${ic('refresh')}Bilgisayarı Yeniden Başlat</button>`:''}</div>`)}
  </div>
  <div id="w-pbar" class="pbar" hidden><div class="pbar-meta"><span id="w-pbar-lbl"></span><span id="w-pbar-pct"></span></div><div class="pbar-track"><div id="w-pbar-fill" class="pbar-fill"></div></div></div>
  <pre id="w-log">${esc(S.log)}</pre>`;
  drawProg(S.progress,'w-pbar');
  $('lang').value=LANG;
  return
 }
 const backup=$('bk').value;
 $('bk').innerHTML=S.backups.length?S.backups.map(b=>`<option value="${esc(b)}">${esc(b)}</option>`).join(''):'<option value="">Yedek yok</option>';
 if(S.backups.includes(backup))$('bk').value=backup;
 drawList();
 drawSelected()
}
function drawList(){
 const query=$('q').value.trim().toLowerCase();
 const shown=S.vms.filter(v=>v.name.toLowerCase().includes(query));
 $('list').innerHTML=shown.length?shown.map(v=>`<div class="vm ${v.id===sel?'on':''}" data-id="${esc(v.id)}" tabindex="0">${osi(v.id,v.name,v.family,'','<i class="dot '+esc(v.state)+'"></i>')}<div><b title="${esc(v.name)}">${esc(v.name)}</b><small><span>${ST[v.state]||'Kapalı'}</span><span>${v.cfg.ram_gb} GB${v.arch==='arm64'?' · ARM64':''}</span></small></div></div>`).join(''):`<p class="empty">${S.vms.length?'Eşleşen sistem yok.':'Henüz sistem yok.'}</p>`;
 document.querySelectorAll('.vm').forEach(d=>{
  d.setAttribute('role','button');d.setAttribute('aria-pressed',d.dataset.id===sel);
  d.onclick=()=>{sel=d.dataset.id;draw();document.querySelector('.scroll').scrollTop=0};
  d.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();d.click()}}
 });
}
let rfbModule;
class LiveMonitor extends HTMLElement{
 connectedCallback(){
  const id=this.dataset.id;
  this.innerHTML=`<a class="monitor" target="_blank" rel="noopener" href="/viewer?id=${encodeURIComponent(id)}" aria-label="${LANG==='en'?'Open live screen in new tab':'Canlı ekranı yeni sekmede aç'}">
    <span class="monitor-shell"><span class="monitor-screen"></span><span class="monitor-status" role="status"></span><i class="monitor-pointer" hidden></i></span>
    <i class="monitor-live"></i><span class="monitor-open">${ic('monitor')}</span></a>`;
  this.screen=this.querySelector('.monitor-screen');
  this.message=this.querySelector('.monitor-status');
  this.message.textContent=LANG==='en'?'Connecting…':'Bağlanıyor…';
  if(window.BroadcastChannel){
   this.channel=new BroadcastChannel('zvm-pointer-'+id);
   this.channel.onmessage=({data})=>{
    const canvas=this.screen.querySelector('canvas'),pointer=this.querySelector('.monitor-pointer');
    pointer.hidden=!canvas||!data||data.some(n=>n<0||n>1);
    if(pointer.hidden)return;
    const r=canvas.getBoundingClientRect(),box=this.screen.getBoundingClientRect();
    pointer.style.left=r.left-box.left+r.width*data[0]+'px';
    pointer.style.top=r.top-box.top+r.height*data[1]+'px'
   }
  }
  this.connect()
 }
 async connect(){
  try{
   rfbModule??=import('https://cdn.jsdelivr.net/gh/novnc/noVNC@v1.6.0/core/rfb.js');
   const {default:RFB}=await rfbModule;
   if(!this.isConnected)return;
   const url=new URL('/screen-stream',location.href);
   url.protocol=location.protocol==='https:'?'wss:':'ws:';url.searchParams.set('id',this.dataset.id);
   const rfb=this.client=new RFB(this.screen,url.href,{shared:true});
   rfb.viewOnly=true;rfb.focusOnClick=false;rfb.resizeSession=false;rfb.scaleViewport=true;rfb.qualityLevel=3;
   rfb.addEventListener('connect',()=>{
    this.message.hidden=true;this.firstElementChild.classList.add('ready')
   });
   rfb.addEventListener('disconnect',()=>{if(this.client===rfb)this.retry()})
  }catch(e){rfbModule=null;this.retry()}
 }
 retry(){
  if(!this.isConnected)return;
  this.firstElementChild.classList.remove('ready');
  this.message.hidden=false;this.message.textContent=LANG==='en'?'Reconnecting…':'Yeniden bağlanılıyor…';
  clearTimeout(this.timer);this.timer=setTimeout(()=>this.connect(),4000)
 }
 disconnectedCallback(){
  clearTimeout(this.timer);this.channel?.close();
  const old=this.client;this.client=null;old?.disconnect()
 }
}
customElements.define('live-monitor',LiveMonitor);
function drawSelected(){
 const running=S.vms.filter(vm=>vm.state==='running').length;
 $('machine-count').textContent=S.vms.length;
 $('total').innerHTML=`<i class="dot ${running?'running':''}"></i>${running} / ${S.vms.length} ${LANG==='en'?'running':'çalışıyor'}`;
 const v=S.vms.find(x=>x.id===sel),view=$('view');
 if(!v){
  document.body.style.removeProperty('--vm-color');delete view.dataset.vm;
  if(!view.querySelector('.welcome'))view.innerHTML=`<div class="welcome">${art}<h2>Henüz sistem yok</h2><p>Bir işletim sistemi seçerek ilk sanal makinenizi kurun.</p><button class="primary" onclick="newVM()">${ic('plus')}Yeni sistem</button></div>`;
  return
 }
 const c=v.cfg,b=(a,t,k='',i='')=>`<button class="${k}" onclick="act('${a}')">${i?ic(i):''}${t}</button>`,sb=(a,t,k='',i='')=>`<button class="${k}" onclick="startVM('${a}')">${i?ic(i):''}${t}</button>`;
 const snaps=v.snapshots.length?v.snapshots.map((n,i)=>`<div class="item"><span>${esc(n)}</span><span class="acts"><button class="ico" title="Geri dön" aria-label="Geri dön" onclick="snap('snap_restore',${i})">${ic('undo')}</button><button class="ico danger" title="Sil" aria-label="Sil" onclick="snap('snap_delete',${i})">${ic('trash')}</button></span></div>`).join(''):'<p class="empty">Henüz anlık görüntü yok.</p>';
 const files=v.files.map(n=>`<div class="item"><span>${esc(n)}</span><a class="btn ico" title="İndir" aria-label="İndir" href="/download?token=${T}&id=${encodeURIComponent(v.id)}&name=${encodeURIComponent(n)}">${ic('save')}</a></div>`).join('');
 view.classList.toggle('enter',view.dataset.vm!==v.id);view.dataset.vm=v.id;
 // Keep the scene mounted when polls change files, snapshots or VM state.
 if(!view.querySelector('.head'))view.innerHTML='<div class="head"><div class="identity"></div><vm-scene aria-hidden="true"></vm-scene></div>';
 const head=view.firstElementChild;
 head.querySelector('vm-scene').show(v);
 const live=v.screen&&['running','paused'].includes(v.state);
 const current=head.querySelector('live-monitor');
 if(!live||current?.dataset.id!==v.id){
  current?.remove();
  if(live){
   const monitor=document.createElement('live-monitor');monitor.dataset.id=v.id;
   monitor.style.display='contents';head.append(monitor)
  }
 }
 head.querySelector('.identity').innerHTML=`${osi(v.id,v.name,v.family,'lg')}<div>
 <div class="eyebrow"><span class="badge"><span class="dot ${esc(v.state)}"></span>${ST[v.state]||'Kapalı'}</span>${esc(v.arch||'x86_64')}</div>
 <h2>${esc(v.name)}</h2><span class="path">${esc(v.path)}</span></div>`;
 const controls=`
 <div class="bar">${sb('web',live||v.state==='running'?'Ekranı aç':'Başlat','primary',live||v.state==='running'?'monitor':'play')}${v.family==='ios'?sb('rdp','Safe Mode','','monitor'):sb('rdp',v.screen?'VNC':'RDP / VNC','','monitor')}${b('stop','Kapat','','stop')}${b('restart','Yeniden başlat','','refresh')}${v.family==='ios'?'':(v.state==='paused'?b('unpause','Devam ettir','','play'):b('pause','Duraklat','','pause'))}<span class="sp"></span>
 <button class="ghost danger" onclick="ask('Zorla kapatmak veri kaybettirebilir.')&&act('kill')">${ic('power')}Zorla kapat</button></div>
 <div class="metrics">
 ${metric('cpu','Ayrılan işlemci',c.cpu_cores,S.host.cpu,'vCPU')}
 ${metric('ram','Ayrılan bellek',c.ram_gb,S.host.ram,'GB')}
 ${metric('disk','Disk kullanımı',v.size,c.disk_gb,'GB')}
 </div>
 <div class="cols">
 ${panel('Donanım',`<button class="ghost" onclick="settings()">${ic('sliders')}Ayarlar</button>`,`<dl class="kv">
 <dt>Mimari</dt><dd>${esc(v.arch||'x86_64')}${(v.arch&&S.host?.arch&&v.arch!==S.host.arch&&!(v.arch==='i386'&&S.host.arch==='x86_64'))?` <small style="color:var(--warn)">(${t('Çapraz mimari (yavaş TCG modu)')})</small>`:''}</dd>
 <dt>QEMU Donanım</dt><dd class="mono">${esc(v.hw_summary||t('Varsayılan'))}</dd>
 <dt>Ağ Erişimi</dt><dd class="mono">${c.lan_access?`${t('Yerel Ağ')}: <code>http://${esc(S.host?.lan_ip||'127.0.0.1')}:${c.web_port}</code>`:t('Yalnızca Localhost (127.0.0.1)')}</dd>
 <dt>Portlar</dt><dd class="ports"><span>Web <code>${c.web_port}</code></span><span>RDP <code>${c.rdp_port}</code></span><span>VNC <code>${c.vnc_port}</code></span></dd>
 <dt>Yönlendirme</dt><dd class="mono">${esc(c.extra_ports||'yok')}</dd><dt>Not</dt><dd>${esc(c.notes||'yok')}</dd></dl>`)}
 ${panel('Anlık görüntüler',`<button class="ghost" onclick="named('snap_take','Anlık görüntü adı',new Date().toLocaleDateString(LANG))">${ic('camera')}Görüntü al</button>`,snaps)}
 ${panel('Dosya paylaşımı',`<button class="ghost" onclick="act('open_shared')">${ic('folder')}Klasörü aç</button>`,`${files}<div class="drop">Dosyaları buraya bırakın<br><label class="btn">${ic('up')}Dosya seç<input type="file" multiple onchange="upload(this.files)"></label></div><small class="help">${esc(v.help)}</small>`,'id="drop"')}
 </div>
 <div class="tools"><div class="lbl">Araçlar</div><div class="bar"><button onclick="named('clone','Klonun adı',t('Klon'))">${ic('copy')}Klonla</button>${b('backup','Yedek al','','save')}${b('logs','Günlükleri göster','','term')}${v.floppies?`<button onclick="named('floppy',${esc(JSON.stringify('Disket dosyası: '+v.floppies.join(', ')))},${esc(JSON.stringify(v.floppies[1]||v.floppies[0]||''))})">${ic('floppy')}Disket değiştir</button><button onclick="act('floppy',{name:''})">${ic('eject')}Disketi çıkar</button>`:''}${b('open_storage','Depolama klasörü','','drive')}${b('update','İmajı güncelle','','refresh')}<button onclick="ask('Kurulum tamamen bittiyse silin.')&&act('cleanup')">${ic('disc')}ISO temizle</button><span class="sp"></span><button class="ghost danger" onclick="ask('Sistem ve anlık görüntüleri silinecek.')&&act('delete')">${ic('trash')}Sistemi sil</button></div></div>`;
 while(head.nextSibling)head.nextSibling.remove();
 head.insertAdjacentHTML('afterend',controls);
 const d=$('drop');d.ondragover=e=>{e.preventDefault();d.classList.add('over')};d.ondragleave=()=>d.classList.remove('over');d.ondrop=e=>{e.preventDefault();d.classList.remove('over');upload(e.dataTransfer.files)};
}
function snap(a,i){const n=S.vms.find(v=>v.id===sel).snapshots[i];if(ask(`'${n}' ${t('için işlem yapılacak.')}`))act(a,{name:n})}
async function upload(files){const id=sel;for(const f of files){try{await api(`/upload?id=${encodeURIComponent(id)}&name=${encodeURIComponent(f.name)}`,{method:'POST',body:f})}catch(e){alert(e.message)}}poll()}
function form(title,fields,save,ok='Kaydet'){const d=$('dlg');d.innerHTML=`<h3>${title}</h3><form method="dialog">${fields}<div class="bar"><button class="ghost" value="no" formnovalidate>Vazgeç</button><button class="primary" value="ok">${ok}</button></div></form>`;
 trDom(d);d.returnValue='';d.onclose=()=>{if(d.returnValue==='ok')save(Object.fromEntries(new FormData(d.querySelector('form'))))};d.showModal()}
const inp=(n,t,v='')=>`<label>${t}<input name="${n}" value="${esc(v)}"></label>`,trio=(...a)=>`<div class="trio">${a.join('')}</div>`,duo=(...a)=>`<div class="duo">${a.join('')}</div>`;
function qemuHwFields(cfg={},skipBoot=false){const hw=(S.qemu_hw||[]).filter(x=>!(skipBoot&&x.key==='boot_mode'));
 const selH=(k,l,opts)=>`<label>${t(l)}<select name="${k}">${opts.map(o=>`<option value="${esc(o)}" ${(cfg[k]||'')===o?'selected':''}>${o?esc(o):t('Otomatik / Varsayılan')}</option>`).join('')}</select></label>`;
 const rows=[];for(let i=0;i<hw.length;i+=2){const a=hw[i],b=hw[i+1];rows.push(b?duo(selH(a.key,a.label,a.options),selH(b.key,b.label,b.options)):selH(a.key,a.label,a.options))}
 return `<details class="hw"><summary>${t('QEMU Donanım Türleri')}</summary>${rows.join('')}${inp('qemu_args',t('Ek QEMU Argümanları'),cfg.qemu_args||'')}</details>`;
}
function bootModeField(val=''){return `<label>${t('Önyükleme (BIOS / UEFI)')}<select name="boot_mode"><option value="" ${!val?'selected':''}>${t('Otomatik')}</option><option value="uefi" ${val==='uefi'?'selected':''}>UEFI</option><option value="legacy" ${val==='legacy'||val==='windows_legacy'?'selected':''}>BIOS (Legacy)</option></select></label>`}
function confirmUninstall(){
 form('Tamamen kaldır',
  `<p style="color:var(--bad);margin:8px 0 12px">${t('ZeroVM klasöründeki her şey ve tüm kullanıcı hesapları silinecek: sistemler, diskler, anlık görüntüler, paylaşılan dosyalar, yedekler, logolar ve hesaplar.')}</p>`+
  `<label style="display:flex;align-items:center;gap:8px;cursor:pointer;color:var(--text)"><input type="checkbox" name="remove_deps" value="1" style="width:auto;height:auto;margin:0"><span>${t('İndirilen bağımlılıkları (Docker / WSL2 / QEMU) da kaldır')}</span></label>`,
  x=>act('uninstall',{remove_deps:!!x.remove_deps}),'Tamamen kaldır');
}
function appSettings(){const st=S.app_settings||{};
 const sec=(i,tr,en,body)=>`<section class="set"><h4>${ic(i)}${LANG==='en'?en:tr}</h4>${body}</section>`;
 form('Genel Ayarlar',
  sec('sliders','Genel','General',`<label>Dil / Language<select name="lang"><option value="tr" ${LANG==='tr'?'selected':''}>Türkçe</option><option value="en" ${LANG==='en'?'selected':''}>English</option></select></label>`+
  (st.engine?`<label>${t('Sanallaştırma Motoru')}<select name="engine">${[['docker','Docker (tüm sistemler)'],['qemu','QEMU (Docker gerekmez)'],['both','İkisi birden']].map(([k,l])=>`<option value="${k}" ${st.engine===k?'selected':''}>${t(l)}</option>`).join('')}</select></label>`:''))+
  sec('folder','Depolama','Storage',`<label>ZeroVM Klasörü<div style="display:flex;gap:8px;margin-top:4px"><input id="app-home" name="home_dir" value="${esc(st.home_dir||'')}" style="flex:1;min-width:0;margin:0"><button type="button" onclick="pickHome('app-home')">${ic('folder')}Klasör Seç...</button></div></label>`)+
  sec('box','Yeni sistem varsayılanları','New system defaults',trio(inp('default_ram','Varsayılan RAM (GB)',st.default_ram||''),inp('default_cpu','Varsayılan CPU',st.default_cpu||''),inp('default_port','Başlangıç Web Portu',st.default_port||8006)))+
  sec('save','Bakım','Maintenance',`<button type="button" onclick="$('dlg').close();act('setup')">${ic('box')}Bağımlılıkları Kontrol Et / Kur</button>`),
  async x=>{const prev=LANG;if(await act('save_app_settings',x)){if(x.engine&&x.engine!==st.engine&&await act('set_engine',{engine:x.engine})){const u=st.unused_deps?.[x.engine];if(u&&confirm((LANG==='en'?`Remove unused ${u} dependencies?`:`Artık gerekmeyen ${u} bağımlılıkları da kaldırılsın mı?`)))await act('cleanup_unused_deps',{engine:x.engine});await act('setup')}if(x.lang!==prev)location.reload()}});
}
function settings(){const v=S.vms.find(x=>x.id===sel),c=v.cfg,isQemu=v.is_qemu;form('Ayarlar',inp('label','Ad',v.name)+inp('notes','Not',c.notes||'')+trio(inp('ram_gb','RAM (GB)',c.ram_gb),inp('cpu_cores','CPU',c.cpu_cores),inp('disk_gb','Disk (GB)',c.disk_gb))+trio(inp('web_port','Web portu',c.web_port),inp('rdp_port','RDP portu',c.rdp_port),inp('vnc_port','VNC portu',c.vnc_port))+inp('extra_ports','Yönlendirme (2222:22)',c.extra_ports||'')+`<label>Paylaşım<select name="shared"><option value="1">Açık</option><option value="" ${c.shared===false?'selected':''}>Kapalı</option></select></label>`+`<label>${t('3D hızlandırma')}<select name="gpu3d" ${v.gpu3d?.ok?'':'disabled'}><option value="">${t('Kapalı')}</option><option value="1" ${v.gpu3d?.ok&&c.gpu3d?'selected':''}>${t('Açık')}</option></select></label>`+`<label>GPU Passthrough<select name="gpu_pci"><option value="">${t('Kapalı')}</option>${(S.gpus||[]).map(g=>`<option value="${esc(g.addr)}" ${c.gpu_pci===g.addr?'selected':''}>${esc(g.label)}</option>`).join('')}</select></label>`+(v.gpu?.ok&&(S.gpus||[]).length?'':`<div style="font-size:12px;opacity:.7;margin:6px 0 0;line-height:1.5">${esc(v.gpu?.reason||t('Ekran kartı bulunamadı'))}</div>`)+(v.gpu3d?.ok?'':`<div style="font-size:12px;opacity:.7;margin:6px 0 0;line-height:1.5">${esc(v.gpu3d?.reason||'')}</div>`)+(isQemu?bootModeField(c.boot_mode||''):'')+qemuHwFields(c,isQemu),x=>act('settings',{...x,shared:!!x.shared,...('gpu3d' in x?{gpu3d:!!x.gpu3d}:{})}))}
function startVM(action){const v=S.vms.find(x=>x.id===sel);
 if(v?.localOnly&&['running','paused'].includes(v.state)){
  alert(LANG==='en'?'This VM is local only. Use the host browser or start it with LAN access.':'Bu makine yalnızca yerel erişime açık. Sunucunun tarayıcısını kullanın veya makineyi LAN erişimiyle başlatın.');return
 }
 if(action==='web'&&v?.screen&&['running','paused'].includes(v.state)){
  window.open('/viewer?id='+encodeURIComponent(v.id),'_blank','noopener');return
 }
 if(!v||v.family==='ios'||v.state==='running'){act(action);return}
 form('Ağ Erişimi',`<label>Ağ Erişimi<select name="net_mode"><option value="localhost" ${!v.cfg?.lan_access?'selected':''}>${t('Yalnızca Localhost (127.0.0.1)')}</option><option value="lan" ${v.cfg?.lan_access?'selected':''}>${t('Yerel Ağda Aç (LAN - Aynı modeme bağlı herkes erişebilir)')}</option></select></label>`,
 x=>act(action,{lan_access:x.net_mode==='lan'}),'Başlat')}
function newVM(){const F={macos:'macOS',windows:'Windows',linux:'Linux',bsd:'BSD',android:'Android',ios:'iOS',other:t('Diğer / Retro')};
 const st=S.app_settings||{};
 const AR={x8632:'i386',x8664:'x86_64',arm32:'arm32',arm64:'arm64'};
 const fams=Object.entries(F).filter(([k])=>S.catalog.some(i=>i.family===k));
 const grp=(k,a)=>S.menu.filter(g=>g.family===k&&(a==='all'?[AR[cpu.value+'64'],AR[cpu.value+'32']].includes(g.arch):g.arch===a));
 const opts=(k,a)=>{const list=grp(k,a),seen=new Set(list.filter(g=>g.arch===AR[cpu.value+'64']).map(g=>g.name));return list.map(g=>{const dup=a==='all'&&g.arch!==AR[cpu.value+'64']&&seen.has(g.name);return `<option value="${esc(g.arch+'|'+g.name)}">${esc(dup?g.name+' (32-bit)':g.name)}</option>`}).join('')};
 form('Yeni sistem',duo(`<label>Platform<select name="family">${fams.map(([k,t])=>`<option value="${k}">${t}</option>`).join('')}<option value="custom">Özel ISO</option></select></label>`,duo(`<label>İşlemci<select name="cpu"><option value="x86">x86</option><option value="arm" ${S.host?.arch==='arm64'?'selected':''}>ARM</option></select></label>`,`<label>Bit<select name="bits"><option value="all" selected>${t('Tümü')}</option><option value="64">64-bit</option><option value="32">32-bit</option></select></label>`))+`
 <div id="nv-arch-warn" hidden style="margin:6px 0 8px;padding:8px 10px;border-radius:8px;background:rgba(245,158,11,.14);border:1px solid rgba(245,158,11,.4);color:#f59e0b;font-size:12px"></div>
 <div id="nv-std"><label>Sürüm<div class="pick"><span id="nv-ic"></span><select name="os"></select></div></label><label id="nv-var" hidden>${t('Alt sürüm')}<select name="variant"></select></label></div>
 <label id="nv-eng" hidden>${t('Sanallaştırma Motoru')}<select name="vm_engine"><option value="qemu">QEMU</option><option value="docker">Docker</option></select></label>
 <div id="nv-boot">${bootModeField('')}</div>
 <div id="nv-custom" hidden>${inp('name','Sistem adı')+inp('url','ISO bağlantısı (URL)')}</div>`+
 `<label>Kurulum Dizini (isteğe bağlı)<div style="display:flex;gap:8px;margin-top:4px"><input id="nv-dir" name="storage_dir" placeholder="Varsayılan" style="flex:1;margin:0"><button type="button" onclick="pickHome('nv-dir',false)">${ic('folder')}Klasör Seç...</button></div></label>`+
 trio(inp('ram_gb','RAM (GB)',st.default_ram||Math.max(2,Math.min(8,S.host.ram>>1))),inp('cpu_cores','CPU',st.default_cpu||Math.max(1,Math.min(4,S.host.cpu>>1))),inp('disk_gb','Disk (GB)',64))+qemuHwFields({},true),
 x=>{const [key,variant]=(x.variant||'|').split('|');const item=S.catalog.find(c=>c.key===key);return act('create',{...x,arch:x.family==='custom'?(x.bits==='all'?AR[x.cpu+'64']:AR[x.cpu+x.bits]):(item?.arch||AR[x.cpu+'64']),os:x.family==='custom'?'custom':key,variant:x.family==='custom'?'':variant})},'Oluştur');
 const d=$('dlg'),fam=d.querySelector('[name=family]'),cpu=d.querySelector('[name=cpu]'),bits=d.querySelector('[name=bits]'),os=d.querySelector('[name=os]'),disk=d.querySelector('[name=disk_gb]');
 const ram=d.querySelector('[name=ram_gb]'),cores=d.querySelector('[name=cpu_cores]'),ram0=ram.value,cores0=cores.value;
 const limit=i=>{ram.value=i&&i.max_ram?Math.min(ram0,i.max_ram):ram0;cores.value=i&&i.max_cpu?Math.min(cores0,i.max_cpu):cores0};
 const picked=()=>(d.querySelector('[name=variant]').value||'|').split('|');
 const sync=()=>{const [ga,...gn]=os.value.split('|');const gname=gn.join('|');const list=grp(fam.value,arch()).find(g=>g.arch===ga&&g.name===gname)?.entries||[];d.querySelector('[name=variant]').innerHTML=list.map(e=>`<option value="${esc(e.key+'|'+e.variant)}">${esc(e.label)}</option>`).join('');$('nv-var').hidden=list.length<2;pick()};
 const pick=()=>{const i=S.catalog.find(c=>c.key===picked()[0]);let h=$('nv-hint');if(!h){h=document.createElement('p');h.className='hint';h.id='nv-hint';$('nv-std').append(h)}h.textContent=i?.hint||'';if(i){limit(i);disk.value=i.disk;$('nv-ic').innerHTML=osi(i.id,i.name,i.family);engine();for(const k of ['disk_type','vga','boot_mode']){const el=d.querySelector(`[name=${k}]`);if(el)el.value=i[k]||''}}};
 const arch=()=>bits.value==='all'?'all':AR[cpu.value+bits.value];
 const eng=d.querySelector('[name=vm_engine]');
 const syncBoot=()=>{const bm=$('nv-boot');if(bm)bm.hidden=!(eng.value==='qemu'||(st.engine==='qemu'));};
 const engine=()=>{const [key,variant]=picked(),i=S.catalog.find(c=>c.key===key),ok=fam.value==='custom'||!!i?.qemu||!!variant;$('nv-eng').hidden=st.engine!=='both';eng.options[0].disabled=!ok;eng.value=ok?'qemu':'docker';syncBoot()};
 eng.onchange=syncBoot;
 const refreshList=()=>{const c=fam.value==='custom';$('nv-std').hidden=c;$('nv-custom').hidden=!c;
  const has=a=>c||S.catalog.some(i=>i.family===fam.value&&(i.arch||'x86_64')===a);
  [...cpu.options].forEach(o=>o.disabled=!has(AR[o.value+'32'])&&!has(AR[o.value+'64']));
  if(cpu.selectedOptions[0]?.disabled)cpu.value=[...cpu.options].find(o=>!o.disabled)?.value||'x86';
  [...bits.options].forEach(o=>{if(o.value==='all'){o.disabled=c||!has(AR[cpu.value+'32'])||!has(AR[cpu.value+'64'])}else{o.disabled=!has(AR[cpu.value+o.value])}});
  if(bits.selectedOptions[0]?.disabled)bits.value=[...bits.options].find(o=>!o.disabled)?.value||'64';
  const effArch=arch()==='all'?AR[cpu.value+'64']:arch();
  const aw=$('nv-arch-warn'),ha=S.host?.arch||'x86_64',cross=effArch!==ha&&!(effArch==='i386'&&ha==='x86_64');aw.hidden=!cross;if(cross)aw.textContent='⚠️ '+t('Çapraz mimari emülasyonu: Seçilen mimari ana sistemden farklı olduğu için KVM olmadan (TCG) YAVAŞ çalışacaktır.');
  if(c){engine();limit({max_ram:{i386:4,arm32:2}[effArch]});for(const k of ['disk_type','vga','boot_mode']){const el=d.querySelector(`[name=${k}]`);if(el)el.value=''}return}
  os.innerHTML=opts(fam.value,arch());sync()};
 fam.onchange=refreshList;cpu.onchange=refreshList;bits.onchange=refreshList;os.onchange=sync;d.querySelector('[name=variant]').onchange=pick;refreshList()}
poll();
</script>
<script>
/* tema + yerleşim; port her açılışta değiştiği için seçimler çerezde saklanır */
(()=>{const en='__LANG__'==='en',T=(a,b)=>en?b:a,root=document.documentElement,view=document.getElementById('view');
const defaults=()=>({theme:'',scene:'os',motion:'full',side:'left',dock:'top',log:'bottom',cols:'auto',order:[]});
let P=defaults();
try{const c=document.cookie.match(/(?:^|; )zvui=([^;]*)/);if(c)Object.assign(P,JSON.parse(decodeURIComponent(c[1])))}catch(e){}
const panels=()=>[...view.querySelectorAll('.cols .panel')],name=p=>p.querySelector('h3')?.textContent||'';
const order=()=>{
 view.querySelector('.cols')?.classList.toggle('reordered',P.order.length>0);
 panels().forEach(p=>{const i=P.order.indexOf(name(p));p.style.order=i<0?99:i})
};
const apply=()=>{P.theme?root.dataset.theme=P.theme:delete root.dataset.theme;for(const k of ['scene','motion','side','dock','log','cols'])root.dataset[k]=P[k];order();
const vm=S.vms.find(v=>v.id===sel);
if(vm)view.querySelector('vm-scene')?.show(vm);
document.cookie='zvui='+encodeURIComponent(JSON.stringify({...P,lang:LANG}))+';max-age=31536000;path=/;SameSite=Strict'};
const themes=[['',T('Otomatik','Auto'),'#3977ef'],['oled',T('Siyah','Black'),'#777'],['synth','Synthwave','#ff6ad5'],['forest',T('Orman','Forest'),'#86efac'],['sunset',T('Gün batımı','Sunset'),'#fdba74'],['light',T('Açık','Light'),'#4f46e5']];
const groups=[['theme',T('Tema','Theme'),themes],['side',T('Kenar çubuğu','Sidebar'),[['left',T('Solda','Left')],['right',T('Sağda','Right')]]],['dock',T('Düğme çubuğu','Action bar'),[['top',T('Üstte','Top')],['bottom',T('Altta','Bottom')]]],['log',T('Günlük','Log'),[['bottom',T('Altta','Bottom')],['right',T('Sağda','Right')],['off',T('Gizli','Hidden')]]],['cols',T('Panel sütunu','Panel columns'),[['auto',T('Otomatik','Auto')],['1','1'],['3','3']]]];
groups.splice(1,0,
 ['scene',T('Sahne','Scene'),[['os',T('İşletim sistemi','Operating system')],['landscape',T('Manzara','Landscape')]]],
 ['motion',T('Hareket','Motion'),[['full',T('Gösterişli','Vivid')],['balanced',T('Dengeli','Balanced')],['off',T('Kapalı','Off')]]]);
const d=document.createElement('dialog');document.body.append(d);
const el=(tag,text,parent,cls)=>{const e=document.createElement(tag);if(text)e.textContent=text;if(cls)e.className=cls;parent.append(e);return e};
const render=()=>{d.textContent='';el('h3',T('Görünüm','Appearance'),d);const f=el('form','',d);f.method='dialog';
for(const [k,label,opts] of groups){
 el('label',label,f);const row=el('div','',f,'sw');
 row.setAttribute('role','group');row.setAttribute('aria-label',label);
 for(const [v,text,color] of opts){
  const b=el('button',text,row);b.type='button';b.setAttribute('aria-pressed',P[k]===v);
  if(color)el('i','',b).style.background=color;
  b.onclick=()=>{P[k]=v;apply();for(const item of row.children)item.setAttribute('aria-pressed',item===b)}
 }
}
const names=panels().map(name).sort((a,b)=>(P.order.indexOf(a)+1||99)-(P.order.indexOf(b)+1||99));
if(names.length)el('label',T('Panel sırası','Panel order'),f);
names.forEach((n,i)=>{const row=el('div','',f,'ord');el('span',n,row);for(const [sym,step] of [['↑',-1],['↓',1]]){const b=el('button',sym,row);b.type='button';b.disabled=!names[i+step];b.onclick=()=>{[names[i],names[i+step]]=[names[i+step],names[i]];P.order=names;apply();render()}}});
const bar=el('div','',f,'bar');const reset=el('button',T('Sıfırla','Reset'),bar);reset.type='button';reset.onclick=()=>{P=defaults();apply();render();d.querySelector('button').focus()};el('button',T('Tamam','Done'),bar,'primary')};
const c=el('button','',document.querySelector('.rail'),'ico');c.innerHTML=ic('theme');c.id='custom';c.title=c.ariaLabel=T('Görünüm','Appearance');c.onclick=()=>{document.body.classList.remove('open');render();d.showModal()};
const m=el('button','☰',document.body,'ico');m.id='menu';m.dataset.free='';m.ariaLabel=T('Menü','Menu');
document.addEventListener('click',e=>{if(e.target===m)document.body.classList.toggle('open');else if(e.target.closest('.vm')||!e.target.closest('aside,dialog'))document.body.classList.remove('open')},true);
new MutationObserver(order).observe(view,{childList:true});apply()})();
</script>
<script>
/* canlı kaynak izleme */
(()=>{const en='__LANG__'==='en',L=(a,b)=>en?b:a,d=document.createElement('dialog'),hist={};let timer;document.body.append(d);
const add=(tag,text,parent,cls)=>{const e=document.createElement(tag);e.textContent=text||'';if(cls)e.className=cls;parent.append(e);return e};
const block=(box,label,value,pct)=>{const b=add('div','',box,'res'+(pct>90?' warn':''));const p=add('p','',b);add('span',label,p);add('span',value,p);add('i','',add('div','',b,'meter')).style.cssText='animation:none;width:'+Math.min(100,pct)+'%';return b};
const spark=(b,a)=>{const n='http://www.w3.org/2000/svg',v=document.createElementNS(n,'svg'),l=document.createElementNS(n,'polyline');v.setAttribute('class','spark');v.setAttribute('viewBox','0 0 290 40');v.setAttribute('preserveAspectRatio','none');l.setAttribute('points',a.map((y,i)=>i*10+','+(38-Math.min(100,y)*.36)).join(' '));v.append(l);b.append(v)};
const tick=async()=>{let x;try{x=await api('/api/stats')}catch(e){x=null}if(!d.open)return;
const box=d.querySelector('.live');box.textContent='';
if(!x)add('p',L('Veri alınamadı. ZeroVM çalışıyor mu kontrol edin.','No data. Check that ZeroVM is running.'),box);
else{const running=S.vms.filter(v=>v.state==='running'),alloc=running.reduce((t,v)=>t+(+v.cfg.ram_gb||0),0);
block(box,L('Ayrılan RAM','Allocated RAM'),alloc+' / '+Math.round(x.ram)+' GB',alloc/x.ram*100);
block(box,L('Veri diski','Data disk'),Math.round(x.disk_used)+' / '+Math.round(x.disk_total)+' GB',x.disk_used/x.disk_total*100);
if(!x.ok)add('p',L('Docker istatistikleri okunamadı.','Could not read Docker stats.'),box,'res');
else if(!x.rows.length)add('p',L('Çalışan konteyner yok.','No running containers.'),box,'res');
for(const r of x.rows){const h=hist[r.name]=[...(hist[r.name]||[]),r.cpu].slice(-30);spark(block(box,r.name+' ('+r.mem+')','CPU '+r.cpu.toFixed(0)+'%',r.cpu),h)}}
timer=setTimeout(tick,3000)};
const open=()=>{if(d.open)return;d.textContent='';add('h3',L('Kaynak izleme','Resource monitor'),d);const f=add('form','',d);f.method='dialog';add('div',L('Yükleniyor...','Loading...'),f,'live res');add('button',L('Kapat','Close'),add('div','',f,'bar'),'primary');d.showModal();clearTimeout(timer);tick()};
d.addEventListener('close',()=>clearTimeout(timer));
const old=document.getElementById('res-btn');if(old){old.onclick=open}
/* kısayollar: / ara, N yeni sistem, K kaynaklar */
document.addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey||document.querySelector('dialog[open]')||document.body.classList.contains('onboard')||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return;
if(!S.host||document.body.classList.contains('bye'))return;
const k=e.key.toLowerCase();
if(k==='/'){
 e.preventDefault();
 if(matchMedia('(max-width:760px)').matches)document.body.classList.add('open');
 $('q').focus()
}else if(k==='n'&&!S.busy){e.preventDefault();newVM()}
else if(k==='k'&&!document.body.classList.contains('user')){e.preventDefault();open()}
else if(k==='escape')document.body.classList.remove('open')
})})();
</script>



</html>"""


def _load_or_create_web_token():
    env_tok = os.environ.get("ZEROVM_WEB_TOKEN", "").strip()
    if env_tok:
        return env_tok
    saved = {}
    try:
        with open(core.SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                saved = data
    except (OSError, ValueError):
        pass
    tok = str(saved.get("web_token") or "").strip()
    if tok:
        return tok
    tok = secrets.token_urlsafe(24)
    saved["web_token"] = tok
    try:
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(saved, f, indent=4)
    except OSError:
        pass
    return tok


TOKEN = ""
BIND_HOST = "127.0.0.1"


LOCK = threading.Lock()


BUSY = {}              # hesap -> özel (tüm sistemi etkileyen) iş mi
DOCKER_LOCK = threading.Lock()
RESERVED = {}          # kurulmakta olan sistemlerin ayrılan portları
CREATE_LOCK = threading.Lock()


LOG = []               # (hesap, metin); boş hesap = herkese açık
WHO = threading.local()


class LogWriter:
    def write(self, text):
        user = getattr(WHO, "user", "") or ""
        if "[!]" in text:
            WHO.warned = core.ACTOR.warned = True
        LOG.append((user, text))
        mine = [i for i, entry in enumerate(LOG) if entry[0] == user]
        if len(mine) > 600:  # bir hesabın çıktısı başkasınınkini silmez
            del LOG[mine[0]]

    def flush(self):
        pass


def docker_cmd():
    cmd = get_docker_cmd()
    return ["sudo", "-n", "docker"] if cmd[0] == "sudo" else cmd


def has_kvm():
    if os.name == "nt":
        return check_windows_kvm()
    if sys.platform == "darwin":
        return check_docker_kvm()
    return os.path.exists("/dev/kvm")


def job_blocked(user, exclusive=False):
    return user in BUSY or any(BUSY.values()) or (exclusive and bool(BUSY))


def locked_docker(docker):
    with DOCKER_LOCK:
        return ensure_docker(docker)


def move_live(user, new_name=""):
    """Silinen hesabın canlı günlüğü atılır, adı değişeninki yeni ada taşınır."""
    LOG[:] = [(new_name if u == user else u, t) for u, t in LOG if u != user or new_name]
    core._PROGRESS_BY_USER.pop(user, None)


def run_job(func, exclusive=False, user=None, label=""):
    """Her hesap kendi uzun işlemini yürütür; yalnızca kurulum/kaldırma herkesi bekletir."""
    user = (getattr(WHO, "user", "") or "") if user is None else user
    with LOCK:
        if job_blocked(user, exclusive):
            raise ValueError(tr('Başka bir işlem sürüyor.'))
        BUSY[user] = exclusive

    def work():
        WHO.user = core.ACTOR.user = user
        WHO.warned = False
        status = "hata"
        try:
            result = func()
            status = "başarısız" if result is False else "uyarı" if WHO.warned else "bitti"
        except Exception as e:
            print("\n" + tr('[!] Hata: {}').format(e))
        finally:
            if label:
                core.record(label, status=status, user=user)
            with LOCK:
                BUSY.pop(user, None)

    threading.Thread(target=work, daemon=True).start()


def auto_backup_loop():
    tried = {}
    while True:
        time.sleep(300)
        try:
            users = list_users()
        except RuntimeError as e:
            print(f"[!] {e}")
            continue
        for user in users:
            try:
                if job_blocked(user) or not get_auto_backup(user)["hours"]:
                    continue
                docker = docker_cmd()
                vms = [v for v in due_backups(docker, user) if time.time() - tried.get(get_vm_id(v), 0) > 3600]
                if vms:
                    tried.update({get_vm_id(v): time.time() for v in vms})
                    run_job(lambda u=user, d=docker, x=vms: run_auto_backups(d, u, x), user=user, label="auto_backup_run")
            except Exception as e:
                record("auto_backup", "", "hata", user, e)


def find_vm(vm_id):
    for vm in get_installed_vms(*get_host_specs()):
        if get_vm_id(vm) == vm_id:
            return vm
    raise ValueError(tr('Sistem bulunamadı.'))


def screen_capable(vm):
    return not (is_ios_vm(vm) or is_arm32(vm)) and (
        is_host_qemu_vm(vm) or native_vm_state(vm) == "running" or is_wsl_qemu_vm(vm))


def screen_vm(vm_id, user, remote=False):
    if not vm_id or not user or owner_of(vm_id) != user:
        raise ValueError(tr('Yetkisiz. Programın açtığı adresi kullanın.'))
    vm = find_vm(vm_id)
    if remote and not vm["config"].get("lan_access"):
        raise ValueError("LAN access is disabled" if get_lang() == "en" else "LAN erişimi kapalı")
    if not screen_capable(vm) or vm_state(docker_cmd(), vm) not in ("running", "paused"):
        raise ValueError(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
    return vm


@functools.lru_cache(maxsize=512)
def _valid_icon(path, modified, size):
    if size == 0:
        return False
    if not path.lower().endswith(".svg"):
        return True
    try:
        with open(path, "rb") as f:
            data = f.read()
        # Old downloads used Tux, CasaOS or Ubuntu for unrelated products.
        key = os.path.splitext(os.path.basename(path))[0].lower()
        legacy = {"5c3b1603cef13032": ("antix", "bodhi", "clonezilla", "crux", "gparted", "lfs",
                                      "q4os", "sourcemage", "sysrescue", "tinycore"),
                  "a0930c2dc07ae178": ("zima",),
                  "05908333dce000b0": ("ubuntu_budgie", "ubuntu_cinnamon", "ubuntu_studio")}
        if key in legacy.get(hashlib.sha256(data).hexdigest()[:16], ()):
            return False
        return ET.fromstring(data).tag.split("}")[-1] == "svg"
    except (OSError, ET.ParseError, LookupError, ValueError):
        return False


def list_icons():
    """{anahtar: değişiklik zamanı} ; dosya adı (uzantısız) anahtardır: windows, macos, ubuntu, debian..."""
    found = {}
    try:
        for n in os.listdir(core.ICON_ROOT):
            stem, ext = os.path.splitext(n)
            path = os.path.join(core.ICON_ROOT, n)
            if ext.lower() in ICON_EXTS and re.fullmatch(r"[a-z0-9_-]+", stem.lower()) \
                    and os.path.isfile(path) and not os.path.islink(path):
                stat = os.stat(path)
                if _valid_icon(path, stat.st_mtime_ns, stat.st_size):
                    found.setdefault(stem.lower(), int(stat.st_mtime))
    except OSError:
        pass
    return found


def find_icon(key):
    if not re.fullmatch(r"[a-z0-9_-]+", key or ""):
        return None
    for n in os.listdir(core.ICON_ROOT) if os.path.isdir(core.ICON_ROOT) else []:
        stem, ext = os.path.splitext(n)
        path = os.path.join(core.ICON_ROOT, n)
        if stem.lower() == key and ext.lower() in ICON_EXTS and os.path.isfile(path) and not os.path.islink(path):
            stat = os.stat(path)
            if _valid_icon(path, stat.st_mtime_ns, stat.st_size):
                return path
    return None


_SI = "https://cdn.simpleicons.org/"


_FA = "https://cdn.jsdelivr.net/npm/@fortawesome/fontawesome-free/svgs/brands/"


_DEV = "https://cdn.jsdelivr.net/gh/devicons/devicon/icons/"


ICON_SOURCES = {
    "macos": [_SI + "apple", _FA + "apple.svg"],
    "ios": [_SI + "ios", _SI + "apple", _FA + "apple.svg"],
    "android": [_SI + "android", _FA + "android.svg"],
    "windows": [_DEV + "windows11/windows11-original.svg", _DEV + "windows8/windows8-original.svg",
                _FA + "windows.svg", _SI + "windows11", _SI + "windows"],
    "ubuntu": [_SI + "ubuntu"], "ubuntus": [_SI + "ubuntu"], "kubuntu": [_SI + "kubuntu"], "xubuntu": [_SI + "xubuntu"],
    "mint": [_SI + "linuxmint"], "zorin": [_SI + "zorin", _SI + "zorinos"], "debian": [_SI + "debian"],
    "fedora": [_SI + "fedora"], "arch": [_SI + "archlinux"], "cachy": [_SI + "cachyos"], "manjaro": [_SI + "manjaro"],
    "gentoo": [_SI + "gentoo"], "nixos": [_SI + "nixos"], "kali": [_SI + "kalilinux"], "tails": [_SI + "tails"],
    "suse": [_SI + "opensuse"], "mx": [_SI + "mxlinux"], "alma": [_SI + "almalinux"], "rocky": [_SI + "rockylinux"],
    "centos": [_SI + "centos"], "slack": [_SI + "slackware"], "alpine": [_SI + "alpinelinux"],
    "zima": [_SI + "zimaos"],
    "freebsd": [_SI + "freebsd"], "openbsd": [_SI + "openbsd"],
    "netbsd": [_SI + "netbsd"], "endeavouros": [_SI + "endeavouros"], "popos": [_SI + "popos"],
    "void": [_SI + "voidlinux"], "solus": [_SI + "solus"], "parrot": [_SI + "parrotsecurity"],
    "reactos": [_SI + "reactos"], "opnsense": [_SI + "opnsense"],
}



_FL = "https://cdn.jsdelivr.net/npm/font-logos@1.4.0/vectors/"
ICON_SOURCES.update({
    "lubuntu": [_SI + "lubuntu"], "ubuntu_mate": [_SI + "ubuntumate"], "ubuntu_budgie": [_FL + "ubuntu-budgie.svg"],
    "ubuntu_studio": [_FL + "ubuntu-studio.svg"], "ubuntu_cinnamon": [_FL + "ubuntu-cinnamon.svg"], "lmde": [_SI + "linuxmint"],
    "garuda": [_SI + "garudalinux"], "devuan": [_SI + "devuan", _FL + "devuan.svg"], "void_i686": [_SI + "voidlinux"],
    "puppy": [_FL + "puppy.svg"], "mageia": [_FL + "mageia.svg"],
    "haiku": ["https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/svg/haiku.svg"],
    **{k: [_FL + k + ".svg"] for k in ("tinycore", "bodhi", "q4os", "gparted", "clonezilla", "antix",
                                                     "sysrescue", "crux", "sourcemage", "lfs")},
})

_WP = "https://en.wikipedia.org/wiki/Special:FilePath/"
ICON_SOURCES.update({
    "windows11": [_DEV + "windows11/windows11-original.svg", _SI + "windows11"],
    "windows10": [_DEV + "windows8/windows8-original.svg"],
    "windows7": [_WP + "Windows_logo_-_2006.svg"],
    "windowsxp": ["https://commons.wikimedia.org/wiki/Special:FilePath/Unofficial_Windows_logo_variant_-_2002%E2%80%932012_(Multicolored).svg", "https://commons.wikimedia.org/wiki/Special:FilePath/Unofficial_fan_made_Windows_XP_logo_variant.svg", "https://commons.wikimedia.org/wiki/Special:FilePath/Own_windows_logo_xp.svg"],
    "windows9x": [_WP + "Windows_Logo_(1992-2001).svg"],
    "openindiana": [_FL + "illumos.svg"],
})

ICON_FILL = {"windows": "0078d4", "windows11": "0078d4", "windows10": "0078d4"}   # rengi olmayan (tek renkli) logolara verilir


ICON_NEUTRAL = "9aa3b0"             # koyu renkler koyu temada görünmez; bunun yerine açık gri


def _prepare_svg(data, key):
    if b"<svg" not in data[:2000]:
        raise ValueError("SVG değil")
    try:
        if ET.fromstring(data).tag.split("}")[-1] != "svg":
            raise ValueError("SVG değil")
    except (ET.ParseError, LookupError) as exc:
        raise ValueError("SVG değil") from exc
    if b"fill=" not in data:  # renksiz logo: siyah çizilirdi
        fill = ICON_FILL.get(key, ICON_NEUTRAL).encode()
        data = data.replace(b"<svg", b'<svg fill="#' + fill + b'"', 1)

    def lighten(m):
        r, g, b = (int(m[1][i:i + 2], 16) for i in (0, 2, 4))
        return b'fill="#' + ICON_NEUTRAL.encode() + b'"' if 0.299 * r + 0.587 * g + 0.114 * b < 70 else m[0]
    return re.sub(rb'fill="#([0-9a-fA-F]{6})"', lighten, data)


def fetch_icons():
    """Eksik logoları indirir; var olanlara dokunmaz."""
    os.makedirs(core.ICON_ROOT, exist_ok=True)
    have, ok, missing = list_icons(), 0, []
    print(tr('[*] Logolar indiriliyor...'))
    for key, urls in ICON_SOURCES.items():
        if key in have or os.path.lexists(os.path.join(core.ICON_ROOT, key + ".svg")):
            continue
        for url in urls:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "ZeroVM"})
                with _urlopen(req, timeout=15) as r:
                    data = _prepare_svg(r.read(300_000), key)
                with open(os.path.join(core.ICON_ROOT, key + ".svg"), "wb") as f:
                    f.write(data)
                ok += 1
                break
            except (OSError, ValueError, http.client.HTTPException):
                continue
        else:
            missing.append(key)
    print(tr('[+] {} logo indirildi.').format(ok) + (tr(' Bulunamayanlar (harf rozeti kalır): {}').format(', '.join(missing)) if missing else ""))
    if missing and ok == 0:
        print(tr('[i] Hiç logo inmediyse internet bağlantısını kontrol edin.'))


def delete_icons():
    count = len(list_icons())
    remove_tree(core.ICON_ROOT)
    print(tr('[+] {} logo silindi.').format(count) if not os.path.lexists(core.ICON_ROOT) else tr('[!] Logo klasörü silinemedi.'))


_WELCOME_CACHE = {}
_SETUP = {}


def welcome_data(first_run=False):
    """Kontrolleri arka planda yapar; sayfa beklemeden açılır, sonuçlar geldikçe dolar."""
    box = _WELCOME_CACHE.get("data")
    if box is None:
        box = _WELCOME_CACHE["data"] = {"specs": None, "deps": None, "recs": []}

        def check_deps():
            try:
                box["deps"] = get_dependency_status()
            except Exception as e:
                box["deps"] = []
                LOG.append(("", f"[!] {e}\n"))
                return
            if first_run and not BUSY:
                missing = ", ".join(d["name"] for d in box["deps"] if not d["ok"] and d["id"] != "kvm")
                msg = (tr('[+] Kontrol tamamlandı. Eksik: {}. Devam etmek için kurulum düğmesine basın.').format(missing)
                       if missing else tr('[+] Kontrol tamamlandı. Her şey hazır; devam etmek için Başla düğmesine basın.')) + "\n"
                if not LOG or LOG[-1][1] != msg:
                    LOG.append(("", msg))

        def check_specs():
            try:
                specs = get_detailed_specs()
                box["recs"] = get_vm_recommendations(specs)
                box["specs"] = specs
            except Exception as e:
                LOG.append(("", f"[!] {e}\n"))

        for func in (check_deps, check_specs):
            threading.Thread(target=func, daemon=True).start()
    return dict(box, need_reboot=_NEED_REBOOT, engine="" if is_android_host() else get_engine())


def run_setup(func):
    """Kurulum işi; süresince ekranda ilerleme çubuğu ve geçen süre görünür."""
    def tracked():
        _SETUP["start"] = time.time()
        _SETUP["from"] = len(LOG)
        try:
            return func()
        finally:
            _SETUP.clear()
            _WELCOME_CACHE.clear()
    run_job(tracked, exclusive=True)


def setup_progress(user):
    progress = dict(core.progress_state(user))
    start = _SETUP.get("start")
    if progress.get("active") or not start:
        return progress
    lines = [l.strip() for _, text in LOG[_SETUP.get("from", 0):] for l in str(text).splitlines() if l.strip()]
    label = next((l for l in reversed(lines) if l.startswith("[")), tr('Kurulum başlıyor...'))
    seconds = int(time.time() - start)
    return {"active": True, "indeterminate": True, "label": label[:110],
            "elapsed": f"{seconds // 60}:{seconds % 60:02d}", "pct": 0, "done_mb": 0, "total_mb": 0}


_UNINSTALLED = False


def get_state(user):
    with core.registry_snapshot():
        return _get_state(user)


def _get_state(user):
    if _UNINSTALLED:
        return {"uninstalled": True, "vms": [], "catalog": [], "backups": [], "busy": False, "log": ""}
    cpu, ram = get_host_specs()
    docker, vms = docker_cmd(), []
    with LOCK:
        for vm in my_vms(get_installed_vms(cpu, ram), user):
            shared = get_shared_dir(vm)
            vms.append({
                "id": get_vm_id(vm), "name": vm["name"], "family": vm["family"], "arch": get_vm_arch(vm, vm["config"]), "size": vm["size_gb"],
                "floppies": floppy_images(vm) if vm.get("retro") == "dos" else None,
                "gpu": dict(zip(("ok", "reason"), gpu_passthrough_status(vm, vm["config"], vm["config"].get("gpu_pci", "")))), "gpu3d": dict(zip(("ok", "reason"), gpu3d_status(vm, vm["config"]))), "is_qemu": bool(is_host_qemu_vm(vm) or vm.get("config", {}).get("vm_engine") == "qemu"),
                "path": vm["path"], "cfg": vm["config"], "screen": screen_capable(vm),
                "hw_summary": format_qemu_hw_summary(vm["config"], vm),
                "snapshots": list_snapshots(vm), "help": shared_help(vm),
                "files": sorted(n for n in os.listdir(shared) if os.path.isfile(os.path.join(shared, n))),
                "state": vm_state(docker, vm)})
        offered = [(key, i) for key, i in ((key, instance_for(val, user)) for key, val in OS_CATALOG.items()) if engine_allows(i) and not is_vm_installed(i)]
        menu = menu_tree(offered)
        catalog = [{"qemu": qemu_can_run(i), "hint": tr(i.get("hint") or ""), "key": k, "id": get_vm_id(i), "name": i["name"], "family": i["family"], "arch": get_vm_arch(i), "disk": i["default_disk"], "max_ram": hw_caps(i)[0], "max_cpu": hw_caps(i)[1],
                    "disk_type": i.get("disk_type", ""), "vga": i.get("vga", ""), "boot_mode": i.get("boot_mode", "")}
                   for k, i in offered]
    backups = sorted(f for f in os.listdir(core.BACKUP_ROOT) if f.endswith(".tar")) if os.path.isdir(core.BACKUP_ROOT) else []
    backups = [f for f in backups if owner_of("backup:" + f) == user]
    icons = list_icons()
    first_run = not os.path.exists(core.ENV_READY_FLAG)
    welcome = welcome_data(True) if first_run else None
    app_settings = {"engine": "" if is_android_host() else get_engine(), "home_dir": core.HOME_DIR, "default_ram": max(2, min(8, ram // 2)),
                    "default_cpu": max(1, min(4, cpu // 2)), "default_port": DEFAULT_PORT,
                    "unused_deps": {"qemu": unused_engine_deps_label("qemu"), "docker": unused_engine_deps_label("docker")}}
    try:
        with open(core.SETTINGS_FILE, "r", encoding="utf-8") as f:
            saved_s = json.load(f)
        for k in ("default_ram", "default_cpu", "default_port"):
            if isinstance(saved_s.get(k), int) and saved_s[k] > 0:
                app_settings[k] = saved_s[k]
    except (OSError, ValueError, AttributeError):
        pass
    qemu_hw = [{"key": k, "label": tr(lbl), "options": list(opts)} for k, lbl, opts in QEMU_HW_FIELDS]
    return {"gpus": list_gpus(), "vms": vms, "catalog": catalog, "menu": menu, "qemu_hw": qemu_hw, "backups": backups, "downloads": list_downloads(user), "busy": user in BUSY or any(BUSY.values()),
            "first_run": first_run, "welcome": welcome, "app_settings": app_settings,
            "progress": setup_progress(user),
            "icons": sorted(icons), "iconv": max(icons.values(), default=0),
            "host": {"cpu": cpu, "ram": ram, "arch": get_host_arch(), "lan_ip": get_lan_ip()}, "log": "".join(t for u, t in list(LOG) if u in ("", user))[-8000:]}


def create_vm(docker, data, user):
    cpu, ram = get_host_specs()
    if data["os"] == "custom":
        url = data.get("url", "").strip()
        arch = data.get("arch") if data.get("arch") in ("arm64", "i386", "arm32") else "x86_64"
        item = {"family": "custom", "arch": arch, "name": data.get("name", "").strip(), "version": url,
                "image": image_for_arch(arch), "default_disk": 32}
        if not item["name"] or not url.startswith(("http://", "https://")):
            raise ValueError(tr('Özel kurulum için ad ve HTTP(S) bağlantısı gerekli.'))
    else:
        item = apply_variant(OS_CATALOG[data["os"]], str(data.get("variant") or ""))
    with CREATE_LOCK:
        item = instance_for(item, user)
        if is_name_taken(item):
            raise ValueError(tr('Bu sistem veya ad zaten kurulu.'))
        custom_dir = (data.get("storage_dir") or "").strip()
        if custom_dir:
            # Seçilen klasörün içine asla doğrudan yazma: her sistem kendi alt klasöründe durur.
            custom_dir = os.path.join(os.path.abspath(os.path.expanduser(custom_dir)), get_vm_id(item))
            if os.path.isdir(custom_dir) and os.listdir(custom_dir):
                raise ValueError(tr('Hedef klasör boş değil: {}').format(custom_dir))
        else:
            custom_dir = None
        cfg = assign_free_ports(load_vm_config(item, cpu, ram, custom_dir=custom_dir), get_installed_vms(cpu, ram) + [{"config": c} for c in list(RESERVED.values())])
        for key, low, high in (("ram_gb", 1, ram), ("cpu_cores", 1, cpu), ("disk_gb", min(8, item["default_disk"]), 2048)):
            cfg[key] = int(data[key])
            if not low <= cfg[key] <= high:
                raise ValueError(tr('{}: {} ile {} arasında olmalı.').format(key, low, high))
        for key, _, _ in QEMU_HW_FIELDS:
            if key in data:
                cfg[key] = normalize_qemu_hw_value(key, data[key])
        if "qemu_args" in data:
            cfg["qemu_args"] = str(data.get("qemu_args") or "").strip()
        cfg["lan_access"] = bool(data.get("lan_access"))
        if get_engine() == "both":
            cfg["vm_engine"] = "docker" if data.get("vm_engine") == "docker" or not qemu_can_run(item) else "qemu"
        vm_id = get_vm_id(item)
        set_owner(vm_id, user)  # bütün değerler doğrulandıktan sonra
        RESERVED[vm_id] = cfg

        def install():
            try:
                start_vm(docker, item, cfg, "1")
            finally:
                RESERVED.pop(vm_id, None)

        record("create", vm_id, user=user)
        try:
            run_job(install)
        except ValueError:
            RESERVED.pop(vm_id, None)
            raise


def start_vm(docker, item, cfg, choice):
    if is_arm32(item) or is_ios_vm(item) or is_wsl_qemu_vm(item) or uses_host_qemu(item, cfg["storage_dir"], cfg.get("vm_engine", "")) \
            or (not uses_docker() and not shutil.which("docker")):
        launch_container(False, item, cfg, conn_choice=choice, capture_errors=True)
        return
    with DOCKER_LOCK:
        if not ensure_docker(docker):
            return
    if subprocess.run(docker + ["image", "inspect", item["image"]], capture_output=True).returncode != 0:
        update_image(docker, item["image"])
    launch_container(has_kvm(), item, cfg, conn_choice=choice, capture_errors=True)


def pick_folder_dialog(initial_dir=""):
    initial = initial_dir or core.HOME_DIR
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        chosen = filedialog.askdirectory(initialdir=initial if os.path.isdir(initial) else os.path.expanduser("~"))
        root.destroy()
        if chosen:
            return os.path.abspath(chosen)
    except Exception:
        pass
    if os.name == "nt":
        try:
            ps = ("Add-Type -AssemblyName System.Windows.Forms; "
                  "$f = New-Object System.Windows.Forms.FolderBrowserDialog; "
                  f"$f.SelectedPath = '{initial.replace(chr(39), chr(39)*2)}'; "
                  "if ($f.ShowDialog() -eq 'OK') { $f.SelectedPath }")
            res = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps],
                                 capture_output=True, text=True, timeout=120)
            if res.returncode == 0 and res.stdout.strip():
                return os.path.abspath(res.stdout.strip())
        except Exception:
            pass
    elif sys.platform == "darwin":
        try:
            res = subprocess.run(["osascript", "-e", "POSIX path of (choose folder)"],
                                 capture_output=True, text=True, timeout=120)
            if res.returncode == 0 and res.stdout.strip():
                return os.path.abspath(res.stdout.strip())
        except Exception:
            pass
    else:
        for cmd in (["zenity", "--file-selection", "--directory"], ["kdialog", "--getexistingdirectory", initial]):
            if shutil.which(cmd[0]):
                try:
                    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                    if res.returncode == 0 and res.stdout.strip():
                        return os.path.abspath(res.stdout.strip())
                except Exception:
                    pass
    return ""


def pick_file_dialog(title):
    """Kurulum dosyasını bu bilgisayarda seçtirir; yalnızca yönetici ve ekranlı ortamda."""
    if core.is_headless() or getattr(core.ACTOR, "user", "") not in ("", admin_user()):
        return ""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        chosen = filedialog.askopenfilename(title=title, parent=root)
        root.destroy()
        return chosen or ""
    except Exception:
        pass
    safe = title.replace("'", "")
    if os.name == "nt":
        cmd = ["powershell", "-NoProfile", "-STA", "-Command",
               "Add-Type -AssemblyName System.Windows.Forms; $f = New-Object System.Windows.Forms.OpenFileDialog; "
               f"$f.Title = '{safe}'; if ($f.ShowDialog() -eq 'OK') {{ $f.FileName }}"]
    elif sys.platform == "darwin":
        cmd = ["osascript", "-e", "POSIX path of (choose file)"]
    elif shutil.which("zenity"):
        cmd = ["zenity", "--file-selection", "--title", safe]
    elif shutil.which("kdialog"):
        cmd = ["kdialog", "--getopenfilename"]
    else:
        return ""
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        return res.stdout.strip() if res.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


core.MEDIA_PICKER = pick_file_dialog


ADMIN_ONLY = {"uninstall", "quit", "delete_icons", "fetch_icons", "save_app_settings", "pick_home", "welcome_install",
              "setup", "set_engine", "cleanup_unused_deps", "reboot_pc", "open_home", "open_icons", "open_backups", "stats"}


def check_access(action, vm_id, data, user):
    en = get_lang() == "en"
    denied = "You do not have access to this." if en else "Bu işlem için yetkiniz yok."
    if vm_id and owner_of(vm_id) != user:
        raise ValueError(denied)
    if user != admin_user():
        if action in ADMIN_ONLY or (action == "create" and (data.get("storage_dir") or "").strip()):
            raise ValueError(denied)
        data.pop("qemu_args", None)  # ana makinedeki başka disklere erişilmesin
        data.pop("gpu_pci", None)  # ana makine donanımını yalnızca yönetici aktarabilir
    if action == "restore" and owner_of("backup:" + os.path.basename(data["name"])) != user:
        raise ValueError(denied)


def do_action(action, vm_id, data, user):
    core.ACTOR.user = user
    try:
        check_access(action, vm_id, data, user)
    except ValueError:
        record(action, vm_id or "", "reddedildi", user)
        raise
    if action == "auto_backup":
        set_auto_backup(user, data.get("hours", 0), data.get("keep", 3))
        return
    if action in ("uninstall", "setup", "save_app_settings", "pick_home", "welcome_install") and BUSY:
        raise ValueError(tr('Başka bir işlem sürüyor.'))
    if action in ("cleanup", "setup", "save_app_settings", "uninstall", "welcome_install", "fetch_icons", "delete_icons"):
        record(action, vm_id or "", "istendi", user)
    docker = docker_cmd()
    vm = find_vm(vm_id) if vm_id else None

    def with_docker(func):
        if vm and (is_arm32(vm) or is_ios_vm(vm) or is_wsl_qemu_vm(vm) or is_host_qemu_vm(vm) or native_vm_state(vm) == "running"):
            run_job(func)
        else:
            def guarded():
                if locked_docker(docker):
                    return func()
                record(action, vm_id or "", "başarısız", user, "Docker hazır değil")
                return False
            run_job(guarded)

    if action == "stop_download":
        request_download_stop(user)
        print(tr('[i] İndirme duraklatılıyor...'))
        return {"ok": True}
    if action == "resume_download":
        if vm:
            run_job(lambda: start_vm(docker, vm, vm["config"], "1"))
        return {"ok": True}
    if action == "delete_download":
        if vm and data.get("file"):
            cancel_download_files(vm["path"], os.path.basename(data["file"]))
        return {"ok": True}
    if action == "create":
        create_vm(docker, data, user)
    elif action in ("web", "rdp"):
        if isinstance(data, dict) and "lan_access" in data:
            vm["config"]["lan_access"] = bool(data["lan_access"])
        run_job(lambda: start_vm(docker, vm, vm["config"], "1" if action == "web" else "2"))
    elif action in ("stop", "kill", "pause", "unpause"):
        with_docker(lambda: power_action(docker, vm, action))
    elif action == "restart":
        with_docker(lambda: restart_vm(docker, has_kvm(), vm))
    elif action == "delete":
        with_docker(lambda: is_off(docker, vm) and remove_vm(docker, vm))
    elif action == "floppy":
        change_floppy(vm, str(data.get("name") or ""))
    elif action == "clone":
        with_docker(lambda: clone_vm(docker, vm, data["name"]))
    elif action == "snap_take":
        with_docker(lambda: take_snapshot(docker, vm, data["name"]))
    elif action == "snap_restore":
        with_docker(lambda: restore_snapshot(docker, vm, data["name"]))
    elif action == "snap_delete":
        run_job(lambda: delete_snapshot(vm, data["name"]))
    elif action == "settings":
        update_settings(vm, data)
    elif action == "backup":
        os.makedirs(core.BACKUP_ROOT, exist_ok=True)
        dest = unique_path(core.BACKUP_ROOT, f"{vm_id}-yedek.tar")
        set_owner("backup:" + os.path.basename(dest), user)
        with_docker(lambda: backup_vm(docker, vm, dest))
    elif action == "restore":
        run_job(lambda: restore_vm(os.path.join(core.BACKUP_ROOT, os.path.basename(data["name"])), user))
    elif action == "logs":
        run_job(lambda: show_logs(docker, vm))
    elif action == "stats":
        run_job(lambda: show_stats(docker))
    elif action == "update":
        with_docker(lambda: update_image(docker, vm["config"].get("image") or vm["image"]))
    elif action == "cleanup":
        if not is_off(docker, vm):
            raise ValueError(tr('Önce sistemi kapatın.'))
        for path in find_install_media(vm["path"]):
            os.remove(path)
            print(tr('[+] Silindi: {}').format(path))
    elif action == "open_shared":
        open_folder(get_shared_dir(vm))
    elif action == "open_storage":
        open_folder(vm["path"])
    elif action == "open_backups":
        os.makedirs(core.BACKUP_ROOT, exist_ok=True)
        open_folder(core.BACKUP_ROOT)
    elif action == "delete_icons":
        run_job(delete_icons)
    elif action == "fetch_icons":
        run_job(fetch_icons)
    elif action == "set_lang":
        set_lang(data.get("lang"))
        _WELCOME_CACHE.clear()
        LOG[:] = [e for e in LOG if e[0] not in (user, "")]
        if not os.path.exists(core.ENV_READY_FLAG):
            LOG.append(("", tr('[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...') + "\n"))
    elif action == "open_icons":
        os.makedirs(core.ICON_ROOT, exist_ok=True)
        open_folder(core.ICON_ROOT)
    elif action == "open_home":
        os.makedirs(core.HOME_DIR, exist_ok=True)
        open_folder(core.HOME_DIR)
    elif action == "setup":
        _WELCOME_CACHE.clear()
        cpu, ram = get_host_specs()
        if os.name == "nt":
            run_setup(lambda: setup_windows(max(4, ram // 2), max(2, cpu // 2)))
        elif sys.platform == "darwin":
            run_setup(setup_macos)
        else:
            run_setup(setup_linux)
    elif action == "save_app_settings":
        if data.get("lang") in LANGS:
            set_lang(data["lang"])
        home_dir = (data.get("home_dir") or "").strip()
        if home_dir and os.path.abspath(os.path.expanduser(home_dir)) != core.HOME_DIR:
            set_home_dir(home_dir)
            os.makedirs(core.HOME_DIR, exist_ok=True)
            with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
                f.write("ok")
        saved = {}
        try:
            with open(core.SETTINGS_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
        except (OSError, ValueError):
            pass
        cpu, ram = get_host_specs()
        for key, lo, hi in (("default_ram", 1, ram), ("default_cpu", 1, cpu), ("default_port", 1024, 65530)):
            val = str(data.get(key, "")).strip()
            if val:
                n = int(val)
                if not lo <= n <= hi:
                    raise ValueError(tr('{}: {} ile {} arasında olmalı.').format(key, lo, hi))
                saved[key] = n
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(saved, f, indent=4)
        _WELCOME_CACHE.clear()
    elif action == "clear_log":
        # Ortak (sahipsiz) satırlar diğer hesaplarda kalır, temizleyen hesaptan kalkar.
        others = [u for u in list_users() if u != user]
        LOG[:] = [(o, text) for u, text in list(LOG) if u != user for o in ([u] if u else others)]
    elif action == "reboot_pc":
        if os.name == "nt":
            subprocess.Popen(["shutdown", "/r", "/t", "3"])
        elif sys.platform == "darwin":
            subprocess.Popen(["osascript", "-e", 'tell application "System Events" to restart'])
        elif shutil.which("systemctl"):
            if is_admin():
                subprocess.Popen(["systemctl", "reboot"])
            elif is_headless() or not shutil.which("pkexec"):
                subprocess.Popen(["sudo", "-n", "systemctl", "reboot"])
            else:
                subprocess.Popen(["pkexec", "systemctl", "reboot"])
    elif action == "refresh_welcome":
        _WELCOME_CACHE.clear()
    elif action == "pick_home":
        chosen = pick_folder_dialog((data.get("current") or "").strip())
        if chosen and data.get("apply", True):
            set_home_dir(chosen)
            chosen = core.HOME_DIR
            _WELCOME_CACHE.clear()
        return {"ok": True, "path": chosen}
    elif action == "set_engine":
        eng = data.get("engine")
        set_engine(eng)
        _WELCOME_CACHE.clear()
        if os.path.exists(core.ENV_READY_FLAG):
            lbl = {"docker": "Docker", "qemu": "QEMU", "both": tr('İkisi birden')}.get(get_engine(), get_engine())
            print(tr('[*] Sanallaştırma motoru değiştiriliyor: {}...').format(lbl))
    elif action == "cleanup_unused_deps":
        eng = data.get("engine") or get_engine()
        run_job(lambda: cleanup_unused_dependencies(eng), exclusive=True)
    elif action == "welcome_install":
        home_dir = (data.get("home_dir") or "").strip()
        if home_dir:
            set_home_dir(home_dir)
        _WELCOME_CACHE.clear()
        run_setup(first_run_setup)
    elif action == "uninstall":
        _WELCOME_CACHE.clear()
        global _UNINSTALLED
        # Keep this request alive: account deletion invalidates subsequent state polls.
        with LOCK:
            if job_blocked(user, exclusive=True):
                raise ValueError(tr('Başka bir işlem sürüyor.'))
            BUSY[user] = True
        try:
            installed = get_installed_vms(*get_host_specs())
            _UNINSTALLED = uninstall_all(docker, installed, remove_deps=bool(data.get("remove_deps"))) is True
            return {"uninstalled": _UNINSTALLED}
        finally:
            with LOCK:
                BUSY.pop(user, None)
            if _UNINSTALLED or not has_accounts():
                SESSIONS.clear()
                STAMPS.clear()
                WEAK.clear()
                FAILS.clear()
                if _HTTP_SERVER is not None:
                    threading.Timer(1.5, _HTTP_SERVER.shutdown).start()
    else:
        raise ValueError(tr('Bilinmeyen işlem.'))


def live_stats():
    """Çalışan konteynerlerin CPU/RAM kullanımı ve veri diskinin doluluğu."""
    cpu, ram = get_host_specs()
    rows = []
    try:
        res = subprocess.run(docker_cmd() + ["stats", "--no-stream", "--format", "{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}"],
                             capture_output=True, text=True, timeout=15,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for line in res.stdout.splitlines():
            parts = line.split("|")
            if len(parts) == 3 and parts[0].startswith("zerovm-"):
                rows.append({"name": parts[0][7:], "cpu": float(parts[1].rstrip("%") or 0) / max(cpu, 1),
                             "mem": parts[2]})
        ok = res.returncode == 0
    except (OSError, ValueError, subprocess.SubprocessError):
        ok = False
    disk = shutil.disk_usage(core.HOME_DIR if os.path.isdir(core.HOME_DIR) else os.path.expanduser("~"))
    return {"ok": ok, "rows": rows, "cpu": cpu, "ram": ram,
            "disk_used": disk.used / 1024**3, "disk_total": disk.total / 1024**3}



LOCK_ACCOUNTS = threading.Lock()
SESSIONS = {}          # oturum kimliği -> (bitiş zamanı, kullanıcı)
FAILS = {}             # IP -> (hatalı deneme, son deneme)
SESSION_TTL = 12 * 3600
SECURE = False


def ensure_cert():
    cert, key = (os.path.join(core.HOME_DIR, n) for n in ("web-cert.pem", "web-key.pem"))
    if os.path.isfile(cert) and os.path.isfile(key):
        return cert, key
    exe = shutil.which("openssl")
    if not exe and os.name == "nt":
        guess = os.path.join(os.environ.get("ProgramFiles", ""), "Git", "usr", "bin", "openssl.exe")
        exe = guess if os.path.isfile(guess) else None
    if not exe:
        return None
    os.makedirs(core.HOME_DIR, exist_ok=True)
    san = f"subjectAltName=DNS:localhost,IP:127.0.0.1,IP:{get_lan_ip()}"
    try:
        subprocess.run([exe, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "825",
                        "-subj", "/CN=ZeroVM", "-addext", san, "-keyout", key, "-out", cert],
                       check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    with contextlib.suppress(OSError):
        os.chmod(key, 0o600)
    return cert, key


# güçlü parola alanları: göster/gizle, güç çubuğu ve canlı kural listesi
PW_UI = """<style>
.pw-wrap{position:relative;display:block}.pw-wrap input{padding-right:44px!important}
.pw-wrap button.pw-eye{position:absolute;right:4px;bottom:3px;width:36px;height:34px;margin:0;padding:0;display:grid;place-items:center;background:transparent;border:0;color:var(--mute);cursor:pointer}
.pw-wrap button.pw-eye svg{position:static;transform:none;width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7}
.pw-wrap button.pw-eye[aria-pressed=true]{color:var(--a)}
.pw-info{margin:0 0 6px;font-size:12px;color:var(--mute)}
.pw-bar{height:5px;border-radius:9px;background:var(--line);overflow:hidden}.pw-bar i{display:block;height:100%;width:0;transition:width .2s}
.pw-info ul{list-style:none;padding:0;margin:8px 0 0;display:grid;grid-template-columns:1fr 1fr;gap:2px 10px;text-align:left}
.pw-info li::before{content:"○ "}.pw-info li.ok{color:var(--ok,#4ade80)}.pw-info li.ok::before{content:"✓ "}
</style><script>
(()=>{const en='__LANG__'==='en';
const rules=[[p=>[...p].length>=12,'12+ karakter','12+ characters'],[p=>/\\p{Lu}/u.test(p),'Büyük harf','Uppercase'],[p=>/\\p{Ll}/u.test(p),'Küçük harf','Lowercase'],[p=>/\\p{Nd}/u.test(p),'Rakam','Digit'],[p=>/[^\\p{L}\\p{N}]/u.test(p),'Sembol','Symbol'],[(p,n)=>p&&!(n&&p.toLowerCase().includes(n)),'Kullanıcı adı içermez','No username in it']];
const eye='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
document.querySelectorAll('input[type=password]').forEach(i=>{
 if(i.name==='again')return;
 let w=i.parentNode;if(!w.classList.contains('fld')){w=document.createElement('span');i.before(w);w.append(i)}w.classList.add('pw-wrap');
 const b=document.createElement('button');b.type='button';b.className='pw-eye';b.innerHTML=eye;b.setAttribute('aria-label',en?'Show password':'Parolayı göster');b.setAttribute('aria-pressed','false');
 b.onclick=e=>{e.preventDefault();const show=i.type==='password',f=i.form;i.type=show?'text':'password';b.setAttribute('aria-pressed',show);const ag=f?.querySelector('[name=again]'),pw=f?.querySelector('[name=password]');if((i.name==='password'||i.name==='again')&&ag){const lbl=ag.closest('label');if(lbl){lbl.hidden=show;lbl.style.display=show?'none':'';}ag.disabled=show;if(show&&pw)ag.value=pw.value;}if(i.name==='again'&&pw){const pb=pw.parentNode?.querySelector('.pw-eye');pw.type=show?'text':'password';if(pb)pb.setAttribute('aria-pressed',show);}};w.append(b);
 if(!('strong' in i.dataset))return;
 const box=document.createElement('div');box.className='pw-info';box.innerHTML='<div class="pw-bar"><i></i></div><ul>'+rules.map(r=>'<li>'+(en?r[2]:r[1])+'</li>').join('')+'</ul>';(i.closest('label')||w).after(box);
 const user=()=>(i.dataset.user||i.form?.elements.username?.value||'').trim().toLowerCase();
 const check=()=>{let n=0;box.querySelectorAll('li').forEach((li,k)=>{const ok=!!rules[k][0](i.value,user());li.classList.toggle('ok',ok);n+=ok});const bar=box.querySelector('i');bar.style.width=(i.value?n/rules.length*100:0)+'%';bar.style.background=n===rules.length?'var(--ok,#4ade80)':n>3?'var(--warn,#fbbf24)':'var(--bad)'};
 i.form.addEventListener('input',check);i.form.addEventListener('reset',()=>setTimeout(check));check()})})();
</script>"""

LOGIN = """<!doctype html><html lang="__LANG__"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZeroVM</title>
<style>""" + UI_BASE + """
*{box-sizing:border-box;margin:0}
body{min-height:100dvh;display:grid;place-items:center;padding:24px;font:15px/1.5 var(--body);color:var(--text);background:radial-gradient(ellipse at 22% 12%,#4875c12b,transparent 62%),radial-gradient(ellipse at 67% 68%,#fdaf8221,transparent 50%),var(--bg)}
main{display:grid;grid-template-columns:1fr 1.1fr;width:min(960px,100%);border:1px solid var(--line);border-radius:26px;overflow:hidden;box-shadow:0 30px 95px -40px #04163696;background:color-mix(in srgb,var(--surf) 80%,transparent)}
header{position:relative;isolation:isolate;display:grid;align-content:center;padding:36px;color:#fff;background:#14213d;overflow:hidden}
h1{display:flex;align-items:center;gap:12px;position:absolute;top:34px;left:34px;font:600 26px var(--display)}
form{padding:clamp(26px,5vw,56px);align-self:center;min-width:0;overflow-wrap:anywhere}
p{color:var(--mute);margin:4px 0 22px}
form>p:first-child{font:600 26px/1.2 var(--display);color:var(--text);letter-spacing:-.5px;margin-bottom:28px}
label{display:block;margin-bottom:14px;font-size:13px;color:var(--mute)}
input{display:block;width:100%;margin-top:6px;padding:11px 13px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--text);font:inherit}
button{width:100%;margin-top:6px;padding:12px;border:0;border-radius:10px;background:linear-gradient(115deg,#477de4,#2d60ca);color:white;font:600 15px var(--body);cursor:pointer}
@media(prefers-reduced-motion:no-preference){
 main{animation:arrive .55s cubic-bezier(.18,.7,.26,1)}
 input,button{transition:box-shadow .2s,filter .2s}
 input:focus-visible{box-shadow:0 0 0 5px color-mix(in srgb,var(--a) 13%,transparent)}
}
@keyframes arrive{from{opacity:0;transform:translateY(14px)}}
button:hover{filter:brightness(1.1)}
:focus-visible{outline:2px solid var(--a);outline-offset:2px}
[hidden]{display:none!important}
.err{color:var(--bad);margin:0 0 14px}
.note{font-size:13px;text-align:center;margin:14px 0 0}
@media(max-width:720px){
 body{padding:14px}main{grid-template-columns:minmax(0,1fr);max-width:470px}
 header{height:110px;padding:0;display:flex;align-items:center;justify-content:space-between}
 h1{position:static;margin-left:22px;font-size:22px;text-shadow:0 2px 6px #0009}
 header::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#07152cbf,transparent 80%);z-index:-1}
 form{padding:26px 22px}form>p:first-child{font-size:22px;margin-bottom:20px}
}
</style><main><header><h1><span class="mark"></span>ZeroVM</h1>""" + HORIZON + """</header><form method="post" action="/login">__BODY__</form></main>__PWUI__""" + LANDSCAPE + """</html>"""


def recovery_key_page(username, rkey):
    en = get_lang() == "en"
    t = lambda a, b: b if en else a
    body = (
        f"<p>{t('Hesap hazır', 'Account ready')}: <b>@{username}</b></p>"
        f'<div style="background:var(--bg);border:1px solid var(--a);border-radius:12px;padding:14px;text-align:center;margin:12px 0">'
        f'<small style="color:var(--mute);display:block;margin-bottom:6px">{t("Güvenlik Anahtarınız (Şifre Kurtarma)", "Your Security / Recovery Key")}</small>'
        f'<code style="font:700 18px ui-monospace,Consolas,monospace;color:var(--a);letter-spacing:1px;user-select:all">{rkey}</code></div>'
        f'<p class="note" style="color:var(--warn,#fbbf24);margin-bottom:16px">{t("Bu anahtarı mutlaka güvenli bir yere kaydedin! Şifrenizi unutursanız yalnızca bu anahtarla sıfırlayabilirsiniz.", "Save this key somewhere safe! If you forget your password, it is the only way to reset it.")}</p>'
        f'<button type="button" onclick="location.href=\'/\'">{t("Kaydettim, Devam Et", "I saved it, Continue")}</button>'
    )
    return LOGIN.replace('action="/login"', 'action="/"').replace("__LANG__", get_lang()).replace("__PWUI__", "").replace("__BODY__", body).encode()


def login_page(authed, error="", register=False, recover=False):
    en = get_lang() == "en"
    t = lambda a, b: b if en else a
    register = register or not has_accounts()
    def field(name, label, extra="", kind="password"):
        return f'<label>{label}<input type="{kind}" name="{name}" required {extra}></label>'
    user = field("username", t("Kullanıcı adı", "Username"), 'autofocus autocomplete="username" maxlength="32"', "text")
    if recover:
        body = f"<p>{t('Güvenlik anahtarıyla parola sıfırlama', 'Reset password with security key')}</p>"
        fields = user + field("recovery_key", t("Güvenlik Anahtarı (ZVM-...)", "Security Key (ZVM-...)"), 'autocomplete="off"', "text")
        fields += field("password", t("Yeni parola", "New password"), 'data-strong maxlength="128" autocomplete="new-password"')
        fields += field("again", t("Yeni parola (tekrar)", "Repeat new password"), 'maxlength="128" autocomplete="new-password"')
        button, link = t("Parolayı sıfırla", "Reset password"), ("/", t("Girişe dön", "Back to sign in"))
    elif register:
        body = f"<p>{t('Hesap oluşturun', 'Create an account')}</p>"
        fields = "" if authed else field("key", t("Erişim anahtarı (sunucu çıktısında)", "Access key (see server output)"))
        fields += user + field("password", t("Parola", "Password"), 'data-strong maxlength="128" autocomplete="new-password"')
        fields += field("again", t("Parola (tekrar)", "Repeat password"), 'maxlength="128" autocomplete="new-password"')
        button, link = t("Hesap oluştur", "Create account"), ("/", t("Girişe dön", "Back to sign in"))
    else:
        body = f"<p>{t('Hesabınıza giriş yapın', 'Sign in to your account')}</p>"
        fields = user + field("password", t("Parola", "Password"), 'autocomplete="current-password"')
        button, link = t("Giriş yap", "Sign in"), ("/register", t("Hesap oluştur", "Create account"))
    if error:
        body += f'<p class="err" role="alert">{error}</p>'
    if recover:
        foot = f'<p class="note"><a style="color:var(--a)" href="/">{t("Girişe dön", "Back to sign in")}</a></p>'
    elif register and has_accounts():
        foot = f'<p class="note"><a style="color:var(--a)" href="{link[0]}">{link[1]}</a></p>'
    elif not register:
        foot = f'<p class="note"><a style="color:var(--a)" href="/recover">{t("Parolamı unuttum (Güvenlik anahtarı)", "Forgot password (Security key)")}</a></p><p class="note">{t("Hesap açmak için yöneticiye başvurun.", "Ask the administrator for an account.")}</p>'
    else:
        foot = ""
    action = "/recover" if recover else ("/register" if register else "/login")
    page = LOGIN.replace('action="/login"', f'action="{action}"').replace("__LANG__", get_lang())
    page = page.replace("__PWUI__", PW_UI.replace("__LANG__", get_lang()))
    return page.replace("__BODY__", body + fields + f"<button>{button}</button>" + foot).encode()


STAMPS = {}            # oturum kimliği -> parola damgası
WEAK = set()           # zayıf parolayla açılmış oturumlar


def session_user(sid):
    until, user = SESSIONS.get(sid, (0, ""))
    stamp = account_stamp(user) if until > time.time() else ""
    return user if stamp and STAMPS.get(sid) == stamp else ""


def wait_time(*keys):
    """Kalan bekleme (sn). 5. hatadan sonra 1 dakika; her yeni hatada iki katı, en çok 15 dakika."""
    left = 0
    for key in keys:
        count, last = FAILS.get(key, (0, 0))
        if count >= 5:
            left = max(left, int(last + min(60 * 2 ** min(count - 5, 4), 900) - time.time()))
    return left


def add_fail(*keys):
    for key in keys:
        count, last = FAILS.get(key, (0, 0))
        FAILS[key] = (1 if time.time() - last > 3600 else count + 1, time.time())


def too_many(seconds):
    minutes = seconds // 60 + 1
    return f"Too many attempts. Wait {minutes} min." if get_lang() == "en" else f"Çok fazla deneme. {minutes} dakika bekleyin."


def verify_current(ip, user, password):
    """Hassas işlemlerden önce parolayı yeniden sorar; deneme yanılmayı sınırlar."""
    keys = (ip, "user:" + user)
    if wait_time(*keys):
        raise ValueError(too_many(wait_time(*keys)))
    if not check_account(user, password):
        add_fail(*keys)
        raise ValueError("Current password is wrong." if get_lang() == "en" else "Mevcut parola yanlış.")
    for key in keys:
        FAILS.pop(key, None)


class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 120

    def session(self):
        m = re.search(rf"(?:^|; )zvs{self.server.server_port}=([^;]*)", self.headers.get("Cookie") or "")
        sid = m[1] if m else ""
        return sid if session_user(sid) else ""

    def cookie(self, name, value):
        flags = "; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if SECURE else "") + ("" if value else "; Max-Age=0")
        return ("Set-Cookie", f"{name}{self.server.server_port}={value}{flags}")

    def wallet(self):
        """Bu tarayıcıda oturumu açık hesaplar: kullanıcı -> oturum kimliği."""
        if not self.session():
            return {}  # geçerli oturum yoksa başka hesaplara da geçilemez
        m = re.search(rf"(?:^|; )zvw{self.server.server_port}=([^;]*)", self.headers.get("Cookie") or "")
        found = {}
        for sid in (m[1].split(".") if m else []) + [self.session()]:
            user = session_user(sid)
            if user:
                found[user] = sid
        return found

    def redirect(self, sid=None, others=(), location="/"):
        extra = [("Location", location)]
        if sid is not None:
            extra.append(self.cookie("zvs", sid))
            extra.append(self.cookie("zvw", ".".join(others)))
        self.reply(303, b"", "text/plain", extra)

    def new_session(self, user, weak=False, location="/"):
        keep = self.wallet()
        old = keep.pop(user, None)
        SESSIONS.pop(old, None)
        sid = secrets.token_urlsafe(32)
        SESSIONS[sid] = (time.time() + SESSION_TTL, user)
        STAMPS[sid] = account_stamp(user)
        if weak:
            WEAK.add(sid)
        self.redirect(sid, [*list(keep.values())[-4:], sid], location=location)  # en çok 5 hesap

    def show_login(self, error="", code=200, register=False, recover=False):
        page = login_page(bool(self.session()), error, register, recover)
        self.reply(code, page, "text/html; charset=utf-8", (("Cache-Control", "no-store"),))

    def login(self, register, recover=False):
        en = get_lang() == "en"
        register = register or (not recover and not has_accounts())
        ip = self.client_address[0]
        size = int(self.headers.get("Content-Length", 0))
        if not 0 <= size <= 4096:
            return self.show_login(code=413)
        form = dict(urllib.parse.parse_qsl(self.rfile.read(size).decode("utf-8", "replace")))
        name, password = form.get("username", ""), form.get("password", "")
        name = name.strip().lower()
        keys = (ip, "user:" + name)
        if wait_time(*keys):
            return self.show_login(too_many(wait_time(*keys)), 429, register, recover)
        if recover:
            if "again" in form and password != form.get("again"):
                return self.show_login("Passwords do not match." if en else "Parolalar eşleşmiyor.", 400, False, True)
            with LOCK_ACCOUNTS:
                error, new_key = recover_password_with_key(name, form.get("recovery_key", ""), password)
            if error:
                add_fail(*keys)
                return self.show_login(error, 401, False, True)
            for key in keys:
                FAILS.pop(key, None)
            page = recovery_key_page(name, new_key)
            return self.reply(200, page, "text/html; charset=utf-8", (("Cache-Control", "no-store"),))
        if not register:
            if not check_account(name, password):
                add_fail(*keys)
                if name in list_users():
                    record("login", ip, "başarısız", name)
                return self.show_login("Wrong username or password." if en else "Kullanıcı adı veya parola yanlış.", 401)
            for key in keys:
                FAILS.pop(key, None)
            record("login", ip, user=name)
            return self.new_session(name, bool(password_issues(password, name)))
        # ilk hesap erişim anahtarıyla açılır; sonrakileri yalnızca yönetici açar
        first = not has_accounts()
        if first:
            if not secrets.compare_digest(form.get("key", "").encode(), TOKEN.encode()):
                add_fail(ip)
                return self.show_login("Wrong access key." if en else "Erişim anahtarı yanlış.", 401, True)
        elif session_user(self.session()) != admin_user():
            return self.show_login("Only the administrator can create accounts." if en else "Hesabı yalnızca yönetici açabilir.", 403)
        if "again" in form and password != form.get("again"):
            return self.show_login("Passwords do not match." if en else "Parolalar eşleşmiyor.", 400, True)
        with LOCK_ACCOUNTS:
            error = create_account(name, password)
            rkey = pop_recovery_key(name) if not error else ""
        if error:
            return self.show_login(error, 400, True)
        if first:
            keep = self.wallet()
            sid = secrets.token_urlsafe(32)
            SESSIONS[sid] = (time.time() + SESSION_TTL, name)
            STAMPS[sid] = account_stamp(name)
            if password_issues(password, name):
                WEAK.add(sid)
            page = recovery_key_page(name, rkey)
            return self.reply(200, page, "text/html; charset=utf-8",
                              (("Cache-Control", "no-store"), self.cookie("zvs", sid), self.cookie("zvw", ".".join([*list(keep.values())[-4:], sid]))))
        return self.reply(200, recovery_key_page(name, rkey), "text/html; charset=utf-8", (("Cache-Control", "no-store"),))

    def log_message(self, *args):
        pass

    def reply(self, code, body, kind="application/json", extra=()):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        for key, value in (("Content-Type", kind), ("Content-Length", str(len(body))), *extra):
            self.send_header(key, value)
        try:
            self.end_headers()
            self.wfile.write(body)
        except ConnectionError:
            pass  # tarayıcı yanıtı beklemeden bağlantıyı kapattı

    def host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return BIND_HOST == "0.0.0.0" or host in ("127.0.0.1", "localhost", BIND_HOST)

    def allowed(self):
        return self.host_ok() and has_accounts() and bool(self.session())

    def do_GET(self):
        WHO.user = SESSIONS.get(self.session(), (0, ""))[1]
        url = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        try:
            if url.path == "/" and self.host_ok():
                if "token" in query:  # anahtar yalnızca ilk şifre kurulumunda işe yarar
                    if not has_accounts() and secrets.compare_digest(query["token"].encode(), TOKEN.encode()):
                        return self.show_login()
                    return self.redirect()
                if not self.allowed():
                    return self.show_login()
                out = ("Sign out" if get_lang() == "en" else "Hesaptan çıkış yap")
                new = "Create account" if get_lang() == "en" else "Hesap oluştur"
                user = SESSIONS[self.session()][1]
                en = get_lang() == "en"
                page = PAGE if user == admin_user() else PAGE.replace('<body class="', '<body class="user ')
                for key, tr_text, en_text in (("TITLE", "Hesap ayarları", "Account settings"), ("DISPLAY", "Görünen ad", "Display name"),
                                              ("USER", "Kullanıcı adı", "Username"), ("CUR", "Mevcut parola (ad veya parola değişirken)", "Current password (to change name or password)"),
                                              ("NEW", "Yeni parola (isteğe bağlı)", "New password (optional)"), ("SAVE", "Kaydet", "Save"),
                                              ("MANAGE", "Hesabımı yönet", "Manage my account"), ("BACK", "Geri", "Back"),
                                              ("ADD", "Başka hesapla giriş yap", "Sign in to another account"),
                                              ("ADMIN", "Yönetici", "Administrator"), ("STD", "Standart kullanıcı", "Standard user")):
                    page = page.replace(f"__T_{key}__", en_text if en else tr_text)
                safe = lambda v: v.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace("_", "&#95;")
                swap = "Switch" if en else "Geç"
                others = "".join(
                    f'<button type="button" class="row acct" data-user="{safe(u)}" onclick="switchAcc(this.dataset.user)">'
                    f'<span class="av">{safe(display_name(u)[:1].upper())}</span><span>{safe(display_name(u))}<small>@{safe(u)}</small></span>'
                    f'<small>{swap}</small></button>' for u in self.wallet() if u != user)
                page = page.replace("__ACCOUNTS__", others)
                L = lambda a, b: b if en else a
                ico = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true">{d}</svg>'
                arrow = ico('<path d="M9 6l6 6-6 6"/>')
                lock = ico('<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>')
                weak = self.session() in WEAK
                page = page.replace("__WEAK__", f'<button type="button" class="row warn" onclick="accView(true)">{lock}<span>{L("Parolan zayıf, değiştir", "Weak password, change it")}</span>{arrow}</button>' if weak else "")
                if weak:
                    page = page.replace('class="me"', 'class="me weak"')
                rows = panel = ""
                if user == admin_user():
                    group = ico('<circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-4 3-6 7-6s7 2 7 6M16 4.5a3.5 3.5 0 0 1 0 7M18 14c2.500 1 4 3 4 6"/>').replace("2.500", "2.5")
                    plus = ico('<circle cx="10" cy="8" r="4"/><path d="M2 21c0-4.400 3.600-7 8-7M18 14v6M15 17h6"/>').replace("4.400", "4.4").replace("3.600", "3.6")
                    rows = (f'<button type="button" class="row" onclick="usersView()">{group}<span>{L("Kullanıcıları yönet", "Manage users")}</span>{arrow}</button>'
                            f'<button type="button" class="row" onclick="location.href=\'/register\'">{plus}<span>{new}</span>{arrow}</button>')
                    cards = "".join(
                        f'<details data-user="{safe(u)}"><summary><span class="av">{safe(display_name(u)[:1].upper())}</span><span>{safe(display_name(u))}<small>@{safe(u)}</small></span></summary>'
                        f'<label>{L("Yeni parola", "New password")}<input type="password" data-strong data-user="{safe(u)}" maxlength="128" autocomplete="new-password"></label>'
                        f'<div class="pair"><button type="button" class="primary" onclick="userOp(\'reset\',this.closest(\'details\').dataset.user,this)">{L("Parolayı sıfırla", "Reset password")}</button>'
                        f'<button type="button" class="danger" onclick="userOp(\'delete\',this.closest(\'details\').dataset.user,this)">{L("Hesabı sil", "Delete account")}</button></div></details>'
                        for u in list_users() if u != user) or f'<p class="hint">{L("Başka hesap yok.", "No other accounts.")}</p>'
                    back = ico('<path d="M15 6l-6 6 6 6"/>')
                    panel = (f'<form id="acc-users" class="acc" onsubmit="return false" hidden data-need="{L("Önce kendi parolanızı girin.", "Enter your own password first.")}" '
                             f'data-sure="{L("hesabı silinsin mi? Sistemleri size geçer.", "delete this account? Its systems move to you.")}">'
                             f'<div class="acc-top"><button type="button" class="ghost back" onclick="accReset()" aria-label="{L("Geri", "Back")}">{back}</button><h3>{L("Kullanıcılar", "Users")}</h3></div>'
                             f'<label>{L("Yönetici parolanız", "Your administrator password")}<input name="current" type="password" autocomplete="current-password"></label>'
                             f'{cards}<p id="usererr" role="alert"></p></form>')
                page = page.replace("__ADMINROWS__", rows).replace("__USERS__", panel).replace("__PWUI__", PW_UI.replace("__LANG__", get_lang()))
                page = page.replace('value="__USER__"', f'value="{safe(user)}"')
                html = page.replace("__TOKEN__", json.dumps(self.session())).replace("__LOGOUT__", out).replace("__NEWACC__", new).replace("__UNAME__", safe(user)).replace("__DISPLAY__", safe(display_name(user))).replace("__LANG__", get_lang()).replace("__ONBOARD__", "onboard" if not os.path.exists(core.ENV_READY_FLAG) else "")
                return self.reply(200, html.encode(), "text/html; charset=utf-8", (("Cache-Control", "no-store"),))
            if url.path == "/signin" and self.host_ok():  # açık oturuma hesap ekleme
                return self.show_login()
            if url.path == "/recover" and self.host_ok():
                return self.show_login(recover=True)
            if url.path == "/register" and self.host_ok():
                if has_accounts() and session_user(self.session()) != admin_user():
                    return self.redirect()
                return self.show_login(register=True)
            if not self.allowed():
                return self.reply(403, {"error": tr('Yetkisiz. Programın açtığı adresi kullanın.')})
            if url.path == "/api/screen-state":
                vm_id = query["id"]
                check_access("", vm_id, {}, WHO.user)
                state = vm_state(docker_cmd(), find_vm(vm_id))
                return self.reply(200, {"stopped": state in ("", "off", "exited")})
            if url.path in ("/viewer", "/screen-stream"):
                sid = self.session()
                vm_id = query.get("id")
                try:
                    vm = screen_vm(vm_id, WHO.user, self.client_address[0] not in ("127.0.0.1", "::1"))
                except ValueError as exc:
                    return self.reply(403, {"error": str(exc)})
                if url.path == "/viewer":
                    page = core.viewer_page(vm["name"], vm["family"], vm_id, dashboard=True,
                                            token=sid, paused=os.path.isfile(os.path.join(vm["path"], ".paused")))
                    return self.reply(200, page, "text/html; charset=utf-8",
                                      (("Cache-Control", "no-store"), ("X-Frame-Options", "DENY"),
                                       ("Referrer-Policy", "no-referrer")))
                origin = urllib.parse.urlsplit(self.headers.get("Origin", ""))
                if (self.headers.get("Upgrade", "").lower() != "websocket"
                        or origin.scheme not in ("http", "https") or origin.netloc != self.headers.get("Host")
                        or not self.headers.get("Sec-WebSocket-Key")):
                    return self.reply(403, {"error": "Invalid viewer origin"})
                user = WHO.user
                return core._serve_screen_socket(self, int(vm["config"]["vnc_port"]),
                                                 lambda: session_user(sid) == user and owner_of(vm_id) == user)
            if url.path == "/api/state":
                state = get_state(SESSIONS[self.session()][1])
                if self.client_address[0] not in ("127.0.0.1", "::1"):
                    for vm in state["vms"]:
                        if vm.get("screen") and not vm["cfg"].get("lan_access"):
                            vm["screen"] = False
                            vm["localOnly"] = True
                return self.reply(200, state)
            if url.path == "/api/activity":
                me = SESSIONS[self.session()][1]
                return self.reply(200, {"entries": read_activity(me), "auto": get_auto_backup(me)})
            if url.path == "/api/stats":
                stats = live_stats()
                stats["rows"] = [r for r in stats["rows"] if owner_of(r["name"]) == SESSIONS[self.session()][1]]
                return self.reply(200, stats)
            if url.path == "/icon":
                path = find_icon(query.get("key", ""))
                if not path:
                    return self.reply(404, {"error": tr('Logo yok.')})
                kinds = {".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp",
                         ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
                with open(path, "rb") as f:
                    return self.reply(200, f.read(), kinds[os.path.splitext(path)[1].lower()],
                                      (("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; sandbox"),
                                       ("Cache-Control", "no-cache")))
            if url.path == "/download":
                check_access("", query["id"], {}, SESSIONS[self.session()][1])
                path = os.path.join(get_shared_dir(find_vm(query["id"])), os.path.basename(query["name"]))
                if os.path.islink(path) or not os.path.isfile(path):
                    return self.reply(404, {"error": tr('Dosya yok.')})
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(os.path.getsize(path)))
                self.send_header("Content-Disposition",
                                 "attachment; filename*=UTF-8''" + urllib.parse.quote(os.path.basename(path)))
                self.end_headers()
                with open(path, "rb") as f:
                    return shutil.copyfileobj(f, self.wfile)
            self.reply(404, {"error": tr('Yok.')})
        except Exception as e:
            self.reply(400, {"error": str(e)})

    def do_POST(self):
        WHO.user = SESSIONS.get(self.session(), (0, ""))[1]
        url = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        try:
            if url.path in ("/login", "/register", "/recover") and self.host_ok():
                return self.login(url.path == "/register", recover=(url.path == "/recover"))
            if not self.allowed() or not secrets.compare_digest((self.headers.get("X-Token") or "").encode(), self.session().encode()):
                return self.reply(403, {"error": tr('Yetkisiz. Programın açtığı adresi kullanın.')})
            if url.path == "/logout":
                for sid in self.wallet().values():  # bu tarayıcıdaki tüm hesaplar kapanır
                    SESSIONS.pop(sid, None)
                return self.redirect("")
            left = int(self.headers.get("Content-Length", 0))
            res = None
            user = SESSIONS[self.session()][1]
            if url.path == "/upload":
                check_access("", query["id"], {}, user)
                folder = get_shared_dir(find_vm(query["id"]))
                path = unique_path(folder, os.path.basename(query["name"]))
                try:
                    with open(path, "wb") as f:
                        while left:
                            chunk = self.rfile.read(min(left, 1 << 20))
                            if not chunk:
                                raise ValueError(tr('Yükleme yarım kaldı.'))
                            f.write(chunk)
                            left -= len(chunk)
                except BaseException:
                    if os.path.isfile(path):
                        os.remove(path)
                    raise
                print(tr('[+] Gönderildi: {}').format(path))
            else:
                req = json.loads(self.rfile.read(left))
                if url.path == "/api/screen-power":
                    vm = screen_vm(req.get("id"), user, self.client_address[0] not in ("127.0.0.1", "::1"))
                    cmd = req.get("cmd")
                    return self.reply(200, {"ok": viewer_power(vm, cmd)})
                if url.path == "/switch":
                    accounts = self.wallet()
                    sid = accounts.get(str(req.get("user")))
                    if not sid:
                        raise ValueError("Sign in to this account again." if get_lang() == "en" else "Bu hesaba yeniden giriş yapın.")
                    return self.reply(200, {"ok": True}, extra=(self.cookie("zvs", sid), self.cookie("zvw", ".".join(accounts.values()))))
                if url.path == "/account":
                    if req["password"] or req["username"].strip().lower() not in ("", user):
                        verify_current(self.client_address[0], user, req["current"])
                    if req["username"].strip().lower() not in ("", user) and user in BUSY:
                        raise ValueError(tr('Başka bir işlem sürüyor.'))
                    me = self.session()  # parola değişmeden önce al: sonrasında damga tutmaz
                    with LOCK_ACCOUNTS:
                        error, name = update_account(user, req["display"], req["username"], req["current"], req["password"])
                    if error:
                        raise ValueError(error)
                    if name != user:
                        move_live(user, name)
                    for sid, (until, u) in list(SESSIONS.items()):
                        if u == user and (sid == me or not req["password"]):
                            SESSIONS[sid] = (until, name)
                            STAMPS[sid] = account_stamp(name)
                        elif u == user:
                            del SESSIONS[sid]  # parola değişti: diğer oturumlar kapanır
                    if req["password"]:
                        WEAK.discard(me)
                    return self.reply(200, {"ok": True})
                if url.path == "/users":
                    if user != admin_user():
                        raise ValueError("Administrator only." if get_lang() == "en" else "Yalnızca yönetici yapabilir.")
                    verify_current(self.client_address[0], user, str(req.get("current", "")))
                    target = str(req.get("user"))
                    if req.get("op") == "delete" and target in BUSY:
                        raise ValueError(tr('Başka bir işlem sürüyor.'))
                    with LOCK_ACCOUNTS:
                        if req.get("op") == "delete":
                            error = delete_account(user, target)
                        else:
                            error = reset_password(user, target, str(req.get("password", "")))
                    if error:
                        raise ValueError(error)
                    if req.get("op") == "delete":
                        move_live(target)
                    FAILS.pop("user:" + target, None)
                    return self.reply(200, {"ok": True})
                if req["action"] == "quit":
                    check_access("quit", None, {}, user)
                    self.reply(200, {"ok": True})
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                    return
                else:
                    res = do_action(req["action"], req.get("id"), req.get("data") or {}, user)
            self.reply(200, res if isinstance(res, dict) else {"ok": True})
        except Exception as e:
            self.reply(400, {"error": str(e)})


def parse_web_args():
    parser = argparse.ArgumentParser(description="ZeroVM Web Dashboard (Server / Desktop)")
    parser.add_argument("--host", default=None,
                        help="Bind address (use 0.0.0.0 for LAN/Homelab access)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("ZEROVM_WEB_PORT") or "0"),
                        help="Listen port (default: 0 = random free port)")
    parser.add_argument("--token", default="", help="Custom access token (or set ZEROVM_WEB_TOKEN)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open a local browser automatically")
    parser.add_argument("--headless", action="store_true", help="Run in headless/TTY server mode")
    parser.add_argument("--ssl-cert", default=os.environ.get("ZEROVM_SSL_CERT", ""), help="TLS certificate path for HTTPS")
    parser.add_argument("--ssl-key", default=os.environ.get("ZEROVM_SSL_KEY", ""), help="TLS private key path for HTTPS")
    parser.add_argument("--http", action="store_true", help="Disable HTTPS (only behind a TLS reverse proxy or SSH tunnel)")
    parser.add_argument("--reset-accounts", action="store_true", help="Delete all accounts and create a new one")
    return parser.parse_args()


class QuietHTTPServer(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        _, exc, _ = sys.exc_info()
        if isinstance(exc, (ssl.SSLError, ConnectionError, TimeoutError, EOFError, OSError)):
            return
        super().handle_error(request, client_address)


_HTTP_SERVER = None


def main():
    global BIND_HOST, TOKEN, SECURE, _HTTP_SERVER
    args = parse_web_args()
    if args.headless:
        os.environ["ZEROVM_HEADLESS"] = "1"
    TOKEN = args.token.strip() if args.token else _load_or_create_web_token()
    BIND_HOST = args.host or os.environ.get("ZEROVM_WEB_HOST") or "127.0.0.1"
    migrate_old_layout()
    server = QuietHTTPServer((BIND_HOST, args.port), Handler)
    _HTTP_SERVER = server
    if args.reset_accounts:
        reset_accounts()
    if bool(args.ssl_cert) != bool(args.ssl_key):
        sys.exit("--ssl-cert and --ssl-key must be given together")
    scheme = "http"
    if not args.http:
        pair = (args.ssl_cert, args.ssl_key) if args.ssl_cert else ensure_cert()
        if not pair:
            # Sertifika yoksa yalnızca bu bilgisayara açık arayüz HTTP ile çalışır; ağda şifresiz açılmaz
            if BIND_HOST not in ("127.0.0.1", "localhost"):
                sys.exit("HTTPS certificate could not be created: install OpenSSL, pass --ssl-cert/--ssl-key, or use --http.")
            print("[!] OpenSSL not found or failed; using HTTP on this computer only.", flush=True)
    if not args.http and pair:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(certfile=pair[0], keyfile=pair[1])
        # el sıkışma istek iş parçacığında yapılsın; yavaş bir istemci diğerlerini bekletmesin
        server.socket = ctx.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
        scheme, SECURE = "https", True
    local_url = f"{scheme}://127.0.0.1:{server.server_port}/?token={TOKEN}"
    lan_url = f"{scheme}://{get_lan_ip()}:{server.server_port}/?token={TOKEN}" if BIND_HOST == "0.0.0.0" else ""
    display_url = lan_url or local_url
    print(tr("ZeroVM arayüzü: {}\nVeri klasörü: {}\nKapatmak için Ctrl+C veya arayüzdeki 'Çıkış' düğmesi.").format(display_url, core.HOME_DIR), flush=True)
    if lan_url and lan_url != local_url:
        print(f"Localhost: {local_url}", flush=True)
    elif is_headless() and BIND_HOST == "127.0.0.1":
        print(f"SSH Tunnel: ssh -L {server.server_port}:127.0.0.1:{server.server_port} <user>@{get_lan_ip()}", flush=True)
    _ensure_docker_in_path()
    with contextlib.redirect_stdout(LogWriter()):
        if not os.path.exists(core.ENV_READY_FLAG):
            resume_after_reboot = False
            if os.path.isfile(core.WELCOME_DONE_FLAG):
                try:
                    with open(core.WELCOME_DONE_FLAG, "r", encoding="utf-8") as f:
                        resume_after_reboot = (f.read().strip() == "reboot")
                    if not resume_after_reboot:
                        os.remove(core.WELCOME_DONE_FLAG)
                except OSError:
                    pass
            if resume_after_reboot:
                print(tr('[*] Önceki kurulum devam ettiriliyor...'))
                run_setup(first_run_setup)
            else:
                print(tr('[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...'))
            welcome_data(not resume_after_reboot)
        elif not uses_docker():
            pass
        elif shutil.which("docker"):
            run_job(lambda: ensure_docker(docker_cmd()))
        else:
            print(tr("[!] Docker bulunamadı. 'Ortamı Kur' düğmesine basın."))
        if not args.no_browser and not is_headless():
            open_url(local_url, lan_url=lan_url or None)
        threading.Thread(target=auto_backup_loop, daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    try:
        main()
    except BaseException as e:
        # Windows'ta çift tıklayınca pencere, hata okunamadan kapanmasın
        if (os.name == "nt" and len(sys.argv) == 1 and sys.stdin and sys.stdin.isatty()
                and not isinstance(e, KeyboardInterrupt) and getattr(e, "code", 1) not in (0, None)):
            if isinstance(e, SystemExit):
                print(e.code)
            else:
                sys.excepthook(*sys.exc_info())
            input("\nEnter...")
        raise
