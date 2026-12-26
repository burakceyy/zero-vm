"""ZeroVM web arayüzü (zerovm_core modülüne bağımlıdır)."""
import argparse
import contextlib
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
    for line in proc.stdout:
        print(line, end="")
    return proc.wait()


core.STREAM_FN = stream


def setup_linux():
    distro = get_os_info()[1]
    if distro == "termux":
        if not (shutil.which("qemu-system-aarch64") or shutil.which("qemu-system-x86_64")):
            stream(["pkg", "update", "-y"])
            stream(["pkg", "install", "-y", "qemu-system-x86-64-headless", "qemu-system-aarch64-headless", "qemu-system-arm-headless", "qemu-utils", "curl"])
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        print(tr('[+] Termux kurulumu tamamlandı.'))
        return
    headless = is_headless()
    if shutil.which("docker"):
        install = "true"
    elif distro in LINUX_PACKAGES:
        install = LINUX_PACKAGES[distro]
        if headless and distro in ("ubuntu", "debian"):
            install = "DEBIAN_FRONTEND=noninteractive apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io qemu-kvm"
        elif headless:
            install = install.replace(" freerdp", "")
    else:
        print(tr("[!] {}: otomatik kurulum yok. Docker'ı dağıtımınızın belgelerine göre kurun.").format(distro))
        return
    if not is_admin():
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
    script = f"""set -e
{install}
if command -v systemctl >/dev/null; then systemctl enable --now docker
else rc-update add docker default; rc-service docker start; fi
usermod -aG docker "$1"
if getent group kvm >/dev/null; then usermod -aG kvm "$1"; fi
"""
    cmd = cmd_prefix + ["sh", "-c", script, "sh", getpass.getuser()]
    if stream(cmd) == 0:
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        print(tr("\n[+] Kurulum tamam. Grup izinleri için OTURUMU KAPATIP AÇIN, sonra ZeroVM'i yeniden başlatın."))
    else:
        print(tr('\n[!] Kurulum tamamlanamadı.'))


