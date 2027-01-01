"""ZeroVM komut satırı arayüzü (zerovm_core modülüne bağımlıdır)."""
import argparse
import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import traceback

import zerovm_core as core
from zerovm_core import *


def pause_and_exit(code=0, quiet=False):
    if not quiet and platform.system().lower() == "windows" and len(sys.argv) == 1 and sys.stdin.isatty():
        os.system("pause")
    elif not quiet and code not in (0, None, 130) and len(sys.argv) == 1 and sys.stdin.isatty():
        # Çift tıklayarak açılan terminal, hata okunamadan kapanmasın
        if not isinstance(code, int):
            print(code, file=sys.stderr)
            code = 1
        try:
            input("\nEnter...")
        except (EOFError, KeyboardInterrupt):
            pass
    sys.exit(code)


def run_action(func):
    """Menü işlemini çalıştırır; hata ya da Ctrl+C programı kapatmaz, menüye döner."""
    try:
        return func()
    except EOFError:
        raise
    except KeyboardInterrupt:
        print(tr('\n[!] İşlem kullanıcı tarafından iptal edildi.'))
    except (OSError, shutil.Error, tarfile.TarError) as e:
        print(tr('[!] Hata: {}').format(e))
    except Exception as e:
        traceback.print_exc()
        print(tr('\n[!] Beklenmeyen hata: {}').format(e))
    return None


def elevate_windows():
    if not is_admin():
        print(tr('[*] ZeroVM kurulum ve yönetim işlemleri için Yönetici izni isteniyor...'))
        script_path = os.path.abspath(sys.argv[0])
        res = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, f'"{script_path}"', None, 1
        )
        if res <= 32:
            print(tr("[!] Yönetici izni reddedildi. Lütfen sağ tıklayıp 'Yönetici olarak çalıştır' deyin."))
            pause_and_exit(1)
        sys.exit(0)


def downloads_menu_cli(kvm_enabled, total_cpu, total_ram):
    while True:
        dls = list_downloads(core.CURRENT_USER)
        en = get_lang() == "en"
        print(f"\n--- {'Downloads' if en else 'İndirme Paneli'} ---")
        if not dls:
            print('  ' + ('No paused or interrupted downloads.' if en else 'Duraklatılmış veya yarım kalmış indirme yok.'))
            return
        for idx, dl in enumerate(dls, 1):
            prog = f"{dl['pct']}% ({dl['done_mb']}/{dl['total_mb']} MB)" if dl["total_mb"] > 0 else f"{dl['done_mb']} MB"
            st = ('Paused / Interrupted' if en else 'Duraklatıldı / Yarım Kaldı')
            print(f"  [{idx}] {dl['vm_name']} ({dl['file']}) — {prog} [{st}]")
        print(tr('  [0] Geri Dön'))
        choice = input(tr('\nSeçiminiz: ')).strip()
        if choice == "0" or not choice.isdigit():
            return
        i = int(choice) - 1
        if not 0 <= i < len(dls):
            continue
        dl = dls[i]
        print(f"  [1] {'Resume download' if en else 'Kaldığı yerden devam et'}")
        print(f"  [2] {'Delete incomplete files' if en else 'Yarım kalan dosyaları sil'}")
        print(tr('  [0] Geri Dön'))
        op = input(tr('\nSeçiminiz: ')).strip()
        if op == "1":
            vms = {get_vm_id(v): v for v in my_vms(get_installed_vms(total_cpu, total_ram), core.CURRENT_USER)}
            vm = vms.get(dl["vm_id"])
            if vm:
                launch_container(kvm_enabled, vm, vm["config"], "1")
            else:
                print(tr('[!] Sistem bulunamadı.'))
        elif op == "2":
            cancel_download_files(dl["path"], dl["file"])
            print(tr('[+] Tamam.'))


def cleanup_media_menu(total_cpu, total_ram):
    docker = get_docker_cmd()
    candidates = [(vm, find_install_media(vm["path"])) for vm in my_vms(get_installed_vms(total_cpu, total_ram), core.CURRENT_USER)]
    candidates = [(vm, media) for vm, media in candidates if media]
    if not candidates:
        print(tr('\n[i] Temizlenecek kurulum dosyası bulunamadı.'))
        return
    print(tr('\n--- Kurulum Dosyalarını Temizle ---'))
    for idx, (vm, media) in enumerate(candidates, 1):
        size = sum(os.path.getsize(p) for p in media) / (1024 ** 3)
        print(f"  [{idx}] {vm['name']} ({size:.2f} GB: {', '.join(os.path.basename(p) for p in media)})")
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSeçiminiz: ')).strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(candidates):
        return
    vm, media = candidates[int(choice) - 1]
    if vm_state(docker, vm) in ("running", "paused", "restarting"):
        print(tr('[!] Bu sistem çalışıyor. Önce durdurun.'))
        return
    print(tr('[!] Yalnızca kurulum TAMAMEN bittiyse silin. Canlı (live) sistemler bu dosyalar olmadan açılmaz.'))
    if input(tr('Silinsin mi? (e/h): ')).strip().lower() not in ("e", "y"):
        return
    for path in media:
        try:
            os.remove(path)
            print(tr('[+] Silindi: {}').format(path))
        except OSError as e:
            print(tr('[!] Silinemedi: {}').format(f'{path} ({e})'))


def install_linux_rdp_client(distro, sudo):
    if find_rdp_bin():
        return True
    print(tr("\n[*] Sesli Tam Ekran RDP için 'freerdp' istemcisi eksik. Kuruluyor..."))
    if distro in ["ubuntu", "debian"]:
        os.system(f"{sudo}apt-get update && ({sudo}apt-get install -y freerdp3-x11 || {sudo}apt-get install -y freerdp2-x11 || true)")
    elif distro == "arch":
        os.system(f"{sudo}pacman -Sy --noconfirm freerdp")
    elif distro == "fedora":
        os.system(f"{sudo}dnf install -y freerdp")
    elif distro == "opensuse":
        os.system(f"{sudo}zypper install -y freerdp")
    elif distro == "alpine":
        os.system(f"{sudo}apk add --no-cache freerdp")
    elif distro == "gentoo":
        res = os.system(f"{sudo}emerge --noreplace net-misc/freerdp")
        if res != 0 or not find_rdp_bin():
            print(tr("[!] Gentoo'da 'net-misc/freerdp' USE flag onayı gerektiriyor olabilir."))
            return False
    elif distro == "nixos":
        print(tr('[i] NixOS için: environment.systemPackages = [ pkgs.freerdp ];'))
        return False
    return find_rdp_bin() is not None


def mark_env_ready():
    os.makedirs(core.HOME_DIR, exist_ok=True)
    with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
        f.write("ok")


def setup_windows_environment(rec_ram, rec_cpu):
    if uses_qemu():
        if not install_desktop_qemu():
            pause_and_exit(1)
        if not uses_docker():
            mark_env_ready()
            return False
    _ensure_docker_in_path()
    first_run = not os.path.exists(core.ENV_READY_FLAG)
    need_reboot = False
    config_changed = _ensure_wsl_nested_virtualization(rec_ram, rec_cpu)
    if config_changed:
        print(tr('[*] .wslconfig içine nestedVirtualization=true eklendi; WSL yeniden başlatılıyor...'))
    if first_run:
        print(tr('[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...'))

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
        if ps_lines:
            print(tr('[*] Tek yönetici onayı ile WSL2 / Docker kurulumu yapılıyor...'))
            ok, reboot_flag = _run_elevated_ps(ps_lines)
            if reboot_flag:
                need_reboot = True
            _ensure_docker_in_path()
            if need_docker and not shutil.which("docker"):
                _ensure_winget_windows()
                if shutil.which("winget"):
                    run_stream(["winget", "install", "-e", "--id", "Docker.DockerDesktop",
                                "--accept-package-agreements", "--accept-source-agreements"], label="Docker Desktop")
                    _ensure_docker_in_path()
            if not ok and need_docker and not shutil.which("docker"):
                print(tr("[!] Otomatik Docker kurulumu başarısız oldu. Lütfen Docker Desktop'ı manuel yükleyin."))

        if _wsl_ready():
            if config_changed:
                print(tr('[*] Yeni WSL2 ayarlarının aktif olması için WSL yeniden başlatılıyor...'))
                subprocess.run(["wsl", "--shutdown"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(2)
            pass  # WSL içine ayrıca Ubuntu/QEMU kurulmaz
        else:
            need_reboot = True

    docker_ok = False
    if shutil.which("docker") and not need_reboot:
        try:
            subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            docker_ok = True
        except subprocess.CalledProcessError:
            docker_exe = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"
            if os.path.exists(docker_exe):
                print(tr('[*] Docker Desktop başlatılıyor...'))
                subprocess.Popen([docker_exe])
                for _ in range(60):
                    try:
                        subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                        print(tr('[+] Docker servisi hazır!'))
                        docker_ok = True
                        break
                    except subprocess.CalledProcessError:
                        time.sleep(2)
                else:
                    if first_run:
                        need_reboot = True

    _enable_docker_autostart_windows()

    if first_run:
        if need_reboot:
            os.makedirs(core.HOME_DIR, exist_ok=True)
            with open(core.WELCOME_DONE_FLAG, "w", encoding="utf-8") as f:
                f.write("reboot")
            print("\n" + tr('[+] Tüm bileşenler kuruldu! Etkinleşmesi için bilgisayarı şimdi BİR KEZ yeniden başlatın.'))
            ans = input(tr('Bilgisayar şimdi yeniden başlatılsın mı? (e/h): ')).strip().lower() if sys.stdin.isatty() and not is_headless() else ""
            if ans in ("e", "y"):
                subprocess.run(["shutdown", "/r", "/t", "5"], check=False)
            pause_and_exit(0)
        if docker_ok:
            os.makedirs(core.HOME_DIR, exist_ok=True)
            with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
                f.write("ok")
            if os.path.isfile(core.WELCOME_DONE_FLAG):
                try:
                    os.remove(core.WELCOME_DONE_FLAG)
                except OSError:
                    pass
            print(tr('[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.'))

    if not docker_ok:
        print(tr("[!] Docker Desktop kurulamadı."))
        pause_and_exit(1)
    if check_windows_kvm():
        print(tr('[+] Windows WSL2 KVM Donanım Hızlandırması AKTİF!'))
        return True

    print(tr('[i] KVM kapalı: sanal makineler emülatör modunda çalışır (yavaş). '
             'BIOS/UEFI VT-x/AMD-V, WSL2 nested virtualization ve Docker Desktop yeniden başlatma gerekebilir.'))
    if first_run:
        print(tr('\n[!] UYARI: Windows WSL2 içinde KVM donanım hızlandırması aktif değil!'))
        choice = input(tr('Yine de yavaş modda (KVM olmadan) devam etmek ister misiniz? (e/h): ')).strip().lower()
        if choice not in ("e", "y"):
            pause_and_exit(0)
    return False


def install_host_qemu(distro, sudo):
    script = linux_qemu_script(distro)
    if script and not host_qemu_ready():
        subprocess.run((["sudo"] if sudo else []) + ["sh", "-c", script], check=False)


def setup_linux_environment(distro):
    if distro == "termux":
        if not ensure_termux_qemu():
            pause_and_exit(1)
        mark_env_ready()
        kvm = check_android_kvm()
        print(tr('[+] Termux KVM hızlandırması AKTİF!') if kvm else tr('[i] Termux TCG modunda çalışacak (root + /dev/kvm varsa hızlanır).'))
        return kvm
    sudo = "" if is_admin() else "sudo "
    if uses_qemu():
        if not (os.path.exists(core.ENV_READY_FLAG) and host_qemu_ready()):
            install_host_qemu(distro, sudo)
            if not host_qemu_ready():
                print(tr('[!] QEMU kurulamadı.'))
                pause_and_exit(1)
            user = os.environ.get("USER", "")
            if user and user != "root":
                os.system(f"getent group kvm >/dev/null 2>&1 && {sudo}usermod -aG kvm {user} || true")
        if not uses_docker():
            os.makedirs(core.HOME_DIR, exist_ok=True)
            with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
                f.write("ok")
            return os.access("/dev/kvm", os.R_OK | os.W_OK)
    docker = get_docker_cmd()
    if os.path.exists(core.ENV_READY_FLAG) and shutil.which("docker"):
        try:
            subprocess.run(docker + ["info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return os.path.exists("/dev/kvm")
        except Exception:
            pass

    headless = is_headless()
    print(tr('[*] Sistem gereksinimleri kontrol ediliyor (Docker, QEMU{})...').format("" if headless else ", FreeRDP"))
    if not shutil.which("docker"):
        print(tr('[*] {} üzerinde Docker kuruluyor...').format(distro.capitalize()))
        if distro in ["ubuntu", "debian"]:
            rdp_pkg = "" if headless else f" && ({sudo}apt-get install -y freerdp3-x11 || {sudo}apt-get install -y freerdp2-x11 || true)"
            os.system(f"{sudo}DEBIAN_FRONTEND=noninteractive apt-get update && {sudo}DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io{rdp_pkg}")
        elif distro == "arch":
            pkgs = "docker" if headless else "docker freerdp"
            os.system(f"{sudo}pacman -Sy --noconfirm {pkgs}")
        elif distro == "fedora":
            pkgs = "moby-engine" if headless else "moby-engine freerdp"
            os.system(f"{sudo}dnf install -y {pkgs}")
        elif distro == "opensuse":
            pkgs = "docker" if headless else "docker freerdp"
            os.system(f"{sudo}zypper install -y {pkgs}")
        elif distro == "alpine":
            pkgs = "docker" if headless else "docker freerdp"
            os.system(f"{sudo}apk add --no-cache {pkgs}")
        elif distro == "gentoo":
            pkgs = "app-containers/docker app-containers/docker-cli" + ("" if headless else " net-misc/freerdp")
            res = os.system(f"{sudo}emerge --noreplace {pkgs}")
            if res != 0 or not shutil.which("docker"):
                print(tr('\n[!] Gentoo üzerinde paket kurulumu USE flag onayı nedeniyle tamamlanamadı.'))
                print(f"    1. sudo emerge --autounmask-write {pkgs}")
                print(tr('    2. sudo etc-update'))
                print(f"    3. sudo emerge {pkgs}")
                pause_and_exit(1)
        elif distro == "nixos":
            print(tr("[!] NixOS algılandı. configuration.nix içine 'virtualisation.docker.enable = true;' ve 'pkgs.freerdp' ekleyin."))
            pause_and_exit(1)
    elif not headless:
        install_linux_rdp_client(distro, sudo)

    if not shutil.which("docker"):
        print(tr("\n[!] HATA: 'docker' komutu bulunamadı."))
        pause_and_exit(1)

    if distro != "nixos":
        if os.path.isdir("/run/systemd/system") and shutil.which("systemctl"):
            os.system(f"{sudo}systemctl enable --now docker")
        elif shutil.which("rc-service"):
            os.system(f"{sudo}rc-update add docker default && {sudo}rc-service docker start")
        elif shutil.which("service"):
            os.system(f"{sudo}service docker start")

    user = os.environ.get("USER", "")
    if user and user != "root":
        os.system(f"{sudo}usermod -aG docker {user}")
        os.system(f"getent group kvm >/dev/null 2>&1 && {sudo}usermod -aG kvm {user} || true")

    os.makedirs(core.HOME_DIR, exist_ok=True)
    with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
        f.write("ok")
    return os.path.exists("/dev/kvm")


def _docker_ready_macos(timeout=180):
    docker = get_docker_cmd()

    def ready():
        try:
            return subprocess.run(docker + ["info"], stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, timeout=10).returncode == 0
        except Exception:
            return False

    if ready():
        return True
    print(tr('[*] Docker Desktop başlatılıyor, hazır olması bekleniyor...'))
    subprocess.Popen(["open", "-ga", "Docker"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + timeout
    while time.time() < end:
        if ready():
            print(tr('[+] Docker hazır!'))
            return True
        time.sleep(2)
    print(tr('[!] Docker zamanında yanıt vermedi. Docker Desktop penceresini kontrol edip tekrar deneyin.'))
    return False


def setup_macos_environment():
    if uses_qemu():
        if not install_desktop_qemu():
            pause_and_exit(1)
        if not uses_docker():
            mark_env_ready()
            return False
    _ensure_docker_in_path()
    print(tr('[*] Tüm macOS bağımlılıkları kuruluyor (Homebrew, Docker, QEMU, FreeRDP)...'))
    has_brew = bool(shutil.which("brew"))
    if has_brew:
        if not find_rdp_bin():
            subprocess.run(["brew", "install", "freerdp"], check=False)
        if not shutil.which("docker") and not os.path.exists("/Applications/Docker.app"):
            print(tr('[*] Homebrew üzerinden Docker Desktop kuruluyor...'))
            subprocess.run(["brew", "install", "--cask", "docker"], check=False)
            _ensure_docker_in_path()
    if not shutil.which("docker") and not os.path.exists("/Applications/Docker.app"):
        _install_docker_dmg_macos(gui=False)
        _ensure_docker_in_path()
    if not shutil.which("docker") and not os.path.exists("/Applications/Docker.app"):
        print(tr("[!] macOS üzerinde Docker bulunamadı. Homebrew ile 'brew install --cask docker' çalıştırın veya Docker Desktop kurun."))
        pause_and_exit(1)
    if not _docker_ready_macos():
        pause_and_exit(1)
    _ensure_docker_login_item_macos()
    os.makedirs(core.HOME_DIR, exist_ok=True)
    with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
        f.write("ok")
    if check_macos_hvf():
        print(tr('[+] macOS Hypervisor.framework (HVF) AKTİF! kurulu sistemler için yerel QEMU yolunu kullanacak.'))
    kvm = check_docker_kvm(["docker"], force=True)
    if check_macos_hvf() and not kvm:
        print(tr('[i] Docker Desktop /dev/kvm sunmuyor; macOS kurulumu yavaş olabilir, sonraki başlatmalarda HVF kullanılır.'))
    return kvm


def prompt_hardware_settings(item, total_cpu, total_ram, current_cfg, is_new_install=True):
    print(tr('\n--- {} | Kurulum & Donanım Ayarları (Sistem: {} CPU, {} GB RAM) ---').format(item['name'], total_cpu, total_ram))
    print(tr("[i] Varsayılan/mevcut değerleri kabul etmek için doğrudan Enter'a basın.\n"))
    storage_dir = current_cfg["storage_dir"]
    if is_new_install:
        print(tr('  -> Dosyalar şuraya kaydedilecek: {}').format(storage_dir))

    while True:
        ram_in = input(tr('  -> RAM Miktarı (GB) [Mevcut: {}]: ').format(current_cfg['ram_gb'])).strip()
        if not ram_in:
            ram_gb = current_cfg["ram_gb"]
            break
        if ram_in.isdigit() and 1 <= int(ram_in) <= total_ram:
            ram_gb = int(ram_in)
            break
        print(tr('     Lütfen 1 ile {} arasında bir sayı girin.').format(total_ram))

    while True:
        cpu_in = input(tr('  -> CPU Çekirdek Sayısı [Mevcut: {}]: ').format(current_cfg['cpu_cores'])).strip()
        if not cpu_in:
            cpu_cores = current_cfg["cpu_cores"]
            break
        if cpu_in.isdigit() and 1 <= int(cpu_in) <= total_cpu:
            cpu_cores = int(cpu_in)
            break
        print(tr('     Lütfen 1 ile {} arasında bir sayı girin.').format(total_cpu))

    disk_gb = current_cfg["disk_gb"]
    if is_new_install:
        while True:
            disk_in = input(tr('  -> Disk Boyutu (GB) [Varsayılan: {}]: ').format(disk_gb)).strip()
            if not disk_in:
                break
            if disk_in.isdigit() and 8 <= int(disk_in) <= 2048:
                disk_gb = int(disk_in)
                break
            print(tr('     Lütfen en az 8 GB olacak şekilde bir sayı girin.'))

    while True:
        port_in = input(tr('  -> Web Port Numarası [Mevcut: {}]: ').format(current_cfg['web_port'])).strip()
        if not port_in:
            web_port = current_cfg["web_port"]
            break
        if port_in.isdigit() and 1024 <= int(port_in) <= 65535:
            web_port = int(port_in)
            break
        print(tr('     Lütfen 1024 ile 65535 arasında geçerli bir port girin.'))

    rdp_port = current_cfg.get("rdp_port", DEFAULT_RDP_PORT)
    vnc_port = current_cfg.get("vnc_port", DEFAULT_VNC_PORT)
    if item["family"] == "windows":
        while True:
            rdp_in = input(tr('  -> Sesli RDP Port Numarası [Mevcut: {}]: ').format(rdp_port)).strip()
            if not rdp_in:
                break
            if rdp_in.isdigit() and 1024 <= int(rdp_in) <= 65535 and int(rdp_in) != web_port:
                rdp_port = int(rdp_in)
                break
            print(tr('     Lütfen Web portundan farklı, 1024-65535 arasında bir port girin.'))
    else:
        while True:
            vnc_in = input(tr('  -> Yerel VNC Port Numarası [Mevcut: {}]: ').format(vnc_port)).strip()
            if not vnc_in:
                break
            if vnc_in.isdigit() and 1024 <= int(vnc_in) <= 65535 and int(vnc_in) != web_port:
                vnc_port = int(vnc_in)
                break
            print(tr('     Lütfen Web portundan farklı, 1024-65535 arasında bir port girin.'))

    new_cfg = {
        "ram_gb": ram_gb,
        "cpu_cores": cpu_cores,
        "disk_gb": disk_gb,
        "web_port": web_port,
        "rdp_port": rdp_port,
        "vnc_port": vnc_port,
        "storage_dir": storage_dir
    }
    for k, _, _ in QEMU_HW_FIELDS:
        new_cfg[k] = current_cfg.get(k, item.get(k, ""))
    new_cfg["qemu_args"] = current_cfg.get("qemu_args", "")
    if qemu_can_run(item) and get_engine() in ("qemu", "both"):
        cur_bm = new_cfg.get("boot_mode", "")
        cur_lbl = "UEFI" if cur_bm == "uefi" else ("BIOS" if cur_bm in ("legacy", "windows_legacy") else ("Auto" if get_lang() == "en" else "Otomatik"))
        bm_in = input(("  -> Boot Mode ([1] Auto, [2] UEFI, [3] BIOS/Legacy) [{}]: " if get_lang() == "en"
                       else "  -> Önyükleme Modu ([1] Otomatik, [2] UEFI, [3] BIOS/Legacy) [{}]: ").format(cur_lbl)).strip()
        if bm_in == "2":
            new_cfg["boot_mode"] = "uefi"
        elif bm_in == "3":
            new_cfg["boot_mode"] = "legacy"
        elif bm_in == "1":
            new_cfg["boot_mode"] = ""
    if input(tr('  -> QEMU Donanım Türlerini Özelleştir (e/h) [Varsayılan: h]: ')).strip().lower() in ("e", "y"):
        new_cfg.update(prompt_qemu_hw_settings(new_cfg))
    return new_cfg


def prompt_qemu_hw_settings(current_cfg):
    print(f"\n--- {tr('QEMU Donanım Türleri')} ---")
    print(tr('  [i] Seçenekler için Enter = mevcut/varsayılan, "-" = otomatik'))
    out = {}
    for key, label, opts in QEMU_HW_FIELDS:
        cur = current_cfg.get(key, "") or "auto"
        choices_str = ", ".join(o or "auto" for o in opts)
        while True:
            val = input(f"  {tr(label)} ({choices_str}) [{cur}]: ").strip()
            if not val:
                out[key] = current_cfg.get(key, "")
                break
            try:
                out[key] = normalize_qemu_hw_value(key, val)
                break
            except ValueError as e:
                print(f"  [!] {e}")
    cur_args = current_cfg.get("qemu_args", "")
    args_val = input(f"  {tr('Ek QEMU Argümanları (yok: -)')} [{cur_args}]: ").strip()
    if args_val:
        out["qemu_args"] = "" if args_val == "-" else args_val
    return out


def ask_network_mode(item, cfg):
    if is_ios_vm(item):
        cfg["lan_access"] = False
        return
    default_choice = "2" if is_headless() else "1"
    print(tr('\n--- Ağ Erişimi Seçin ---'))
    print(tr('  [1] Yalnızca Bu Bilgisayar (Localhost - 127.0.0.1)'))
    print(tr('  [2] Yerel Ağda Aç (LAN - Aynı modeme bağlı herkes erişebilir)'))
    prompt = f"Seçiminiz [Varsayılan: {default_choice}]: " if get_lang() == "tr" else f"Your choice [Default: {default_choice}]: "
    choice = input(prompt).strip() or default_choice
    cfg["lan_access"] = (choice == "2")


def start_installed_menu(kvm_enabled, total_cpu, total_ram):
    installed = my_vms(get_installed_vms(total_cpu, total_ram), core.CURRENT_USER)
    if not installed:
        print(tr("\n[i] Henüz kurulu bir işletim sistemi yok. Önce 'Yeni İşletim Sistemi Kur' seçeneğini kullanın."))
        return
    print(tr('\n--- Başlatılacak Kurulu Sistemi Seçin ---'))
    for idx, item in enumerate(installed, 1):
        c = item["config"]
        tag = get_family_label(item["family"])
        print(f"  [{idx}] [{tag}] {item['name']} ({item['size_gb']} GB | {c['ram_gb']}GB RAM, {c['cpu_cores']} CPU, Port:{c['web_port']})")
        print(tr('      Dizin: {}').format(item['path']))
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSeçiminiz: ')).strip()
    if choice == "0" or not choice.isdigit():
        return
    idx = int(choice) - 1
    if 0 <= idx < len(installed):
        target = installed[idx]
        ask_network_mode(target, target["config"])
        launch_container(kvm_enabled, target, target["config"], ask_connection(target, target["config"]))


def ask_arch():
    """Kullanıcıya işlemci ailesi ve bit sorar; iç mimari adını döndürür."""
    default_cpu = "2" if get_host_arch() == "arm64" else "1"
    cpu = input(tr('  -> İşlemci ([1] x86, [2] ARM) [Varsayılan: {}]: ').format(default_cpu)).strip() or default_cpu
    bits = input(tr('  -> Bit ([1] 32-bit, [2] 64-bit) [Varsayılan: 2]: ')).strip() or "2"
    return ARCH_MAP[("arm" if cpu == "2" else "x86", 32 if bits == "1" else 64)]


def choose_vm_engine(item, cfg):
    if get_engine() == "both" and qemu_can_run(item):
        cfg["vm_engine"] = "docker" if input(tr('Sanallaştırma motoru: [1] QEMU  [2] Docker (varsayılan 1): ')).strip() == "2" else "qemu"


def install_custom_iso(kvm_enabled, total_cpu, total_ram):
    print(tr("\n--- Özel ISO URL'si ile Sistem Kurulumu ---"))
    print(tr('[i] Doğrudan indirilebilir .iso, .qcow2 veya .img bağlantısı girebilirsiniz.'))
    custom_name = input(tr('  -> Sistem Adı (Örn: EndeavourOS, Haiku, ReactOS): ')).strip()
    if not custom_name:
        return
    iso_url = input(tr('  -> ISO / İmaj İndirme Bağlantısı (URL): ')).strip()
    if not iso_url.startswith(("http://", "https://")):
        print(tr('[!] Geçerli bir HTTP/HTTPS bağlantısı girmelisiniz.'))
        return
    arch = ask_arch()
    if not arch_native(arch, get_host_arch()):
        print(tr('[!] UYARI: Çapraz mimari emülasyonu ({} -> {}) KVM olmadan TCG ile çalışır ve belirgin şekilde YAVAŞ olacaktır.').format(get_host_arch(), arch))
    target = {
        "family": "custom",
        "arch": arch,
        "name": custom_name,
        "version": iso_url,
        "image": image_for_arch(arch),
        "default_disk": 32
    }
    target = instance_for(target, core.CURRENT_USER)
    if is_name_taken(target):
        print(tr('[!] Bu ad mevcut bir sistemle çakışıyor. Farklı bir ad girin.'))
        return
    custom_dir = ask_paths(tr('  -> Kurulum Dizini (isteğe bağlı, Enter = varsayılan): ')) if core.CURRENT_USER == admin_user() else ""
    if custom_dir:
        custom_dir = os.path.join(custom_dir, get_vm_id(target)) if os.path.basename(os.path.normpath(custom_dir)) != get_vm_id(target) else custom_dir
    set_owner(get_vm_id(target), core.CURRENT_USER)
    core.record("create", get_vm_id(target))
    default_cfg = assign_free_ports(load_vm_config(target, total_cpu, total_ram, custom_dir=custom_dir or None), get_installed_vms(total_cpu, total_ram))
    new_cfg = prompt_hardware_settings(target, total_cpu, total_ram, default_cfg, is_new_install=True)
    choose_vm_engine(target, new_cfg)
    if is_headless():
        ask_network_mode(target, new_cfg)
        save_vm_config(target, new_cfg)
    launch_container(kvm_enabled, target, new_cfg)


def ask_variant(group):
    """Alt sürümü olan sistemlerde hangisinin kurulacağını sorar; 0 = geri dön."""
    entries = group["entries"]
    if len(entries) > 1:
        en = get_lang() == "en"
        print(f"\n--- {group['name']}: {'Choose a sub-version' if en else 'Alt Sürüm Seçin'} ---")
        for idx, entry in enumerate(entries, 1):
            print(f"  [{idx}] {entry['label']}")
        print(tr('  [0] Geri Dön'))
    while True:
        choice = (input(tr('\nSeçiminiz: ')).strip() or "1") if len(entries) > 1 else "1"
        if choice == "0":
            return None
        if choice.isdigit() and 1 <= int(choice) <= len(entries):
            entry = entries[int(choice) - 1]
            return apply_variant(OS_CATALOG[entry["key"]], entry["variant"])


def ask_media(title):
    hint = "path or link, Enter = cancel" if get_lang() == "en" else "dosya yolu veya bağlantı, Enter = vazgeç"
    try:
        return input(f"  -> {title} ({hint}): ")
    except EOFError:
        return ""


core.MEDIA_PICKER = ask_media


def install_new_menu(kvm_enabled, total_cpu, total_ram):
    print(tr('\n--- Hangi Platformu Kurmak İstersiniz? ---'))
    shown = {i["family"] for i in OS_CATALOG.values() if engine_allows(i)}
    for number, family, label in (("1", "macos", tr('  [1] macOS / Mac OS (7.1 - Tahoe)')),
                                  ("2", "windows", tr('  [2] Windows (1.01 - 11, Server, ARM64)')),
                                  ("3", "linux", tr('  [3] Linux (x86 ve ARM, 32/64-bit)')),
                                  ("4", "bsd", tr('  [4] BSD (FreeBSD, OpenBSD, NetBSD, DragonFly, GhostBSD, OPNsense)')),
                                  ("5", "android", "  [5] Android (Bliss OS 16/15/14, Android-x86 9.0/8.1)"),
                                  ("6", "ios", tr('  [6] iOS (vphone-windows / qemu-ios - Gerçek iOS VM)')),
                                  ("7", "other", tr('  [7] Diğer / Retro (Haiku, ReactOS, FreeDOS, MINIX, OpenIndiana, 9front)'))):
        if family in shown:
            print(label)
    print(tr("  [8] Özel ISO URL'si ile Kur"))
    print(tr('  [0] Geri Dön'))
    fam_choice = input(tr('\nPlatform Seçiminiz (0-8): ')).strip()
    if fam_choice == "8":
        install_custom_iso(kvm_enabled, total_cpu, total_ram)
        return
    family_map = {"1": "macos", "2": "windows", "3": "linux", "4": "bsd", "5": "android", "6": "ios", "7": "other"}
    if fam_choice not in family_map:
        return
    family = family_map[fam_choice]
    with core.registry_snapshot():
        available = [(key, val) for key, val in OS_CATALOG.items() if val["family"] == family and engine_allows(val) and not is_vm_installed(instance_for(val, core.CURRENT_USER))]
    if not available:
        print(tr('\n[i] Desteklenen tüm {} sürümleri zaten kurulu!').format(get_family_label(family)))
        return
    if len({get_vm_arch(val) for _, val in available}) > 1:
        arch = ask_arch()
        available = [(key, val) for key, val in available if get_vm_arch(val) == arch]
        if not available:
            print(tr('\n[i] Bu seçimde kurulabilecek sistem yok.'))
            return
    print(tr('\n--- Kurulacak Yeni {} Sürümünü Seçin ---').format(get_family_label(family)))
    groups = menu_tree(available)
    for idx, group in enumerate(groups, 1):
        print(f"  [{idx}] {group['name']}")
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSeçiminiz: ')).strip()
    if choice == "0" or not choice.isdigit():
        return
    idx = int(choice) - 1
    if 0 <= idx < len(groups):
        target = ask_variant(groups[idx])
        if target is None:
            return
        if not arch_native(get_vm_arch(target), get_host_arch()):
            print(tr('[!] UYARI: Çapraz mimari emülasyonu ({} -> {}) KVM olmadan TCG ile çalışır ve belirgin şekilde YAVAŞ olacaktır.').format(get_host_arch(), get_vm_arch(target)))
        target = instance_for(target, core.CURRENT_USER)
        if target.get("hint"):
            print(f"[i] {tr(target['hint'])}")
        custom_dir = ask_paths(tr('  -> Kurulum Dizini (isteğe bağlı, Enter = varsayılan): ')) if core.CURRENT_USER == admin_user() else ""
        if custom_dir:
            custom_dir = os.path.join(custom_dir, get_vm_id(target)) if os.path.basename(os.path.normpath(custom_dir)) != get_vm_id(target) else custom_dir
        set_owner(get_vm_id(target), core.CURRENT_USER)
        core.record("create", get_vm_id(target))
        default_cfg = assign_free_ports(load_vm_config(target, total_cpu, total_ram, custom_dir=custom_dir or None), get_installed_vms(total_cpu, total_ram))
        new_cfg = prompt_hardware_settings(target, total_cpu, total_ram, default_cfg, is_new_install=True)
        choose_vm_engine(target, new_cfg)
        if is_headless():
            ask_network_mode(target, new_cfg)
            save_vm_config(target, new_cfg)
        launch_container(kvm_enabled, target, new_cfg)


def stop_containers_menu(total_cpu, total_ram):
    docker = get_docker_cmd()
    ok = True
    print(tr('[*] Çalışan tüm ZeroVM konteynerleri durduruluyor...'))
    try:
        names = subprocess.run(docker + ["ps", "--filter", "name=zerovm-", "--format", "{{.Names}}"],
                               capture_output=True, text=True).stdout.splitlines()
    except OSError:
        names = []
    for name in names:
        if name.startswith("zerovm-") and owner_of(name[7:]) == core.CURRENT_USER:
            if subprocess.run(docker + ["stop", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
                ok = False
    for item in my_vms(get_installed_vms(total_cpu, total_ram), core.CURRENT_USER):
        if is_arm32(item) or is_ios_vm(item) or is_wsl_qemu_vm(item) or is_host_qemu_vm(item) or native_vm_state(item) == "running":
            if vm_state(docker, item) in ("running", "paused") and not power_action(docker, item, "stop"):
                ok = False
    print(tr('[+] Tüm sanal makineler güvenli şekilde durduruldu.') if ok else tr('[!] İşlem başarısız.'))
    return ok


def delete_single_vm(total_cpu, total_ram):
    docker = get_docker_cmd()
    installed = my_vms(get_installed_vms(total_cpu, total_ram), core.CURRENT_USER)
    if not installed:
        print(tr('\n[i] Sistemde kurulu herhangi bir sanal işletim sistemi bulunamadı.'))
        return
    print(tr('\n--- Silmek İstediğiniz Kurulu Sistemi Seçin ---'))
    for idx, item in enumerate(installed, 1):
        print(f"  [{idx}] {item['name']} ({item['size_gb']} GB) -> {item['path']}")
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSeçiminiz: ')).strip()
    if choice == "0" or not choice.isdigit():
        return
    idx = int(choice) - 1
    if 0 <= idx < len(installed):
        target = installed[idx]
        confirm = input(tr("[!] '{}' ve TÜM VERİLERİ ({} GB) silinecek. Emin misiniz? (e/h): ").format(target['name'], target['size_gb'])).strip().lower()
        if confirm in ("e", "y"):
            if remove_vm(docker, target):
                print(tr('[+] {} başarıyla silindi.').format(target['name']))
            else:
                print(tr('[!] Bazı dosyalar silinemedi (izin sorunu olabilir).'))


def delete_icons_cli():
    if not os.path.isdir(core.ICON_ROOT):
        print(tr('[i] Silinecek logo yok.'))
        return
    count = len([n for n in os.listdir(core.ICON_ROOT) if os.path.isfile(os.path.join(core.ICON_ROOT, n))])
    if input(tr('{} logo dosyası silinecek (arayüzde harf rozetine dönülür). Emin misiniz? (e/h): ').format(count)).strip().lower() not in ("e", "y"):
        return
    print(tr('[+] Logolar silindi.') if remove_tree(core.ICON_ROOT) else tr('[!] Logo klasörü silinemedi.'))


def full_uninstall(total_cpu, total_ram, auto_confirm=False, remove_deps=False):
    docker = get_docker_cmd()
    installed = get_installed_vms(total_cpu, total_ram)
    if not auto_confirm:
        print(tr('\n[!!!] DİKKAT: ZEROVM TAM KALDIRMA İŞLEMİ [!!!]'))
        print(tr('Bu işlem aşağıdakilerin TAMAMINI sisteminizden kalıcı olarak silecektir:'))
        print(tr('  1. Çalışan veya durdurulmuş tüm ZeroVM konteynerleri'))
        print(tr("  2. İndirilen Docker imajları (dockurr/*, qemux/*)"))
        print(tr('  3. Kurulu olan tüm işletim sistemleri ve sanal diskler:'))
        for item in installed:
            print(f"     - {item['name']} -> {item['path']}")
        print(tr('  4. Paylaşılan dosyalar, anlık görüntüler, yedekler ve logolar: {}').format(core.HOME_DIR))
        print(tr('  5. Eski sürümlerden kalan dağınık ZeroVM klasörleri'))
        print(('  6. Kullanıcı hesapları ve güvenlik anahtarları: {}' if get_lang() != 'en'
               else '  6. User accounts and recovery keys: {}').format(core.ACCOUNTS_FILE))
        confirm = input(tr("ZeroVM'i ve her şeyi tamamen kaldırmak istediğinize emin misiniz? (EVET yazın): ")).strip()
        if confirm.upper() not in ("EVET", "YES"):
            print(tr('[*] Kaldırma işlemi iptal edildi.'))
            return False
        dep_ans = input(('Remove installed dependencies too (Docker / WSL2 / QEMU)? (y/n) [Default: n]: ' if get_lang() == 'en'
                         else 'İndirilen bağımlılıklar da kaldırılsın mı (Docker / WSL2 / QEMU)? (e/h) [Varsayılan: h]: ')).strip().lower()
        remove_deps = dep_ans in ("e", "y")

    ok = uninstall_all(docker, installed, interactive=not auto_confirm, remove_deps=remove_deps)
    core.CURRENT_USER = ""
    if not ok:
        raise SystemExit(1)
    return True


def pick_vm(total_cpu, total_ram):
    installed = my_vms(get_installed_vms(total_cpu, total_ram), core.CURRENT_USER)
    if not installed:
        print(tr('\n[i] Kurulu sistem yok.'))
        return None
    print()
    for idx, vm in enumerate(installed, 1):
        state = vm_state(get_docker_cmd(), vm) or tr('kapalı')
        print(f"  [{idx}] {vm['name']} ({state})")
    print(tr('  [0] Geri Dön'))
    choice = input(tr('\nSistem seçin: ')).strip()
    if choice.isdigit() and 1 <= int(choice) <= len(installed):
        return installed[int(choice) - 1]
    return None


def submenu(title, entries):
    """entries: (etiket, işlev) listesi. 0 ile geri dönülür."""
    while True:
        print(f"\n---------- {title} ----------")
        for idx, (label, _) in enumerate(entries, 1):
            print(f"  [{idx}] {label}")
        print(tr('  [0] Geri Dön'))
        choice = input(tr('\nSeçiminiz: ')).strip()
        if choice == "0":
            return
        if choice.isdigit() and 1 <= int(choice) <= len(entries):
            run_action(entries[int(choice) - 1][1])
        else:
            print(tr('Geçersiz seçim.'))


def ask_paths(prompt):
    raw = input(prompt).strip().strip('"').strip("'")
    return os.path.expanduser(raw) if raw else ""


def send_to_vm(vm):
    path = ask_paths(tr('Gönderilecek dosya/klasör yolu: '))
    if path:
        copy_items([path], get_shared_dir(vm))
        print(shared_help(vm))


def receive_from_vm(vm):
    folder = get_shared_dir(vm)
    names = sorted(os.listdir(folder))
    if not names:
        print(tr('[i] Paylaşım klasörü boş. Önce sanal sistemin içinden dosyayı oraya kopyalayın.'))
        print(shared_help(vm))
        return
    for idx, name in enumerate(names, 1):
        print(f"  [{idx}] {name}")
    choice = input(tr('Alınacak numara (0: vazgeç): ')).strip()
    if choice.isdigit() and 1 <= int(choice) <= len(names):
        dest = ask_paths(tr('Kaydedilecek klasör: '))
        if os.path.isdir(dest):
            copy_items([os.path.join(folder, names[int(choice) - 1])], dest)
        else:
            print(tr('[!] Klasör bulunamadı.'))


def backup_cli(vm):
    folder = ask_paths(tr('Yedeğin kaydedileceği klasör [Enter: {}]: ').format(core.BACKUP_ROOT))
    if not folder:
        folder = core.BACKUP_ROOT
        os.makedirs(folder, exist_ok=True)
    if os.path.isdir(folder):
        dest = unique_path(folder, f"{get_vm_id(vm)}-yedek.tar")
        if os.path.abspath(folder) == os.path.abspath(core.BACKUP_ROOT):
            set_owner("backup:" + os.path.basename(dest), core.CURRENT_USER)
        backup_vm(get_docker_cmd(), vm, dest)
    else:
        print(tr('[!] Klasör bulunamadı.'))


def restore_cli():
    path = ask_paths(tr('Yedek dosyasının yolu (.tar) [Enter: yedekler klasöründen seç]: '))
    if not path:
        names = sorted(n for n in os.listdir(core.BACKUP_ROOT) if n.endswith(".tar") and owner_of("backup:" + n) == core.CURRENT_USER) if os.path.isdir(core.BACKUP_ROOT) else []
        if not names:
            print(tr('[i] {} içinde yedek yok.').format(core.BACKUP_ROOT))
            return
        for idx, name in enumerate(names, 1):
            print(f"  [{idx}] {name}")
        choice = input(tr('Numara (0: vazgeç): ')).strip()
        if not (choice.isdigit() and 1 <= int(choice) <= len(names)):
            return
        path = os.path.join(core.BACKUP_ROOT, names[int(choice) - 1])
    name = os.path.basename(path)
    if os.path.dirname(os.path.realpath(path)) == os.path.realpath(core.BACKUP_ROOT) and owner_of("backup:" + name) != core.CURRENT_USER:
        print("[!] You do not have access to this." if get_lang() == "en" else "[!] Bu işlem için yetkiniz yok.")
        return
    restore_vm(path, core.CURRENT_USER)


def clone_cli(vm):
    name = input(tr('Klonun adı: ')).strip()
    if name:
        clone_vm(get_docker_cmd(), vm, name)


def settings_cli(vm):
    print(tr("[i] Değiştirmek istemediğiniz alanda Enter'a basın."))
    changes = {}
    for key, label in (("label", tr('Ad')), ("notes", tr('Not')), ("ram_gb", tr('RAM (GB)')), ("cpu_cores", "CPU"),
                       ("disk_gb", tr('Disk (GB, yalnızca büyür)')), ("web_port", tr('Web portu')), ("rdp_port", tr('RDP portu')),
                       ("vnc_port", tr('VNC portu')), ("extra_ports", tr('Port yönlendirme (2222:22,8080:80 | yok: -)')),
                       ("shared", tr('Paylaşımlı klasör (e/h)'))):
        current = vm["name"] if key == "label" else vm["config"].get(key, True if key == "shared" else "")
        value = input(f"  {label} [{current}]: ").strip()
        if value:
            changes[key] = value.lower() in ("e", "y") if key == "shared" else ("" if value == "-" else value)
    ok, reason = gpu3d_status(vm, vm["config"])
    if ok:
        cur = "e/y" if vm["config"].get("gpu3d") else "h/n"
        value = input(("  3D acceleration (y/n) [{}]: " if get_lang() == "en" else "  3D hızlandırma (e/h) [{}]: ").format(cur)).strip()
        if value:
            changes["gpu3d"] = value.lower() in ("e", "y")
    else:
        print(("  3D acceleration: " if get_lang() == "en" else "  3D hızlandırma: ") + reason)
    ok, reason = gpu_passthrough_status(vm, vm["config"], "")
    gpus = list_gpus() if ok else []
    if gpus or vm["config"].get("gpu_pci"):
        print(f"  GPU Passthrough [{vm['config'].get('gpu_pci') or ('off' if get_lang() == 'en' else 'kapalı')}]:")
        print("    [0] " + ("Off" if get_lang() == "en" else "Kapalı"))
        for idx, gpu in enumerate(gpus, 1):
            ready, why = gpu_passthrough_status(vm, vm["config"], gpu["addr"])
            print(f"    [{idx}] {gpu['label']}" + ("" if ready else f"  -> {why}"))
        value = input(tr('\nSeçiminiz: ')).strip()
        if value == "0":
            changes["gpu_pci"] = ""
        elif value.isdigit() and 1 <= int(value) <= len(gpus):
            changes["gpu_pci"] = gpus[int(value) - 1]["addr"]
    else:
        print("  GPU Passthrough: " + (reason or ("no graphics card found" if get_lang() == "en" else "ekran kartı bulunamadı")))
    if is_host_qemu_vm(vm) or vm.get("config", {}).get("vm_engine") == "qemu":
        cur_bm = vm["config"].get("boot_mode", "")
        cur_lbl = "UEFI" if cur_bm == "uefi" else ("BIOS" if cur_bm in ("legacy", "windows_legacy") else ("Auto" if get_lang() == "en" else "Otomatik"))
        bm_in = input(("  Boot Mode ([1] Auto, [2] UEFI, [3] BIOS/Legacy) [{}]: " if get_lang() == "en"
                       else "  Önyükleme Modu ([1] Otomatik, [2] UEFI, [3] BIOS/Legacy) [{}]: ").format(cur_lbl)).strip()
        if bm_in == "2":
            changes["boot_mode"] = "uefi"
        elif bm_in == "3":
            changes["boot_mode"] = "legacy"
        elif bm_in == "1":
            changes["boot_mode"] = ""
    if input(tr('  -> QEMU Donanım Türlerini Özelleştir (e/h) [Varsayılan: h]: ')).strip().lower() in ("e", "y"):
        changes.update(prompt_qemu_hw_settings(vm["config"]))
    try:
        update_settings(vm, changes)
        print(tr('[+] Kaydedildi. Yeniden başlatınca uygulanır.'))
    except ValueError as e:
        print(f"[!] {e}")


def snapshot_cli(vm, action):
    docker = get_docker_cmd()
    names = list_snapshots(vm)
    if action == "take":
        take_snapshot(docker, vm, input(tr('Anlık görüntü adı: ')))
        return
    if not names:
        print(tr('[i] Anlık görüntü yok.'))
        return
    for idx, name in enumerate(names, 1):
        print(f"  [{idx}] {name}")
    choice = input(tr('Numara (0: vazgeç): ')).strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(names):
        return
    name = names[int(choice) - 1]
    if input(tr("'{}' için emin misiniz? (e/h): ").format(name)).strip().lower() not in ("e", "y"):
        return
    if action == "restore":
        restore_snapshot(docker, vm, name)
    else:
        delete_snapshot(vm, name)


def language_menu():
    print("\n--- Dil / Language ---")
    print(tr('  [1] Türkçe\n  [2] English\n  [0] Geri / Back'))
    choice = input("> ").strip()
    if choice in ("1", "2"):
        set_lang("tr" if choice == "1" else "en")
        print(tr('[+] Dil değiştirildi: Türkçe') if choice == "1" else "[+] Language changed: English")


def ask_engine():
    current = {"docker": "1", "qemu": "2", "both": "3"}[get_engine()]
    print("\n" + tr('Sanallaştırma motorunu seçin:'))
    print(tr('  [1] Docker (tüm sistemler; Windows/macOS dahil)'))
    print(tr('  [2] QEMU (Docker gerekmez; BSD, Android ve .iso bağlantılı sistemler)'))
    print(tr('  [3] İkisi (uygun sistemler QEMU, diğerleri Docker)'))
    choice = input(tr('Seçiminiz [1-3, varsayılan {}]: ').format(current)).strip() or current
    set_engine({"2": "qemu", "3": "both"}.get(choice, "docker"))


def change_engine_menu():
    before = get_engine()
    ask_engine()
    now = get_engine()
    if now == before:
        return
    lbl = {"docker": "Docker", "qemu": "QEMU", "both": tr('İkisi birden')}.get(now, now)
    print(tr('[*] Sanallaştırma motoru değiştiriliyor: {}...').format(lbl))
    unused = unused_engine_deps_label(now)
    if unused:
        ans = input(('Remove unused {} dependencies too? (y/n) [Default: n]: ' if get_lang() == 'en'
                     else 'Artık gerekmeyen {} bağımlılıkları da kaldırılsın mı? (e/h) [Varsayılan: h]: ').format(unused)).strip().lower()
        if ans in ("e", "y"):
            cleanup_unused_dependencies(now)
    print(tr('[*] Bağımlılıklar kontrol ediliyor...'))
    system, distro = get_os_info()
    cpu, ram = get_host_specs()
    if system == "windows":
        setup_windows_environment(max(4, ram // 2), max(2, cpu // 2))
    elif system == "darwin":
        setup_macos_environment()
    else:
        if os.path.exists(core.ENV_READY_FLAG):
            os.remove(core.ENV_READY_FLAG)
        setup_linux_environment(distro)
    print(tr('[+] Bağımlılıklar hazır.'))


def first_run_welcome_cli(non_interactive=False):
    if os.path.exists(core.ENV_READY_FLAG):
        return
    if os.path.isfile(core.WELCOME_DONE_FLAG):
        try:
            with open(core.WELCOME_DONE_FLAG, "r", encoding="utf-8") as f:
                if f.read().strip() == "reboot":
                    print("\n" + tr('[*] Önceki kurulum devam ettiriliyor...'))
                    return
            os.remove(core.WELCOME_DONE_FLAG)
        except OSError:
            pass
    if not non_interactive:
        print("\n=== Dil / Language ===")
        print("  [1] Türkçe")
        print("  [2] English")
        lc = input("Seçiminiz / Choice [1-2]: ").strip()
        if lc in ("1", "2"):
            set_lang("tr" if lc == "1" else "en")
    if not non_interactive and not is_android_host():
        ask_engine()
    specs = get_detailed_specs()
    deps = get_dependency_status()
    recs = get_vm_recommendations(specs)
    print("\n" + tr('=== ZeroVM Karşılama ve İlk Kurulum ==='))
    print("\n" + tr('[1] Sistem Özellikleri'))
    print(f"  OS     : {specs['os']}")
    print(f"  CPU    : {specs['cpu_name']} ({specs['cpu_cores']} CPU)")
    print(f"  RAM    : {specs['ram_gb']} GB")
    print(f"  GPU    : {specs['gpu_name']}")
    print(f"  KVM    : {tr('AKTİF') if specs['kvm'] else tr('KAPALI')}")
    print("\n" + tr('[2] Gerekli Programlar ve Bağımlılıklar'))
    for d in deps:
        mark = "✓" if d["ok"] else "✗"
        print(f"  [{mark}] {d['name']}")
    print("\n" + tr('[3] Akıcı Çalışacak Sanal Makineler'))
    for r in recs:
        mark = "✓" if r["ok"] else "!"
        print(f"  [{mark}] {r['name']}: {r['note']}")
    if not non_interactive:
        print("\n" + tr('[4] Kurulum Konumu'))
        chosen = input(tr('ZeroVM veri klasörü [Varsayılan: {}]: ').format(core.HOME_DIR)).strip()
        if chosen:
            set_home_dir(chosen)
        if any(not d["ok"] for d in deps):
            ans = input(tr('Eksik (✗) bağımlılıklar kurulup devam edilsin mi? (E/h): ')).strip().lower()
            if ans in ("h", "n"):
                pause_and_exit(0)
    os.makedirs(core.HOME_DIR, exist_ok=True)


def app_settings_cli(total_cpu, total_ram):
    en = get_lang() == "en"
    saved = {}
    try:
        with open(core.SETTINGS_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        pass
    print(f"\n--- {'General Settings' if en else 'Genel Ayarlar'} ---")
    print(f"  {'Current ZeroVM folder' if en else 'Mevcut ZeroVM klasörü'}: {core.HOME_DIR}")
    new_home = ask_paths(('New ZeroVM folder (Enter = keep): ' if en else 'Yeni ZeroVM klasörü (Enter = koru): '))
    if new_home and os.path.abspath(os.path.expanduser(new_home)) != core.HOME_DIR:
        set_home_dir(new_home)
        os.makedirs(core.HOME_DIR, exist_ok=True)
        with open(core.ENV_READY_FLAG, "w", encoding="utf-8") as f:
            f.write("ok")
    for key, lbl, lo, hi, default in (
        ("default_ram", "Default RAM (GB)" if en else "Varsayılan RAM (GB)", 1, total_ram, max(2, min(8, total_ram // 2))),
        ("default_cpu", "Default CPU" if en else "Varsayılan CPU", 1, total_cpu, max(1, min(4, total_cpu // 2))),
        ("default_port", "Base Web Port" if en else "Başlangıç Web Portu", 1024, 65530, DEFAULT_PORT),
    ):
        cur = saved.get(key, default)
        val = input(f"  {lbl} [{cur}]: ").strip()
        if val.isdigit() and lo <= int(val) <= hi:
            saved[key] = int(val)
    os.makedirs(core.HOME_DIR, exist_ok=True)
    with open(core.SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(saved, f, indent=4)
    print(tr('[+] Tamam.'))


def check_deps_cli(total_cpu, total_ram):
    en = get_lang() == "en"
    specs = get_detailed_specs()
    deps = get_dependency_status()
    print(f"\n--- {'Dependencies & Hardware' if en else 'Bağımlılıklar & Donanım'} ---")
    print(f"  OS: {specs['os']} | CPU: {specs['cpu_cores']} | RAM: {specs['ram_gb']} GB | KVM/Virt: {tr('AKTİF') if specs['kvm'] else tr('KAPALI')}")
    for d in deps:
        print(f"  [{'✓' if d['ok'] else '✗'}] {d['name']}")
    if any(not d["ok"] for d in deps):
        if input(('Install missing dependencies? (y/n): ' if en else 'Eksik bağımlılıklar kurulsun mu? (e/h): ')).strip().lower() in ("e", "y"):
            if os.path.isfile(core.ENV_READY_FLAG):
                os.remove(core.ENV_READY_FLAG)
            sys_name, distro = get_os_info()
            if sys_name == "windows":
                setup_windows_environment(max(4, total_ram // 2), max(2, total_cpu // 2))
            elif sys_name == "darwin":
                setup_macos_environment()
            else:
                setup_linux_environment(distro)


def show_web_url_cli():
    env_file = "/etc/zerovm/zerovm-web.env"
    port, tok = "8090", ""
    if os.path.isfile(env_file):
        try:
            with open(env_file, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            m_p = re.search(r"^ZEROVM_WEB_PORT=(\d+)", txt, re.M)
            m_t = re.search(r"^ZEROVM_WEB_TOKEN=(.+)$", txt, re.M)
            if m_p:
                port = m_p.group(1)
            if m_t:
                tok = m_t.group(1).strip()
        except OSError:
            pass
    if not tok and os.path.isfile(core.SETTINGS_FILE):
        try:
            with open(core.SETTINGS_FILE, "r", encoding="utf-8") as f:
                tok = str(json.load(f).get("web_token") or "")
        except (OSError, ValueError):
            pass
    if shutil.which("systemctl"):
        st = subprocess.run(["systemctl", "is-active", "zerovm-web.service"], capture_output=True, text=True)
        print(f"zerovm-web.service: {st.stdout.strip() or 'unavailable'}")
    if tok:
        print(f"LAN URL  : https://{get_lan_ip()}:{port}/?token={tok}")
        print(f"Local URL: https://127.0.0.1:{port}/?token={tok}")
    else:
        print(tr('[i] Kayıtlı web token bulunamadı. Başlatmak için: zerovm --web --lan'))


def start_web_gui_cli(host=None, port=None, token=""):
    gui_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zerovm_gui.py")
    if not os.path.isfile(gui_script):
        print(tr('[!] zerovm_gui.py bulunamadı.'))
        return
    if not sys.stdin.isatty() or is_headless():
        # Terminal yoksa soru sorulamaz: güvenli varsayılanlar (yalnızca bu bilgisayar)
        host = host or "127.0.0.1"
        port = port or free_port(8090, set())
    if host is None:
        default_choice = "2" if is_headless() else "1"
        print(tr('\n--- Web Arayüzü (GUI) Erişim Modu ---'))
        print(tr('  [1] Yalnızca Bu Bilgisayar (Localhost - 127.0.0.1 / SSH Tüneli)'))
        print(tr('  [2] Yerel Ağ / Başka Ağdan Erişim (0.0.0.0 - LAN)'))
        choice = input(tr('Seçiminiz [Varsayılan: {}]: ').format(default_choice)).strip() or default_choice
        host = "0.0.0.0" if choice == "2" else "127.0.0.1"
    if port is None:
        default_port = free_port(8090, set())
        raw_port = input(tr('  -> Web Arayüzü Portu [Varsayılan: {}]: ').format(default_port)).strip()
        if raw_port.isdigit() and 1024 <= int(raw_port) <= 65535:
            port = int(raw_port)
        else:
            port = default_port
    if host == "0.0.0.0":
        open_lan_firewall_ports("webui", [port])
    cmd = [sys.executable, gui_script, "--host", host, "--port", str(port)]
    if token:
        cmd.extend(["--token", token])
    if is_headless():
        cmd.extend(["--no-browser", "--headless"])
    print(tr('[*] Web arayüzü başlatılıyor (durdurmak için Ctrl+C)...'))
    try:
        return subprocess.run(cmd, check=False).returncode
    except KeyboardInterrupt:
        print(tr('\n[*] Web arayüzü durduruldu.'))
        return 130


def floppy_cli(vm):
    en = get_lang() == "en"
    if vm.get("retro") != "dos":
        print("[i] Only for Windows 1.x - 3.x." if en else "[i] Yalnızca Windows 1.x - 3.x için.")
        return
    names = floppy_images(vm)
    print("  [0] " + ("Eject" if en else "Disketi çıkar"))
    for idx, name in enumerate(names, 1):
        print(f"  [{idx}] {name}")
    choice = input(tr('\nSeçiminiz: ')).strip()
    if choice.isdigit() and int(choice) <= len(names):
        try:
            change_floppy(vm, names[int(choice) - 1] if int(choice) else "")
            print("[+] OK")
        except ValueError as e:
            print(f"[!] {e}")


def parse_cli_args():
    parser = argparse.ArgumentParser(description="ZeroVM - Universal VM Manager (TTY / Server CLI)")
    parser.add_argument("--headless", action="store_true", help="Run in headless/TTY mode (no GUI or browser)")
    parser.add_argument("--setup", action="store_true", help="Check and install host dependencies, then exit")
    parser.add_argument("-y", "--yes", action="store_true", help="Non-interactive mode for --setup")
    parser.add_argument("--engine", choices=ENGINES, help="Engine for new VMs (saved)")
    parser.add_argument("--list", action="store_true", help="List installed VMs and exit")
    parser.add_argument("--downloads", action="store_true", help="List active or paused ISO downloads and exit")
    parser.add_argument("--start", metavar="VM", help="Start an installed VM by name or ID")
    parser.add_argument("--floppy", nargs="+", metavar=("VM", "IMG"), help="Change (or eject) the floppy of a running DOS VM")
    parser.add_argument("--stop", metavar="VM", help="Stop a running VM by name or ID")
    parser.add_argument("--pause", metavar="VM", help="Pause a running VM by name or ID")
    parser.add_argument("--resume", metavar="VM", help="Resume a paused VM by name or ID")
    parser.add_argument("--restart", metavar="VM", help="Restart an installed VM by name or ID")
    parser.add_argument("--delete", metavar="VM", help="Delete an installed VM by name or ID")
    parser.add_argument("--auto-backup", action="store_true", help="Run due automatic backups and exit (cron / Task Scheduler)")
    parser.add_argument("--stop-all", action="store_true", help="Stop all running VMs")
    parser.add_argument("--info", metavar="VM", help="Show detailed info for a VM")
    network = parser.add_mutually_exclusive_group()
    network.add_argument("--lan", action="store_true", help="Bind --start or --web to the LAN")
    network.add_argument("--local", action="store_true", help="Bind --start or --web to localhost")
    parser.add_argument("--web", action="store_true", help="Start the ZeroVM Web GUI (--lan or --local, --port)")
    parser.add_argument("--web-url", action="store_true", help="Show ZeroVM Web GUI URL and service status")
    parser.add_argument("--port", type=int, default=None, help="Port for --web")
    parser.add_argument("--token", default="", help="Custom access token for --web")
    parser.add_argument("--uninstall", action="store_true", help="Completely uninstall ZeroVM (VMs, containers, images, and service)")
    parser.add_argument("--check-links", action="store_true", help="Test every ISO download link in the catalog")
    parser.add_argument("--remove-deps", action="store_true", help="With --uninstall, also remove installed Docker / WSL2 / QEMU dependencies")
    parser.add_argument("--clone", nargs=2, metavar=("VM", "NAME"), help="Clone a VM")
    parser.add_argument("--snapshot", nargs=2, metavar=("VM", "NAME"), help="Take a snapshot")
    parser.add_argument("--snapshot-restore", nargs=2, metavar=("VM", "NAME"), help="Restore a snapshot")
    parser.add_argument("--snapshot-delete", nargs=2, metavar=("VM", "NAME"), help="Delete a snapshot")
    parser.add_argument("--snapshots", metavar="VM", help="List snapshots of a VM")
    parser.add_argument("--backup", metavar="VM", help="Back up a VM")
    parser.add_argument("--restore", metavar="FILE", help="Restore a backup (file name in the backup folder)")
    parser.add_argument("--logs", metavar="VM", help="Show logs of a VM")
    parser.add_argument("--fetch-icons", action="store_true", help="Download missing OS logos")
    parser.add_argument("--delete-icons", action="store_true", help="Delete downloaded OS logos")
    return parser.parse_args()


def _find_installed_vm(query, total_cpu, total_ram, exact_only=False):
    q = (query or "").strip().lower()
    for vm in my_vms(get_installed_vms(total_cpu, total_ram), core.CURRENT_USER):
        if get_vm_id(vm).lower() == q or vm["name"].lower() == q or os.path.basename(vm["path"]).lower() == q:
            return vm
    matches = [vm for vm in my_vms(get_installed_vms(total_cpu, total_ram), core.CURRENT_USER)
               if exact_only is False and q and (q in get_vm_id(vm).lower() or q in vm["name"].lower())]
    if len(matches) > 1:
        names = ", ".join(get_vm_id(vm) for vm in matches)
        print(f"[!] Ambiguous name, use one of: {names}" if get_lang() == "en"
              else f"[!] Ad birden çok sisteme uyuyor, birini tam yazın: {names}")
    return matches[0] if len(matches) == 1 else None


def list_vms_cli(docker, total_cpu, total_ram):
    installed = my_vms(get_installed_vms(total_cpu, total_ram), core.CURRENT_USER)
    if not installed:
        print(tr("\n[i] Henüz kurulu bir işletim sistemi yok."))
        return
    for vm in installed:
        c = vm["config"]
        st = vm_state(docker, vm) or tr('kapalı')
        net = "LAN" if c.get("lan_access") else "Localhost"
        print(f"- [{st}] {vm['name']} (id: {get_vm_id(vm)} | {c['ram_gb']}GB RAM, {c['cpu_cores']} CPU | Port:{c['web_port']} | {net})")


def _require_vm(query, total_cpu, total_ram, exact_only=False):
    vm = _find_installed_vm(query, total_cpu, total_ram, exact_only)
    if not vm:
        print(tr('Sistem bulunamadı.') + f" ({query})")
        sys.exit(1)
    return vm


PASSWORD_HELP = {False: "İstediğiniz parolayı girebilirsiniz (güvenlik önerisi: 12+ karakter, büyük/küçük harf, rakam, sembol).",
                 True: "Any password is allowed (recommended: 12+ chars, upper/lower, digit, symbol)."}


def _warn_weak(name, password):
    if core.password_issues(password, name):
        print("[!] Your password is weak. Change it under Account." if get_lang() == "en"
              else "[!] Parolanız zayıf. Hesap menüsünden değiştirin.")


def _ask_new_account():
    import getpass
    while True:
        en = get_lang() == "en"
        name = input("New username: " if en else "Yeni kullanıcı adı: ")
        print(PASSWORD_HELP[en])
        password = getpass.getpass("Password: " if en else "Parola: ")
        _, strength_msg = core.password_strength_info(password, name)
        print(f"  [i] {strength_msg}")
        if password != getpass.getpass("Repeat password: " if en else "Parola (tekrar): "):
            print("Passwords do not match." if en else "Parolalar eşleşmiyor.")
            continue
        error = core.create_account(name, password)
        if not error:
            rkey = core.pop_recovery_key(name)
            print("[+] Account created." if en else "[+] Hesap oluşturuldu.")
            if rkey:
                print("\n==================================================")
                print(("  SECURITY / RECOVERY KEY: " if en else "  GÜVENLİK / KURTARMA ANAHTARI: ") + rkey)
                print("  " + ("Save this key safely! If you forget your password, it is the only way to reset it." if en
                             else "Bu anahtarı mutlaka kaydedin! Şifrenizi unutursanız yalnızca bu anahtarla sıfırlayabilirsiniz."))
                print("==================================================\n")
            return name.strip().lower()
        print(error)


def _recover_password_cli():
    import getpass
    en = get_lang() == "en"
    name = input("Username: " if en else "Kullanıcı adı: ").strip().lower()
    rkey = input("Security Key (ZVM-...): " if en else "Güvenlik Anahtarı (ZVM-...): ").strip()
    print(PASSWORD_HELP[en])
    pw = getpass.getpass("New password: " if en else "Yeni parola: ")
    _, strength_msg = core.password_strength_info(pw, name)
    print(f"  [i] {strength_msg}")
    if pw != getpass.getpass("Repeat password: " if en else "Yeni parola (tekrar): "):
        print("Passwords do not match." if en else "Parolalar eşleşmiyor.")
        return
    err, new_key = core.recover_password_with_key(name, rkey, pw)
    if err:
        print(f"[!] {err}")
        return
    print("[+] Password updated." if en else "[+] Parola güncellendi.")
    if new_key:
        print(("  NEW SECURITY KEY (save it!): " if en else "  YENİ GÜVENLİK ANAHTARI (kaydedin!): ") + new_key)


def cli_login():
    """Giriş yapılan kullanıcı adını döndürür; başarısızsa programdan çıkar."""
    import getpass
    import time
    en = get_lang() == "en"
    if not core.has_accounts():
        if not sys.stdin.isatty():
            sys.exit("No account yet. Run zerovm.py in a terminal first." if en else "Henüz hesap yok. Önce zerovm.py'yi terminalde çalıştırın.")
        print("Create your first account." if en else "İlk hesabınızı oluşturun.")
        return _ask_new_account()
    name, password = os.environ.get("ZEROVM_USER"), os.environ.get("ZEROVM_PASSWORD")
    if name and password:
        if core.check_account(name, password):
            core.record("login", "terminal", user=name.strip().lower())
            return name.strip().lower()
        sys.exit("Wrong username or password." if en else "Kullanıcı adı veya parola yanlış.")
    if not sys.stdin.isatty():
        sys.exit("Set ZEROVM_USER and ZEROVM_PASSWORD." if en else "ZEROVM_USER ve ZEROVM_PASSWORD ayarlayın.")
    for _ in range(5):
        name = input("Username (or 'r' to recover): " if en else "Kullanıcı adı (şifre sıfırlamak için 'r'): ")
        if name.strip().lower() == "r":
            _recover_password_cli()
            continue
        password = getpass.getpass("Password: " if en else "Parola: ")
        if core.check_account(name, password):
            core.record("login", "terminal", user=name.strip().lower())
            _warn_weak(name.strip().lower(), password)
            return name.strip().lower()
        print("Wrong username or password." if en else "Kullanıcı adı veya parola yanlış.")
        time.sleep(2)
    sys.exit(1)


def show_activity_cli():
    rows = core.read_activity(core.CURRENT_USER, 40)
    for e in reversed(rows):
        print(f"  {e['time']}  {e['action']:<20} {e['target']:<28} {e['status']} {e.get('detail', '')}")
    if not rows:
        print("  No activity yet." if get_lang() == "en" else "  Henüz işlem kaydı yok.")


def auto_backup_menu():
    en, now = get_lang() == "en", core.get_auto_backup(core.CURRENT_USER)
    hours = input(f"Interval in hours, 0=off [{now['hours']}]: " if en else f"Kaç saatte bir, 0=kapalı [{now['hours']}]: ").strip()
    keep = input(f"Copies to keep per system [{now['keep']}]: " if en else f"Sistem başına saklanacak kopya [{now['keep']}]: ").strip()
    try:
        core.set_auto_backup(core.CURRENT_USER, hours or now["hours"], keep or now["keep"])
        print("Saved. Runs while the web panel is open, or with --auto-backup." if en
              else "Kaydedildi. Web paneli açıkken ya da --auto-backup ile çalışır.")
    except ValueError as e:
        print(f"[!] {e}")


def users_menu(admin):
    """Yönetici: kullanıcıları listele, parola sıfırla, sil."""
    import getpass
    while True:
        en = get_lang() == "en"
        L = lambda tr_text, en_text: en_text if en else tr_text
        others = [u for u in core.list_users() if u != admin]
        print(f"\n---------- {L('Kullanıcılar', 'Users')} ----------")
        for idx, name in enumerate(others, 1):
            print(f"  [{idx}] {display_name(name)} (@{name})")
        if not others:
            print(L("  Başka hesap yok.", "  No other accounts."))
        print(tr('  [0] Geri Dön'))
        choice = input(tr('\nSeçiminiz: ')).strip()
        if choice == "0":
            return
        if not (choice.isdigit() and 1 <= int(choice) <= len(others)):
            print(tr('Geçersiz seçim.'))
            continue
        target = others[int(choice) - 1]
        print(L("  [1] Parolayı sıfırla\n  [2] Hesabı sil\n  [0] Vazgeç", "  [1] Reset password\n  [2] Delete account\n  [0] Cancel"))
        action = input(tr('\nSeçiminiz: ')).strip()
        if action not in ("1", "2"):
            continue
        if not core.check_account(admin, getpass.getpass(L("Yönetici parolanız: ", "Your administrator password: "))):
            print(L("Parola yanlış.", "Wrong password."))
            continue
        if action == "1":
            print(PASSWORD_HELP[en])
            password = getpass.getpass(L("Yeni parola: ", "New password: "))
            if password != getpass.getpass(L("Parola (tekrar): ", "Repeat password: ")):
                print(L("Parolalar eşleşmiyor.", "Passwords do not match."))
                continue
            error = core.reset_password(admin, target, password)
        else:
            sure = input(L(f"'{target}' silinsin mi? Sistemleri size geçer (e/h): ", f"Delete '{target}'? Its systems move to you (y/n): ")).strip().lower()
            if sure not in ("e", "y"):
                continue
            error = core.delete_account(admin, target)
        print(error or L("[+] Tamam.", "[+] Done."))


def account_menu(user):
    """Hesap alt menüsü. Menüden çıkarken etkin kullanıcıyı döndürür."""
    import getpass
    while True:
        en = get_lang() == "en"
        L = lambda tr_text, en_text: en_text if en else tr_text
        role = L("Yönetici", "Administrator") if user == admin_user() else L("Standart kullanıcı", "Standard user")
        print(f"\n---------- {L('Hesap', 'Account')} ----------")
        print(f"  {display_name(user)} (@{user}) - {role}\n")
        print(L("  [1] Görünen adı değiştir\n  [2] Kullanıcı adını değiştir\n  [3] Parolayı değiştir",
                "  [1] Change display name\n  [2] Change username\n  [3] Change password"))
        print(L("  [4] Hesap değiştir / çıkış yap\n  [7] Yeni güvenlik anahtarı oluştur",
                "  [4] Switch account / sign out\n  [7] Regenerate security key"))
        is_admin_user = user == admin_user()
        if is_admin_user:
            print(L("  [5] Yeni hesap oluştur\n  [6] Kullanıcıları yönet", "  [5] Create new account\n  [6] Manage users"))
        print(tr('  [0] Geri Dön'))
        choice = input(tr('\nSeçiminiz: ')).strip()
        if choice == "0":
            return user
        if choice == "7":
            if core.check_account(user, getpass.getpass(L("Mevcut parola: ", "Current password: "))):
                new_key = core.regenerate_recovery_key(user)
                print(L("  YENİ GÜVENLİK ANAHTARI (kaydedin!): ", "  NEW SECURITY KEY (save it!): ") + new_key)
            else:
                print(L("Parola yanlış.", "Wrong password."))
            continue
        if choice == "4":
            # ortam değişkenleri kalırsa aynı hesaba kendiliğinden geri girilir
            os.environ.pop("ZEROVM_USER", None)
            os.environ.pop("ZEROVM_PASSWORD", None)
            try:
                user = core.CURRENT_USER = cli_login()
            except KeyboardInterrupt:
                sys.exit(130)  # çıkış yapıldı: eski hesapla menüye dönülmesin
            continue
        if choice == "5" and is_admin_user:
            _ask_new_account()
            continue
        if choice == "6" and is_admin_user:
            users_menu(user)
            continue
        display, name, current, password = display_name(user), user, "", ""
        if choice == "1":
            display = input(L("Yeni görünen ad: ", "New display name: ")).strip()
            if not display:
                continue
        elif choice == "2":
            name = input(L("Yeni kullanıcı adı: ", "New username: ")).strip()
            if not name:
                continue
            current = getpass.getpass(L("Mevcut parola: ", "Current password: "))
        elif choice == "3":
            current = getpass.getpass(L("Mevcut parola: ", "Current password: "))
            password = getpass.getpass(L("Yeni parola: ", "New password: "))
            if not password:
                continue
            _, strength_msg = core.password_strength_info(password, user)
            print(f"  [i] {strength_msg}")
            if password != getpass.getpass(L("Parola (tekrar): ", "Repeat password: ")):
                print(L("Parolalar eşleşmiyor.", "Passwords do not match."))
                continue
        else:
            print(tr('Geçersiz seçim.'))
            continue
        # görünen ad hiç ayarlanmadıysa kullanıcı adıyla birlikte değişsin
        if choice == "2" and display == user:
            display = ""
        error, user = core.update_account(user, display, name, current, password)
        core.CURRENT_USER = user
        print(error or L("[+] Kaydedildi.", "[+] Saved."))


def main():
    args = parse_cli_args()
    if args.headless:
        os.environ["ZEROVM_HEADLESS"] = "1"
    code = 0
    try:
        migrate_old_layout()
        if args.check_links:
            broken = check_links()
            for name, url, error in broken:
                newer = newer_iso_url(url)
                print(f"[!] {name}: {error}\n    {url}" + (f"\n    -> {newer}" if newer else ""))
            print(f"{len(broken)} broken link(s)." if get_lang() == "en" else f"{len(broken)} bozuk bağlantı.")
            code = 1 if broken else 0
            return
        print("==================================================")
        print(tr('      ZeroVM - Evrensel Sanal Sistem Yöneticisi   '))
        print("==================================================\n")
        user = core.CURRENT_USER = cli_login()
        system, distro = get_os_info()
        total_cpu, total_ram = get_host_specs()
        if args.uninstall and user != admin_user():
            print("[!] Only the administrator can uninstall." if get_lang() == "en" else "[!] Yalnızca yönetici kaldırabilir.")
            raise SystemExit(1)
        if args.uninstall:
            if full_uninstall(total_cpu, total_ram, auto_confirm=bool(args.yes), remove_deps=bool(args.remove_deps)):
                pause_and_exit(0, quiet=True)
            return
        if args.auto_backup:
            docker = get_docker_cmd()
            if not core.run_auto_backups(docker, user, core.due_backups(docker, user)):
                raise SystemExit(1)
            return
        if args.web_url:
            show_web_url_cli()
            return
        if args.web:
            web_host = "0.0.0.0" if args.lan else ("127.0.0.1" if args.local else None)
            code = start_web_gui_cli(host=web_host, port=args.port, token=args.token) or 0
            return
        print(tr('[*] Ana Sistem : {} ({}) | Donanım: {} CPU, {} GB RAM').format(system.upper(), distro.capitalize(), total_cpu, total_ram))
        print(tr('[*] Veri Klasörü: {}').format(core.HOME_DIR))

        if args.floppy:
            vm = _require_vm(args.floppy[0], total_cpu, total_ram)
            try:
                change_floppy(vm, args.floppy[1] if len(args.floppy) > 1 else "")
                print("[+] OK")
            except ValueError as e:
                print(f"[!] {e}")
                sys.exit(1)
            return

        if args.fetch_icons or args.delete_icons:
            import zerovm_gui
            (zerovm_gui.fetch_icons if args.fetch_icons else zerovm_gui.delete_icons)()
            return

        pair = args.clone or args.snapshot or args.snapshot_restore or args.snapshot_delete
        target = pair[0] if pair else (args.snapshots or args.backup or args.logs)
        if args.restore:
            name = os.path.basename(args.restore)
            if not os.path.isfile(os.path.join(core.BACKUP_ROOT, name)) or core.owner_of("backup:" + name) != core.CURRENT_USER:
                print("[!] Backup not found or not yours." if get_lang() == "en" else "[!] Yedek bulunamadı veya size ait değil.")
                code = 1
            elif core.restore_vm(os.path.join(core.BACKUP_ROOT, name), core.CURRENT_USER) is False:
                code = 1
            return
        if target:
            docker = get_docker_cmd()
            vm = _require_vm(target, total_cpu, total_ram, exact_only=bool(args.snapshot_delete or args.snapshot_restore))
            ok = True
            if args.clone:
                ok = core.clone_vm(docker, vm, pair[1])
            elif args.snapshot:
                ok = core.take_snapshot(docker, vm, pair[1])
            elif args.snapshot_restore:
                ok = core.restore_snapshot(docker, vm, pair[1])
            elif args.snapshot_delete:
                ok = core.delete_snapshot(vm, pair[1])
            elif args.snapshots:
                print("\n".join(str(s) for s in core.list_snapshots(vm)) or "-")
            elif args.backup:
                os.makedirs(core.BACKUP_ROOT, exist_ok=True)
                dest = core.unique_path(core.BACKUP_ROOT, f"{get_vm_id(vm)}-yedek.tar")
                core.set_owner("backup:" + os.path.basename(dest), core.CURRENT_USER)
                ok = core.backup_vm(docker, vm, dest)
            else:
                core.show_logs(docker, vm)
            if ok is False:
                code = 1
            return

        # Listeleme, bilgi ve kapatma komutları kurulum adımını çalıştırmaz.
        if (args.list or args.downloads or args.stop_all or args.stop or args.pause or args.resume or args.restart or args.delete or args.info) and not (args.setup or args.start):
            docker = get_docker_cmd()
            if args.list:
                list_vms_cli(docker, total_cpu, total_ram)
            elif args.downloads:
                dls = list_downloads(core.CURRENT_USER)
                if not dls:
                    print(tr('[i] Duraklatılmış veya yarım kalmış indirme yok.') if get_lang() != 'en' else '[i] No paused or interrupted downloads.')
                for dl in dls:
                    prog = f"{dl['pct']}% ({dl['done_mb']}/{dl['total_mb']} MB)" if dl["total_mb"] > 0 else f"{dl['done_mb']} MB"
                    print(f"- {dl['vm_name']} ({dl['file']}): {prog} [{dl['status']}]")
            elif args.stop_all:
                if not stop_containers_menu(total_cpu, total_ram):
                    code = 1
            else:
                vm = _require_vm(args.stop or args.pause or args.resume or args.restart or args.delete or args.info, total_cpu, total_ram,
                                 exact_only=bool(args.delete) and not (args.stop or args.pause or args.resume or args.restart))
                if args.info:
                    print("\n" + vm_info(docker, vm))
                elif args.pause:
                    if not power_action(docker, vm, "pause"):
                        code = 1
                elif args.resume:
                    if not power_action(docker, vm, "unpause"):
                        code = 1
                elif args.restart:
                    kvm_now = (check_windows_kvm() or check_windows_whpx()) if system == "windows" else (check_macos_hvf() if system == "darwin" else (check_android_kvm() if is_android_host() else os.path.exists("/dev/kvm")))
                    if restart_vm(docker, kvm_now, vm) is False:
                        code = 1
                elif args.delete:
                    if not remove_vm(docker, vm):
                        code = 1
                elif not power_action(docker, vm, "stop"):
                    code = 1
            return

        first_run_welcome_cli(non_interactive=bool(args.setup and args.yes))
        if args.engine:
            set_engine(args.engine)  # ilk kurulumdaki sorudan önceliklidir
        if system == "windows":
            kvm = setup_windows_environment(max(4, total_ram // 2), max(2, total_cpu // 2))
        elif system == "linux":
            kvm = setup_linux_environment(distro)
        elif system == "darwin":
            kvm = setup_macos_environment()
        else:
            print(tr('[!] Desteklenmeyen işletim sistemi.'))
            pause_and_exit(1)
        docker = get_docker_cmd()

        if args.setup:
            print(tr('[+] Ortam hazır.'))
            return
        if args.start:
            vm = _require_vm(args.start, total_cpu, total_ram)
            if args.lan or args.local:
                vm["config"]["lan_access"] = bool(args.lan)
                save_vm_config(vm, vm["config"])
            if launch_container(kvm, vm, vm["config"], "1") is False:
                code = 1
            return

        def on_vm(func):
            def run():
                vm = pick_vm(total_cpu, total_ram)
                if vm:
                    func(vm)
            return run

        def start(vm):
            ask_network_mode(vm, vm["config"])
            launch_container(kvm, vm, vm["config"], ask_connection(vm, vm["config"]))

        def info(vm):
            print("\n" + vm_info(docker, vm))

        def system_menu():
            submenu(tr('Sistem'), [
                (tr('Yeni Kur'), lambda: install_new_menu(kvm, total_cpu, total_ram)),
                ('Downloads' if get_lang() == 'en' else 'İndirme Paneli', lambda: downloads_menu_cli(kvm, total_cpu, total_ram)),
                (tr('Ayarlar'), on_vm(settings_cli)),
                (tr('Klonla'), on_vm(clone_cli)),
                (tr('Bilgi'), on_vm(info)),
                (tr('Sil'), lambda: delete_single_vm(total_cpu, total_ram))]
                + ([(tr('Sanallaştırma Motoru'), change_engine_menu)] if user == admin_user() and not is_android_host() else []))

        def power_menu():
            submenu(tr('Güç'), [
                (tr('Başlat'), on_vm(start)),
                (tr('Kapat'), on_vm(lambda vm: power_action(docker, vm, "stop"))),
                (tr('Yeniden Başlat'), on_vm(lambda vm: restart_vm(docker, kvm, vm))),
                (tr('Duraklat'), on_vm(lambda vm: power_action(docker, vm, "pause"))),
                (tr('Devam Ettir'), on_vm(lambda vm: power_action(docker, vm, "unpause"))),
                (tr('Zorla Kapat (veri kaybı olabilir)'), on_vm(lambda vm: power_action(docker, vm, "kill"))),
                (tr('Tümünü Kapat'), lambda: stop_containers_menu(total_cpu, total_ram))])

        def file_menu():
            submenu(tr('Dosya'), [
                (tr('Sisteme Dosya/Klasör Gönder'), on_vm(send_to_vm)),
                (tr('Sistemden Dosya/Klasör Al'), on_vm(receive_from_vm)),
                (tr('Paylaşım Klasörünü Aç'), on_vm(lambda vm: open_folder(get_shared_dir(vm)))),
                (tr('Sistem İçinden Nasıl Erişilir?'), on_vm(lambda vm: print(shared_help(vm))))])

        def backup_menu():
            submenu(tr('Yedek'), [(tr('Yedek Al'), on_vm(backup_cli)), (tr('Yedekten Yükle'), restore_cli),
                                  ('Auto backup' if get_lang() == 'en' else 'Otomatik Yedek', auto_backup_menu)])

        def snapshot_menu():
            submenu(tr('Anlık Görüntü'), [
                (tr('Al'), on_vm(lambda vm: snapshot_cli(vm, "take"))),
                (tr('Geri Dön'), on_vm(lambda vm: snapshot_cli(vm, "restore"))),
                (tr('Sil'), on_vm(lambda vm: snapshot_cli(vm, "delete")))])

        def tools_menu():
            submenu(tr('Araçlar'), [
                (tr('Tarayıcıda Aç'), on_vm(lambda vm: open_web(docker, vm))),
                (tr('Web Arayüzünü Başlat (GUI)'), start_web_gui_cli),
                (tr('Web Arayüzü Adresi (URL)'), show_web_url_cli),
                (tr('Günlükler'), on_vm(lambda vm: show_logs(docker, vm))),
                ('Change floppy' if get_lang() == 'en' else 'Disket Değiştir', on_vm(floppy_cli)),
                (tr('Kaynak Kullanımı'), lambda: show_stats(docker)),
                (tr('Depolama Klasörünü Aç'), on_vm(lambda vm: open_folder(vm["path"]))),
                (tr('İmajı Güncelle'), on_vm(lambda vm: update_image(docker, vm["image"]))),
                ('Downloads' if get_lang() == 'en' else 'İndirme Paneli', lambda: downloads_menu_cli(kvm, total_cpu, total_ram)),
                (tr('Kurulum Dosyalarını Temizle'), lambda: cleanup_media_menu(total_cpu, total_ram)),
                (tr('Arayüz Logolarını Sil'), delete_icons_cli),
                ('General Settings' if get_lang() == 'en' else 'Genel Ayarlar', lambda: app_settings_cli(total_cpu, total_ram)),
                ('Check / Install Dependencies' if get_lang() == 'en' else 'Bağımlılıkları Kontrol Et / Kur', lambda: check_deps_cli(total_cpu, total_ram)),
                ('Activity log' if get_lang() == 'en' else 'İşlem Kaydı', show_activity_cli)])

        menus = {"1": system_menu, "2": power_menu, "3": file_menu, "4": backup_menu, "5": tools_menu, "6": snapshot_menu, "7": language_menu}
        pending_dls = list_downloads(user)
        if pending_dls:
            en = get_lang() == "en"
            print(f"\n[i] {'Interrupted/paused downloads found' if en else 'Yarım kalmış/duraklatılmış indirmeler bulundu'} ({len(pending_dls)}) — {'System -> Downloads' if en else 'Sistem -> İndirme Paneli'}")
        while True:
            en = get_lang() == "en"
            print(tr('\n================ ZEROVM ANA MENÜ ================'))
            print(tr('  [1] Sistem\n  [2] Güç\n  [3] Dosya\n  [4] Yedek\n  [5] Araçlar\n  [6] Anlık Görüntü\n  [7] Dil / Language'))
            print(f"  [8] {'Account' if en else 'Hesap'} ({user})")
            if user == admin_user():
                print(tr("  [9] ZeroVM'i Tamamen Kaldır"))
            print(tr('  [0] Çıkış'))
            action = input(tr('\nSeçiminiz: ')).strip()
            if action == "8":
                run_action(lambda: account_menu(user))
                user = core.CURRENT_USER
            elif action in menus:
                run_action(menus[action])
            elif action == "9" and user == admin_user():
                if full_uninstall(total_cpu, total_ram):
                    pause_and_exit(0, quiet=True)
            elif action == "0":
                break
            else:
                print(tr('Geçersiz seçim.'))
    except SystemExit as e:
        code = e.code
    except (KeyboardInterrupt, EOFError):
        code = 130
        print(tr('\n[!] İşlem kullanıcı tarafından iptal edildi.'))
    except Exception as e:
        code = 1
        print(tr('\n[!] Beklenmeyen hata: {}').format(e))
    finally:
        pause_and_exit(code)


def ask_connection(item, cfg):
    if is_headless():
        return "1"
    if is_ios_vm(item):
        print(tr('\n--- Bağlantı Yöntemi Seçin ---'))
        print("  [1] Normal (Vulkan / OpenGL)")
        print("  [2] Safe Mode (vphone -Safe)")
        return input(tr('Seçiminiz [Varsayılan: 1]: ')).strip() or "1"
    print(tr('\n--- Bağlantı Yöntemi Seçin ---'))
    if item["family"] == "windows" and not uses_host_qemu(item, cfg.get("storage_dir", ""), cfg.get("vm_engine", "")):
        print(tr('  [1] Web Tarayıcısı (noVNC - Tüm Windows Sürümleri)'))
        print(tr('  [2] Uzak Masaüstü (RDP - Windows 10/11 Tam Ekran & Sesli)'))
    else:
        print(tr('  [1] Web Tarayıcısı (noVNC - Tarayıcıda {})').format(item['name']))
        print(tr('  [2] Yerel VNC İstemcisi (Port {} - Tam Ekran)').format(cfg.get('vnc_port', DEFAULT_VNC_PORT)))
    return input(tr('Seçiminiz [Varsayılan: 1]: ')).strip() or "1"


if __name__ == "__main__":
    main()