def setup_windows(rec_ram, rec_cpu):
    global _NEED_REBOOT
    _NEED_REBOOT = False
    _ensure_docker_in_path()
    print(tr('[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...'))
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
        if need_docker and not shutil.which("docker") and shutil.which("winget"):
            stream(["winget", "install", "-e", "--id", "Docker.DockerDesktop",
                    "--accept-package-agreements", "--accept-source-agreements"])
            _ensure_docker_in_path()
        if not ok and need_docker and not shutil.which("docker"):
            print(tr('[!] Docker Desktop kurulamadı.'))

    wsl_ok = False
    if _wsl_ready():
        if config_changed:
            subprocess.run(["wsl", "--shutdown"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
        distro = ensure_wsl_ubuntu()
        wsl_ok = bool(distro) and ensure_wsl_qemu(distro)
    else:
        need_reboot = True

    exe = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"
    docker_ok = False
    if not need_reboot and os.path.exists(exe):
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

    if wsl_ok or docker_ok or shutil.which("docker"):
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
        if os.path.isfile(core.WELCOME_DONE_FLAG):
            try:
                os.remove(core.WELCOME_DONE_FLAG)
            except OSError:
                pass
        _WELCOME_CACHE.clear()
        print(tr('[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.'))


def setup_macos():
    _ensure_docker_in_path()
    print(tr('[*] Tüm macOS bağımlılıkları kuruluyor (Homebrew, Docker, QEMU, FreeRDP)...'))
    has_brew = _install_homebrew_macos()
    if has_brew:
        pkgs = []
        if not shutil.which("qemu-system-x86_64") or not shutil.which("qemu-system-aarch64"):
            pkgs.append("qemu")
        if not shutil.which("websockify"):
            pkgs.append("websockify")
        if not native_novnc_dir():
            pkgs.append("novnc")
        if not find_rdp_bin():
            pkgs.append("freerdp")
        if pkgs:
            print(tr('[*] Homebrew üzerinden QEMU / noVNC / websockify kuruluyor...'))
            stream(["brew", "install", *pkgs])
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
        print(tr('[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.'))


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


PAGE = r"""<!doctype html><html lang="__LANG__"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark light"><title>ZeroVM</title>
<style>
:root{color-scheme:dark light;--bg:#111317;--side:#16181d;--surf:#1a1d23;--hover:#22262d;--line:#2a2f38;--text:#e7e9ec;--mute:#8d95a1;--a:#6ea8fe;--a-ink:#0b1220;--ok:#43b581;--warn:#d9a441;--bad:#ea6a73;--mono:ui-monospace,"Cascadia Mono",Consolas,Menlo,monospace}
@media(prefers-color-scheme:light){:root{--bg:#f6f7f9;--side:#eceef2;--surf:#fff;--hover:#e4e7ed;--line:#d8dce3;--text:#1b1e24;--mute:#68707d;--a:#2b6cdf;--a-ink:#fff;--ok:#1f9d63;--warn:#b7791f;--bad:#c93c47}}
*{box-sizing:border-box;margin:0}
body{font:14px/1.45 "Segoe UI Variable Text","Segoe UI",-apple-system,"SF Pro Text",Inter,Roboto,"Helvetica Neue",sans-serif;background:var(--bg);color:var(--text);display:grid;grid-template-columns:264px 1fr;height:100vh;-webkit-font-smoothing:antialiased}
body.bye{display:grid;grid-template-columns:1fr;place-items:center;color:var(--mute)}
svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;flex:none}
:focus-visible{outline:2px solid var(--a);outline-offset:2px}

/* kenar çubuğu */
aside{background:var(--side);border-right:1px solid var(--line);padding:18px 12px 12px;display:flex;flex-direction:column;min-height:0}
.brand{display:flex;align-items:center;gap:10px;font-size:16px;font-weight:600;padding:0 6px 16px;letter-spacing:.01em}
.mark{width:14px;height:19px;border:2.5px solid var(--a);border-radius:50%}
aside .wide{width:100%;justify-content:center;flex:none}
aside>.brand,#q{flex:none}
aside{overflow-y:auto}
#q{margin:10px 0 0}
#list{flex:1;overflow:auto;margin:10px -4px 0;padding:0 4px;min-height:80px}
.vm{display:grid;grid-template-columns:30px 1fr;gap:11px;align-items:center;padding:9px 10px;border-radius:7px;cursor:pointer;position:relative}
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
.foot{border-top:1px solid var(--line);margin:8px -12px 0;padding:12px 12px 0;display:flex;flex-direction:column;gap:2px}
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
.scroll{flex:1;overflow:auto;padding:28px 36px}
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
.kv{display:grid;grid-template-columns:104px 1fr;column-gap:12px}
.kv dt,.kv dd{padding:8px 0;border-top:1px solid var(--line);margin:0}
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
.tools{margin-top:24px}.tools .bar{margin:8px 0 0}
.welcome{padding:72px 0;max-width:420px}.welcome h2{font-size:22px;font-weight:600}.welcome p{color:var(--mute);margin:8px 0 20px}
body.onboard{display:block;overflow:auto}
body.onboard aside,body.onboard main{display:none}
#welcome-screen{max-width:960px;margin:0 auto;padding:36px 24px}
#welcome-screen[hidden]{display:none}
#welcome-screen .top{display:flex;align-items:center;gap:14px;margin-bottom:18px}
#welcome-screen .top select{width:auto;min-width:140px}
#w-log{margin-top:16px;background:var(--side);border:1px solid var(--line);border-radius:10px;height:140px}
.pbar{margin:10px 20px 6px;display:flex;flex-direction:column;gap:5px}
.pbar[hidden]{display:none}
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

@media(max-width:760px){body{display:block;height:auto}aside{border-right:0;border-bottom:1px solid var(--line)}main{display:block}.scroll{padding:20px 16px}}

/* yenilenen görünüm */
:root{--bg:#0e1321;--side:#121829;--surf:#171f33;--hover:#202a43;--line:#29344f;--text:#e8edf8;--mute:#93a0bd;--a:#5eead4;--a-ink:#06211d;--ok:#4ade80;--warn:#fbbf24;--bad:#fb7185}
@media(prefers-color-scheme:light){:root{--bg:#f2f4fa;--side:#fff;--surf:#fff;--hover:#e9edf7;--line:#dbe1ee;--text:#151b2c;--mute:#5d6884;--a:#0f766e;--a-ink:#fff;--ok:#15803d;--warn:#a16207;--bad:#be123c}}
body{grid-template-columns:280px 1fr}
aside{padding:20px 14px 14px}
.brand{font-size:19px;font-weight:700;gap:12px}
.mark{width:22px;height:18px;border:2px solid var(--a);border-radius:5px;box-shadow:inset 0 -5px 0 color-mix(in srgb,var(--a) 35%,transparent)}
button,.btn{height:36px;border-radius:9px;padding:0 14px}
.ico{width:32px;height:32px;padding:0}
input,select{height:38px;border-radius:9px;padding:0 12px}
.primary{box-shadow:0 4px 14px color-mix(in srgb,var(--a) 25%,transparent)}
.vm{border-radius:11px;padding:10px;margin-bottom:4px;border:1px solid transparent}
.vm.on{background:color-mix(in srgb,var(--a) 11%,transparent);border-color:color-mix(in srgb,var(--a) 35%,transparent)}
.vm.on::before{display:none}
.running{box-shadow:0 0 8px var(--ok)}
.foot details summary{cursor:pointer;color:var(--mute);padding:8px 14px;border-radius:9px}
.foot details summary:hover{background:var(--hover);color:var(--text)}
.foot details{max-height:30vh;overflow:auto}
.nav{height:32px;flex:none}
.scroll{padding:30px clamp(18px,3vw,44px)}
#view{max-width:1120px;margin:0 auto}
#view .head{gap:18px;padding:22px 24px;border:1px solid var(--line);border-radius:18px;background:radial-gradient(120% 160% at 0 0,color-mix(in srgb,var(--a) 14%,transparent),transparent 60%),var(--surf)}
.head h2{font-size:28px;font-weight:700;letter-spacing:-.02em}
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
/* sahne: yüzen paneller ve efektler */
body{padding:14px;gap:14px;background:var(--bg);isolation:isolate}
body::before{content:"";position:fixed;inset:-20%;z-index:-1;pointer-events:none;background:radial-gradient(35% 40% at 20% 20%,#6d5dfc55,transparent),radial-gradient(30% 40% at 80% 25%,#14b8a644,transparent),radial-gradient(40% 35% at 60% 85%,#ec489933,transparent);animation:aurora 18s ease-in-out infinite alternate}
@keyframes aurora{to{transform:translate(6%,-5%) rotate(8deg) scale(1.1)}}
aside,main,#con{background:color-mix(in srgb,var(--side) 72%,transparent);backdrop-filter:blur(22px) saturate(140%)}
aside,main{border:1px solid color-mix(in srgb,var(--text) 11%,transparent);border-radius:22px;box-shadow:0 20px 50px #0004}
main{overflow:hidden}
#con{margin:0 12px 12px;border:1px solid var(--line);border-radius:14px}
#con summary::after{content:"● ● ●";margin-left:auto;font-size:9px;letter-spacing:3px;color:var(--mute)}
.mark{animation:glow 3s ease-in-out infinite}
@keyframes glow{50%{box-shadow:0 0 18px var(--a)}}
.primary{position:relative;overflow:hidden;border:0;background:linear-gradient(110deg,#5eead4,#a5b4fc,#f0abfc,#5eead4);background-size:250% 100%;color:#10142a;animation:flow 6s linear infinite}
.primary:not(:disabled):hover{background:linear-gradient(110deg,#5eead4,#a5b4fc,#f0abfc,#5eead4);background-size:250% 100%;color:#10142a}
@keyframes flow{to{background-position:-250% 0}}
button:not(:disabled),.btn{transition:transform .18s,box-shadow .18s,background-color .18s}
button:not(:disabled):hover,.btn:hover{transform:translateY(-2px);box-shadow:0 8px 20px #0004}
button:not(:disabled):active{transform:scale(.95)}
.vm{transition:transform .2s,background .2s}.vm:hover{transform:translateX(5px)}
.running{animation:pulse 1.8s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 #4ade80aa}100%{box-shadow:0 0 0 9px #4ade8000}}
#view{display:flex;flex-direction:column}
#view>*{flex:none}
#view .head{position:relative;min-height:190px;padding:30px 260px 30px 30px;overflow:hidden}
.head::before,.head::after{content:"";position:absolute;right:34px}
.head::before{top:28px;width:190px;height:116px;border:7px solid #05070f;border-radius:14px;background:#111827;box-shadow:0 0 0 1px var(--line),0 18px 30px #0006}
.head::after{top:151px;right:94px;width:70px;height:10px;border-radius:8px 8px 3px 3px;background:var(--line)}
.head:has(.dot.running)::before{background:repeating-linear-gradient(#0000 0 3px,#0003 3px 4px),linear-gradient(120deg,#6d5dfc,#14b8a6,#ec4899,#6d5dfc);background-size:auto,300% 100%;box-shadow:0 0 45px #6d5dfc99;animation:screen 7s linear infinite}
@keyframes screen{to{background-position:0 0,-300% 0}}
.head:has(.dot.paused)::before{background:#78591a}
.panel,#view .head{--x:50%;--y:-200px}
.panel{background:radial-gradient(320px at var(--x) var(--y),color-mix(in srgb,var(--a) 16%,transparent),transparent 70%),color-mix(in srgb,var(--surf) 80%,transparent);transition:border-color .25s,box-shadow .25s}
.panel:hover{border-color:color-mix(in srgb,var(--a) 55%,transparent);box-shadow:0 14px 34px #0004}
#view>.bar{order:9;position:sticky;bottom:0;z-index:5;justify-content:center;margin:22px auto 0;border-radius:99px;backdrop-filter:blur(18px);background:color-mix(in srgb,var(--surf) 80%,transparent);box-shadow:0 14px 40px #0006}
#view>.bar button{border-radius:99px}#view>.bar .sp{display:none}
#view.enter>*:not(.bar){animation:rise .55s cubic-bezier(.2,.8,.2,1) both}
#view.enter>*:nth-child(3){animation-delay:.1s}
#view.enter>*:nth-child(n+4){animation-delay:.18s}
@keyframes rise{from{opacity:0;transform:translateY(24px) scale(.97)}}
dialog[open]{animation:pop .3s cubic-bezier(.2,1.4,.4,1)}
@keyframes pop{from{opacity:0;transform:scale(.88)}}
/* ince ayrıntılar */
body::after{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background-image:radial-gradient(color-mix(in srgb,var(--text) 14%,transparent) 1px,transparent 1.5px);background-size:26px 26px;mask-image:linear-gradient(#000,transparent 85%)}
#view .head{background:radial-gradient(90% 150% at 100% 50%,color-mix(in srgb,var(--os,var(--a)) 38%,transparent),transparent 65%),color-mix(in srgb,var(--surf) 78%,transparent);border-color:color-mix(in srgb,var(--os,var(--a)) 45%,transparent)}
.head h2{font-size:clamp(28px,3.4vw,42px);line-height:1.1;background:linear-gradient(100deg,var(--text) 35%,var(--os,var(--a)));-webkit-background-clip:text;background-clip:text;color:transparent}
.head .osi.lg{width:76px;height:76px;border-radius:22px;box-shadow:0 12px 34px color-mix(in srgb,var(--c) 55%,transparent);animation:float 4s ease-in-out infinite}
@keyframes float{50%{transform:translateY(-7px)}}
.vm{background:color-mix(in srgb,var(--surf) 55%,transparent)}
.vm.on{box-shadow:inset 3px 0 0 var(--a),0 8px 22px color-mix(in srgb,var(--a) 18%,transparent)}
.ports span{padding:3px 10px;border-radius:99px;border:1px solid var(--line);background:var(--bg)}
.ports{gap:6px}
.meter{height:8px;margin-top:8px;border-radius:99px;background:var(--line);overflow:hidden}
.meter i{display:block;height:100%;border-radius:inherit;background:linear-gradient(90deg,#5eead4,#a5b4fc,#f0abfc);box-shadow:0 0 12px #a5b4fc;animation:fill 1s ease-out}
@keyframes fill{from{width:0}}
.ripple{position:fixed;z-index:99;width:14px;height:14px;margin:-7px;border-radius:50%;border:2px solid var(--a);pointer-events:none;animation:ripple .6s ease-out forwards}
@keyframes ripple{to{transform:scale(6);opacity:0}}
::-webkit-scrollbar{width:9px;height:9px}::-webkit-scrollbar-thumb{background:color-mix(in srgb,var(--a) 35%,transparent);border-radius:99px}
@media(max-width:1000px){#view .head{padding-right:30px}.head::before,.head::after{display:none}}
@media(max-width:760px){body{padding:8px}main{margin-top:8px}#view>.bar{border-radius:18px}}
/* temalar */
:root{--g1:#6d5dfc;--g2:#14b8a6;--g3:#ec4899}
:root[data-theme]{color-scheme:dark;--a-ink:#08101c;--text:#f1f3fb;--mute:#a0a8c0;--ok:#4ade80;--warn:#fbbf24;--bad:#fb7185}
:root[data-theme=oled]{--bg:#000;--side:#0a0a0c;--surf:#121216;--hover:#1d1d24;--line:#2b2b35;--a:#e5e7eb;--g1:#333a55;--g2:#1f4a4a;--g3:#3b2148}
:root[data-theme=synth]{--bg:#160a2b;--side:#1f0f3b;--surf:#2a154a;--hover:#3a1e63;--line:#4c2a7d;--a:#ff6ad5;--g1:#ff2fb3;--g2:#00d5ff;--g3:#ff9e2c}
:root[data-theme=forest]{--bg:#07150f;--side:#0c1f16;--surf:#12291e;--hover:#1a3829;--line:#27503b;--a:#86efac;--g1:#16a34a;--g2:#0d9488;--g3:#a3e635}
:root[data-theme=sunset]{--bg:#1c0e10;--side:#271416;--surf:#331a1c;--hover:#452325;--line:#613233;--a:#fdba74;--g1:#f97316;--g2:#e11d48;--g3:#facc15}
:root[data-theme=light]{color-scheme:light;--bg:#eef1f9;--side:#fff;--surf:#fff;--hover:#e6eaf6;--line:#d5dcee;--text:#151b2c;--mute:#5b6785;--a:#4f46e5;--a-ink:#fff;--g1:#a5b4fc;--g2:#99f6e4;--g3:#fbcfe8}
body::before{background:radial-gradient(35% 40% at 20% 20%,color-mix(in srgb,var(--g1) 40%,transparent),transparent),radial-gradient(30% 40% at 80% 25%,color-mix(in srgb,var(--g2) 35%,transparent),transparent),radial-gradient(40% 35% at 60% 85%,color-mix(in srgb,var(--g3) 28%,transparent),transparent)}
/* yerleşim */
#custom{margin-left:auto}#menu{display:none}
.sw{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.sw button[aria-pressed=true]{border-color:var(--a);box-shadow:0 0 0 2px var(--a)}
.sw i{width:14px;height:14px;border-radius:50%}
.ord{display:flex;align-items:center;gap:6px;margin-top:6px}.ord span{flex:1}
@media(min-width:761px){
html[data-side=right] body{grid-template-columns:1fr 280px}html[data-side=right] aside{order:2}
html[data-log=right] main{flex-direction:row}html[data-log=right] .scroll{min-width:0}html[data-log=right] #con{width:300px;margin:12px 12px 12px 0;overflow:auto}html[data-log=right] #con pre{height:calc(100vh - 110px)}}
html[data-log=off] #con{display:none}

html[data-cols="1"] .cols{grid-template-columns:1fr}
@media(min-width:1200px){html[data-cols="3"] .cols{grid-template-columns:repeat(3,minmax(0,1fr))}}
/* mobil */
@media(max-width:760px){
body{display:block;height:100dvh;padding:8px}
main{height:100%;margin:0}
aside{position:fixed;z-index:20;inset:8px auto 8px 8px;width:min(310px,86vw);overflow:auto;transform:translateX(-115%);transition:transform .3s;background:var(--side)}
body.open aside{transform:none}
#list{flex:none;max-height:45vh}
#menu{display:inline-flex;position:fixed;z-index:30;right:18px;top:18px;background:var(--surf)}
.scroll{padding:56px 10px 16px}
.cols{grid-template-columns:minmax(0,1fr)}
#view .head{padding:18px;min-height:0;flex-wrap:wrap}
#view>.bar{flex-wrap:nowrap;justify-content:flex-start;overflow-x:auto;max-width:100%;width:100%}
#view>.bar button{flex:none}
button,.btn{height:42px}
dialog .duo,dialog .trio{grid-template-columns:1fr}}
body.onboard #menu{display:none}
/* rötuş: efektler seçili temanın renklerini kullanır */
.primary,.primary:not(:disabled):hover,.meter i{background-image:linear-gradient(110deg,color-mix(in srgb,var(--g1) 45%,#fff),color-mix(in srgb,var(--g2) 45%,#fff),color-mix(in srgb,var(--g3) 45%,#fff),color-mix(in srgb,var(--g1) 45%,#fff));background-size:250% 100%;color:#10142a}
.head:has(.dot.running)::before{background:repeating-linear-gradient(#0000 0 3px,#0003 3px 4px),linear-gradient(120deg,var(--g1),var(--g2),var(--g3),var(--g1));background-size:auto,300% 100%;box-shadow:0 0 45px color-mix(in srgb,var(--g1) 60%,transparent)}
aside,main{box-shadow:0 24px 60px #0005,inset 0 1px 0 color-mix(in srgb,#fff 10%,transparent)}
.panel,#view .head{box-shadow:inset 0 1px 0 color-mix(in srgb,#fff 8%,transparent)}
.panel:hover{transform:translateY(-3px)}
.panel{transition:transform .25s,border-color .25s,box-shadow .25s}
.panel h3{display:flex;align-items:center;gap:9px}
.panel h3::before{content:"";width:4px;height:16px;border-radius:4px;background:linear-gradient(var(--g1),var(--g3))}
body,aside,main,.panel,.vm,button,input,select{transition-property:background-color,border-color,color,transform,box-shadow;transition-duration:.25s}
::selection{background:color-mix(in srgb,var(--a) 40%,transparent)}
.res{margin-top:12px}.res p{display:flex;justify-content:space-between;gap:10px;font-size:13px}
.res svg.spark{width:100%;height:40px;margin-top:4px;stroke:var(--a);stroke-width:2}
.res.warn .meter i{background:var(--bad)}
/* oran ve hizalama */
#view{max-width:1240px;margin:0 auto;width:100%}
#view .head{min-height:128px;padding:20px 190px 20px 24px;margin-bottom:14px;align-items:center}
.head .osi.lg{width:64px;height:64px;border-radius:18px}
.head h2{font-size:clamp(24px,2.4vw,32px)}
.head::before{top:calc(50% - 46px);right:28px;width:132px;height:80px;border-width:5px;border-radius:10px}
.head::after{top:calc(50% + 39px);right:69px;width:50px;height:6px}
#view>.bar{order:0;position:static;margin:0 0 14px;padding:8px;gap:8px;width:100%;justify-content:flex-start;border-radius:16px;box-shadow:none}
html[data-dock=bottom] #view>.bar{order:9;position:sticky;bottom:0;margin:14px 0 0;background:var(--surf)}
.cols{gap:14px;align-items:start}
.panel>header{min-height:48px;padding:6px 10px 6px 16px}
.panel .body{padding:6px 16px 16px}
.kv{grid-template-columns:96px minmax(0,1fr)}
.ports span{padding:2px 9px;white-space:nowrap}
@media(max-width:1000px){#view .head{padding-right:24px}}
@media(max-width:760px){#view .head{padding:16px;min-height:0}.head .osi.lg{width:48px;height:48px}#view>.bar{overflow-x:auto;flex-wrap:nowrap}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}

/* yenilenen görünüm */
:root{--bg:#0e141b;--side:#121a23;--surf:#17212c;--hover:#1f2c3a;--line:#283747;--text:#e8eef4;--mute:#8fa1b3;--a:#4fd1c5;--a-ink:#06201d}
@media(prefers-color-scheme:light){:root{--bg:#f2f5f8;--side:#e8eef3;--surf:#fff;--hover:#dde6ee;--line:#d3dde6;--text:#14202b;--mute:#586a7b;--a:#0f766e;--a-ink:#fff}}
button,.btn,input,select{border-radius:9px;transition:background-color .15s,border-color .15s,filter .15s}
button:hover,.btn:hover{filter:brightness(1.08)}
input:focus,select:focus{border-color:var(--a)}
.panel{border-radius:14px;overflow:hidden;box-shadow:0 10px 28px -20px #000a}
.panel>header{background:color-mix(in srgb,var(--hover) 45%,transparent)}
.vm{border-radius:10px}.vm.on{background:color-mix(in srgb,var(--a) 14%,transparent)}
.brand{font-size:19px;letter-spacing:-.01em}.mark{box-shadow:0 0 14px color-mix(in srgb,var(--a) 60%,transparent)}
dialog{border-radius:16px;box-shadow:0 30px 80px -20px #000c}dialog::backdrop{background:#05090dbb;backdrop-filter:blur(3px)}
*{scrollbar-width:thin;scrollbar-color:var(--line) transparent}
.me{display:flex;align-items:center;justify-content:flex-start;gap:12px;width:100%;flex:none;margin-top:8px;padding:8px;background:transparent;border-color:transparent}
.av{display:grid;place-items:center;width:38px;height:38px;border-radius:50%;background:var(--hover);border:1px solid var(--line)}.av svg{width:20px;height:20px}
.acc{display:flex;flex-direction:column;gap:10px;padding:22px;width:min(340px,80vw)}.acc label{display:flex;flex-direction:column;gap:4px;color:var(--mute)}
#accerr{color:var(--bad)}.user .admin{display:none}
.foot summary:focus-visible{outline-offset:-2px;border-radius:9px}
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
</style><body class="__ONBOARD__">
<aside>
<div class="brand"><span class="mark"></span>ZeroVM</div>
<button class="primary wide" data-i="plus" onclick="newVM()">Yeni sistem</button>
<input id="q" type="search" placeholder="Sistem ara" aria-label="Sistem ara" oninput="draw()">
<div id="list"></div>
<nav class="foot">
 <div class="lbl">Yedekten geri yükle</div>
 <div class="restore"><select id="bk" aria-label="Yedek"></select><button onclick="restoreBk()" data-i="undo">Yükle</button></div>
 <details><summary>Araçlar</summary>
 <button class="nav" data-free data-i="term" onclick="openActivity()">İşlem kaydı ve otomatik yedek</button>
 <button class="admin nav" data-i="folder" onclick="act('open_home')">ZeroVM klasörü</button>
 <button class="admin nav" data-i="up" onclick="act('fetch_icons')">Logoları indir</button>
 <button class="admin nav" data-i="disc" onclick="act('open_icons')">Logo klasörü</button>
 <button class="admin nav" data-i="trash" onclick="ask('Tüm logolar silinecek (harf rozetine dönülür).')&&act('delete_icons')">Logoları sil</button>
 <button id="res-btn" class="admin nav" data-i="chart" onclick="act('stats')">Kaynak kullanımı</button>
 </details>
 <button class="nav" data-i="sliders" onclick="appSettings()">Ayarlar</button>
 <button class="admin nav danger" data-i="trash" onclick="ask('ZeroVM klasöründeki her şey silinecek: sistemler, diskler, anlık görüntüler, paylaşılan dosyalar, yedekler ve logolar!')&&act('uninstall')">Tamamen kaldır</button>
 <button class="admin nav" data-i="power" onclick="act('quit')">Çıkış</button>
</nav>
<button type="button" class="me" onclick="openAcc(this)" aria-haspopup="dialog"><span class="av"><svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg></span><span>__DISPLAY__</span></button>
</aside>
<main><div class="scroll"><div id="view"></div></div>
<details id="con" open><summary>Günlük<i id="busy" class="spin" hidden></i><span class="sp"></span><button type="button" class="ghost" style="padding:2px 8px;font-size:12px" onclick="event.preventDefault();event.stopPropagation();act('clear_log')">Temizle</button></summary><div id="pbar" class="pbar" hidden><div class="pbar-meta"><span id="pbar-lbl"></span><span id="pbar-pct"></span></div><div class="pbar-track"><div id="pbar-fill" class="pbar-fill"></div></div></div><pre id="log"></pre></details></main>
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
<label>__T_NEW__<span class="fld"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M14 9l2 2"/></svg><input name="password" type="password" data-strong minlength="12" maxlength="128" autocomplete="new-password"></span></label>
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
const EN_JS={"İşlem kaydı ve otomatik yedek": "Activity log and auto backup","Otomatik yedek": "Auto backup","Kapalı sistemler yedeklenir. Panel açık olmalıdır.": "Powered-off systems are backed up. The panel must be running.","Kaç saatte bir (0 = kapalı)": "Every N hours (0 = off)","Saklanacak kopya": "Copies to keep","İşlem kaydı": "Activity log","Henüz işlem kaydı yok.": "No activity yet.","Temizle": "Clear","Bilgisayarı Yeniden Başlat": "Restart Computer","Bilgisayar yeniden başlatılacak.": "The computer will be restarted.","Kurulum Dizini (isteğe bağlı)": "Install Directory (optional)","Varsayılan": "Default","Akıcı": "Smooth","Yavaş (KVM kapalı / düşük kaynak)": "Slow (KVM off / low resources)","Kısıtlı (16 GB+ RAM & Vulkan GPU önerilir)": "Limited (16 GB+ RAM & Vulkan GPU recommended)","Genel Ayarlar": "General Settings","Varsayılan RAM (GB)": "Default RAM (GB)","Varsayılan CPU": "Default CPU","Başlangıç Web Portu": "Base Web Port","Bağımlılıkları Kontrol Et / Kur": "Check / Install Dependencies","ZeroVM Karşılama ve İlk Kurulum": "ZeroVM Welcome & First-Time Setup","Sistem Özellikleri": "System Specifications","Gerekli Programlar ve Bağımlılıklar": "Required Programs & Dependencies","Akıcı Çalışacak Sanal Makineler": "Smoothly Supported Virtual Machines","Kurulum Konumu": "Installation Directory","ZeroVM Klasörü": "ZeroVM Folder","Klasör Seç...": "Browse...","Eksikleri Kur ve Başla": "Install Missing & Start","Başla": "Start","Kurulum tamamlandığında bu ekran bir daha gösterilmez.": "Once setup completes, this screen will not be shown again.","Yenile": "Refresh","Dil": "Language","İşletim Sistemi": "Operating System","Ekran Kartı": "Graphics (GPU)","Sanallaştırma": "Virtualization","AKTİF": "ACTIVE","KAPALI": "OFF","Bilinmiyor": "Unknown","Yeni sistem": "New system","Sistem ara": "Search systems","Yedekten geri yükle": "Restore from backup","Yedek": "Backup","Yükle": "Restore","ZeroVM klasörü": "ZeroVM folder","Logoları indir": "Download logos","Logo klasörü": "Logo folder","Logoları sil": "Delete logos","Kaynak kullanımı": "Resource usage","Ortamı kur": "Set up environment","Tamamen kaldır": "Uninstall completely","Çıkış": "Exit","Günlük": "Log","Henüz sistem yok.": "No systems yet.","Eşleşen sistem yok.": "No matching systems.","Henüz sistem yok": "No systems yet","Bir işletim sistemi seçerek ilk sanal makinenizi kurun.": "Install your first virtual machine by choosing an operating system.","Çalışıyor": "Running","Duraklatıldı": "Paused","Yeniden başlıyor": "Restarting","Kapalı": "Off","Başlat": "Start","Kapat": "Shut down","Yeniden başlat": "Restart","Devam ettir": "Resume","Duraklat": "Pause","Zorla kapat": "Force shut down","Donanım": "Hardware","Ayarlar": "Settings","Bellek": "Memory","İşlemci": "Processor","Portlar": "Ports","Yönlendirme": "Forwarding","yok": "none","Not": "Note","Anlık görüntüler": "Snapshots","Görüntü al": "Take snapshot","Henüz anlık görüntü yok.": "No snapshots yet.","Geri dön": "Revert","Sil": "Delete","Dosya paylaşımı": "File sharing","Klasörü aç": "Open folder","Dosyaları buraya bırakın": "Drop files here","Dosya seç": "Choose files","İndir": "Download","Araçlar": "Tools","Klonla": "Clone","Yedek al": "Back up","Günlükleri göster": "Show logs","Depolama klasörü": "Storage folder","İmajı güncelle": "Update image","ISO temizle": "Clean up ISO","Sistemi sil": "Delete system","Vazgeç": "Cancel","Kaydet": "Save","Oluştur": "Create","Ad": "Name","Yönlendirme (2222:22)": "Forwarding (2222:22)","Paylaşım": "Sharing","Açık": "On","Platform": "Platform","Özel ISO": "Custom ISO","Sürüm": "Version","Sistem adı": "System name","ISO bağlantısı (URL)": "ISO link (URL)","Web portu": "Web port","RDP portu": "RDP port","VNC portu": "VNC port","Yedek yok": "No backups","Yedek yok.": "No backups.","Anlık görüntü adı": "Snapshot name","Klonun adı": "Name of the clone","Klon": "Clone","ZeroVM kapatıldı. Sekmeyi kapatabilirsiniz.": "ZeroVM has been shut down. You can close this tab.",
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
"Mimari": "Architecture",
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
 play:'<polygon points="7 4 20 12 7 20 7 4"/>',stop:'<rect x="5" y="5" width="14" height="14" rx="2"/>',
 refresh:'<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',pause:'<rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/>',
 monitor:'<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
 sliders:'<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
 copy:'<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
 save:'<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>',up:'<path d="M12 15V4M7 9l5-5 5 5M4 21h16"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',camera:'<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
 folder:'<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 trash:'<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',term:'<path d="M4 17l6-5-6-5M12 19h8"/>',
 chart:'<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',power:'<path d="M12 3v9M6.4 6.4a8 8 0 1 0 11.2 0"/>',
 undo:'<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',box:'<path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
 disc:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/>',drive:'<rect x="3" y="14" width="18" height="6" rx="2"/><path d="M3 14l3-9h12l3 9M7 17h.01"/>'};
const ic=n=>`<svg viewBox="0 0 24 24" aria-hidden="true">${P[n]}</svg>`;
const LG={macos:['#8a93a6','M'],windows:['#2d7fd3','W'],android:['#3ddc84','A'],ios:['#111827','iOS'],ubuntu:['#e2622a','U'],ubuntus:['#e2622a','U'],kubuntu:['#2f8fd0','K'],xubuntu:['#4a6fd8','X'],
 mint:['#6bb34a','M'],zorin:['#2f9fd8','Z'],debian:['#c2335a','D'],fedora:['#3c6eb4','F'],arch:['#2a9ad4','A'],antix:['#c0392b','aX'],cachy:['#2fb5a0','C'],manjaro:['#35b57a','M'],
 gentoo:['#7a6bb8','G'],nixos:['#5277c3','N'],kali:['#3a6ea5','K'],tails:['#8a63d2','T'],suse:['#4fae3c','S'],mx:['#6b7686','MX'],alma:['#2f8f9d','A'],
 rocky:['#10b981','R'],centos:['#9a52c0','C'],slack:['#5c6aa0','S'],alpine:['#2377bd','A'],zima:['#3b82f6','Z'],freebsd:['#c4343c','F'],openbsd:['#d9a21b','O'],netbsd:['#e67e22','N']};
const osi=(id,name,fam,cls='',inner='')=>{const k=String(id).replace(/_klon\d+$/,'').replace(/_(arm64|armv7|i386)$/,'').replace(/^[a-z]+_/,'');
 const [c,t]=(fam==='macos'||fam==='windows'||fam==='android'||fam==='ios'?LG[fam]:fam==='custom'?null:LG[k])||['#7b8494',String(name||'?').trim().charAt(0).toUpperCase()];
 const ik=fam==='macos'||fam==='windows'||fam==='android'||fam==='ios'?fam:k,img=(S.icons||[]).includes(ik)?`<img src="/icon?token=${T}&key=${encodeURIComponent(ik)}&v=${S.iconv||0}" alt="" onload="this.parentNode.classList.add('has')" onerror="this.remove()">`:'';
 return `<span class="osi ${cls}" style="--c:${c}">${esc(t)}${img}${inner}</span>`};
document.querySelectorAll('[data-i]').forEach(e=>e.insertAdjacentHTML('afterbegin',ic(e.dataset.i)));
document.documentElement.lang=LANG;trDom(document.body);
async function openActivity(){try{const r=await api('/api/activity'),d=document.createElement('dialog');
 d.innerHTML=`<h3>${t('Otomatik yedek')}</h3><form method="dialog"><p class="hint">${t('Kapalı sistemler yedeklenir. Panel açık olmalıdır.')}</p><label>${t('Kaç saatte bir (0 = kapalı)')}<input name="h" type="number" min="0" max="720" value="${r.auto.hours}"></label><label>${t('Saklanacak kopya')}<input name="k" type="number" min="1" max="30" value="${r.auto.keep}"></label><div class="bar"><button data-free>${LANG==='en'?'Close':'Kapat'}</button><button type="button" class="primary" data-free data-save>${t('Kaydet')}</button></div><h3 style="padding:0">${t('İşlem kaydı')}</h3><div style="max-height:40vh;overflow:auto;font-size:12px">${r.entries.map(e=>`<div>${esc(e.time)} · <b>${esc(e.action)}</b> ${esc(e.target)} · ${esc(e.status)} ${esc(e.detail||'')}</div>`).join('')||t('Henüz işlem kaydı yok.')}</div></form>`;
 document.body.append(d);d.onclose=()=>d.remove();
 d.querySelector('[data-save]').onclick=async()=>{if(await act('auto_backup',{hours:d.querySelector('[name=h]').value,keep:d.querySelector('[name=k]').value},null))d.close()};
 d.showModal()}catch(x){alert(x.message)}}
let S={vms:[],catalog:[],backups:[]},sel=null,last='';
const ask=m=>confirm(t(m)+t(' Devam edilsin mi?'));
async function setLang(l){if(await act('set_lang',{lang:l}))location.reload()}
async function api(url,opt={}){const r=await fetch(url,{...opt,headers:{'X-Token':T}});if(r.status===403){location.reload()}const j=await r.json();if(!r.ok)throw Error(j.error);return j}
async function pickHome(targetId='w-home',applyHome=true){try{const el=$(targetId);const r=await api('/api/action',{method:'POST',body:JSON.stringify({action:'pick_home',id:null,data:{current:el?.value||'',apply:applyHome}})});if(r.path&&el)el.value=r.path;if(applyHome)poll()}catch(e){alert(e.message)}}
async function act(action,data,id=sel){return api('/api/action',{method:'POST',body:JSON.stringify({action,id:['create','restore','stats','setup','save_app_settings','welcome_install','refresh_welcome','pick_home','clear_log','reboot_pc','uninstall','quit','open_backups','open_home','open_icons','fetch_icons','delete_icons','set_lang'].includes(action)?null:id,data})}).then(r=>{if(action==='quit'){document.body.className='bye';document.body.textContent=t('ZeroVM kapatıldı. Sekmeyi kapatabilirsiniz.');return true}poll();return true}).catch(e=>{alert(e.message);return false})}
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
async function poll(){try{S=await api('/api/state');draw()}catch(e){}}
function named(action,title,value){const n=prompt(t(title),value);if(n)act(action,{name:n})}
function restoreBk(){$('bk').value?act('restore',{name:$('bk').value}):alert(t('Yedek yok.'))}
const panel=(title,action,body,attrs='')=>`<section class="panel" ${attrs}><header><h3>${title}</h3>${action}</header><div class="body">${body}</div></section>`;
function drawProg(p,prefix='pbar'){const box=$(prefix);if(!box)return;if(!p||!p.active){box.hidden=true;return}box.hidden=false;$(prefix+'-lbl').textContent=p.label||'';$(prefix+'-pct').textContent=p.total_mb>0?`${p.pct}% (${p.done_mb} / ${p.total_mb} MB)`:`${p.done_mb} MB`;$(prefix+'-fill').style.width=(p.total_mb>0?p.pct:35)+'%'}
function draw(){draw0();trDom(document.body)}
function draw0(){
 $('log').textContent=S.log;$('log').scrollTop=1e9;$('busy').hidden=!S.busy;
 drawProg(S.progress,'pbar');drawProg(S.progress,'w-pbar');
 if($('w-log')){$('w-log').textContent=S.log;$('w-log').scrollTop=1e9}
 document.querySelectorAll('button:not([data-free])').forEach(b=>b.disabled=S.busy);
 const key=JSON.stringify([S.first_run,S.welcome,S.vms,S.backups,S.busy,sel,$('q').value,S.icons,S.iconv]);if(key===last)return;last=key;
 document.body.classList.toggle('onboard',!!S.first_run);
 $('welcome-screen').hidden=!S.first_run;
 if(S.first_run&&S.welcome){
  const w=S.welcome,sp=w.specs,allOk=w.deps.every(d=>d.ok);
  const depRows=w.deps.map(d=>`<div class="item"><span>${esc(d.name)}</span><strong style="color:${d.ok?'#22c55e':'#ef4444'}">${d.ok?'✓':'✗'}</strong></div>`).join('');
  const recRows=w.recs.map(r=>`<div class="item"><span>${esc(r.name)}</span><small style="color:${r.ok?'#22c55e':'#f59e0b'}">${r.ok?'✓':'!'} ${esc(t(r.note))}</small></div>`).join('');
  $('welcome-screen').innerHTML=`<div class="top"><div class="brand" style="padding:0"><span class="mark"></span>ZeroVM</div><div><h2>ZeroVM Karşılama ve İlk Kurulum</h2><div class="sub"><span>Kurulum tamamlandığında bu ekran bir daha gösterilmez.</span></div></div><span class="sp"></span><select id="lang" aria-label="Dil / Language" onchange="setLang(this.value)"><option value="tr">Türkçe</option><option value="en">English</option></select><button class="ghost" onclick="act('refresh_welcome')">${ic('refresh')}Yenile</button></div>
  <div class="cols">
   ${panel('Sistem Özellikleri','',`<dl class="kv"><dt>İşletim Sistemi</dt><dd>${esc(sp.os)}</dd><dt>İşlemci</dt><dd>${esc(sp.cpu_name)} (${sp.cpu_cores})</dd><dt>Bellek</dt><dd>${sp.ram_gb} GB</dd><dt>Ekran Kartı</dt><dd>${esc(sp.gpu_name==='Bilinmiyor'?t('Bilinmiyor'):sp.gpu_name)}</dd><dt>Sanallaştırma</dt><dd>${sp.kvm?t('AKTİF'):t('KAPALI')}</dd></dl>`)}
   ${panel('Gerekli Programlar ve Bağımlılıklar','',depRows)}
   ${panel('Akıcı Çalışacak Sanal Makineler','',recRows)}
   ${panel('Kurulum Konumu','',`<label style="display:block;margin:8px 0">ZeroVM Klasörü<div style="display:flex;gap:8px;margin-top:6px"><input id="w-home" value="${esc(sp.home_dir)}" style="flex:1;margin:0"><button type="button" onclick="pickHome()">${ic('folder')}Klasör Seç...</button></div></label><div class="bar" style="margin:12px 0 0"><button class="primary" onclick="act('welcome_install',{home_dir:$('w-home').value})">${ic('play')}${allOk?'Başla':'Eksikleri Kur ve Başla'}</button>${w.need_reboot?`<button class="ghost" onclick="ask('Bilgisayar yeniden başlatılacak.')&&act('reboot_pc')">${ic('refresh')}Bilgisayarı Yeniden Başlat</button>`:''}</div>`)}
  </div>
  <div id="w-pbar" class="pbar" hidden><div class="pbar-meta"><span id="w-pbar-lbl"></span><span id="w-pbar-pct"></span></div><div class="pbar-track"><div id="w-pbar-fill" class="pbar-fill"></div></div></div>
  <pre id="w-log">${esc(S.log)}</pre>`;
  drawProg(S.progress,'w-pbar');
  $('lang').value=LANG;
  document.querySelectorAll('button:not([data-free])').forEach(x=>x.disabled=S.busy);return
 }
 if(!S.vms.some(v=>v.id===sel))sel=S.vms[0]?.id??null;
 $('bk').innerHTML=S.backups.length?S.backups.map(b=>`<option>${esc(b)}</option>`).join(''):'<option value="">Yedek yok</option>';
 const shown=S.vms.filter(v=>v.name.toLowerCase().includes($('q').value.toLowerCase()));
 $('list').innerHTML=shown.length?shown.map(v=>`<div class="vm ${v.id===sel?'on':''}" data-id="${esc(v.id)}" tabindex="0">${osi(v.id,v.name,v.family,'','<i class="dot '+esc(v.state)+'"></i>')}<div><b>${esc(v.name)}</b><small><span>${ST[v.state]||'Kapalı'}</span><span>${v.cfg.ram_gb} GB${v.arch==='arm64'?' · ARM64':''}</span></small></div></div>`).join(''):`<p class="empty">${S.vms.length?'Eşleşen sistem yok.':'Henüz sistem yok.'}</p>`;
 document.querySelectorAll('.vm').forEach(d=>{d.onclick=()=>{sel=d.dataset.id;draw()};d.onkeydown=e=>{if(e.key==='Enter')d.click()}});
 const v=S.vms.find(x=>x.id===sel);
 if(!v){$('view').innerHTML=`<div class="welcome"><h2>Henüz sistem yok</h2><p>Bir işletim sistemi seçerek ilk sanal makinenizi kurun.</p><button class="primary" onclick="newVM()">${ic('plus')}Yeni sistem</button></div>`;document.querySelectorAll('button:not([data-free])').forEach(x=>x.disabled=S.busy);return}
 const c=v.cfg,b=(a,t,k='',i='')=>`<button class="${k}" onclick="act('${a}')">${i?ic(i):''}${t}</button>`,sb=(a,t,k='',i='')=>`<button class="${k}" onclick="startVM('${a}')">${i?ic(i):''}${t}</button>`;
 const snaps=v.snapshots.length?v.snapshots.map((n,i)=>`<div class="item"><span>${esc(n)}</span><span class="acts"><button class="ico" title="Geri dön" aria-label="Geri dön" onclick="snap('snap_restore',${i})">${ic('undo')}</button><button class="ico danger" title="Sil" aria-label="Sil" onclick="snap('snap_delete',${i})">${ic('trash')}</button></span></div>`).join(''):'<p class="empty">Henüz anlık görüntü yok.</p>';
 const files=v.files.map(n=>`<div class="item"><span>${esc(n)}</span><a class="btn ico" title="İndir" aria-label="İndir" href="/download?token=${T}&id=${encodeURIComponent(v.id)}&name=${encodeURIComponent(n)}">${ic('save')}</a></div>`).join('');
 $('view').innerHTML=`<div class="head">${osi(v.id,v.name,v.family,'lg')}<div><h2>${esc(v.name)}</h2><div class="sub"><span class="badge"><span class="dot ${esc(v.state)}"></span>${ST[v.state]||'Kapalı'}</span><span class="path">${esc(v.path)}</span></div></div></div>
 <div class="bar">${sb('web','Başlat','primary','play')}${v.family==='ios'?sb('rdp','Safe Mode','','monitor'):sb('rdp','RDP / VNC','','monitor')}${b('stop','Kapat','','stop')}${b('restart','Yeniden başlat','','refresh')}${v.family==='ios'?'':(v.state==='paused'?b('unpause','Devam ettir','','play'):b('pause','Duraklat','','pause'))}<span class="sp"></span>
 <button class="ghost danger" onclick="ask('Zorla kapatmak veri kaybettirebilir.')&&act('kill')">${ic('power')}Zorla kapat</button></div>
 <div class="cols">
 ${panel('Donanım',`<button class="ghost" onclick="settings()">${ic('sliders')}Ayarlar</button>`,`<dl class="kv"><dt>Mimari</dt><dd>${esc(v.arch||'x86_64')}${(v.arch&&S.host?.arch&&v.arch!==S.host.arch&&!(v.arch==='i386'&&S.host.arch==='x86_64'))?` <small style="color:#f59e0b">(${t('Çapraz mimari (yavaş TCG modu)')})</small>`:''}</dd><dt>Bellek</dt><dd>${c.ram_gb} GB</dd><dt>İşlemci</dt><dd>${c.cpu_cores} çekirdek</dd><dt>Disk</dt><dd>${v.size} GB kullanılıyor, ${c.disk_gb} GB ayrıldı</dd><dt>QEMU Donanım</dt><dd class="mono">${esc(v.hw_summary||t('Varsayılan'))}</dd><dt>Ağ Erişimi</dt><dd class="mono">${c.lan_access?`${t('Yerel Ağ')}: <code>http://${esc(S.host?.lan_ip||'127.0.0.1')}:${c.web_port}</code>`:t('Yalnızca Localhost (127.0.0.1)')}</dd><dt>Portlar</dt><dd class="ports"><span>Web <code>${c.web_port}</code></span><span>RDP <code>${c.rdp_port}</code></span><span>VNC <code>${c.vnc_port}</code></span></dd><dt>Yönlendirme</dt><dd class="mono">${esc(c.extra_ports||'yok')}</dd><dt>Not</dt><dd>${esc(c.notes||'yok')}</dd></dl>`)}
 ${panel('Anlık görüntüler',`<button class="ghost" onclick="named('snap_take','Anlık görüntü adı',new Date().toLocaleDateString(LANG))">${ic('camera')}Görüntü al</button>`,snaps)}
 ${panel('Dosya paylaşımı',`<button class="ghost" onclick="act('open_shared')">${ic('folder')}Klasörü aç</button>`,`${files}<div class="drop">Dosyaları buraya bırakın<br><label class="btn">${ic('up')}Dosya seç<input type="file" multiple onchange="upload(this.files)"></label></div><small class="help">${esc(v.help)}</small>`,'id="drop"')}
 </div>
 <div class="tools"><div class="lbl">Araçlar</div><div class="bar"><button onclick="named('clone','Klonun adı',t('Klon'))">${ic('copy')}Klonla</button>${b('backup','Yedek al','','save')}${b('logs','Günlükleri göster','','term')}${b('open_storage','Depolama klasörü','','drive')}${b('update','İmajı güncelle','','refresh')}<button onclick="ask('Kurulum tamamen bittiyse silin.')&&act('cleanup')">${ic('disc')}ISO temizle</button><span class="sp"></span><button class="ghost danger" onclick="ask('Sistem ve anlık görüntüleri silinecek.')&&act('delete')">${ic('trash')}Sistemi sil</button></div></div>`;
 const d=$('drop');d.ondragover=e=>{e.preventDefault();d.classList.add('over')};d.ondragleave=()=>d.classList.remove('over');d.ondrop=e=>{e.preventDefault();d.classList.remove('over');upload(e.dataTransfer.files)};
 document.querySelectorAll('button:not([data-free])').forEach(x=>x.disabled=S.busy)}
function snap(a,i){const n=S.vms.find(v=>v.id===sel).snapshots[i];if(ask(`'${n}' ${t('için işlem yapılacak.')}`))act(a,{name:n})}
async function upload(files){const id=sel;for(const f of files){try{await api(`/upload?id=${encodeURIComponent(id)}&name=${encodeURIComponent(f.name)}`,{method:'POST',body:f})}catch(e){alert(e.message)}}poll()}
function form(title,fields,save,ok='Kaydet'){const d=$('dlg');d.innerHTML=`<h3>${title}</h3><form method="dialog">${fields}<div class="bar"><button class="ghost" value="no" formnovalidate>Vazgeç</button><button class="primary" value="ok">${ok}</button></div></form>`;
 trDom(d);d.returnValue='';d.onclose=()=>{if(d.returnValue==='ok')save(Object.fromEntries(new FormData(d.querySelector('form'))))};d.showModal()}
const inp=(n,t,v='')=>`<label>${t}<input name="${n}" value="${esc(v)}"></label>`,trio=(...a)=>`<div class="trio">${a.join('')}</div>`,duo=(...a)=>`<div class="duo">${a.join('')}</div>`;
function qemuHwFields(cfg={}){const hw=S.qemu_hw||[];
 const selH=(k,l,opts)=>`<label>${t(l)}<select name="${k}">${opts.map(o=>`<option value="${esc(o)}" ${(cfg[k]||'')===o?'selected':''}>${o?esc(o):t('Otomatik / Varsayılan')}</option>`).join('')}</select></label>`;
 const rows=[];for(let i=0;i<hw.length;i+=2){const a=hw[i],b=hw[i+1];rows.push(b?duo(selH(a.key,a.label,a.options),selH(b.key,b.label,b.options)):selH(a.key,a.label,a.options))}
 return `<details class="hw"><summary>${t('QEMU Donanım Türleri')}</summary>${rows.join('')}${inp('qemu_args',t('Ek QEMU Argümanları'),cfg.qemu_args||'')}</details>`;
}
function appSettings(){const st=S.app_settings||{};
 form('Genel Ayarlar',
  `<label>Dil / Language<select name="lang"><option value="tr" ${LANG==='tr'?'selected':''}>Türkçe</option><option value="en" ${LANG==='en'?'selected':''}>English</option></select></label>`+
  `<label>ZeroVM Klasörü<div style="display:flex;gap:8px;margin-top:4px"><input id="app-home" name="home_dir" value="${esc(st.home_dir||'')}" style="flex:1;margin:0"><button type="button" onclick="pickHome('app-home')">${ic('folder')}Klasör Seç...</button></div></label>`+
  trio(inp('default_ram','Varsayılan RAM (GB)',st.default_ram||''),inp('default_cpu','Varsayılan CPU',st.default_cpu||''),inp('default_port','Başlangıç Web Portu',st.default_port||8006))+
  `<div class="bar" style="margin:12px 0 0"><button type="button" class="ghost" onclick="$('dlg').close();act('setup')">${ic('box')}Bağımlılıkları Kontrol Et / Kur</button></div>`,
  async x=>{const prev=LANG;if(await act('save_app_settings',x)&&x.lang!==prev)location.reload()});
}
function settings(){const v=S.vms.find(x=>x.id===sel),c=v.cfg;form('Ayarlar',inp('label','Ad',v.name)+inp('notes','Not',c.notes||'')+trio(inp('ram_gb','RAM (GB)',c.ram_gb),inp('cpu_cores','CPU',c.cpu_cores),inp('disk_gb','Disk (GB)',c.disk_gb))+trio(inp('web_port','Web portu',c.web_port),inp('rdp_port','RDP portu',c.rdp_port),inp('vnc_port','VNC portu',c.vnc_port))+inp('extra_ports','Yönlendirme (2222:22)',c.extra_ports||'')+`<label>Paylaşım<select name="shared"><option value="1">Açık</option><option value="" ${c.shared===false?'selected':''}>Kapalı</option></select></label>`+qemuHwFields(c),x=>act('settings',{...x,shared:!!x.shared}))}
function startVM(action){const v=S.vms.find(x=>x.id===sel);if(!v||v.family==='ios'||v.state==='running'){act(action);return}
 form('Ağ Erişimi',`<label>Ağ Erişimi<select name="net_mode"><option value="localhost" ${!v.cfg?.lan_access?'selected':''}>${t('Yalnızca Localhost (127.0.0.1)')}</option><option value="lan" ${v.cfg?.lan_access?'selected':''}>${t('Yerel Ağda Aç (LAN - Aynı modeme bağlı herkes erişebilir)')}</option></select></label>`,
 x=>act(action,{lan_access:x.net_mode==='lan'}),'Başlat')}
function newVM(){const F={macos:'macOS',windows:'Windows',linux:'Linux',bsd:'BSD',android:'Android',ios:'iOS'};
 const st=S.app_settings||{};
 const AR={x8632:'i386',x8664:'x86_64',arm32:'arm32',arm64:'arm64'};
 const fams=Object.entries(F).filter(([k])=>S.catalog.some(i=>i.family===k));
 const opts=(k,a)=>S.catalog.filter(i=>i.family===k&&(i.arch||'x86_64')===a).map(i=>`<option value="${i.key}">${esc(i.name)}</option>`).join('');
 form('Yeni sistem',duo(`<label>Platform<select name="family">${fams.map(([k,t])=>`<option value="${k}">${t}</option>`).join('')}<option value="custom">Özel ISO</option></select></label>`,duo(`<label>İşlemci<select name="cpu"><option value="x86">x86</option><option value="arm" ${S.host?.arch==='arm64'?'selected':''}>ARM</option></select></label>`,`<label>Bit<select name="bits"><option value="64">64-bit</option><option value="32">32-bit</option></select></label>`))+`
 <div id="nv-arch-warn" hidden style="margin:6px 0 8px;padding:8px 10px;border-radius:8px;background:rgba(245,158,11,.14);border:1px solid rgba(245,158,11,.4);color:#f59e0b;font-size:12px"></div>
 <div id="nv-std"><label>Sürüm<div class="pick"><span id="nv-ic"></span><select name="os"></select></div></label></div>
 <div id="nv-custom" hidden>${inp('name','Sistem adı')+inp('url','ISO bağlantısı (URL)')}</div>`+
 `<label>Kurulum Dizini (isteğe bağlı)<div style="display:flex;gap:8px;margin-top:4px"><input id="nv-dir" name="storage_dir" placeholder="Varsayılan" style="flex:1;margin:0"><button type="button" onclick="pickHome('nv-dir',false)">${ic('folder')}Klasör Seç...</button></div></label>`+
 trio(inp('ram_gb','RAM (GB)',st.default_ram||Math.max(2,Math.min(8,S.host.ram>>1))),inp('cpu_cores','CPU',st.default_cpu||Math.max(1,Math.min(4,S.host.cpu>>1))),inp('disk_gb','Disk (GB)',64))+qemuHwFields({}),
 x=>act('create',{...x,arch:AR[x.cpu+x.bits],os:x.family==='custom'?'custom':x.os}),'Oluştur');
 const d=$('dlg'),fam=d.querySelector('[name=family]'),cpu=d.querySelector('[name=cpu]'),bits=d.querySelector('[name=bits]'),os=d.querySelector('[name=os]'),disk=d.querySelector('[name=disk_gb]');
 const ram=d.querySelector('[name=ram_gb]'),cores=d.querySelector('[name=cpu_cores]'),ram0=ram.value,cores0=cores.value;
 const limit=i=>{ram.value=i&&i.max_ram?Math.min(ram0,i.max_ram):ram0;cores.value=i&&i.max_cpu?Math.min(cores0,i.max_cpu):cores0};
 const sync=()=>{const i=S.catalog.find(c=>c.key===os.value);if(i){limit(i);disk.value=i.disk;$('nv-ic').innerHTML=osi(i.id,i.name,i.family);for(const k of ['disk_type','vga','boot_mode']){const el=d.querySelector(`[name=${k}]`);if(el)el.value=i[k]||''}}};
 const arch=()=>AR[cpu.value+bits.value];
 const refreshList=()=>{const c=fam.value==='custom';$('nv-std').hidden=c;$('nv-custom').hidden=!c;
  const has=a=>c||S.catalog.some(i=>i.family===fam.value&&(i.arch||'x86_64')===a);
  [...cpu.options].forEach(o=>o.disabled=!has(AR[o.value+'32'])&&!has(AR[o.value+'64']));
  if(cpu.selectedOptions[0]?.disabled)cpu.value=[...cpu.options].find(o=>!o.disabled)?.value||'x86';
  [...bits.options].forEach(o=>o.disabled=!has(AR[cpu.value+o.value]));
  if(bits.selectedOptions[0]?.disabled)bits.value=[...bits.options].find(o=>!o.disabled)?.value||'64';
  const aw=$('nv-arch-warn'),ha=S.host?.arch||'x86_64',cross=arch()!==ha&&!(arch()==='i386'&&ha==='x86_64');aw.hidden=!cross;if(cross)aw.textContent='⚠️ '+t('Çapraz mimari emülasyonu: Seçilen mimari ana sistemden farklı olduğu için KVM olmadan (TCG) YAVAŞ çalışacaktır.');
  if(c){limit({max_ram:{i386:4,arm32:2}[arch()]});for(const k of ['disk_type','vga','boot_mode']){const el=d.querySelector(`[name=${k}]`);if(el)el.value=''}return}
  os.innerHTML=opts(fam.value,arch());sync()};
 fam.onchange=refreshList;cpu.onchange=refreshList;bits.onchange=refreshList;os.onchange=sync;refreshList()}
let _pt=null;async function poll(){try{S=await api('/api/state');draw()}catch(e){}clearTimeout(_pt);_pt=setTimeout(poll,S.busy?700:3000)}poll();
</script>
<script>
/* imleç ışığı + sistem değişince giriş animasyonu */
(()=>{const view=document.getElementById('view');let last='',timer;
document.addEventListener('pointermove',e=>{const p=e.target.closest&&e.target.closest('.panel');if(!p)return;const r=p.getBoundingClientRect();p.style.setProperty('--x',e.clientX-r.left+'px');p.style.setProperty('--y',e.clientY-r.top+'px')});
new MutationObserver(()=>{const name=view.querySelector('h2')?.textContent||'';if(name===last)return;last=name;view.classList.add('enter');clearTimeout(timer);timer=setTimeout(()=>view.classList.remove('enter'),900)}).observe(view,{childList:true})})();
</script>
<script>
/* sistem rengi, disk çubuğu, tıklama halkası */
(()=>{const view=document.getElementById('view');
const deco=()=>{const head=view.querySelector('.head'),os=head&&head.querySelector('.osi');
if(os)head.style.setProperty('--os',getComputedStyle(os).getPropertyValue('--c'));
view.querySelectorAll('.kv dt').forEach(dt=>{const dd=dt.nextElementSibling;if(dt.textContent!=='Disk'||!dd||dd.querySelector('.meter'))return;
const n=dd.textContent.match(/[0-9]+([.,][0-9]+)?/g);if(!n||n.length<2)return;
const pct=Math.min(100,parseFloat(n[0].replace(',','.'))/parseFloat(n[1])*100||0);
const m=document.createElement('div'),i=document.createElement('i');m.className='meter';i.style.width=pct+'%';if(!view.classList.contains('enter'))i.style.animation='none';m.append(i);dd.append(m)})};
new MutationObserver(deco).observe(view,{childList:true});deco();
document.addEventListener('click',e=>{if(!e.clientX||!e.target.closest('button,.vm'))return;const r=document.createElement('span');r.className='ripple';r.style.left=e.clientX+'px';r.style.top=e.clientY+'px';(e.target.closest('dialog')||document.body).append(r);setTimeout(()=>r.remove(),600)},true)})();
</script>
<script>
/* tema + yerleşim; port her açılışta değiştiği için seçimler çerezde saklanır */
(()=>{const en='__LANG__'==='en',T=(a,b)=>en?b:a,root=document.documentElement,view=document.getElementById('view');
let P={theme:'',side:'left',dock:'top',log:'bottom',cols:'auto',order:[]};
try{const c=document.cookie.match(/(?:^|; )zvui=([^;]*)/);if(c)Object.assign(P,JSON.parse(decodeURIComponent(c[1])))}catch(e){}
const panels=()=>[...view.querySelectorAll('.cols .panel')],name=p=>p.querySelector('h3')?.textContent||'';
const order=()=>panels().forEach(p=>{const i=P.order.indexOf(name(p));p.style.order=i<0?99:i});
const apply=()=>{P.theme?root.dataset.theme=P.theme:delete root.dataset.theme;for(const k of ['side','dock','log','cols'])root.dataset[k]=P[k];order();
document.cookie='zvui='+encodeURIComponent(JSON.stringify(P))+';max-age=31536000;path=/;SameSite=Strict'};
const themes=[['',T('Otomatik','Auto'),'#5eead4'],['oled',T('Siyah','Black'),'#777'],['synth','Synthwave','#ff6ad5'],['forest',T('Orman','Forest'),'#86efac'],['sunset',T('Gün batımı','Sunset'),'#fdba74'],['light',T('Açık','Light'),'#4f46e5']];
const groups=[['theme',T('Tema','Theme'),themes],['side',T('Kenar çubuğu','Sidebar'),[['left',T('Solda','Left')],['right',T('Sağda','Right')]]],['dock',T('Düğme çubuğu','Action bar'),[['top',T('Üstte','Top')],['bottom',T('Altta','Bottom')]]],['log',T('Günlük','Log'),[['bottom',T('Altta','Bottom')],['right',T('Sağda','Right')],['off',T('Gizli','Hidden')]]],['cols',T('Panel sütunu','Panel columns'),[['auto',T('Otomatik','Auto')],['1','1'],['3','3']]]];
const d=document.createElement('dialog');document.body.append(d);
const el=(tag,text,parent,cls)=>{const e=document.createElement(tag);if(text)e.textContent=text;if(cls)e.className=cls;parent.append(e);return e};
const render=()=>{d.textContent='';el('h3',T('Görünüm','Appearance'),d);const f=el('form','',d);f.method='dialog';
for(const [k,label,opts] of groups){el('label',label,f);const row=el('div','',f,'sw');for(const [v,text,color] of opts){const b=el('button',text,row);b.type='button';b.setAttribute('aria-pressed',P[k]===v);if(color)el('i','',b).style.background=color;b.onclick=()=>{P[k]=v;apply();render()}}}
const names=panels().map(name).sort((a,b)=>(P.order.indexOf(a)+1||99)-(P.order.indexOf(b)+1||99));
if(names.length)el('label',T('Panel sırası','Panel order'),f);
names.forEach((n,i)=>{const row=el('div','',f,'ord');el('span',n,row);for(const [sym,step] of [['↑',-1],['↓',1]]){const b=el('button',sym,row);b.type='button';b.disabled=!names[i+step];b.onclick=()=>{[names[i],names[i+step]]=[names[i+step],names[i]];P.order=names;apply();render()}}});
const bar=el('div','',f,'bar');const reset=el('button',T('Sıfırla','Reset'),bar);reset.type='button';reset.onclick=()=>{P={theme:'',side:'left',dock:'top',log:'bottom',cols:'auto',order:[]};apply();render()};el('button',T('Tamam','Done'),bar,'primary')};
const c=el('button','🎨',document.querySelector('.brand'),'ico');c.id='custom';c.title=c.ariaLabel=T('Görünüm','Appearance');c.onclick=()=>{document.body.classList.remove('open');render();d.showModal()};
const m=el('button','☰',document.body,'ico');m.id='menu';m.ariaLabel=T('Menü','Menu');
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
const k=e.key.toLowerCase();if(k==='/'){e.preventDefault();document.getElementById('q').focus()}else if(k==='n'){e.preventDefault();newVM()}else if(k==='k'){e.preventDefault();open()}})})();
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
        for user in list_users():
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


def list_icons():
    """{anahtar: değişiklik zamanı} ; dosya adı (uzantısız) anahtardır: windows, macos, ubuntu, debian..."""
    found = {}
    try:
        for n in os.listdir(core.ICON_ROOT):
            stem, ext = os.path.splitext(n)
            path = os.path.join(core.ICON_ROOT, n)
            if ext.lower() in ICON_EXTS and re.fullmatch(r"[a-z0-9_-]+", stem.lower()) \
                    and os.path.isfile(path) and not os.path.islink(path):
                found.setdefault(stem.lower(), int(os.path.getmtime(path)))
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
    "zima": [_SI + "zimaos", _SI + "casaos"], "freebsd": [_SI + "freebsd"], "openbsd": [_SI + "openbsd"],
    "netbsd": [_SI + "netbsd"],
}


ICON_FILL = {"windows": "0078d4"}   # rengi olmayan (tek renkli) logolara verilir


ICON_NEUTRAL = "9aa3b0"             # koyu renkler koyu temada görünmez; bunun yerine açık gri


def _prepare_svg(data, key):
    if b"<svg" not in data[:2000]:
        raise ValueError("SVG değil")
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
        if key in have:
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


def get_state(user):
    cpu, ram = get_host_specs()
    docker, vms = docker_cmd(), []
    with LOCK:
        for vm in my_vms(get_installed_vms(cpu, ram), user):
            shared = get_shared_dir(vm)
            vms.append({
                "id": get_vm_id(vm), "name": vm["name"], "family": vm["family"], "arch": get_vm_arch(vm, vm["config"]), "size": vm["size_gb"],
                "path": vm["path"], "cfg": vm["config"], "hw_summary": format_qemu_hw_summary(vm["config"], vm),
                "snapshots": list_snapshots(vm), "help": shared_help(vm),
                "files": sorted(n for n in os.listdir(shared) if os.path.isfile(os.path.join(shared, n))),
                "state": vm_state(docker, vm)})
        catalog = [{"key": k, "id": get_vm_id(i), "name": i["name"], "family": i["family"], "arch": get_vm_arch(i), "disk": i["default_disk"], "max_ram": hw_caps(i)[0], "max_cpu": hw_caps(i)[1],
                    "disk_type": i.get("disk_type", ""), "vga": i.get("vga", ""), "boot_mode": i.get("boot_mode", "")}
                   for k, i in ((key, instance_for(val, user)) for key, val in OS_CATALOG.items()) if not is_vm_installed(i)]
    backups = sorted(f for f in os.listdir(core.BACKUP_ROOT) if f.endswith(".tar")) if os.path.isdir(core.BACKUP_ROOT) else []
    backups = [f for f in backups if owner_of("backup:" + f) == user]
    icons = list_icons()
    first_run = not os.path.exists(core.ENV_READY_FLAG)
    if not _WELCOME_CACHE:
        sp = get_detailed_specs()
        deps = get_dependency_status()
        if os.name == "nt" and any(d["id"] == "wsl_ubuntu" and d["ok"] for d in deps):
            sp["kvm"] = True
        _WELCOME_CACHE["data"] = {
            "specs": sp, "deps": deps, "recs": get_vm_recommendations(sp), "need_reboot": _NEED_REBOOT
        }
    else:
        _WELCOME_CACHE["data"]["need_reboot"] = _NEED_REBOOT
    welcome = _WELCOME_CACHE["data"]
    app_settings = {"home_dir": core.HOME_DIR, "default_ram": max(2, min(8, ram // 2)),
                    "default_cpu": max(1, min(4, cpu // 2)), "default_port": DEFAULT_PORT}
    try:
        with open(core.SETTINGS_FILE, "r", encoding="utf-8") as f:
            saved_s = json.load(f)
        for k in ("default_ram", "default_cpu", "default_port"):
            if isinstance(saved_s.get(k), int) and saved_s[k] > 0:
                app_settings[k] = saved_s[k]
    except (OSError, ValueError, AttributeError):
        pass
    qemu_hw = [{"key": k, "label": tr(lbl), "options": list(opts)} for k, lbl, opts in QEMU_HW_FIELDS]
    return {"vms": vms, "catalog": catalog, "qemu_hw": qemu_hw, "backups": backups, "busy": user in BUSY or any(BUSY.values()),
            "first_run": first_run, "welcome": welcome, "app_settings": app_settings,
            "progress": dict(core.progress_state(user)),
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
        item = OS_CATALOG[data["os"]]
    with CREATE_LOCK:
        item = instance_for(item, user)
        if is_name_taken(item):
            raise ValueError(tr('Bu sistem veya ad zaten kurulu.'))
        set_owner(get_vm_id(item), user)
        custom_dir = (data.get("storage_dir") or "").strip()
        if custom_dir:
            # Seçilen klasörün içine asla doğrudan yazma: her sistem kendi alt klasöründe durur.
            custom_dir = os.path.join(os.path.abspath(os.path.expanduser(custom_dir)), get_vm_id(item))
            if os.path.isdir(custom_dir) and os.listdir(custom_dir):
                raise ValueError(tr('Hedef klasör boş değil: {}').format(custom_dir))
        else:
            custom_dir = None
        cfg = assign_free_ports(load_vm_config(item, cpu, ram, custom_dir=custom_dir), get_installed_vms(cpu, ram) + [{"config": c} for c in list(RESERVED.values())])
        for key, low, high in (("ram_gb", 1, ram), ("cpu_cores", 1, cpu), ("disk_gb", 8, 2048)):
            cfg[key] = int(data[key])
            if not low <= cfg[key] <= high:
                raise ValueError(tr('{}: {} ile {} arasında olmalı.').format(key, low, high))
        for key, _, _ in QEMU_HW_FIELDS:
            if key in data:
                cfg[key] = normalize_qemu_hw_value(key, data[key])
        if "qemu_args" in data:
            cfg["qemu_args"] = str(data.get("qemu_args") or "").strip()
        cfg["lan_access"] = bool(data.get("lan_access"))
        vm_id = get_vm_id(item)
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
    if is_arm32(item) or is_ios_vm(item) or is_wsl_qemu_vm(item) or is_android_host():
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


ADMIN_ONLY = {"uninstall", "quit", "delete_icons", "fetch_icons", "save_app_settings", "pick_home", "welcome_install",
              "setup", "reboot_pc", "open_home", "open_icons", "open_backups", "stats"}


def check_access(action, vm_id, data, user):
    en = get_lang() == "en"
    denied = "You do not have access to this." if en else "Bu işlem için yetkiniz yok."
    if vm_id and owner_of(vm_id) != user:
        raise ValueError(denied)
    if user != admin_user():
        if action in ADMIN_ONLY or (action == "create" and (data.get("storage_dir") or "").strip()):
            raise ValueError(denied)
        data.pop("qemu_args", None)  # ana makinedeki başka disklere erişilmesin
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
        if vm and (is_arm32(vm) or is_ios_vm(vm) or is_wsl_qemu_vm(vm) or is_android_host()):
            run_job(func)
        else:
            def guarded():
                if locked_docker(docker):
                    return func()
                record(action, vm_id or "", "başarısız", user, "Docker hazır değil")
                return False
            run_job(guarded)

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
            run_job(lambda: setup_windows(max(4, ram // 2), max(2, cpu // 2)), exclusive=True)
        elif sys.platform == "darwin":
            run_job(setup_macos, exclusive=True)
        else:
            run_job(setup_linux, exclusive=True)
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
        LOG[:] = [e for e in LOG if e[0] != user]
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
            if _WELCOME_CACHE.get("data"):
                _WELCOME_CACHE["data"]["specs"]["home_dir"] = chosen
        return {"ok": True, "path": chosen}
    elif action == "welcome_install":
        home_dir = (data.get("home_dir") or "").strip()
        if home_dir:
            set_home_dir(home_dir)
        _WELCOME_CACHE.clear()
        run_job(first_run_setup, exclusive=True)
    elif action == "uninstall":
        _WELCOME_CACHE.clear()
        installed = get_installed_vms(*get_host_specs())
        run_job(lambda: uninstall_all(docker, installed), exclusive=True)  # Docker kapalı olsa da dosyalar silinir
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
 let w=i.parentNode;if(!w.classList.contains('fld')){w=document.createElement('span');i.before(w);w.append(i)}w.classList.add('pw-wrap');
 const b=document.createElement('button');b.type='button';b.className='pw-eye';b.innerHTML=eye;b.setAttribute('aria-label',en?'Show password':'Parolayı göster');b.setAttribute('aria-pressed','false');
 b.onclick=e=>{e.preventDefault();const show=i.type==='password';i.type=show?'text':'password';b.setAttribute('aria-pressed',show)};w.append(b);
 if(!('strong' in i.dataset))return;
 const box=document.createElement('div');box.className='pw-info';box.innerHTML='<div class="pw-bar"><i></i></div><ul>'+rules.map(r=>'<li>'+(en?r[2]:r[1])+'</li>').join('')+'</ul>';(i.closest('label')||w).after(box);
 const user=()=>(i.dataset.user||i.form?.elements.username?.value||'').trim().toLowerCase();
 const check=()=>{let n=0;box.querySelectorAll('li').forEach((li,k)=>{const ok=!!rules[k][0](i.value,user());li.classList.toggle('ok',ok);n+=ok});const bar=box.querySelector('i');bar.style.width=(i.value?n/rules.length*100:0)+'%';bar.style.background=n===rules.length?'var(--ok,#4ade80)':n>3?'var(--warn,#fbbf24)':'var(--bad)'};
 i.form.addEventListener('input',check);i.form.addEventListener('reset',()=>setTimeout(check));check()})})();
</script>"""

LOGIN = """<!doctype html><html lang="__LANG__"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZeroVM</title>
<style>
:root{color-scheme:dark light;--bg:#0e141b;--card:#17212c;--line:#283747;--text:#e8eef4;--mute:#8fa1b3;--a:#4fd1c5;--ink:#06201d;--bad:#f08088}
@media(prefers-color-scheme:light){:root{--bg:#f2f5f8;--card:#fff;--line:#d3dde6;--text:#14202b;--mute:#586a7b;--a:#0f766e;--ink:#fff;--bad:#b4232f}}
*{box-sizing:border-box;margin:0}
body{min-height:100vh;display:grid;place-items:center;padding:20px;font:15px/1.5 "Segoe UI",system-ui,sans-serif;color:var(--text);background:radial-gradient(60rem 40rem at 50% -10%,color-mix(in srgb,var(--a) 16%,transparent),transparent),var(--bg)}
form{width:100%;max-width:420px;background:var(--card);border:1px solid var(--line);border-radius:20px;padding:36px 32px;box-shadow:0 30px 70px -35px #000b}
.o{width:34px;height:46px;border:5px solid var(--a);border-radius:50%;margin:0 auto 14px;box-shadow:0 0 30px color-mix(in srgb,var(--a) 55%,transparent)}
h1{text-align:center;font-size:24px}p{text-align:center;color:var(--mute);margin:4px 0 22px}
label{display:block;margin-bottom:14px;font-size:13px;color:var(--mute)}
input{display:block;width:100%;margin-top:6px;padding:11px 13px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--text);font:inherit}
button{width:100%;margin-top:6px;padding:12px;border:0;border-radius:10px;background:var(--a);color:var(--ink);font:600 15px inherit;cursor:pointer}
:focus-visible{outline:2px solid var(--a);outline-offset:2px}
.err{color:var(--bad);margin:0 0 14px}
.note{font-size:12px;margin:14px 0 0}
</style><form method="post" action="/login"><div class="o"></div><h1>ZeroVM</h1>__BODY__</form>__PWUI__</html>"""


def login_page(authed, error="", register=False):
    en = get_lang() == "en"
    t = lambda a, b: b if en else a
    register = register or not has_accounts()
    def field(name, label, extra="", kind="password"):
        return f'<label>{label}<input type="{kind}" name="{name}" required {extra}></label>'
    user = field("username", t("Kullanıcı adı", "Username"), 'autofocus autocomplete="username" maxlength="32"', "text")
    if register:
        body = f"<p>{t('Hesap oluşturun', 'Create an account')}</p>"
        fields = "" if authed else field("key", t("Erişim anahtarı (sunucu çıktısında)", "Access key (see server output)"))
        fields += user + field("password", t("Güçlü parola", "Strong password"), 'data-strong minlength="12" maxlength="128" autocomplete="new-password"')
        fields += field("again", t("Parola (tekrar)", "Repeat password"), 'minlength="12" maxlength="128" autocomplete="new-password"')
        button, link = t("Hesap oluştur", "Create account"), ("/", t("Girişe dön", "Back to sign in"))
    else:
        body = f"<p>{t('Hesabınıza giriş yapın', 'Sign in to your account')}</p>"
        fields = user + field("password", t("Parola", "Password"), 'autocomplete="current-password"')
        button, link = t("Giriş yap", "Sign in"), ("/register", t("Hesap oluştur", "Create account"))
    if error:
        body += f'<p class="err" role="alert">{error}</p>'
    # hesabı yalnızca yönetici açar: giriş ekranında kayıt bağlantısı yoktur
    foot = f'<p class="note"><a style="color:var(--a)" href="{link[0]}">{link[1]}</a></p>' if register and has_accounts() else ""
    if not register:
        foot = f'<p class="note">{t("Hesap açmak için yöneticiye başvurun.", "Ask the administrator for an account.")}</p>'
    action = "/register" if register else "/login"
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

    def redirect(self, sid=None, others=()):
        extra = [("Location", "/")]
        if sid is not None:
            extra.append(self.cookie("zvs", sid))
            extra.append(self.cookie("zvw", ".".join(others)))
        self.reply(303, b"", "text/plain", extra)

    def new_session(self, user, weak=False):
        keep = self.wallet()
        old = keep.pop(user, None)
        SESSIONS.pop(old, None)
        sid = secrets.token_urlsafe(32)
        SESSIONS[sid] = (time.time() + SESSION_TTL, user)
        STAMPS[sid] = account_stamp(user)
        if weak:
            WEAK.add(sid)
        self.redirect(sid, [*list(keep.values())[-4:], sid])  # en çok 5 hesap

    def show_login(self, error="", code=200, register=False):
        page = login_page(bool(self.session()), error, register)
        self.reply(code, page, "text/html; charset=utf-8", (("Cache-Control", "no-store"),))

    def login(self, register):
        en = get_lang() == "en"
        register = register or not has_accounts()
        ip = self.client_address[0]
        size = int(self.headers.get("Content-Length", 0))
        if not 0 <= size <= 4096:
            return self.show_login(code=413)
        form = dict(urllib.parse.parse_qsl(self.rfile.read(size).decode("utf-8", "replace")))
        name, password = form.get("username", ""), form.get("password", "")
        name = name.strip().lower()
        keys = (ip, "user:" + name)
        if wait_time(*keys):
            return self.show_login(too_many(wait_time(*keys)), 429, register)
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
        if password != form.get("again"):
            return self.show_login("Passwords do not match." if en else "Parolalar eşleşmiyor.", 400, True)
        with LOCK_ACCOUNTS:
            error = create_account(name, password)
        if error:
            return self.show_login(error, 400, True)
        if first:
            return self.new_session(name)
        self.redirect()  # yönetici kendi oturumunda kalır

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
            if url.path == "/register" and self.host_ok():
                if has_accounts() and session_user(self.session()) != admin_user():
                    return self.redirect()
                return self.show_login(register=True)
            if not self.allowed():
                return self.reply(403, {"error": tr('Yetkisiz. Programın açtığı adresi kullanın.')})
            if url.path == "/api/state":
                return self.reply(200, get_state(SESSIONS[self.session()][1]))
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
            if url.path in ("/login", "/register") and self.host_ok():
                return self.login(url.path == "/register")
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
                with open(path, "wb") as f:
                    while left:
                        chunk = self.rfile.read(min(left, 1 << 20))
                        if not chunk:
                            raise ValueError(tr('Yükleme yarım kaldı.'))
                        f.write(chunk)
                        left -= len(chunk)
                print(tr('[+] Gönderildi: {}').format(path))
            else:
                req = json.loads(self.rfile.read(left))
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
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                    res = None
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


def main():
    global BIND_HOST, TOKEN, SECURE
    args = parse_web_args()
    if args.headless:
        os.environ["ZEROVM_HEADLESS"] = "1"
    TOKEN = args.token.strip() if args.token else _load_or_create_web_token()
    BIND_HOST = args.host or os.environ.get("ZEROVM_WEB_HOST") or "127.0.0.1"
    migrate_old_layout()
    server = http.server.ThreadingHTTPServer((BIND_HOST, args.port), Handler)
    if args.reset_accounts:
        reset_accounts()
    if bool(args.ssl_cert) != bool(args.ssl_key):
        sys.exit("--ssl-cert and --ssl-key must be given together")
    scheme = "http"
    if not args.http:
        pair = (args.ssl_cert, args.ssl_key) if args.ssl_cert else ensure_cert()
        if not pair:
            sys.exit("HTTPS certificate could not be created: install OpenSSL, pass --ssl-cert/--ssl-key, or use --http.")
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
                run_job(first_run_setup, exclusive=True)
            else:
                print(tr('[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...'))
            def _warm():
                sp = get_detailed_specs()
                deps = get_dependency_status()
                if os.name == "nt" and any(d["id"] == "wsl_ubuntu" and d["ok"] for d in deps):
                    sp["kvm"] = True
                _WELCOME_CACHE["data"] = {
                    "specs": sp, "deps": deps, "recs": get_vm_recommendations(sp), "need_reboot": _NEED_REBOOT
                }
            threading.Thread(target=_warm, daemon=True).start()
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
    main()
