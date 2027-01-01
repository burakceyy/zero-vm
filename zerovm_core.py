"""ZeroVM çekirdek modülü: ortak sabitler, katalog ve sanal makine yönetimi."""
import base64
import bz2
import concurrent.futures
import ctypes
import getpass
import glob
import gzip
import html
import http.client
import http.server
import hashlib
import json
import lzma
import os
import struct
import random
import platform
import re
import select
import shlex
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tarfile
import tempfile
import zipfile
import threading
import time
import urllib.error
import contextlib
import urllib.parse
import urllib.request
import webbrowser

OS_CATALOG = {
    # macOS Sürümleri
    "m1": {"family": "macos", "name": "macOS Sequoia (15)", "version": "15", "image": "dockurr/macos:latest", "default_disk": 64, "machine_type": "q35", "net_type": "vmxnet3", "vga": "std"},
    "m2": {"family": "macos", "name": "macOS Sonoma (14)", "version": "14", "image": "dockurr/macos:latest", "default_disk": 64, "machine_type": "q35", "net_type": "vmxnet3", "vga": "std"},
    "m3": {"family": "macos", "name": "macOS Ventura (13)", "version": "13", "image": "dockurr/macos:latest", "default_disk": 64, "machine_type": "q35", "net_type": "vmxnet3", "vga": "std"},
    "m4": {"family": "macos", "name": "macOS Monterey (12)", "version": "12", "image": "dockurr/macos:latest", "default_disk": 64, "machine_type": "q35", "net_type": "vmxnet3", "vga": "std"},
    "m5": {"family": "macos", "name": "macOS Big Sur (11)", "version": "11", "image": "dockurr/macos:latest", "default_disk": 64, "machine_type": "q35", "net_type": "vmxnet3", "vga": "std"},
    "m6": {"family": "macos", "name": "macOS Tahoe (26)", "version": "26", "image": "dockurr/macos:latest", "default_disk": 64, "machine_type": "q35", "net_type": "vmxnet3", "vga": "std", "hint": "Deneysel: sanal makinede çok yavaş çalışabilir"},
    "m7": {"family": "macos", "name": "macOS Catalina (10.15)", "version": "catalina", "image": "sickcodes/docker-osx:latest", "default_disk": 64,
           "engine": "docker-osx", "hint": "Deneysel: parolasız, yalnızca localhost"},
    "m8": {"family": "macos", "name": "macOS Mojave (10.14)", "version": "mojave", "image": "sickcodes/docker-osx:latest", "default_disk": 64,
           "engine": "docker-osx", "hint": "Deneysel: parolasız, yalnızca localhost"},
    "m9": {"family": "macos", "name": "macOS High Sierra (10.13)", "version": "high-sierra", "image": "sickcodes/docker-osx:latest", "default_disk": 64,
           "engine": "docker-osx", "hint": "Deneysel: parolasız, yalnızca localhost"},
    # Windows Sürümleri
    "w1": {"family": "windows", "name": "Windows 11 Pro", "version": "11",
           "iso_url": "https://archive.org/download/en-us_windows_11_business_editions_version_22h2_updated_jan_2023_x64_dvd_1e679bd9_Softgozar.com/en-us_windows_11_business_editions_version_22h2_updated_jan_2023_x64_dvd_1e679bd9_Softgozar.com.iso",
           "image": "dockurr/windows:latest", "default_disk": 64},
    "w2": {"family": "windows", "name": "Windows 10 Pro", "version": "10",
           "iso_url": "https://archive.org/download/en-us_windows_10_consumer_editions_version_22h2_updated_feb_2023_x64_dvd_c29e4bb3/en-us_windows_10_consumer_editions_version_22h2_updated_feb_2023_x64_dvd_c29e4bb3.iso",
           "image": "dockurr/windows:latest", "default_disk": 64},
    "w3": {"family": "windows", "name": "Windows 10 LTSC", "version": "10l",
           "iso_url": "https://archive.org/download/en-us_windows_10_consumer_editions_version_22h2_updated_feb_2023_x64_dvd_c29e4bb3/en-us_windows_10_consumer_editions_version_22h2_updated_feb_2023_x64_dvd_c29e4bb3.iso",
           "image": "dockurr/windows:latest", "default_disk": 40},
    "w4": {"family": "windows", "name": "Windows 8.1 Pro", "version": "8",
           "iso_url": "https://archive.org/download/en_windows_8.1_enterprise_x64_dvd_2971902/en_windows_8.1_enterprise_x64_dvd_2971902.iso",
           "image": "dockurr/windows:latest", "default_disk": 40},
    "w5": {"family": "windows", "name": "Windows 7 Ultimate", "version": "7u",
           "iso_url": "https://archive.org/download/en_windows_7_ultimate_x64_dvd_x15-65922_202405/en_windows_7_ultimate_x64_dvd_x15-65922.iso",
           "image": "dockurr/windows:latest", "default_disk": 32, "disk_type": "ide", "boot_mode": "windows_legacy"},
    "w8": {"family": "windows", "id_slug": "windowsvista_x64", "name": "Windows Vista Ultimate", "version": "vu", "image": "dockurr/windows:latest", "default_disk": 32, "disk_type": "ide", "boot_mode": "windows_legacy"},
    "w9": {"family": "windows", "id_slug": "windowsxp_x64", "name": "Windows XP Professional x64 Edition",
           "version": "https://archive.org/download/en_windows_xp_pro_x64_sp2/en_win_xp_pro_x64_with_sp2_vl_X13-41611.iso",
           "image": "dockurr/windows:latest", "default_disk": 32},
    "w10": {"family": "windows", "id_slug": "windows2008r2_x64", "name": "Windows Server 2008 R2", "version": "2008", "image": "dockurr/windows:latest", "default_disk": 32},
    "w11": {"family": "windows", "id_slug": "windows2003_x64", "name": "Windows Server 2003 R2 (64-bit)",
            "version": "https://archive.org/download/en_win_srv_2003_r2_standard_x64_with_sp2_cd1_x13-05757/en_win_srv_2003_r2_standard_x64_with_sp2_cd1_x13-05757.iso",
            "image": "dockurr/windows:latest", "default_disk": 32},
    "w6": {"family": "windows", "arch": "arm64", "id_slug": "windows11_arm64", "name": "Windows 11 Pro (ARM64)", "version": "11", "image": "dockurr/windows-arm:latest", "default_disk": 64},
    "w7": {"family": "windows", "arch": "arm64", "id_slug": "windows10_arm64", "name": "Windows 10 Pro (ARM64)", "version": "10", "image": "dockurr/windows-arm:latest", "default_disk": 64},
    # Linux Dağıtımları (qemux/qemu + yerel QEMU ISO desteği)
    "l1": {"family": "linux", "name": "Ubuntu Desktop", "version": "ubuntu", "iso_url": "https://releases.ubuntu.com/24.04/ubuntu-24.04.5.1-desktop-amd64.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l2": {"family": "linux", "name": "Ubuntu Server", "version": "ubuntus", "iso_url": "https://releases.ubuntu.com/24.04/ubuntu-24.04.5-live-server-amd64.iso", "image": "qemux/qemu:latest", "default_disk": 24},
    "l3": {"family": "linux", "name": "Kubuntu", "version": "kubuntu", "iso_url": "https://cdimage.ubuntu.com/kubuntu/releases/26.04/release/kubuntu-26.04.1-desktop-amd64.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l4": {"family": "linux", "name": "Xubuntu", "version": "xubuntu", "iso_url": "https://cdimage.ubuntu.com/xubuntu/releases/26.04/release/xubuntu-26.04.1-desktop-amd64.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l5": {"family": "linux", "name": "Linux Mint", "version": "mint", "iso_url": "https://mirrors.kernel.org/linuxmint/stable/22.1/linuxmint-22.1-cinnamon-64bit.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l6": {"family": "linux", "name": "Zorin OS", "version": "zorin", "iso_url": "https://mirrors.edge.kernel.org/zorinos-isos/18/Zorin-OS-18.2-Core-64-bit.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l7": {"family": "linux", "name": "Debian", "version": "debian", "iso_url": "https://cdimage.debian.org/debian-cd/current/amd64/iso-cd/debian-13.8.0-amd64-netinst.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l8": {"family": "linux", "name": "Fedora", "version": "fedora", "iso_url": "https://download.fedoraproject.org/pub/fedora/linux/releases/45/Workstation/x86_64/iso/Fedora-Workstation-Live-45-1.4.x86_64.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l9": {"family": "linux", "name": "Arch Linux", "version": "arch", "iso_url": "https://geo.mirror.pkgbuild.com/iso/latest/archlinux-x86_64.iso", "image": "qemux/qemu:latest", "default_disk": 32, "hint": "Kullanıcı: arch | Şifre: arch"},
    "l10": {"family": "linux", "name": "CachyOS", "version": "cachy", "iso_url": "https://mirror.cachyos.org/ISO/desktop/261123/cachyos-desktop-linux-261123.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l11": {"family": "linux", "name": "Manjaro", "version": "manjaro", "iso_url": "https://download.manjaro.org/kde/24.2.1/manjaro-kde-24.2.1-241216-linux612.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l12": {"family": "linux", "name": "Gentoo", "version": "gentoo", "iso_url": "https://distfiles.gentoo.org/releases/amd64/autobuilds/current-install-amd64-minimal/install-amd64-minimal-20261227T170109Z.iso", "image": "qemux/qemu:latest", "default_disk": 40},
    "l13": {"family": "linux", "name": "NixOS", "version": "nixos", "iso_url": "https://channels.nixos.org/nixos-26.11/latest-nixos-minimal-x86_64-linux.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l14": {"family": "linux", "name": "Kali Linux", "version": "kali", "iso_url": "https://cdimage.kali.org/current/kali-linux-2026.4-installer-netinst-amd64.iso", "image": "qemux/qemu:latest", "default_disk": 40},
    "l15": {"family": "linux", "name": "Tails", "version": "tails", "iso_url": "https://download.tails.net/tails/stable/tails-amd64-7.19.1/tails-amd64-7.19.1.iso", "image": "qemux/qemu:latest", "default_disk": 16},
    "l16": {"family": "linux", "name": "OpenSUSE", "version": "suse", "iso_url": "https://download.opensuse.org/tumbleweed/iso/openSUSE-Tumbleweed-NET-x86_64-Current.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l17": {"family": "linux", "name": "MX Linux", "version": "mx", "iso_url": "https://downloads.sourceforge.net/project/mx-linux/Final/Xfce/MX-25.4_Xfce_x64.iso", "image": "qemux/qemu:latest", "default_disk": 24},
    "l18": {"family": "linux", "name": "AlmaLinux", "version": "alma", "iso_url": "https://repo.almalinux.org/almalinux/10/isos/x86_64/AlmaLinux-10-latest-x86_64-boot.iso", "image": "qemux/qemu:latest", "default_disk": 24},
    "l19": {"family": "linux", "name": "Rocky Linux", "version": "rocky", "iso_url": "https://download.rockylinux.org/pub/rocky/10/isos/x86_64/Rocky-10-latest-x86_64-boot.iso", "image": "qemux/qemu:latest", "default_disk": 24},
    "l20": {"family": "linux", "name": "CentOS", "version": "centos", "iso_url": "https://mirror.stream.centos.org/10-stream/BaseOS/x86_64/iso/CentOS-Stream-10-latest-x86_64-boot.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l21": {"family": "linux", "name": "Slackware", "version": "slack", "iso_url": "https://mirrors.slackware.com/slackware/slackware-iso/slackware64-15.0-iso/slackware64-15.0-install-dvd.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l22": {"family": "linux", "name": "Alpine Linux", "version": "alpine", "iso_url": "https://dl-cdn.alpinelinux.org/alpine/v3.24/releases/x86_64/alpine-virt-3.24.2-x86_64.iso", "image": "qemux/qemu:latest", "default_disk": 12, "hint": "Kullanıcı: root (Şifre yok)"},
    "l23": {"family": "linux", "name": "ZimaOS", "version": "zima", "image": "qemux/qemu:latest", "default_disk": 20},
    # Ek Linux x86_64 Sistemleri (QEMU + Docker)
    "l24": {"family": "linux", "id_slug": "endeavouros", "name": "EndeavourOS", "version": "https://mirror.alpix.eu/endeavouros/iso/EndeavourOS_Titan-Nova-2026.08.15.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l25": {"family": "linux", "id_slug": "popos", "name": "Pop!_OS 22.04 LTS", "version": "https://iso.pop-os.org/22.04/amd64/intel/48/pop-os_22.04_amd64_intel_48.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l26": {"family": "linux", "id_slug": "void", "name": "Void Linux (x86_64)", "version": "https://repo-default.voidlinux.org/live/current/void-live-x86_64-20250202-base.iso", "image": "qemux/qemu:latest", "default_disk": 20, "hint": "Kullanıcı: root / anon | Şifre: voidlinux"},
    "l27": {"family": "linux", "id_slug": "devuan", "name": "Devuan 6 Excalibur", "version": "https://files.devuan.org/devuan_excalibur/installer-iso/devuan_excalibur_6.1.0_amd64_netinstall.iso", "image": "qemux/qemu:latest", "default_disk": 24},
    "l28": {"family": "linux", "id_slug": "tinycore", "name": "Tiny Core Linux (CorePlus)", "version": "http://tinycorelinux.net/15.x/x86/release/CorePlus-current.iso", "image": "qemux/qemu:latest", "default_disk": 8},
    "l29": {"family": "linux", "id_slug": "puppy", "name": "Puppy Linux (BookwormPup64)", "version": "https://downloads.sourceforge.net/project/pb-gh-releases/BookwormPup64-ghtest_release/BookwormPup64-ghtest-10.0.12-261101.iso", "image": "qemux/qemu:latest", "default_disk": 8},
    "l30": {"family": "linux", "id_slug": "bodhi", "name": "Bodhi Linux 7.0", "version": "https://downloads.sourceforge.net/project/bodhilinux/7.0.0/bodhi-7.0.0-64.iso", "image": "qemux/qemu:latest", "default_disk": 20},
    "l31": {"family": "linux", "id_slug": "q4os", "name": "Q4OS 6 Aquarius", "version": "https://downloads.sourceforge.net/project/q4os/stable/q4os-6.11-x64.r2.iso", "image": "qemux/qemu:latest", "default_disk": 20},
    "l32": {"family": "linux", "id_slug": "mageia", "name": "Mageia 10", "version": "https://mirrors.kernel.org/mageia/iso/10/Mageia-10-Live-Xfce-x86_64/Mageia-10-Live-Xfce-x86_64.iso", "image": "qemux/qemu:latest", "default_disk": 24},
    "l33": {"family": "linux", "id_slug": "solus", "name": "Solus Budgie", "version": "https://downloads.getsol.us/isos/2024-10-14/Solus-Budgie-Release-2024-10-14.iso", "image": "qemux/qemu:latest", "default_disk": 32},
    "l34": {"family": "linux", "id_slug": "parrot", "name": "Parrot OS Security", "version": "https://deb.parrot.sh/parrot/iso/7.5/Parrot-security-7.5_amd64.iso", "image": "qemux/qemu:latest", "default_disk": 40},
    "l35": {"family": "linux", "id_slug": "sysrescue", "name": "SystemRescue (Live)", "version": "https://downloads.sourceforge.net/project/systemrescuecd/sysresccd-x86/13.02/systemrescue-13.02-amd64.iso", "image": "qemux/qemu:latest", "default_disk": 8},
    "l36": {"family": "linux", "id_slug": "gparted", "name": "GParted Live", "version": "https://downloads.sourceforge.net/project/gparted/gparted-live-stable/1.8.1-6/gparted-live-1.8.1-6-amd64.iso", "image": "qemux/qemu:latest", "default_disk": 8},
    "l37": {"family": "linux", "id_slug": "clonezilla", "name": "Clonezilla Live", "version": "https://downloads.sourceforge.net/project/clonezilla/clonezilla_live_stable/3.3.5-12/clonezilla-live-3.3.5-12-amd64.iso", "image": "qemux/qemu:latest", "default_disk": 8},
    # Linux ARM64 Dağıtımları (qemux/qemu-arm + yerel QEMU ISO desteği)
    "la1": {"family": "linux", "arch": "arm64", "id_slug": "ubuntu_arm64", "name": "Ubuntu Desktop (ARM64)", "version": "ubuntu", "iso_url": "https://cdimage.ubuntu.com/releases/26.04/release/ubuntu-26.04.1-live-server-arm64.iso", "image": "qemux/qemu-arm:latest", "default_disk": 32},
    "la2": {"family": "linux", "arch": "arm64", "id_slug": "ubuntus_arm64", "name": "Ubuntu Server (ARM64)", "version": "ubuntus", "iso_url": "https://cdimage.ubuntu.com/releases/26.04/release/ubuntu-26.04.1-live-server-arm64.iso", "image": "qemux/qemu-arm:latest", "default_disk": 24},
    "la3": {"family": "linux", "arch": "arm64", "id_slug": "debian_arm64", "name": "Debian (ARM64)", "version": "debian", "iso_url": "https://cdimage.debian.org/debian-cd/current/arm64/iso-cd/debian-13.8.0-arm64-netinst.iso", "image": "qemux/qemu-arm:latest", "default_disk": 32},
    "la4": {"family": "linux", "arch": "arm64", "id_slug": "fedora_arm64", "name": "Fedora (ARM64)", "version": "fedora", "iso_url": "https://download.fedoraproject.org/pub/fedora/linux/releases/45/Workstation/aarch64/iso/Fedora-Workstation-Live-45-1.4.aarch64.iso", "image": "qemux/qemu-arm:latest", "default_disk": 32},
    "la5": {"family": "linux", "arch": "arm64", "id_slug": "arch_arm64", "name": "Arch Linux (ARM64)", "version": "arch", "image": "qemux/qemu-arm:latest", "default_disk": 32, "hint": "Kullanıcı: arch | Şifre: arch"},
    "la6": {"family": "linux", "arch": "arm64", "id_slug": "kali_arm64", "name": "Kali Linux (ARM64)", "version": "kali", "iso_url": "https://cdimage.kali.org/current/kali-linux-2026.4-installer-netinst-arm64.iso", "image": "qemux/qemu-arm:latest", "default_disk": 40},
    "la7": {"family": "linux", "arch": "arm64", "id_slug": "suse_arm64", "name": "OpenSUSE (ARM64)", "version": "suse", "iso_url": "https://download.opensuse.org/ports/aarch64/tumbleweed/iso/openSUSE-Tumbleweed-NET-aarch64-Current.iso", "image": "qemux/qemu-arm:latest", "default_disk": 32},
    "la8": {"family": "linux", "arch": "arm64", "id_slug": "alma_arm64", "name": "AlmaLinux (ARM64)", "version": "alma", "iso_url": "https://repo.almalinux.org/almalinux/10/isos/aarch64/AlmaLinux-10-latest-aarch64-boot.iso", "image": "qemux/qemu-arm:latest", "default_disk": 24},
    "la9": {"family": "linux", "arch": "arm64", "id_slug": "rocky_arm64", "name": "Rocky Linux (ARM64)", "version": "rocky", "iso_url": "https://download.rockylinux.org/pub/rocky/10/isos/aarch64/Rocky-10-latest-aarch64-boot.iso", "image": "qemux/qemu-arm:latest", "default_disk": 24},
    "la10": {"family": "linux", "arch": "arm64", "id_slug": "alpine_arm64", "name": "Alpine Linux (ARM64)", "version": "alpine", "iso_url": "https://dl-cdn.alpinelinux.org/alpine/v3.24/releases/aarch64/alpine-virt-3.24.2-aarch64.iso", "image": "qemux/qemu-arm:latest", "default_disk": 12, "hint": "Kullanıcı: root (Şifre yok)"},
    # BSD Sürümleri (Resmi ISO Bağlantıları)
    "b1": {
        "family": "bsd",
        "id_slug": "freebsd",
        "name": "FreeBSD 15.1 (x86_64)",
        "version": "https://download.freebsd.org/releases/amd64/amd64/ISO-IMAGES/15.1/FreeBSD-15.1-RELEASE-amd64-disc1.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 32,
        "hint": "Kullanıcı: root (Şifre yok)"
    },
    "b2": {
        "family": "bsd",
        "id_slug": "openbsd",
        "name": "OpenBSD 8.0 (x86_64)",
        "version": "https://cdn.openbsd.org/pub/OpenBSD/8.0/amd64/install80.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "hint": "Kurulum için (I)nstall veya kabuk için (S)hell seçin"
    },
    "b3": {
        "family": "bsd",
        "id_slug": "netbsd",
        "name": "NetBSD 11.1 (x86_64)",
        "version": "https://cdn.netbsd.org/pub/NetBSD/images/11.1/NetBSD-11.1-amd64.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "hint": "Kullanıcı: root (Şifre yok)"
    },
    # 32-bit x86 (i386), qemux/qemu içinde çalışır
    "x32_alpine": {
        "family": "linux",
        "arch": "i386",
        "id_slug": "alpine_i386",
        "name": "Alpine Linux 3.24 (x86 32-bit)",
        "version": "https://dl-cdn.alpinelinux.org/alpine/v3.24/releases/x86/alpine-virt-3.24.2-x86.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 12,
        "hint": "Kullanıcı: root (Şifre yok)"
    },
    # Ek 32-bit x86 sistemleri
    "x32_debian": {"family": "linux", "arch": "i386", "id_slug": "debian_i386", "name": "Debian 12 (x86 32-bit)",
             "version": "https://cdimage.debian.org/cdimage/archive/12.15.0/i386/iso-cd/debian-12.15.0-i386-netinst.iso",
             "image": "qemux/qemu:latest", "default_disk": 24},
    "x32_freebsd": {"family": "bsd", "arch": "i386", "id_slug": "freebsd_i386", "name": "FreeBSD 14.4 (x86 32-bit)",
             "version": "https://download.freebsd.org/releases/i386/i386/ISO-IMAGES/14.4/FreeBSD-14.4-RELEASE-i386-disc1.iso",
             "image": "qemux/qemu:latest", "default_disk": 24},
    "x32_openbsd": {"family": "bsd", "arch": "i386", "id_slug": "openbsd_i386", "name": "OpenBSD 8.0 (x86 32-bit)",
             "version": "https://cdn.openbsd.org/pub/OpenBSD/8.0/i386/install80.iso",
             "image": "qemux/qemu:latest", "default_disk": 16},
    "x32_netbsd": {"family": "bsd", "arch": "i386", "id_slug": "netbsd_i386", "name": "NetBSD 11.1 (x86 32-bit)",
             "version": "https://cdn.netbsd.org/pub/NetBSD/images/11.1/NetBSD-11.1-i386.iso",
             "image": "qemux/qemu:latest", "default_disk": 16},
    "x32_android": {"family": "android", "arch": "i386", "id_slug": "androidx86_9_32", "name": "Android-x86 9.0 (x86 32-bit)",
             "version": "https://downloads.sourceforge.net/project/android-x86/Release%209.0/android-x86-9.0-r2.iso",
             "image": "qemux/qemu:latest", "default_disk": 16,
             "vga": "vmware", "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration / VESA' seçin (veya 'e' ile linux satırına 'nomodeset' ekleyin)"},
    # 32-bit Windows (yeniden eskiye; 8 / 8.1 / 10 elle, diğerleri otomatik kurulum)
    "x32_win10": {"family": "windows", "arch": "i386", "id_slug": "windows10_i386", "name": "Windows 10 22H2 (32-bit)",
             "version": "https://archive.org/download/en-us_windows_10_consumer_editions_version_22h2_x86_dvd_90883feb/en-us_windows_10_consumer_editions_version_22h2_x86_dvd_90883feb.iso",
             "image": "dockurr/windows:latest", "default_disk": 32, "disk_type": "ide", "boot_mode": "windows_legacy",
             "hint": "Kurulum elle yapılır; ekrandaki adımları izleyin"},
    "x32_win81": {"family": "windows", "arch": "i386", "id_slug": "windows81_i386", "name": "Windows 8.1 (32-bit)",
             "version": "https://archive.org/download/en_windows_8.1_with_update_x86_dvd_6051550_202305/en_windows_8.1_with_update_x86_dvd_6051550.iso",
             "image": "dockurr/windows:latest", "default_disk": 32, "disk_type": "ide", "boot_mode": "windows_legacy",
             "hint": "Kurulum elle yapılır; ekrandaki adımları izleyin"},
    "x32_win8": {"family": "windows", "arch": "i386", "id_slug": "windows8_i386", "name": "Windows 8 (32-bit)",
             "version": "https://archive.org/download/en_windows_8_x86_dvd_915417/en_windows_8_x86_dvd_915417.iso",
             "image": "dockurr/windows:latest", "default_disk": 32, "disk_type": "ide", "boot_mode": "windows_legacy",
             "hint": "Kurulum elle yapılır; ekrandaki adımları izleyin"},
    "x32_win7": {"family": "windows", "arch": "i386", "id_slug": "windows7_i386", "name": "Windows 7 Ultimate (32-bit)", "version": "7u32",
             "iso_url": "https://archive.org/download/en_windows_7_ultimate_with_sp1_x86_dvd_u_677460_202302/en_windows_7_ultimate_with_sp1_x86_dvd_u_677460.iso",
             "image": "dockurr/windows:latest", "default_disk": 32, "disk_type": "ide", "boot_mode": "windows_legacy"},
    "x32_win2003": {"family": "windows", "arch": "i386", "id_slug": "windows2003_i386", "name": "Windows Server 2003 R2 (32-bit)",
             "version": "https://archive.org/download/en_win_srv_2003_r2_standard_with_sp2_cd1_X13-04790/en_win_srv_2003_r2_standard_with_sp2_cd1_X13-04790.iso",
             "image": "dockurr/windows:latest", "default_disk": 32, "max_ram": 2, "max_cpu": 2},
    "x32_winxp": {"family": "windows", "arch": "i386", "id_slug": "windowsxp_i386", "name": "Windows XP Professional (32-bit)", "version": "xp",
             "iso_url": "https://archive.org/download/en_windows_xp_professional_with_service_pack_3_x86_cd_x14-80428/en_windows_xp_professional_with_service_pack_3_x86_cd_x14-80428.iso",
             "image": "dockurr/windows:latest", "default_disk": 32, "max_ram": 2, "max_cpu": 2},
    "x32_win2000": {"family": "windows", "arch": "i386", "id_slug": "windows2000_i386", "name": "Windows 2000 Professional (32-bit)", "version": "2k",
             "iso_url": "https://archive.org/download/windows_2000_sp4_pro_en-de-ru-tr_x86/en_windows_2000_sp4_pro_5.0.2195.6717_MSDN_ZRMPFPP_EN.iso",
             "image": "dockurr/windows:latest", "default_disk": 16, "max_ram": 1, "max_cpu": 2},
    "x32_winme": {"family": "windows", "arch": "i386", "id_slug": "windowsme_i386", "name": "Windows ME (32-bit)", "version": "me",
             "iso_url": "https://archive.org/download/windows-me-iso/Windows%20Me%20%28101%20-%20Retail%20Full%29.iso",
             "image": "dockurr/windows:latest", "default_disk": 16, "max_ram": 1, "max_cpu": 1},
    "x32_win98": {"family": "windows", "arch": "i386", "id_slug": "windows98_i386", "name": "Windows 98 (32-bit)", "version": "98",
             "iso_url": "https://archive.org/download/windows-98-se-isofile/Windows%2098%20Second%20Edition.iso",
             "image": "dockurr/windows:latest", "default_disk": 16, "max_ram": 1, "max_cpu": 1},
    "x32_win95": {"family": "windows", "arch": "i386", "id_slug": "windows95_i386", "name": "Windows 95 (32-bit)", "version": "95",
             "iso_url": "https://archive.org/download/Win95OSR2/Windows%2095.zip",
             "image": "dockurr/windows:latest", "default_disk": 8, "max_ram": 1, "max_cpu": 1},
    # Diğer 32-bit Linux dağıtımları
    "x32_slack": {"family": "linux", "arch": "i386", "id_slug": "slack_i386", "name": "Slackware 15.0 (x86 32-bit)",
             "version": "https://mirrors.slackware.com/slackware/slackware-iso/slackware-15.0-iso/slackware-15.0-install-dvd.iso",
             "image": "qemux/qemu:latest", "default_disk": 32},
    "x32_antix": {"family": "linux", "arch": "i386", "id_slug": "antix_i386", "name": "antiX 23.2 (x86 32-bit)",
             "version": "https://downloads.sourceforge.net/project/antix-linux/Final/antiX-23.2/antiX-23.2_386-full.iso",
             "image": "qemux/qemu:latest", "default_disk": 16},
    "x32_devuan": {"family": "linux", "arch": "i386", "id_slug": "devuan_i386", "name": "Devuan 5.0 Daedalus (x86 32-bit)",
             "version": "https://files.devuan.org/devuan_daedalus/installer-iso/devuan_daedalus_5.0.1_i386_netinstall.iso",
             "image": "qemux/qemu:latest", "default_disk": 20},
    "x32_void": {"family": "linux", "arch": "i386", "id_slug": "void_i686", "name": "Void Linux (x86 32-bit)",
             "version": "https://repo-default.voidlinux.org/live/current/void-live-i686-20250202-base.iso",
             "image": "qemux/qemu:latest", "default_disk": 16, "hint": "Kullanıcı: root / anon | Şifre: voidlinux"},
    "x32_q4os": {"family": "linux", "arch": "i386", "id_slug": "q4os_i386", "name": "Q4OS 5 Trinity (x86 32-bit)",
             "version": "https://downloads.sourceforge.net/project/q4os/stable/q4os-5.10-i386-instcd.r1.iso",
             "image": "qemux/qemu:latest", "default_disk": 16},
    "x32_puppy": {"family": "linux", "arch": "i386", "id_slug": "puppy_i386", "name": "Puppy Linux (BookwormPup32)",
             "version": "https://downloads.sourceforge.net/project/pb-gh-releases/BookwormPup32_release/BookwormPup32-23.12-261203.iso",
             "image": "qemux/qemu:latest", "default_disk": 8},
    "x32_tinycore": {"family": "linux", "arch": "i386", "id_slug": "tinycore_i386", "name": "Tiny Core Linux (x86 32-bit)",
             "version": "http://tinycorelinux.net/15.x/x86/release/TinyCore-current.iso",
             "image": "qemux/qemu:latest", "default_disk": 8},
    "a32_debian": {"family": "linux", "arch": "arm32", "id_slug": "debian_armv7", "name": "Debian 12 (ARM 32-bit, experimental)",
             "version": "https://cdimage.debian.org/cdimage/archive/12.15.0/armhf/iso-cd/debian-12.15.0-armhf-netinst.iso",
             "image": "qemux/qemu-arm:latest", "default_disk": 16},
    # 32-bit ARM (armv7): Docker yerine bilgisayardaki qemu-system-arm ile çalışır
    "a32_alpine": {
        "family": "linux",
        "arch": "arm32",
        "id_slug": "alpine_armv7",
        "name": "Alpine Linux 3.24 (ARM 32-bit, experimental)",
        "version": "https://dl-cdn.alpinelinux.org/alpine/v3.24",
        "image": "qemux/qemu-arm:latest",
        "default_disk": 8,
        "hint": "Kullanıcı: root (Şifre yok)"
    },
    # BSD ARM64 Sürümleri (Resmi AArch64 ISO Bağlantıları, qemux/qemu-arm)
    "ba1": {
        "family": "bsd",
        "arch": "arm64",
        "id_slug": "freebsd_arm64",
        "name": "FreeBSD 15.1 (ARM64)",
        "version": "https://download.freebsd.org/releases/arm64/aarch64/ISO-IMAGES/15.1/FreeBSD-15.1-RELEASE-arm64-aarch64-disc1.iso",
        "image": "qemux/qemu-arm:latest",
        "default_disk": 32,
        "hint": "Kullanıcı: root (Şifre yok)"
    },
    "ba2": {
        "family": "bsd",
        "arch": "arm64",
        "id_slug": "openbsd_arm64",
        "name": "OpenBSD 8.0 (ARM64)",
        "version": "https://cdn.openbsd.org/pub/OpenBSD/8.0/arm64/install80.iso",
        "image": "qemux/qemu-arm:latest",
        "default_disk": 24,
        "hint": "Kurulum için (I)nstall veya kabuk için (S)hell seçin"
    },
    "ba3": {
        "family": "bsd",
        "arch": "arm64",
        "id_slug": "netbsd_arm64",
        "name": "NetBSD 11.1 (ARM64)",
        "version": "https://cdn.netbsd.org/pub/NetBSD/images/11.1/NetBSD-11.1-evbarm-aarch64.iso",
        "image": "qemux/qemu-arm:latest",
        "default_disk": 24,
        "hint": "Kullanıcı: root (Şifre yok)"
    },
    # Ek BSD Sistemleri (x86_64)
    "b4": {
        "family": "bsd",
        "id_slug": "dragonflybsd",
        "name": "DragonFly BSD 6.4 (x86_64)",
        "version": "https://avalon.dragonflybsd.org/iso-images/dfly-x86_64-6.4.2_REL.iso.bz2",
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "hint": "Kullanıcı: root (canlı mod) veya installer"
    },
    "b5": {
        "family": "bsd",
        "id_slug": "ghostbsd",
        "name": "GhostBSD (x86_64)",
        "version": "https://download.ghostbsd.org/releases/amd64/latest/GhostBSD-26.3.R15.1p6.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 32
    },
    "b7": {
        "family": "bsd",
        "id_slug": "opnsense",
        "name": "OPNsense Firewall (x86_64)",
        "version": "https://pkg.opnsense.org/releases/25.1/OPNsense-25.1-dvd-amd64.iso.bz2",
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "hint": "Kullanıcı: installer / root | Şifre: opnsense"
    },
    "b8": {
        "family": "bsd",
        "id_slug": "midnightbsd",
        "name": "MidnightBSD 3.2 (x86_64)",
        "version": "https://www.midnightbsd.org/ftp/MidnightBSD/releases/amd64/ISO-IMAGES/3.2.2/MidnightBSD-3.2.2--amd64-disc1.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 24
    },
    # Android Sürümleri (x86_64 Resmi ISO Bağlantıları)
    "a1": {
        "family": "android",
        "id_slug": "bliss16",
        "name": "Bliss OS 16 (Android 13)",
        "version": "https://downloads.sourceforge.net/project/blissos-x86/Official/BlissOS16/Gapps/Generic/Bliss-v16.9.7-x86_64-OFFICIAL-gapps-20241011.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 32,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration' seçin (veya 'e' ile linux satırına 'nomodeset HWACCEL=0' ekleyin)"
    },
    "a2": {
        "family": "android",
        "id_slug": "bliss15",
        "name": "Bliss OS 15 (Android 12L)",
        "version": "https://downloads.sourceforge.net/project/blissos-x86/Official/BlissOS15/Gapps/Generic/Bliss-v15.9.2-x86_64-OFFICIAL-gapps-20241012.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 32,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration' seçin (veya 'e' ile linux satırına 'nomodeset HWACCEL=0' ekleyin)"
    },
    "a3": {
        "family": "android",
        "id_slug": "bliss14",
        "name": "Bliss OS 14 (Android 11)",
        "version": "https://downloads.sourceforge.net/project/blissos-x86/Official/BlissOS14/OpenGApps/Generic/Bliss-v14.10.3-x86_64-OFFICIAL-opengapps-20241012.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 32,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration' seçin (veya 'e' ile linux satırına 'nomodeset HWACCEL=0' ekleyin)"
    },
    "a4": {
        "family": "android",
        "id_slug": "androidx86_9",
        "name": "Android-x86 9.0 (Pie)",
        "version": "https://downloads.sourceforge.net/project/android-x86/Release%209.0/android-x86_64-9.0-r2.iso",
        "mirrors": ["https://archive.org/download/android-x86_64-9.0-r2/android-x86_64-9.0-r2.iso"],
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration / VESA' seçin (veya 'e' ile linux satırına 'nomodeset' ekleyin)"
    },
    "a5": {
        "family": "android",
        "id_slug": "androidx86_8",
        "name": "Android-x86 8.1 (Oreo)",
        "version": "https://downloads.sourceforge.net/project/android-x86/Release%208.1/android-x86_64-8.1-r6.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 24,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration / VESA' seçin (veya 'e' ile linux satırına 'nomodeset' ekleyin)"
    },
    "a6": {
        "family": "android",
        "id_slug": "androidx86_7",
        "name": "Android-x86 7.1 (Nougat)",
        "version": "https://downloads.sourceforge.net/project/android-x86/Release%207.1/android-x86_64-7.1-r5.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 20,
        "vga": "vmware",
        "hint": "GRUB'da 'Advanced options -> No Hardware Acceleration / VESA' seçin (veya 'e' ile linux satırına 'nomodeset' ekleyin)"
    },
    "x32_android_8": {"family": "android", "arch": "i386", "id_slug": "androidx86_8_32", "name": "Android-x86 8.1 (Oreo, 32-bit)",
                      "version": "https://downloads.sourceforge.net/project/android-x86/Release%208.1/android-x86-8.1-r6.iso",
                      "image": "qemux/qemu:latest", "default_disk": 16, "vga": "vmware"},
    "x32_android_7": {"family": "android", "arch": "i386", "id_slug": "androidx86_7_32", "name": "Android-x86 7.1 (Nougat, 32-bit)",
                      "version": "https://downloads.sourceforge.net/project/android-x86/Release%207.1/android-x86-7.1-r5.iso",
                      "image": "qemux/qemu:latest", "default_disk": 16, "vga": "vmware"},
    "x32_android_6": {"family": "android", "arch": "i386", "id_slug": "androidx86_6_32", "name": "Android-x86 6.0 (Marshmallow, 32-bit)",
                      "version": "https://downloads.sourceforge.net/project/android-x86/Testing/android-x86-6.0_20160129.iso",
                      "image": "qemux/qemu:latest", "default_disk": 16, "vga": "vmware"},
    "x32_android_5": {"family": "android", "arch": "i386", "id_slug": "androidx86_5_32", "name": "Android-x86 5.1 (Lollipop, 32-bit)",
                      "version": "https://downloads.sourceforge.net/project/android-x86/Release%205.1/android-x86-5.1-rc1.iso",
                      "image": "qemux/qemu:latest", "default_disk": 12, "vga": "vmware"},
    "x32_android_44": {"family": "android", "arch": "i386", "id_slug": "androidx86_44_32", "name": "Android-x86 4.4 (KitKat, 32-bit)",
                       "version": "https://downloads.sourceforge.net/project/android-x86/Release%204.4/android-x86-4.4-r5.iso",
                       "image": "qemux/qemu:latest", "default_disk": 8, "vga": "std", "boot_mode": "legacy"},
    "x32_android_40": {"family": "android", "arch": "i386", "id_slug": "androidx86_40_32", "name": "Android-x86 4.0 (ICS, 32-bit)",
                       "version": "https://downloads.sourceforge.net/project/android-x86/Testing/android-x86-4.0-tegav2-20120101.iso",
                       "image": "qemux/qemu:latest", "default_disk": 8, "vga": "std", "boot_mode": "legacy"},
    "x32_android_22": {"family": "android", "arch": "i386", "id_slug": "androidx86_22_32", "name": "Android-x86 2.2 (Froyo, 32-bit)",
                       "version": "https://downloads.sourceforge.net/project/android-x86/Release%202.2/android-x86-2.2-asus_laptop.iso",
                       "image": "qemux/qemu:latest", "default_disk": 4, "vga": "std", "boot_mode": "legacy"},
    "x32_android_16": {"family": "android", "arch": "i386", "id_slug": "androidx86_16_32", "name": "Android-x86 1.6 (Donut, 32-bit)",
                       "version": "https://downloads.sourceforge.net/project/android-x86/Release%201.6/android-x86-1.6.iso",
                       "image": "qemux/qemu:latest", "default_disk": 4, "vga": "std", "boot_mode": "legacy"},
    # iOS Sürümleri (Yerel QEMU VM: vphone-windows / vphone-linux ve qemu-ios)
    "i1": {
        "family": "ios",
        "id_slug": "ios27_iphone16",
        "name": "iOS 27 (iPhone 16 · vphone)",
        "version": "iphone16",
        "image": "vphone",
        "default_disk": 64,
        "hint": "vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone). İlk kurulumda WSL2 ile iOS imajı oluşturulur."
    },
    "i2": {
        "family": "ios",
        "id_slug": "ios27_duo",
        "name": "iOS 27.1 (iPhone Duo · vphone)",
        "version": "duo",
        "image": "vphone",
        "default_disk": 64,
        "hint": "Katlanabilir iPhone Duo sanal cihazı (Ctrl+F ile katla/aç)."
    },
    "i3": {
        "family": "ios",
        "id_slug": "ipados27_mini",
        "name": "iPadOS 27 (iPad mini · vphone)",
        "version": "ipadmini",
        "image": "vphone",
        "default_disk": 64,
        "hint": "vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone) ile iPadOS sanal makinesi."
    },
    "i4": {
        "family": "ios",
        "id_slug": "ios_legacy",
        "name": "iPhone OS / iOS 1–7 (qemu-ios)",
        "version": "legacy",
        "image": "qemu-ios",
        "default_disk": 16,
        "hint": "mada-02/iOS-Emulator (qemu-ios, OpenGL). Klasik iPhone/iPod touch sanal makinesi."
    },
    # Diğer & Retro İşletim Sistemleri (QEMU + Docker)
    "o1": {
        "family": "other",
        "id_slug": "haiku",
        "name": "Haiku R1/beta5 (x86_64)",
        "version": "https://ftp.osuosl.org/pub/haiku/r1beta5/haiku-r1beta5-x86_64-anyboot.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 16,
        "disk_type": "ide",
        "net_type": "e1000",
        "vga": "std",
        "hint": "BeOS tabanlı açık kaynaklı masaüstü işletim sistemi"
    },
    "o2": {
        "family": "other",
        "arch": "i386",
        "id_slug": "haiku_i386",
        "name": "Haiku R1/beta5 (x86 32-bit)",
        "version": "https://ftp.osuosl.org/pub/haiku/r1beta5/haiku-r1beta5-x86_gcc2h-anyboot.iso",
        "image": "qemux/qemu:latest",
        "default_disk": 16,
        "disk_type": "ide",
        "net_type": "e1000",
        "vga": "std",
        "hint": "BeOS uyumlu 32-bit Haiku sürümü"
    },
    "o3": {
        "family": "other",
        "arch": "i386",
        "id_slug": "reactos",
        "name": "ReactOS 0.4.15 (x86 32-bit)",
        "version": "https://downloads.sourceforge.net/project/reactos/ReactOS/0.4.15/ReactOS-0.4.15-release-1-gdbb43bbaeb2-x86-iso.zip",
        "image": "qemux/qemu:latest",
        "default_disk": 16,
        "disk_type": "ide",
        "net_type": "rtl8139",
        "vga": "std",
        "machine_type": "pc",
        "max_ram": 2,
        "max_cpu": 1,
        "hint": "Açık kaynaklı Windows NT uyumlu işletim sistemi"
    },
    "o4": {
        "family": "other",
        "arch": "i386",
        "id_slug": "freedos",
        "name": "FreeDOS 1.4 (x86 32-bit)",
        "version": "https://www.ibiblio.org/pub/micro/pc-stuff/freedos/files/distributions/1.4/FD14-LiveCD.zip",
        "image": "qemux/qemu:latest",
        "default_disk": 8,
        "disk_type": "ide",
        "net_type": "e1000",
        "vga": "std",
        "machine_type": "pc",
        "max_ram": 1,
        "max_cpu": 1,
        "hint": "Klasik MS-DOS uyumlu açık kaynaklı işletim sistemi"
    },
    "o5": {
        "family": "other",
        "arch": "i386",
        "id_slug": "minix3",
        "name": "MINIX 3.3.0 (x86 32-bit)",
        "version": "http://download.minix3.org/iso/minix_R3.3.0-588a35b.iso.bz2",
        "image": "qemux/qemu:latest",
        "default_disk": 12,
        "disk_type": "ide",
        "net_type": "e1000",
        "vga": "std",
        "machine_type": "pc",
        "max_ram": 2,
        "max_cpu": 1,
        "hint": "Kullanıcı: root (şifre yok) | Kurulum için 'setup' yazın"
    },
    "o7": {
        "family": "other",
        "id_slug": "9front",
        "name": "9front (Plan 9, x86_64)",
        "version": "https://9front.org/iso/9front-11952.amd64.iso.gz",
        "image": "qemux/qemu:latest",
        "default_disk": 16,
        "disk_type": "ide",
        "net_type": "e1000",
        "vga": "std",
        "hint": "Bell Labs Plan 9 işletim sisteminin modern çatalı"
    },
    "o8": {
        "family": "other",
        "arch": "i386",
        "id_slug": "9front_i386",
        "name": "9front (Plan 9, x86 32-bit)",
        "version": "https://9front.org/iso/9front-11952.386.iso.gz",
        "image": "qemux/qemu:latest",
        "default_disk": 12,
        "disk_type": "ide",
        "net_type": "e1000",
        "vga": "std",
        "hint": "Bell Labs Plan 9 32-bit sürümü"
    },
    "o9": {
        "family": "other",
        "id_slug": "templeos",
        "name": "TempleOS (x86_64)",
        "version": "https://templeos.org/Downloads/TOS_Distro.ISO",
        "image": "qemux/qemu:latest",
        "default_disk": 8,
        "disk_type": "ide",
        "vga": "std",
        "machine_type": "pc",
        "max_ram": 2,
        "max_cpu": 1,
        "hint": "Klasik 64-bit hobi işletim sistemi (HolyC)"
    },
}
# Windows adresleri dockur/windows (src/define.sh) kaynağındaki güncel listeden alınmıştır.
_MS = "https://software-static.download.prss.microsoft.com/dbazure/"
_MSOLD = "https://software-download.microsoft.com/download/pr/"
_AO = "https://archive.org/download/"
_BP = "https://dl.bobpony.com/windows/"
_UB = "https://releases.ubuntu.com/"
_DEB = "https://cdimage.debian.org/"
_FED = "https://download.fedoraproject.org/pub/fedora/linux/releases/"
_MINT = "https://mirrors.kernel.org/linuxmint/stable/"
_MJ = "https://download.manjaro.org/"
_FBSD = "https://download.freebsd.org/releases/amd64/amd64/ISO-IMAGES/"


def _v(key, label, *urls):
    return {"key": key, "label": label, "url": urls[0], "mirrors": list(urls[1:])}


_W11 = _MS + "888969d5-f34g-4e03-ac9d-1f9786c66749/"
_W11_PRO = [_W11 + "26200.6584.250915-1905.25h2_ge_release_svc_refresh_CLIENT_CONSUMER_x64FRE_en-us.iso",
            _AO + "W11x64_26200.6584/26200.6584.250915-1905.25h2_ge_release_svc_refresh_CLIENT_CONSUMER_x64FRE_en-us.iso",
            _BP + "11/en-us_windows_11_25h2_x64.iso"]
_W10_PRO = [_AO + "windows-10-business-editions-version-22h2-updated-oct-2025-en-us/en-us_windows_10_business_editions_version_22h2_updated_oct_2025_x64_dvd_d2eef4b0.iso",
            _BP + "10/en-us_windows_10_22h2_x64.iso"]
_W10_LTSC = [_AO + "en-us_windows_10_enterprise_ltsc_2021_x64_dvd_d289cf96_202302/en-us_windows_10_enterprise_ltsc_2021_x64_dvd_d289cf96.iso",
             _BP + "10/en-us_windows_10_enterprise_ltsc_2021_x64_dvd_d289cf96.iso"]
_W81_PRO = [_AO + "en_windows_8.1_with_update_x64_dvd_6051480/en_windows_8.1_with_update_x64_dvd_6051480.iso",
            _BP + "8.x/8.1/en_windows_8.1_with_update_x64_dvd_6051480.iso"]
_W7_ULT = [_AO + "win7-ult-sp1-english/Win7_Ult_SP1_English_x64.iso",
           "https://files.dog/MSDN/Windows%207/en_windows_7_ultimate_with_sp1_x64_dvd_u_677332.iso"]
_VISTA = [_AO + "ms_windows_vista_sp2/en_windows_vista_sp2_x64_dvd_342267.iso",
          _BP + "vista/en_windows_vista_sp2_x64_dvd_342267.iso"]
_W2008 = [_AO + "en_windows_server_2008_r2_with_sp1_x64_dvd_617601_202405/en_windows_server_2008_r2_with_sp1_x64_dvd_617601.iso",
          _BP + "server/2008r2/en_windows_server_2008_r2_with_sp1_x64_dvd_617601-018.iso"]

# Katalog anahtarı -> seçilebilir alt sürümler ("Varsayılan" seçeneği ayrıca sunulur)
OS_VARIANTS = {
    "w1": [_v("25h2", "25H2 Pro", *_W11_PRO),
           _v("25h2-ent", "25H2 Enterprise (Eval 90d)", _W11 + "26200.6584.250915-1905.25h2_ge_release_svc_refresh_CLIENTENTERPRISEEVAL_OEMRET_x64FRE_en-us.iso"),
           _v("ltsc2024", "LTSC 2024 (Eval 90d)", _W11 + "26100.1742.240906-0331.ge_release_svc_refresh_CLIENT_LTSC_EVAL_x64FRE_en-us.iso"),
           _v("23h2-ent", "23H2 Enterprise (Eval)", _AO + "Windows11Enterprise23H2x64/22631.2428.231001-0608.23H2_NI_RELEASE_SVC_REFRESH_CLIENTENTERPRISEEVAL_OEMRET_x64FRE_en-us.iso")],
    "w2": [_v("22h2", "22H2 Pro", *_W10_PRO),
           _v("22h2-ent", "22H2 Enterprise (Eval 90d)", _MS + "988969d5-f34g-4e03-ac9d-1f9786c66750/19045.2006.220908-0225.22h2_release_svc_refresh_CLIENTENTERPRISEEVAL_OEMRET_x64FRE_en-us.iso")],
    "w3": [_v("2021", "LTSC 2021", *_W10_LTSC),
           _v("2021-eval", "LTSC 2021 (Eval 90d)", _MSOLD + "19044.1288.211006-0501.21h2_release_svc_refresh_CLIENT_LTSC_EVAL_x64FRE_en-us.iso"),
           _v("2021-iot", "IoT LTSC 2021", _AO + "en-us_windows_10_iot_enterprise_ltsc_2021_x64_dvd_257ad90f_202411/en-us_windows_10_iot_enterprise_ltsc_2021_x64_dvd_257ad90f.iso",
              _BP + "10/en-us_windows_10_iot_enterprise_ltsc_2021_x64_dvd_257ad90f.iso")],
    "w4": [_v("pro", "8.1 Pro (Update)", *_W81_PRO),
           _v("ent", "8.1 Enterprise (Update)", _AO + "en_windows_8.1_enterprise_with_update_x64_dvd/en_windows_8.1_enterprise_with_update_x64_dvd_6054382.iso",
              _BP + "8.x/8.1/en_windows_8.1_enterprise_with_update_x64_dvd_6054382.iso")],
    "w5": [_v("ult", "7 SP1 Ultimate", *_W7_ULT),
           _v("ent", "7 SP1 Enterprise", _AO + "en_windows_7_enterprise_with_sp1_x64_dvd_u_677651_202006/en_windows_7_enterprise_with_sp1_x64_dvd_u_677651.iso",
              _BP + "7/en_windows_7_enterprise_with_sp1_x64_dvd_u_677651.iso")],
    "w8": [_v("ult", "Vista SP2", *_VISTA),
           _v("ent", "Vista SP2 Enterprise", _AO + "en_windows_vista_enterprise_sp2_x64_dvd_342332_202007/en_windows_vista_enterprise_sp2_x64_dvd_342332.iso")],
    "l1": [_v("26.04", "26.04.1 LTS", _UB + "26.04.1/ubuntu-26.04.1-desktop-amd64.iso"),
           _v("24.04", "24.04.5 LTS", _UB + "24.04/ubuntu-24.04.5.1-desktop-amd64.iso"),
           _v("22.04", "22.04.5 LTS", _UB + "22.04/ubuntu-22.04.5-desktop-amd64.iso")],
    "l2": [_v("26.04", "26.04.1 LTS", _UB + "26.04.1/ubuntu-26.04.1-live-server-amd64.iso"),
           _v("24.04", "24.04.5 LTS", _UB + "24.04/ubuntu-24.04.5-live-server-amd64.iso"),
           _v("22.04", "22.04.5 LTS", _UB + "22.04/ubuntu-22.04.5-live-server-amd64.iso")],
    "l5": [_v("22.3", "22.3 Cinnamon", _MINT + "22.3/linuxmint-22.3-cinnamon-64bit.iso"),
           _v("22.3-mate", "22.3 MATE", _MINT + "22.3/linuxmint-22.3-mate-64bit.iso"),
           _v("22.3-xfce", "22.3 Xfce", _MINT + "22.3/linuxmint-22.3-xfce-64bit.iso"),
           _v("22.1", "22.1 Cinnamon", _MINT + "22.1/linuxmint-22.1-cinnamon-64bit.iso")],
    "l7": [_v("13", "13.8 Trixie", _DEB + "debian-cd/current/amd64/iso-cd/debian-13.8.0-amd64-netinst.iso"),
           _v("12", "12.15 Bookworm", _DEB + "cdimage/archive/12.15.0/amd64/iso-cd/debian-12.15.0-amd64-netinst.iso")],
    "l8": [_v("45", "Fedora 45", _FED + "45/Workstation/x86_64/iso/Fedora-Workstation-Live-45-1.4.x86_64.iso"),
           _v("44", "Fedora 44", _FED + "44/Workstation/x86_64/iso/Fedora-Workstation-Live-44-1.7.x86_64.iso")],
    "l11": [_v("27.0", "27.0 KDE", _MJ + "kde/27.0/manjaro-kde-27.0-261123-linux618.iso"),
            _v("26.1-xfce", "26.1.2 Xfce", _MJ + "xfce/26.1.2/manjaro-xfce-26.1.2-260910-linux71.iso")],
    "b1": [_v("15.1", "15.1", _FBSD + "15.1/FreeBSD-15.1-RELEASE-amd64-disc1.iso"),
           _v("14.4", "14.4", _FBSD + "14.4/FreeBSD-14.4-RELEASE-amd64-disc1.iso")],
    "b2": [_v("8.0", "8.0", "https://cdn.openbsd.org/pub/OpenBSD/8.0/amd64/install80.iso"),
           _v("7.9", "7.9", "https://cdn.openbsd.org/pub/OpenBSD/7.9/amd64/install79.iso")],
}

# Varsayılan seçimin bozuk, yanlış sürüme giden veya eskimiş bağlantılarını düzelt
for _key, _urls in (("w1", _W11_PRO), ("w2", _W10_PRO), ("w3", _W10_LTSC), ("w4", _W81_PRO), ("w5", _W7_ULT),
                    ("w8", _VISTA), ("w10", _W2008)):
    OS_CATALOG[_key].update(iso_url=_urls[0], mirrors=_urls[1:])
OS_CATALOG["w9"].update(version=_AO + "en_win_xp_pro_x64_with_sp2/CRMPXFPP_EN.iso",
                        mirrors=[OS_CATALOG["w9"]["version"]])
OS_CATALOG["x32_win7"]["mirrors"] = [_AO + "win7-ult-sp1-english/Win7_Ult_SP1_English_x32.iso"]
OS_CATALOG["x32_winxp"]["mirrors"] = [_BP + "xp/professional/en_windows_xp_professional_with_service_pack_3_x86_cd_x14-80428.iso"]
OS_CATALOG["l5"]["iso_url"] = OS_VARIANTS["l5"][0]["url"]
OS_CATALOG["l11"]["iso_url"] = OS_VARIANTS["l11"][0]["url"]


def variants_for(item):
    """Katalog tanımının (veya kopyasının) alt sürümleri."""
    base = get_vm_id(item).split("_u_")[0]
    return next((OS_VARIANTS.get(k, []) for k, v in OS_CATALOG.items() if get_vm_id(v) == base), [])


def apply_variant(item, key):
    """Seçilen alt sürümü uygulanmış bir kopya döndürür; sistem kimliği değişmez. Boş anahtar = varsayılan."""
    if not key:
        return item
    var = next((v for v in variants_for(item) if v["key"] == key), None)
    if not var:
        raise ValueError(f"Bilinmeyen alt sürüm / unknown variant: {key}")
    if var.get("own"):
        copy = dict(item, id=get_vm_id(item), name=f"{item['name']} [{key}]", variant=key, qemu_only=True, own_media=True)
        copy.pop("engine", None)
        return copy
    return dict(item, id=get_vm_id(item), name=f"{item['name']} [{var['label']}]",
                version=var["url"], iso_url=var["url"], mirrors=var["mirrors"], variant=key)


DEFAULT_PORT = 8006
DEFAULT_RDP_PORT = 3389
DEFAULT_VNC_PORT = 5900
PROGRESS = {"active": False, "label": "", "pct": 0, "done_mb": 0, "total_mb": 0}
STREAM_FN = None


_PROGRESS_BY_USER = {}


def progress_state(user=None):
    user = getattr(ACTOR, "user", "") if user is None else user
    if not user:
        return PROGRESS
    return _PROGRESS_BY_USER.setdefault(user, {"active": False, "label": "", "pct": 0, "done_mb": 0, "total_mb": 0})


def _update_stream_progress(line, label=""):
    bar = progress_state()
    m_mb = re.search(r"(\d+(?:\.\d+)?)\s*MB\s*/\s*(\d+(?:\.\d+)?)\s*MB", line, re.I)
    m_pct = re.search(r"\b(\d{1,3})\s*%", line)
    if m_mb:
        done_mb = int(float(m_mb.group(1)))
        total_mb = max(1, int(float(m_mb.group(2))))
        pct = min(99, int(done_mb * 100 / total_mb))
        bar.update({"active": True, "label": label or bar.get("label") or tr('Kurulum başlıyor...'),
                    "pct": pct, "done_mb": done_mb, "total_mb": total_mb})
        return pct
    if m_pct:
        pct = max(0, min(100, int(m_pct.group(1))))
        bar.update({"active": True, "label": label or bar.get("label") or tr('Kurulum başlıyor...'),
                    "pct": pct, "done_mb": pct, "total_mb": 100})
        return pct
    return None


def run_stream(cmd, label="", **kw):
    if STREAM_FN is not None:
        return STREAM_FN(cmd)
    bar = progress_state()
    flags = _WIN_FLAGS if os.name == "nt" else 0
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace", creationflags=flags)
    last_pct = -1
    for line in proc.stdout:
        pct = _update_stream_progress(line, label or " ".join(cmd[:2]))
        if pct is not None and pct != last_pct:
            last_pct = pct
            print(f"\r[*] [{_fmt_bar(pct)}] {pct:3d}%", end="", flush=True)
        elif line.strip() not in ("", "-", "\\", "|", "/"):
            if last_pct >= 0:
                print()
                last_pct = -1
            print(line, end="")
    if last_pct >= 0:
        print()
    bar["active"] = False
    return proc.wait()
# Tüm ZeroVM verisi tek klasörde durur; alt klasörler gerektiğinde açılır.
# Başka bir yer için ZEROVM_HOME ortam değişkenini ayarlayın.
_HOME_PTR = os.path.join(os.path.expanduser("~"), ".zerovm_home")


def _clean_dir_path(p):
    p = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", str(p or ""))
    p = "".join(ch for ch in p if ord(ch) >= 32).strip().strip('"').strip("'")
    if not p:
        return ""
    if os.name == "nt":
        drive, rest = os.path.splitdrive(p)
        if any(c in rest for c in '<>"|?*'):
            return ""
    return os.path.abspath(os.path.expanduser(p))


def _resolve_home_dir():
    env_home = _clean_dir_path(os.environ.get("ZEROVM_HOME"))
    if env_home:
        return env_home
    if os.path.isfile(_HOME_PTR):
        try:
            with open(_HOME_PTR, "r", encoding="utf-8") as f:
                p = _clean_dir_path(f.read())
            if p:
                return p
        except OSError:
            pass
    return os.path.abspath(os.path.expanduser(os.path.join("~", "ZeroVM")))


HOME_DIR = _resolve_home_dir()
DEFAULT_STORAGE_ROOT = os.path.join(HOME_DIR, "vms")        # sistemler ve diskleri
SHARED_ROOT = os.path.join(HOME_DIR, "shared")              # sistemle paylaşılan dosyalar
SNAPSHOT_ROOT = os.path.join(HOME_DIR, "snapshots")         # anlık görüntüler
BACKUP_ROOT = os.path.join(HOME_DIR, "backups")             # yedekler
ICON_ROOT = os.path.join(HOME_DIR, "icons")                 # işletim sistemi logoları (kullanıcı ekler)
TOOLS_ROOT = os.path.join(HOME_DIR, "tools")                # yerel emülatör araçları (vphone, qemu-ios)
ICON_EXTS = (".svg", ".png", ".webp", ".jpg", ".jpeg")
REGISTRY_FILE = os.path.join(HOME_DIR, "registry.json")
ENV_READY_FLAG = os.path.join(HOME_DIR, ".env_ready")
WELCOME_DONE_FLAG = os.path.join(HOME_DIR, ".welcome_done")


# ZeroVM'in kendi veri klasöründe oluşturduğu girdiler.
HOME_ENTRIES = {"vms", "shared", "snapshots", "backups", "icons", "tools", "novnc", "registry.json", "activity",
                ".env_ready", ".welcome_done", "settings.json", ".macos_certs.pem", ".DS_Store",
                "web-cert.pem", "web-key.pem"}


def home_is_shared(path):
    """Klasörde ZeroVM'e ait olmayan şeyler var mı (ör. kullanıcının ev dizini)?"""
    try:
        names = os.listdir(path)
    except OSError:
        return False
    return any(n not in HOME_ENTRIES and not n.startswith("registry.json.") and not n.endswith(".tmp") for n in names)


def safe_home_dir(path):
    """Dolu bir kullanıcı klasörü seçilirse veri, altındaki ZeroVM klasörüne yazılır."""
    marked = any(os.path.isfile(os.path.join(path, n)) for n in ("registry.json", ".env_ready"))
    if not marked and home_is_shared(path):
        return os.path.join(path, "ZeroVM")
    return path


def set_home_dir(new_dir):
    global HOME_DIR, DEFAULT_STORAGE_ROOT, SHARED_ROOT, SNAPSHOT_ROOT, BACKUP_ROOT, ICON_ROOT, TOOLS_ROOT, REGISTRY_FILE, ENV_READY_FLAG, WELCOME_DONE_FLAG, SETTINGS_FILE
    cleaned = _clean_dir_path(new_dir)
    if not cleaned:
        return
    HOME_DIR = safe_home_dir(cleaned)
    DEFAULT_STORAGE_ROOT = os.path.join(HOME_DIR, "vms")
    SHARED_ROOT = os.path.join(HOME_DIR, "shared")
    SNAPSHOT_ROOT = os.path.join(HOME_DIR, "snapshots")
    BACKUP_ROOT = os.path.join(HOME_DIR, "backups")
    ICON_ROOT = os.path.join(HOME_DIR, "icons")
    TOOLS_ROOT = os.path.join(HOME_DIR, "tools")
    REGISTRY_FILE = os.path.join(HOME_DIR, "registry.json")
    ENV_READY_FLAG = os.path.join(HOME_DIR, ".env_ready")
    WELCOME_DONE_FLAG = os.path.join(HOME_DIR, ".welcome_done")
    SETTINGS_FILE = os.path.join(HOME_DIR, "settings.json")
    with open(_HOME_PTR, "w", encoding="utf-8") as f:
        f.write(HOME_DIR)

# Eski sürümlerin dağınık konumları (ilk açılışta HOME_DIR altına taşınır, kaldırırken temizlenir).
_USER = os.path.expanduser("~")
OLD_DIRS = [
    (os.path.join(_USER, "web_os_storage"), DEFAULT_STORAGE_ROOT),
    (os.path.join(_USER, "zerovm_storage"), DEFAULT_STORAGE_ROOT),
    (os.path.join(_USER, "zerovm_shared"), SHARED_ROOT),
    (os.path.join(_USER, "zerovm_snapshots"), SNAPSHOT_ROOT),
    (os.path.join(_USER, "zerovm_backups"), BACKUP_ROOT),
]
OLD_FILES = [
    (os.path.join(_USER, ".zerovm_registry.json"), REGISTRY_FILE),
    (os.path.join(_USER, ".web_os_registry.json"), REGISTRY_FILE),
    (os.path.join(_USER, ".zerovm_env_ready"), ENV_READY_FLAG),
]


SETTINGS_FILE = os.path.join(HOME_DIR, "settings.json")     # dil gibi kullanıcı ayarları


# ---------------- işlem kaydı (her hesabın kendi dosyası) ----------------
ACTOR = threading.local()  # web panelinde işi yapan hesap; terminalde CURRENT_USER
_ACTIVITY_LOCK = threading.Lock()
_REG_LOCK = threading.RLock()
ACTIVITY_MAX = 1024 * 1024


def actor():
    return getattr(ACTOR, "user", "") or CURRENT_USER


def activity_file(user):
    return os.path.join(HOME_DIR, "activity", user + ".jsonl")


def record(action, target="", status="ok", user=None, detail=""):
    """Kayıt yazılamaması asıl işlemi durdurmaz. Parola gibi gizli bilgi yazılmaz."""
    user = user or actor()
    if not re.fullmatch(r"[a-z0-9_.-]{3,32}", user or ""):
        return
    path = activity_file(user)
    line = json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "action": action, "target": target,
                       "status": status, "detail": str(detail)[:200]}, ensure_ascii=False) + "\n"
    try:
        with _ACTIVITY_LOCK:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if os.path.isfile(path) and os.path.getsize(path) > ACTIVITY_MAX:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    lines = f.readlines()
                with open(path, "w", encoding="utf-8") as f:
                    f.writelines(lines[len(lines) // 2:])
            with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as f:
                f.write(line)
    except OSError:
        pass


def read_activity(user, limit=200):
    """En yeni kayıt başta."""
    entries = []
    try:
        with open(activity_file(user), "r", encoding="utf-8", errors="replace") as f:
            for line in f.readlines()[-limit:]:
                try:
                    entries.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return entries[::-1]


def move_activity(user, new_name=""):
    """Ad değişince kayıt taşınır; silinen hesabınki kenara alınır (aynı adlı yeni hesap göremez)."""
    src = activity_file(user)
    dest = activity_file(new_name) if new_name else f"{src}.silinen-{time.time_ns()}"
    try:
        with _ACTIVITY_LOCK:
            if os.path.isfile(src):
                os.replace(src, dest)
    except OSError:
        pass


def logged(action, index):
    """index: sistemin (ya da arşivin) konumsal argüman sırası. İç içe çağrılar bir kez yazılır."""
    def wrap(func):
        def run(*args, **kwargs):
            if getattr(ACTOR, "depth", 0):
                return func(*args, **kwargs)
            item = args[index]
            target = os.path.basename(item) if isinstance(item, str) else get_vm_id(item)
            name = f"{action}:{args[index + 1]}" if action == "power" else action
            status = "hata"
            ACTOR.depth, ACTOR.warned = 1, False
            try:
                result = func(*args, **kwargs)
                status = ("başarısız" if result is False else "tamam" if result is True
                          else "uyarı" if ACTOR.warned else "çalıştırıldı")
                return result
            finally:
                ACTOR.depth = 0
                record(name, target, status)
        return run
    return wrap
LANGS = ("tr", "en")
_LANG = []


def get_lang():
    if not _LANG:
        lang = ""
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                lang = json.load(f).get("lang", "")
        except (OSError, ValueError, AttributeError):
            pass
        _LANG.append(lang if lang in LANGS else "en")
    return _LANG[0]


def set_lang(lang):
    if lang not in LANGS:
        raise ValueError("Unsupported language")
    settings = {}
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            settings = json.load(f)
        if not isinstance(settings, dict):
            settings = {}
    except (OSError, ValueError):
        pass
    settings["lang"] = lang
    os.makedirs(HOME_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4)
    _LANG[:] = [lang]


def tr(text):
    """Metinler Türkçe yazılır; İngilizce seçiliyse EN sözlüğünden çevrilir (yoksa olduğu gibi kalır)."""
    return EN.get(text, text) if get_lang() == "en" else text


# İngilizce çeviriler: anahtar, koddaki Türkçe metindir.
EN = {
    'Otomatik indirilemez: ilk başlatmada kurulum dosyanız bir kez sorulur': 'Cannot be downloaded automatically: you are asked for your install file once, on first start',
    'Otomatik indirilemez: ilk başlatmada ilk disket imajınız sorulur': 'Cannot be downloaded automatically: you are asked for your first floppy image on first start',
    'Otomatik indirilemez: ilk başlatmada ROM ve kurulum dosyanız sorulur': 'Cannot be downloaded automatically: you are asked for the ROM and install file on first start',
    'Quadra 800 ROM dosyasını seçin': 'Choose the Quadra 800 ROM file',
    '{} için kurulum dosyasını seçin': 'Choose the install file for {}',
    '[!] Seçilen dosya geçerli bir kurulum imajı değil.': '[!] The chosen file is not a valid install image.',
    '[!] {} otomatik indirilemiyor (resmi indirme adresi yok). Sistemi tekrar başlatıp kurulum dosyanızı seçin.': '[!] {} cannot be downloaded automatically (no official download). Start it again and choose your install file.',
    '[*] QEMU indiriliyor ve kuruluyor (winget); birkaç dakika sürebilir...': '[*] Downloading and installing QEMU (winget); this may take a few minutes...',
    '[*] Hızlandırma için Windows onay penceresi açılacak; lütfen onaylayın...': '[*] A Windows prompt will open to enable acceleration; please approve it...',
    '[*] Homebrew ile QEMU kuruluyor; birkaç dakika sürebilir...': '[*] Installing QEMU with Homebrew; this may take a few minutes...',
    '[+] Kontrol tamamlandı. Eksik: {}. Devam etmek için kurulum düğmesine basın.': '[+] Check complete. Missing: {}. Press the install button to continue.',
    '[+] Kontrol tamamlandı. Her şey hazır; devam etmek için Başla düğmesine basın.': '[+] Check complete. Everything is ready; press Start to continue.',
    'Kurulum başlıyor...': 'Starting setup...',
    'Sanallaştırma motoru: [1] QEMU  [2] Docker (varsayılan 1): ': 'Engine: [1] QEMU  [2] Docker (default 1): ',
    '[!] winget bulunamadı. QEMU’yu qemu.org/download adresinden kurun.': '[!] winget not found. Install QEMU from qemu.org/download.',
    '[i] Ekran, açık olan QEMU penceresindedir.': '[i] The screen is in the open QEMU window.',
    'Sanallaştırma Motoru': 'Virtualization Engine',
    '  [3] İkisi (uygun sistemler QEMU, diğerleri Docker)': '  [3] Both (suitable systems use QEMU, others Docker)',
    'WHPX (Donanım Hızlandırma)': 'WHPX (Hardware Acceleration)',
    'GPU passthrough yalnızca Linux bilgisayarda yapılabilir (Windows ve macOS ana makinede desteklenmiyor).': 'GPU passthrough only works on a Linux host (not supported on Windows or macOS hosts).',
    'Bu sistem türünde GPU passthrough desteklenmiyor (yalnızca x86_64 QEMU sistemleri).': 'GPU passthrough is not supported for this system type (x86_64 QEMU systems only).',
    'Seçilen ekran kartı bulunamadı.': 'The selected graphics card was not found.',
    "IOMMU kapalı. BIOS'tan VT-d / AMD-Vi açın ve çekirdeğe intel_iommu=on veya amd_iommu=on ekleyin.": 'IOMMU is off. Enable VT-d / AMD-Vi in the BIOS and add intel_iommu=on or amd_iommu=on to the kernel.',
    'macOS misafirde yalnızca desteklenen AMD kartlar güvenilir çalışır; bu kart sistemde görünse de hızlandırma vermeyebilir.': 'Only supported AMD cards work reliably in a macOS guest; this card may show up without acceleration.',
    'Bu macOS sürümünde ekran kartı yalnızca ilk kurulumda seçilebilir (disk konteynerin içinde).': 'For this macOS version the graphics card can only be chosen at first install (the disk lives inside the container).',
    '[!] Ekran kartı ayarı mevcut konteynerden farklı; konteyner ilk oluşturulduğu haliyle başlatılıyor.': '[!] The graphics card setting differs from the existing container; starting it as it was created.',
    'Şu aygıtlar vfio-pci sürücüsüne bağlı değil: {}': 'These devices are not bound to the vfio-pci driver: {}',
    "/dev/vfio/{} için erişim izni yok. ZeroVM'i yetkili kullanıcıyla çalıştırın veya izin verin.": 'No permission for /dev/vfio/{}. Run ZeroVM as a privileged user or grant access.',
    '3D hızlandırma yalnızca Linux bilgisayarda çalışır (Windows ve macOS ana makinede desteklenmiyor).': '3D acceleration only works on a Linux host (not supported on Windows or macOS hosts).',
    'Bu misafir sistemin 3D sürücüsü yok; yalnızca Linux ve Android desteklenir.': 'This guest system has no 3D driver; only Linux and Android are supported.',
    '3D hızlandırma yalnızca x86_64 sistemlerde desteklenir.': '3D acceleration is only supported for x86_64 systems.',
    'Ekran kartı bulunamadı (/dev/dri/renderD*). Intel veya AMD ekran kartı gerekir.': 'No graphics render node (/dev/dri/renderD*). An Intel or AMD GPU is required.',
    '[!] Bu QEMU sürümünde virtio-vga-gl yok; 3D hızlandırma olmadan devam ediliyor.': '[!] This QEMU build has no virtio-vga-gl; continuing without 3D acceleration.',
    '[!] WHPX açılamadı, yazılım emülasyonu kullanılıyor (çok yavaş). Windows özelliklerinden "Windows Hiper Yönetici Platformu"nu açıp yeniden başlatın. Ayrıntı: {}': '[!] WHPX could not start, using software emulation (very slow). Enable "Windows Hypervisor Platform" in Windows features and restart. Details: {}',
    '[i] İndirme duraklatıldı (kaldığı yerden devam edilebilir).': '[i] Download paused (can be resumed later).',
    '[*] Bağımlılıklar kontrol ediliyor...': '[*] Checking dependencies...',
    '[+] Bağımlılıklar hazır.': '[+] Dependencies are ready.',
    '[*] Sanallaştırma motoru değiştiriliyor: {}...': '[*] Changing virtualization engine: {}...',
    'İkisi birden': 'Both',
    '[*] winget bulunamadı; otomatik kuruluyor...': '[*] winget not found; installing automatically...',
    '[+] winget kuruldu.': '[+] winget installed.',
    '[!] winget kurulamadı: {}': '[!] Failed to install winget: {}',
    '[*] QEMU indiriliyor ({})...': '[*] Downloading QEMU ({})...',
    '[*] QEMU kuruluyor...': '[*] Installing QEMU...',
    '[*] Gereksiz bağımlılıklar kaldırılıyor: {}...': '[*] Removing unused dependencies: {}...',
    '[+] Gereksiz bağımlılıklar kaldırıldı.': '[+] Unused dependencies removed.',
    '[*] İndirilen bağımlılıklar kaldırılıyor (Docker / QEMU)...': '[*] Removing installed dependencies (Docker / QEMU)...',
    '[+] İndirilen bağımlılıklar kaldırıldı.': '[+] Installed dependencies removed.',
    'Diğer / Retro': 'Other / Retro',
    '  [7] Diğer / Retro (Haiku, ReactOS, FreeDOS, MINIX, OpenIndiana, 9front)': '  [7] Other / Retro (Haiku, ReactOS, FreeDOS, MINIX, OpenIndiana, 9front)',
    "  [8] Özel ISO URL'si ile Kur": '  [8] Install from a Custom ISO URL',
    '\nPlatform Seçiminiz (0-8): ': '\nPlatform choice (0-8): ',
    'Seçiminiz [1-3, varsayılan {}]: ': 'Your choice [1-3, default {}]: ',
    '[!] {} yerel QEMU ile kurulamaz (BSD, Android ve doğrudan .iso bağlantılı sistemler desteklenir). Docker kurun: zerovm --engine docker --setup': '[!] {} cannot be installed with host QEMU (BSD, Android and systems with a direct .iso link are supported). Install Docker: zerovm --engine docker --setup',
    '[i] {} bu sistem için Docker kullanılıyor.': '[i] Using Docker for {}.',
    '[!] {} bulunamadı. Kurmak için: zerovm --engine qemu --setup': '[!] {} not found. Install it with: zerovm --engine qemu --setup',
    '[!] Kurulum ISO dosyası indirilemedi; sistem başlatılmadı.': '[!] The install ISO could not be downloaded; the system was not started.',
    '[!] QEMU başlatılamadı:': '[!] QEMU failed to start:',
    '[+] {} QEMU ile başlatıldı ({}).': '[+] {} started with QEMU ({}).',
    'Sanallaştırma motorunu seçin:': 'Choose the virtualization engine:',
    '  [1] Docker (tüm sistemler; Windows/macOS dahil)': '  [1] Docker (all systems, including Windows/macOS)',
    '  [2] QEMU (Docker gerekmez; BSD, Android ve .iso bağlantılı sistemler)': '  [2] QEMU (no Docker; BSD, Android and .iso-link systems)',
    'Seçiminiz [1-2, varsayılan {}]: ': 'Your choice [1-2, default {}]: ',
    '[!] QEMU kurulamadı.': '[!] QEMU could not be installed.',
    '[+] Web arayüzü / ekranı: {}': '[+] Web interface / screen: {}',
    '[!] macOS kurtarma imajı hazır olmadığı için sistem başlatılmadı.': '[!] The macOS recovery image is not ready, so the system was not started.',
    '[+] Yerel ağdan erişim: http://{}:{} (parolasız!)': '[+] Access from the local network: http://{}:{} (no password!)',
    '[!] Bu konteyner web ekranı olmadan oluşturulmuş. Silmek için: docker rm -f {} (içindeki disk de silinir)': '[!] This container was created without a web screen. To remove it: docker rm -f {} (its disk is deleted too)',
    'Ekrana bağlanılıyor... İlk açılış birkaç dakika sürebilir.': 'Connecting to the screen... The first boot can take a few minutes.',
    '[+] Web ekranı: {}': '[+] Web screen: {}',
    '[i] Bu sistemin web ekranı yok. Bir VNC istemcisi (ör. TigerVNC) kurup 127.0.0.1:{} adresine bağlanın.': '[i] This system has no web screen. Install a VNC client (e.g. TigerVNC) and connect to 127.0.0.1:{}.',
    '[i] Sistem zaten çalışıyor. Açık terminal penceresine bakın.': '[i] The system is already running. Check the open terminal window.',
    '  [1] macOS / Mac OS (7.1 - Tahoe)': '  [1] macOS / Mac OS (7.1 - Tahoe)',
    '  [2] Windows (1.01 - 11, Server, ARM64)': '  [2] Windows (1.01 - 11, Server, ARM64)',
    'Disket imajlarını (disk1.img, disk2.img...) sistem klasörüne koyun': 'Put the floppy images (disk1.img, disk2.img...) in the system folder',
    "PowerPC kurulum ISO'sunu boot.iso adıyla koyun": 'Add your PowerPC install ISO as boot.iso',
    "Kurulum ISO'sunu boot.iso adıyla koyun": 'Add your install ISO as boot.iso',
    'q800.rom ve boot.iso dosyalarını sistem klasörüne koyun': 'Put q800.rom and boot.iso in the system folder',
    'Kendi ISO dosyanızı sistem klasörüne boot.iso adıyla koyun': 'Put your own ISO in the system folder as boot.iso',
    'Kendi BaseSystem.img dosyanızı sistem klasörüne koyun': 'Put your own BaseSystem.img in the system folder',
    'Deneysel: yalnızca yerel QEMU': 'Experimental: native QEMU only',
    '[!] qemu-system-arm bulunamadı. Linux: sudo apt install qemu-system-arm qemu-utils | Windows: qemu.org/download': '[!] qemu-system-arm not found. Linux: sudo apt install qemu-system-arm qemu-utils | Windows: qemu.org/download',
    '[!] 32-bit ARM UEFI bulunamadı. Linux: sudo apt install qemu-efi-arm': '[!] 32-bit ARM UEFI not found. Linux: sudo apt install qemu-efi-arm',
    '[!] Terminal penceresi açılamadı. xterm kurun.': '[!] Could not open a terminal window. Install xterm.',
    '[+] 32-bit ARM sistemi ayrı bir terminal penceresinde başlatıldı.': '[+] The 32-bit ARM system was started in a separate terminal window.',
    '[i] 32-bit ARM sistemi için bu işlem yapılamıyor.': '[i] This action is not available for a 32-bit ARM system.',
    '[i] 32-bit ARM sistemi terminal penceresinde çalışır, tarayıcı ekranı yoktur.': '[i] A 32-bit ARM system runs in a terminal window and has no browser screen.',
    '[!] Konteyner oluşturulamadı.': '[!] The container could not be created.',
    '[!] {} için KVM (/dev/kvm) gerekli.': '[!] KVM (/dev/kvm) is required for {}.',
    '[!] Konteyner başlatılamadı: docker logs {}': '[!] The container could not be started: docker logs {}',
    '[+] {} başlatıldı. VNC adresi: 127.0.0.1:{}': '[+] {} started. VNC address: 127.0.0.1:{}',
    '[i] İlk açılışta kurtarma dosyaları indirilir; ekran birkaç dakika sonra gelebilir (docker logs {}).': '[i] Recovery files are downloaded on first boot; the screen may take a few minutes (docker logs {}).',
    '[!] Bu sistemin diski Docker konteynerinin içinde; anlık görüntü, klon ve yedek desteklenmiyor.': "[!] This system's disk is inside the Docker container; snapshots, clones and backups are not supported.",
    'Deneysel: sanal makinede çok yavaş çalışabilir': 'Experimental: may be very slow in a virtual machine',
    'Deneysel: parolasız, yalnızca localhost': 'Experimental: no password, localhost only',
    '[+] Tamam.': '[+] Done.',
    '\n--- Bağlantı Yöntemi Seçin ---': '\n--- Select Connection Method ---',
    '\n--- Başlatılacak Kurulu Sistemi Seçin ---': '\n--- Select the Installed System to Start ---',
    '\n--- Hangi Platformu Kurmak İstersiniz? ---': '\n--- Which Platform Do You Want to Install? ---',
    '\n--- Kurulacak Yeni {} Sürümünü Seçin ---': '\n--- Select the New {} Version to Install ---',
    '\n--- Kurulum Dosyalarını Temizle ---': '\n--- Clean Up Installation Files ---',
    '\n--- Silmek İstediğiniz Kurulu Sistemi Seçin ---': '\n--- Select the Installed System to Delete ---',
    '\n--- {} | Kurulum & Donanım Ayarları (Sistem: {} CPU, {} GB RAM) ---': '\n--- {} | Installation & Hardware Settings (Host: {} CPU, {} GB RAM) ---',
    "\n--- Özel ISO URL'si ile Sistem Kurulumu ---": '\n--- System Installation from a Custom ISO URL ---',
    '\n================ ZEROVM ANA MENÜ ================': '\n================ ZEROVM MAIN MENU ================',
    '\nPlatform Seçiminiz (0-5): ': '\nPlatform choice (0-5): ',
    '\nSeçiminiz: ': '\nYour choice: ',
    '\nSistem seçin: ': '\nSelect a system: ',
    '\n[!!!] DİKKAT: ZEROVM TAM KALDIRMA İŞLEMİ [!!!]': '\n[!!!] WARNING: ZEROVM FULL UNINSTALL [!!!]',
    '\n[!] Docker çalışmıyor: konteyner ve imajlar atlanıyor, dosyalar yine de silinecek.': '\n[!] Docker is not running: containers and images will be skipped, files will still be deleted.',
    '\n[!] Gentoo üzerinde paket kurulumu USE flag onayı nedeniyle tamamlanamadı.': '\n[!] Package installation on Gentoo could not be completed because USE flags need approval.',
    "\n[!] HATA: 'docker' komutu bulunamadı.": "\n[!] ERROR: 'docker' command not found.",
    '\n[!] Konteyner başlatılırken hata oluştu.': '\n[!] An error occurred while starting the container.',
    '\n[!] Kurulum tamamlanamadı.': '\n[!] Installation could not be completed.',
    '\n[!] UYARI: Windows WSL2 içinde KVM donanım hızlandırması aktif değil!': '\n[!] WARNING: KVM hardware acceleration is not active inside Windows WSL2!',
    '\n[!] Web sunucusu zamanında yanıt vermedi. Kontrol için: docker logs {}': '\n[!] The web server did not respond in time. To check: docker logs {}',
    '\n[!] İşlem kullanıcı tarafından iptal edildi.': '\n[!] Operation cancelled by the user.',
    '\n[!] Şunlar silinemedi (başka bir program kullanıyor veya izin yok):': '\n[!] The following could not be deleted (in use by another program or no permission):',
    "\n[*] Sesli Tam Ekran RDP için 'freerdp' istemcisi eksik. Kuruluyor...": "\n[*] The 'freerdp' client for full-screen RDP with sound is missing. Installing...",
    '\n[+] Başarılı! {} tarayıcınızda açılıyor: {}': '\n[+] Success! Opening {} in your browser: {}',
    "\n[+] Kuruldu. BİLGİSAYARI YENİDEN BAŞLATIN, Docker Desktop'ı bir kez açın, sonra ZeroVM'i çalıştırın.": '\n[+] Installed. RESTART YOUR COMPUTER, open Docker Desktop once, then run ZeroVM.',
    "\n[+] Kurulum tamam. Grup izinleri için OTURUMU KAPATIP AÇIN, sonra ZeroVM'i yeniden başlatın.": '\n[+] Setup complete. LOG OUT AND BACK IN for group permissions to apply, then restart ZeroVM.',
    '\n[+] ZeroVM ve kurulan tüm sistemler, dosyalar ve yedekler bilgisayarınızdan tamamen kaldırıldı!': '\n[+] ZeroVM and all installed systems, files and backups have been completely removed from your computer!',
    '\n[+] {} Yerel VNC Bağlantısı -> 127.0.0.1:{}': '\n[+] {} Local VNC connection -> 127.0.0.1:{}',
    '\n[+] Şifresiz & Sesli RDP Bağlantısı Açılıyor -> 127.0.0.1:{} (Kullanıcı: Docker)': '\n[+] Opening passwordless RDP connection with sound -> 127.0.0.1:{} (User: Docker)',
    '\n[i] Desteklenen tüm {} sürümleri zaten kurulu!': '\n[i] All supported {} versions are already installed!',
    "\n[i] Henüz kurulu bir işletim sistemi yok. Önce 'Yeni İşletim Sistemi Kur' seçeneğini kullanın.": "\n[i] No operating system is installed yet. Use 'Install New Operating System' first.",
    '\n[i] Sistemde kurulu herhangi bir sanal işletim sistemi bulunamadı.': '\n[i] No installed virtual operating system was found on this machine.',
    '\n[i] Temizlenecek kurulum dosyası bulunamadı.': '\n[i] No installation files found to clean up.',
    '\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.': '\n[i] {} is already running, only connecting. New settings take effect after stopping and starting it again.',
    '      Dizin: {}': '      Directory: {}',
    '      ZeroVM - Evrensel Sanal Sistem Yöneticisi   ': '      ZeroVM - Universal Virtual System Manager   ',
    '     Lütfen 1 ile {} arasında bir sayı girin.': '     Please enter a number between 1 and {}.',
    '     Lütfen 1024 ile 65535 arasında geçerli bir port girin.': '     Please enter a valid port between 1024 and 65535.',
    '     Lütfen Web portundan farklı, 1024-65535 arasında bir port girin.': '     Please enter a port between 1024 and 65535 that differs from the web port.',
    '     Lütfen en az 8 GB olacak şekilde bir sayı girin.': '     Please enter a number of at least 8 GB.',
    "    Docker'ı açıp tekrar deneyin ya da klasörleri elle silin.": '    Open Docker and try again, or delete the folders manually.',
    '  -> CPU Çekirdek Sayısı [Mevcut: {}]: ': '  -> CPU Core Count [Current: {}]: ',
    '  -> Disk Boyutu (GB) [Varsayılan: {}]: ': '  -> Disk Size (GB) [Default: {}]: ',
    '  -> Dosyalar şuraya kaydedilecek: {}': '  -> Files will be saved to: {}',
    '  -> ISO / İmaj İndirme Bağlantısı (URL): ': '  -> ISO / Image Download Link (URL): ',
    '  -> RAM Miktarı (GB) [Mevcut: {}]: ': '  -> RAM Amount (GB) [Current: {}]: ',
    '  -> Sesli RDP Port Numarası [Mevcut: {}]: ': '  -> RDP Port Number (with sound) [Current: {}]: ',
    '  -> Sistem Adı (Örn: EndeavourOS, Haiku, ReactOS): ': '  -> System Name (e.g. EndeavourOS, Haiku, ReactOS): ',
    '  -> Web Port Numarası [Mevcut: {}]: ': '  -> Web Port Number [Current: {}]: ',
    '  -> Yerel VNC Port Numarası [Mevcut: {}]: ': '  -> Local VNC Port Number [Current: {}]: ',
    '  1. Çalışan veya durdurulmuş tüm ZeroVM konteynerleri': '  1. All running or stopped ZeroVM containers',
    "  2. İndirilen 'dockurr/macos', 'dockurr/windows' ve 'qemux/qemu' Docker imajları": "  2. The downloaded 'dockurr/macos', 'dockurr/windows' and 'qemux/qemu' Docker images",
    '  3. Kurulu olan tüm işletim sistemleri ve sanal diskler:': '  3. All installed operating systems and virtual disks:',
    '  4. Paylaşılan dosyalar, anlık görüntüler, yedekler ve logolar: {}': '  4. Shared files, snapshots, backups and logos: {}',
    '  5. Eski sürümlerden kalan dağınık ZeroVM klasörleri': '  5. Scattered ZeroVM folders left over from older versions',
    '  Dizin             : {}': '  Directory         : {}',
    '  Donanım           : {} GB RAM | {} CPU | {} GB Disk': '  Hardware          : {} GB RAM | {} CPU | {} GB Disk',
    '  Erişim            : Web http://127.0.0.1:{} | RDP 127.0.0.1:{}': '  Access            : Web http://127.0.0.1:{} | RDP 127.0.0.1:{}',
    '  Erişim            : Web http://127.0.0.1:{} | VNC 127.0.0.1:{}': '  Access            : Web http://127.0.0.1:{} | VNC 127.0.0.1:{}',
    '  Giriş İpucu       : {}': '  Login hint        : {}',
    '  KVM Hızı          : {}': '  KVM Speed         : {}',
    '  ZeroVM Başlatıyor : {} ({})': '  Starting ZeroVM   : {} ({})',
    '  [0] Geri Dön': '  [0] Back',
    '  [1] Sistem\n  [2] Güç\n  [3] Dosya\n  [4] Yedek\n  [5] Araçlar\n  [6] Anlık Görüntü\n  [7] Dil / Language': '  [1] System\n  [2] Power\n  [3] Files\n  [4] Backup\n  [5] Tools\n  [6] Snapshot\n  [7] Dil / Language',
    '  [1] Web Tarayıcısı (noVNC - Tarayıcıda {})': '  [1] Web Browser (noVNC - {} in the browser)',
    '  [1] Web Tarayıcısı (noVNC - Tüm Windows Sürümleri)': '  [1] Web Browser (noVNC - All Windows versions)',
    '  [2] Uzak Masaüstü (RDP - Windows 10/11 Tam Ekran & Sesli)': '  [2] Remote Desktop (RDP - Windows 10/11 full screen & sound)',
    '  [2] Yerel VNC İstemcisi (Port {} - Tam Ekran)': '  [2] Local VNC Client (Port {} - Full screen)',
    '  [3] Linux (23 Dağıtım: Ubuntu, Arch, Gentoo, NixOS, Debian, Fedora, Kali...)': '  [3] Linux (23 distributions: Ubuntu, Arch, Gentoo, NixOS, Debian, Fedora, Kali...)',
    "  [5] Özel ISO URL'si ile Kur": '  [5] Install from a Custom ISO URL',
    "  [9] ZeroVM'i Tamamen Kaldır": '  [9] Completely Uninstall ZeroVM',
    '  [0] Çıkış': '  [0] Exit',
    ' -> HAZIR!': ' -> READY!',
    ' -> YANIT YOK!': ' -> NO RESPONSE!',
    ' Bulunamayanlar (harf rozeti kalır): {}': ' Not found (letter badge stays): {}',
    "'{}' için emin misiniz? (e/h): ": "Are you sure about '{}'? (y/n): ",
    '(günlük boş)': '(log is empty)',
    'Ad': 'Name',
    'Al': 'Receive',
    'Alınacak numara (0: vazgeç): ': 'Number to receive (0: cancel): ',
    'Anlık Görüntü': 'Snapshot',
    'Anlık görüntü adı: ': 'Snapshot name: ',
    'Arayüz Logolarını Sil': 'Delete UI Logos',
    'Araçlar': 'Tools',
    'Ayarlar': 'Settings',
    'BSD sistemlerde paylaşımlı klasör bu programda desteklenmiyor.': 'Shared folders are not supported for BSD systems in this program.',
    'Başka bir işlem sürüyor.': 'Another operation is in progress.',
    'Başlat': 'Start',
    'Bilgi': 'Info',
    'Bilgisayarınızdaki klasör: {}\n{}\nSistem bu özellikten önce başlatıldıysa bir kez yeniden başlatın.': 'Folder on your computer: {}\n{}\nIf the system was started before this feature, restart it once.',
    'Bilinmeyen işlem.': 'Unknown action.',
    'Bu işlem aşağıdakilerin TAMAMINI sisteminizden kalıcı olarak silecektir:': 'This operation will permanently delete ALL of the following from your system:',
    'Bu sistem veya ad zaten kurulu.': 'This system or name is already installed.',
    'Depolama Klasörünü Aç': 'Open Storage Folder',
    'Devam Ettir': 'Resume',
    'Disk (GB, yalnızca büyür)': 'Disk (GB, can only grow)',
    'Disk yalnızca büyütülebilir (en fazla 2048 GB).': 'The disk can only be enlarged (up to 2048 GB).',
    'Dosya': 'Files',
    'Dosya yok.': 'File not found.',
    'Duraklat': 'Pause',
    'Geri Dön': 'Back',
    'Geçersiz port yönlendirme: {} (örnek: 2222:22)': 'Invalid port forwarding: {} (example: 2222:22)',
    'Geçersiz seçim.': 'Invalid choice.',
    'Gönderilecek dosya/klasör yolu: ': 'Path of the file/folder to send: ',
    'Günlükler': 'Logs',
    'Güç': 'Power',
    'Kapat': 'Shut Down',
    'Kaydedilecek klasör: ': 'Folder to save to: ',
    'Kaynak Kullanımı': 'Resource Usage',
    'Klonla': 'Clone',
    'Klonun adı: ': 'Name of the clone: ',
    'Kurulum Dosyalarını Temizle': 'Clean Up Installation Files',
    'Linux içinde: sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared': 'Inside Linux: sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared',
    'Logo yok.': 'No logo found.',
    'Not': 'Note',
    'Numara (0: vazgeç): ': 'Number (0: cancel): ',
    'Paylaşım Klasörünü Aç': 'Open Shared Folder',
    'Paylaşımlı klasör (e/h)': 'Shared folder (y/n)',
    'Port yönlendirme (2222:22,8080:80 | yok: -)': 'Port forwarding (2222:22,8080:80 | none: -)',
    'Portlar 1024-65535 arasında olmalı.': 'Ports must be between 1024 and 65535.',
    'RAM en fazla {} GB, CPU en fazla {} olabilir.': 'RAM can be at most {} GB, CPU at most {}.',
    'RDP portu': 'RDP port',
    'Seçiminiz [Varsayılan: 1]: ': 'Your choice [Default: 1]: ',
    'Sil': 'Delete',
    'Sistem': 'System',
    'Sistem bulunamadı.': 'System not found.',
    'Sistem İçinden Nasıl Erişilir?': 'How to Access from Inside the System?',
    'Sistemden Dosya/Klasör Al': 'Receive File/Folder from System',
    'Sisteme Dosya/Klasör Gönder': 'Send File/Folder to System',
    'Tarayıcıda Aç': 'Open in Browser',
    'Tümünü Kapat': 'Shut Down All',
    'VNC portu': 'VNC port',
    'Web portu': 'Web port',
    "Windows içinde Dosya Gezgini'ne \\\\host.lan\\Data yazın.": 'Inside Windows, type \\\\host.lan\\Data into File Explorer.',
    'Yedek': 'Backup',
    'Yedek Al': 'Back Up',
    'Yedek dosyasının yolu (.tar) [Enter: yedekler klasöründen seç]: ': 'Path of the backup file (.tar) [Enter: pick from the backups folder]: ',
    'Yedekten Yükle': 'Restore from Backup',
    'Yedeğin kaydedileceği klasör [Enter: {}]: ': 'Folder to save the backup to [Enter: {}]: ',
    'Yeni Kur': 'Install New',
    'Yeniden Başlat': 'Restart',
    'Yetkisiz. Programın açtığı adresi kullanın.': 'Unauthorized. Use the address the program opened.',
    'Yine de yavaş modda (KVM olmadan) devam etmek ister misiniz? (e/h): ': 'Continue anyway in slow mode (without KVM)? (y/n): ',
    'Yükleme yarım kaldı.': 'Upload was incomplete.',
    "ZeroVM arayüzü: {}\nVeri klasörü: {}\nKapatmak için Ctrl+C veya arayüzdeki 'Çıkış' düğmesi.": "ZeroVM interface: {}\nData folder: {}\nTo quit, press Ctrl+C or use the 'Exit' button in the interface.",
    "ZeroVM'i ve her şeyi tamamen kaldırmak istediğinize emin misiniz? (EVET yazın): ": 'Are you sure you want to completely remove ZeroVM and everything? (type YES): ',
    'Zorla Kapat (veri kaybı olabilir)': 'Force Shut Down (may lose data)',
    "[!] 'pkexec' bulunamadı. İlk kurulumu terminalde zerovm.py ile yapın.": "[!] 'pkexec' not found. Do the first setup in a terminal with zerovm.py.",
    "[!] '{}' ve TÜM VERİLERİ ({} GB) silinecek. Emin misiniz? (e/h): ": "[!] '{}' and ALL ITS DATA ({} GB) will be deleted. Are you sure? (y/n): ",
    '[!] Atlandı (bulunamadı veya kısayol): {}': '[!] Skipped (not found or a shortcut): {}',
    '[!] Atlandı (hedefi içeriyor): {}': '[!] Skipped (contains the destination): {}',
    '[!] Bazı dosyalar silinemedi (izin sorunu olabilir).': '[!] Some files could not be deleted (may be a permission issue).',
    '[!] Bu Windows sürümünde RDP kapalı veya henüz aktif değil. Otomatik Web Tarayıcısına geçiliyor...': '[!] RDP is off or not yet active on this Windows version. Switching to the web browser automatically...',
    '[!] Bu ad mevcut bir sistemle çakışıyor. Farklı bir ad girin.': '[!] This name conflicts with an existing system. Enter a different name.',
    '[!] Bu adda bir anlık görüntü var.': '[!] A snapshot with this name already exists.',
    '[!] Bu dosya geçerli bir ZeroVM yedeği değil.': '[!] This file is not a valid ZeroVM backup.',
    '[!] Bu işlem için önce sistemi kapatın.': '[!] Shut the system down first for this operation.',
    '[!] Bu sistem zaten mevcut. Geri yüklemek için önce silin.': '[!] This system already exists. Delete it first to restore.',
    '[!] Bu sistem çalışıyor. Önce durdurun.': '[!] This system is running. Stop it first.',
    '[!] Desteklenmeyen işletim sistemi.': '[!] Unsupported operating system.',
    "[!] Docker Desktop bulunamadı. 'Ortamı Kur' düğmesine basın.": "[!] Docker Desktop not found. Press the 'Set up environment' button.",
    '[!] Docker Desktop kurulamadı.': '[!] Docker Desktop could not be installed.',
    '[!] Docker Desktop zamanında yanıt vermedi.': '[!] Docker Desktop did not respond in time.',
    "[!] Docker bulunamadı. 'Ortamı Kur' düğmesine basın.": "[!] Docker not found. Press the 'Set up environment' button.",
    "[!] Docker kurulu değil. 'Ortamı Kur' düğmesine basın.": "[!] Docker is not installed. Press the 'Set up environment' button.",
    '[!] Docker servisi başlatılamadı.': '[!] The Docker service could not be started.',
    '[!] Docker servisi başlatılamadı: {}': '[!] The Docker service could not be started: {}',
    '[!] Docker zamanında yanıt vermedi. Docker Desktop penceresini kontrol edip tekrar deneyin.': '[!] Docker did not respond in time. Check the Docker Desktop window and try again.',
    "[!] Docker çalışıyor ama erişim izni yok. 'Ortamı Kur'a basın; kurduysanız oturumu kapatıp açın.": "[!] Docker is running but you lack access permission. Press 'Set up environment'; if already installed, log out and back in.",
    "[!] Gentoo'da 'net-misc/freerdp' USE flag onayı gerektiriyor olabilir.": "[!] On Gentoo, 'net-misc/freerdp' may require USE flag approval.",
    '[!] Geçerli bir HTTP/HTTPS bağlantısı girmelisiniz.': '[!] You must enter a valid HTTP/HTTPS link.',
    '[!] Güncellenemedi.': '[!] Could not be updated.',
    '[!] Kayıt dosyası bozuk ({}). Yedeklendi: {}': '[!] The registry file is corrupt ({}). Backed up to: {}',
    '[!] Klasör açılamadı: {}': '[!] Folder could not be opened: {}',
    '[!] Klasör bulunamadı.': '[!] Folder not found.',
    "[!] Linux sisteminizde 'xfreerdp' veya 'remmina' kurulu değil. Otomatik Web Tarayıcısına geçiliyor...": "[!] Neither 'xfreerdp' nor 'remmina' is installed on your Linux system. Switching to the web browser automatically...",
    '[!] Logo klasörü silinemedi.': '[!] The logo folder could not be deleted.',
    "[!] NixOS algılandı. configuration.nix içine 'virtualisation.docker.enable = true;' ve 'pkgs.freerdp' ekleyin.": "[!] NixOS detected. Add 'virtualisation.docker.enable = true;' and 'pkgs.freerdp' to configuration.nix.",
    "[!] Otomatik Docker kurulumu başarısız oldu. Lütfen Docker Desktop'ı manuel yükleyin.": '[!] Automatic Docker installation failed. Please install Docker Desktop manually.',
    '[!] Sistem çalışmıyor. Önce başlatın.': '[!] The system is not running. Start it first.',
    '[!] Taşınamadı ({}): {}': '[!] Could not be moved ({}): {}',
    '[!] Taşınmadı (hedefte aynı ad var): {}': '[!] Not moved (same name exists at the destination): {}',
    '[!] WSL2 etkinleştirilemedi.': '[!] WSL2 could not be enabled.',
    '[!] Yalnızca kurulum TAMAMEN bittiyse silin. Canlı (live) sistemler bu dosyalar olmadan açılmaz.': '[!] Only delete if the installation has COMPLETELY finished. Live systems will not boot without these files.',
    '[!] Yedek almadan önce sistemi kapatın.': '[!] Shut the system down before backing up.',
    '[!] Yedek, sistemin kendi klasörüne kaydedilemez.': "[!] The backup cannot be saved inside the system's own folder.",
    '[!] Yedekteki ayar dosyası kullanılamıyor: {}': '[!] The settings file in the backup is unusable: {}',
    "[!] Yönetici izni reddedildi. Lütfen sağ tıklayıp 'Yönetici olarak çalıştır' deyin.": "[!] Administrator permission was denied. Please right-click and choose 'Run as administrator'.",
    '[!] {} başlatılamadı ({}). Otomatik Web Tarayıcısına geçiliyor...': '[!] {} could not be started ({}). Switching to the web browser automatically...',
    "[!] {}: otomatik kurulum yok. Docker'ı dağıtımınızın belgelerine göre kurun.": "[!] {}: no automatic installation. Install Docker following your distribution's documentation.",
    "[*] '{}' durumuna dönülüyor...": "[*] Returning to the '{}' state...",
    '[*] Ana Sistem : {} ({}) | Donanım: {} CPU, {} GB RAM': '[*] Host system: {} ({}) | Hardware: {} CPU, {} GB RAM',
    '[*] Anlık görüntü alınıyor ({} GB)...': '[*] Taking snapshot ({} GB)...',
    '[*] Docker Desktop başlatılıyor, hazır olması bekleniyor...': '[*] Starting Docker Desktop, waiting for it to be ready...',
    '[*] Docker Desktop başlatılıyor...': '[*] Starting Docker Desktop...',
    '[*] Docker bulunamadı. Winget üzerinden otomatik kuruluyor...': '[*] Docker not found. Installing automatically via Winget...',
    '[*] Docker servisi başlatılıyor...': '[*] Starting the Docker service...',
    '[*] Eski dosya düzeni tek klasöre taşınıyor: {}': '[*] Moving the old file layout into a single folder: {}',
    '[*] Kaldırma işlemi iptal edildi.': '[*] Uninstall cancelled.',
    '[*] Klonlanıyor ({} GB)...': '[*] Cloning ({} GB)...',
    '[*] Sanal makine başlatılıyor ({})': '[*] Starting virtual machine ({})',
    '[*] Veri Klasörü: {}': '[*] Data folder: {}',
    '[*] WSL2 etkinleştiriliyor (yönetici izni istenecek)...': '[*] Enabling WSL2 (administrator permission will be requested)...',
    '[*] WSL2 iç içe sanallaştırma (Nested Virtualization) yapılandırılıyor...': '[*] Configuring WSL2 nested virtualization...',
    '[*] Yedek alınıyor ({} GB, zaman alabilir): {}': '[*] Backing up ({} GB, may take a while): {}',
    '[*] Yedek açılıyor, bu işlem zaman alabilir...': '[*] Extracting the backup, this may take a while...',
    '[*] Yeni WSL2 ayarlarının aktif olması için WSL yeniden başlatılıyor...': '[*] Restarting WSL so the new WSL2 settings take effect...',
    '[*] ZeroVM kurulum ve yönetim işlemleri için Yönetici izni isteniyor...': '[*] Administrator permission is requested for ZeroVM setup and management operations...',
    '[*] {} üzerinde Docker kuruluyor...': '[*] Installing Docker on {}...',
    '[*] Çalışan tüm ZeroVM konteynerleri durduruluyor...': '[*] Stopping all running ZeroVM containers...',
    '[*] İmaj güncelleniyor: {}': '[*] Updating image: {}',
    '[+] Alındı: {}': '[+] Taken: {}',
    '[+] Anlık görüntü silindi: {}': '[+] Snapshot deleted: {}',
    '[+] Dil değiştirildi: Türkçe': '[+] Language changed: English',
    "[+] Docker Desktop kuruldu! Lütfen bilgisayarınızı yeniden başlatıp ZeroVM'i tekrar çalıştırın.": '[+] Docker Desktop installed! Please restart your computer and run ZeroVM again.',
    '[+] Docker hazır!': '[+] Docker is ready!',
    '[+] Docker servisi hazır!': '[+] Docker service is ready!',
    '[+] Geri dönüldü.': '[+] Reverted.',
    '[+] Geri yüklendi: {}': '[+] Restored: {}',
    '[+] Gönderildi: {}': '[+] Sent: {}',
    '[+] Güncel. Yeniden başlatınca kullanılır.': '[+] Up to date. It will be used after a restart.',
    '[+] Kaydedildi. Yeniden başlatınca uygulanır.': '[+] Saved. Applied after a restart.',
    '[+] Klon hazır: {}': '[+] Clone ready: {}',
    '[+] Kopyalandı: {}': '[+] Copied: {}',
    '[+] Taşıma tamamlandı.': '[+] Move completed.',
    '[+] Tüm sanal makineler güvenli şekilde durduruldu.': '[+] All virtual machines were shut down safely.',
    '[+] Windows WSL2 KVM Donanım Hızlandırması AKTİF!': '[+] Windows WSL2 KVM hardware acceleration is ACTIVE!',
    '[+] Yedek hazır.': '[+] Backup ready.',
    '[+] {} başarıyla silindi.': '[+] {} deleted successfully.',
    '[i] Anlık görüntü yok.': '[i] No snapshots.',
    "[i] Değiştirmek istemediğiniz alanda Enter'a basın.": '[i] Press Enter in any field you do not want to change.',
    '[i] Doğrudan indirilebilir .iso, .qcow2 veya .img bağlantısı girebilirsiniz.': '[i] You can enter a directly downloadable .iso, .qcow2 or .img link.',
    '[i] Hiç logo inmediyse internet bağlantısını kontrol edin.': '[i] If no logos downloaded, check your internet connection.',
    '[i] Klasör: {}': '[i] Folder: {}',
    '[i] NixOS için: environment.systemPackages = [ pkgs.freerdp ];': '[i] For NixOS: environment.systemPackages = [ pkgs.freerdp ];',
    '[i] Paylaşım klasörü boş. Önce sanal sistemin içinden dosyayı oraya kopyalayın.': '[i] The shared folder is empty. First copy the file into it from inside the virtual system.',
    '[i] Tarayıcıda ses almak için sağ üstteki: Settings -> Advanced -> Audio seçeneğini açın.': '[i] To get sound in the browser, enable: top right Settings -> Advanced -> Audio.',
    "[i] Varsayılan/mevcut değerleri kabul etmek için doğrudan Enter'a basın.\n": '[i] Press Enter to accept the default/current values.\n',
    '[i] Yerel VNC istemcisi bulunamadı. Otomatik Web Tarayıcısına geçiliyor...': '[i] No local VNC client found. Switching to the web browser automatically...',
    "[i] {} içinde ZeroVM'e ait olmayan dosyalar var; klasör korundu.": '[i] {} contains files that do not belong to ZeroVM; the folder was kept.',
    '[i] {} içinde yedek yok.': '[i] No backups in {}.',
    '[i] {} portu kullanılamıyor, {} kullanılacak.': '[i] Port {} is unavailable, {} will be used.',
    '[i] Çalışan ZeroVM sistemi yok.': '[i] No ZeroVM system is running.',
    'devam ettiriliyor': 'resuming',
    'duraklatılıyor': 'pausing',
    'güvenli şekilde kapatılıyor (2 dakikaya kadar sürebilir)': 'shutting down safely (can take up to 2 minutes)',
    'kapalı': 'off',
    'kayıt bir sözlük değil': 'the registry is not a dictionary',
    "macOS Terminal'de 'sudo -S mount_9p shared' çalıştırın, sonra Finder > Git > Bilgisayar.": 'macOS Terminal: run "sudo -S mount_9p shared", then Finder > Go > Computer.',
    'tanınmayan Docker imajı': 'unrecognized Docker image',
    'zorla kapatılıyor': 'forcing shutdown',
    '{} ({})\nDurum: {}\nDonanım: {} GB RAM, {} CPU, {} GB disk\nPortlar: web {}, RDP {}, VNC {}\nKullanılan alan: {} GB\nDizin: {}\n{}': '{} ({})\nStatus: {}\nHardware: {} GB RAM, {} CPU, {} GB disk\nPorts: web {}, RDP {}, VNC {}\nSpace used: {} GB\nDirectory: {}\n{}',
    '{} logo dosyası silinecek (arayüzde harf rozetine dönülür). Emin misiniz? (e/h): ': '{} logo files will be deleted (the UI returns to letter badges). Are you sure? (y/n): ',
    '{} ve sonrasında boş port bulunamadı.': 'No free port found from {} onward.',
    '{}: {} ile {} arasında olmalı.': '{}: must be between {} and {}.',
    'Önce sistemi kapatın.': 'Shut the system down first.',
    'Özel ISO': 'Custom ISO',
    'Özel kurulum için ad ve HTTP(S) bağlantısı gerekli.': 'A name and an HTTP(S) link are required for a custom installation.',
    'İmajı Güncelle': 'Update Image',
    'Kullanıcı: arch | Şifre: arch': 'User: arch | Password: arch',
    'Kullanıcı: root (Şifre yok)': 'User: root (no password)',
    'Kurulum elle yapılır; ekrandaki adımları izleyin': 'Installation is manual; follow the on-screen steps',
    'Kurulum için (I)nstall veya kabuk için (S)hell seçin': 'Choose (I)nstall to install or (S)hell for a shell',
    'vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone). İlk kurulumda WSL2 ile iOS imajı oluşturulur.': 'vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone). First setup creates the iOS image via WSL2.',
    'Katlanabilir iPhone Duo sanal cihazı (Ctrl+F ile katla/aç).': 'Foldable iPhone Duo virtual device (Ctrl+F to fold/unfold).',
    'vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone) ile iPadOS sanal makinesi.': 'iPadOS virtual machine via vphone-windows / vphone-linux (Vulkan GPU, qemu-vphone).',
    'mada-02/iOS-Emulator (qemu-ios, OpenGL). Klasik iPhone/iPod touch sanal makinesi.': 'mada-02/iOS-Emulator (qemu-ios, OpenGL). Classic iPhone/iPod touch virtual machine.',
    '  Backend           : {} (Yerel GPU/QEMU Penceresi)': '  Backend           : {} (Native GPU/QEMU Window)',
    '  Güvenli Mod       : {}': '  Safe Mode         : {}',
    'AÇIK': 'ON',
    '[i] iOS sanal makineleri tarayıcı yerine yerel GPU penceresinde (Vulkan/OpenGL) açılır.': '[i] iOS virtual machines open in a native GPU window (Vulkan/OpenGL) instead of a browser.',
    '[i] Duraklatma/Devam Ettirme yerel iOS VM için desteklenmiyor.': '[i] Pause/Resume is not supported for native iOS VMs.',
    '[i] İmaj güncellemesi yalnızca Docker tabanlı sistemler içindir.': '[i] Image update is only for Docker-based systems.',
    '[*] {} indiriliyor: {}': '[*] Downloading {}: {}',
    '[+] {} kurulumu tamamlandı.': '[+] {} installation completed.',
    '[!] {} indirilemedi: {}': '[!] Failed to download {}: {}',
    '[i] {} içinde Disk.img bulunamadı. Kurulum sihirbazı açılıyor...': '[i] Disk.img not found in {}. Opening setup wizard...',
    '[i] Sihirbazda telefonu oluşturduktan (veya .zip içe aktardıktan) sonra ZeroVM üzerinden tekrar Başlatın.': '[i] After creating (or importing .zip) the phone in the wizard, click Start again in ZeroVM.',
    '[+] {} yerel pencerede başlatıldı (PID: {}).': '[+] {} started in native window (PID: {}).',
    "GRUB'da 'Advanced options -> No Hardware Acceleration' seçin (veya 'e' ile linux satırına 'nomodeset HWACCEL=0' ekleyin)": "In GRUB, select 'Advanced options -> No Hardware Acceleration' (or press 'e' and append 'nomodeset HWACCEL=0' to the linux line)",
    "GRUB'da 'Advanced options -> No Hardware Acceleration / VESA' seçin (veya 'e' ile linux satırına 'nomodeset' ekleyin)": "In GRUB, select 'Advanced options -> No Hardware Acceleration / VESA' (or press 'e' and append 'nomodeset' to the linux line)",
    'Android root terminalinde: su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"': 'Inside Android root terminal: su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"',
    '[*] {} ISO indiriliyor: {}': '[*] Downloading {} ISO: {}',
    '[i] /dev/kvm Docker içinde erişilemiyor, KVM=N ile yeniden deneniyor...': '[i] /dev/kvm is not accessible inside Docker, retrying with KVM=N...',
    '[*] İndiriliyor: {} / {} MB (%{})': '[*] Downloading: {} / {} MB ({}%)',
    '[*] İndiriliyor: {} MB': '[*] Downloading: {} MB',
    '[+] ISO hazır: {} ({} MB)': '[+] ISO ready: {} ({} MB)',
    '[!] İndirme başarısız ({}): {}': '[!] Download failed ({}): {}',
    '\n[!] Android ISO indirilemedi. İnternet bağlantınızı kontrol edip tekrar deneyin.': '\n[!] Could not download the Android ISO. Check your internet connection and try again.',
    'HTML sayfası döndü (doğrudan ISO değil)': 'Received an HTML page (not a direct ISO)',
    'Geçersiz veya eksik ISO dosyası': 'Invalid or incomplete ISO file',
    '[*] WSL2 ({}) KVM + QEMU başlatılıyor...': '[*] Starting WSL2 ({}) KVM + QEMU...',
    '[*] WSL2 içine QEMU / noVNC paketleri kuruluyor (ilk seferde bir kez)...': '[*] Installing QEMU / noVNC packages in WSL2 (one-time setup)...',
    '[*] İlk kurulum: gerekli program ve bağımlılıklar kontrol ediliyor...': '[*] First-time setup: checking required programs and dependencies...',
    '[*] WSL2 Ubuntu-22.04 dağıtımı bulunamadı, kuruluyor...': '[*] WSL2 Ubuntu-22.04 distro not found, installing...',
    '[+] İlk kurulum tamamlandı. Bir sonraki açılışta tekrar sorulmayacak.': '[+] First-time setup complete. You will not be asked again on future launches.',
    '[!] WSL2 etkinleştirildi. Lütfen bilgisayarı yeniden başlatıp ZeroVM\'i tekrar çalıştırın.': '[!] WSL2 enabled. Please restart your computer and run ZeroVM again.',
    'Akıcı': 'Smooth',
    'Yavaş (KVM kapalı / düşük kaynak)': 'Slow (KVM off / low resources)',
    'Kısıtlı (16 GB+ RAM & Vulkan GPU önerilir)': 'Limited (16 GB+ RAM & Vulkan GPU recommended)',
    '[i] Duraklatma/Devam Ettirme WSL2 KVM VM için desteklenmiyor.': '[i] Pause/Resume is not supported for WSL2 KVM VMs.',
    '[*] Docker Desktop indiriliyor: {}': '[*] Downloading Docker Desktop: {}',
    '[*] Tek yönetici onayı ile WSL2 / Docker kurulumu yapılıyor...': '[*] Running WSL2 / Docker setup with a single administrator prompt...',
    '[+] Tüm bileşenler kuruldu! Etkinleşmesi için bilgisayarı şimdi BİR KEZ yeniden başlatın.': '[+] All components installed! Please restart your computer ONCE now for changes to take effect.',
    '[*] Önceki kurulum devam ettiriliyor...': '[*] Resuming previous setup...',
    'QEMU Donanım Türleri': 'QEMU Hardware Types',
    'Varsayılan': 'Default',
    'Disk Denetleyici': 'Disk Controller',
    'Ekran Kartı (VGA)': 'Graphics (VGA)',
    'Ağ Kartı (NIC)': 'Network Adapter (NIC)',
    'Önyükleme (Boot)': 'Boot Mode',
    'Makine / Yonga Seti': 'Machine / Chipset',
    'CPU Türü': 'CPU Type',
    'USB Denetleyici': 'USB Controller',
    'Ses Kartı': 'Sound Card',
    'Ek QEMU Argümanları': 'Extra QEMU Arguments',
    'Geçersiz {} değeri: {} (izin verilen: {})': 'Invalid {} value: {} (allowed: {})',
    'QEMU Donanım': 'QEMU Hardware',
    "[!] macOS üzerinde Docker bulunamadı. Homebrew ile 'brew install --cask docker' çalıştırın veya Docker Desktop kurun.": "[!] Docker not found on macOS. Run 'brew install --cask docker' with Homebrew or install Docker Desktop.",
    '[*] Homebrew üzerinden Docker Desktop kuruluyor...': '[*] Installing Docker Desktop via Homebrew...',
    'macOS Ekran Paylaşımı (VNC)': 'macOS Screen Sharing (VNC)',
    'Windows App / RDP İstemcisi': 'Windows App / RDP Client',
    '[+] macOS Hypervisor.framework (HVF) AKTİF!': '[+] macOS Hypervisor.framework (HVF) ACTIVE!',
    '[*] Homebrew üzerinden QEMU kuruluyor...': '[*] Installing QEMU via Homebrew...',
    '[*] Docker Desktop (.dmg) indiriliyor: {}': '[*] Downloading Docker Desktop (.dmg): {}',
    '[*] Docker Desktop kuruluyor...': '[*] Installing Docker Desktop...',
    '[!] Docker Desktop .dmg kurulumu başarısız oldu.': '[!] Docker Desktop .dmg installation failed.',
    '[*] Homebrew kuruluyor...': '[*] Installing Homebrew...',
    '[i] Intel Mac üzerinde Homebrew kurulumu atlandı veya desteklenmiyor; doğrudan Docker.dmg ile devam ediliyor.': '[i] Homebrew installation skipped or unsupported on Intel Mac; continuing directly with Docker.dmg.',
    '[*] Tüm macOS bağımlılıkları kuruluyor (Homebrew, Docker, QEMU, FreeRDP)...': '[*] Installing all macOS dependencies (Homebrew, Docker, QEMU, FreeRDP)...',
    '[i] Çapraz mimari emülasyonu ({} -> {}): KVM devre dışı, TCG ile yavaş modda çalışacak.': '[i] Cross-architecture emulation ({} -> {}): KVM disabled, running in slow TCG mode.',
    '[!] UYARI: Çapraz mimari emülasyonu ({} -> {}) KVM olmadan TCG ile çalışır ve belirgin şekilde YAVAŞ olacaktır.': '[!] WARNING: Cross-architecture emulation ({} -> {}) runs via TCG without KVM and will be noticeably SLOW.',
    '  Ağ Erişimi        : Yerel Ağ (0.0.0.0) -> http://{}:{}': '  Network Access    : Local Network (0.0.0.0) -> http://{}:{}',
    '  Ağ Erişimi        : Yalnızca Localhost (127.0.0.1)': '  Network Access    : Localhost Only (127.0.0.1)',
    '[+] Güvenlik duvarı portları açıldı (Yerel Ağ): {}': '[+] Firewall ports opened (LAN): {}',
    '[i] Güvenlik duvarı portları açılamadı (yönetici izni gerekebilir): {}': '[i] Could not open firewall ports (admin permission may be required): {}',
    '\n--- Ağ Erişimi Seçin ---': '\n--- Select Network Access ---',
    '  [1] Yalnızca Bu Bilgisayar (Localhost - 127.0.0.1)': '  [1] This Computer Only (Localhost - 127.0.0.1)',
    '  [2] Yerel Ağda Aç (LAN - Aynı modeme bağlı herkes erişebilir)': '  [2] Open on Local Network (LAN - anyone on the same router can access)',
    '[*] Kaldığı yerden devam ediliyor ({} MB)...': '[*] Resuming download from {} MB...',
    '[!] İndirme eksik kaldı ({} / {} bayt), parça korundu.': '[!] Download incomplete ({} / {} bytes), partial file kept.',
    '[!] İndirilen dosya doğrulamadan geçemedi: {}': '[!] Downloaded file failed verification: {}',
    '[*] Mevcut konteyner kaldığı yerden devam ettiriliyor...': '[*] Resuming existing container...',
    '[i] Docker Desktop yanıt vermiyor, yeniden başlatılıyor...': '[i] Docker Desktop is not responding, restarting it...',
    '[i] Bu sistem arm64 mimarisi için; x86_64 üzerinde Docker binfmt/QEMU emülasyonu gerekir.': '[i] This system is for arm64; Docker binfmt/QEMU emulation is required on x86_64.',
    '  Mimari            : {}': '  Architecture      : {}',
    '  -> İşlemci ([1] x86, [2] ARM) [Varsayılan: {}]: ': '  -> Processor ([1] x86, [2] ARM) [Default: {}]: ',
    '  -> Bit ([1] 32-bit, [2] 64-bit) [Varsayılan: 2]: ': '  -> Bits ([1] 32-bit, [2] 64-bit) [Default: 2]: ',
    '  [3] Linux (x86 ve ARM, 32/64-bit)': '  [3] Linux (x86 and ARM, 32/64-bit)',
    '  [4] BSD (FreeBSD, OpenBSD, NetBSD)': '  [4] BSD (FreeBSD, OpenBSD, NetBSD)',
    '\n[i] Bu seçimde kurulabilecek sistem yok.': '\n[i] No installable system for this selection.',
    'Linux & BSD (ARM64)': 'Linux & BSD (ARM64)',
    'Windows 11 (ARM64)': 'Windows 11 (ARM64)',
    'Akıcı (yerel ARM64 KVM)': 'Smooth (native ARM64 KVM)',
    'Yavaş (TCG çapraz emülasyon / KVM kapalı)': 'Slow (TCG cross-emulation / KVM off)',
    '  2. İndirilen Docker imajları (dockurr/*, qemux/*)': '  2. Downloaded Docker images (dockurr/*, qemux/*)',
    'Web Arayüzünü Başlat (GUI)': 'Start Web Interface (GUI)',
    '\n--- Web Arayüzü (GUI) Erişim Modu ---': '\n--- Web Interface (GUI) Access Mode ---',
    '  [1] Yalnızca Bu Bilgisayar (Localhost - 127.0.0.1 / SSH Tüneli)': '  [1] This Computer Only (Localhost - 127.0.0.1 / SSH Tunnel)',
    '  [2] Yerel Ağ / Başka Ağdan Erişim (0.0.0.0 - LAN)': '  [2] Local / External Network Access (0.0.0.0 - LAN)',
    'Seçiminiz [Varsayılan: {}]: ': 'Your choice [Default: {}]: ',
    '  -> Web Arayüzü Portu [Varsayılan: {}]: ': '  -> Web Interface Port [Default: {}]: ',
    '[*] Web arayüzü başlatılıyor (durdurmak için Ctrl+C)...': '[*] Starting web interface (press Ctrl+C to stop)...',
    '\n[*] Web arayüzü durduruldu.': '\n[*] Web interface stopped.',
    '[!] zerovm_gui.py bulunamadı.': '[!] zerovm_gui.py not found.',
    '[i] Kayıtlı web token bulunamadı. Başlatmak için: zerovm --web --lan': '[i] No saved web token found. To start: zerovm --web --lan',
    'Web Arayüzü Adresi (URL)': 'Web Interface Address (URL)',
    '[i] macOS HVF veya QEMU bulunamadı; Docker emülatör moduna düşülüyor.': '[i] macOS HVF or QEMU not found; falling back to Docker emulator mode.',
    '[i] Kurulu disk yok; kurulum için Docker kullanılıyor.': '[i] No installed disk; using Docker for installation.',
    '[i] noVNC/websockify yok; yerel VNC (Screen Sharing) kullanılacak.': '[i] noVNC/websockify missing; native VNC (Screen Sharing) will be used.',
    '    Kurulum: brew install novnc websockify': '    Install: brew install novnc websockify',
    '[!] QEMU VNC kapamadı. Son log satırları:': '[!] QEMU did not open VNC. Last log lines:',
    '[i] macOS VM emülatör modunda çalışıyor (Docker /dev/kvm yok); bu host üzerinde beklenen yavaşlık.': '[i] The macOS VM runs in emulator mode (no /dev/kvm in Docker); slowness is expected on this host.',
    '[i] Homebrew kurulamadı; doğrudan Docker.dmg ile devam ediliyor.': '[i] Homebrew could not be installed; continuing with Docker.dmg.',
    '[i] Duraklatma/Devam Ettirme Termux QEMU için desteklenmiyor.': '[i] Pause/Resume is not supported for Termux QEMU.',
    '[i] QEMU argümanları çıkarılamadı; Docker moduna düşülüyor.': '[i] Could not extract QEMU arguments; falling back to Docker mode.',
    '\n[+] {} HVF ile başlatıldı (PID {}).': '\n[+] {} started with HVF (PID {}).',
    '[*] Sistem servisi ve /usr/local/bin dosyaları için yönetici izni isteniyor...': '[*] Requesting administrator permission for the system service and /usr/local/bin files...',
    '[i] Sistem genelindeki kurulum dosyalarını kaldırmak için: sudo rm -rf /usr/local/bin/zerovm /usr/local/bin/zerovm-web /etc/zerovm /etc/systemd/system/zerovm-web.service {}': '[i] To remove system-wide files: sudo rm -rf /usr/local/bin/zerovm /usr/local/bin/zerovm-web /etc/zerovm /etc/systemd/system/zerovm-web.service {}',
    '{} ({})\nDurum: {}\nDonanım: {} GB RAM, {} CPU, {} GB disk\n{}: {}\nPortlar: web {}, RDP {}, VNC {}\nKullanılan alan: {} GB\nDizin: {}\n{}': '{} ({})\nStatus: {}\nHardware: {} GB RAM, {} CPU, {} GB disk\n{}: {}\nPorts: web {}, RDP {}, VNC {}\nSpace used: {} GB\nDirectory: {}\n{}',
    '[!] Sanal makine hazır olamadı. Log: {}': '[!] The virtual machine did not become ready. Log: {}',
    '  Web: {}': '  Web: {}',
    '[!] {} bulunamadı. Termux için: pkg install qemu-system-x86-64-headless qemu-system-aarch64-headless qemu-utils': '[!] {} not found. On Termux: pkg install qemu-system-x86-64-headless qemu-system-aarch64-headless qemu-utils',
    '[i] VNC adresi: 127.0.0.1:{}': '[i] VNC address: 127.0.0.1:{}',
    '[!] QEMU başlatılamadı: {}': '[!] QEMU could not be started: {}',
    '[!] .wslconfig güncellenemedi: {}': '[!] Could not update .wslconfig: {}',
    '[!] Docker otomatik başlatma ayarlanamadı: {}': '[!] Could not set Docker autostart: {}',
    '[!] Docker oturum açılışı ayarlanamadı: {}': '[!] Could not set Docker to start at login: {}',
    '[i] KVM kapalı: sanal makineler emülatör modunda çalışır (yavaş). BIOS/UEFI VT-x/AMD-V, WSL2 nested virtualization ve Docker Desktop yeniden başlatma gerekebilir.': '[i] KVM is off: virtual machines run in emulator mode (slow). Check BIOS/UEFI VT-x/AMD-V, WSL2 nested virtualization and restart Docker Desktop.',
    '  [i] Seçenekler için Enter = mevcut/varsayılan, "-" = otomatik': '  [i] Enter = current/default, "-" = auto',
    '  [2] Windows (Windows 11/10/8.1/7/Vista/XP/Server + Windows 11/10 ARM64)': '  [2] Windows (Windows 11/10/8.1/7/Vista/XP/Server + Windows 11/10 ARM64)',
    '  [6] iOS (vphone-windows / qemu-ios - Gerçek iOS VM)': '  [6] iOS (vphone-windows / qemu-ios - real iOS VM)',
    "  [7] Özel ISO URL'si ile Kur": '  [7] Install from a Custom ISO URL',
    '  [1] Türkçe\n  [2] English\n  [0] Geri / Back': '  [1] Türkçe\n  [2] English\n  [0] Geri / Back',
    '[*] .wslconfig içine nestedVirtualization=true eklendi; WSL yeniden başlatılıyor...': '[*] Added nestedVirtualization=true to .wslconfig; restarting WSL...',
    '[+] macOS Hypervisor.framework (HVF) AKTİF! kurulu sistemler için yerel QEMU yolunu kullanacak.': '[+] macOS Hypervisor.framework (HVF) ACTIVE! Installed systems will use native QEMU.',
    '[i] Docker Desktop /dev/kvm sunmuyor; macOS kurulumu yavaş olabilir, sonraki başlatmalarda HVF kullanılır.': '[i] Docker Desktop has no /dev/kvm; macOS installation may be slow, later starts use HVF.',
    'RAM (GB)': 'RAM (GB)',
    '=== ZeroVM Karşılama ve İlk Kurulum ===': '=== ZeroVM Welcome & First-Time Setup ===',
    '[1] Sistem Özellikleri': '[1] System Specifications',
    '[2] Gerekli Programlar ve Bağımlılıklar': '[2] Required Programs & Dependencies',
    '[3] Akıcı Çalışacak Sanal Makineler': '[3] Smoothly Supported Virtual Machines',
    '[*] Termux için QEMU paketleri kuruluyor...': '[*] Installing QEMU packages for Termux...',
    '[+] Termux KVM hızlandırması AKTİF!': '[+] Termux KVM acceleration ACTIVE!',
    '[i] Termux TCG modunda çalışacak (root + /dev/kvm varsa hızlanır).': '[i] Termux will run in TCG mode (faster with root + /dev/kvm).',
    '[*] Homebrew üzerinden QEMU / noVNC / websockify kuruluyor...': '[*] Installing QEMU / noVNC / websockify via Homebrew...',
    '\nPlatform Seçiminiz (0-7): ': '\nPlatform choice (0-7): ',
    '[4] Kurulum Konumu': '[4] Installation Directory',
    '[+] Ortam hazır.': '[+] Environment ready.',
    '\n[i] Henüz kurulu bir işletim sistemi yok.': '\n[i] No operating system is installed yet.',
    'Ek QEMU Argümanları (yok: -)': 'Extra QEMU arguments (none: -)',
    '  -> QEMU Donanım Türlerini Özelleştir (e/h) [Varsayılan: h]: ': '  -> Customize QEMU hardware types (y/n) [Default: n]: ',
    'ZeroVM veri klasörü [Varsayılan: {}]: ': 'ZeroVM data folder [Default: {}]: ',
    'Bilgisayar şimdi yeniden başlatılsın mı? (e/h): ': 'Restart the computer now? (y/n): ',
    'Eksik (✗) bağımlılıklar kurulup devam edilsin mi? (E/h): ': 'Install missing (✗) dependencies and continue? (Y/n): ',
    '    2. sudo etc-update': '    2. sudo etc-update',
    '[+] Termux kurulumu tamamlandı.': '[+] Termux setup completed.',
    "[!] Root/sudo yetkisi gerekli. Headless sunucuda 'sudo ./install.sh' veya 'sudo zerovm --setup' çalıştırın.": "[!] Root/sudo required. On a headless server run 'sudo ./install.sh' or 'sudo zerovm --setup'.",
    '[i] {} klasöründeki diğer dosyalara dokunulmadı.': '[i] Other files in {} were left untouched.',
    '[!] Silinemedi: {}': '[!] Could not delete: {}',
    '[*] Siliniyor: {}': '[*] Deleting: {}',
    '[i] {} içinde size ait dosyalar var; yalnızca ZeroVM sistemleri siliniyor.': '[i] {} contains your own files; only ZeroVM systems are being deleted.',
    'Hedef klasör boş değil: {}': 'The target folder is not empty: {}',
    '[!] LAN web ekranı parolasızdır; yalnızca güvendiğiniz ağda kullanın.': '[!] The LAN web screen has no password; use it only on a network you trust.',
    '[!] websockify/noVNC yok: LAN erişimi açılamadı, VNC yalnızca localhost.': '[!] websockify/noVNC missing: no LAN access, VNC is localhost only.',
    '\n[!] Beklenmeyen hata: {}': '\n[!] Unexpected error: {}',
    '[!] UYARI: Panel ağa şifresiz HTTP ile açık. --ssl-cert / --ssl-key kullanın veya SSH tüneli açın.': '[!] WARNING: The dashboard is exposed over unencrypted HTTP. Use --ssl-cert / --ssl-key or an SSH tunnel.',
    '[*] TTY modu: 32-bit ARM konsolu başlatılıyor (çıkmak için Ctrl+A ardından X)...': '[*] TTY mode: starting the 32-bit ARM console (Ctrl+A then X to quit)...',
    '[*] GUI terminal bulunamadı; TTY konsolunda başlatılıyor (çıkmak için Ctrl+A ardından X)...': '[*] No GUI terminal found; starting in the TTY console (Ctrl+A then X to quit)...',
    '[!] İşlem başarısız.': '[!] Operation failed.',
    'AKTİF': 'ACTIVE',
    'KAPALI': 'OFF',
    'KVM (Root Hızlandırma)': 'KVM (root acceleration)',
    'TCG (Çok Çekirdek)': 'TCG (multi-core)',
    '[+] {} Termux QEMU ile başlatıldı ({}).': '[+] {} started with Termux QEMU ({}).',
    'Silinsin mi? (e/h): ': 'Delete them? (y/n): ',
    '[+] Silindi: {}': '[+] Deleted: {}',
    '[*] Sistem gereksinimleri kontrol ediliyor (Docker, QEMU{})...': '[*] Checking system requirements (Docker, QEMU{})...',
    '[i] Silinecek logo yok.': '[i] No logos to delete.',
    '[+] Logolar silindi.': '[+] Logos deleted.',
    '\n[i] Kurulu sistem yok.': '\n[i] No installed system.',
    '[!] Hata: {}': '[!] Error: {}',
    '[*] Logolar indiriliyor...': '[*] Downloading logos...',
    '[+] {} logo indirildi.': '[+] {} logos downloaded.',
    '[+] {} logo silindi.': '[+] {} logos deleted.',
    'Yok.': 'Not found.',
}


QEMU_HW_FIELDS = (
    ("disk_type", "Disk Denetleyici", ("", "virtio", "scsi", "ide", "sata", "nvme", "usb")),
    ("vga", "Ekran Kartı (VGA)", ("", "virtio", "vmware", "std", "qxl", "cirrus", "none")),
    ("net_type", "Ağ Kartı (NIC)", ("", "virtio", "e1000", "e1000e", "rtl8139", "vmxnet3")),
    ("boot_mode", "Önyükleme (Boot)", ("", "uefi", "legacy", "windows", "windows_legacy")),
    ("machine_type", "Makine / Yonga Seti", ("", "q35", "pc", "virt")),
    ("cpu_type", "CPU Türü", ("", "host", "qemu64", "max", "kvm64", "cortex-a72", "cortex-a57", "neoverse-n1")),
    ("usb_type", "USB Denetleyici", ("", "qemu-xhci", "usb-ehci", "piix3-usb-uhci")),
    ("audio_type", "Ses Kartı", ("", "intel-hda", "ac97", "es1370", "none")),
)
_QEMU_HW_MAP = {k: (lbl, opts) for k, lbl, opts in QEMU_HW_FIELDS}


def normalize_qemu_hw_value(key, val):
    v = ("" if val is None else str(val)).strip().lower()
    if v in ("auto", "default", "varsayılan", "-"):
        v = ""
    if key == "boot_mode" and v == "bios":
        v = "legacy"
    if key in _QEMU_HW_MAP:
        lbl, opts = _QEMU_HW_MAP[key]
        if v not in opts:
            raise ValueError(tr('Geçersiz {} değeri: {} (izin verilen: {})').format(
                tr(lbl), v, ", ".join(o or "auto" for o in opts)))
    return v


def format_qemu_hw_summary(cfg, item=None):
    parts = []
    for k, lbl, _ in QEMU_HW_FIELDS:
        val = cfg.get(k) or (item.get(k, "") if item else "")
        if val:
            parts.append(f"{tr(lbl)}: {val}")
    if cfg.get("qemu_args"):
        parts.append(f"Args: {cfg['qemu_args']}")
    return " | ".join(parts) if parts else tr('Varsayılan')


def build_wsl_qemu_hw_args(cfg, item, disk_wsl, iso_path, wsl_shared):
    """WSL'de root kabuğunda çalışacağı için her değer doğrulanır veya tırnaklanır."""
    def hw(key, default):
        return normalize_qemu_hw_value(key, cfg.get(key) or item.get(key) or default) or default

    disk_type = hw("disk_type", "virtio")
    vga = hw("vga", "vmware")
    net_type = hw("net_type", "virtio")
    boot_mode = hw("boot_mode", "")
    machine_type = hw("machine_type", "q35")
    cpu_type = hw("cpu_type", "host")
    usb_type = hw("usb_type", "qemu-xhci")
    audio_type = hw("audio_type", "")
    extra_args = shlex.join(shlex.split(cfg.get("qemu_args") or ""))

    def drive(options):
        path = disk_wsl.replace(",", ",,")
        return "-drive " + shlex.quote(f"file={path},{options},format=qcow2")

    if disk_type == "scsi":
        drive_arg = f"-device virtio-scsi-pci,id=scsi0 {drive('if=none,id=hd0')} -device scsi-hd,drive=hd0,bus=scsi0.0"
    elif disk_type == "sata":
        drive_arg = f"-device ahci,id=ahci0 {drive('if=none,id=hd0')} -device ide-hd,drive=hd0,bus=ahci0.0"
    elif disk_type == "nvme":
        drive_arg = f"{drive('if=none,id=hd0')} -device nvme,serial=zerovm0,drive=hd0"
    elif disk_type == "usb":
        drive_arg = f"{drive('if=none,id=hd0')} -device usb-storage,drive=hd0"
    elif disk_type == "ide":
        drive_arg = drive("if=ide")
    else:
        drive_arg = drive("if=virtio")

    nic_dev = "virtio-net-pci" if net_type == "virtio" else net_type
    cdrom_arg = f"-cdrom {shlex.quote(_win_to_wsl_path(iso_path))}" if iso_path else ""
    shared_arg = ""
    if cfg.get("shared", True):
        fsdev = f"local,id=fsdev0,path={wsl_shared.replace(',', ',,')},security_model=none"
        shared_arg = f"-fsdev {shlex.quote(fsdev)} -device virtio-9p-pci,fsdev=fsdev0,mount_tag=shared"
    audio_arg = {"intel-hda": "-device ich9-intel-hda -device hda-duplex",
                 "ac97": "-device AC97", "es1370": "-device ES1370"}.get(audio_type, "")
    boot_arg = ""
    if boot_mode == "uefi":
        boot_arg = "$(test -f /usr/share/OVMF/OVMF_CODE.fd && echo '-bios /usr/share/OVMF/OVMF_CODE.fd')"

    return (
        f"-cpu {cpu_type} -machine {machine_type} "
        f"-smp {int(cfg['cpu_cores'])} -m {int(cfg['ram_gb'])}G -vga {vga} "
        f"{boot_arg} {drive_arg} {cdrom_arg} "
        f"-device {usb_type} -device usb-tablet "
        f"-netdev user,id=net0 -device {nic_dev},netdev=net0 "
        f"{audio_arg} {shared_arg} {extra_args}"
    ).strip()


def gpu3d_status(item, cfg=None):
    """3D (virtio-gpu + virgl) bu sistemde açılabilir mi: (olur_mu, neden)."""
    if not sys.platform.startswith("linux") or is_android_host():
        return False, tr('3D hızlandırma yalnızca Linux bilgisayarda çalışır (Windows ve macOS ana makinede desteklenmiyor).')
    if item.get("family") not in ("linux", "android", "custom"):
        return False, tr('Bu misafir sistemin 3D sürücüsü yok; yalnızca Linux ve Android desteklenir.')
    if get_vm_arch(item, cfg) != "x86_64" or get_host_arch() != "x86_64":
        return False, tr('3D hızlandırma yalnızca x86_64 sistemlerde desteklenir.')
    if not glob.glob("/dev/dri/renderD*"):
        return False, tr('Ekran kartı bulunamadı (/dev/dri/renderD*). Intel veya AMD ekran kartı gerekir.')
    return True, ""


PCI_ROOT = "/sys/bus/pci/devices"
VFIO_ROOT = "/dev/vfio"


def _pci_read(addr, name):
    try:
        with open(os.path.join(PCI_ROOT, addr, name), "r", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _pci_link(addr, name):
    path = os.path.join(PCI_ROOT, addr, name)
    return os.path.basename(os.path.realpath(path)) if os.path.exists(path) else ""


def list_gpus():
    """Ana makinedeki ekran kartları (PCI sınıfı 0x03)."""
    if not sys.platform.startswith("linux") or is_android_host():
        return []
    try:
        addrs = sorted(os.listdir(PCI_ROOT))
    except OSError:
        return []
    vendors = {"0x10de": "NVIDIA", "0x1002": "AMD", "0x8086": "Intel"}
    gpus = []
    for addr in addrs:
        if not _pci_read(addr, "class").startswith("0x03"):
            continue
        vendor, device = _pci_read(addr, "vendor"), _pci_read(addr, "device")
        driver = _pci_link(addr, "driver")
        label = f"{vendors.get(vendor, vendor)} {device} @ {addr} ({driver or '-'})"
        if _pci_read(addr, "boot_vga") == "1":
            label += " [host ekranı / host display]"
        gpus.append({"addr": addr, "label": label})
    return gpus


def vfio_devices(addr):
    """Kartla aynı IOMMU grubundaki (ses vb.) aktarılacak aygıtlar; köprüler hariç."""
    group = _pci_link(addr, "iommu_group")
    if not group:
        return "", []
    return group, [a for a in sorted(os.listdir(PCI_ROOT))
                   if _pci_link(a, "iommu_group") == group and not _pci_read(a, "class").startswith("0x06")]


def gpu_passthrough_status(item, cfg, addr):
    """Seçilen kart bu sisteme aktarılabilir mi: (olur_mu, neden)."""
    if not sys.platform.startswith("linux") or is_android_host():
        return False, tr('GPU passthrough yalnızca Linux bilgisayarda yapılabilir (Windows ve macOS ana makinede desteklenmiyor).')
    if item.get("family") == "ios" or get_vm_arch(item, cfg) != "x86_64":
        return False, tr('Bu sistem türünde GPU passthrough desteklenmiyor (yalnızca x86_64 QEMU sistemleri).')
    if not addr:
        return True, ""
    if addr not in [g["addr"] for g in list_gpus()]:
        return False, tr('Seçilen ekran kartı bulunamadı.')
    group, devices = vfio_devices(addr)
    if not group:
        return False, tr("IOMMU kapalı. BIOS'tan VT-d / AMD-Vi açın ve çekirdeğe intel_iommu=on veya amd_iommu=on ekleyin.")
    unbound = [a for a in devices if _pci_link(a, "driver") != "vfio-pci"]
    if unbound:
        return False, tr('Şu aygıtlar vfio-pci sürücüsüne bağlı değil: {}').format(", ".join(unbound))
    if not os.access(os.path.join(VFIO_ROOT, group), os.R_OK | os.W_OK):
        return False, tr("/dev/vfio/{} için erişim izni yok. ZeroVM'i yetkili kullanıcıyla çalıştırın veya izin verin.").format(group)
    return True, ""


def passthrough_qemu_args(addr):
    args = []
    for dev in vfio_devices(addr)[1]:
        args.extend(["-device", f"vfio-pci,host={dev}"])
    return args


def macos_gpu_note(item, addr):
    """macOS misafirde sürücüsü sınırlı kartlar için uyarı; sorun yoksa boş."""
    if item.get("family") == "macos" and addr and _pci_read(addr, "vendor") != "0x1002":
        return tr('macOS misafirde yalnızca desteklenen AMD kartlar güvenilir çalışır; bu kart sistemde görünse de hızlandırma vermeyebilir.')
    return ""


def docker_osx_gpu_label(docker, name):
    """Docker-OSX konteyneri oluşturulurken bağlanan kartın adresi (yoksa boş)."""
    res = subprocess.run(docker + ["inspect", "--format", '{{index .Config.Labels "zerovm.gpu"}}', name],
                         capture_output=True, text=True)
    value = res.stdout.strip() if res.returncode == 0 else ""
    return "" if value == "<no value>" else value


def docker_osx_gpu_command(docker, image):
    """İmajın asıl komutunu, önce /dev/vfio izinlerini açacak şekilde sarar.
    Docker-OSX QEMU'yu root olmayan kullanıcıyla çalıştırır. Hata olursa None."""
    inspect = docker + ["image", "inspect", "--format",
                        "{{json .Config.Entrypoint}}\n{{json .Config.Cmd}}", image]
    res = subprocess.run(inspect, capture_output=True, text=True)
    if res.returncode != 0:
        if subprocess.run(docker + ["pull", image]).returncode != 0:
            return None
        res = subprocess.run(inspect, capture_output=True, text=True)
    try:
        entry, cmd = (json.loads(line) or [] for line in res.stdout.strip().splitlines())
    except ValueError:
        return None
    if not entry and not cmd:
        return None
    return ["-c", 'sudo chmod 666 /dev/vfio/* && exec "$@"', "zerovm", *entry, *cmd]


def build_docker_qemu_args(cfg, item):
    args = []
    machine_type = cfg.get("machine_type") or ""
    if machine_type:
        args.extend(["-machine", machine_type])
    cpu_type = cfg.get("cpu_type") or ""
    if cpu_type == "host" and not arch_native(get_vm_arch(item, cfg), get_host_arch()):
        cpu_type = "max"
    if cpu_type:
        args.extend(["-cpu", cpu_type])
    net_type = cfg.get("net_type") or ""
    if net_type:
        nic_dev = "virtio-net-pci" if net_type == "virtio" else net_type
        args.extend(["-nic", f"user,model={nic_dev}"])
    usb_type = cfg.get("usb_type") or ""
    if usb_type:
        args.extend(["-device", usb_type])
    audio_type = cfg.get("audio_type") or ""
    if audio_type == "intel-hda":
        args.extend(["-device", "ich9-intel-hda", "-device", "hda-duplex"])
    elif audio_type == "ac97":
        args.extend(["-device", "AC97"])
    elif audio_type == "es1370":
        args.extend(["-device", "ES1370"])
    extra_args = (cfg.get("qemu_args") or "").strip()
    joined = " ".join(args)
    if extra_args:
        joined = f"{joined} {extra_args}".strip()
    return joined


def is_admin():
    if platform.system().lower() == "windows":
        try:
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    return os.geteuid() == 0


ENGINES = ("docker", "qemu", "both")


def get_engine():
    if is_android_host():
        return "qemu"
    value = os.environ.get("ZEROVM_ENGINE", "").strip().lower()
    if value not in ENGINES:
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                value = json.load(f).get("engine")
        except (OSError, ValueError, AttributeError):
            value = ""
    return value if value in ENGINES else "docker"


def uses_docker():
    return get_engine() != "qemu"


def uses_qemu():
    return get_engine() != "docker"


def set_engine(value):
    if value not in ENGINES:
        raise ValueError("engine: docker | qemu | both")
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    data["engine"] = value
    os.makedirs(HOME_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def find_qemu(name):
    """PATH'te yoksa Windows ve Homebrew kurulum klasörlerine de bakar."""
    if os.name == "nt":
        extra = [os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "qemu", name + ".exe")]
    else:
        extra = [f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}"]
    for path in [shutil.which(name)] + extra:
        if path and os.path.isfile(path):
            return path
    return ""


def linux_qemu_script(distro):
    """Root olarak çalıştırılacak QEMU kurulum komutu; desteklenmeyen dağıtımda boş."""
    arm = get_host_arch() == "arm64"
    apt = ("apt-get update && apt-get install -y " + ("qemu-system-arm qemu-efi-aarch64" if arm else "qemu-system-x86 ovmf")
           + " qemu-utils && (apt-get install -y novnc websockify || true) && (apt-get install -y qemu-system-ppc qemu-system-misc || true)")
    return {
        "ubuntu": apt, "debian": apt,
        "arch": "pacman -Sy --noconfirm qemu-base && (pacman -S --noconfirm edk2-ovmf python-websockify || true) && (pacman -S --noconfirm qemu-system-ppc qemu-system-m68k || true)",
        "fedora": "dnf install -y qemu-kvm qemu-img && (dnf install -y edk2-ovmf novnc python3-websockify || true) && (dnf install -y qemu-system-ppc qemu-system-m68k || true)",
        "opensuse": "zypper install -y qemu-kvm qemu-tools && (zypper install -y qemu-ovmf-x86_64 novnc python3-websockify || true)",
        "alpine": f"apk add --no-cache qemu-system-{'aarch64' if arm else 'x86_64'} qemu-img && (apk add --no-cache ovmf novnc websockify || true)",
    }.get(distro, "")


def _ensure_winget_windows():
    if os.name != "nt":
        return False
    if shutil.which("winget"):
        return True
    print(tr('[*] winget bulunamadı; otomatik kuruluyor...'))
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=_WIN_FLAGS, check=False
        )
    except Exception:
        pass
    if shutil.which("winget"):
        print(tr('[+] winget kuruldu.'))
        return True
    bundle = os.path.join(tempfile.gettempdir(), "Microsoft.DesktopAppInstaller.msixbundle")
    try:
        _download_file("https://aka.ms/getwinget", bundle, progress=True, label="winget", timeout=120)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", f"Add-AppxPackage -Path '{bundle.replace(chr(39), chr(39)*2)}'"],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, creationflags=_WIN_FLAGS
        )
        if res.returncode == 0 or shutil.which("winget"):
            print(tr('[+] winget kuruldu.'))
            return True
    except Exception as e:
        print(tr('[!] winget kurulamadı: {}').format(e))
    finally:
        if os.path.isfile(bundle):
            try:
                os.remove(bundle)
            except OSError:
                pass
    return bool(shutil.which("winget"))


def _install_qemu_direct_windows():
    """qemu.weilnetz.de üzerinden güncel QEMU kurulum dosyasını hızlandırılmış bar ile indirip kurar."""
    base = "https://qemu.weilnetz.de/w64/"
    try:
        with _urlopen(urllib.request.Request(base, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as r:
            html = r.read().decode("utf-8", "ignore")
        exes = sorted(set(re.findall(r"qemu-w64-setup-[0-9]+\.exe", html)))
        if not exes:
            return False
        exe_name = exes[-1]
        installer = os.path.join(tempfile.gettempdir(), exe_name)
        print(tr('[*] QEMU indiriliyor ({})...').format(exe_name))
        _download_file(base + exe_name, installer, progress=True, label="QEMU", timeout=120)
        print(tr('[*] QEMU kuruluyor...'))
        bar = progress_state()
        bar.update({"active": True, "label": "QEMU", "pct": 95, "done_mb": 95, "total_mb": 100})
        try:
            _run_elevated_ps([f"Start-Process '{installer.replace(chr(39), chr(39)*2)}' -ArgumentList '/S' -WindowStyle Hidden -Wait"])
        finally:
            bar["active"] = False
            if os.path.isfile(installer):
                try:
                    os.remove(installer)
                except OSError:
                    pass
        return host_qemu_ready()
    except Exception:
        return False


def install_desktop_qemu():
    """Windows / macOS için yerel QEMU kurar."""
    if host_qemu_ready():
        return True
    try:
        if os.name == "nt":
            if not _install_qemu_direct_windows():
                if not _ensure_winget_windows():
                    print(tr('[!] winget bulunamadı. QEMU’yu qemu.org/download adresinden kurun.'))
                    return False
                print(tr('[*] QEMU indiriliyor ve kuruluyor (winget); birkaç dakika sürebilir...'))
                run_stream(["winget", "install", "-e", "--id", "SoftwareFreedomConservancy.QEMU",
                            "--accept-package-agreements", "--accept-source-agreements"], label="QEMU (winget)")
            print(tr('[*] Hızlandırma için Windows onay penceresi açılacak; lütfen onaylayın...'))
            # WHPX hızlandırması; etkinleşmesi yeniden başlatma ister.
            _run_elevated_ps(["dism.exe /online /enable-feature /featurename:HypervisorPlatform /all /norestart | Out-Null"])
        else:
            if not _install_homebrew_macos():
                print(tr('[!] QEMU kurulamadı.'))
                return False
            print(tr('[*] Homebrew ile QEMU kuruluyor; birkaç dakika sürebilir...'))
            run_stream(["brew", "install", "qemu", "websockify", "novnc"])
    except OSError as e:
        print(f"[!] {e}")
    if not host_qemu_ready():
        print(tr('[!] QEMU kurulamadı.'))
        return False
    return True


def engine_allows(item):
    """Seçili motorla kurulabilen sistemler; yalnızca QEMU'da Docker isteyenler gizlenir."""
    return uses_docker() or qemu_can_run(item) or item.get("family") == "ios" or is_arm32(item)


QEMU_MARKER = ".zerovm_qemu"  # bu sanal makine Docker'sız, yerel QEMU ile kuruldu


def host_qemu_ready():
    return bool((find_qemu("qemu-system-x86_64") or find_qemu("qemu-system-aarch64")) and find_qemu("qemu-img"))


def ensure_termux_qemu():
    if host_qemu_ready():
        return True
    packages = ["qemu-system-x86-64-headless", "qemu-system-aarch64-headless",
                "qemu-system-arm-headless", "qemu-utils", "curl"]
    print(tr('[*] Termux için QEMU paketleri kuruluyor...'))
    if (shutil.which("pkg") and run_stream(["pkg", "update", "-y"]) == 0
            and run_stream(["pkg", "install", "-y", *packages]) == 0 and host_qemu_ready()):
        return True
    print(tr('[!] QEMU kurulamadı.'))
    return False


_QEMU_BOOT_EXTS = (".iso", ".iso.bz2", ".iso.gz", ".iso.xz", ".zip", ".dmg", ".img")


def _item_iso_url(item):
    for cand in (item.get("iso_url"), item.get("version")):
        url = str(cand or "").strip()
        low = url.split("?", 1)[0].lower()
        if url.startswith(("http://", "https://")) and low.endswith(_QEMU_BOOT_EXTS):
            return url
    return ""


# Eski/ek alt sürümler. İlk satır her zaman katalogdaki varsayılan adrestir.
def _more_variants(key, label, *old):
    """old: (anahtar, etiket, adres) üçlüleri; var olan listeye veya varsayılanın arkasına ekler."""
    base = OS_VARIANTS.setdefault(key, [_v("default", label, _item_iso_url(OS_CATALOG[key]))])
    base.extend(_v(*entry) for entry in old)


for _key, _arch in (("l18", "x86_64"), ("la8", "aarch64")):
    _more_variants(_key, "10", *[(v, v, f"https://repo.almalinux.org/almalinux/{v}/isos/{_arch}/AlmaLinux-{v}-latest-{_arch}-boot.iso") for v in ("9", "8")])
for _key, _arch in (("l19", "x86_64"), ("la9", "aarch64")):
    _more_variants(_key, "10", *[(v, v, f"https://download.rockylinux.org/pub/rocky/{v}/isos/{_arch}/Rocky-{v}-latest-{_arch}-boot.iso") for v in ("9", "8")])
_more_variants("l20", "Stream 10", ("9", "Stream 9", "https://mirror.stream.centos.org/9-stream/BaseOS/x86_64/iso/CentOS-Stream-9-latest-x86_64-boot.iso"))
for _key, _arch in (("l22", "x86_64"), ("la10", "aarch64")):
    _more_variants(_key, "3.24.2", ("3.21", "3.21.2", f"https://dl-cdn.alpinelinux.org/alpine/v3.21/releases/{_arch}/alpine-virt-3.21.2-{_arch}.iso"))
for _key, _flavor in (("l3", "kubuntu"), ("l4", "xubuntu")):
    _more_variants(_key, "26.04.1 LTS", ("24.04", "24.04.5 LTS", f"https://cdimage.ubuntu.com/{_flavor}/releases/24.04/release/{_flavor}-24.04.5-desktop-amd64.iso"))
for _key in ("la1", "la2"):
    _more_variants(_key, "26.04.1 LTS", ("24.04", "24.04.5 LTS", "https://cdimage.ubuntu.com/releases/24.04/release/ubuntu-24.04.5-live-server-arm64.iso"))
_more_variants("l5", "", ("21.3", "21.3 Cinnamon", "https://mirrors.kernel.org/linuxmint/stable/21.3/linuxmint-21.3-cinnamon-64bit.iso"))
_more_variants("l6", "18.2", ("17.3", "17.3", "https://mirrors.edge.kernel.org/zorinos-isos/17/Zorin-OS-17.3-Core-64-bit-r1.iso"))
_more_variants("l7", "", ("11", "11.11 Bullseye", "https://cdimage.debian.org/cdimage/archive/11.11.0/amd64/iso-cd/debian-11.11.0-amd64-netinst.iso"))
_more_variants("l13", "26.11",
               ("26.05", "26.05", "https://channels.nixos.org/nixos-26.05/latest-nixos-minimal-x86_64-linux.iso"),
               ("unstable", "Unstable", "https://channels.nixos.org/nixos-unstable/latest-nixos-minimal-x86_64-linux.iso"))
_more_variants("l27", "6.1 Excalibur", ("5.0", "5.0.1 Daedalus", "https://files.devuan.org/devuan_daedalus/installer-iso/devuan_daedalus_5.0.1_amd64_netinstall.iso"))
_more_variants("l35", "13.02", ("11.03", "11.03", "https://downloads.sourceforge.net/project/systemrescuecd/sysresccd-x86/11.03/systemrescue-11.03-amd64.iso"))
_more_variants("l36", "1.8.1-6", ("1.7.0", "1.7.0-1", "https://downloads.sourceforge.net/project/gparted/gparted-live-stable/1.7.0-1/gparted-live-1.7.0-1-amd64.iso"))
_more_variants("l37", "3.3.5-12", ("3.2.1", "3.2.1-9", "https://downloads.sourceforge.net/project/clonezilla/clonezilla_live_stable/3.2.1-9/clonezilla-live-3.2.1-9-amd64.iso"))
_more_variants("b3", "11.1", ("10.1", "10.1", "https://cdn.netbsd.org/pub/NetBSD/NetBSD-10.1/images/NetBSD-10.1-amd64.iso"))


# Yeni sistemler
_CD = "https://cdimage.ubuntu.com"
for _key, _slug, _name, _flavor in (("l38", "lubuntu", "Lubuntu", "lubuntu"),
                                    ("l39", "ubuntu_mate", "Ubuntu MATE", "ubuntu-mate"),
                                    ("l40", "ubuntu_budgie", "Ubuntu Budgie", "ubuntu-budgie"),
                                    ("l41", "ubuntu_studio", "Ubuntu Studio", "ubuntustudio"),
                                    ("l42", "ubuntu_cinnamon", "Ubuntu Cinnamon", "ubuntucinnamon")):
    _file = "ubuntustudio" if _flavor == "ubuntustudio" else _flavor
    OS_CATALOG[_key] = {"family": "linux", "id_slug": _slug, "name": _name,
                        "version": f"{_CD}/{_flavor}/releases/24.04/release/{_file}-24.04.5-{'dvd' if _slug == 'ubuntu_studio' else 'desktop'}-amd64.iso",
                        "image": "qemux/qemu:latest", "default_disk": 32}
OS_CATALOG["l43"] = {"family": "linux", "id_slug": "lmde", "name": "LMDE 7 (Linux Mint Debian)",
                     "version": "https://mirrors.kernel.org/linuxmint/debian/lmde-7-cinnamon-64bit.iso",
                     "image": "qemux/qemu:latest", "default_disk": 32}
OS_CATALOG["l44"] = {"family": "linux", "id_slug": "garuda", "name": "Garuda Linux",
                     "version": "https://iso.builds.garudalinux.org/iso/latest/garuda/dr460nized/latest.iso",
                     "image": "qemux/qemu:latest", "default_disk": 40}

# Yeni alt sürümler
_U = "https://releases.ubuntu.com/20.04/ubuntu-20.04.6-"
_more_variants("l1", "", ("20.04", "20.04.6 LTS", _U + "desktop-amd64.iso"))
_more_variants("l2", "", ("20.04", "20.04.6 LTS", _U + "live-server-amd64.iso"))
_DL = "https://cdimage.debian.org/debian-cd/current-live/amd64/iso-hybrid/debian-live-13.8.0-amd64-"
_more_variants("l7", "", *[(f"live-{d}", f"13.8 Live {n}", f"{_DL}{d}.iso") for d, n in
               (("gnome", "GNOME"), ("kde", "KDE"), ("xfce", "Xfce"), ("cinnamon", "Cinnamon"),
                ("mate", "MATE"), ("lxde", "LXDE"), ("lxqt", "LXQt"))])
_more_variants("l13", "", ("graphical", "26.11 Grafik", "https://channels.nixos.org/nixos-26.11/latest-nixos-graphical-x86_64-linux.iso"))
_K = "https://cdimage.kali.org/current/kali-linux-2026.4-"
_more_variants("l14", "Installer NetInst", ("installer", "Installer", _K + "installer-amd64.iso"), ("live", "Live", _K + "live-amd64.iso"))
_S = "https://download.opensuse.org/tumbleweed/iso/openSUSE-Tumbleweed-"
_more_variants("l16", "Tumbleweed NET", *[(k, f"Tumbleweed {n}", f"{_S}{n}-x86_64-Current.iso") for k, n in
               (("dvd", "DVD"), ("gnome", "GNOME-Live"), ("kde", "KDE-Live"))])
for _key, _base, _name, _dvd in (("l18", "https://repo.almalinux.org/almalinux", "AlmaLinux", "dvd"),
                                 ("l19", "https://download.rockylinux.org/pub/rocky", "Rocky", "dvd1")):
    _more_variants(_key, "", *[(f"{v}-{k}", f"{v} {k}", f"{_base}/{v}/isos/x86_64/{_name}-{v}-latest-x86_64-{f}.iso")
                               for v in ("10", "9") for k, f in (("minimal", "minimal"), ("dvd", _dvd))])
for _key, _arch in (("l22", "x86_64"), ("la10", "aarch64")):
    _more_variants(_key, "", ("standard", "3.24.2 Standard", f"https://dl-cdn.alpinelinux.org/alpine/v3.24/releases/{_arch}/alpine-standard-3.24.2-{_arch}.iso"))
_more_variants("l26", "Base", ("xfce", "Xfce", "https://repo-default.voidlinux.org/live/current/void-live-x86_64-20250202-xfce.iso"))
_F = "https://download.freebsd.org/releases/amd64/amd64/ISO-IMAGES/"
_more_variants("b1", "", ("15.1-dvd", "15.1 DVD", _F + "15.1/FreeBSD-15.1-RELEASE-amd64-dvd1.iso"),
               ("15.1-boot", "15.1 BootOnly", _F + "15.1/FreeBSD-15.1-RELEASE-amd64-bootonly.iso"),
               ("13.5", "13.5", _F + "13.5/FreeBSD-13.5-RELEASE-amd64-disc1.iso"))


OS_CATALOG["l45"] = {"family": "linux", "id_slug": "crux", "name": "CRUX 3.8",
                     "version": "https://ftp.osuosl.org/pub/crux/crux-3.8/iso/crux-3.8.iso",
                     "image": "qemux/qemu:latest", "default_disk": 40}
OS_CATALOG["l46"] = {"family": "linux", "id_slug": "sourcemage", "name": "Source Mage 0.10.0 (2009)",
                     "version": "http://download.sourcemage.org/iso/x86_64/0.10.0/test/smgl-test-quinq-x86_64-20090608.iso.bz2",
                     "image": "qemux/qemu:latest", "default_disk": 40, "boot_mode": "legacy"}
# LFS'nin resmi ISO'su yok: kitap, hazır bir canlı sistemden derlemeyi anlatır.
OS_CATALOG["l47"] = {"family": "linux", "id_slug": "lfs", "name": "Linux From Scratch (Debian Live ile)",
                     "version": "https://cdimage.debian.org/debian-cd/current-live/amd64/iso-hybrid/debian-live-13.8.0-amd64-standard.iso",
                     "image": "qemux/qemu:latest", "default_disk": 60,
                     "hint": "sudo apt install build-essential bison gawk texinfo | linuxfromscratch.org"}
# Windows Server: dockurr veya yerel QEMU ile doğrudan ISO üzerinden kurulur.
_SRV_URLS = {
    "2025": _BP + "server/2025/en-us_windows_server_2025_updated_june_2026_x64_dvd_a2d68429.iso",
    "2022": _BP + "server/2022/en-us_windows_server_2022_updated_june_2026_x64_dvd_dda28eeb.iso",
    "2019": _BP + "server/2019/en-us_windows_server_2019_updated_aug_2021_x64_dvd_a6431a28.iso",
    "2016": _BP + "server/2016/en_windows_server_2016_updated_feb_2018_x64_dvd_11636692.iso",
}
for _key, _year in (("w12", "2025"), ("w13", "2022"), ("w14", "2019"), ("w15", "2016")):
    OS_CATALOG[_key] = dict(OS_CATALOG["w10"], version=_year, name=f"Windows Server {_year}",
                            iso_url=_SRV_URLS[_year], mirrors=[])
    for _extra in ("boot_mode", "id_slug"):
        OS_CATALOG[_key].pop(_extra, None)

OS_CATALOG["w17"] = dict(OS_CATALOG["w10"], version="2012", name="Windows Server 2012",
                         iso_url=_BP + "server/2012/en_windows_server_2012_x64_dvd_915478-006.iso", mirrors=[])
OS_CATALOG["w17"].pop("id_slug", None)
OS_CATALOG["w18"] = dict(OS_CATALOG["w10"], version="2008", name="Windows Server 2008",
                         iso_url=_BP + "server/2008/en_windows_server_2008_with_sp2_x64_dvd_342336-025.iso", mirrors=[])
OS_CATALOG["w18"].pop("id_slug", None)
OS_CATALOG["x32_win2008"] = dict(OS_CATALOG["x32_win2003"], id_slug="windows2008_i386", name="Windows Server 2008 (32-bit)",
                                 version=_BP + "server/2008/en_windows_server_2008_with_sp2_x86_dvd_342333.iso")
OS_CATALOG["x32_win2003_sp1"] = dict(OS_CATALOG["x32_win2003"], id_slug="windows2003_sp1_i386", name="Windows Server 2003 (32-bit)",
                                     version=_BP + "server/2003/en_windows_server_2003_with_sp1_standard.zip")

# Windows 11/10 ARM64 ve 32-bit alt sürümleri
OS_CATALOG["w6"]["iso_url"] = _BP + "11/en-us_windows_11_26h1_arm64.iso"
OS_VARIANTS["w6"] = [_v(k, lbl, _BP + f"11/{fn}") for k, lbl, fn in (
    ("26h1", "26H1 (ARM64)", "en-us_windows_11_26h1_arm64.iso"),
    ("25h2", "25H2 (ARM64)", "en-us_windows_11_25h2_arm64.iso"),
    ("24h2", "24H2 (ARM64)", "en-us_windows_11_24h2_arm64.iso"),
    ("23h2", "23H2 (ARM64)", "en-us_windows_11_23h2_arm64.iso"),
    ("22h2", "22H2 (ARM64)", "en-us_windows_11_22h2_arm64.iso"),
)]
OS_CATALOG["w7"]["iso_url"] = _BP + "10/en-us_windows_10_22h2_arm64.iso"
OS_VARIANTS["w7"] = [_v(k, lbl, _BP + f"10/{fn}") for k, lbl, fn in (
    ("22h2", "22H2 (ARM64)", "en-us_windows_10_22h2_arm64.iso"),
    ("iot2021", "IoT LTSC 2021 (ARM64)", "en-us_windows_10_iot_enterprise_ltsc_2021_arm64_dvd_e8d4fc46.iso"),
)]
_more_variants("w6", "",
               ("25h2-tiny11", "25H2 Tiny11 (ARM64)", _AO + "tiny11_25H2/tiny11_25H2_Oct25_arm64.iso"),
               ("24h2-tiny11", "24H2 Tiny11 (ARM64)", _AO + "tiny-11-24h2/tiny11-IoT-Enterprise-24H2-ARM64-aarch64.iso"))
_more_variants("x32_win10", "22H2",
               ("ltsc2021", "LTSC 2021", _BP + "10/en-us_windows_10_enterprise_ltsc_2021_x86_dvd_9f4aa95f.iso"),
               ("ltsc2019", "LTSC 2019", _BP + "10/en_windows_10_enterprise_ltsc_2019_x86_dvd_892869c9.iso"),
               ("ltsb2016", "LTSB 2016", _BP + "10/en_windows_10_enterprise_2016_ltsb_x86_dvd_9060010.iso"),
               ("ltsb2015", "LTSB 2015", _BP + "10/en_windows_10_enterprise_2015_ltsb_x86_dvd_6848454.iso"),
               ("tiny10-2303", "23H1 Tiny10 (32-bit)", _AO + "tiny-10-NTDEV/tiny10%202303%20x86.iso"),
               ("tiny10-21h2", "21H2 Tiny10 (32-bit)", _AO + "tiny-10-21h2-x64-2209/tiny10%2021H2%20x86%202209.iso"),
               ("ghost-21h1", "21H1 Ghost Spectre Compact (32-bit)", _AO + "ghost-spectre-windows-10/WIN10.PRO.21H1.COMPACT.X86.GHOSTSPECTRE.%28N%29.ISO"))


# Windows eksikleri: adresler dockur/windows (src/define.sh) listesinden.
OS_CATALOG["w16"] = dict(OS_CATALOG["w10"], version="2012", name="Windows Server 2012 R2",
                         iso_url=_AO + "en_windows_server_2012_r2_with_update_x64_dvd_6052708_202006/en_windows_server_2012_r2_with_update_x64_dvd_6052708.iso",
                         mirrors=[])
OS_CATALOG["w16"].pop("id_slug", None)
OS_CATALOG["x32_vista"] = dict(OS_CATALOG["x32_win7"], id_slug="windowsvista_i386", name="Windows Vista Ultimate (32-bit)",
                               version="vu32", mirrors=[],
                               iso_url=_AO + "en_windows_vista_sp2_x86_dvd_342266/en_windows_vista_sp2_x86_dvd_342266.iso")
_more_variants("x32_vista", "Vista SP2 Ultimate", ("ent", "Vista SP2 Enterprise",
               _AO + "en_windows_vista_enterprise_sp2_x86_dvd_342329_202007/en_windows_vista_enterprise_sp2_x86_dvd_342329.iso"))
_more_variants("x32_win7", "7 SP1 Ultimate", ("ent", "7 SP1 Enterprise",
               _AO + "en_windows_7_enterprise_with_sp1_x86_dvd_u_677710_202006/en_windows_7_enterprise_with_sp1_x86_dvd_u_677710.iso"))
_more_variants("w1", "", ("iot2024", "IoT LTSC 2024 (Eval 90d)",
               _MS + "998969d5-f34g-4e03-ac9d-1f9786c66749/26100.1742.240906-0331.ge_release_svc_refresh_CLIENT_IOT_LTSC_EVAL_x64FRE_en-us.iso"))
_more_variants("x32_win98", "98 Second Edition",
               ("fe", "98 First Edition", "https://archive.org/download/Windows98FirstEdition/Windows%2098%20First%20Edition.iso"))


# Eski macOS: yalnızca yerel QEMU; imaj Apple kurtarma sunucusundan gelir.
for _key, _ver, _name in (("m10", "10.12", "Sierra"), ("m11", "10.11", "El Capitan"), ("m12", "10.10", "Yosemite"),
                          ("m13", "10.9", "Mavericks"), ("m14", "10.8", "Mountain Lion"), ("m15", "10.7", "Lion")):
    OS_CATALOG[_key] = {"family": "macos", "id_slug": "macos" + _ver.replace(".", "_"), "name": f"macOS {_name} ({_ver})",
                        "version": _ver, "image": "dockurr/macos:latest", "default_disk": 64, "machine_type": "q35",
                        "net_type": "e1000-82545em", "vga": "std", "qemu_only": True, "hint": "Deneysel: yalnızca yerel QEMU"}

# Doğrudan ISO adresiyle kurulan Windows sürümleri.
def _win_iso(slug, name, url, mirrors=(), **extra):
    OS_CATALOG["iso_" + slug] = dict({"family": "windows", "id_slug": "windows_" + slug, "name": name, "version": "",
                                      "iso_url": url, "mirrors": list(mirrors), "image": "dockurr/windows:latest",
                                      "default_disk": 64}, **extra)


_W10_A = _BP + "10/archive/"
for _v11, _fn, _mir in (
    ("26H1", "en-us_windows_11_26h1_x64.iso", ()),
    ("24H2", "en-us_windows_11_24h2_x64.iso", ()),
    ("23H2", "en-us_windows_11_23h2_x64.iso", ()),
    ("22H2", "en-us_windows_11_22h2_x64.iso",
     (_AO + "en-us_windows_11_business_editions_version_22h2_updated_jan_2023_x64_dvd_1e679bd9_Softgozar.com/en-us_windows_11_business_editions_version_22h2_updated_jan_2023_x64_dvd_1e679bd9_Softgozar.com.iso",)),
    ("21H2", "en_windows_11_x64.ISO", ()),
):
    _win_iso("11_" + _v11.lower(), f"Windows 11 {_v11}", _BP + "11/" + _fn, _mir)

for _v10, _u10 in (
    ("21H2", _AO + "win-10-21-h-2-english-x-64_202206/Win10_21H2_English_x64.iso"),
    ("21H1", _AO + "win-10-21-h-1-english-x-64_20210711/Win10_21H1_English_x64.iso"),
    ("20H2", _AO + "win-10-20-h2-v2-english-x-64_20210429/Win10_20H2_v2_English_x64.iso"),
    ("2004", _W10_A + "2004/en_windows_10_business_editions_version_2004_updated_april_2021_x64_dvd_6ffb5872.iso"),
    ("1909", _W10_A + "1909/en_windows_10_business_editions_version_1909_updated_july_2020_x64_dvd_1ca84e91.iso"),
    ("1903", _W10_A + "1903/en_windows_10_business_editions_version_1903_updated_july_2020_x64_dvd_7c95f7e0.iso"),
    ("1809", _W10_A + "1809/en_windows_10_business_editions_version_1809_updated_may_2021_x64_dvd_7ecf15de.iso"),
    ("1803", _W10_A + "1803/en_windows_10_consumer_editions_version_1803_updated_aug_2019_x64_dvd_b663e13e.iso"),
    ("1709", _W10_A + "1709/en_windows_10_multi-edition_version_1709_updated_dec_2017_x64_dvd_100406711.iso"),
    ("1703", _W10_A + "1703/en_windows_10_multiple_editions_version_1703_updated_july_2017_x64_dvd_10925340.iso"),
    ("1607", _W10_A + "1607/en_windows_10_multiple_editions_version_1607_updated_jan_2017_x64_dvd_9714399.iso"),
    ("1511", _W10_A + "1511/en_windows_10_multiple_editions_version_1511_updated_apr_2016_x64_dvd_8705583.iso"),
    ("1507", _W10_A + "1507/en_windows_10_multiple_editions_x64_dvd_6846432.iso"),
):
    _win_iso("10_" + _v10.lower(), f"Windows 10 {_v10}", _u10)
_win_iso("10_ltsc2019", "Windows 10 LTSC 2019", _BP + "10/en_windows_10_enterprise_ltsc_2019_x64_dvd_5795bb03.iso")
_win_iso("10_ltsb2016", "Windows 10 LTSB 2016", _BP + "10/en_windows_10_enterprise_2016_ltsb_x64_dvd_9059483.iso")
_win_iso("10_ltsb2015", "Windows 10 LTSB 2015", _BP + "10/en_windows_10_enterprise_2015_ltsb_x64_dvd_6848446.iso")
# Unbloat / hafifletilmiş Windows sürümleri (Tiny11, Tiny10, Ghost Spectre)
for _slug, _name, _u_lite in (
    ("11_tiny25h2", "Windows 11 25H2 Tiny11", _AO + "tiny11_25H2/tiny11_25H2_Nov25.iso"),
    ("11_tinycore25h2", "Windows 11 25H2 Tiny11 Core", _AO + "tiny11_25H2/tiny11core_25H2_Nov25.iso"),
    ("11_tiny24h2", "Windows 11 24H2 Tiny11", _AO + "tiny-11-24-h-2-x-64-26100.1742/tiny11%2024H2%20x64%20-%2026100.1742.iso"),
    ("11_tiny23h2", "Windows 11 23H2 Tiny11", _AO + "tiny-11-NTDEV/tiny11%2023H2%20x64.iso"),
    ("11_tiny2311", "Windows 11 23H2 Tiny11 (2311)", _AO + "tiny11-2311/tiny11%202311%20x64.iso"),
    ("11_ghost25h2", "Windows 11 25H2 Ghost Spectre Pro", _AO + "win-11.-pro.-25-h-2.-u-3-2.-x-64.-wpe/WIN11.PRO.25H2.U3-2.X64.%28WPE%29.ISO"),
    ("11_ghost25h2_iot", "Windows 11 25H2 Ghost Spectre IoT", _AO + "win-11.-io-t-ent.-25-h-2.-u-3-2.-x-64.-wpe/WIN11.IoT-ENT.25H2.U3-2.X64.%28WPE%29.ISO"),
    ("11_ghost21h2", "Windows 11 21H2 Ghost Spectre Superlite", _AO + "ghost-spectre-windows-11/WIN11.PRO.21H2.SUPERLITE%2BCOMPACT.X64.%28WPE%29%20%281%29.ISO"),
    ("10_tiny23h2", "Windows 10 23H2 Tiny10", _AO + "tiny-10-23-h2/tiny10%20x64%2023h2.iso"),
    ("10_tiny23h1", "Windows 10 23H1 Tiny10", _AO + "tiny-10-NTDEV/tiny10%2023h1%20x64.iso"),
    ("10_tiny21h2", "Windows 10 21H2 Tiny10", _AO + "tiny-10-21h2-x64-2209/tiny10%2021H2%20x64%202209.iso"),
    ("10_ghost21h1", "Windows 10 21H1 Ghost Spectre", _AO + "ghost-spectre-windows-10/WIN10.PRO.21H1.X64.GHOSTSPECTRE.%28WPE%29.ISO"),
):
    _win_iso(_slug, _name, _u_lite, default_disk=32)
_win_iso("8_x64", "Windows 8 (64-bit)", _BP + "8.0/en_windows_8_x64_dvd_915440.iso", default_disk=40)
for _slug, _name, _cpu, _u_nt in (
    ("nt4", "Windows NT 4.0", "pentium", _AO + "windows-nt-4_202102/Windows%20NT%204.iso"),
    ("nt351", "Windows NT 3.51", "486", _AO + "ntwks-351-upd/NTWKS351_UPD.iso"),
    ("nt35", "Windows NT 3.5", "486", _AO + "windows-nt-3.5/winnt35wks_en.iso"),
    ("nt31", "Windows NT 3.1", "486", _AO + "windowsnt31cd/NT_31A.ISO"),
):
    _win_iso(_slug, _name, _u_nt, arch="i386", default_disk=2, max_ram=1, max_cpu=1,
             ram_mb=256 if _slug == "nt4" else 64, cpu_type=_cpu, machine_type="pc",
             disk_type="ide", net_type="pcnet", vga="cirrus", boot_mode="windows_legacy", qemu_only=True)


_BLISS = "https://downloads.sourceforge.net/project/blissos-x86/Official/"
_more_variants("a1", "16.9.7 GApps",
               ("foss", "16.9.7 FOSS", _BLISS + "BlissOS16/FOSS/Generic/Bliss-v16.9.7-x86_64-OFFICIAL-foss-20241011.iso"),
               ("go", "16.9.7 Go (GApps)", _BLISS + "BlissOS16/Gapps/Go/Bliss-Go-v16.9.7-x86_64-OFFICIAL-gapps-20241012.iso"))
_more_variants("a2", "15.9.2 GApps",
               ("foss", "15.9.2 FOSS", _BLISS + "BlissOS15/FOSS/Generic/Bliss-v15.9.2-x86_64-OFFICIAL-foss-20241011.iso"),
               ("go", "15.9.2 Go (GApps)", _BLISS + "BlissOS15/Gapps/Go/Bliss-Go-v15.9.2-x86_64-OFFICIAL-gapps-20241012.iso"))
_more_variants("a3", "14.10.3 OpenGApps",
               ("foss", "14.10.3 FOSS", _BLISS + "BlissOS14/FOSS/Generic/Bliss-v14.10.3-x86_64-OFFICIAL-foss-20241012.iso"),
               ("go", "14.10.3 Go (FOSS)", _BLISS + "BlissOS14/FOSS/Go/Bliss-Go-v14.10.3-x86_64-OFFICIAL-foss-20241012.iso"))
_more_variants("a4", "9.0-r2", ("k49", "9.0-r2 (Kernel 4.9)", "https://downloads.sourceforge.net/project/android-x86/Release%209.0/android-x86_64-9.0-r2-k49.iso"))
_more_variants("a5", "8.1-r6", ("k49", "8.1-r6 (Kernel 4.9)", "https://downloads.sourceforge.net/project/android-x86/Release%208.1/android-x86_64-8.1-r6-k49.iso"))
_more_variants("a6", "7.1-r5", ("k419", "7.1-r5 (Kernel 4.19)", "https://downloads.sourceforge.net/project/android-x86/Release%207.1/android-x86_64-7.1-r5-k419.iso"))
_more_variants("x32_android_7", "7.1-r5", ("k419", "7.1-r5 (Kernel 4.19)", "https://downloads.sourceforge.net/project/android-x86/Release%207.1/android-x86-7.1-r5-k419.iso"))

# Retro sistemler: disket/CD (DOS), PowerPC ve 68k Mac. Tümü yerel QEMU ve otomatik indirilen imajlarla.
def _retro(key, family, slug, name, retro, url="", **extra):
    OS_CATALOG[key] = dict({"family": family, "id_slug": slug, "name": name, "version": "", "iso_url": url,
                            "qemu_only": True, "image": f"dockurr/{family}:latest", "retro": retro,
                            "max_cpu": 1, "max_ram": 1}, **extra)


for _slug, _name, _u_dos in (
    ("101", "1.01", _AO + "win-1.0_202409/Win1.0.iso"),
    ("203", "2.03", _AO + "microsoft-windows-2.03-3.5/Microsoft%20Windows%202.03%20%283.5%29.zip"),
    ("30", "3.0", _AO + "windows-3.0-mme/WIN3MME.ISO"),
    ("31", "3.1", _BP + "3.x/Windows%203.1.ISO"),
    ("311", "for Workgroups 3.11", _BP + "3.x/WFWG311.ISO"),
):
    _retro("dos_" + _slug, "windows", "windows_" + _slug, f"Windows {_name}", "dos", _u_dos, arch="i386", default_disk=1,
           ram_mb=16, qemu_bin="qemu-system-i386")
for _rv, _name, _u_ppc in (
    ("kodiak", "Public Beta (Kodiak)", _AO + "691-2858-AZMMac_OS_X_Public_Beta_2000_CD/691-2858-A%2CZM%2CMac%20OS%20X%20Public%20Beta_2000%20%28CD%29.iso"),
    ("10.0", "Cheetah", _AO + "mac-osx-10.0-internal/MacOSX100_Internal.iso"),
    ("10.1", "Puma", _AO + "macosxinstallcd_202004/Mac%20OS%20X%20Install%20CD.iso"),
    ("10.2", "Jaguar", _AO + "mac-os-x-10.2-jaguar/Mac%20OS%20X%2010.2%20Jaguar.zip"),
    ("10.3", "Panther", _AO + "691-4822-A2ZMac_OS_X_v10.3.2_Panther._Install_Disc_1_CD/691-4822-A%2C2Z%2CMac%20OS%20X%20v10.3.2%20Panther.%20Install%20Disc%201%20%28CD%29.iso"),
    ("10.4", "Tiger", _AO + "macosx10.4tigerretaildvd/Mac%20OS%20X%2010.4%20Tiger%20Retail%20DVD.iso"),
    ("10.5", "Leopard", _AO + "MacOSX10.5-Leopard-Retail-2Z691-6037-A/Mac%20OS%20X%20Install%20DVD.dmg"),
):
    _retro("ppc_" + _rv.replace(".", ""), "macos", "macos" + _rv.replace(".", "_"),
           f"Mac OS X {_name} ({_rv}, PowerPC)", "ppc", _u_ppc, default_disk=32, ram_mb=1024, qemu_bin="qemu-system-ppc")
for _rv, _u_c in (
    ("8.5", _AO + "691-2157-AZUMac_OS_8.5_CD/691-2157-A%2CZU%2CMac%20OS%208.5%20%28CD%29.iso"),
    ("8.6", _AO + "10.7-lion/Mac%20OS%208.6%20Internal%20Edition.iso"),
    ("9.0", _AO + "apple-mac-os-9.0/Apple%20Mac%20OS%209.0/macos_90_ppc.iso"),
    ("9.1", _AO + "macos_91_ppc/macos_91_ppc.iso"),
    ("9.2", _AO + "apple-mac-os-9.2.2/Apple%20MacOS%209.2.2.iso"),
):
    _retro("ppc_" + _rv.replace(".", ""), "macos", "macos" + _rv.replace(".", "_"),
           f"Mac OS {_rv} (PowerPC)", "ppc", _u_c, default_disk=8, ram_mb=512, qemu_bin="qemu-system-ppc")
for _rv, _name, _u_68k in (
    ("1.0", "System 1.0", _AO + "apple-mac-os-system-1.0-.-97-finder-1.0-macintosh-system-disk-jan-1984-3.5-400k/Apple%20Mac%20OS%20%28System%201.0%20%28.97%29%20Finder%201.0%29%20%28Macintosh%20System%20Disk%29%20%28Jan%201984%29%20%283.5-400k%29.zip"),
    ("2.0", "System 2.0", _AO + "apple-mac-os-system-2.0-finder-4.1-macintosh-system-disk-apr-1985-3.5-400k/Apple%20Mac%20OS%20%28System%202.0%20Finder%204.1%29%20%28Macintosh%20System%20Disk%29%20%28Apr%201985%29%20%283.5-400k%29.zip"),
    ("3.0", "System 3.0", _AO + "30_20230725/30.img"),
    ("4.0", "System 4.0", _AO + "apple-mac-os-system-4.0-finder-5.4-utilities-1.0-jan-1987-3.5-800k/Apple%20Mac%20OS%20%28System%204.0%20Finder%205.4%29%20%28Utilities%201.0%29%20%28Jan%201987%29%20%283.5-800k%29.zip"),
    ("5.0", "System 5.0", _AO + "apple-mac-os-system-4.2-finder-6.0-system-software-5.0-oct-1987-3.5-800k/Apple%20Mac%20OS%20%28System%204.2%20Finder%206.0%29%20%28System%20Software%205.0%29%20%28Oct%201987%29%20%283.5-800k%29.zip"),
    ("6.0", "System 6.0", _AO + "apple-mac-os-6.0-3.5-800k/Apple%20Mac%20OS%206.0%20%283.5-800k%29.zip"),
    ("7.0", "System 7.0", _AO + "MacintoshSystem70Beta1991February/Macintosh%20System%207.0%20Beta%201991%20February.iso"),
    ("7.1", "System 7.1", _AO + "AppleSystem71TheBetaRelease/Apple%20System%207.1%20-%20The%20Beta%20Release.iso"),
    ("7.5", "System 7.5", _AO + "Macintosh_System_7.5_Version_7.5.3_Apple_Computer_U96073-016A_Version_1.0_CD_199/Macintosh%20System%207.5%20Version%207.5.3%20%28Apple%20Computer%29%28U96073-016A%29%28Version%201.0%20CD%29%281996%29.iso"),
    ("7.6", "Mac OS 7.6", _AO + "mac-os-76-pt/Mac_OS_76_pt.iso"),
    ("8.0", "Mac OS 8.0", _AO + "mac-os-8.0-apple-macintosh-install-cd-for-power-mac-g-3-computers-691-1825-a/Mac%20OS%208.0%20Apple%20Macintosh%20Install%20CD%20for%20PowerMac%20G3%20computers%20%28691-1825-A%29.dmg"),
    ("8.1", "Mac OS 8.1", _AO + "mac-os-8.1/MacOS-8.1.iso"),
):
    _retro("m68k_" + _rv.replace(".", ""), "macos", "macos" + _rv.replace(".", "_"),
           f"{_name} (68k)", "m68k", _u_68k, default_disk=2, ram_mb=128, qemu_bin="qemu-system-m68k",
           hint="İlk başlatmada Quadra 800 ROM dosyası sorulur; kurulum ISO'su otomatik indirilir")
OS_CATALOG["m16"] = dict(OS_CATALOG["m10"], id_slug="macos10_6", name="macOS Snow Leopard (10.6)", version="10.6",
                         iso_url=_AO + "mac-os-x-10.6-snow-leopard-retail/Mac_OS_X_10.6_Snow_Leopard_Retail.iso",
                         mirrors=["https://dl.bobpony.com/macos/10.6/SnowLeopard.zip"])

# macOS alt sürümleri: doğrudan indirilebilen güncel ISO/imaj bağlantıları.
_MAC_BM = "https://dl.bobpony.com/macos/"
_MAC_ISOS = {
    "26": [("26.3", "26.3", _AO + "mac-os-tahoe-26.3/macOS%20Tahoe%2026.3.iso"),
           ("26.0", "26.0", _AO + "macos-tahoe/Developer/26.0/25A5349a%20%28Beta%208%29/macOSTahoe_25A5349a.iso")],
    "15": [("15.0", "15.0.1", _AO + "mac-os-sequoia-15.0.1-24-a-348-utorrent/macOS%20Sequoia%2015.0.1_24A348-utorrent.iso")],
    "14": [("14.0", "14.0", _AO + "sonoma_20231120/Sonoma.iso")],
    "13": [("13.3", "13.3.1", _AO + "macosventura/Ventura.iso")],
    "12": [("12.6", "12.6.1", _AO + "macOS_Monterey_12_6_1/macOS_Monterey_12_6_1.iso")],
    "11": [("11.0", "11.0.1", _AO + "mac-os-big-sur/macOS%20Big%20Sur%2011.0.1%20%2820B29%29.iso")],
    "10.15": [("10.15.7", "10.15.7", _AO + "mac-os-catalina-iso-10.15.7/MacOS%20Catalina%20ISO%2010.15.7.iso")],
    "10.14": [("10.14.0", "10.14", _AO + "macos-mojave-10.14/macOS%20Mojave%2010.14.iso")],
    "10.13": [("10.13.1", "10.13.1", _AO + "mac-os-high-sierra-10.13.1/Install%20macOS%20High%20Sierra%2010.13.1.iso")],
    "10.12": [("10.12.6", "10.12.6", _AO + "macos-sierra-10.12.6-iso/Install-macOS-Sierra-10.12.6_16G29.iso")],
    "10.11": [("10.11.6", "10.11.6", _AO + "el-capitan_202405/ElCapitan.iso")],
    "10.10": [("10.10.5", "10.10.5", _AO + "10.7-lion/10.10%20Yosemite.zip")],
    "10.9": [("10.9.5", "10.9.5", _MAC_BM + "10.9/Mavericks.zip", _AO + "10.7-lion/10.9%20Mavericks.zip")],
    "10.8": [("10.8.5", "10.8.5", _MAC_BM + "10.8/MountainLion.zip", _AO + "10.7-lion/10.8%20Mountain%20Lion.zip")],
    "10.7": [("10.7.5", "10.7.5", _MAC_BM + "10.7/Lion.zip", _AO + "10.7-lion/10.7%20Lion.zip")],
    "10.6": [("10.6.8", "10.6.8 Retail", _AO + "mac-os-x-10.6-snow-leopard-retail/Mac_OS_X_10.6_Snow_Leopard_Retail.iso",
              _MAC_BM + "10.6/SnowLeopard.zip")],
    "10.5": [("10.5.6", "10.5.6 Retail", _AO + "MacOSX10.5-Leopard-Retail-2Z691-6037-A/Mac%20OS%20X%20Install%20DVD.dmg",
              _AO + "10.7-lion/10.5%20Leopard.zip")],
    "10.4": [("10.4.8", "10.4 Retail", _AO + "macosx10.4tigerretaildvd/Mac%20OS%20X%2010.4%20Tiger%20Retail%20DVD.iso",
              _AO + "10.7-lion/10.4%20Tiger%20PPC.zip")],
    "10.3": [("10.3.2", "10.3.2", _AO + "691-4822-A2ZMac_OS_X_v10.3.2_Panther._Install_Disc_1_CD/691-4822-A%2C2Z%2CMac%20OS%20X%20v10.3.2%20Panther.%20Install%20Disc%201%20%28CD%29.iso",
              _AO + "mac-os-x-10.3/Mac%20OS%20X%20Install%20Disc%201.iso")],
    "10.2": [("10.2.7", "10.2 Jaguar", _AO + "mac-os-x-10.2-jaguar/Mac%20OS%20X%2010.2%20Jaguar.zip")],
    "10.1": [("10.1.5", "10.1", _AO + "macosxinstallcd_202004/Mac%20OS%20X%20Install%20CD.iso")],
    "10.0": [("10.0.3", "10.0", _AO + "mac-osx-10.0-internal/MacOSX100_Internal.iso")],
}
_MAC_NAMED = {"catalina": "10.15", "mojave": "10.14", "high-sierra": "10.13"}
for _key, _item in list(OS_CATALOG.items()):
    if _item["family"] != "macos" or _item.get("retro") == "m68k":
        continue
    _major = _MAC_NAMED.get(_item["version"]) or _item["version"] or _item["id_slug"][5:].replace("_", ".")
    if _major in _MAC_ISOS:
        OS_VARIANTS[_key] = [_v(*entry) for entry in _MAC_ISOS[_major]]


def _qmp_floppy_args(path):
    return ("blockdev-change-medium", {"device": "floppy0", "filename": path, "format": "raw"})


def floppy_images(vm):
    d = vm.get("path") or vm.get("config", {}).get("storage_dir", "")
    names = os.listdir(d) if os.path.isdir(d) else []
    return sorted(n for n in names if n.lower().endswith((".img", ".ima")) and n != "data.img")


def change_floppy(vm, name=""):
    """Çalışan DOS/Windows 1-3 sisteminde disketi değiştirir; boş ad disketi çıkarır."""
    if name:
        if name not in floppy_images(vm):
            raise ValueError(f"Disket imajı bulunamadı: {name}. Mevcut: {', '.join(floppy_images(vm)) or '-'}")
        cmd, args = _qmp_floppy_args(os.path.join(os.path.abspath(_native_dir(vm)), name))
    else:
        cmd, args = "eject", {"device": "floppy0", "force": True}
    if _native_qmp(vm, cmd, args) is None:
        raise ValueError("Disket değiştirilemedi; sistem çalışıyor mu?")
    return True


def _retro_cmd(item, qemu, storage_dir, disk_path, iso_path, ram_mb, vnc_disp):
    esc = lambda p: p.replace(",", ",,")
    kind = item["retro"]
    installed = has_installed_disk(storage_dir)
    cmd = [qemu, "-m", str(ram_mb), "-display", "none", "-vnc", f"127.0.0.1:{vnc_disp}",
           "-pidfile", os.path.join(storage_dir, NATIVE_QEMU_PID)]
    if kind == "dos":
        floppies = floppy_images({"path": storage_dir})
        first = os.path.join(storage_dir, floppies[0]) if floppies and not installed else ""
        boot = "c" if installed else ("order=adc" if (first and iso_path) else ("order=dc" if iso_path else "order=ac"))
        cmd += ["-machine", "pc", "-cpu", "486", "-vga", "cirrus",
                "-drive", f"file={esc(disk_path)},if=ide,format=qcow2", "-boot", boot]
        if first:
            cmd += ["-drive", f"if=floppy,index=0,format=raw,file={esc(first)}"]
        if iso_path:
            cmd += ["-cdrom", iso_path]
    elif kind == "ppc":
        cmd += ["-machine", "mac99,via=pmu", "-g", "1024x768x32", "-usb", "-device", "usb-tablet",
                "-drive", f"file={esc(disk_path)},format=qcow2,media=disk",
                "-netdev", "user,id=net0", "-device", "sungem,netdev=net0", "-boot", "c" if installed else "d"]
        if iso_path:
            cmd += ["-cdrom", iso_path]
    else:
        pram = os.path.join(storage_dir, "pram.img")
        if not os.path.isfile(pram):
            with open(pram, "wb") as f:
                f.write(bytes(256))
        cmd += ["-audio", "none", "-machine", "q800", "-bios", os.path.join(storage_dir, "q800.rom"), "-g", "800x600x8",
                "-drive", f"file={esc(pram)},format=raw,if=mtd",
                "-device", "scsi-hd,scsi-id=0,drive=hd0", "-drive", f"file={esc(disk_path)},format=qcow2,if=none,id=hd0"]
        if iso_path:
            cmd += ["-device", "scsi-cd,scsi-id=3,drive=cd0", "-drive", f"file={esc(iso_path)},format=raw,if=none,id=cd0,media=cdrom"]
    return cmd


def qemu_can_run(item):
    """Yerel QEMU doğrudan ISO (veya sıkıştırılmış ISO/ZIP) bağlantısı olan sistemleri ve macOS'u kurabilir."""
    if item.get("engine") == "docker-osx" or item.get("family") not in ("linux", "bsd", "android", "windows", "macos", "other", "custom"):
        return False
    if item.get("family") in ("android", "macos") or item.get("own_iso"):
        return True
    return bool(_item_iso_url(item))


def is_host_qemu_vm(vm):
    if is_android_host():
        return True
    if not vm:
        return False
    folder = vm.get("path") or vm.get("config", {}).get("storage_dir", "")
    return bool(folder) and os.path.isfile(os.path.join(folder, QEMU_MARKER))


def uses_host_qemu(item, storage_dir, choice=""):
    """Mevcut sistemler kurulduğu motorda kalır; seçim yalnızca yeni sistemlere uygulanır."""
    if item.get("qemu_only") or is_host_qemu_vm({"path": storage_dir}):
        return True
    if not uses_qemu() or not qemu_can_run(item) or (get_engine() == "both" and choice == "docker"):
        return False
    try:
        return not [n for n in os.listdir(storage_dir) if n != "config.json"]
    except OSError:
        return True


def get_docker_cmd():
    if platform.system().lower() in ("windows", "darwin") or is_admin():
        return ["docker"]
    if not uses_docker() and not shutil.which("docker"):
        return ["docker"]  # sudo parolası sorulmasın; çağrılar OSError verir
    try:
        groups = subprocess.check_output(["id", "-nG"], text=True).split()
        if "docker" in groups:
            return ["docker"]
    except Exception:
        pass
    return ["sudo", "docker"]


def is_android_host():
    # macOS/Windows üzerinde ANDROID_ROOT tanımlı olsa da Android sayılmaz
    if os.name == "nt" or sys.platform == "darwin":
        return False
    return bool(
        os.environ.get("TERMUX_VERSION")
        or os.environ.get("ANDROID_ROOT")
        or os.path.isdir("/data/data/com.termux/files/usr")
    )


def has_android_root():
    if not is_android_host():
        return False
    if os.geteuid() == 0:
        return True
    su = shutil.which("su")
    if not su:
        return False
    try:
        return subprocess.run([su, "-c", "true"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5).returncode == 0
    except Exception:
        return False


def check_android_kvm():
    if not is_android_host():
        return False
    if os.path.exists("/dev/kvm") and os.access("/dev/kvm", os.R_OK | os.W_OK):
        return True
    if os.path.exists("/dev/kvm") and has_android_root():
        su = shutil.which("su")
        if su:
            try:
                return subprocess.run([su, "-c", "test -r /dev/kvm && test -w /dev/kvm"],
                                      capture_output=True, timeout=5).returncode == 0
            except (OSError, subprocess.TimeoutExpired):
                return False
    return False


def get_os_info():
    system = platform.system().lower()
    distro = "unknown"
    if is_android_host():
        return "linux", "termux"
    if system == "linux" and os.path.exists("/etc/os-release"):
        with open("/etc/os-release", encoding="utf-8", errors="ignore") as f:
            fields = dict(line.strip().lower().split("=", 1) for line in f if "=" in line)
            for key in ("id", "id_like"):
                for d in fields.get(key, "").strip("\"'").split():
                    if d.startswith("opensuse"):
                        d = "opensuse"
                    if d in ("rhel", "centos", "rocky", "almalinux"):
                        d = "fedora"
                    if d in ("gentoo", "nixos", "opensuse", "alpine", "ubuntu", "debian", "arch", "fedora"):
                        return system, d
    elif system == "windows":
        distro = "windows"
    elif system == "darwin":
        distro = "macos"
    return system, distro


def is_headless():
    """GUI (X11/Wayland) olmayan TTY/Server ortamı mı kontrol eder."""
    env = os.environ.get("ZEROVM_HEADLESS", "").strip().lower()
    if env in ("1", "true", "yes"):
        return True
    if env in ("0", "false", "no"):
        return False
    if sys.platform.startswith("linux"):
        return not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    return False


def open_url(url, lan_url=None):
    """GUI varsa tarayıcıda açar; TTY/Headless sunucuda bağlantıyı terminale yazar."""
    if is_headless():
        target = lan_url or url
        print(tr('[+] Web arayüzü / ekranı: {}').format(target))
        if lan_url and lan_url != url:
            print(f"    Localhost: {url}")
        return False
    try:
        webbrowser.open(url)
        return True
    except Exception:
        print(tr('[+] Web arayüzü / ekranı: {}').format(lan_url or url))
        return False


def arch_native(vm_arch, host_arch):
    """32-bit x86 sistemler x86_64 işlemcide KVM ile doğrudan çalışır."""
    return vm_arch == host_arch or (vm_arch == "i386" and host_arch == "x86_64")


# (işlemci ailesi, bit) <-> iç mimari adı
ARCH_MAP = {("x86", 32): "i386", ("x86", 64): "x86_64", ("arm", 32): "arm32", ("arm", 64): "arm64"}


def arch_cpu_bits(arch):
    for key, value in ARCH_MAP.items():
        if value == arch:
            return key
    return ("x86", 64)


def hw_caps(item):
    """Eski/32-bit sistemlerin kaldırabileceği en fazla (RAM GB, CPU); 0 = sınır yok."""
    ram = item.get("max_ram") or {"i386": 4, "arm32": 2}.get(get_vm_arch(item), 0)
    return ram, item.get("max_cpu", 0)


def image_for_arch(arch):
    return "qemux/qemu-arm:latest" if arch in ("arm32", "arm64") else "qemux/qemu:latest"


def get_host_arch():
    return "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x86_64"


def get_vm_arch(item, cfg=None):
    arch = (cfg or {}).get("arch") or (item or {}).get("arch") or ""
    if arch in ("arm64", "x86_64", "i386", "arm32"):
        return arch
    img = (item or {}).get("image") or (cfg or {}).get("image") or ""
    if "windows-arm" in img or "qemu-arm" in img:
        return "arm64"
    return "x86_64"


def get_host_specs():
    total_cpu = os.cpu_count() or 4
    total_ram_gb = 8
    try:
        if platform.system().lower() == "linux":
            with open("/proc/meminfo", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        total_ram_gb = max(4, round(kb / (1024 * 1024)))
                        break
        elif platform.system().lower() == "windows":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(stat)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            total_ram_gb = max(4, round(stat.ullTotalPhys / (1024 ** 3)))
        elif platform.system().lower() == "darwin":
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True, timeout=5).strip()
            total_ram_gb = max(4, round(int(out) / (1024 ** 3)))
    except Exception:
        pass
    return total_cpu, total_ram_gb


def get_vm_id(item):
    if "id" in item:
        return item["id"]
    if "id_slug" in item:
        return f"{item['family']}_{item['id_slug']}"
    if item["family"] == "custom":
        slug = re.sub(r"[^a-zA-Z0-9_-]", "_", item["name"].lower())
        return f"custom_{slug}"
    return f"{item['family']}_{item['version']}"


def get_container_name(item):
    return f"zerovm-{get_vm_id(item)}"


def find_install_media(storage_dir):
    try:
        files = os.listdir(storage_dir)
    except OSError:
        return []
    paths = [os.path.join(storage_dir, f) for f in files if f.lower().endswith((".iso", ".dmg", ".recovery"))]
    return [p for p in paths if os.path.isfile(p)]


def is_container_running(docker, name):
    res = subprocess.run(docker + ["inspect", "-f", "{{.State.Running}}", name], capture_output=True, text=True)
    return res.returncode == 0 and res.stdout.strip() == "true"


def get_published_port(docker, name, internal_port):
    res = subprocess.run(docker + ["port", name, f"{internal_port}/tcp"], capture_output=True, text=True)
    if res.returncode != 0 or not res.stdout.strip():
        return None
    port = res.stdout.strip().splitlines()[0].rsplit(":", 1)[-1]
    return int(port) if port.isdigit() else None


def read_registry_file(path):
    """Bozuk kayıt dosyasını üzerine yazmadan önce yedekler."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError(tr('kayıt bir sözlük değil'))
        return data
    except ValueError as e:
        backup = f"{path}.bozuk-{time.time_ns()}"
        os.replace(path, backup)
        print(tr('[!] Kayıt dosyası bozuk ({}). Yedeklendi: {}').format(e, backup))
        return {}


_MIGRATED = []


def move_into(src, dst):
    """src içindekileri dst altına taşır; aynı adlı olanlara dokunmaz."""
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        target = os.path.join(dst, name)
        if os.path.lexists(target):
            print(tr('[!] Taşınmadı (hedefte aynı ad var): {}').format(os.path.join(src, name)))
            continue
        shutil.move(os.path.join(src, name), target)
    try:
        os.rmdir(src)
    except OSError:
        pass


def migrate_old_layout():
    """Eski dağınık klasörleri (zerovm_storage, zerovm_shared...) tek ZeroVM klasörüne taşır."""
    if _MIGRATED:
        return
    _MIGRATED.append(True)
    dirs = [(o, n) for o, n in OLD_DIRS if os.path.isdir(o) and os.path.abspath(o) != os.path.abspath(n)]
    files = [(o, n) for o, n in OLD_FILES if os.path.isfile(o)]
    if not dirs and not files:
        return
    print(tr('[*] Eski dosya düzeni tek klasöre taşınıyor: {}').format(HOME_DIR))
    for old, new in dirs:
        try:
            move_into(old, new)
        except OSError as e:
            print(tr('[!] Taşınamadı ({}): {}').format(old, e))
    for old, new in files:
        try:
            os.makedirs(os.path.dirname(new), exist_ok=True)
            if not os.path.exists(new):
                shutil.move(old, new)
        except OSError as e:
            print(tr('[!] Taşınamadı ({}): {}').format(old, e))
    if os.path.exists(REGISTRY_FILE):
        reg = read_registry_file(REGISTRY_FILE)
        fixed = {}
        for vm_id, path in reg.items():
            for old, new in OLD_DIRS:
                if path == old or path.startswith(old + os.sep):
                    path = new + path[len(old):]
                    break
            fixed[vm_id] = path
        if fixed != reg:
            save_registry(fixed)
    print(tr('[+] Taşıma tamamlandı.'))


def update_registry(vm_id, path=None):
    """path yoksa kaydı siler. Aynı anda çalışan işler birbirinin kaydını ezmez."""
    with _REG_LOCK:
        reg = load_registry()
        if path:
            reg[vm_id] = path
        else:
            reg.pop(vm_id, None)
        save_registry(reg)


_REG_SNAPSHOT = threading.local()


@contextlib.contextmanager
def registry_snapshot():
    """Liste çizerken kayıt bir kez okunur. Yalnızca bu iş parçacığında geçerli; kayıt yazılınca yenilenir."""
    outer = getattr(_REG_SNAPSHOT, "active", False)
    if not outer:
        _REG_SNAPSHOT.active, _REG_SNAPSHOT.reg = True, None
    try:
        yield
    finally:
        if not outer:
            _REG_SNAPSHOT.active, _REG_SNAPSHOT.reg = False, None


def load_registry():
    with _REG_LOCK:
        if not getattr(_REG_SNAPSHOT, "active", False):
            return _load_registry()
        if _REG_SNAPSHOT.reg is None:
            _REG_SNAPSHOT.reg = _load_registry()
        return dict(_REG_SNAPSHOT.reg)


def _load_registry():
    migrate_old_layout()
    reg = read_registry_file(REGISTRY_FILE) if os.path.exists(REGISTRY_FILE) else {}
    before = dict(reg)
    for item in OS_CATALOG.values():
        vm_id = get_vm_id(item)
        for check_dir in vm_dir_candidates(vm_id):
            if vm_id not in reg and os.path.isdir(check_dir) and any(f != "config.json" for f in os.listdir(check_dir)):
                reg[vm_id] = check_dir
    if reg != before:  # değişmediyse yazma: kaldırdıktan sonra boş kayıt dosyası geri gelmesin
        save_registry(reg)
    return reg


def save_registry(reg):
    _REG_SNAPSHOT.reg = None
    os.makedirs(os.path.dirname(REGISTRY_FILE), exist_ok=True)
    # Önce geçici dosyaya yaz, sonra tek adımda değiştir: yarım kayıt kalmaz.
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(REGISTRY_FILE), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(reg, f, indent=4)
        os.replace(tmp, REGISTRY_FILE)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def get_dir_size_gb(path):
    total = 0
    if not os.path.exists(path):
        return 0.0
    for dirpath, _, filenames in os.walk(path):
        for f in filenames:
            if f == "config.json":
                continue
            fp = os.path.join(dirpath, f)
            if not os.path.islink(fp):
                total += os.path.getsize(fp)
    return round(total / (1024 ** 3), 2)


ENGINE_DIRS = ("docker", "qemu")  # vms/docker/<kimlik> ve vms/qemu/<kimlik>


def vm_dir_candidates(vm_id):
    """Sistemin bulunabileceği varsayılan klasörler (sonuncusu eski, tek klasörlü düzen)."""
    return [os.path.join(DEFAULT_STORAGE_ROOT, e, vm_id) for e in ENGINE_DIRS] + [os.path.join(DEFAULT_STORAGE_ROOT, vm_id)]


def find_vm_dir(vm_id, engine="docker"):
    """Var olan klasör; yoksa verilen motorun yeni klasörü."""
    return next((d for d in vm_dir_candidates(vm_id) if os.path.isdir(d)), os.path.join(DEFAULT_STORAGE_ROOT, engine, vm_id))


def storage_children():
    """Varsayılan konumlardaki (kimlik, klasör) çiftleri."""
    found = []
    for root in [os.path.join(DEFAULT_STORAGE_ROOT, e) for e in ENGINE_DIRS] + [DEFAULT_STORAGE_ROOT]:
        if os.path.isdir(root):
            found += [(n, os.path.join(root, n)) for n in os.listdir(root)
                      if not (root == DEFAULT_STORAGE_ROOT and n in ENGINE_DIRS) and os.path.isdir(os.path.join(root, n))]
    return found


def place_vm_dir(docker, item, cfg):
    """Sistemi motoruna ait klasöre yerleştirir. Kullanıcının seçtiği özel konuma ve çalışan sisteme dokunmaz."""
    vm_id, current = get_vm_id(item), os.path.abspath(cfg["storage_dir"])
    if current not in map(os.path.abspath, vm_dir_candidates(vm_id)):
        return
    names = os.listdir(current) if os.path.isdir(current) else []
    if QEMU_MARKER in names:
        engine = "qemu"
    elif any(n.startswith("data.") for n in names):
        engine = "qemu" if is_arm32(item) else "docker"  # kurulu diskin motoru değişmez
    else:
        engine = "qemu" if (is_arm32(item) or is_ios_vm(item) or is_android_host()
                            or uses_host_qemu(item, current, cfg.get("vm_engine", ""))
                            or is_wsl_qemu_vm(dict(item, config=cfg))) else "docker"
    target = os.path.abspath(os.path.join(DEFAULT_STORAGE_ROOT, engine, vm_id))
    if target == current or os.path.exists(target):
        return
    if names:
        if "native.args.json" in names or ".docker_osx" in names:
            return  # bu dosyalar eski yola bağlı
        pids = []
        for n in names:
            if n.endswith(".pid"):
                try:
                    with open(os.path.join(current, n), encoding="utf-8") as f:
                        pids.append(int(f.read().strip()))
                except (OSError, ValueError):
                    pass
        if any(_pid_alive(p) for p in pids):
            return
        if engine == "docker":
            if container_state(docker, get_container_name(item)) in ("running", "paused", "restarting"):
                return
            fp = os.path.join(current, ".container_fp")
            if os.path.isfile(fp):
                os.remove(fp)  # eski yolu bağlayan konteyner yeniden oluşturulsun
    os.makedirs(os.path.dirname(target), exist_ok=True)
    if os.path.isdir(current):
        os.rename(current, target)
    cfg["storage_dir"] = target
    if item.get("path"):
        item["path"] = target
    save_vm_config(item, cfg)


def get_vm_storage_dir(item):
    reg = load_registry()
    return reg.get(get_vm_id(item))


def is_vm_installed(item):
    v_dir = get_vm_storage_dir(item)
    if not v_dir or not os.path.exists(v_dir):
        return False
    files = [f for f in os.listdir(v_dir) if f != "config.json"]
    return len(files) > 0


def base_web_port():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            port = json.load(f).get("default_port")
        if isinstance(port, int) and 1024 <= port <= 65530:
            return port
    except (OSError, ValueError, AttributeError):
        pass
    return DEFAULT_PORT


def get_default_web_port(family):
    base = base_web_port()
    if family == "macos":
        return base
    elif family == "windows":
        return base + 1
    elif family == "linux":
        return base + 2
    elif family == "bsd":
        return base + 3
    elif family == "android":
        return base + 4
    return base + 5


def load_vm_config(item, total_cpu, total_ram, custom_dir=None):
    vm_id = get_vm_id(item)
    v_dir = custom_dir or get_vm_storage_dir(item) or find_vm_dir(vm_id)
    cfg_path = os.path.join(v_dir, "config.json")
    default_cfg = {
        "ram_gb": max(2 if item["family"] in ["linux", "bsd", "other", "custom"] else 4, min(8, total_ram // 2)),
        "cpu_cores": max(2, min(8, total_cpu // 2)),
        "disk_gb": item["default_disk"],
        "web_port": get_default_web_port(item["family"]),
        "rdp_port": DEFAULT_RDP_PORT,
        "vnc_port": DEFAULT_VNC_PORT if item["family"] == "macos" else DEFAULT_VNC_PORT + 1,
        "storage_dir": v_dir,
        "name": item["name"],
        "family": item["family"],
        "version": item["version"],
        "image": item["image"],
        "arch": get_vm_arch(item),
        "lan_access": False,
        "hint": item.get("hint", "")
    }
    ram_limit, cpu_limit = hw_caps(item)
    if ram_limit:
        default_cfg["ram_gb"] = min(default_cfg["ram_gb"], ram_limit)
    if cpu_limit:
        default_cfg["cpu_cores"] = min(default_cfg["cpu_cores"], cpu_limit)
    for k, _, _ in QEMU_HW_FIELDS:
        default_cfg[k] = item.get(k, "")
    default_cfg["qemu_args"] = ""
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                saved = json.load(f)
            default_cfg.update(saved)
        except Exception:
            pass
    default_cfg["storage_dir"] = v_dir
    return default_cfg


# Klon ve ikinci kullanıcı kopyaları katalogdan değil config.json'dan okunur; bu bilgiler kaybolmasın.
_ITEM_FLAGS = ("retro", "ram_mb", "qemu_bin", "own_iso", "own_media", "qemu_only")


def save_vm_config(item, cfg):
    vm_id = get_vm_id(item)
    v_dir = cfg["storage_dir"]
    os.makedirs(v_dir, exist_ok=True)
    cfg["name"] = item["name"]
    cfg["family"] = item["family"]
    cfg["version"] = item["version"]
    cfg["image"] = item["image"]
    if item.get("variant"):
        cfg["os_variant"] = item["variant"]
    cfg["arch"] = get_vm_arch(item, cfg)
    cfg.update({k: item[k] for k in _ITEM_FLAGS if item.get(k)})
    for k in ("hint", "vga", "disk_type", "boot_mode"):
        if k in item and not cfg.get(k):
            cfg[k] = item[k]
    for k, _, _ in QEMU_HW_FIELDS:
        cfg.setdefault(k, "")
    cfg.setdefault("qemu_args", "")
    cfg_path = os.path.join(v_dir, "config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4)
    update_registry(vm_id, v_dir)


def scan_vms(total_cpu, total_ram):
    installed = []
    reg = load_registry()
    known_ids = set()
    for key, item in OS_CATALOG.items():
        vm_id = get_vm_id(item)
        known_ids.add(vm_id)
        if is_vm_installed(item):
            v_dir = get_vm_storage_dir(item)
            saved_variant = load_vm_config(item, total_cpu, total_ram, v_dir).get("os_variant")
            try:
                entry = dict(apply_variant(item, saved_variant))
            except ValueError:
                entry = dict(item)
            entry["key"] = key
            entry["path"] = v_dir
            entry["size_gb"] = get_dir_size_gb(v_dir)
            entry["config"] = load_vm_config(item, total_cpu, total_ram, v_dir)
            installed.append(entry)

    for vm_id, v_dir in list(reg.items()):
        if vm_id not in known_ids and os.path.exists(v_dir):
            files = [f for f in os.listdir(v_dir) if f != "config.json"]
            cfg_path = os.path.join(v_dir, "config.json")
            if files and os.path.exists(cfg_path):
                try:
                    with open(cfg_path, "r", encoding="utf-8") as f:
                        saved = json.load(f)
                    entry = {
                        "key": vm_id,
                        "id": vm_id,
                        "family": saved.get("family", "custom"),
                        "name": saved.get("name", vm_id),
                        "version": saved.get("version", ""),
                        "image": saved.get("image", "qemux/qemu:latest"),
                        "arch": get_vm_arch(saved, saved),
                        "default_disk": saved.get("disk_gb", 32),
                        "hint": saved.get("hint", ""),
                        "path": v_dir,
                        "size_gb": get_dir_size_gb(v_dir),
                        "config": dict(saved, storage_dir=v_dir)
                    }
                    entry.update({k: saved[k] for k in _ITEM_FLAGS if saved.get(k)})
                    if saved.get("vga"):
                        entry["vga"] = saved["vga"]
                    installed.append(entry)
                except Exception:
                    pass
    return installed


_WIN_FLAGS = subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0


def check_windows_whpx():
    """Windows üzerinde donanım sanallaştırma / WHPX / Hyper-V desteğini kontrol eder."""
    if os.name != "nt":
        return False
    try:
        dll = ctypes.WinDLL("WinHvPlatform.dll")
        cap = ctypes.c_uint64(0)
        sz = ctypes.c_uint32(0)
        if dll.WHvGetCapability(0, ctypes.byref(cap), 8, ctypes.byref(sz)) == 0 and cap.value:
            return True
    except Exception:
        pass
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_ComputerSystem).HypervisorPresent"],
            capture_output=True, text=True, errors="ignore", timeout=6, creationflags=_WIN_FLAGS
        )
        if res.returncode == 0 and "true" in (res.stdout or "").lower():
            return True
    except Exception:
        pass
    try:
        # PF_VIRT_FIRMWARE_ENABLED (21)
        return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(21))
    except Exception:
        return False


def check_windows_kvm():
    if os.name != "nt":
        return False
    try:
        res = subprocess.run(["wsl", "-d", "docker-desktop", "test", "-e", "/dev/kvm"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, timeout=6, creationflags=_WIN_FLAGS)
        if res.returncode == 0:
            return True
        chk = subprocess.run(["wsl", "-l", "-q"], stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=6, creationflags=_WIN_FLAGS)
        raw = chk.stdout or b""
        text = raw.decode("utf-16-le", "ignore") if b"\x00" in raw else raw.decode("utf-8", "ignore")
        distros = [line.strip().lstrip("\ufeff") for line in text.splitlines() if line.strip()]
        for d in distros:
            if d in ("docker-desktop", "docker-desktop-data"):
                continue
            r_d = subprocess.run(["wsl", "-d", d, "test", "-e", "/dev/kvm"],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, timeout=6, creationflags=_WIN_FLAGS)
            if r_d.returncode == 0:
                return True
        res2 = subprocess.run(["wsl", "test", "-e", "/dev/kvm"], stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=6, creationflags=_WIN_FLAGS)
        return res2.returncode == 0
    except Exception:
        return False


def find_rdp_bin():
    for candidate in ["xfreerdp3", "xfreerdp", "wlfreerdp", "remmina"]:
        if shutil.which(candidate):
            return candidate
    return None


def wait_for_rdp_ready(rdp_port, timeout=25):
    print(f"[*] Windows RDP servisi (127.0.0.1:{rdp_port}) kontrol ediliyor (Maks {timeout} sn)", end="", flush=True)
    start = time.time()
    while time.time() - start < timeout:
        try:
            with socket.create_connection(("127.0.0.1", rdp_port), timeout=2) as s:
                s.sendall(b"\x03\x00\x00\x13\x0e\xe0\x00\x00\x00\x00\x00\x01\x00\x08\x00\x03\x00\x00\x00")
                resp = s.recv(16)
                if resp and len(resp) >= 4 and resp[0] == 0x03:
                    print(tr(' -> HAZIR!'))
                    time.sleep(2)
                    return True
        except Exception:
            pass
        print(".", end="", flush=True)
        time.sleep(2)
    print(tr(' -> YANIT YOK!'))
    return False


def open_windows_rdp(rdp_port):
    if is_headless():
        return False
    host_os = platform.system().lower()
    if host_os == "linux":
        rdp_bin = find_rdp_bin()
        if not rdp_bin:
            print(tr("[!] Linux sisteminizde 'xfreerdp' veya 'remmina' kurulu değil. Otomatik Web Tarayıcısına geçiliyor..."))
            return False
    elif host_os == "darwin":
        has_ms_rdp = os.path.exists("/Applications/Windows App.app") or os.path.exists("/Applications/Microsoft Remote Desktop.app")
        if not has_ms_rdp and not find_rdp_bin():
            return False
    if not wait_for_rdp_ready(rdp_port, timeout=25):
        print(tr('[!] Bu Windows sürümünde RDP kapalı veya henüz aktif değil. Otomatik Web Tarayıcısına geçiliyor...'))
        return False

    print(tr('\n[+] Şifresiz & Sesli RDP Bağlantısı Açılıyor -> 127.0.0.1:{} (Kullanıcı: Docker)').format(rdp_port))
    if host_os == "windows":
        subprocess.run(
            ["cmdkey", "/generic:TERMSRV/127.0.0.1", "/user:Docker", "/pass:admin"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        subprocess.Popen(["mstsc", f"/v:127.0.0.1:{rdp_port}"])
        return True
    elif host_os == "linux":
        rdp_bin = find_rdp_bin()
        if rdp_bin in ["xfreerdp3", "xfreerdp", "wlfreerdp"]:
            cmd = [
                rdp_bin, f"/v:127.0.0.1:{rdp_port}",
                "/u:Docker", "/p:admin",
                "/sound", "/dynamic-resolution", "+clipboard", "/cert:ignore"
            ]
            proc = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True)
            time.sleep(2)
            if proc.poll() is not None:
                err = proc.stderr.read().strip() if proc.stderr else ""
                print(tr('[!] {} başlatılamadı ({}). Otomatik Web Tarayıcısına geçiliyor...').format(rdp_bin, err))
                return False
            return True
        elif rdp_bin == "remmina":
            subprocess.Popen(["remmina", "-c", f"rdp://Docker:admin@127.0.0.1:{rdp_port}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    elif host_os == "darwin":
        if os.path.exists("/Applications/Windows App.app") or os.path.exists("/Applications/Microsoft Remote Desktop.app"):
            subprocess.Popen(["open", f"rdp://full%20address=s:127.0.0.1:{rdp_port}&username=s:Docker"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        rdp_bin = find_rdp_bin()
        if rdp_bin:
            subprocess.Popen([rdp_bin, f"/v:127.0.0.1:{rdp_port}", "/u:Docker", "/p:admin",
                              "/sound", "/dynamic-resolution", "+clipboard", "/cert:ignore"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    return False


def open_local_vnc(vnc_port, os_name):
    if is_headless():
        return False
    host_os = platform.system().lower()
    print(tr('\n[+] {} Yerel VNC Bağlantısı -> 127.0.0.1:{}').format(os_name, vnc_port))
    if host_os == "darwin":
        subprocess.Popen(["open", f"vnc://127.0.0.1:{vnc_port}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    if host_os == "linux":
        if shutil.which("remmina"):
            subprocess.Popen(["remmina", "-c", f"vnc://127.0.0.1:{vnc_port}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        elif shutil.which("vncviewer"):
            subprocess.Popen(["vncviewer", f"127.0.0.1:{vnc_port}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    if os.name != "nt":
        print(tr('[i] Yerel VNC istemcisi bulunamadı. Otomatik Web Tarayıcısına geçiliyor...'))
    return False


def get_lan_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    return "127.0.0.1"


def _run_linux_fw_cmd(args):
    cmd = args if is_admin() else (["sudo", "-n"] + args if shutil.which("sudo") else (["pkexec"] + args if shutil.which("pkexec") else None))
    if not cmd:
        return False
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15).returncode == 0
    except Exception:
        return False


def open_lan_firewall_ports(vm_id, ports):
    clean_ports = sorted({int(p) for p in ports if p})
    if not clean_ports:
        return
    port_csv = ",".join(str(p) for p in clean_ports)
    if os.name == "nt":
        rule = re.sub(r"[^A-Za-z0-9_.-]", "_", f"ZeroVM-{vm_id}")
        flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        if is_admin():
            subprocess.run(
                ["netsh", "advfirewall", "firewall", "delete", "rule", f"name={rule}"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags
            )
            res = subprocess.run(
                ["netsh", "advfirewall", "firewall", "add", "rule", f"name={rule}",
                 "dir=in", "action=allow", "protocol=TCP", "profile=any", f"localport={port_csv}"],
                capture_output=True, text=True, creationflags=flags
            )
            ok = (res.returncode == 0)
        else:
            ok = _run_elevated_ps([
                f'netsh advfirewall firewall delete rule name="{rule}" | Out-Null',
                f'netsh advfirewall firewall add rule name="{rule}" dir=in action=allow protocol=TCP profile=any localport={port_csv} | Out-Null',
            ])
            if ok:
                chk = subprocess.run(
                    ["netsh", "advfirewall", "firewall", "show", "rule", f"name={rule}"],
                    capture_output=True, text=True, creationflags=flags
                )
                ok = (chk.returncode == 0)
        if ok:
            print(tr('[+] Güvenlik duvarı portları açıldı (Yerel Ağ): {}').format(port_csv))
        else:
            print(tr('[i] Güvenlik duvarı portları açılamadı (yönetici izni gerekebilir): {}').format(port_csv))
    elif sys.platform.startswith("linux"):
        if shutil.which("ufw"):
            st = subprocess.run(["ufw", "status"], capture_output=True, text=True, timeout=5, env=dict(os.environ, LC_ALL="C"))
            if st.returncode == 0 and "status: active" in (st.stdout or "").lower():
                if all(_run_linux_fw_cmd(["ufw", "allow", f"{p}/tcp"]) for p in clean_ports):
                    print(tr('[+] Güvenlik duvarı portları açıldı (Yerel Ağ): {}').format(port_csv))
                else:
                    print(tr('[i] Güvenlik duvarı portları açılamadı (yönetici izni gerekebilir): {}').format(port_csv))
        elif shutil.which("firewall-cmd"):
            st = subprocess.run(["firewall-cmd", "--state"], capture_output=True, text=True, timeout=5)
            if st.returncode == 0 and "running" in (st.stdout or "").lower():
                if all(_run_linux_fw_cmd(["firewall-cmd", f"--add-port={p}/tcp"]) for p in clean_ports):
                    print(tr('[+] Güvenlik duvarı portları açıldı (Yerel Ağ): {}').format(port_csv))
                else:
                    print(tr('[i] Güvenlik duvarı portları açılamadı (yönetici izni gerekebilir): {}').format(port_csv))
    elif sys.platform == "darwin":
        fw = "/usr/libexec/ApplicationFirewall/socketfilterfw"
        if os.path.isfile(fw):
            st = subprocess.run([fw, "--getglobalstate"], capture_output=True, text=True, timeout=5)
            if st.returncode == 0 and "enabled" in (st.stdout or "").lower():
                for bin_path in (native_websockify_path(), native_qemu_path("x86_64"), native_qemu_path("arm64")):
                    if bin_path:
                        subprocess.run([fw, "--add", bin_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
                        subprocess.run([fw, "--unblockapp", bin_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)


def close_lan_firewall_ports(vm_id):
    if os.name != "nt":
        return
    rule = re.sub(r"[^A-Za-z0-9_.-]", "_", f"ZeroVM-{vm_id}")
    flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    subprocess.run(
        ["netsh", "advfirewall", "firewall", "delete", "rule", f"name={rule}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags
    )


def port_is_free(port):
    with socket.socket() as s:
        if os.name != "nt":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def free_port(start, taken):
    for port in range(start, 65536):
        if port not in taken and port_is_free(port):
            return port
    raise RuntimeError(tr('{} ve sonrasında boş port bulunamadı.').format(start))


def local_port_start(key, port):
    """Yerel QEMU'da VNC ekran numarası port-5900 olduğundan VNC portu 5900'den küçük olamaz."""
    return max(int(port), 5900) if key == "vnc_port" else int(port)


def assign_free_ports(cfg, installed):
    """Yeni kurulum için diğer sistemlerin kullanmadığı portları seçer."""
    keys = ("web_port", "rdp_port", "vnc_port")
    taken = {vm["config"].get(k) for vm in installed for k in keys}
    for key in keys:
        cfg[key] = free_port(cfg[key], taken)
        taken.add(cfg[key])
    return cfg


def is_name_taken(item):
    """Aynı kimliğe sahip, diski olan bir sistem var mı?"""
    vm_id = get_vm_id(item)
    for v_dir in (get_vm_storage_dir(item), *vm_dir_candidates(vm_id)):
        if v_dir and os.path.isdir(v_dir) and any(f != "config.json" for f in os.listdir(v_dir)):
            return True
    return False


# ---------------- Güç, dosya, yedek ve araçlar ----------------

KNOWN_IMAGES = (
    "dockurr/macos:latest",
    "dockurr/windows:latest",
    "dockurr/windows-arm:latest",
    "qemux/qemu:latest",
    "qemux/qemu-arm:latest",
    "sickcodes/docker-osx:latest",
)


def is_ios_vm(vm):
    return vm.get("family") == "ios"


def _win_to_wsl_path(path):
    p = os.path.abspath(path).replace("\\", "/")
    if len(p) >= 2 and p[1] == ":":
        return f"/mnt/{p[0].lower()}{p[2:]}"
    return p


def find_wsl_distro():
    if os.name != "nt" or not shutil.which("wsl"):
        return ""
    try:
        res = subprocess.run(["wsl", "-l", "-q"], capture_output=True, text=True, timeout=10)
        raw = (res.stdout or "").replace("\x00", "")
        distros = [line.strip() for line in raw.splitlines() if line.strip() and "docker-desktop" not in line.lower()]
        for d in distros:
            if "ubuntu" in d.lower():
                return d
        return distros[0] if distros else ""
    except Exception:
        return ""


def find_wsl_kvm_distro():
    if os.name != "nt" or not shutil.which("wsl"):
        return ""
    try:
        res = subprocess.run(["wsl", "-l", "-q"], capture_output=True, text=True, timeout=10)
        raw = (res.stdout or "").replace("\x00", "")
        distros = [line.strip() for line in raw.splitlines() if line.strip() and "docker-desktop" not in line.lower()]
        for d in distros:
            chk = subprocess.run(["wsl", "-d", d, "test", "-e", "/dev/kvm"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if chk.returncode == 0:
                return d
    except Exception:
        pass
    return ""


def is_wsl_qemu_vm(vm):
    if os.name != "nt" or not vm:
        return False
    v_dir = vm.get("path") or vm.get("config", {}).get("storage_dir", "")
    if v_dir and (is_host_qemu_vm({"path": v_dir}) or (uses_qemu() and not os.path.isfile(os.path.join(v_dir, "qemu.pid")) and uses_host_qemu(vm, v_dir, vm.get("config", {}).get("vm_engine", "")))):
        return False
    if v_dir and os.path.isfile(os.path.join(v_dir, "qemu.pid")):
        return True
    if vm.get("family") == "android" and bool(find_wsl_kvm_distro()):
        return True
    return False


def wsl_qemu_state(vm):
    v_dir = vm.get("path") or vm.get("config", {}).get("storage_dir", "")
    pid_file = os.path.join(v_dir, "qemu.pid")
    if not os.path.isfile(pid_file):
        return ""
    distro = vm.get("config", {}).get("wsl_distro") or find_wsl_kvm_distro()
    if not distro:
        return ""
    try:
        with open(pid_file, "r", encoding="utf-8") as f:
            pid = f.read().strip()
        if pid.isdigit():
            res = subprocess.run(["wsl", "-d", distro, "-u", "root", "kill", "-0", pid],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if res.returncode == 0:
                return "running"
    except Exception:
        pass
    for fn in ("qemu.pid", "ws.pid"):
        p = os.path.join(v_dir, fn)
        if os.path.isfile(p):
            try:
                os.remove(p)
            except OSError:
                pass
    return ""


def ensure_wsl_qemu(distro):
    qbin = "qemu-system-aarch64" if get_host_arch() == "arm64" else "qemu-system-x86_64"
    chk = subprocess.run(
        ["wsl", "-d", distro, "-u", "root", "--", "bash", "-c",
         f"command -v {qbin} >/dev/null && command -v qemu-img >/dev/null && command -v websockify >/dev/null && test -d /usr/share/novnc"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15
    )
    if chk.returncode == 0:
        return True
    print(tr('[*] WSL2 içine QEMU / noVNC paketleri kuruluyor (ilk seferde bir kez)...'))
    return run_stream([
        "wsl", "-d", distro, "-u", "root", "--", "bash", "-c",
        "DEBIAN_FRONTEND=noninteractive apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq qemu-system-x86 qemu-system-arm qemu-utils ovmf qemu-efi-aarch64 novnc websockify"
    ]) == 0


def get_ios_backend(vm):
    return vm.get("image") or vm.get("config", {}).get("image") or "vphone"


def _ios_pid_path(vm):
    v_dir = vm.get("path") or vm.get("config", {}).get("storage_dir", "")
    return os.path.join(v_dir, "vm.pid")


def _pid_alive(pid):
    if not pid or pid <= 0:
        return False
    if os.name == "nt":
        try:
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            h = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
            if not h:
                return False
            code = ctypes.c_ulong()
            ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
            ctypes.windll.kernel32.CloseHandle(h)
            return bool(ok and code.value == STILL_ACTIVE)
        except Exception:
            return False
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def ios_vm_state(vm):
    pid_file = _ios_pid_path(vm)
    if os.path.isfile(pid_file):
        try:
            with open(pid_file, "r", encoding="utf-8") as f:
                pid = int(f.read().strip())
            if _pid_alive(pid):
                return "running"
        except (OSError, ValueError):
            pass
        try:
            os.remove(pid_file)
        except OSError:
            pass
    return ""


def is_arm32(vm):
    return get_vm_arch(vm, vm.get("config")) == "arm32"


def _arm32_pid(vm):
    path = vm.get("path") or get_vm_storage_dir(vm)
    try:
        with open(os.path.join(path, "qemu.pid"), "r", encoding="utf-8") as f:
            pid = int(f.read().strip())
    except (OSError, ValueError):
        return 0
    return pid if _pid_alive(pid) else 0


def _find_arm32_firmware(qemu):
    """32-bit ARM UEFI dosyalarını (kod, değişken şablonu) döndürür."""
    qdir = os.path.dirname(os.path.realpath(qemu))
    dirs = ["/usr/share/AAVMF", "/usr/share/edk2/arm", "/usr/share/qemu",
            os.path.join(qdir, "share"), os.path.join(qdir, "..", "share", "qemu")]
    for d in dirs:
        for code, nvram in (("AAVMF32_CODE.fd", "AAVMF32_VARS.fd"), ("edk2-arm-code.fd", "edk2-arm-vars.fd"),
                            ("QEMU_EFI-pflash.raw", "vars-template-pflash.raw")):
            pair = (os.path.join(d, code), os.path.join(d, nvram))
            if all(os.path.isfile(p) for p in pair):
                return pair
    return None


def launch_arm32_vm(item, cfg):
    """32-bit ARM sistemini (Alpine netboot veya özel imaj) terminal penceresinde açar."""
    folder = cfg["storage_dir"]
    os.makedirs(folder, exist_ok=True)
    save_vm_config(item, cfg)
    if _arm32_pid({"path": folder}):
        print(tr('[i] Sistem zaten çalışıyor. Açık terminal penceresine bakın.'))
        return
    qemu = shutil.which("qemu-system-arm")
    if not qemu and os.name == "nt":
        guess = os.path.join(os.environ.get("ProgramFiles", "C:/Program Files"), "qemu", "qemu-system-arm.exe")
        qemu = guess if os.path.isfile(guess) else None
    if not qemu:
        print(tr('[!] qemu-system-arm bulunamadı. Linux: sudo apt install qemu-system-arm qemu-utils | Windows: qemu.org/download'))
        return
    cmd = [qemu, "-M", "virt", "-cpu", "cortex-a15",
           "-m", str(min(int(cfg.get("ram_gb", 1)), 2) * 1024), "-smp", str(min(int(cfg.get("cpu_cores", 2)), 4)),
           "-netdev", "user,id=net0", "-device", "virtio-net-device,netdev=net0",
           "-pidfile", os.path.join(folder, "qemu.pid"), "-nographic"]
    url = item.get("version") or cfg.get("version")
    disk = os.path.join(folder, "data.qcow2")
    disk_format = "qcow2"
    if item.get("family") == "custom" or url.lower().endswith(".iso"):
        firmware = _find_arm32_firmware(qemu)
        if not firmware:
            print(tr('[!] 32-bit ARM UEFI bulunamadı. Linux: sudo apt install qemu-efi-arm'))
            return
        nvram = os.path.join(folder, "efivars.fd")
        if not os.path.isfile(nvram):
            shutil.copyfile(firmware[1], nvram)
        cmd += ["-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={firmware[0]}",
                "-drive", f"if=pflash,format=raw,unit=1,file={nvram}"]
        ext = os.path.splitext(url.split("?")[0])[1].lower()
        if ext in (".qcow2", ".img"):
            disk = os.path.join(folder, "boot" + ext)
            disk_format = "qcow2" if ext == ".qcow2" else "raw"
            if not os.path.isfile(disk):
                _download_file(url, disk, progress=True, check_html=True, label="disk")
        else:
            iso = os.path.join(folder, "boot.iso")
            if not os.path.isfile(iso):
                _download_file(url, iso, progress=True, check_html=True, label="ISO")
            cmd += ["-device", "virtio-scsi-device",
                    "-drive", f"if=none,id=cd,format=raw,media=cdrom,readonly=on,file={iso}",
                    "-device", "scsi-cd,drive=cd,bootindex=1"]
    else:
        files = []
        for name in ("vmlinuz-lts", "initramfs-lts"):
            dest = os.path.join(folder, name)
            if not os.path.isfile(dest):
                _download_file(f"{url}/releases/armv7/netboot/{name}", dest, progress=True, label=name)
            files.append(dest)
        cmd += ["-kernel", files[0], "-initrd", files[1],
                "-append", f"console=ttyAMA0 ip=dhcp alpine_repo={url}/main modloop={url}/releases/armv7/netboot/modloop-lts"]
    qemu_img = shutil.which("qemu-img") or os.path.join(os.path.dirname(qemu), "qemu-img.exe")
    if not os.path.isfile(disk) and os.path.isfile(qemu_img):
        subprocess.run([qemu_img, "create", "-f", "qcow2", disk, f"{cfg.get('disk_gb', 8)}G"], check=False)
    if os.path.isfile(disk):
        cmd += ["-drive", f"if=none,format={disk_format},id=data,file={disk}",
                "-device", "virtio-blk-device,drive=data,bootindex=0"]
    if os.name == "nt":
        subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_CONSOLE)
    elif is_headless():
        print(tr('[*] TTY modu: 32-bit ARM konsolu başlatılıyor (çıkmak için Ctrl+A ardından X)...'))
        subprocess.run(cmd, check=False)
        return
    else:
        for term, flag in (("x-terminal-emulator", "-e"), ("gnome-terminal", "--"), ("konsole", "-e"),
                           ("xfce4-terminal", "-x"), ("xterm", "-e")):
            if shutil.which(term):
                subprocess.Popen([term, flag] + cmd)
                break
        else:
            print(tr('[*] GUI terminal bulunamadı; TTY konsolunda başlatılıyor (çıkmak için Ctrl+A ardından X)...'))
            subprocess.run(cmd, check=False)
            return
    print(tr('[+] 32-bit ARM sistemi ayrı bir terminal penceresinde başlatıldı.'))


def vm_state(docker, vm):
    if is_arm32(vm):
        return "running" if _arm32_pid(vm) else "off"
    if native_vm_state(vm) == "running":
        return "paused" if os.path.isfile(os.path.join(_native_dir(vm), ".paused")) else "running"
    if is_ios_vm(vm):
        return ios_vm_state(vm)
    if is_wsl_qemu_vm(vm):
        return wsl_qemu_state(vm)
    if is_host_qemu_vm(vm):
        if _native_read_pid(vm, NATIVE_QEMU_PID):
            return "paused" if os.path.isfile(os.path.join(_native_dir(vm), ".paused")) else "running"
        return ""
    return container_state(docker, get_container_name(vm))


_SSL_CTX = []


def _export_macos_keychain_certs():
    pem = os.path.join(HOME_DIR, ".macos_certs.pem")
    os.makedirs(HOME_DIR, exist_ok=True)
    res = subprocess.run(
        ["security", "find-certificate", "-a", "-p",
         "/System/Library/Keychains/SystemRootCertificates.keychain",
         "/Library/Keychains/System.keychain"],
        capture_output=True, text=True, timeout=15
    )
    if res.returncode == 0 and "BEGIN CERTIFICATE" in res.stdout:
        with open(pem, "w", encoding="utf-8") as f:
            f.write(res.stdout)
        return ssl.create_default_context(cafile=pem)
    return None


def _get_ssl_context():
    if _SSL_CTX:
        return _SSL_CTX[0]
    ctx = None
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        pass
    if ctx is None and sys.platform == "darwin":
        for ca in ("/etc/ssl/cert.pem", "/opt/homebrew/etc/openssl@3/cert.pem", "/usr/local/etc/openssl/cert.pem"):
            if os.path.isfile(ca):
                try:
                    ctx = ssl.create_default_context(cafile=ca)
                    break
                except Exception:
                    ctx = None
        if ctx is None:
            try:
                ctx = _export_macos_keychain_certs()
            except Exception:
                ctx = None
    if ctx is None:
        ctx = ssl.create_default_context()
    _SSL_CTX.append(ctx)
    return ctx


def _urlopen(req, timeout=20):
    try:
        return urllib.request.urlopen(req, timeout=timeout, context=_get_ssl_context())
    except Exception as e:
        if sys.platform == "darwin" and ("CERTIFICATE_VERIFY_FAILED" in str(e) or isinstance(e, ssl.SSLError)):
            try:
                kc_ctx = _export_macos_keychain_certs()
                if kc_ctx is not None:
                    _SSL_CTX[:] = [kc_ctx]
                    return urllib.request.urlopen(req, timeout=timeout, context=kc_ctx)
            except Exception:
                pass
        raise


def _github_latest_asset(repo, suffix):
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(url, headers={"User-Agent": "ZeroVM"})
    with _urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    for asset in data.get("assets", []):
        name = asset.get("name", "")
        if name.endswith(suffix):
            return name, asset.get("browser_download_url", "")
    return "", ""


def _fmt_bar(pct, width=20):
    filled = max(0, min(width, int(width * pct / 100)))
    return "█" * filled + "░" * (width - filled)


def _verify_downloaded_file(part, dest, expected_total=0, check_html=False, iso_check=None):
    if not os.path.isfile(part):
        raise ValueError(tr('[!] İndirilen dosya doğrulamadan geçemedi: {}').format("dosya yok"))
    size = os.path.getsize(part)
    if expected_total > 0 and size < expected_total:
        raise IOError(tr('[!] İndirme eksik kaldı ({} / {} bayt), parça korundu.').format(size, expected_total))
    if check_html:
        with open(part, "rb") as f:
            head = f.read(512).lstrip().lower()
        if head.startswith((b"<!doctype", b"<html")):
            os.remove(part)
            raise ValueError(tr('HTML sayfası döndü (doğrudan ISO değil)'))
    low = dest.lower()
    if low.endswith(".iso") and not (iso_check or is_valid_iso)(part):
        os.remove(part)
        raise ValueError(tr('[!] İndirilen dosya doğrulamadan geçemedi: {}').format("ISO9660"))
    if low.endswith(".zip"):
        try:
            with zipfile.ZipFile(part, "r") as zf:
                bad = zf.testzip()
                if bad is not None:
                    raise ValueError(f"ZIP CRC: {bad}")
        except Exception as e:
            os.remove(part)
            raise ValueError(tr('[!] İndirilen dosya doğrulamadan geçemedi: {}').format(e))
    if low.endswith(".exe"):
        with open(part, "rb") as f:
            if f.read(2) != b"MZ":
                os.remove(part)
                raise ValueError(tr('[!] İndirilen dosya doğrulamadan geçemedi: {}').format("EXE"))


def _download_with_curl(url, dest, progress=False, headers=None, check_html=False, label="", iso_check=None):
    bar = progress_state()
    curl = shutil.which("curl")
    if not curl:
        return False
    part = dest + ".part"
    cmd = [curl, "-fSL", "-C", "-", "--retry", "3", "--retry-delay", "2", "--connect-timeout", "20"]
    for k, v in (headers or {}).items():
        cmd.extend(["-H", f"{k}: {v}"])
    cmd.extend(["-o", part, url])
    stop_evt = threading.Event()
    if progress:
        done_mb = (os.path.getsize(part) // (1024 * 1024)) if os.path.isfile(part) else 0
        bar.update({"active": True, "label": label or os.path.basename(dest), "pct": 0, "done_mb": done_mb, "total_mb": 0})
        def _poll():
            while not stop_evt.wait(0.5):
                try:
                    mb = os.path.getsize(part) // (1024 * 1024)
                    bar.update({"active": True, "done_mb": mb})
                except OSError:
                    pass
        threading.Thread(target=_poll, daemon=True).start()
    try:
        rc = subprocess.run(cmd, check=False).returncode
    finally:
        stop_evt.set()
        if progress:
            bar["active"] = False
    if rc != 0 or not os.path.isfile(part):
        return False
    _verify_downloaded_file(part, dest, expected_total=0, check_html=check_html, iso_check=iso_check)
    os.replace(part, dest)
    return True


_DOWNLOAD_STOPS = {}
_DOWNLOAD_STOP_LOCK = threading.Lock()


class DownloadPausedError(Exception):
    """İndirme kullanıcı tarafından duraklatıldığında fırlatılır (.part/.seg korunur)."""


def _dl_actor_key(user=None):
    return (getattr(ACTOR, "user", "") or CURRENT_USER or "default") if user is None else (user or "default")


def request_download_stop(user=None):
    with _DOWNLOAD_STOP_LOCK:
        _DOWNLOAD_STOPS[_dl_actor_key(user)] = True


def clear_download_stop(user=None):
    with _DOWNLOAD_STOP_LOCK:
        _DOWNLOAD_STOPS.pop(_dl_actor_key(user), None)


def is_download_stopped(user=None):
    with _DOWNLOAD_STOP_LOCK:
        return bool(_DOWNLOAD_STOPS.get(_dl_actor_key(user)))


def _write_dl_meta(dest, url, label, total, done, status="downloading"):
    meta_path = dest + ".dl.json"
    try:
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump({"url": url, "label": label, "file": os.path.basename(dest),
                       "total": int(total or 0), "done": int(done or 0),
                       "status": status, "time": time.strftime("%Y-%m-%d %H:%M:%S")}, f)
    except OSError:
        pass


def _remove_dl_meta(dest):
    for ext in (".dl.json", ".seg"):
        p = dest + ext
        if os.path.exists(p):
            try:
                os.remove(p)
            except OSError:
                pass


def list_downloads(user=None):
    """Kullanıcıya ait aktif, duraklatılmış veya yarım kalmış ISO indirmelerini listeler."""
    target_user = user if user is not None else actor()
    out = []
    seen_dirs = set()
    try:
        vms = my_vms(get_installed_vms(*get_host_specs()), target_user)
    except Exception:
        vms = []
    vm_dirs = [(get_vm_id(v), v["name"], v["path"]) for v in vms if v.get("path")]
    for name, p in storage_children():
        if not target_user or owner_of(name) == target_user:
            vm_dirs.append((name, name, p))
    for vm_id, vm_name, v_dir in vm_dirs:
        if not os.path.isdir(v_dir) or v_dir in seen_dirs:
            continue
        seen_dirs.add(v_dir)
        try:
            names = os.listdir(v_dir)
        except OSError:
            continue
        stems = set()
        for n in names:
            if n.endswith(".dl.json"):
                stems.add(n[:-8])
            elif n.endswith(".part"):
                stems.add(n[:-5])
        for stem in sorted(stems):
            dest = os.path.join(v_dir, stem)
            part = dest + ".part"
            seg_file = dest + ".seg"
            meta_file = dest + ".dl.json"
            if not (os.path.isfile(part) or os.path.isfile(meta_file)):
                continue
            meta = {}
            if os.path.isfile(meta_file):
                try:
                    with open(meta_file, "r", encoding="utf-8") as f:
                        meta = json.load(f)
                except Exception:
                    meta = {}
            total = int(meta.get("total") or 0)
            done = int(meta.get("done") or 0)
            if os.path.isfile(seg_file) and total > 0:
                try:
                    with open(seg_file, "r", encoding="utf-8") as sf:
                        done_segs = set(json.load(sf))
                    chunk_size = 8 * 1024 * 1024
                    n_segs = (total + chunk_size - 1) // chunk_size
                    done = sum(min(chunk_size, total - i * chunk_size) for i in done_segs if 0 <= i < n_segs)
                except Exception:
                    pass
            elif os.path.isfile(part) and (not total or os.path.getsize(part) != total):
                done = os.path.getsize(part)
            bar = progress_state(target_user)
            lbl = meta.get("label") or vm_name
            active = bool(bar.get("active") and str(bar.get("label", "")).startswith(lbl))
            if active and bar.get("total_mb"):
                done_mb = int(bar.get("done_mb") or 0)
                total_mb = int(bar.get("total_mb") or 0)
                pct = int(bar.get("pct") or 0)
                status = "downloading"
            else:
                done_mb = done // (1024 * 1024)
                total_mb = total // (1024 * 1024)
                pct = min(99, int(done * 100 / total)) if total > 0 else 0
                status = "paused" if meta.get("status") == "paused" or not active else "downloading"
            out.append({
                "vm_id": vm_id, "vm_name": vm_name, "file": stem, "path": v_dir,
                "url": meta.get("url", ""), "done_mb": done_mb, "total_mb": total_mb,
                "pct": pct, "status": status, "active": active, "time": meta.get("time", "")
            })
    return out


def cancel_download_files(v_dir, file_name):
    """Yarım kalan indirme dosyalarını (.part, .seg, .dl.json, .arc) temizler."""
    dest = os.path.join(v_dir, file_name)
    for suf in (".part", ".seg", ".dl.json", ".arc"):
        p = dest + suf
        if os.path.isfile(p):
            try:
                os.remove(p)
            except OSError:
                pass


def _download_segmented(url, dest, total, progress=False, headers=None, check_html=False, label="", timeout=120, iso_check=None):
    """Büyük dosyaları 8 paralel bağlantı ile indirir; kesilirse kaldığı segmentten devam eder."""
    part = dest + ".part"
    seg_file = dest + ".seg"
    chunk_size = 8 * 1024 * 1024
    segments = [(s, min(s + chunk_size - 1, total - 1)) for s in range(0, total, chunk_size)]
    done_set = set()
    if os.path.isfile(part) and os.path.getsize(part) == total and os.path.isfile(seg_file):
        try:
            with open(seg_file, "r", encoding="utf-8") as sf:
                done_set = set(json.load(sf))
        except Exception:
            done_set = set()
    else:
        with open(part, "wb") as f:
            f.truncate(total)
        done_set = set()

    pending = [i for i in range(len(segments)) if i not in done_set]
    completed_bytes = sum(segments[i][1] - segments[i][0] + 1 for i in done_set if 0 <= i < len(segments))
    active_bytes = {}
    lock = threading.Lock()
    bar = progress_state()
    start_t = time.time()
    log_step = (10 * 1024 * 1024) if total < 300 * 1024 * 1024 else (25 * 1024 * 1024)
    next_log = [((completed_bytes // log_step) + 1) * log_step]
    if progress and completed_bytes > 0:
        print(tr('[*] Kaldığı yerden devam ediliyor ({} MB)...').format(completed_bytes // (1024 * 1024)))
    _write_dl_meta(dest, url, label or os.path.basename(dest), total, completed_bytes, "downloading")

    def update_bar(force=False):
        if not progress:
            return
        with lock:
            cur = completed_bytes + sum(active_bytes.values())
            done_mb = cur // (1024 * 1024)
            total_mb = total // (1024 * 1024)
            pct = min(99, int(cur * 100 / total)) if total > 0 else 0
            elapsed = max(0.2, time.time() - start_t)
            speed = (cur / (1024 * 1024)) / elapsed
            bar.update({"active": True, "label": f"{label or os.path.basename(dest)} ({speed:.1f} MB/s)",
                        "pct": pct, "done_mb": done_mb, "total_mb": total_mb})
            if force or cur >= next_log[0]:
                print(f"[*] [{_fmt_bar(pct)}] {pct:3d}% ({done_mb} / {total_mb} MB | {speed:.1f} MB/s)")
                next_log[0] = cur + log_step

    dl_user = _dl_actor_key()
    parsed = urllib.parse.urlsplit(url)
    path_q = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
    tlocal = threading.local()

    def _open_keepalive_resp(s, e, req_h):
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return None
        conn = getattr(tlocal, "conn", None)
        if conn is None:
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(parsed.hostname, port, timeout=timeout, context=_get_ssl_context())
            else:
                conn = http.client.HTTPConnection(parsed.hostname, port, timeout=timeout)
            tlocal.conn = conn
        conn.request("GET", path_q, headers={**req_h, "Connection": "keep-alive"})
        resp = conn.getresponse()
        if resp.status in (301, 302, 303, 307, 308):
            resp.read()
            try:
                conn.close()
            except Exception:
                pass
            tlocal.conn = None
            return None
        return resp

    def _read_range_resp(resp, idx, s, e):
        pos = s
        written = 0
        with open(part, "r+b") as f:
            f.seek(s)
            while pos <= e:
                if is_download_stopped(dl_user):
                    raise DownloadPausedError(tr('[i] İndirme duraklatıldı (kaldığı yerden devam edilebilir).'))
                buf = resp.read(min(64 * 1024, e - pos + 1))
                if not buf:
                    break
                f.write(buf)
                n = len(buf)
                pos += n
                written += n
                with lock:
                    active_bytes[idx] = written
                update_bar()
        if pos <= e:
            raise OSError("Eksik segment")

    def fetch_seg(idx):
        s, e = segments[idx]
        for att in range(4):
            if is_download_stopped(dl_user):
                raise DownloadPausedError(tr('[i] İndirme duraklatıldı (kaldığı yerden devam edilebilir).'))
            try:
                req_h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                         "Range": f"bytes={s}-{e}"}
                if headers:
                    req_h.update(headers)
                r = None
                try:
                    r = _open_keepalive_resp(s, e, req_h)
                except Exception:
                    conn = getattr(tlocal, "conn", None)
                    if conn is not None:
                        try:
                            conn.close()
                        except Exception:
                            pass
                        tlocal.conn = None
                    r = None
                if r is not None:
                    try:
                        if r.status not in (200, 206):
                            raise OSError(f"HTTP {r.status}")
                        _read_range_resp(r, idx, s, e)
                        if (r.getheader("Connection") or "").lower() == "close" or r.status == 200:
                            conn = getattr(tlocal, "conn", None)
                            if conn is not None:
                                try:
                                    conn.close()
                                except Exception:
                                    pass
                                tlocal.conn = None
                    except Exception:
                        conn = getattr(tlocal, "conn", None)
                        if conn is not None:
                            try:
                                conn.close()
                            except Exception:
                                pass
                            tlocal.conn = None
                        raise
                else:
                    req = urllib.request.Request(url, headers=req_h)
                    with _urlopen(req, timeout=timeout) as ur:
                        if getattr(ur, "status", 200) not in (200, 206):
                            raise OSError(f"HTTP {ur.status}")
                        _read_range_resp(ur, idx, s, e)
                with lock:
                    active_bytes.pop(idx, None)
                    done_set.add(idx)
                    nonlocal completed_bytes
                    completed_bytes += (e - s + 1)
                    with open(seg_file, "w", encoding="utf-8") as sf:
                        json.dump(list(done_set), sf)
                return
            except DownloadPausedError:
                with lock:
                    active_bytes.pop(idx, None)
                raise
            except Exception:
                with lock:
                    active_bytes.pop(idx, None)
                if is_download_stopped(dl_user):
                    raise DownloadPausedError(tr('[i] İndirme duraklatıldı (kaldığı yerden devam edilebilir).'))
                if att == 3:
                    raise
                time.sleep(1.5)

    update_bar()
    workers = 4 if total < 256 * 1024 * 1024 else 8
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(fetch_seg, i) for i in pending]
            for fut in concurrent.futures.as_completed(futs):
                fut.result()
    except (DownloadPausedError, KeyboardInterrupt):
        _write_dl_meta(dest, url, label or os.path.basename(dest), total, completed_bytes, "paused")
        raise DownloadPausedError(tr('[i] İndirme duraklatıldı (kaldığı yerden devam edilebilir).'))

    if progress:
        total_mb = total // (1024 * 1024)
        elapsed = max(0.2, time.time() - start_t)
        speed = (total / (1024 * 1024)) / elapsed
        bar.update({"active": True, "label": label or os.path.basename(dest), "pct": 100, "done_mb": total_mb, "total_mb": total_mb})
        print(f"[*] [{_fmt_bar(100)}] 100% ({total_mb} / {total_mb} MB | {speed:.1f} MB/s)")
    _verify_downloaded_file(part, dest, expected_total=total, check_html=check_html, iso_check=iso_check)
    os.replace(part, dest)
    _remove_dl_meta(dest)


def _download_file(url, dest, progress=False, headers=None, check_html=False, label="", timeout=120, retries=3, iso_check=None):
    clear_download_stop()
    bar = progress_state()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    try:
        probe_h = {"User-Agent": ua, "Range": "bytes=0-0"}
        if headers:
            probe_h.update(headers)
        with _urlopen(urllib.request.Request(url, headers=probe_h), timeout=20) as pr:
            if check_html and "text/html" in (pr.headers.get("Content-Type") or "").lower():
                raise ValueError(tr('HTML sayfası döndü (doğrudan ISO değil)'))
            cr = pr.headers.get("Content-Range") or ""
            if getattr(pr, "status", 200) == 206 and "/" in cr:
                total = int(cr.rsplit("/", 1)[1])
                if total >= 16 * 1024 * 1024:
                    final_url = pr.geturl() or url
                    try:
                        _download_segmented(final_url, dest, total, progress=progress, headers=headers,
                                            check_html=check_html, label=label, timeout=timeout, iso_check=iso_check)
                    finally:
                        bar["active"] = False
                    return
    except (ValueError, DownloadPausedError):
        raise
    except Exception:
        pass
    last_err = None
    for attempt in range(retries):
        existing = os.path.getsize(part) if os.path.isfile(part) else 0
        req_headers = {"User-Agent": ua}
        if headers:
            req_headers.update(headers)
        if existing > 0:
            req_headers["Range"] = f"bytes={existing}-"
            if progress:
                print(tr('[*] Kaldığı yerden devam ediliyor ({} MB)...').format(existing // (1024 * 1024)))
        req = urllib.request.Request(url, headers=req_headers)
        expected_total = 0
        try:
            try:
                r_ctx = _urlopen(req, timeout=timeout)
            except urllib.error.HTTPError as e:
                if e.code == 416 and existing > 0:
                    _verify_downloaded_file(part, dest, expected_total=0, check_html=check_html, iso_check=iso_check)
                    os.replace(part, dest)
                    return
                raise
            except Exception as e:
                if ("CERTIFICATE_VERIFY_FAILED" in str(e) or isinstance(e, ssl.SSLError)) and _download_with_curl(
                    url, dest, progress=progress, headers=headers, check_html=check_html, label=label, iso_check=iso_check
                ):
                    return
                raise
            with r_ctx as r:
                if check_html and "text/html" in (r.headers.get("Content-Type") or "").lower():
                    if os.path.exists(part):
                        os.remove(part)
                    raise ValueError(tr('HTML sayfası döndü (doğrudan ISO değil)'))
                status = getattr(r, "status", 200)
                cl = int(r.headers.get("Content-Length") or 0)
                cr = r.headers.get("Content-Range") or ""
                if status == 206 and "/" in cr:
                    try:
                        expected_total = int(cr.rsplit("/", 1)[1])
                    except ValueError:
                        expected_total = existing + cl if cl > 0 else 0
                    mode, done = "ab", existing
                else:
                    expected_total = cl
                    mode, done = "wb", 0
                _write_dl_meta(dest, url, label or os.path.basename(dest), expected_total, done, "downloading")
                with open(part, mode) as f:
                    if not progress:
                        while True:
                            if is_download_stopped():
                                _write_dl_meta(dest, url, label or os.path.basename(dest), expected_total, done, "paused")
                                raise DownloadPausedError(tr('[i] İndirme duraklatıldı (kaldığı yerden devam edilebilir).'))
                            chunk = r.read(1024 * 1024)
                            if not chunk:
                                break
                            f.write(chunk)
                            done += len(chunk)
                    else:
                        total = expected_total
                        next_log = ((done // (25 * 1024 * 1024)) + 1) * 25 * 1024 * 1024
                        bar.update({"active": True, "label": label or os.path.basename(dest),
                                         "pct": min(99, int(done * 100 / total)) if total > 0 else 0,
                                         "done_mb": done // (1024 * 1024), "total_mb": total // (1024 * 1024)})
                        while True:
                            if is_download_stopped():
                                _write_dl_meta(dest, url, label or os.path.basename(dest), expected_total, done, "paused")
                                raise DownloadPausedError(tr('[i] İndirme duraklatıldı (kaldığı yerden devam edilebilir).'))
                            chunk = r.read(1024 * 1024)
                            if not chunk:
                                break
                            f.write(chunk)
                            done += len(chunk)
                            done_mb = done // (1024 * 1024)
                            total_mb = total // (1024 * 1024)
                            pct = min(99, int(done * 100 / total)) if total > 0 else 0
                            bar.update({"active": True, "label": label or os.path.basename(dest), "pct": pct, "done_mb": done_mb, "total_mb": total_mb})
                            if done >= next_log:
                                if total > 0:
                                    print(f"[*] [{_fmt_bar(pct)}] {pct:3d}% ({done_mb} / {total_mb} MB)")
                                else:
                                    print(tr('[*] İndiriliyor: {} MB').format(done_mb))
                                next_log += 25 * 1024 * 1024
                        done_mb = done // (1024 * 1024)
                        total_mb = total // (1024 * 1024) if total > 0 else done_mb
                        bar.update({"active": True, "pct": 100, "done_mb": done_mb, "total_mb": total_mb})
                        print(f"[*] [{_fmt_bar(100)}] 100% ({done_mb} / {total_mb} MB)")
            _verify_downloaded_file(part, dest, expected_total=expected_total, check_html=check_html, iso_check=iso_check)
            os.replace(part, dest)
            _remove_dl_meta(dest)
            return
        except (DownloadPausedError, KeyboardInterrupt):
            _write_dl_meta(dest, url, label or os.path.basename(dest), expected_total, done if 'done' in locals() else existing, "paused")
            raise DownloadPausedError(tr('[i] İndirme duraklatıldı (kaldığı yerden devam edilebilir).'))
        except ValueError:
            raise
        except Exception as e:
            last_err = e
            if attempt < retries - 1:
                time.sleep(2)
                continue
            raise last_err
        finally:
            bar["active"] = False


def find_vphone_cmd():
    if os.name == "nt":
        candidates = [
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "vphone-windows", "vphone.cmd"),
            os.path.join(TOOLS_ROOT, "vphone-windows", "app", "vphone.cmd"),
        ]
        for c in candidates:
            if c and os.path.isfile(c):
                return c
        return shutil.which("vphone.cmd") or ""
    for c in (os.path.join(TOOLS_ROOT, "vphone-linux"), shutil.which("qemu-vphone") or ""):
        if c and os.path.exists(c):
            return c
    return ""


def install_vphone_windows():
    try:
        name, url = _github_latest_asset("atomsprout/vphone-windows", "-setup.exe")
        if not url:
            print(tr('[!] {} indirilemedi: {}').format("vphone-windows", "release asset not found"))
            return ""
        print(tr('[*] {} indiriliyor: {}').format("vphone-windows", url))
        setup_exe = os.path.join(TOOLS_ROOT, "downloads", name)
        _download_file(url, setup_exe, progress=True, label="vphone-windows")
        subprocess.run([setup_exe, "/SILENT"], check=False)
        cmd = find_vphone_cmd()
        if cmd:
            print(tr('[+] {} kurulumu tamamlandı.').format("vphone-windows"))
        return cmd
    except Exception as e:
        print(tr('[!] {} indirilemedi: {}').format("vphone-windows", e))
        return ""


def find_qemu_ios_exe():
    base = os.path.join(TOOLS_ROOT, "qemu-ios")
    if os.path.isdir(base):
        for root, _, files in os.walk(base):
            for fn in ("iOS-Emulator.exe", "qemu-system-arm.exe", "qemu-system-arm"):
                if fn in files:
                    return os.path.join(root, fn)
    return shutil.which("qemu-system-arm") or ""


def install_qemu_ios():
    try:
        name, url = _github_latest_asset("mada-02/iOS-Emulator", ".zip")
        if not url:
            print(tr('[!] {} indirilemedi: {}').format("qemu-ios", "release asset not found"))
            return ""
        print(tr('[*] {} indiriliyor: {}').format("qemu-ios", url))
        zip_path = os.path.join(TOOLS_ROOT, "downloads", name)
        _download_file(url, zip_path, progress=True, label="qemu-ios")
        dest = os.path.join(TOOLS_ROOT, "qemu-ios")
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(dest)
        exe = find_qemu_ios_exe()
        if exe:
            print(tr('[+] {} kurulumu tamamlandı.').format("qemu-ios"))
        return exe
    except Exception as e:
        print(tr('[!] {} indirilemedi: {}').format("qemu-ios", e))
        return ""


def container_state(docker, name):
    """running, paused, exited ... ; konteyner yoksa boş metin."""
    try:
        res = subprocess.run(docker + ["inspect", "-f", "{{.State.Status}}", name], capture_output=True, text=True)
    except OSError:
        return ""
    return res.stdout.strip() if res.returncode == 0 else ""


@logged("power", 1)
def power_action(docker, vm, action):
    """action: stop, kill, pause, unpause"""
    messages = {"stop": tr('güvenli şekilde kapatılıyor (2 dakikaya kadar sürebilir)'), "kill": tr('zorla kapatılıyor'),
                "pause": tr('duraklatılıyor'), "unpause": tr('devam ettiriliyor')}
    if action in ("stop", "kill") and vm.get("engine") == "docker-osx":
        remove_docker_osx_proxy(docker, get_container_name(vm))
    if is_arm32(vm):
        pid = _arm32_pid(vm)
        if action in ("pause", "unpause") or not pid:
            print(tr('[i] 32-bit ARM sistemi için bu işlem yapılamıyor.'))
            return False
        os.kill(pid, 15)
        for _ in range(50):
            if not _arm32_pid(vm):
                break
            time.sleep(0.2)
        print(tr('[+] Tamam.'))
        return True
    if native_backend(vm, docker) == "native":
        print(f"[*] {vm['name']} {messages[action]}...")
        ok = native_power_action(vm, action)
        print(tr('[+] Tamam.') if ok else tr('[!] İşlem başarısız.'))
        return ok
    if is_wsl_qemu_vm(vm):
        if action in ("pause", "unpause"):
            print(tr('[i] Duraklatma/Devam Ettirme WSL2 KVM VM için desteklenmiyor.'))
            return False
        print(f"[*] {vm['name']} {messages[action]}...")
        distro = vm.get("config", {}).get("wsl_distro") or find_wsl_kvm_distro()
        sig = "-9" if action == "kill" else "-15"
        if distro:
            for fn in ("qemu.pid", "ws.pid", "wsl.pid"):
                pf = os.path.join(vm["path"], fn)
                if os.path.isfile(pf):
                    try:
                        with open(pf, "r", encoding="utf-8") as f:
                            pid = f.read().strip()
                        if pid.isdigit():
                            subprocess.run(["wsl", "-d", distro, "-u", "root", "kill", sig, pid],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    except Exception:
                        pass
                    try:
                        os.remove(pf)
                    except OSError:
                        pass
        print(tr('[+] Tamam.'))
        return True
    if is_ios_vm(vm):
        if action in ("pause", "unpause"):
            print(tr('[i] Duraklatma/Devam Ettirme yerel iOS VM için desteklenmiyor.'))
            return False
        print(f"[*] {vm['name']} {messages[action]}...")
        backend = get_ios_backend(vm)
        pid_file = _ios_pid_path(vm)
        pid = 0
        if os.path.isfile(pid_file):
            try:
                with open(pid_file, "r", encoding="utf-8") as f:
                    pid = int(f.read().strip())
            except (OSError, ValueError):
                pid = 0
        if action == "stop" and backend == "vphone" and os.name == "nt":
            vcmd = find_vphone_cmd()
            if vcmd:
                subprocess.run(["cmd", "/c", vcmd, "-Stop"], capture_output=True, text=True)
        if pid and _pid_alive(pid):
            if os.name == "nt":
                args = ["taskkill", "/T", "/PID", str(pid)]
                if action == "kill":
                    args.insert(1, "/F")
                subprocess.run(args, capture_output=True, text=True)
            else:
                os.kill(pid, signal.SIGKILL if action == "kill" else signal.SIGTERM)
        if os.path.isfile(pid_file):
            try:
                os.remove(pid_file)
            except OSError:
                pass
        print(tr('[+] Tamam.'))
        return True
    if is_android_host():
        if action in ("pause", "unpause") and os.path.isfile(os.path.join(_native_dir(vm), NATIVE_QMP_SOCK)):
            print(f"[*] {vm['name']} {messages[action]}...")
            ok = native_power_action(vm, action)
            print(tr('[+] Tamam.') if ok else tr('[!] İşlem başarısız.'))
            return ok
        if action in ("pause", "unpause"):
            print(tr('[i] Duraklatma/Devam Ettirme Termux QEMU için desteklenmiyor.'))
            return False
        if action == "stop" and os.path.isfile(os.path.join(_native_dir(vm), NATIVE_QMP_SOCK)):
            return native_power_action(vm, "stop")
        pid = _native_read_pid(vm, NATIVE_QEMU_PID)
        if pid:
            try:
                os.kill(pid, signal.SIGKILL if action == "kill" else signal.SIGTERM)
            except OSError:
                if has_android_root() and shutil.which("su"):
                    sig = "-9" if action == "kill" else "-15"
                    subprocess.run(["su", "-c", f"kill {sig} {pid}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _native_clear_pids(vm)
        print(tr('[+] Tamam.'))
        return True
    if is_host_qemu_vm(vm):
        print(f"[*] {vm['name']} {messages[action]}...")
        ok = native_power_action(vm, action)
        print(tr('[+] Tamam.') if ok else tr('[!] İşlem başarısız.'))
        return ok
    print(f"[*] {vm['name']} {messages[action]}...")
    res = subprocess.run(docker + [action, get_container_name(vm)], capture_output=True, text=True)
    print(tr('[+] Tamam.') if res.returncode == 0 else f"[!] {res.stderr.strip()}")
    return res.returncode == 0


@logged("restart", 2)
def restart_vm(docker, kvm, vm):
    """Kapatıp yeniden oluşturur; değişen ayarlar da uygulanır."""
    if native_backend(vm, docker) == "native":
        if not native_power_action(vm, "stop"):
            return False
        return launch_native_vm(vm, vm["config"], "1")
    state = vm_state(docker, vm)
    if state == "paused":
        power_action(docker, vm, "unpause")
    if state in ("running", "paused", "restarting"):
        if not power_action(docker, vm, "stop"):
            power_action(docker, vm, "kill")
        if os.name == "nt":
            time.sleep(0.3)
    return launch_container(kvm, vm, vm["config"], capture_errors=True)


def get_shared_dir(vm):
    path = os.path.join(SHARED_ROOT, get_vm_id(vm))
    os.makedirs(path, exist_ok=True)
    return path


def unique_path(folder, name):
    """Var olan dosyanın üzerine yazmamak için 'ad (1)' biçiminde yeni yol üretir."""
    stem, ext = os.path.splitext(name)
    path, n = os.path.join(folder, name), 1
    while os.path.lexists(path):
        path = os.path.join(folder, f"{stem} ({n}){ext}")
        n += 1
    return path


def skip_links(folder, names):
    return [n for n in names if os.path.islink(os.path.join(folder, n))]


def copy_items(paths, folder):
    for src in paths:
        src = os.path.abspath(src)
        if os.path.islink(src) or not os.path.exists(src):
            print(tr('[!] Atlandı (bulunamadı veya kısayol): {}').format(src))
            continue
        dest = unique_path(folder, os.path.basename(src))
        if os.path.isdir(src):
            if os.path.commonpath([src, os.path.abspath(folder)]) == src:
                print(tr('[!] Atlandı (hedefi içeriyor): {}').format(src))
                continue
            shutil.copytree(src, dest, ignore=skip_links)
        else:
            shutil.copy2(src, dest)
        print(tr('[+] Kopyalandı: {}').format(dest))


def shared_help(vm):
    family = vm["family"]
    if family == "windows":
        how = tr("Windows içinde Dosya Gezgini'ne \\\\host.lan\\Data yazın.")
    elif family == "macos":
        how = tr("macOS Terminal'de 'sudo -S mount_9p shared' çalıştırın, sonra Finder > Git > Bilgisayar.")
    elif family == "bsd":
        how = tr('BSD sistemlerde paylaşımlı klasör bu programda desteklenmiyor.')
    elif family == "android":
        how = tr('Android root terminalinde: su -c "mkdir -p /mnt/shared && mount -t 9p -o trans=virtio shared /mnt/shared"')
    else:
        how = tr('Linux içinde: sudo mkdir -p /mnt/shared && sudo mount -t 9p -o trans=virtio shared /mnt/shared')
    return (tr('Bilgisayarınızdaki klasör: {}\n{}\nSistem bu özellikten önce başlatıldıysa bir kez yeniden başlatın.').format(get_shared_dir(vm), how))


def open_folder(path):
    print(tr('[i] Klasör: {}').format(path))
    if is_headless():
        return
    try:
        if os.name == "nt":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        print(tr('[!] Klasör açılamadı: {}').format(e))


BACKUP_LOCK = ".backup.lock"


def backup_running(item):
    folder = item.get("path") or get_vm_storage_dir(item) or ""
    try:
        with open(os.path.join(folder, BACKUP_LOCK), "r", encoding="utf-8") as f:
            return _pid_alive(int(f.read()))
    except (OSError, ValueError):
        return False


@logged("backup", 1)
def backup_vm(docker, vm, dest):
    if disk_in_container(vm):
        return False
    if vm_state(docker, vm) in ("running", "paused", "restarting"):
        print(tr('[!] Yedek almadan önce sistemi kapatın.'))
        return False
    src, dest = os.path.abspath(vm["path"]), os.path.abspath(dest)
    if os.path.commonpath([src, dest]) == src:
        print(tr('[!] Yedek, sistemin kendi klasörüne kaydedilemez.'))
        return False
    print(tr('[*] Yedek alınıyor ({} GB, zaman alabilir): {}').format(vm['size_gb'], dest))
    part = dest + ".part"
    lock = os.path.join(src, BACKUP_LOCK)
    try:
        with open(lock, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
        with tarfile.open(part, "w") as tar:
            tar.add(src, arcname=get_vm_id(vm),
                    filter=lambda m: None if os.path.basename(m.name) == BACKUP_LOCK else m)
        os.replace(part, dest)
    finally:
        if os.path.exists(lock):
            os.remove(lock)
        if os.path.exists(part):
            os.remove(part)
    print(tr('[+] Yedek hazır.'))
    return True


@logged("restore", 0)
def restore_vm(archive, user=None):
    user = user or actor() or _account_settings().get("owners", {}).get("backup:" + os.path.basename(archive)) or admin_user()
    os.makedirs(DEFAULT_STORAGE_ROOT, exist_ok=True)
    with tarfile.open(archive) as tar:
        members = tar.getmembers()
        tops = {m.name.split("/")[0] for m in members}
        vm_id = tops.pop() if len(tops) == 1 else ""
        safe = re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", vm_id) and all(
            (m.isfile() or m.isdir()) and ".." not in m.name.split("/") for m in members)
        if not safe:
            print(tr('[!] Bu dosya geçerli bir ZeroVM yedeği değil.'))
            return False
        source_id = vm_id
        if not id_free(vm_id, user):
            n = 1
            vm_id = f"{source_id}_u_{user}"
            while not id_free(vm_id, user) or any(map(os.path.exists, vm_dir_candidates(vm_id))):
                n += 1
                vm_id = f"{source_id}_u_{user}{n}"
        engine = "qemu" if any(m.name in (f"{source_id}/{QEMU_MARKER}", f"{source_id}/efivars.fd") for m in members) else "docker"
        target = os.path.join(DEFAULT_STORAGE_ROOT, engine, vm_id)
        reg = load_registry()
        if any(map(os.path.exists, vm_dir_candidates(vm_id))) or os.path.exists(reg.get(vm_id, target)):
            print(tr('[!] Bu sistem zaten mevcut. Geri yüklemek için önce silin.'))
            return False
        print(tr('[*] Yedek açılıyor, bu işlem zaman alabilir...'))
        with tempfile.TemporaryDirectory(dir=DEFAULT_STORAGE_ROOT) as tmp:
            if hasattr(tarfile, "data_filter"):
                tar.extractall(tmp, filter="data")
            else:
                tar.extractall(tmp)
            extracted = os.path.join(tmp, source_id)
            cfg_path = os.path.join(extracted, "config.json")
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                if cfg["image"] not in KNOWN_IMAGES:
                    raise ValueError(tr('tanınmayan Docker imajı'))
            except (OSError, ValueError, KeyError, TypeError) as e:
                print(tr('[!] Yedekteki ayar dosyası kullanılamıyor: {}').format(e))
                return False
            cfg["storage_dir"] = target
            if vm_id != source_id:
                assign_free_ports(cfg, get_installed_vms(*get_host_specs()))
            with open(cfg_path, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=4)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.rename(extracted, target)
    update_registry(vm_id, target)
    set_owner(vm_id, user)
    print(tr('[+] Geri yüklendi: {}').format(cfg.get('name', vm_id)))
    return True


def show_logs(docker, vm):
    if native_vm_state(vm) == "running":
        native_logs(vm)
        return
    if is_ios_vm(vm):
        chunks = []
        for log_name in ("qemu.err.log", "serial.log"):
            p = os.path.join(vm["path"], log_name)
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8", errors="replace") as f:
                        tail = f.readlines()[-60:]
                    if tail:
                        chunks.append(f"--- {log_name} ---\n" + "".join(tail).strip())
                except OSError:
                    pass
        print("\n\n".join(chunks) or tr('(günlük boş)'))
        return
    if is_wsl_qemu_vm(vm):
        p = os.path.join(vm["path"], "qemu.log")
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    print("".join(f.readlines()[-60:]).strip() or tr('(günlük boş)'))
                return
            except OSError:
                pass
        print(tr('(günlük boş)'))
        return
    if is_host_qemu_vm(vm):
        native_logs(vm)
        return
    res = subprocess.run(docker + ["logs", "--tail", "60", get_container_name(vm)],
                         capture_output=True, text=True, errors="replace")
    print((res.stdout + res.stderr).strip() or tr('(günlük boş)'))


def show_stats(docker):
    lines = [line for line in (native_stats_line(vm) for vm in get_installed_vms(*get_host_specs())) if line]
    try:
        res = subprocess.run(docker + ["stats", "--no-stream", "--format",
                                       "{{.Name}} | CPU {{.CPUPerc}} | RAM {{.MemUsage}}"], capture_output=True, text=True)
        lines += [line for line in res.stdout.splitlines() if line.startswith("zerovm-")]
    except OSError:
        pass
    if CURRENT_USER:  # terminal: yalnızca kendi sistemleri
        own = {get_vm_id(v): v["name"] for v in my_vms(get_installed_vms(*get_host_specs()), CURRENT_USER)}
        lines = [line for line in lines if any(
            line.startswith((f"zerovm-{i} |", f"{n} |", f"{i} |")) for i, n in own.items())]
    print("\n".join(lines) or tr('[i] Çalışan ZeroVM sistemi yok.'))


def vm_info(docker, vm):
    c = vm["config"]
    state = vm_state(docker, vm) or tr('kapalı')
    hw_line = format_qemu_hw_summary(c, vm)
    return (tr('{} ({})\nDurum: {}\nDonanım: {} GB RAM, {} CPU, {} GB disk\n{}: {}\nPortlar: web {}, RDP {}, VNC {}\nKullanılan alan: {} GB\nDizin: {}\n{}').format(vm['name'], get_family_label(vm['family']), state, c['ram_gb'], c['cpu_cores'], c['disk_gb'], tr('QEMU Donanım'), hw_line, c['web_port'], c.get('rdp_port'), c.get('vnc_port'), vm['size_gb'], vm['path'], tr(vm.get('hint') or ''))).strip()


def open_web(docker, vm):
    if is_arm32(vm):
        print(tr('[i] 32-bit ARM sistemi terminal penceresinde çalışır, tarayıcı ekranı yoktur.'))
        return
    if vm.get("engine") == "docker-osx":
        if container_state(docker, get_container_name(vm)) != "running":
            print(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
            return
        open_docker_osx_web(docker, vm, vm["config"])
        return
    if native_vm_state(vm) == "running":
        port = vm["config"]["web_port"]
        lan_u = f"http://{get_lan_ip()}:{port}/vnc.html?autoconnect=1&resize=scale" if vm["config"].get("lan_access") else None
        open_url(f"http://127.0.0.1:{port}/vnc.html?autoconnect=1&resize=scale", lan_url=lan_u)
        return
    if is_ios_vm(vm):
        print(tr('[i] iOS sanal makineleri tarayıcı yerine yerel GPU penceresinde (Vulkan/OpenGL) açılır.'))
        return
    if is_wsl_qemu_vm(vm):
        if wsl_qemu_state(vm) != "running":
            print(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
            return
        port = vm["config"]["web_port"]
        open_url(f"http://127.0.0.1:{port}/vnc.html?autoconnect=1&resize=scale")
        return
    if is_host_qemu_vm(vm):
        if not _native_read_pid(vm, NATIVE_QEMU_PID):
            print(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
            return
        cfg = vm["config"]
        port = cfg["web_port"]
        lan = bool(cfg.get("lan_access"))
        if not _native_read_pid(vm, NATIVE_WS_PID):
            bind_host = "0.0.0.0" if lan else "127.0.0.1"
            _start_builtin_novnc_proxy(bind_host, port, cfg.get("vnc_port", DEFAULT_VNC_PORT + 1), vm.get("name", "ZeroVM"), vm["path"], vm)
        lan_u = f"http://{get_lan_ip()}:{port}/vnc.html?autoconnect=1&resize=scale" if lan else None
        open_url(f"http://127.0.0.1:{port}/vnc.html?autoconnect=1&resize=scale", lan_url=lan_u)
        return
    name = get_container_name(vm)
    if container_state(docker, name) != "running":
        print(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
        return
    port = get_published_port(docker, name, 8006) or vm["config"]["web_port"]
    lan_u = f"http://{get_lan_ip()}:{port}" if vm["config"].get("lan_access") else None
    open_url(f"http://127.0.0.1:{port}", lan_url=lan_u)


def update_image(docker, image):
    if image in ("vphone", "qemu-ios"):
        print(tr('[i] İmaj güncellemesi yalnızca Docker tabanlı sistemler içindir.'))
        return
    print(tr('[*] İmaj güncelleniyor: {}').format(image))
    proc = subprocess.Popen(docker + ["pull", image], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace")
    for line in proc.stdout:
        print(line, end="")
    print(tr('[+] Güncel. Yeniden başlatınca kullanılır.') if proc.wait() == 0 else tr('[!] Güncellenemedi.'))


def wait_for_web(docker, name, url, timeout=120):
    """Port açık olmasına değil, sunucunun gerçekten HTTP yanıtı vermesine bakar."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    end = time.time() + timeout
    while time.time() < end:
        try:
            opener.open(url, timeout=3).close()
            return True
        except urllib.error.HTTPError:
            return True
        except (OSError, http.client.HTTPException):
            pass
        if container_state(docker, name) in ("exited", "dead"):
            return False
        print(".", end="", flush=True)
        time.sleep(2)
    return False


# ---------------- Anlık görüntü, klon ve ek ayarlar ----------------

def get_installed_vms(total_cpu, total_ram):
    vms = scan_vms(total_cpu, total_ram)
    for vm in vms:
        if vm["key"] not in OS_CATALOG:
            vm["id"] = vm["key"]  # klon ve özel sistemlerin kimliği ada bağlı değil
        vm["name"] = vm["config"].get("label") or vm["name"]
    return vms


def is_off(docker, vm):
    if vm_state(docker, vm) in ("running", "paused", "restarting"):
        print(tr('[!] Bu işlem için önce sistemi kapatın.'))
        return False
    return True


def clean_name(name):
    name = re.sub(r"[^\w .-]", "_", name).strip(" .")
    return name[:-4] + "_tmp" if name.endswith(".tmp") else name  # ".tmp" yarım kopyalara ayrılmış


def list_snapshots(vm):
    folder = os.path.join(SNAPSHOT_ROOT, get_vm_id(vm))
    return sorted(n for n in os.listdir(folder) if not n.endswith(".tmp")) if os.path.isdir(folder) else []


def disk_in_container(vm):
    """docker-osx diski konteynerin içinde tutar; klasör kopyası diski kapsamaz."""
    if vm.get("engine") != "docker-osx" and not os.path.isfile(os.path.join(vm.get("path") or "", ".docker_osx")):
        return False
    print(tr('[!] Bu sistemin diski Docker konteynerinin içinde; anlık görüntü, klon ve yedek desteklenmiyor.'))
    return True


@logged("snap_take", 1)
def take_snapshot(docker, vm, name):
    name = clean_name(name)
    dest = os.path.join(SNAPSHOT_ROOT, get_vm_id(vm), name)
    if disk_in_container(vm) or not name or not is_off(docker, vm):
        return False
    if os.path.exists(dest):
        print(tr('[!] Bu adda bir anlık görüntü var.'))
        return False
    print(tr('[*] Anlık görüntü alınıyor ({} GB)...').format(vm['size_gb']))
    try:
        shutil.copytree(vm["path"], dest + ".tmp")
        os.rename(dest + ".tmp", dest)
    finally:
        shutil.rmtree(dest + ".tmp", ignore_errors=True)
    print(tr('[+] Alındı: {}').format(name))
    return True


@logged("snap_restore", 1)
def restore_snapshot(docker, vm, name):
    if disk_in_container(vm) or name not in list_snapshots(vm) or not is_off(docker, vm):
        return False
    path, src = vm["path"], os.path.join(SNAPSHOT_ROOT, get_vm_id(vm), name)
    stamp = time.time_ns()  # önceki yarım işlemden kalan klasörlerle çakışmasın
    new, old = f"{path}.yeni-{stamp}", f"{path}.eski-{stamp}"
    print(tr("[*] '{}' durumuna dönülüyor...").format(name))
    try:
        shutil.copytree(src, new)
        os.rename(path, old)
        try:
            os.rename(new, path)
        except OSError:
            os.rename(old, path)  # sistem klasörsüz kalmasın
            raise
    finally:
        shutil.rmtree(new, ignore_errors=True)
    shutil.rmtree(old, ignore_errors=True)
    print(tr('[+] Geri dönüldü.'))
    return True


@logged("snap_delete", 0)
def delete_snapshot(vm, name):
    if name in list_snapshots(vm):
        shutil.rmtree(os.path.join(SNAPSHOT_ROOT, get_vm_id(vm), name))
        print(tr('[+] Anlık görüntü silindi: {}').format(name))
        return True
    return False


@logged("clone", 1)
def clone_vm(docker, vm, label):
    label = label.strip()
    if disk_in_container(vm) or not label or not is_off(docker, vm):
        return False
    n = 1
    while any(map(os.path.exists, vm_dir_candidates(f"{get_vm_id(vm)}_klon{n}"))) \
            or not id_free(f"{get_vm_id(vm)}_klon{n}", owner_of(get_vm_id(vm))):
        n += 1
    new_id = f"{get_vm_id(vm)}_klon{n}"
    engine = "qemu" if is_host_qemu_vm(vm) or is_arm32(vm) else "docker"
    target = os.path.join(DEFAULT_STORAGE_ROOT, engine, new_id)
    print(tr('[*] Klonlanıyor ({} GB)...').format(vm['size_gb']))
    try:
        shutil.copytree(vm["path"], target)
        cfg = dict(vm["config"], label=label, storage_dir=target)
        cfg.update({k: vm[k] for k in ("family", "version", "image")})
        cfg.setdefault("name", label)
        total_cpu, total_ram = get_host_specs()
        assign_free_ports(cfg, get_installed_vms(total_cpu, total_ram))
        cfg["extra_ports"] = ""
        with open(os.path.join(target, "config.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    update_registry(new_id, target)
    set_owner(new_id, owner_of(get_vm_id(vm)))
    print(tr('[+] Klon hazır: {}').format(label))
    return True


def parse_ports(text):
    """'2222:22, 8080:80' -> [(2222, 22), (8080, 80)]"""
    pairs = []
    for part in filter(None, (p.strip() for p in text.split(","))):
        match = re.fullmatch(r"(\d+):(\d+)", part)
        if not match or not all(0 < int(x) < 65536 for x in match.groups()):
            raise ValueError(tr('Geçersiz port yönlendirme: {} (örnek: 2222:22)').format(part))
        pairs.append((int(match[1]), int(match[2])))
    return pairs


@logged("settings", 0)
def update_settings(vm, changes):
    """Kurulu sistemin ayarlarını doğrulayıp kaydeder."""
    total_cpu, total_ram = get_host_specs()
    # yalnızca ayar penceresindeki alanlar değişebilir; storage_dir, image vb. dışarıdan yazılamaz
    allowed = {"label", "notes", "ram_gb", "cpu_cores", "disk_gb", "web_port", "rdp_port", "vnc_port",
               "extra_ports", "shared", "lan_access", "gpu3d", "gpu_pci", "qemu_args", *(key for key, _, _ in QEMU_HW_FIELDS)}
    cfg = dict(vm["config"], **{k: v for k, v in changes.items() if k in allowed})
    # Varsayılanlar küçük bilgisayarlarda sınırı aşabilir; mevcut değer her zaman geçerlidir.
    total_ram = max(total_ram, int(vm["config"]["ram_gb"]))
    total_cpu = max(total_cpu, int(vm["config"]["cpu_cores"]))
    if not 1 <= int(cfg["ram_gb"]) <= total_ram or not 1 <= int(cfg["cpu_cores"]) <= total_cpu:
        raise ValueError(tr('RAM en fazla {} GB, CPU en fazla {} olabilir.').format(total_ram, total_cpu))
    if not int(vm["config"]["disk_gb"]) <= int(cfg["disk_gb"]) <= 2048:
        raise ValueError(tr('Disk yalnızca büyütülebilir (en fazla 2048 GB).'))
    if not all(1024 <= int(cfg[k]) <= 65535 for k in ("web_port", "rdp_port", "vnc_port")):
        raise ValueError(tr('Portlar 1024-65535 arasında olmalı.'))
    extra = parse_ports(cfg.get("extra_ports", ""))
    keys = ("web_port", "rdp_port", "vnc_port")
    taken = set()
    for other in get_installed_vms(*get_host_specs()):
        if get_vm_id(other) != get_vm_id(vm):
            taken.update(int(other["config"][k]) for k in keys if other["config"].get(k))
            taken.update(host for host, _ in parse_ports(other["config"].get("extra_ports", "")))
    old_extra = {host for host, _ in parse_ports(vm["config"].get("extra_ports", ""))}
    # yalnızca yeni seçilen portlar denetlenir: eski bir çakışma diğer ayarları kilitlemesin
    wanted = [int(cfg[k]) for k in keys if int(cfg[k]) != int(vm["config"].get(k) or 0)]
    wanted += [host for host, _ in extra if host not in old_extra]
    for port in wanted:
        if port in taken:
            raise ValueError(f"Port {port} is used by another system." if get_lang() == "en"
                             else f"{port} portu başka bir sistemde kullanılıyor.")
    for key in ("ram_gb", "cpu_cores", "disk_gb", "web_port", "rdp_port", "vnc_port"):
        cfg[key] = int(cfg[key])
    for key, _, _ in QEMU_HW_FIELDS:
        if key in cfg:
            cfg[key] = normalize_qemu_hw_value(key, cfg[key])
    if "qemu_args" in cfg:
        cfg["qemu_args"] = str(cfg.get("qemu_args") or "").strip()
    cfg["gpu3d"] = bool(cfg.get("gpu3d"))
    if cfg["gpu3d"] and "gpu3d" in changes:
        ok, reason = gpu3d_status(vm, cfg)
        if not ok:
            raise ValueError(reason)
    cfg["gpu_pci"] = str(cfg.get("gpu_pci") or "")
    if cfg["gpu_pci"] and "gpu_pci" in changes:
        if cfg["gpu_pci"] not in [g["addr"] for g in list_gpus()]:
            raise ValueError(gpu_passthrough_status(vm, cfg, cfg["gpu_pci"])[1])
    if vm.get("engine") == "docker-osx" and "gpu_pci" in changes:
        docker, name = get_docker_cmd(), get_container_name(vm)
        if container_state(docker, name) in ("running", "paused", "restarting", "exited", "created") \
                and docker_osx_gpu_label(docker, name) != cfg["gpu_pci"]:
            raise ValueError(tr('Bu macOS sürümünde ekran kartı yalnızca ilk kurulumda seçilebilir (disk konteynerin içinde).'))
    vm["name"] = cfg.get("label") or vm["name"]
    vm["config"] = cfg
    save_vm_config(vm, cfg)
    return True


def launch_ios_vm(item, cfg, safe_mode=False):
    storage_dir = cfg["storage_dir"]
    os.makedirs(storage_dir, exist_ok=True)
    save_vm_config(item, cfg)
    backend = get_ios_backend(item)

    print("\n==================================================")
    print(tr('  ZeroVM Başlatıyor : {} ({})').format(item['name'], get_family_label(item['family'])))
    print(tr('  Dizin             : {}').format(storage_dir))
    print(tr('  Donanım           : {} GB RAM | {} CPU | {} GB Disk').format(cfg['ram_gb'], cfg['cpu_cores'], cfg['disk_gb']))
    print(tr('  Backend           : {} (Yerel GPU/QEMU Penceresi)').format(backend))
    if safe_mode:
        print(tr('  Güvenli Mod       : {}').format(tr('AÇIK')))
    hint = tr(item.get("hint") or cfg.get("hint", ""))
    if hint:
        print(tr('  Giriş İpucu       : {}').format(hint))
    print("==================================================\n")

    if ios_vm_state({"path": storage_dir, "config": cfg}) == "running":
        print(tr('\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.').format(item['name']))
        return

    if backend == "vphone":
        if os.name == "nt":
            vcmd = find_vphone_cmd() or install_vphone_windows()
            if not vcmd:
                return
            disk_img = os.path.join(storage_dir, "Disk.img")
            if not os.path.isfile(disk_img):
                print(tr('[i] {} içinde Disk.img bulunamadı. Kurulum sihirbazı açılıyor...').format(storage_dir))
                print(tr('[i] Sihirbazda telefonu oluşturduktan (veya .zip içe aktardıktan) sonra ZeroVM üzerinden tekrar Başlatın.'))
                subprocess.Popen(["cmd", "/c", vcmd, "-Gui"], cwd=os.path.dirname(vcmd))
                return
            args = ["cmd", "/c", vcmd, "-VM", storage_dir, "-Smp", str(max(2, int(cfg.get("cpu_cores", 4))))]
            if safe_mode:
                args.append("-Safe")
            proc = subprocess.Popen(args, cwd=os.path.dirname(vcmd))
        else:
            vlinux = find_vphone_cmd()
            if not vlinux:
                vlinux_dir = os.path.join(TOOLS_ROOT, "vphone-linux")
                if shutil.which("git"):
                    os.makedirs(TOOLS_ROOT, exist_ok=True)
                    subprocess.run(["git", "clone", "--depth", "1", "https://github.com/YahiaAngelo/vphone-linux.git", vlinux_dir], check=False)
                vlinux = vlinux_dir if os.path.isdir(vlinux_dir) else ""
            if not vlinux:
                print("[!] vphone-linux not found. See https://github.com/YahiaAngelo/vphone-linux")
                return
            disk_img = os.path.join(storage_dir, "Disk.img")
            if not os.path.isfile(disk_img):
                print(tr('[i] {} içinde Disk.img bulunamadı. Kurulum sihirbazı açılıyor...').format(storage_dir))
                print(f"[i] Run setup in {vlinux} (setup/create-vm.sh) into {storage_dir}")
                return
            run_sh = os.path.join(vlinux, "run.sh")
            proc = subprocess.Popen(["bash", run_sh, storage_dir] if os.path.isfile(run_sh) else ["qemu-vphone", "-M", "vresearch101"], cwd=storage_dir)
    else:
        if os.name == "nt":
            exe = find_qemu_ios_exe() or install_qemu_ios()
            if not exe:
                return
            proc = subprocess.Popen([exe], cwd=storage_dir)
        else:
            exe = find_qemu_ios_exe()
            if not exe:
                print("[!] qemu-system-arm (devos50/qemu-ios) not found in PATH.")
                return
            proc = subprocess.Popen([exe], cwd=storage_dir)

    with open(os.path.join(storage_dir, "vm.pid"), "w", encoding="utf-8") as f:
        f.write(str(proc.pid))
    print(tr('[+] {} yerel pencerede başlatıldı (PID: {}).').format(item['name'], proc.pid))


def is_valid_iso(path, min_size=0x9006):
    """Dosyanın geçerli (HTML sayfası olmayan) bir ISO9660 kalıbı olup olmadığını kontrol eder."""
    try:
        if not os.path.isfile(path) or os.path.getsize(path) < min_size:
            return False
        with open(path, "rb") as f:
            for offset in (0x8001, 0x8801, 0x9001):
                f.seek(offset)
                if f.read(5) == b"CD001":
                    return True
    except OSError:
        pass
    return False


def has_installed_disk(storage_dir):
    """Kurulu sistem içeren büyük (>512 MB) bir sanal disk dosyası var mı?"""
    try:
        for name in os.listdir(storage_dir):
            path = os.path.join(storage_dir, name)
            if name.lower().endswith((".qcow2", ".img", ".raw")) and os.path.isfile(path):
                if os.path.getsize(path) > 512 * 1024 * 1024:
                    return True
    except OSError:
        pass
    return False


def ensure_android_iso(item, storage_dir):
    """Android ISO'yu doğrudan indirip doğrular; SourceForge HTML yönlendirmelerinden kaçınır."""
    for name in sorted(os.listdir(storage_dir)):
        if name.lower().endswith(".iso"):
            candidate = os.path.join(storage_dir, name)
            if is_valid_iso(candidate, min_size=20 * 1024 * 1024):
                return candidate

    if has_installed_disk(storage_dir):
        return None

    own_dir = os.path.basename(os.path.normpath(storage_dir)) == get_vm_id(item)
    for name in os.listdir(storage_dir) if own_dir else []:
        if name == "config.json":
            continue
        path = os.path.join(storage_dir, name)
        if name.lower().endswith((".iso", ".ver", ".mode", ".rom", ".vars")) or (
            name.lower().endswith((".qcow2", ".img", ".raw")) and os.path.isfile(path) and os.path.getsize(path) < 50 * 1024 * 1024
        ):
            remove_tree(path)

    dest = os.path.join(storage_dir, "android.iso")
    part = dest + ".part"
    urls = [item["version"]] + list(item.get("mirrors", []))
    for url in urls:
        if not url:
            continue
        print(tr('[*] {} ISO indiriliyor: {}').format(item['name'], url))
        try:
            _download_file(
                url, dest, progress=True,
                headers={"User-Agent": "curl/8.5.0", "Accept": "*/*"},
                check_html=True, label=item["name"], timeout=30
            )
            print(tr('[+] ISO hazır: {} ({} MB)').format(dest, os.path.getsize(dest) // (1024 * 1024)))
            return dest
        except DownloadPausedError as e:
            print(e)
            return None
        except ValueError as e:
            print(tr('[!] İndirme başarısız ({}): {}').format(url, e))
            if os.path.exists(part):
                os.remove(part)
        except Exception as e:
            print(tr('[!] İndirme başarısız ({}): {}').format(url, e))
    return None


def launch_wsl_qemu_vm(item, cfg, conn_choice="1"):
    distro = find_wsl_kvm_distro()
    if not distro:
        return False
    storage_dir = cfg["storage_dir"]
    os.makedirs(storage_dir, exist_ok=True)
    cfg["wsl_distro"] = distro
    if wsl_qemu_state({"path": storage_dir, "config": cfg}) == "running":
        print(tr('\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.').format(item['name']))
        url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
        if conn_choice == "2" and open_local_vnc(cfg.get("vnc_port", DEFAULT_VNC_PORT), item["name"]):
            return True
        open_url(url)
        return True

    taken = set()
    cfg.setdefault("vnc_port", DEFAULT_VNC_PORT + 1)
    for key in ("web_port", "vnc_port"):
        cfg[key] = free_port(local_port_start(key, cfg[key]), taken)
        taken.add(cfg[key])
    save_vm_config(item, cfg)

    iso_path = ensure_android_iso(item, storage_dir) if item["family"] == "android" else None
    if item["family"] == "android" and iso_path is None and not has_installed_disk(storage_dir):
        print(tr('\n[!] Android ISO indirilemedi. İnternet bağlantınızı kontrol edip tekrar deneyin.'))
        return True

    if not ensure_wsl_qemu(distro):
        print("[!] WSL2 QEMU setup failed.")
        return False

    print("\n==================================================")
    print(tr('  ZeroVM Başlatıyor : {} ({})').format(item['name'], get_family_label(item['family'])))
    print(tr('  Dizin             : {}').format(storage_dir))
    print(tr('  Donanım           : {} GB RAM | {} CPU | {} GB Disk').format(cfg['ram_gb'], cfg['cpu_cores'], cfg['disk_gb']))
    print(tr('  Erişim            : Web http://127.0.0.1:{} | VNC 127.0.0.1:{}').format(cfg['web_port'], cfg['vnc_port']))
    print(tr('  KVM Hızı          : {}').format(f"{tr('AKTİF')} (WSL2 {distro})"))
    hint = tr(item.get("hint") or cfg.get("hint", ""))
    if hint:
        print(tr('  Giriş İpucu       : {}').format(hint))
    print("==================================================\n")
    print(tr('[*] WSL2 ({}) KVM + QEMU başlatılıyor...').format(distro))

    wsl_dir = _win_to_wsl_path(storage_dir)
    wsl_shared = _win_to_wsl_path(get_shared_dir(item))
    disk_wsl = f"{wsl_dir}/data.qcow2"
    disk_win = os.path.join(storage_dir, "data.qcow2")
    if not os.path.isfile(disk_win):
        subprocess.run(["wsl", "-d", distro, "-u", "root", "qemu-img", "create", "-f", "qcow2", disk_wsl, f"{cfg['disk_gb']}G"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    lan = bool(cfg.get("lan_access"))
    ws_bind = f"0.0.0.0:{int(cfg['web_port'])}" if lan else f"127.0.0.1:{int(cfg['web_port'])}"
    if lan:
        open_lan_firewall_ports(get_vm_id(item), [cfg["web_port"]] + [hp for hp, _ in parse_ports(cfg.get("extra_ports", ""))])
        print(tr('  Ağ Erişimi        : Yerel Ağ (0.0.0.0) -> http://{}:{}').format(get_lan_ip(), cfg['web_port']))
        print(tr('[!] LAN web ekranı parolasızdır; yalnızca güvendiğiniz ağda kullanın.'))
    else:
        close_lan_firewall_ports(get_vm_id(item))
        print(tr('  Ağ Erişimi        : Yalnızca Localhost (127.0.0.1)'))
    vnc_disp = max(0, int(cfg["vnc_port"]) - 5900)
    hw_args = build_wsl_qemu_hw_args(cfg, item, disk_wsl, iso_path, wsl_shared)
    q = {n: shlex.quote(f"{wsl_dir}/{n}") for n in ("wsl.pid", "ws.pid", "qemu.pid", "ws.log", "qemu.log")}
    qemu_cmd = (
        f"echo $$ > {q['wsl.pid']}; "
        f"websockify --web=/usr/share/novnc {ws_bind} 127.0.0.1:{int(cfg['vnc_port'])} "
        f">{q['ws.log']} 2>&1 & "
        f"WS_PID=$!; echo $WS_PID > {q['ws.pid']}; "
        f"cleanup() {{ kill $WS_PID 2>/dev/null; rm -f {q['qemu.pid']} {q['ws.pid']} {q['wsl.pid']}; }}; trap cleanup EXIT; "
        f"qemu-system-x86_64 -enable-kvm {hw_args} "
        f"-vnc 127.0.0.1:{vnc_disp} "
        f"-pidfile {q['qemu.pid']} >{q['qemu.log']} 2>&1"
    )
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    proc = subprocess.Popen(
        ["wsl", "-d", distro, "-u", "root", "--", "bash", "-c", qemu_cmd],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=creationflags
    )

    url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
    print(tr('[*] Sanal makine başlatılıyor ({})').format(url), end="", flush=True)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    ready = False
    for _ in range(30):
        if proc.poll() is not None:
            break
        try:
            opener.open(f"http://127.0.0.1:{cfg['web_port']}", timeout=2).close()
            ready = True
            break
        except Exception:
            time.sleep(1)
            print(".", end="", flush=True)
    if ready:
        print(tr(' -> HAZIR!'))
        if conn_choice == "2" and open_local_vnc(cfg["vnc_port"], item["name"]):
            return True
        print(tr('\n[+] Başarılı! {} tarayıcınızda açılıyor: {}').format(item['name'], url))
        open_url(url)
    else:
        print(tr('\n[!] Web sunucusu zamanında yanıt vermedi. Kontrol için: docker logs {}').format(get_container_name(item)))
    return True



NATIVE_QEMU_PID = "qemu.pid"
NATIVE_WS_PID = "ws.pid"
NATIVE_QMP_SOCK = "qmp.sock"
NATIVE_ARGS_CACHE = "native.args.json"
NATIVE_LOG = "qemu.log"
NATIVE_WS_LOG = "ws.log"


def _native_dir(vm):
    return vm.get("path") or vm.get("config", {}).get("storage_dir", "")


def _native_read_pid(vm, name):
    try:
        with open(os.path.join(_native_dir(vm), name), "r", encoding="utf-8") as f:
            pid = int(f.read().strip())
        return pid if _pid_alive(pid) else 0
    except (OSError, ValueError):
        return 0


def _kill_pid_clean(pid):
    if not pid:
        return
    try:
        os.kill(pid, getattr(signal, "SIGKILL", signal.SIGTERM) if os.name == "nt" else signal.SIGTERM)
    except OSError:
        pass
    if os.name == "nt" and _pid_alive(pid):
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS)
    end = time.time() + 3
    while time.time() < end and _pid_alive(pid):
        time.sleep(0.15)


def _native_clear_pids(vm):
    _kill_pid_clean(_native_read_pid(vm, NATIVE_WS_PID))
    for fn in (NATIVE_QEMU_PID, NATIVE_WS_PID, ".paused", "qmp.port"):
        try:
            os.remove(os.path.join(_native_dir(vm), fn))
        except OSError:
            pass


def native_qemu_path(arch="x86_64"):
    qbin = "qemu-system-aarch64" if arch == "arm64" else "qemu-system-x86_64"
    for candidate in (shutil.which(qbin),
                      f"/opt/homebrew/bin/{qbin}",
                      f"/usr/local/bin/{qbin}"):
        if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return ""


def native_hvf_available():
    if sys.platform != "darwin" or platform.machine().lower() not in ("x86_64", "amd64"):
        return False
    if not check_macos_hvf():
        return False
    qemu = native_qemu_path()
    if not qemu:
        return False
    try:
        out = subprocess.check_output([qemu, "-accel", "help"], text=True,
                                      stderr=subprocess.DEVNULL, timeout=10)
        return "hvf" in out.lower()
    except Exception:
        return False


def native_websockify_path():
    for candidate in (shutil.which("websockify"),
                      "/opt/homebrew/bin/websockify",
                      "/usr/local/bin/websockify"):
        if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return ""


def native_novnc_dir():
    for candidate in ("/usr/share/novnc", "/opt/homebrew/share/novnc", "/opt/homebrew/opt/novnc/share/novnc",
                      "/usr/local/share/novnc", "/usr/local/opt/novnc/share/novnc", os.path.join(HOME_DIR, "novnc")):
        if os.path.isfile(os.path.join(candidate, "vnc.html")):
            return candidate
    return ""


def native_vm_state(vm):
    if sys.platform != "darwin" or vm.get("family") != "macos" or is_host_qemu_vm(vm):
        return ""
    return "running" if _native_read_pid(vm, NATIVE_QEMU_PID) else ""


def native_args_fingerprint(cfg, item):
    parts = [
        str(cfg.get("ram_gb")), str(cfg.get("cpu_cores")), str(cfg.get("disk_gb")),
        str(cfg.get("machine_type") or item.get("machine_type") or ""),
        str(cfg.get("cpu_type") or item.get("cpu_type") or ""),
        str(cfg.get("vga") or item.get("vga") or ""),
        str(cfg.get("net_type") or item.get("net_type") or ""),
        str(cfg.get("usb_type") or item.get("usb_type") or ""),
        str(cfg.get("audio_type") or item.get("audio_type") or ""),
        str(cfg.get("boot_mode") or item.get("boot_mode") or ""),
        str(cfg.get("disk_type") or item.get("disk_type") or ""),
        str(cfg.get("qemu_args") or ""), str(cfg.get("shared", True)),
        str(item.get("version") or ""), str(cfg.get("storage_dir") or ""),
    ]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def _native_load_args(vm):
    path = os.path.join(_native_dir(vm), NATIVE_ARGS_CACHE)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        args = data.get("args") or []
        return args if isinstance(args, list) and args else None
    except (OSError, ValueError, TypeError):
        return None


def _native_save_args(vm, args, fingerprint):
    path = os.path.join(_native_dir(vm), NATIVE_ARGS_CACHE)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"args": args, "fingerprint": fingerprint}, f, ensure_ascii=False)
    except OSError:
        pass


def _native_args_valid(vm, cfg, item):
    data = None
    try:
        with open(os.path.join(_native_dir(vm), NATIVE_ARGS_CACHE), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError, TypeError):
        return False
    return bool(data and data.get("args") and data.get("fingerprint") == native_args_fingerprint(cfg, item))


def _native_extract_args(docker, item, cfg):
    """cfg ve sistem bilgisinden QEMU argümanlarını kurar; varsa Docker konteynerini sarmalayıcıyla çalıştırır."""
    storage = cfg["storage_dir"]
    if not has_installed_disk(storage):
        return None
    tmp = tempfile.mkdtemp(prefix="zerovm-native-")
    try:
        bind_dir = os.path.join(tmp, "bin")
        os.makedirs(bind_dir, exist_ok=True)
        wrapper = os.path.join(bind_dir, "qemu-system-x86_64")
        with open(wrapper, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\n")
            f.write('if [ "$1" = "--version" ]; then echo "QEMU emulator version 9.0.0"; exit 0; fi\n')
            f.write('out=/out/args.bin\n: > "$out"\n')
            f.write('for a in "$@"; do printf \'%s\\0\' "$a" >> "$out"; done\nexit 0\n')
        os.chmod(wrapper, 0o755)
        out_file = os.path.join(tmp, "args.bin")

        cmd = docker + ["run", "--rm", "--entrypoint", "/run/entry.sh",
                        "-v", f"{tmp}:/out:rw",
                        "-v", f"{bind_dir}:/opt/zerovm-bin:ro",
                        "-e", f"RAM_SIZE={cfg['ram_gb']}G",
                        "-e", f"CPU_CORES={cfg['cpu_cores']}",
                        "-e", f"DISK_SIZE={cfg['disk_gb']}G",
                        "-e", "DISK_FMT=qcow2",
                        "-e", f"AUDIO={'N' if cfg.get('audio_type') == 'none' else 'Y'}",
                        "-v", f"{storage}:/storage"]
        if cfg.get("shared", True) and item["family"] != "bsd":
            cmd.extend(["-v", f"{get_shared_dir(item)}:/shared"])
        if item.get("version"):
            if item["family"] in ("macos", "windows"):
                cmd.extend(["-e", f"VERSION={item['version']}"])
            else:
                cmd.extend(["-e", f"BOOT={item['version']}"])
        boot_mode = cfg.get("boot_mode") or item.get("boot_mode") or ""
        if boot_mode:
            cmd.extend(["-e", f"BOOT_MODE={boot_mode}"])
        disk_type = cfg.get("disk_type") or item.get("disk_type", "")
        if disk_type:
            cmd.extend(["-e", f"DISK_TYPE={disk_type}"])
        vga = cfg.get("vga") or item.get("vga") or ""
        if vga:
            cmd.extend(["-e", f"VGA={vga}"])
        extra_qemu_args = build_docker_qemu_args(cfg, item)
        if extra_qemu_args:
            cmd.extend(["-e", f"ARGUMENTS={extra_qemu_args}"])
        container_path = "/opt/zerovm-bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
        cmd.extend(["-e", f"PATH={container_path}",
                    "-e", "KVM=N", "-e", "SHUTDOWN=N", "-e", "TIMEOUT=1"])
        cmd.append(item["image"])
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        except subprocess.TimeoutExpired:
            pass
        if not os.path.isfile(out_file):
            return None
        try:
            with open(out_file, "rb") as f:
                raw = f.read()
        except OSError:
            return None
        args = [part.decode("utf-8", "replace") for part in raw.split(b"\0") if part]
        return args or None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _rewrite_native_args(args, cfg, item, storage_dir, shared_dir, vnc_port):
    out = []
    i = 0
    vnc_set = False
    hvf_set = False
    while i < len(args):
        arg = args[i]
        if arg == "-enable-kvm":
            out.extend(["-accel", "hvf"])
            hvf_set = True
            i += 1
            continue
        if arg in ("-daemonize", "-pidfile"):
            i += 2 if arg == "-pidfile" and i + 1 < len(args) else 1
            continue
        if arg in ("-monitor", "-qmp", "-serial", "-chardev"):
            i += 2 if i + 1 < len(args) else 1
            continue
        if arg == "-display":
            i += 2 if i + 1 < len(args) else 1
            continue
        if arg == "-vnc":
            out.extend(["-vnc", f"127.0.0.1:{max(0, int(vnc_port) - 5900)}"])
            vnc_set = True
            i += 2
            continue
        if arg in ("-m", "-smp"):
            if i + 1 < len(args):
                value = args[i + 1]
                if arg == "-m":
                    value = f"{int(cfg['ram_gb'])}G"
                else:
                    value = str(int(cfg["cpu_cores"]))
                out.extend([arg, value])
                i += 2
                continue
        if arg == "-accel" and i + 1 < len(args) and args[i + 1].lower() in ("kvm", "tcg"):
            out.extend(["-accel", "hvf"])
            hvf_set = True
            i += 2
            continue
        mapped = arg.replace("/storage", storage_dir).replace("/shared", shared_dir)
        out.append(mapped)
        i += 1
    if not vnc_set:
        out.extend(["-vnc", f"127.0.0.1:{max(0, int(vnc_port) - 5900)}"])
    if not hvf_set:
        out.extend(["-accel", "hvf"])
    qmp = os.path.join(storage_dir, NATIVE_QMP_SOCK)
    out.extend(["-qmp", f"unix:{qmp},server,nowait",
                "-pidfile", os.path.join(storage_dir, NATIVE_QEMU_PID)])
    return out


def _port_open(port, host="127.0.0.1", timeout=1):
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def _wait_for_port(port, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        if _port_open(port):
            return True
        time.sleep(0.5)
    return False


def _native_qmp(vm, command, args=None, timeout=3):
    path = os.path.join(_native_dir(vm), NATIVE_QMP_SOCK)
    try:
        if os.name == "nt":
            with open(os.path.join(_native_dir(vm), "qmp.port"), "r", encoding="utf-8") as pf:
                family, path = socket.AF_INET, ("127.0.0.1", int(pf.read()))
        else:
            family = socket.AF_UNIX
        with socket.socket(family, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            sock.connect(path)
            with sock.makefile("rwb") as f:
                f.readline()
                req = {"execute": "qmp_capabilities"}
                f.write((json.dumps(req) + "\n").encode())
                f.flush()
                f.readline()
                req = {"execute": command}
                if args:
                    req["arguments"] = args
                f.write((json.dumps(req) + "\n").encode())
                f.flush()
                while True:  # komut yanıtından önce olay (event) satırları gelebilir
                    reply = json.loads(f.readline())
                    if "event" not in reply:
                        return reply if "return" in reply else None
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def native_power_action(vm, action):
    paused_flag = os.path.join(_native_dir(vm), ".paused")
    if action == "pause":
        ok = _native_qmp(vm, "stop") is not None
        if ok:
            try:
                open(paused_flag, "w").close()
            except OSError:
                pass
        return ok
    if action == "unpause":
        ok = _native_qmp(vm, "cont") is not None
        if ok and os.path.isfile(paused_flag):
            try:
                os.remove(paused_flag)
            except OSError:
                pass
        return ok
    if action in ("stop", "kill"):
        if action == "stop":
            if not vm.get("retro") and _native_qmp(vm, "system_powerdown", timeout=1.5) is not None:
                end = time.time() + 4
                while time.time() < end and _native_read_pid(vm, NATIVE_QEMU_PID):
                    time.sleep(0.25)
            if _native_read_pid(vm, NATIVE_QEMU_PID) and _native_qmp(vm, "quit", timeout=1.5) is not None:
                end = time.time() + 1.5
                while time.time() < end and _native_read_pid(vm, NATIVE_QEMU_PID):
                    time.sleep(0.15)
        pid = _native_read_pid(vm, NATIVE_QEMU_PID)
        if pid:
            _kill_pid_clean(pid)
        _native_clear_pids(vm)
        return True
    return False


def _whpx_fell_back(log_path):
    """QEMU, WHPX açılamayınca sessizce TCG'ye geçer; bunu günlüğünden anlar."""
    try:
        with open(log_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read(20000).lower()
    except OSError:
        return False
    return any(m in text for m in ("falling back to tcg", "failed to initialize whpx", "whpx: no accelerator found"))


def native_logs(vm, lines=80):
    path = os.path.join(_native_dir(vm), NATIVE_LOG)
    if not os.path.isfile(path):
        print(tr('(günlük boş)'))
        return
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            tail = "".join(f.readlines()[-lines:]).strip()
        print(tail or tr('(günlük boş)'))
    except OSError:
        print(tr('(günlük boş)'))


def native_stats_line(vm):
    pid = _native_read_pid(vm, NATIVE_QEMU_PID)
    if not pid:
        return ""
    try:
        res = subprocess.run(["ps", "-p", str(pid), "-o", "%cpu=,rss="],
                             capture_output=True, text=True, timeout=5)
        parts = res.stdout.split()
        if len(parts) >= 2:
            return f"{vm['name']} | CPU {parts[0]}% | RSS {int(parts[1]) / 1024:.0f} MB"
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return ""


def native_backend(vm, docker):
    if sys.platform != "darwin" or vm.get("family") != "macos" or is_host_qemu_vm(vm):
        return "docker"
    if native_vm_state(vm) == "running":
        return "native"
    if docker:
        if container_state(docker, get_container_name(vm)) in ("running", "paused", "restarting"):
            return "docker"
    if (sys.platform == "darwin" and vm.get("family") == "macos"
            and has_installed_disk(vm.get("path") or vm.get("config", {}).get("storage_dir", ""))
            and _native_args_valid(vm, vm.get("config", {}), vm)):
        return "native"
    return "docker"


def launch_native_vm(item, cfg, conn_choice="1"):
    if sys.platform != "darwin" or item.get("family") != "macos":
        return False
    if not native_hvf_available():
        print(tr('[i] macOS HVF veya QEMU bulunamadı; Docker emülatör moduna düşülüyor.'))
        return False
    storage = cfg["storage_dir"]
    os.makedirs(storage, exist_ok=True)
    if not has_installed_disk(storage):
        print(tr('[i] Kurulu disk yok; kurulum için Docker kullanılıyor.'))
        return False
    if native_vm_state(item) == "running":
        url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
        if conn_choice == "2" and open_local_vnc(cfg.get("vnc_port", DEFAULT_VNC_PORT), item["name"]):
            return True
        open_url(url)
        return True

    docker = get_docker_cmd()
    args = _native_load_args(item)
    if not args or not _native_args_valid(item, cfg, item):
        args = _native_extract_args(docker, item, cfg)
        if not args:
            print(tr('[i] QEMU argümanları çıkarılamadı; Docker moduna düşülüyor.'))
            return False
        _native_save_args(item, args, native_args_fingerprint(cfg, item))

    taken = set()
    for key in ("web_port", "vnc_port"):
        port = free_port(local_port_start(key, cfg[key]), taken)
        if port != cfg[key]:
            print(tr('[i] {} portu kullanılamıyor, {} kullanılacak.').format(cfg[key], port))
            cfg[key] = port
        taken.add(port)
    save_vm_config(item, cfg)

    _native_clear_pids(item)
    bind_host = "0.0.0.0" if cfg.get("lan_access") else "127.0.0.1"
    _start_builtin_novnc_proxy(bind_host, cfg["web_port"], cfg["vnc_port"], item["name"], storage, item)
    web_url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"

    qemu_args = _rewrite_native_args(args, cfg, item, storage, get_shared_dir(item), cfg["vnc_port"])
    log = open(os.path.join(storage, NATIVE_LOG), "wb")
    try:
        proc = subprocess.Popen([native_qemu_path(), *qemu_args], stdout=log, stderr=log,
                                start_new_session=True)
    except OSError as e:
        print(tr('[!] QEMU başlatılamadı: {}').format(e))
        log.close()
        _native_clear_pids(item)
        return False
    log.close()
    if not _wait_for_port(cfg["vnc_port"], timeout=25):
        print(tr('[!] QEMU VNC kapamadı. Son log satırları:'))
        native_logs(item, 40)
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        _native_clear_pids(item)
        return False

    threading.Thread(target=proc.wait, daemon=True).start()
    print(tr('\n[+] {} HVF ile başlatıldı (PID {}).').format(item["name"], _native_read_pid(item, NATIVE_QEMU_PID) or proc.pid))
    if conn_choice == "2":
        if open_local_vnc(cfg["vnc_port"], item["name"]):
            return True
    if _wait_for_port(cfg["web_port"], timeout=5):
        print(tr('  Web: {}').format(web_url))
        open_url(web_url, lan_url=web_url.replace("127.0.0.1", get_lan_ip()) if cfg.get("lan_access") else None)
    else:
        subprocess.Popen(["open", f"vnc://127.0.0.1:{cfg['vnc_port']}"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def _decompress_iso_archive(src_path, low_url, dest):
    tmp_dest = dest + ".part"
    if low_url.endswith(".dmg"):
        qimg = find_qemu("qemu-img")
        if not qimg:
            raise ValueError("qemu-img bulunamadı")
        res = subprocess.run([qimg, "convert", "-f", "dmg", "-O", "raw", src_path, tmp_dest], capture_output=True, text=True)
        if res.returncode != 0:
            if os.path.exists(tmp_dest):
                os.remove(tmp_dest)
            raise ValueError("qemu-img dmg dönüştürme hatası: " + (res.stderr or "").strip()[-300:])
    elif low_url.endswith(".zip"):
        with zipfile.ZipFile(src_path, "r") as zf:
            names = [n for n in zf.namelist() if not n.endswith("/") and not n.startswith("__MACOSX/")]
            isos = [n for n in names if n.lower().endswith(".iso")]
            if not isos:
                isos = [n for n in names if n.lower().endswith((".img", ".ima", ".cdr", ".toast", ".dmg"))]
            if not isos:
                raise ValueError("ZIP içinde kurulum imajı bulunamadı")
            isos.sort(key=lambda n: zf.getinfo(n).file_size, reverse=True)
            chosen = isos[0]
            if chosen.lower().endswith(".dmg"):
                dmg_tmp = dest + ".dmg"
                with zf.open(chosen, "r") as src, open(dmg_tmp, "wb") as out:
                    shutil.copyfileobj(src, out, 1024 * 1024)
                try:
                    _decompress_iso_archive(dmg_tmp, ".dmg", dest)
                finally:
                    if os.path.exists(dmg_tmp):
                        os.remove(dmg_tmp)
                return
            with zf.open(chosen, "r") as src, open(tmp_dest, "wb") as out:
                shutil.copyfileobj(src, out, 1024 * 1024)
    else:
        opener = bz2.open if low_url.endswith(".bz2") else (gzip.open if low_url.endswith(".gz") else lzma.open)
        with opener(src_path, "rb") as src, open(tmp_dest, "wb") as out:
            shutil.copyfileobj(src, out, 1024 * 1024)
    os.replace(tmp_dest, dest)


def newest_matching(filename, names):
    """'debian-13.8.0-amd64.iso' için listedeki aynı kalıptaki en yeni adı bulur."""
    version = r"(\d+(?:\.\d+)+|\d{6,})"  # yalnızca sürüm ve tarih; amd64, x86_64 sabit kalır
    parts = re.split(version, filename)
    pattern = "".join(r"(\d+(?:\.\d+)*)" if i % 2 else re.escape(p) for i, p in enumerate(parts))
    found = [m for m in (re.fullmatch(pattern, n) for n in names) if m]
    if len(parts) == 1 or not found:
        return ""
    return max(found, key=lambda m: [[int(x) for x in g.split(".")] for g in m.groups()]).group(0)


def newer_iso_url(url):
    """Kaldırılmış bir ISO'nun aynı klasördeki yeni sürümünün adresi; yoksa boş."""
    folder, _, name = url.rpartition("/")
    try:
        with _urlopen(urllib.request.Request(folder + "/", headers={"User-Agent": "curl/8.5.0"}), timeout=20) as r:
            page = r.read(2_000_000).decode("utf-8", "replace")
    except (OSError, ValueError, http.client.HTTPException):
        return ""
    names = [urllib.parse.unquote(h.rsplit("/", 1)[-1]) for h in re.findall(r'href="([^"?#]+)"', page)]
    best = newest_matching(name, names)
    return f"{folder}/{urllib.parse.quote(best)}" if best and best != name else ""


# Kullanıcının kendi medyasını seçtiren işlev; arayüz (CLI/GUI) atar. Dönüş: dosya yolu, bağlantı veya "".
MEDIA_PICKER = None


def is_usable_media(path, retro="", family=""):
    """Mac diskleri çoğunlukla ISO9660 değildir (Apple bölüm tablosu / HFS / GPT); onları da kabul eder."""
    if retro not in ("ppc", "m68k") and family != "macos":
        return is_valid_iso(path)
    if is_valid_iso(path):
        return True
    try:
        if not os.path.isfile(path) or os.path.getsize(path) < 2048:
            return False
        with open(path, "rb") as f:
            head = f.read(1026)
            f.seek(0x8001)
            udf = f.read(5)
    except OSError:
        return False
    return (head[:2] == b"ER" or head[1024:1026] in (b"BD", b"H+", b"HX")
            or head[512:520] == b"EFI PART" or head[510:512] == b"\x55\xaa" or udf == b"BEA01")


def request_media(dest, title, check=None):
    """Eksik dosyayı kullanıcıya bir kez seçtirir, doğru ada kopyalar (bağlantıysa indirir)."""
    src = (MEDIA_PICKER(title) if MEDIA_PICKER else "") or ""
    src = src.strip().strip('"')
    if not src:
        return False
    part = dest + ".part"
    try:
        if src.lower().startswith(("http://", "https://")):
            _download_file(src, part, progress=True, check_html=True, label=title)
        else:
            print(f"[*] {title}: {src}")
            shutil.copyfile(src, part)
        if check and not check(part):
            print(tr('[!] Seçilen dosya geçerli bir kurulum imajı değil.'))
            os.remove(part)
            return False
        os.replace(part, dest)
        return True
    except (OSError, ValueError, RuntimeError, http.client.HTTPException) as e:
        print(f"[!] {e}")
        if os.path.isfile(part):
            os.remove(part)
        return False


def ensure_url_boot_iso(item, storage_dir):
    url = _item_iso_url(item)
    if not url or item.get("family") == "android":
        return None
    retro, family = item.get("retro", ""), item.get("family", "")
    iso_check = lambda p: is_usable_media(p, retro, family)
    for name in ("boot.iso", "custom.iso"):
        cand = os.path.join(storage_dir, name)
        if iso_check(cand):
            return cand
    if retro == "dos" and floppy_images({"path": storage_dir}):
        return None
    if has_installed_disk(storage_dir):
        return None
    dest = os.path.join(storage_dir, "boot.iso")
    urls = [url] + [m for m in (item.get("mirrors") or []) if m and m != url]
    for u in urls:
        low_url = u.split("?", 1)[0].lower()
        print(tr('[*] {} ISO indiriliyor: {}').format(item['name'], u))
        try:
            if low_url.endswith((".iso", ".img")):
                _download_file(u, dest, progress=True, check_html=True, label=item["name"], timeout=120, iso_check=iso_check)
            else:
                arc = dest + ".arc"
                _download_file(u, arc, progress=True, check_html=True, label=item["name"], timeout=120)
                try:
                    if retro == "dos" and low_url.endswith(".zip"):
                        with zipfile.ZipFile(arc, "r") as zf:
                            names = [n for n in zf.namelist() if not n.endswith("/") and not n.startswith("__MACOSX/")]
                            floppies = [n for n in names if n.lower().endswith((".img", ".ima"))]
                            if floppies and not any(n.lower().endswith(".iso") for n in names):
                                for idx, fn in enumerate(sorted(floppies), 1):
                                    ext = os.path.splitext(fn)[1].lower()
                                    out_p = os.path.join(storage_dir, f"disk{idx}{ext}")
                                    with zf.open(fn, "r") as src, open(out_p, "wb") as out:
                                        shutil.copyfileobj(src, out, 1024 * 1024)
                                return None
                    _decompress_iso_archive(arc, low_url, dest)
                finally:
                    if os.path.exists(arc):
                        os.remove(arc)
            return dest
        except DownloadPausedError as e:
            print(e)
            return None
        except Exception as e:
            print(tr('[!] İndirme başarısız ({}): {}').format(u, e))
            newer = newer_iso_url(u)
            if newer and newer not in urls:
                print(f"[i] -> {newer}")
                urls.append(newer)
    return None


def check_links():
    """Katalog, alt sürüm ve yedek bağlantıları dener; (sistem adı, adres, hata) listesi döndürür."""
    broken, seen, targets = [], set(), []
    for key, item in OS_CATALOG.items():
        for url in [_item_iso_url(item)] + list(item.get("mirrors") or []):
            targets.append((item["name"], url))
        for var in OS_VARIANTS.get(key, []):
            for url in [var["url"]] + var["mirrors"]:
                targets.append((f"{item['name']} [{var['label']}]", url))
    targets.append(("macOS OpenCore", _OPENCORE_ISO_URL))
    for name, url in targets:
        if not url or url in seen:
            continue
        seen.add(url)
        print(f"[*] {name}", flush=True)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0", "Range": "bytes=0-511"})
            with _urlopen(req, timeout=25) as r:
                if r.read(512).lstrip().lower().startswith((b"<!doctype", b"<html")):
                    broken.append((name, url, "HTML"))
        except (OSError, ValueError, http.client.HTTPException) as e:
            broken.append((name, url, str(e)))
    for version in _MACOS_BOARDS:
        print(f"[*] macOS {version} recovery", flush=True)
        try:
            _apple_recovery_info(version)
        except (OSError, ValueError, http.client.HTTPException) as e:
            broken.append((f"macOS {version} recovery", "osrecovery.apple.com", str(e)))
    images = sorted({item["image"] for item in OS_CATALOG.values() if "/" in (item.get("image") or "")})
    docker = get_docker_cmd()
    for image in images:
        print(f"[*] Docker: {image}", flush=True)
        try:
            res = subprocess.run(docker + ["manifest", "inspect", image], capture_output=True, text=True, timeout=60)
            if res.returncode != 0:
                broken.append(("Docker", image, (res.stderr or "").strip()[:200]))
        except (OSError, subprocess.TimeoutExpired) as e:
            broken.append(("Docker", image, str(e)))
    return broken


def _container_fp(cfg, item, use_kvm, bind_host, iso_path):
    return json.dumps({
        "image": item.get("image"), "ram": cfg.get("ram_gb"), "cpu": cfg.get("cpu_cores"),
        "disk": cfg.get("disk_gb"), "web": cfg.get("web_port"),
        "rdp": cfg.get("rdp_port"), "vnc": cfg.get("vnc_port"),
        "extra": cfg.get("extra_ports", ""), "shared": cfg.get("shared", True),
        "kvm": bool(use_kvm), "gpu3d": bool(cfg.get("gpu3d")), "gpu_pci": cfg.get("gpu_pci", ""), "bind": bind_host, "iso": iso_path or "",
        "hw": [cfg.get(k, "") for k, _, _ in QEMU_HW_FIELDS] + [cfg.get("qemu_args", "")],
    }, sort_keys=True)


DOCKER_OSX_PAGE = """<!doctype html>
<meta charset="utf-8"><title>__TITLE__</title>
<style>html,body{margin:0;height:100%;background:#000;color:#ddd;font:14px sans-serif}
#s{height:100%}#m{position:fixed;left:12px;bottom:10px;background:#000a;padding:6px 10px;border-radius:8px}</style>
<div id="s"></div><div id="m">__WAIT__</div>
<script type="module">
import RFB from "https://cdn.jsdelivr.net/gh/novnc/noVNC@v1.6.0/core/rfb.js";
const screen = document.getElementById("s"), msg = document.getElementById("m");
function connect() {
  const rfb = new RFB(screen, `ws://${location.hostname}:__PORT__`);
  rfb.scaleViewport = true;
  rfb.addEventListener("connect", () => msg.hidden = true);
  rfb.addEventListener("disconnect", () => { msg.hidden = false; setTimeout(connect, 3000); });
}
connect();
</script>
"""


# Yardımcı konteynerde çalışır: ekran sayfasını sunar ve WebSocket'i asıl konteynere aktarır.
DOCKER_OSX_PROXY = """
import http.server, os, socket, threading
PAGE = os.environ["PAGE"].encode()
TARGET = (os.environ["TARGET"], 5700)

def pipe(a, b):
    try:
        while True:
            data = a.recv(65536)
            if not data:
                break
            b.sendall(data)
    except OSError:
        pass
    for s in (a, b):
        try:
            s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

def forward(client):
    try:
        server = socket.create_connection(TARGET)
    except OSError:
        client.close()
        return
    threading.Thread(target=pipe, args=(server, client), daemon=True).start()
    pipe(client, server)

def listen():
    s = socket.create_server(("0.0.0.0", 5700))
    while True:
        threading.Thread(target=forward, args=(s.accept()[0],), daemon=True).start()

class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)
threading.Thread(target=listen, daemon=True).start()
http.server.ThreadingHTTPServer(("0.0.0.0", 8006), Page).serve_forever()
"""


def remove_docker_osx_proxy(docker, name):
    subprocess.run(docker + ["rm", "-f", name + "-web"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def open_docker_osx_web(docker, item, cfg):
    """Web ekranını yardımcı konteynerle yayınlar. Her seferinde yeniden oluşturulur; disk asıl konteynerde kalır."""
    name = get_container_name(item)
    res = subprocess.run(docker + ["inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}", name],
                         capture_output=True, text=True)
    addresses = res.stdout.split()
    if not addresses:
        print(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
        return
    remove_docker_osx_proxy(docker, name)
    lan = bool(cfg.get("lan_access"))
    bind = "0.0.0.0" if lan else "127.0.0.1"
    web_port = free_port(cfg.get("web_port", DEFAULT_PORT), set())
    ws_port = free_port(web_port + 1000, {web_port})
    cfg["web_port"] = web_port
    save_vm_config(item, cfg)
    wait = tr('Ekrana bağlanılıyor... İlk açılış birkaç dakika sürebilir.')
    page = DOCKER_OSX_PAGE.replace("__TITLE__", item["name"]).replace("__WAIT__", wait).replace("__PORT__", str(ws_port))
    cmd = docker + ["run", "-d", "--name", name + "-web",
                    "-p", f"{bind}:{web_port}:8006", "-p", f"{bind}:{ws_port}:5700",
                    "-e", f"TARGET={addresses[0]}", "-e", f"PAGE={page}",
                    "--entrypoint", "python", item["image"], "-c", DOCKER_OSX_PROXY]
    if subprocess.run(cmd).returncode != 0:
        print(tr('[!] Konteyner oluşturulamadı.'))
        return
    url = f"http://127.0.0.1:{web_port}"
    print(tr('[+] Web ekranı: {}').format(url))
    if lan:
        open_lan_firewall_ports(get_vm_id(item), [web_port, ws_port])
        print(tr('[+] Yerel ağdan erişim: http://{}:{} (parolasız!)').format(get_lan_ip(), web_port))
    else:
        close_lan_firewall_ports(get_vm_id(item))
    time.sleep(1)
    lan_u = f"http://{get_lan_ip()}:{web_port}" if lan else None
    open_url(url, lan_url=lan_u)


def launch_docker_osx(kvm_enabled, item, cfg, conn_choice="1"):
    """Catalina ve öncesi: dockurr/macos desteklemediği için sickcodes/docker-osx kullanılır.
    Disk konteynerin içindedir; bu yüzden mevcut konteyner asla silinip yeniden oluşturulmaz."""
    if not kvm_enabled:
        print(tr('[!] {} için KVM (/dev/kvm) gerekli.').format(item["name"]))
        return
    docker = get_docker_cmd()
    name = get_container_name(item)
    state = container_state(docker, name)
    gpu = cfg.get("gpu_pci") or ""
    if state in ("running", "paused", "restarting", "exited", "created") and docker_osx_gpu_label(docker, name) != gpu:
        print(tr('[!] Ekran kartı ayarı mevcut konteynerden farklı; konteyner ilk oluşturulduğu haliyle başlatılıyor.'))
    if state == "paused":
        power_action(docker, item, "unpause")
    elif state in ("exited", "created"):
        if subprocess.run(docker + ["start", name]).returncode != 0:
            print(tr('[!] Konteyner başlatılamadı: docker logs {}').format(name))
            return
    elif state != "running":
        port = free_port(cfg.get("vnc_port", DEFAULT_VNC_PORT), set())
        cfg["vnc_port"] = port
        save_vm_config(item, cfg)
        cmd = docker + [
            "run", "-d", "-i", "--name", name, "--device", "/dev/kvm",
            "-p", f"127.0.0.1:{port}:5999",
            "-e", f"SHORTNAME={item['version']}",
            "-e", f"RAM={cfg['ram_gb']}",
            "-e", f"SMP={cfg['cpu_cores']}",
            "-e", f"CORES={cfg['cpu_cores']}",
            "-e", "AUDIO_DRIVER=none",  # konteynerde ses aygıtı yok
            "-e", "EXTRA=-display none -vnc 0.0.0.0:99,password=off,websocket=5700 "
                  "-device usb-ehci,id=zvehci -device usb-kbd,bus=zvehci.0 -device usb-tablet,bus=zvehci.0",
            item["image"],
        ]
        if gpu:
            wrapped = docker_osx_gpu_command(docker, item["image"])
            if wrapped is None:
                print(tr('[!] Konteyner oluşturulamadı.'))
                return
            extra = next(i for i, a in enumerate(cmd) if a.startswith("EXTRA="))
            cmd[extra] = " ".join([cmd[extra], *passthrough_qemu_args(gpu)])
            cmd[-1:] = ["--label", f"zerovm.gpu={gpu}",
                        "--device", "/dev/vfio/vfio", "--device", f"/dev/vfio/{vfio_devices(gpu)[0]}",
                        "--ulimit", "memlock=-1:-1", "--entrypoint", "/bin/bash",
                        item["image"], *wrapped]
        if subprocess.run(cmd).returncode != 0:
            print(tr('[!] Konteyner oluşturulamadı.'))
            return
        # Depo klasörü boş kalırsa sistem "kurulu" listesinde görünmez.
        os.makedirs(cfg["storage_dir"], exist_ok=True)
        with open(os.path.join(cfg["storage_dir"], ".docker_osx"), "w") as f:
            f.write(name)
    port = get_published_port(docker, name, 5999) or cfg.get("vnc_port", DEFAULT_VNC_PORT)
    print(tr('[+] {} başlatıldı. VNC adresi: 127.0.0.1:{}').format(item["name"], port))
    print(tr('[i] İlk açılışta kurtarma dosyaları indirilir; ekran birkaç dakika sonra gelebilir (docker logs {}).').format(name))
    if conn_choice == "2":
        if os.name != "nt" and open_local_vnc(port, item["name"]):
            return
    open_docker_osx_web(docker, item, cfg)


# (anakart kimliği, os türü) - OpenCorePkg macrecovery/recovery_urls.txt ile aynı
_MACOS_BOARDS = {
    "11": ("Mac-2BD1B31983FE1663", "default"),
    "12": ("Mac-E43C1C25D4880AD6", "default"),
    "13": ("Mac-B4831CEBD52A0C4C", "default"),
    "14": ("Mac-827FAC58A8FDFA22", "default"),
    "15": ("Mac-7BA5B2D9E42DDD94", "default"),
    "26": ("Mac-CFF7D910A743CAAF", "latest"),
}
# Eski sürümler ana kart kimliğiyle birlikte seri (MLB) ister (OpenCorePkg recovery_urls.txt).
_MACOS_MLB = {}
for _ver, _board, _mlb in (("10.7", "Mac-C3EC7CD22292981F", "00000000000F0HM00"),
                           ("10.8", "Mac-7DF2A3B5E5D671ED", "00000000000F65100"),
                           ("10.9", "Mac-F60DEB81FF30ACF6", "00000000000FNN100"),
                           ("10.10", "Mac-E43C1C25D4880AD6", "00000000000GDVW00"),
                           ("10.11", "Mac-FFE5EF870D7BA81A", "00000000000GQRX00"),
                           ("10.12", "Mac-77F17D7DA9285301", "00000000000J0DX00")):
    _MACOS_BOARDS[_ver] = (_board, "default")
    _MACOS_MLB[_ver] = _mlb
_APPLE_UA = "InternetRecovery/1.0"
_APPLE_EFI_KEY = int(
    "C3E748CAD9CD384329E10E25A91E43E1A762FF529ADE578C935BDDF9B13F2179D4855E6FC89E9E29CA12517D17DFA1EDCE0BEBF0EA7B461F"
    "FE61D94E2BDF72C196F89ACD3536B644064014DAE25A15DB6BB0852ECBD120916318D1CCDEA3C84C92ED743FC176D0BACA920D3FCF3158AF"
    "F731F88CE0623182A8ED67E650515F75745909F07D415F55FC15A35654D118C55A462D37A3ACDA08612F3F3F6571761EFCCBCC299AEE99B3"
    "A4FD6212CCFFF5EF37A2C334E871191F7E1C31960E010A54E86FA3F62E6D6905E1CD57732410A3EB0C6B4DEFDABE9F59BF1618758C751CD5"
    "6CEF851D1C0EAA1C558E37AC108DA9089863D20E2E7E4BF475EC66FE6B3EFDCF", 16)


def _apple_recovery_info(version):
    """Apple kurtarma sunucusundan imaj adresi ve indirme anahtarlarını alır (macrecovery protokolü)."""
    board, os_type = _MACOS_BOARDS.get(version, _MACOS_BOARDS["15"])
    rand = lambda n: "".join(random.choices("0123456789ABCDEF", k=n))
    conn = http.client.HTTPConnection("osrecovery.apple.com", timeout=30)
    try:
        conn.request("GET", "/", headers={"User-Agent": _APPLE_UA})
        resp = conn.getresponse()
        resp.read()
        sess = next((v.split(";", 1)[0] for k, v in resp.getheaders()
                     if k.lower() == "set-cookie" and v.startswith("session=")), "")
        if not sess:
            raise ValueError(f"Apple session alınamadı (HTTP {resp.status})")
        body = "\n".join([f"cid={rand(16)}", f"sn={_MACOS_MLB.get(version, '0' * 17)}", f"bid={board}",
                          f"k={rand(64)}", f"fg={rand(64)}", f"os={os_type}"])
        conn.request("POST", "/InstallationPayload/RecoveryImage", body=body,
                     headers={"Content-Type": "text/plain", "User-Agent": _APPLE_UA, "Cookie": sess})
        r2 = conn.getresponse()
        text = r2.read().decode("utf-8", "ignore")
    finally:
        conn.close()
    info = dict(line.split(": ", 1) for line in text.splitlines() if ": " in line)
    if not all(info.get(k) for k in ("AU", "AT", "CU", "CT")):
        raise ValueError(f"Apple Recovery URL alınamadı (HTTP {r2.status})")
    return {k: v.strip() for k, v in info.items()}


def _verify_apple_chunklist(dmg_path, cnk_path):
    """İmaj düz HTTP ile indiği için Apple imzalı parça listesiyle doğrulanır."""
    with open(cnk_path, "rb") as f:
        data = f.read()
    magic, hsize, fver, cmethod, smethod, count, coff, soff = struct.unpack_from("<4sIBBBxQQQ", data)
    if magic != b"CNKL" or hsize != 36 or fver != 1 or cmethod != 1 or smethod != 1 or coff != 36 \
            or soff != coff + 36 * count or len(data) != soff + 256:
        raise ValueError("chunklist biçimi geçersiz")
    digest = hashlib.sha256(data[:soff]).digest()
    expected = int("1" + "f" * 404 + "003031300d060960864801650304020105000420" + "0" * 64, 16) | int.from_bytes(digest, "big")
    if pow(int.from_bytes(data[soff:], "little"), 0x10001, _APPLE_EFI_KEY) != expected:
        raise ValueError("chunklist imzası geçersiz")
    with open(dmg_path, "rb") as f:
        for i in range(count):
            size, sha = struct.unpack_from("<I32s", data, coff + 36 * i)
            if hashlib.sha256(f.read(size)).digest() != sha:
                raise ValueError("indirilen imaj bozuk (sağlama uyuşmuyor)")
        if f.read(1):
            raise ValueError("indirilen imaj beklenenden büyük")


_OPENCORE_ISO_URL = "https://github.com/thenickdude/KVM-Opencore/releases/download/v21/OpenCore-v21.iso.gz"


def _macos_cpu(item):
    """Ventura (13) ve sonrası AVX2 ister; Penryn'de açılmaz."""
    ver = str(item.get("version") or "")
    return "Haswell-noTSX" if ver.isdigit() and int(ver) >= 13 else "Penryn"


def _ensure_macos_qemu_media(item, storage_dir):
    """macOS yerel QEMU için OpenCore.iso ve Apple kurtarma imajını (BaseSystem) hazırlar."""
    oc_iso = os.path.join(storage_dir, "OpenCore.iso")
    if not os.path.isfile(oc_iso) or os.path.getsize(oc_iso) < 1024 * 1024:
        arc = oc_iso + ".gz"
        print(tr('[*] OpenCore önyükleyici indiriliyor...'))
        try:
            _download_file(_OPENCORE_ISO_URL, arc, progress=True, check_html=True, label="OpenCore", timeout=30)
            _decompress_iso_archive(arc, ".gz", oc_iso)
        except DownloadPausedError as e:
            print(e)
            return None, None
        except Exception as e:
            print(tr('[!] OpenCore indirilemedi: {}').format(e))
            return None, None
        finally:
            if os.path.exists(arc):
                os.remove(arc)
    base_img = os.path.join(storage_dir, "BaseSystem.img")
    if os.path.isfile(base_img) and os.path.getsize(base_img) > 100 * 1024 * 1024:
        return oc_iso, base_img
    if has_installed_disk(storage_dir):
        return oc_iso, None
    if item.get("own_media"):
        big = lambda p: os.path.getsize(p) > 100 * 1024 * 1024
        if request_media(base_img, tr('{} için kurulum dosyasını seçin').format(item['name']), big):
            return oc_iso, base_img
        print(f"[!] Kurulum imajını şu konuma koyup tekrar başlatın: {base_img}")
        return oc_iso, None
    if _item_iso_url(item):
        return oc_iso, ensure_url_boot_iso(item, storage_dir)
    dmg_path = os.path.join(storage_dir, "BaseSystem.dmg")
    cnk_path = os.path.join(storage_dir, "BaseSystem.chunklist")
    try:
        info = _apple_recovery_info(str(item.get("version") or "15"))
        print(tr('[*] {} kurtarma imajı indiriliyor...').format(item["name"]))
        head = lambda token: {"User-Agent": _APPLE_UA, "Cookie": f"AssetToken={token}"}
        _download_file(info["CU"], cnk_path, headers=head(info["CT"]), timeout=60)
        _download_file(info["AU"], dmg_path, progress=True, headers=head(info["AT"]), label=item["name"], timeout=120)
        try:
            _verify_apple_chunklist(dmg_path, cnk_path)
        except ValueError:
            os.remove(dmg_path)
            raise
        qimg = find_qemu("qemu-img")
        if not qimg:
            raise ValueError("qemu-img bulunamadı")
        tmp = base_img + ".tmp"
        res = subprocess.run([qimg, "convert", "-f", "dmg", "-O", "raw", dmg_path, tmp], capture_output=True, text=True)
        if res.returncode != 0:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise ValueError("qemu-img dmg dönüştürme hatası: " + (res.stderr or "").strip()[-300:])
        os.replace(tmp, base_img)
        os.remove(dmg_path)
        os.remove(cnk_path)
        return oc_iso, base_img
    except DownloadPausedError as e:
        print(e)
        return oc_iso, None
    except Exception as e:
        print(tr('[!] macOS kurtarma imajı indirilemedi: {}').format(e))
        return oc_iso, None


WEB_ICON = """<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23101b33'/%3E%3Cpath fill='%2367baff' d='M6 6h20v5L14 21h12v5H6v-5l12-10H6z'/%3E%3C/svg%3E">"""


def viewer_page(title, family, vm_id, *, dashboard=False, lang=None, paused=False, token=""):
    TITLE, FAMILY, VM_ID = (html.escape(str(v)) for v in (title, family, vm_id))
    return f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{WEB_ICON}<title>{TITLE}</title>
<style>html,body{{margin:0;width:100%;height:100%;background:#070a10;color:#e2e8f0;font:12.5px/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;overflow:hidden;-webkit-font-smoothing:antialiased}}
body{{display:flex}}
#s{{flex:1;min-width:0;height:100%;touch-action:none;order:1;background:#000}}
#m{{position:fixed;left:16px;bottom:16px;background:rgba(15,23,42,.88);backdrop-filter:blur(10px);padding:8px 14px;border-radius:10px;border:1px solid rgba(255,255,255,.1);z-index:15;font-size:12px;color:#cbd5e1;box-shadow:0 8px 24px rgba(0,0,0,.4)}}
#side{{order:2;width:238px;background:#0b101b;border-left:1px solid rgba(255,255,255,.07);padding:12px;display:flex;flex-direction:column;gap:12px;box-sizing:border-box;z-index:10;flex-shrink:0;overflow-y:auto;scrollbar-width:thin;scrollbar-color:rgba(255,255,255,.14) transparent}}
#side::-webkit-scrollbar{{width:4px}}#side::-webkit-scrollbar-track{{background:transparent}}#side::-webkit-scrollbar-thumb{{background:rgba(255,255,255,.14);border-radius:4px}}
#side.min{{width:50px;padding:10px 7px;align-items:center}}
#side.min .lbl,#side.min .sec,#side.min .hdr-txt{{display:none}}
#side.min .grid{{grid-template-columns:1fr}}
#side.min .btn{{justify-content:center;padding:8px 0;width:34px}}
.top{{display:flex;align-items:center;justify-content:space-between;gap:8px;padding-bottom:10px;border-bottom:1px solid rgba(255,255,255,.07);width:100%}}
.hdr-txt{{display:flex;align-items:center;gap:7px;min-width:0}}
.dot{{width:7px;height:7px;border-radius:50%;background:#f59e0b;flex-shrink:0;box-shadow:0 0 8px rgba(245,158,11,.6)}}
.dot.ok{{background:#34d399;box-shadow:0 0 8px rgba(52,211,153,.6)}}
.ttl{{font-size:12px;font-weight:600;color:#f1f5f9;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.grp{{display:flex;flex-direction:column;gap:6px;width:100%}}
.sec{{font-size:10px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#64748b;padding:0 2px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:5px}}
.grid .wide{{grid-column:1 / -1}}
#dock{{display:none;position:fixed;left:50%;bottom:10px;transform:translate(-50%,calc(100% + 16px));transition:transform .2s cubic-bezier(.2,.8,.2,1);background:rgba(11,16,27,.86);border:1px solid rgba(255,255,255,.1);border-radius:14px;padding:7px 9px;gap:6px;z-index:30;backdrop-filter:blur(14px);box-shadow:0 12px 32px rgba(0,0,0,.55);flex-wrap:wrap;max-width:96vw;justify-content:center}}
#dock.show{{transform:translate(-50%,0)}}
body.fs #side{{display:none}}
body.fs #dock{{display:flex}}
.btn{{background:rgba(255,255,255,.035);color:#cbd5e1;border:1px solid rgba(255,255,255,.07);border-radius:8px;padding:7px 9px;font:11.5px/1.2 inherit;cursor:pointer;text-align:left;white-space:nowrap;display:flex;align-items:center;gap:6px;transition:background .15s,border-color .15s,color .15s;overflow:hidden}}
.btn svg{{width:14px;height:14px;flex-shrink:0;opacity:.85}}
.btn:hover{{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.15);color:#f8fafc}}
.btn.on{{background:rgba(94,234,212,.12);border-color:rgba(94,234,212,.34);color:#99f6e4}}
.btn.on svg{{opacity:1}}
.btn.warn{{color:#fca5a5;border-color:rgba(248,113,113,.2)}}
.btn.warn:hover{{background:rgba(239,68,68,.16);border-color:rgba(248,113,113,.45);color:#fecaca}}
.col{{padding:5px;width:26px;height:26px;justify-content:center;flex-shrink:0;border-radius:7px}}</style>
<div id="s"></div><div id="m">Bağlanıyor...</div>
<aside id="side" data-family="{FAMILY}" data-id="{VM_ID}">
<div class="top"><vm-scene aria-hidden="true"></vm-scene>
<div class="hdr-txt"><span class="ttl" title="{TITLE}">{TITLE}</span><span class="connection"><i class="dot" id="dot"></i><span id="link-state" role="status">Bağlanıyor...</span></span></div>
<button class="btn col" id="tog" type="button" aria-expanded="true" title="Paneli daralt/genişlet"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 18l6-6-6-6"/></svg></button></div>
<div class="grp"><div class="sec">Ekran<span id="resolution"></span></div><div class="grid">
<button class="btn wide" data-act="fs" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"/></svg><span class="lbl">Tam Ekran</span></button>
<button class="btn on" data-act="sc" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg><span class="lbl">Ölçekle</span></button>
<button class="btn on" data-act="rs" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="4" width="18" height="14" rx="2"/><path d="M8 21h8"/></svg><span class="lbl">Oto Boyut</span></button>
<button class="btn" data-act="vo" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7-11-7-11-7z"/><circle cx="12" cy="12" r="3"/></svg><span class="lbl">İzleme</span></button>
<button class="btn" data-act="shot" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg><span class="lbl">Görüntü</span></button>
</div></div>
<div class="stream-settings">
<label for="quality">Kalite</label><select id="quality"><option value="3">Hızlı</option><option value="6" selected>Dengeli</option><option value="9">Yüksek</option></select>
<button type="button" class="btn" id="reconnect" title="Yeniden bağlan"><svg viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="2"><path d="M21 3v6h-6M3 21v-6h6M4 9a8.5 8.5 0 0 1 15-3l2 3M3 15l2 3a8.5 8.5 0 0 0 15-3"/></svg></button>
</div>
<div class="grp"><div class="sec">Giriş</div><div class="grid">
<button class="btn wide" data-act="lk" type="button" title="Esc ile çık"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg><span class="lbl">Fare Kilidi</span></button>
<button class="btn" data-act="cad" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M8 14h8"/></svg><span class="lbl">Ctrl+Alt+Del</span></button>
<button class="btn" data-act="win" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 5l8-1v7H3zm10-1l8-1v8h-8zM3 13h8v7l-8-1zm10 0h8v8l-8-1z"/></svg><span class="lbl">Win Tuşu</span></button>
<button class="btn" data-act="atab" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M17 2l4 4-4 4M3 11V9a4 4 0 0 1 4-4h14M7 22l-4-4 4-4M21 13v2a4 4 0 0 1-4 4H3"/></svg><span class="lbl">Alt+Tab</span></button>
<button class="btn" data-act="af4" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M18 6L6 18M6 6l12 12"/></svg><span class="lbl">Alt+F4</span></button>
<button class="btn" data-act="prt" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18M3 9h18"/></svg><span class="lbl">PrtScn</span></button>
<button class="btn" data-act="paste" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1"/></svg><span class="lbl">Metin Yaz</span></button>
</div></div>
<div class="grp"><div class="sec">Sistem</div><div class="grid">
<button class="btn" data-act="pause" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg><span class="lbl">Duraklat</span></button>
<button class="btn" data-act="reset" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M23 4v6h-6M1 20v-6h6"/><path d="M3.5 9a9 9 0 0 1 14.8-3.4L23 10M1 14l4.7 4.4A9 9 0 0 0 20.5 15"/></svg><span class="lbl">Yeniden</span></button>
<button class="btn" data-act="acpi" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M18.36 6.64a9 9 0 1 1-12.73 0M12 2v10"/></svg><span class="lbl">Güç</span></button>
<button class="btn warn" data-act="quit" type="button"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="5" y="5" width="14" height="14" rx="2"/></svg><span class="lbl">Kapat</span></button>
</div></div>
</aside>
<button id="grip" type="button" aria-controls="dock" aria-expanded="false" title="Araç çubuğu"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="m5 15 7-7 7 7"/></svg><span class="grip-title">{TITLE}</span></button>
<div id="dock">
<button class="btn" data-act="fs" type="button">Tam Ekrandan Çık</button>
<button class="btn" data-act="lk" type="button" title="Esc ile çık">Fare Kilidi</button>
<button class="btn on" data-act="sc" type="button">Ölçekle</button>
<button class="btn" data-act="cad" type="button">Ctrl+Alt+Del</button>
<button class="btn" data-act="win" type="button">Win Tuşu</button>
<button class="btn" data-act="paste" type="button">Metin Yaz</button>
<button class="btn" data-act="shot" type="button">Görüntü</button>
<button class="btn" data-act="pause" type="button">Duraklat</button>
<button class="btn" data-act="reset" type="button">Yeniden Başlat</button>
<button class="btn warn" data-act="quit" type="button">Kapat</button>
</div>
<script type="module">
import RFB from "https://cdn.jsdelivr.net/gh/novnc/noVNC@v1.6.0/core/rfb.js";
const s=document.getElementById("s"),m=document.getElementById("m"),dock=document.getElementById("dock"),side=document.getElementById("side"),tog=document.getElementById("tog"),dot=document.getElementById("dot");
const embedded={json.dumps(dashboard)},vmId=side.dataset.id;
const wsUrl=new URL(embedded?"/screen-stream?id="+encodeURIComponent(vmId):"/websockify",location.href);
wsUrl.protocol=location.protocol==="https:"?"wss:":"ws:";
const channel=embedded&&window.BroadcastChannel?new BroadcastChannel("zvm-pointer-"+vmId):null;
let cur=null,scaled=true,resz=true,viewOnly=false,paused={json.dumps(paused)},retry=null;
const btns=a=>[...document.querySelectorAll(`[data-act="${{a}}"]`)];
const setLbl=(b,txt)=>{{const l=b.querySelector(".lbl");if(l)l.textContent=txt;else b.textContent=txt;}};
function go(){{
  clearTimeout(retry);
  const rfb=new RFB(s,wsUrl.href,{{shared:true}});
  cur=rfb;
  rfb.scaleViewport=scaled;rfb.resizeSession=resz;rfb.viewOnly=viewOnly;rfb.focusOnClick=true;
  rfb.qualityLevel=Number(document.getElementById("quality").value);
  rfb.addEventListener("desktopname",updateSize);
  rfb.addEventListener("connect",()=>{{m.hidden=true;dot.classList.add("ok");syncUI();rfb.focus()}});
  rfb.addEventListener("disconnect",()=>{{
   if(cur!==rfb)return;
   sizeObserver.disconnect();m.hidden=false;dot.classList.remove("ok");m.textContent="Yeniden bağlanılıyor...";syncUI();
   retry=setTimeout(async()=>{{
    try{{
     const r=await fetch(embedded?"/api/screen-state?id="+encodeURIComponent(vmId):"/screen-state",{{cache:"no-store",signal:AbortSignal.timeout(2500)}});
     if(r.ok&&(await r.json()).stopped===true&&cur===rfb)return finishViewer()
    }}catch(e){{}}
    if(cur===rfb)go()
   }},2000)
  }});
  const canvas=s.querySelector('canvas');
  if(canvas)sizeObserver.observe(canvas);
}}
function updateSize(){{
 const c=s.querySelector("canvas");
 document.getElementById("resolution").textContent=c?.width?`${{c.width}} × ${{c.height}}`:"";
}}
const sizeObserver=new ResizeObserver(updateSize);
function finishViewer(){{
 clearTimeout(retry);const old=cur;cur=null;old?.disconnect();sizeObserver.disconnect();channel?.close();
 if(document.pointerLockElement)document.exitPointerLock();
 if(document.fullscreenElement)document.exitFullscreen().catch(()=>{{}});
 const en=document.documentElement.lang==="en";
 window.endCard("done",en?"Powered off":"Kapalı",en?"Virtual machine stopped":"Sanal makine kapatıldı",
  en?"You can close this tab or start the machine again from ZeroVM.":"Bu sekmeyi kapatabilir veya makineyi ZeroVM üzerinden tekrar başlatabilirsin.",side.querySelector(".ttl").textContent)
}}
document.getElementById("quality").onchange=e=>{{if(cur)cur.qualityLevel=Number(e.target.value)}};
document.getElementById("reconnect").onclick=()=>{{const old=cur;cur=null;old?.disconnect();sizeObserver.disconnect();go()}};
s.addEventListener("pointermove",e=>{{
 if(!channel||viewOnly)return;
 const r=s.querySelector('canvas')?.getBoundingClientRect();
 if(r?.width&&r.height)channel.postMessage([(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height])
}});
s.addEventListener("pointerleave",()=>channel?.postMessage(null));
window.addEventListener('pagehide',()=>{{clearTimeout(retry);channel?.close();sizeObserver.disconnect();const old=cur;cur=null;old?.disconnect()}});
function syncUI(){{
  const isFs=!!document.fullscreenElement,isLk=!!document.pointerLockElement;
  document.body.classList.toggle("fs",isFs);
  if(!isFs){{dock.classList.remove("show");document.getElementById("grip").setAttribute("aria-expanded","false")}}
  btns("fs").forEach(b=>{{setLbl(b,isFs?"Tam Ekrandan Çık":"Tam Ekran");b.classList.toggle("on",isFs)}});
  btns("lk").forEach(b=>{{setLbl(b,isLk?"Kilitli (Esc)":"Fare Kilidi");b.classList.toggle("on",isLk)}});
  btns("sc").forEach(b=>b.classList.toggle("on",scaled));
  btns("rs").forEach(b=>b.classList.toggle("on",resz));
  btns("vo").forEach(b=>b.classList.toggle("on",viewOnly));
  btns("pause").forEach(b=>{{setLbl(b,paused?"Devam Et":"Duraklat");b.classList.toggle("on",paused)}});
  const linked=dot.classList.contains("ok");
  side.querySelector("vm-scene").dataset.state=linked?(paused?"paused":"running"):"off";
  document.getElementById("link-state").textContent=linked?(paused?"Duraklatıldı":"Bağlı"):m.textContent;
  for(const a of ["fs","lk","sc","rs","vo","pause"])btns(a).forEach(b=>b.setAttribute("aria-pressed",b.classList.contains("on")));
}}
function combo(keys){{if(!cur)return;keys.forEach(([ks,cd])=>cur.sendKey(ks,cd,true));[...keys].reverse().forEach(([ks,cd])=>cur.sendKey(ks,cd,false));}}
function typeText(txt){{if(!cur)return;for(const ch of txt){{if(ch==="\\n"){{cur.sendKey(0xFF0D,"Enter");continue}}const cp=ch.codePointAt(0);if(cp>=32&&cp<=126)cur.sendKey(cp,null);}}}}
async function qmp(cmd){{
 try{{
  const r=await fetch(embedded?"/api/screen-power":"/api/qmp",{{method:"POST",headers:{{"Content-Type":"application/json","X-Token":{json.dumps(token)}}},body:JSON.stringify({{cmd,id:vmId}})}});
  if(r.ok&&(await r.json()).ok)return true
 }}catch(e){{}}
 m.hidden=false;m.textContent=document.documentElement.lang==="en"?"Command failed":"Komut başarısız";
 setTimeout(()=>{{if(dot.classList.contains('ok'))m.hidden=true}},3000);return false
}}
tog.addEventListener("click",()=>{{const mini=side.classList.toggle("min");tog.setAttribute("aria-expanded",!mini)}});
document.addEventListener("click",async e=>{{
  const b=e.target.closest("[data-act]");
  if(!b){{if(cur)cur.focus();return}}
  const act=b.dataset.act;
  if(act==="fs"){{if(!document.fullscreenElement)document.documentElement.requestFullscreen?.();else document.exitFullscreen?.();}}
  else if(act==="lk"){{const c=s.querySelector("canvas");if(document.pointerLockElement)document.exitPointerLock?.();else if(c&&c.requestPointerLock)c.requestPointerLock();}}
  else if(act==="sc"){{scaled=!scaled;if(cur)cur.scaleViewport=scaled;syncUI();}}
  else if(act==="rs"){{resz=!resz;if(cur)cur.resizeSession=resz;syncUI();}}
  else if(act==="vo"){{viewOnly=!viewOnly;if(cur)cur.viewOnly=viewOnly;syncUI();}}
  else if(act==="shot"){{const c=s.querySelector("canvas");if(c){{const a=document.createElement("a");a.href=c.toDataURL("image/png");a.download="zerovm-ekran.png";a.click();}}}}
  else if(act==="cad"){{cur?.sendCtrlAltDel();}}
  else if(act==="win"){{cur?.sendKey(0xFFEB,"MetaLeft");}}
  else if(act==="atab"){{combo([[0xFFE9,"AltLeft"],[0xFF09,"Tab"]]);}}
  else if(act==="af4"){{combo([[0xFFE9,"AltLeft"],[0xFFC1,"F4"]]);}}
  else if(act==="prt"){{cur?.sendKey(0xFF61,"PrintScreen");}}
  else if(act==="paste"){{const t=prompt("Sanal makineye yazdırılacak metin:");if(t)typeText(t);}}
  else if(act==="pause"){{if(await qmp(paused?"cont":"stop")){{paused=!paused;syncUI();}}}}
  else if(act==="reset"){{if(paused){{if(!await qmp("cont"))return;paused=false;syncUI();}}await qmp("system_reset");}}
  else if(act==="acpi"){{await qmp("system_powerdown");}}
  else if(act==="quit"&&await qmp("quit"))return finishViewer();
  if(cur)cur.focus();
}});
document.addEventListener("fullscreenchange",()=>{{if(side.isConnected)syncUI()}});
document.addEventListener("pointerlockchange",()=>{{if(side.isConnected)syncUI()}});
window.addEventListener("focus",()=>{{if(cur)cur.focus()}});
go();syncUI();
</script>""".encode("utf-8") + _VNC_SKIN.replace("__LANG__", lang or get_lang()).encode("utf-8")


def ws_send_bin(sock, data):
    n = len(data)
    if n < 126:
        hdr = bytes([0x82, n])
    elif n < 65536:
        hdr = struct.pack("!BBH", 0x82, 126, n)
    else:
        hdr = struct.pack("!BBQ", 0x82, 127, n)
    sock.sendall(hdr + data)

def recv_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        c = sock.recv(n - len(buf))
        if not c:
            return None
        buf.extend(c)
    return bytes(buf)

def bridge_ws(client, vnc, active=None):
    # Keep TLS reads and writes on one thread; SSL may buffer a second frame.
    check_at = time.monotonic() + 10
    try:
        while True:
            if active and time.monotonic() >= check_at:
                if not active():
                    break
                check_at = time.monotonic() + 10
            buffered = isinstance(client, ssl.SSLSocket) and client.pending()
            ready = select.select([client, vnc], [], [], 0 if buffered else 5)[0]
            if vnc in ready:
                d = vnc.recv(65536)
                if not d:
                    break
                ws_send_bin(client, d)
            if not buffered and client not in ready:
                continue
            h = recv_exact(client, 2)
            if not h:
                break
            op = h[0] & 0x0F
            if op == 8:
                break
            masked = (h[1] & 0x80) != 0
            ln = h[1] & 0x7F
            if ln == 126:
                ex = recv_exact(client, 2)
                if not ex: break
                ln = struct.unpack("!H", ex)[0]
            elif ln == 127:
                ex = recv_exact(client, 8)
                if not ex: break
                ln = struct.unpack("!Q", ex)[0]
            if not masked or ln > 16 * 1024 * 1024 or (op >= 8 and ln > 125):
                break
            mask = recv_exact(client, 4)
            if not mask:
                break
            payload = recv_exact(client, ln) if ln else b""
            if payload is None:
                break
            if masked and mask:
                payload = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
            if op == 9:
                try: client.sendall(bytes([0x8A, len(payload)]) + payload)
                except OSError: break
                continue
            if op in (0, 1, 2) and payload:
                vnc.sendall(payload)
    except OSError:
        pass
    for s in (client, vnc):
        try: s.close()
        except OSError: pass


def _serve_screen_socket(self, vnc_port, active=None):
    key = self.headers.get("Sec-WebSocket-Key", "")
    acc = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
    vnc = None
    try:
        vnc = socket.create_connection(("127.0.0.1", vnc_port), timeout=10)
        banner = recv_exact(vnc, 12)
        if not banner or not re.fullmatch(rb"RFB \d{3}\.\d{3}\n", banner):
            raise OSError("Invalid VNC server")
        vnc.settimeout(30)
    except OSError:
        if vnc:
            vnc.close()
        self.send_error(502)
        return
    proto = (self.headers.get("Sec-WebSocket-Protocol") or "").split(",")[0].strip()
    resp = f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {acc}\r\n"
    if proto:
        resp += f"Sec-WebSocket-Protocol: {proto}\r\n"
    resp += "\r\n"
    self.close_connection = True
    with vnc:
        self.connection.sendall(resp.encode())
        ws_send_bin(self.connection, banner)
        bridge_ws(self.connection, vnc, active)


def viewer_power(vm, command):
    if command in ("stop", "cont"):
        return native_power_action(vm, "pause" if command == "stop" else "unpause")
    if command in ("system_powerdown", "system_reset", "quit"):
        return _native_qmp(vm, command) is not None
    return False


def _serve_builtin_vnc():
    BIND_HOST = os.environ["ZVM_BIND"]
    WEB_PORT = int(os.environ["ZVM_WEB"])
    VNC_PORT = int(os.environ["ZVM_VNC"])
    VM_DIR = os.environ.get("ZVM_DIR", "")
    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def do_GET(self):
            if (self.headers.get("Upgrade") or "").lower() == "websocket":
                return _serve_screen_socket(self, VNC_PORT)
            if self.path == "/screen-state":
                stopped = not _native_read_pid({"path": VM_DIR}, NATIVE_QEMU_PID)
                body = json.dumps({"stopped": stopped}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            body = viewer_page(os.environ.get("ZVM_TITLE", "ZeroVM"), os.environ.get("ZVM_FAMILY", "custom"),
                               os.environ.get("ZVM_VM_ID", ""), lang=os.environ.get("ZVM_LANG"),
                               paused=os.path.isfile(os.path.join(VM_DIR, ".paused")))
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def do_POST(self):
            if self.path != "/api/qmp":
                self.send_error(404)
                return
            ln = int(self.headers.get("Content-Length") or 0)
            try:
                cmd = json.loads(self.rfile.read(ln) or b"{}").get("cmd", "")
            except Exception:
                cmd = ""
            ok = bool(VM_DIR) and viewer_power({"path": VM_DIR}, cmd)
            body = json.dumps({"ok": ok}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            if ok and cmd == "quit" and VM_DIR:
                for fn in ("qemu.pid", "ws.pid", ".paused", "qmp.port"):
                    try: os.remove(os.path.join(VM_DIR, fn))
                    except OSError: pass
                threading.Timer(0.2, lambda: os._exit(0)).start()

    http.server.ThreadingHTTPServer((BIND_HOST, WEB_PORT), Handler).serve_forever()


# Shared browser visuals for the dashboard and the built-in QEMU viewer.
_HORIZON_CSS = r"""vm-horizon{position:absolute;inset:0;z-index:-2;overflow:hidden;pointer-events:none;background:linear-gradient(#11243f,#886d89 55%,#122039)}
vm-horizon canvas{position:absolute;width:104%;height:104%;left:-2%;top:-2%}
vm-horizon::after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 74% 61%,#ffd39633,transparent 32%);mix-blend-mode:screen}
@media(prefers-reduced-motion:no-preference){
 vm-horizon canvas{transition:transform 1.2s cubic-bezier(.18,.7,.26,1)}
 vm-horizon canvas:first-child{transform:translateX(var(--sky,0))}
 vm-horizon canvas:last-child{transform:translateX(var(--land,0))}
 vm-horizon::after{animation:afterglow 12s ease-in-out infinite alternate}
 vm-horizon::before{content:"";position:absolute;z-index:1;left:48%;top:0;width:80px;height:1px;background:linear-gradient(90deg,transparent,#fff);animation:meteor 17s linear infinite;opacity:0}
}
@keyframes afterglow{to{opacity:.28;transform:translateX(-7%)}}
@keyframes meteor{0%,67%,73%,100%{opacity:0}67%{transform:translate(0,0) rotate(24deg)}69%{opacity:.8}73%{transform:translate(205px,91px) rotate(24deg)}}"""

_HORIZON = r"""<vm-horizon aria-hidden="true"></vm-horizon>"""

_END_CSS = r"""
body.bye:has(.farewell){box-sizing:border-box;display:grid;grid-template:1fr/1fr;place-items:center;padding:18px;overflow:auto;background:radial-gradient(ellipse at 50% 38%,#1b3153,transparent 64%),#070e1b}
.farewell{box-sizing:border-box;width:min(100%,520px);position:relative;isolation:isolate;border-radius:25px;border:1px solid #ffffff24;box-shadow:0 32px 110px #0008;overflow:hidden;color:#f3f7ff;background:linear-gradient(130deg,#16233b,#0e1729);font:15px/1.55 "Segoe UI Variable Text","Segoe UI",sans-serif;text-align:center}
.farewell .sky{position:relative;isolation:isolate;height:clamp(126px,26vh,198px)}
.farewell .sky::after{content:"";position:absolute;inset:0;background:linear-gradient(transparent 55%,#142038aa)}
.farewell .wordmark{position:absolute;top:20px;left:25px;display:flex;align-items:center;gap:8px;z-index:1;font-size:18px;letter-spacing:-.5px;font-weight:700}
.farewell .wordmark::before{content:"";width:24px;height:20px;background:linear-gradient(#9de0ff,#357bfa);clip-path:polygon(0 0,100% 0,100% 24%,40% 74%,100% 74%,100% 100%,0 100%,0 76%,60% 26%,0 26%)}
.farewell .seal{display:grid;place-items:center;position:relative;width:62px;height:62px;border-radius:50%;margin:-32px auto 16px;background:#172d42;border:1px solid #83d8ff66;box-shadow:0 0 0 6px #142039,0 8px 28px #0003;color:#8bdaff}
.farewell .seal svg{width:29px;height:29px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round}
.farewell .copy-end{padding:0 clamp(20px,5vw,40px) 36px}
.farewell h1{font:600 clamp(24px,4vw,32px)/1.2 "Segoe UI Variable Display","Segoe UI",sans-serif;margin:10px 0 12px;letter-spacing:-.8px;color:#f7f9ff}
.farewell p{color:#bfcee5;line-height:1.55;margin:8px 0 0;overflow-wrap:anywhere}
.farewell .result{color:#80dabf;font-size:12px;letter-spacing:.1em;text-transform:uppercase;font-weight:650}
.farewell[data-result=error] :is(.result,.seal){color:#ffb69d}
.farewell[data-result=pending] .result{color:#abccff}
@media(prefers-reduced-motion:no-preference){
 .farewell{animation:end-arrive .4s ease-out}
 .farewell[data-result=pending] .seal svg{animation:end-spin 1.4s linear infinite}
}
@keyframes end-spin{to{transform:rotate(360deg)}}
@keyframes end-arrive{from{opacity:0;transform:translateY(12px)}}
"""

_END_JS = r"""
function endCard(state,status,title,text,detail=''){
 const paths={pending:'M12 3a9 9 0 1 1-9 9',error:'M12 5v9m0 4v1',done:'M12 2v10M6 5a9 9 0 1 0 12 0'};
 // The standalone viewer appends its theme after the screen markup.
 document.querySelectorAll('body > style').forEach(style=>document.head.append(style));
 document.body.className='bye';document.title=title;
 document.body.innerHTML=`<section class="farewell" data-result="${state}" role="status">
  <div class="sky"><vm-horizon aria-hidden="true"></vm-horizon><span class="wordmark">ZeroVM</span></div>
  <div class="seal"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[state]}"/></svg></div>
  <div class="copy-end"><div class="result"></div><h1></h1><p></p></div></section>`;
 const copy=document.querySelector('.copy-end');
 copy.querySelector('.result').textContent=status;
 copy.querySelector('h1').textContent=title;
 copy.querySelector('p').textContent=text;
 if(detail){const p=document.createElement('p');p.textContent=detail;copy.append(p)}
}
"""

_LANDSCAPE = r"""<script>
// The sky and forest are drawn once per size; pointer movement only shifts the layers.
customElements.define('vm-horizon',class extends HTMLElement{
 connectedCallback(){
  this.innerHTML='<canvas></canvas><canvas></canvas>';
  this.resize=new ResizeObserver(()=>this.paint());
  this.resize.observe(this);
  const host=this.parentElement,sub=this.events=new AbortController();
  if(matchMedia('(hover:hover) and (prefers-reduced-motion:no-preference)').matches){
   const shift=x=>{
    this.style.setProperty('--sky',-x*3+'px');
    this.style.setProperty('--land',x*7+'px')
   };
   host.addEventListener('pointermove',e=>{
    const r=host.getBoundingClientRect();
    shift(2*(e.clientX-r.left)/r.width-1)
   },{signal:sub.signal});
   host.addEventListener('pointerleave',()=>shift(0),{signal:sub.signal})
  }
 }
 disconnectedCallback(){this.resize.disconnect();this.events.abort()}
 paint(){
  const w=this.clientWidth,h=this.clientHeight;
  if(!w||!h)return;
  const scale=Math.min(2,Math.max(1.25,devicePixelRatio),2400/w,1600/h);
  const [sky,land]=Array.from(this.children,c=>{
   c.width=Math.round(w*scale);c.height=Math.round(h*scale);
   const ctx=c.getContext('2d');ctx.scale(scale,scale);return ctx
  });
  let seed=193;
  const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  const vertical=(ctx,top,bottom,colors)=>{
   const g=ctx.createLinearGradient(0,top,0,bottom);
   colors.forEach((c,i)=>g.addColorStop(i/(colors.length-1),c));return g
  };
  const compact=w<550&&w/h>1.6;
  const sun=w*(compact ? .84 : w/h>1.6 ? .755 : .61),y=h*(compact ? .28 : .405),r=Math.min(w*.052,h*.091);
  sky.fillStyle=vertical(sky,0,h*.77,['#142849','#405582','#927998','#f1aa93','#ffce9b']);
  sky.fillRect(0,0,w,h);
  const glow=sky.createRadialGradient(sun,y,0,sun,y,h*.96);
  glow.addColorStop(0,'#ffedac');glow.addColorStop(.19,'#ffb87bbb');glow.addColorStop(.55,'#ff8b6560');glow.addColorStop(1,'#ff938000');
  sky.fillStyle=glow;sky.fillRect(0,0,w,h);
  for(let i=0;i<w*.34;i++){
   const x=rnd()*w,t=rnd()*.43;
   sky.fillStyle=`rgba(255,255,255,${rnd()*(.8-t*1.8)})`;
   sky.beginPath();sky.arc(x,t*h,rnd()**3*.9+.18,0,7);sky.fill()
  }
  sky.fillStyle='#fff6d6';sky.beginPath();sky.arc(sun,y,r,0,7);sky.fill();
  for(let i=0;i<100;i++){
   sky.fillStyle=`rgba(255,213,183,${rnd()*.065})`;
   sky.beginPath();sky.ellipse(w*rnd(),h*(.26+rnd()*.32),w*rnd()*.14,h*rnd()*.009,-.04,0,7);sky.fill()
  }
  // Midpoint displacement gives each mountain range an irregular silhouette.
  const ridge=(ctx,level,depth,rough,color,fog,trees)=>{
   const heights=new Float32Array(w+1);
   const split=(l,b,amp)=>{
    if(b-l<=1)return;
    const m=(l+b)>>1;
    heights[m]=(heights[l]+heights[b])/2+(rnd()-.5)*amp;
    split(l,m,amp*.59);split(m,b,amp*.59)
   };
   split(0,w,h*rough);
   const offset=heights[Math.round(sun)];
   ctx.fillStyle=vertical(ctx,h*(level-.15),h*(level+.25),[color,fog]);
   ctx.beginPath();ctx.moveTo(0,h);
   for(let x=0;x<=w;x++){
    const dist=Math.min(1,Math.abs(x-sun)/(w*.32));
    heights[x]+=h*(level-depth*dist)-offset;
    ctx.lineTo(x,heights[x])
   }
   ctx.lineTo(w,h);ctx.closePath();ctx.fill();
   if(!trees)return;
   ctx.beginPath();
   for(let x=0;x<w;x+=.8+rnd()*1.8){
    const z=trees*(.18+rnd()**3)*Math.min(1,Math.abs(x-sun)/(w*.24)+.17);
    const base=heights[Math.floor(x)]+2;
    ctx.moveTo(x,base-z);
    for(let j=1;j<9;j++)ctx.lineTo(x-z*j*(.009+rnd()*.013),base-z+j*z/8);
    for(let j=8;j>0;j--)ctx.lineTo(x+z*j*(.009+rnd()*.013),base-z+j*z/8);
    ctx.closePath()
   }
   ctx.fill()
  };
  ridge(sky,.56,.11,.37,'#916d88','#fdbb98',0);
  ridge(sky,.645,.13,.35,'#565782','#d89c9c',0);
  ridge(sky,.72,.16,.32,'#384674','#b795a8',0);
  ridge(sky,.80,.15,.25,'#243661','#827598',h*.035);
  ridge(land,.91,.24,.22,'#172747','#46507b',h*.08);
  ridge(land,1.04,.28,.22,'#09172c','#14213d',h*.18)
 }
});
</script>"""

_SCENE_CSS = r"""vm-scene,.vista,.dust,.beam{position:absolute;inset:0;pointer-events:none}
vm-scene{z-index:-2;transition:filter .6s}
vm-scene[data-state=off]{filter:brightness(.61) saturate(.62)}
vm-scene[data-state=paused]{filter:saturate(.65)}
.vista{isolation:isolate;overflow:hidden;background:radial-gradient(ellipse 38% 130% at 78% 65%,color-mix(in srgb,var(--hue) 50%,#10162d),transparent),linear-gradient(120deg,#0a142a,color-mix(in srgb,var(--hue) 20%,#0b1222))}
.scenery{position:absolute;left:76%;top:50%;height:100%;width:auto;aspect-ratio:3;translate:-58% -50%;stroke:none;overflow:visible;animation:drift 10s ease-in-out infinite alternate}
.dust{inset:-60px;background:radial-gradient(circle,#ffffffaa .7px,transparent 1.5px) 0 0/79px 67px,radial-gradient(circle,var(--shine) .7px,transparent 1.2px) 29px 7px/49px 53px;opacity:.54;animation:driftDust 13s linear infinite alternate}
.circuit::before{content:"";position:absolute;inset:0;background:radial-gradient(var(--shine) 1px,transparent 1.5px) 0 0/13px 13px;opacity:.21}
.phosphor::before{content:"";position:absolute;inset:0;z-index:1;background:repeating-linear-gradient(#11072330 0 1px,transparent 1px 4px)}
.beam{inset:0 auto 0 0;width:35%;background:linear-gradient(105deg,transparent 16%,color-mix(in srgb,var(--shine) 33%,transparent),transparent 76%);mix-blend-mode:screen;animation:scan 6s ease-in-out infinite}
.trail{stroke-dasharray:20 80;animation:trace 4s linear infinite}
.pane{animation:prism 5s ease-in-out alternate infinite}
.ribbon{animation:silk 9s ease-in-out alternate infinite}
vm-scene[data-state=restarting] .beam{animation-duration:1.4s}
@keyframes drift{from{transform:translate(-2%,2%) scale(1.02)}to{transform:translate(2%,-2%) scale(1.09)}}
@keyframes driftDust{to{transform:translate(35px,-52px);opacity:.85}}
@keyframes scan{0%{transform:translateX(-100%)}85%,100%{transform:translateX(310%)}}
@keyframes trace{to{stroke-dashoffset:-100}}
@keyframes prism{to{translate:16px -10px;opacity:.45}}
@keyframes silk{to{translate:-58px 24px;opacity:.55}}
vm-scene:is([idle],[data-state=off],[data-state=paused]) :is(.scenery,.dust,.beam,.trail,.pane,.ribbon){animation-play-state:paused}
vm-scene:is([idle],[data-state=off],[data-state=paused]) vm-horizon::before,
vm-scene:is([idle],[data-state=off],[data-state=paused]) vm-horizon::after{animation-play-state:paused}
vm-scene:not([data-state=running]) canvas,html[data-motion=off] vm-horizon canvas{transform:none}
html[data-motion=balanced] .dust{display:none}
html[data-motion=balanced] :is(.pane,.ribbon,.scenery){animation:none}
html[data-motion=balanced] .beam{animation-duration:10s}
html[data-motion=off] :is(body,body *),html[data-motion=off] body *::before,html[data-motion=off] body *::after{animation:none!important;transition:none!important}
"""

_SCENE_JS = r"""const LG={lubuntu:['#2f7fd3','L'],ubuntu_mate:['#87a556','UM'],ubuntu_budgie:['#e2622a','UB'],ubuntu_studio:['#2f9fd8','US'],ubuntu_cinnamon:['#c2502a','UC'],lmde:['#6bb34a','LM'],garuda:['#c0397a','G'],void_i686:['#478061','V'],crux:['#5c6aa0','CX'],sourcemage:['#7a6bb8','SM'],lfs:['#8a93a6','LF'],macos:['#8a93a6','M'],windows:['#2d7fd3','W'],android:['#3ddc84','A'],ios:['#111827','iOS'],ubuntu:['#e2622a','U'],ubuntus:['#e2622a','U'],kubuntu:['#2f8fd0','K'],xubuntu:['#4a6fd8','X'],
 mint:['#6bb34a','M'],zorin:['#2f9fd8','Z'],debian:['#c2335a','D'],fedora:['#3c6eb4','F'],arch:['#2a9ad4','A'],antix:['#c0392b','aX'],cachy:['#2fb5a0','C'],manjaro:['#35b57a','M'],
 gentoo:['#7a6bb8','G'],nixos:['#5277c3','N'],kali:['#3a6ea5','K'],tails:['#8a63d2','T'],suse:['#4fae3c','S'],mx:['#6b7686','MX'],alma:['#2f8f9d','A'],
 rocky:['#10b981','R'],centos:['#9a52c0','C'],slack:['#5c6aa0','S'],alpine:['#2377bd','A'],zima:['#3b82f6','Z'],freebsd:['#c4343c','F'],openbsd:['#d9a21b','O'],netbsd:['#e67e22','N'],
 endeavouros:['#7f3fbf','E'],popos:['#48b9c7','P'],void:['#478061','V'],devuan:['#4d4d4d','Dv'],tinycore:['#5a9bd5','TC'],puppy:['#e07b39','Pp'],bodhi:['#4e9a06','B'],q4os:['#2f6f9f','Q4'],mageia:['#2397d4','Mg'],solus:['#5294e2','So'],parrot:['#15e0ed','Pr'],sysrescue:['#d9534f','SR'],gparted:['#e67e22','GP'],clonezilla:['#3b82f6','CZ'],
 dragonflybsd:['#d64541','DF'],ghostbsd:['#3498db','GB'],opnsense:['#d94f00','OP'],midnightbsd:['#2c3e50','MB'],
 haiku:['#2b9e4b','H'],reactos:['#2d7fd3','R'],freedos:['#005a9c','FD'],minix3:['#c0392b','M3'],openindiana:['#3478b5','OI'],"9front":['#8c6d46','9F'],templeos:['#3b82f6','T']};
function osIdentity(id,name,fam){
 const base=String(id).toLowerCase().split('_u_')[0].replace(/(?:_(?:klon\d+|arm64|armv7|arm32|i386|x86_64|x64))+$/,'');
 const k=base.startsWith(fam+'_')?base.slice(fam.length+1):base;
 const key=['macos','windows','android','ios'].includes(fam)?fam:k;
 const [color,letter]=fam!=='custom'&&Object.hasOwn(LG,key)?LG[key]:['#7b8494',String(name||'?').trim().charAt(0).toUpperCase()];
 return {k,color,letter}
}
const reducedMotion=matchMedia('(prefers-reduced-motion:reduce)');
function sceneStyle(v){
 const {color}=osIdentity(v.id,v.name,v.family);
 switch(v.family){
  case 'windows':return ['prism','#2886ff','#65f3ff'];
  case 'macos':case 'ios':return ['silk','#fb677c','#9562ff'];
  case 'linux':return ['orbit',color,'#ffda9c'];
  case 'android':return ['circuit','#1acd88','#adff95'];
  case 'bsd':case 'other':return ['phosphor','#ff733b','#ffcd64'];
  default:return ['aurora','#50a6b5','#b4dbff']
 }
}
let sceneSerial=0;
// Each SVG owns its paint servers, including during the outgoing scene's fade.
function sceneArt(kind){
 const prefix='s'+(++sceneSerial),paint=id=>`url(#${prefix}${id})`;
 const repeat=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
 const glass=paint('glass'),lit=paint('lit'),core=paint('core');
 let shapes='';
 if(kind==='orbit'){
  shapes=`<g transform="rotate(-18 410 120)">
   ${repeat(8,i=>`<ellipse cx="410" cy="120" rx="${106+i*24}" ry="${26+i*10}" stroke="${lit}" opacity="${.9-i*.1}"/>`)}
   <circle cx="410" cy="120" r="70" fill="${core}" stroke="${lit}"/>
   ${repeat(3,i=>`<path class="trail" pathLength="100" d="M${252-i*40} 120a${158+i*40} ${41+i*17} 0 0 0 ${316+i*80} 0" stroke="${lit}" stroke-width="${3-i*.7}" style="animation-delay:-${i*1.2}s"/>`)}
   <circle cx="248" cy="94" r="10" fill="${core}"/><circle cx="601" cy="146" r="5" fill="white"/>
  </g>`
 }else if(kind==='prism'){
  shapes=`<g transform="translate(425 118) rotate(-22) skewX(12)">
   ${repeat(11,i=>`<rect class="pane" x="${i*25-212}" y="${-127+i*6}" width="173" height="${255-i*12}" rx="29" fill="${glass}" stroke="${lit}" stroke-width="1.6" style="animation-delay:-${i*.42}s"/>`)}
  </g>`
 }else if(kind==='circuit'){
  shapes=repeat(14,i=>{
   const y=8+i*17,x=310+Math.abs(i-7)*23;
   const path=`M${x-370} ${y}h210l45 ${i<7?34:-34}h110`;
   return `<path d="${path}" stroke="${glass}" stroke-width="2"/><path class="trail" d="${path}" pathLength="100" stroke="${lit}" stroke-width="2" style="animation-delay:-${i*.35}s"/>`
  })+`<g transform="translate(428 120)">${repeat(6,i=>`<path transform="scale(${1.16-i*.14})" d="M0-100 87-50V50L0 100-87 50V-50Z" stroke="${lit}" stroke-width="2" fill="${glass}"/>`)}<circle r="21" fill="${core}"/></g>`
 }else if(kind==='phosphor'){
  shapes=`<circle cx="424" cy="110" r="91" fill="${lit}"/>
   ${repeat(13,i=>`<rect x="315" y="${80+i*10}" width="218" height="${1+i*.5}" fill="#160f20"/>`)}
   <path fill="#170f20" d="M0 160L230 115 370 173 445 147 500 155 650 101 740 135V260H0Z"/>
   <g stroke="${lit}" opacity=".76">${repeat(24,i=>`<path d="M424 149L${i*60-290} 264"/>`)}
   ${repeat(9,i=>`<path d="M0 ${151+i*i*1.55}H740"/>`)}</g>`
 }else{
  const silk=kind==='silk';
  shapes=repeat(4,i=>`<g class="ribbon" style="animation-delay:-${i*2.4}s" transform="translate(0 ${i*31})">
   ${repeat(15,j=>`<path d="M-50 ${170+j*4}C180 ${-160+i*44+j*5} 310 ${290-j*8} 475 ${92-i*31+j*5}S665 ${-90+j*7} 800 42" stroke="${j===0?lit:glass}" opacity="${silk ? .9 : .48}" stroke-width="${silk?5:2.5}"/>`)}
  </g>`)
 }
 return `<svg class="scenery" viewBox="0 0 720 240" aria-hidden="true">
  <defs>
   <linearGradient id="${prefix}glass" x2="1" y2="1"><stop stop-color="var(--hue)" stop-opacity=".04"/><stop offset=".45" stop-color="var(--hue)" stop-opacity=".64"/><stop offset=".78" stop-color="var(--shine)" stop-opacity=".18"/><stop offset="1" stop-color="#fff" stop-opacity=".7"/></linearGradient>
   <linearGradient id="${prefix}lit" x2=".85" y2=".55"><stop stop-color="var(--hue)"/><stop offset=".5" stop-color="var(--shine)"/><stop offset=".7" stop-color="#fff"/><stop offset="1" stop-color="var(--hue)"/></linearGradient>
   <radialGradient id="${prefix}core" cx=".3" cy=".2" r=".82"><stop stop-color="#fff6db"/><stop offset=".23" stop-color="var(--shine)"/><stop offset=".6" stop-color="var(--hue)"/><stop offset="1" stop-color="#100f23"/></radialGradient>
  </defs>${shapes}</svg>`
}
class VmScene extends HTMLElement{
 connectedCallback(){
  this.visible=false;
  this.observer=new IntersectionObserver(([entry])=>{this.visible=entry.isIntersecting;this.sync()});
  this.observer.observe(this);
  this.sync=()=>this.toggleAttribute('idle',!this.visible||document.hidden);
  document.addEventListener('visibilitychange',this.sync);
  this.sync()
 }
 disconnectedCallback(){
  this.observer.disconnect();document.removeEventListener('visibilitychange',this.sync);
  this.fade?.cancel()
 }
 show(v){
  const [kind,hue,shine]=sceneStyle(v);
  const landscape=document.documentElement.dataset.scene==='landscape';
  this.dataset.state=['running','paused','restarting'].includes(v.state)?v.state:'off';
  document.body.style.setProperty('--vm-color',landscape?'var(--a)':hue);
  const key=JSON.stringify([v.id,kind,hue,landscape]);
  if(this.key===key)return;
  this.key=key;
  this.fade?.cancel();
  while(this.childElementCount>1)this.firstElementChild.remove();
  const previous=this.lastElementChild;
  const layer=document.createElement('div');
  layer.className='vista '+(landscape?'landscape':kind);
  layer.style.setProperty('--hue',hue);layer.style.setProperty('--shine',shine);
  layer.innerHTML=landscape?art:sceneArt(kind)+'<i class="dust"></i><i class="beam"></i>';
  this.append(layer);
  if(!previous)return;
  if(reducedMotion.matches||document.documentElement.dataset.motion==='off'){previous.remove();return}
  this.fade=layer.animate([{opacity:0},{opacity:1}],{duration:480,easing:'ease-out'});
  this.fade.onfinish=()=>previous.remove()
 }
}
customElements.define('vm-scene',VmScene);
"""

# ZeroVM ekran sayfasına eklenen tema ve dil katmanı
_VNC_SKIN = _LANDSCAPE + "<script>" + _END_JS + "</script><style>" + _HORIZON_CSS + _SCENE_CSS + _END_CSS + """
:root{--side:#141a26;--line:#ffffff19;--hover:#242d3e;--text:#f2f5fc;--mute:#a4aec1;--a:#99caff;--bg:#0c1019}
@media(prefers-color-scheme:light){:root{--bg:#f2f5f8;--side:#fff;--hover:#dde6ee;--line:#d3dde6;--text:#14202b;--mute:#586a7b;--a:#0f766e}}
:root[data-theme=oled]{--bg:#000;--side:#0a0a0c;--hover:#1d1d24;--line:#2b2b35;--text:#f1f3fb;--mute:#a0a8c0;--a:#e5e7eb;--g1:#333a55;--g2:#1f4a4a;--g3:#3b2148}
:root[data-theme=synth]{--bg:#160a2b;--side:#1f0f3b;--hover:#3a1e63;--line:#4c2a7d;--text:#f1f3fb;--mute:#b3a8d0;--a:#ff6ad5;--g1:#ff2fb3;--g2:#00d5ff;--g3:#ff9e2c}
:root[data-theme=forest]{--bg:#07150f;--side:#0c1f16;--hover:#1a3829;--line:#27503b;--text:#f1f3fb;--mute:#9bbcaa;--a:#86efac;--g1:#16a34a;--g2:#0d9488;--g3:#a3e635}
:root[data-theme=sunset]{--bg:#1c0e10;--side:#271416;--hover:#452325;--line:#613233;--text:#f1f3fb;--mute:#c7a3a0;--a:#fdba74;--g1:#f97316;--g2:#e11d48;--g3:#facc15}
:root[data-theme=light]{--bg:#eef1f9;--side:#fff;--hover:#e6eaf6;--line:#d5dcee;--text:#151b2c;--mute:#5b6785;--a:#4f46e5;--g1:#a5b4fc;--g2:#99f6e4;--g3:#f0abfc}
body{box-sizing:border-box;height:100%;padding:8px;gap:8px;color:var(--text);isolation:isolate;--vm-color:var(--a);background:radial-gradient(ellipse at top right,color-mix(in srgb,var(--vm-color) 18%,transparent),transparent 46%),var(--bg);font-family:"Segoe UI Variable Text","Segoe UI",sans-serif}
#s{border-radius:16px;overflow:hidden;height:auto}
#side,#side *,#dock,#dock *{box-sizing:border-box}
#side{background:color-mix(in srgb,var(--side) 94%,transparent);border:1px solid var(--line);border-radius:19px;gap:14px;padding:10px;color:var(--text);overflow-x:hidden;scrollbar-width:thin}
#side>*{flex:none;min-width:0}
#m,#dock{background:var(--side);color:var(--text);border-color:var(--line)}
.top{position:relative;isolation:isolate;overflow:hidden;border:1px solid #ffffff20;border-radius:13px;min-height:90px;padding:12px;gap:4px;color:white;background:#101a30}
.top::before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(95deg,#0b132bec,#0b132b72 69%,transparent)}
.top .scenery{left:82%;height:82%;fill:none;stroke-linecap:round;stroke-linejoin:round}
.hdr-txt{display:grid;gap:8px}
.ttl{color:white;font-size:15px;font-weight:650;letter-spacing:-.25px}
.connection{display:flex;align-items:center;gap:6px;color:#e5edff;font-size:11px}
.grp{gap:6px}.grid{gap:4px;grid-template-columns:repeat(2,minmax(0,1fr))}
.sec{display:flex;align-items:center;gap:10px;color:var(--mute);font-size:10px;letter-spacing:.13em;font-weight:650;padding:0 6px}
.sec::after{content:"";height:1px;background:var(--line);flex:1}
.btn{background:transparent;border:1px solid transparent;color:var(--text);border-radius:9px;min-width:0;height:35px;padding:0 10px;gap:10px;font:500 13px "Segoe UI Variable Text","Segoe UI",sans-serif}
.btn:focus-visible{outline:2px solid var(--a);outline-offset:-2px}
.grid>.btn{grid-column:1/-1}
.btn svg{width:16px;height:16px;color:var(--mute);opacity:1}
.btn:hover{background:var(--hover);border-color:transparent;color:var(--text)}
.btn:hover svg{color:var(--text)}
.btn.on{background:color-mix(in srgb,var(--vm-color) 16%,transparent);border-color:transparent;color:var(--text);box-shadow:inset 3px 0 var(--vm-color)}
.btn.on svg{color:color-mix(in srgb,var(--vm-color) 55%,var(--text))}
#side:not(.min) .btn:is([data-act=sc],[data-act=rs],[data-act=vo])::after{content:"";margin-left:auto;width:22px;height:12px;border-radius:12px;background:radial-gradient(circle at 6px 6px,var(--mute) 4px,transparent 4.5px),var(--line)}
#side:not(.min) .btn.on:is([data-act=sc],[data-act=rs],[data-act=vo])::after{background:radial-gradient(circle at 16px 6px,white 4px,transparent 4.5px),color-mix(in srgb,var(--vm-color) 78%,#162244)}
.btn[data-act=fs]{justify-content:center;box-shadow:inset 0 1px #ffffff35;font-weight:600;color:white;background:linear-gradient(115deg,color-mix(in srgb,var(--vm-color) 74%,#162244),color-mix(in srgb,var(--vm-color) 45%,#142042))}
.btn[data-act=fs] svg,.btn[data-act=fs]:hover svg{color:white}
.btn[data-act=fs]:hover{filter:brightness(1.08)}
.grid>:is([data-act=cad],[data-act=win],[data-act=atab],[data-act=af4],[data-act=prt],[data-act=paste]){grid-column:auto;border-color:var(--line);justify-content:center;height:30px;padding:0 6px;margin:1px;font-size:12px}
.grid>:is([data-act=cad],[data-act=win],[data-act=atab],[data-act=af4],[data-act=prt],[data-act=paste]) svg{display:none}
.btn.col{height:28px;width:28px;padding:0;justify-content:center;background:#101b3599;border-color:#ffffff40}
.btn.col svg,.btn.col:hover svg{color:white}
.btn.warn,.btn.warn svg,.btn.warn:hover svg{color:#f87171}
#dock{width:max-content;max-width:96vw;max-height:65vh;overflow:auto;gap:3px;padding:7px;border-radius:16px}
#dock .btn{flex-shrink:0}
#side.min .top{padding:0;min-height:36px;justify-content:center;border:none;background:transparent}
#side.min .top::before,#side.min vm-scene{display:none}
#side.min #tog svg{transform:rotate(180deg)}
#side.min #tog{background:var(--hover);border-color:var(--line)}
#side.min #tog svg{color:var(--text)}
#side.min .grid{grid-template-columns:minmax(0,1fr)}
#side.min .grp{padding-top:6px;border-top:1px solid var(--line)}
#side.min .btn{max-width:100%}
#side.min{scrollbar-width:none}
#side.min::-webkit-scrollbar{display:none}
@media(max-height:810px){
 #side{gap:9px;padding:8px}.top{min-height:68px;padding:9px}.grid{gap:2px}.btn{height:31px}
}
@media(max-width:620px){
 body{gap:4px;padding:4px}#side:not(.min){position:absolute;right:4px;top:4px;bottom:4px;background:var(--side);box-shadow:-16px 0 64px #0006}
}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
#side::-webkit-scrollbar-thumb{background:var(--line)}
#side.min{width:54px;padding:12px 8px}
#side.min .sec{display:none}
#side.min .btn{width:36px;padding:0;justify-content:center;margin:0}
#side.min .grid>.btn{grid-column:auto;border-color:transparent}
#side.min .btn svg{display:block}
body.fs{padding:0}body.fs #s{border-radius:0}
#resolution{margin-left:auto;font:11px "Cascadia Mono",monospace;letter-spacing:0;order:1}
.stream-settings{display:flex;align-items:center;gap:8px;padding-left:9px;color:var(--mute)}
.stream-settings select{flex:1;min-width:0;border:1px solid var(--line);border-radius:8px;color:var(--text);background:var(--side);padding:6px}
#reconnect{padding:0 8px;justify-content:center;background:var(--hover)}
#side.min .stream-settings{padding:0}
#side.min .stream-settings :is(label,select){display:none}
#side:not(.min) .grp{border:1px solid var(--line);border-radius:13px;padding:9px 6px;background:linear-gradient(125deg,color-mix(in srgb,var(--vm-color) 6%,transparent),transparent)}
#side:not(.min){width:clamp(248px,15vw,286px);gap:10px}
#side:not(.min) .top{min-height:96px}
@media(max-height:810px){#side:not(.min) .top{min-height:64px}#side:not(.min){gap:6px}#side:not(.min) .grp{padding:5px}}
#grip{display:none}
body.fs #grip{display:flex;align-items:center;gap:8px;position:fixed;bottom:0;left:50%;transform:translateX(-50%);max-width:65vw;height:26px;padding:0 22px;border:1px solid var(--line);border-bottom:0;border-radius:13px 13px 0 0;background:color-mix(in srgb,var(--side) 90%,transparent);backdrop-filter:blur(16px);color:var(--text);box-shadow:0 -4px 25px #0004;cursor:pointer;z-index:31}
.grip-title{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12px}
#grip svg{color:var(--vm-color);transition:transform .2s}
#grip[aria-expanded=true] svg{transform:rotate(180deg)}
body.fs #dock{bottom:32px;visibility:hidden;transform:translate(-50%,calc(100% + 42px));transition:transform .25s ease,visibility .25s}
body.fs #dock.show{visibility:visible;transform:translate(-50%,0)}
@media(hover:none){body.fs #grip{height:36px}body.fs #dock{bottom:42px}}
</style><script>
(()=>{
const root=document.documentElement;
const side=document.getElementById('side'),toggle=document.getElementById('tog');
const dock=document.getElementById('dock'),grip=document.getElementById('grip');
const showDock=open=>{dock.classList.toggle('show',open);grip.setAttribute('aria-expanded',open)};
grip.addEventListener('click',e=>{e.stopPropagation();showDock(!dock.classList.contains('show'))});
document.addEventListener('pointerdown',e=>{if(!e.target.closest('#dock,#grip'))showDock(false)});
if(matchMedia('(max-width:620px)').matches){side.classList.add('min');toggle.setAttribute('aria-expanded','false')}
const art='""" + _HORIZON + """';
""" + _SCENE_JS + """
const scene=side.querySelector('vm-scene');
function syncAppearance(){
 let prefs={};
 try{prefs=JSON.parse(decodeURIComponent(document.cookie.match(/(?:^|; )zvui=([^;]*)/)[1]))||{}}catch(e){}
 if(prefs.theme)root.dataset.theme=prefs.theme;else delete root.dataset.theme;
 root.dataset.motion=prefs.motion||'full';root.dataset.scene=prefs.scene||'os';
 scene.show({family:side.dataset.family,id:side.dataset.id,name:side.querySelector('.ttl').textContent,state:scene.dataset.state||'off'});
 return prefs.lang||"__LANG__"
}
root.lang=syncAppearance();
window.addEventListener('focus',syncAppearance);
document.querySelectorAll('#dock .btn').forEach(b=>{const s=document.querySelector('#side [data-act="'+b.dataset.act+'"] svg');if(s&&!b.querySelector('svg'))b.innerHTML=s.outerHTML+'<span class="lbl">'+b.textContent+'</span>'});
const labels=()=>side.querySelectorAll('[data-act]').forEach(b=>{
 const text=b.querySelector('.lbl').textContent;
 if(b.dataset.act!=='lk')b.title=text;
 b.setAttribute('aria-label',text)
});
new MutationObserver(labels).observe(side,{subtree:true,childList:true,characterData:true});
if(root.lang!=='en'){labels();return}
const D={'Ekran':'Display','Giriş':'Input','Sistem':'System','Tam Ekran':'Full screen','Tam Ekrandan Çık':'Exit full screen','Ölçekle':'Scale','Oto Boyut':'Auto resize','İzleme':'View only','Görüntü':'Screenshot','Fare Kilidi':'Mouse lock','Kilitli (Esc)':'Locked (Esc)','Win Tuşu':'Win key','Metin Yaz':'Type text','Duraklat':'Pause','Devam Et':'Resume','Yeniden':'Restart','Yeniden Başlat':'Restart','Güç':'Power','Kapat':'Stop','Kapatıldı':'Stopped','Bağlanıyor...':'Connecting...','Yeniden bağlanılıyor...':'Reconnecting...','Paneli daralt/genişlet':'Collapse or expand panel','Esc ile çık':'Press Esc to exit','Sanal makineye yazdırılacak metin:':'Text to type into the virtual machine:'};
const tr=n=>{if(n.nodeType===3){const k=n.nodeValue.trim();if(Object.hasOwn(D,k))n.nodeValue=D[k]}else if(n.nodeType===1&&!/^(SCRIPT|STYLE)$/.test(n.tagName)&&!n.matches('.ttl,.grip-title')){if(Object.hasOwn(D,n.title))n.title=D[n.title];n.childNodes.forEach(tr)}};
Object.assign(D,{'Bağlı':'Connected','Duraklatıldı':'Paused','Araç çubuğu':'Toolbar','Kalite':'Quality','Hızlı':'Fast','Dengeli':'Balanced','Yüksek':'High','Yeniden bağlan':'Reconnect'});
tr(document.body);labels();const ask=window.prompt.bind(window);window.prompt=m=>ask(D[m]||m);
new MutationObserver(l=>l.forEach(m=>m.type==='characterData'?tr(m.target):m.addedNodes.forEach(tr))).observe(document.body,{subtree:true,childList:true,characterData:true})})();
</script>"""


def _start_builtin_novnc_proxy(bind_host, web_port, vnc_port, title, storage_dir, vm=None):
    _kill_pid_clean(_native_read_pid({"path": storage_dir}, NATIVE_WS_PID))
    ws_log = open(os.path.join(storage_dir, NATIVE_WS_LOG), "ab")
    env = dict(os.environ, ZVM_BIND=bind_host, ZVM_WEB=str(web_port), ZVM_VNC=str(vnc_port), ZVM_TITLE=title, ZVM_DIR=storage_dir,
               ZVM_LANG=get_lang(),
               ZVM_FAMILY=vm.get("family", "custom") if vm else "custom",
               ZVM_VM_ID=get_vm_id(vm) if vm else "")
    kw = {"stdout": ws_log, "stderr": ws_log, "env": env}
    if os.name == "nt":
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    else:
        kw["start_new_session"] = True
    try:
        bootstrap = "import sys;sys.path.insert(0,sys.argv[1]);import zerovm_core;zerovm_core._serve_builtin_vnc()"
        ws_proc = subprocess.Popen([sys.executable, "-B", "-c", bootstrap, os.path.dirname(os.path.abspath(__file__))], **kw)
    finally:
        ws_log.close()
    threading.Thread(target=ws_proc.wait, daemon=True).start()
    try:
        with open(os.path.join(storage_dir, NATIVE_WS_PID), "w", encoding="utf-8") as f:
            f.write(str(ws_proc.pid))
    except OSError:
        pass
    return True


def _qemu_has_virgl(qemu):
    try:
        res = subprocess.run([qemu, "-device", "help"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return False
    return '"virtio-vga-gl"' in (res.stdout or "") + (res.stderr or "")


def launch_termux_qemu_vm(item, cfg, conn_choice="1"):
    """Docker olmadan doğrudan QEMU ile sanal makine başlatır (Termux ve Linux)."""
    termux = is_android_host()
    storage_dir = cfg["storage_dir"]
    os.makedirs(storage_dir, exist_ok=True)
    vm_arch = get_vm_arch(item, cfg)
    host_arch = get_host_arch()
    qbin = "qemu-system-aarch64" if vm_arch == "arm64" else ("qemu-system-arm" if vm_arch == "arm32" else ("qemu-system-i386" if vm_arch == "i386" else "qemu-system-x86_64"))
    qbin = item.get("qemu_bin") or qbin
    qemu = find_qemu(qbin) or (find_qemu("qemu-system-x86_64") if vm_arch == "i386" and not item.get("retro") else "")
    if not qemu:
        print(tr('[!] {} bulunamadı. Termux için: pkg install qemu-system-x86-64-headless qemu-system-aarch64-headless qemu-utils').format(qbin) if termux
              else tr('[!] {} bulunamadı. Kurmak için: zerovm --engine qemu --setup').format(qbin))
        return False

    if _native_read_pid({"path": storage_dir, "config": cfg}, NATIVE_QEMU_PID):
        print(tr('\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.').format(item['name']))
        if conn_choice == "2" and not termux and open_local_vnc(cfg["vnc_port"], item["name"]):
            return True
        open_web(None, {**item, "path": storage_dir, "config": cfg})
        return True

    if not termux:
        if not find_qemu("qemu-img"):
            print(tr('[!] {} bulunamadı. Kurmak için: zerovm --engine qemu --setup').format("qemu-img"))
            return False
        with open(os.path.join(storage_dir, QEMU_MARKER), "w", encoding="utf-8") as f:
            f.write("qemu")

    taken = set()
    cfg.setdefault("vnc_port", DEFAULT_VNC_PORT + 1)
    for key in ("web_port", "vnc_port"):
        port = free_port(local_port_start(key, cfg[key]), taken)
        cfg[key] = port
        taken.add(port)
    save_vm_config(item, cfg)

    iso_path = None
    oc_iso = None
    retro = item.get("retro")
    is_mac = item["family"] == "macos" and not retro
    if item["family"] == "android":
        iso_path = ensure_android_iso(item, storage_dir)
    elif is_mac:
        oc_iso, iso_path = _ensure_macos_qemu_media(item, storage_dir)
    elif _item_iso_url(item):
        if retro == "m68k":
            rom = os.path.join(storage_dir, "q800.rom")
            if not os.path.isfile(rom) and not request_media(rom, tr('Quadra 800 ROM dosyasını seçin')):
                print(f"[!] Quadra 800 ROM dosyasını şu konuma koyun: {rom}")
                return False
        iso_path = ensure_url_boot_iso(item, storage_dir)
    elif item.get("own_iso") and not is_mac:
        usable = lambda p: is_usable_media(p, retro)
        iso_path = next((p for p in (os.path.join(storage_dir, n) for n in ("boot.iso", "custom.iso")) if usable(p)), None)
        rom = os.path.join(storage_dir, "q800.rom")
        if retro == "m68k" and not os.path.isfile(rom) and not request_media(rom, tr('Quadra 800 ROM dosyasını seçin')):
            print(f"[!] Quadra 800 ROM dosyasını şu konuma koyun: {rom}")
            return False
        if not iso_path and not has_installed_disk(storage_dir) and not (retro == "dos" and floppy_images({"path": storage_dir})):
            dest = os.path.join(storage_dir, "disk1.img" if retro == "dos" else "boot.iso")
            title = tr('{} için kurulum dosyasını seçin').format(item['name'])
            if request_media(dest, title, None if retro == "dos" else usable):
                iso_path = None if retro == "dos" else dest
            elif retro == "dos":
                print(f"[!] DOS/Windows disket imajlarını (disk1.img...) şu klasöre koyun: {storage_dir}")
                return False
            else:
                print(tr('[!] {} otomatik indirilemiyor (resmi indirme adresi yok). Sistemi tekrar başlatıp kurulum dosyanızı seçin.').format(item['name']))
                return False

    if is_download_stopped():
        clear_download_stop()
        return False

    installed = has_installed_disk(storage_dir)
    if is_mac and not installed and not (oc_iso and iso_path and os.path.isfile(iso_path)):
        print(tr('[!] macOS kurtarma imajı hazır olmadığı için sistem başlatılmadı.'))
        return False
    if not installed and not (iso_path and os.path.isfile(iso_path)) and not is_mac and retro != "dos":
        print(tr('[!] Kurulum ISO dosyası indirilemedi; sistem başlatılmadı.'))
        return False

    disk_path = os.path.join(storage_dir, "data.qcow2")
    if not os.path.isfile(disk_path):
        qimg = find_qemu("qemu-img")
        if qimg:
            subprocess.run([qimg, "create", "-f", "qcow2", disk_path, f"{cfg.get('disk_gb', 16)}G"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    kvm_ok = check_android_kvm() if termux else os.access("/dev/kvm", os.R_OK | os.W_OK)
    use_kvm = kvm_ok and arch_native(vm_arch, host_arch) and not retro
    windows = os.name == "nt"
    hvf = sys.platform == "darwin" and arch_native(vm_arch, host_arch)
    lan = bool(cfg.get("lan_access"))
    bind_host = "0.0.0.0" if lan else "127.0.0.1"
    vnc_disp = max(0, int(cfg["vnc_port"]) - 5900)
    threads = max(1, int(cfg.get("cpu_cores", 2)))
    is_win = item.get("family") == "windows"
    is_win_legacy = is_win and (item.get("boot_mode") == "windows_legacy" or vm_arch == "i386")
    machine = cfg.get("machine_type") or item.get("machine_type") or ("virt" if vm_arch in ("arm64", "arm32") else ("pc" if is_win_legacy else "q35"))
    cpu_type = cfg.get("cpu_type") or item.get("cpu_type") or (_macos_cpu(item) if is_mac else ("host" if use_kvm else ("cortex-a57" if vm_arch == "arm64" else "max")))
    disk_type = cfg.get("disk_type") or item.get("disk_type") or ("sata" if is_mac else ("ide" if is_win else "virtio"))
    net_type = cfg.get("net_type") or item.get("net_type") or ("vmxnet3" if is_mac else (("rtl8139" if is_win_legacy else "e1000") if is_win else "virtio"))
    vga = cfg.get("vga") or item.get("vga") or ("virtio" if vm_arch == "arm64" else "std")
    usb_type = cfg.get("usb_type") or item.get("usb_type") or ("usb-ehci" if is_win else "qemu-xhci")
    accel = "kvm" if use_kvm else ("hvf" if hvf else "tcg,thread=multi")
    if not termux and not use_kvm:
        if cpu_type == "host" and not hvf:
            cpu_type = "max"
        if hvf and not (cfg.get("cpu_type") or item.get("cpu_type")):
            cpu_type = "host"
        if windows and vm_arch != "arm64" and not (cfg.get("cpu_type") or item.get("cpu_type")) and not is_mac:
            cpu_type = "qemu64"  # "max" WHPX ile açılmıyor
    if is_mac and "vendor=" not in cpu_type:
        if hvf:
            cpu_type = f"{cpu_type},vendor=GenuineIntel,+ssse3,+sse4.2,+popcnt,+avx,+aes,+xsave,+xsaveopt,check"
        else:
            cpu_type = f"{cpu_type},vendor=GenuineIntel,+invtsc,vmware-cpuid-freq=on,+ssse3,+sse4.2,+popcnt,+avx,+aes,+xsave,+xsaveopt,check"

    esc_disk = disk_path.replace(",", ",,")
    cmd = [
        qemu, "-accel", accel, "-machine", machine, "-cpu", cpu_type,
        "-smp", str(threads), "-m", f"{int(cfg.get('ram_gb', 2))}G",
    ]
    if is_mac:
        cmd.extend(["-device", "isa-applesmc,osk=ourhardworkbythesewordsguardedpleasedontsteal(c)AppleComputerInc", "-smbios", "type=2"])
    if is_mac and oc_iso:
        cmd.extend(["-device", "ich9-ahci,id=ahci0",
                    "-drive", f"file={oc_iso.replace(',', ',,')},if=none,id=oc0,format=raw",
                    "-device", "ide-hd,drive=oc0,bus=ahci0.0,bootindex=1"])
        if iso_path and os.path.isfile(iso_path):
            cmd.extend(["-drive", f"file={iso_path.replace(',', ',,')},if=none,id=rec0,format=raw",
                        "-device", "ide-hd,drive=rec0,bus=ahci0.1"])
        cmd.extend(["-drive", f"file={esc_disk},if=none,id=hd0,format=qcow2",
                    "-device", "ide-hd,drive=hd0,bus=ahci0.2"])
    elif disk_type == "sata":
        cmd.extend(["-device", "ahci,id=ahci0", "-drive", f"file={esc_disk},if=none,id=hd0,format=qcow2", "-device", "ide-hd,drive=hd0,bus=ahci0.0"])
    elif disk_type == "nvme":
        cmd.extend(["-drive", f"file={esc_disk},if=none,id=nvme0,format=qcow2", "-device", "nvme,serial=deadbeef,drive=nvme0"])
    elif disk_type == "usb":
        cmd.extend(["-drive", f"file={esc_disk},if=none,id=usbdisk0,format=qcow2", "-device", "usb-storage,drive=usbdisk0"])
    else:
        cmd.extend(["-drive", f"file={esc_disk},if={disk_type},format=qcow2"])
    nic_dev = "virtio-net-pci" if net_type == "virtio" else net_type
    cmd.extend([
        "-netdev", "user,id=net0", "-device", f"{nic_dev},netdev=net0",
        "-pidfile", os.path.join(storage_dir, NATIVE_QEMU_PID),
    ])
    if not windows:
        cmd.extend(["-vnc", f"127.0.0.1:{vnc_disp}"])
    else:
        cmd.extend(["-display", "none", "-vnc", f"127.0.0.1:{vnc_disp}"])
        if use_kvm is False and arch_native(vm_arch, host_arch):
            cmd[1:3] = ["-accel", "whpx", "-accel", "tcg,thread=multi"]
    if is_win:
        cmd.extend(["-rtc", "base=localtime"])
    if not is_mac and iso_path and os.path.isfile(iso_path):
        # Kurulumdan sonra yeniden başlayınca ISO yerine diskten açılır.
        cmd.extend(["-cdrom", iso_path, "-boot", "c" if installed else "order=c,once=d"])
    if vm_arch == "arm64":
        firmware = next((p for p in ("/usr/share/qemu-efi-aarch64/QEMU_EFI.fd",
                                    "/opt/homebrew/share/qemu/edk2-aarch64-code.fd",
                                    "/usr/local/share/qemu/edk2-aarch64-code.fd",
                                    os.path.join(os.path.dirname(qemu), "..", "share", "qemu", "edk2-aarch64-code.fd"),
                                    os.path.join(os.path.dirname(qemu), "share", "edk2-aarch64-code.fd")) if os.path.isfile(p)), "")
        if firmware:
            cmd.extend(["-bios", firmware])
        cmd.extend(["-device", "virtio-gpu-pci", "-device", usb_type,
                    "-device", "usb-kbd", "-device", "usb-tablet"])
    else:
        gpu3d = bool(cfg.get("gpu3d")) and gpu3d_status(item, cfg)[0]
        if gpu3d and not _qemu_has_virgl(qemu):
            gpu3d = False
            print(tr('[!] Bu QEMU sürümünde virtio-vga-gl yok; 3D hızlandırma olmadan devam ediliyor.'))
        if gpu3d:
            cmd.extend(["-vga", "none", "-device", "virtio-vga-gl", "-display", "egl-headless"])
        elif vga == "none":
            cmd.extend(["-vga", "none"])
        else:
            cmd.extend(["-vga", vga])
        bm = (cfg.get("boot_mode") or item.get("boot_mode") or "").strip().lower()
        use_uefi = (bm in ("uefi", "windows")) or (not bm and (is_mac or item.get("family") == "android" or (is_win and not is_win_legacy)))
        if use_uefi and bm not in ("legacy", "windows_legacy"):
            ovmf = next((p for p in ("/usr/share/OVMF/OVMF_CODE_4M.fd",
                                     "/usr/share/OVMF/OVMF_CODE.fd",
                                     "/usr/share/edk2/x64/OVMF_CODE.fd",
                                     "/opt/homebrew/share/qemu/edk2-x86_64-code.fd",
                                     "/usr/local/share/qemu/edk2-x86_64-code.fd",
                                     os.path.join(os.path.dirname(qemu), "..", "share", "qemu", "edk2-x86_64-code.fd"),
                                     os.path.join(os.path.dirname(qemu), "share", "edk2-x86_64-code.fd")) if os.path.isfile(p)), "")
            if ovmf:
                cmd.extend(["-drive", f"if=pflash,format=raw,readonly=on,file={ovmf}"])
                vars_src = ovmf.replace("-code.fd", "-vars.fd").replace("_CODE_4M.fd", "_VARS_4M.fd").replace("_CODE.fd", "_VARS.fd")
                if vars_src != ovmf and os.path.isfile(vars_src):
                    vars_dst = os.path.join(storage_dir, "ovmf_vars.fd")
                    if not os.path.isfile(vars_dst):
                        shutil.copy2(vars_src, vars_dst)
                    cmd.extend(["-drive", f"if=pflash,format=raw,file={vars_dst}"])
        if is_mac:
            cmd.extend(["-device", usb_type, "-device", "usb-kbd", "-device", "usb-tablet"])
        elif usb_type != "piix3-usb-uhci":
            cmd.extend(["-device", usb_type, "-device", "usb-kbd", "-device", "usb-tablet"])
    if retro:
        cmd = _retro_cmd(item, qemu, storage_dir, disk_path, iso_path, item["ram_mb"], vnc_disp)
    elif item.get("ram_mb"):
        cmd[cmd.index("-m") + 1] = str(item["ram_mb"])
    # Clear stale metadata before writing the new Windows QMP endpoint.
    _native_clear_pids({"path": storage_dir})
    qmp = os.path.join(storage_dir, NATIVE_QMP_SOCK)
    if windows:
        port = free_port(4444, taken)
        with open(os.path.join(storage_dir, "qmp.port"), "w", encoding="utf-8") as f:
            f.write(str(port))
        cmd.extend(["-qmp", f"tcp:127.0.0.1:{port},server=on,wait=off"])
    elif len(qmp.encode()) < 100:  # UNIX soket yolu sınırı
        cmd.extend(["-qmp", f"unix:{qmp},server=on,wait=off"])
    if cfg.get("gpu_pci"):
        cmd.extend(passthrough_qemu_args(cfg["gpu_pci"]))
    extra_args = (cfg.get("qemu_args") or "").strip()
    if extra_args:
        cmd.extend(shlex.split(extra_args))

    web_ok = _start_builtin_novnc_proxy(bind_host, cfg["web_port"], cfg["vnc_port"], item["name"], storage_dir, item)

    log = open(os.path.join(storage_dir, NATIVE_LOG), "wb")
    if use_kvm and not os.access("/dev/kvm", os.R_OK | os.W_OK) and has_android_root():
        cmd = ["su", "-c", shlex.join(cmd)]
    proc_kw = {"stdout": log, "stderr": log}
    if windows:
        proc_kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    else:
        proc_kw["start_new_session"] = True
    try:
        proc = subprocess.Popen(cmd, **proc_kw)
    except OSError:
        _native_clear_pids({"path": storage_dir})
        raise
    finally:
        log.close()
    try:
        with open(os.path.join(storage_dir, NATIVE_QEMU_PID), "w", encoding="utf-8") as f:
            f.write(str(proc.pid))
    except OSError:
        pass
    threading.Thread(target=proc.wait, daemon=True).start()  # zombi süreç "çalışıyor" görünmesin
    time.sleep(1.5)
    if proc.poll() is not None:
        _native_clear_pids({"path": storage_dir})
        print(tr('[!] QEMU başlatılamadı:'))
        native_logs({"path": storage_dir}, 10)
        return False
    if not termux and lan:
        open_lan_firewall_ports(get_vm_id(item), [cfg["web_port"]])
    speed_note = tr('KVM (Root Hızlandırma)') if use_kvm else (
        tr('WHPX (Donanım Hızlandırma)') if (windows and arch_native(vm_arch, host_arch) and check_windows_whpx()) else tr('TCG (Çok Çekirdek)')
    )
    whpx_failed = windows and arch_native(vm_arch, host_arch) and _whpx_fell_back(os.path.join(storage_dir, NATIVE_LOG))
    if whpx_failed:
        speed_note = tr('TCG (Çok Çekirdek)')
        print(tr('[!] WHPX açılamadı, yazılım emülasyonu kullanılıyor (çok yavaş). Windows özelliklerinden "Windows Hiper Yönetici Platformu"nu açıp yeniden başlatın. Ayrıntı: {}').format(os.path.join(storage_dir, NATIVE_LOG)))
    print((tr('[+] {} Termux QEMU ile başlatıldı ({}).') if termux else tr('[+] {} QEMU ile başlatıldı ({}).')).format(item['name'], speed_note))
    url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
    lan_u = f"http://{get_lan_ip()}:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale" if lan else None
    if web_ok:
        print(tr('  Erişim            : Web {} | VNC 127.0.0.1:{}').format(url, cfg['vnc_port']))
        if lan:
            print(tr('  Ağ Erişimi        : Yerel Ağ (0.0.0.0) -> {}').format(lan_u))
            print(tr('[!] LAN web ekranı parolasızdır; yalnızca güvendiğiniz ağda kullanın.'))
        else:
            print(tr('  Ağ Erişimi        : Yalnızca Localhost (127.0.0.1)'))
        if conn_choice == "2" and not termux and open_local_vnc(cfg["vnc_port"], item["name"]):
            return True
        open_url(url, lan_url=lan_u)
    else:
        print(f"    VNC: 127.0.0.1:{cfg['vnc_port']}")
        if lan:
            print(tr('[!] websockify/noVNC yok: LAN erişimi açılamadı, VNC yalnızca localhost.'))
    return True


@logged("start", 1)
def launch_container(kvm_enabled, item, cfg, conn_choice="1", capture_errors=False):
    if backup_running(item):
        print("[!] A backup of this system is in progress." if get_lang() == "en" else "[!] Bu sistemin yedeği alınıyor.")
        return False
    if cfg.get("gpu_pci"):
        ok, reason = gpu_passthrough_status(item, cfg, cfg["gpu_pci"])
        if not ok:
            print(f"[!] GPU passthrough: {reason}")
            return False
        note = macos_gpu_note(item, cfg["gpu_pci"])
        if note:
            print(f"[!] GPU passthrough: {note}")
    if item.get("engine") == "docker-osx":
        launch_docker_osx(kvm_enabled, item, cfg, conn_choice)
        return
    if is_arm32(item):
        launch_arm32_vm(item, cfg)
        return
    if is_ios_vm(item):
        launch_ios_vm(item, cfg, safe_mode=(conn_choice == "2"))
        return
    place_vm_dir(get_docker_cmd(), item, cfg)
    if not is_android_host() and uses_host_qemu(item, cfg["storage_dir"], cfg.get("vm_engine", "")):
        return launch_termux_qemu_vm(item, cfg, conn_choice=conn_choice)
    if is_wsl_qemu_vm(item):
        launch_wsl_qemu_vm(item, cfg, conn_choice=conn_choice)
        return
    if is_android_host():
        launch_termux_qemu_vm(item, cfg, conn_choice=conn_choice)
        return
    if get_engine() == "qemu" or cfg.get("vm_engine") == "qemu":
        if not shutil.which("docker"):
            print(tr('[!] {} yerel QEMU ile kurulamaz (BSD, Android ve doğrudan .iso bağlantılı sistemler desteklenir). Docker kurun: zerovm --engine docker --setup').format(item['name']))
            return False
        print(tr('[i] {} bu sistem için Docker kullanılıyor.').format(item['name']))
    docker = get_docker_cmd()
    container_name = get_container_name(item)
    storage_dir = cfg["storage_dir"]
    os.makedirs(storage_dir, exist_ok=True)
    if (sys.platform == "darwin" and item.get("family") == "macos"
            and has_installed_disk(storage_dir)
            and container_state(docker, container_name) not in ("running", "paused", "restarting")):
        if launch_native_vm(item, cfg, conn_choice=conn_choice):
            return
    if container_state(docker, container_name) == "paused":
        power_action(docker, item, "unpause")
    running = is_container_running(docker, container_name)
    iso_path = None
    if not running:
        if item["family"] == "android":
            iso_path = ensure_android_iso(item, storage_dir)
            if iso_path is None and not has_installed_disk(storage_dir):
                print(tr('\n[!] Android ISO indirilemedi. İnternet bağlantınızı kontrol edip tekrar deneyin.'))
                return
        elif str(item.get("version", "")).startswith(("http://", "https://")):
            iso_path = ensure_url_boot_iso(item, storage_dir)
            if iso_path is None and _item_iso_url(item) and not has_installed_disk(storage_dir):
                # ISO olmadan açılan boş makine yalnızca BIOS ekranı gösterir.
                print(tr('[!] Kurulum ISO dosyası indirilemedi; sistem başlatılmadı.'))
                return False
    if not running:
        # Kayıtlı port doluysa (ör. başka bir sistem açıkken) boş olana geç.
        second = "rdp_port" if item["family"] == "windows" else "vnc_port"
        cfg.setdefault("rdp_port", DEFAULT_RDP_PORT)
        cfg.setdefault("vnc_port", DEFAULT_VNC_PORT)
        taken = set()
        for key in ("web_port", second):
            port = free_port(cfg[key], taken)
            if port != cfg[key]:
                print(tr('[i] {} portu kullanılamıyor, {} kullanılacak.').format(cfg[key], port))
                cfg[key] = port
            taken.add(port)
    save_vm_config(item, cfg)
    rdp_port = cfg.get("rdp_port", DEFAULT_RDP_PORT)
    vnc_port = cfg.get("vnc_port", DEFAULT_VNC_PORT)

    if running:
        # Kayıtlı ayarlar değişmiş olabilir; çalışan konteynerin gerçek portlarını kullan.
        cfg["web_port"] = get_published_port(docker, container_name, 8006) or cfg["web_port"]
        rdp_port = get_published_port(docker, container_name, 3389) or rdp_port
        vnc_port = get_published_port(docker, container_name, 5900) or vnc_port
        print(tr('\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.').format(item['name']))

    vm_arch = get_vm_arch(item, cfg)
    host_arch = get_host_arch()
    use_kvm = kvm_enabled and arch_native(vm_arch, host_arch)
    lan = bool(cfg.get("lan_access"))
    bind_host = "0.0.0.0" if lan else "127.0.0.1"
    extra_port_pairs = parse_ports(cfg.get("extra_ports", ""))
    if not running:
        if lan:
            sec_port = rdp_port if item["family"] == "windows" else vnc_port
            open_lan_firewall_ports(get_vm_id(item), [cfg["web_port"], sec_port] + [hp for hp, _ in extra_port_pairs])
        else:
            close_lan_firewall_ports(get_vm_id(item))
    print("\n==================================================")
    print(tr('  ZeroVM Başlatıyor : {} ({})').format(item['name'], get_family_label(item['family'])))
    print(tr('  Mimari            : {}').format(vm_arch))
    print(tr('  Dizin             : {}').format(storage_dir))
    print(tr('  Donanım           : {} GB RAM | {} CPU | {} GB Disk').format(cfg['ram_gb'], cfg['cpu_cores'], cfg['disk_gb']))
    if item["family"] == "windows":
        print(tr('  Erişim            : Web http://127.0.0.1:{} | RDP 127.0.0.1:{}').format(cfg['web_port'], rdp_port))
    else:
        print(tr('  Erişim            : Web http://127.0.0.1:{} | VNC 127.0.0.1:{}').format(cfg['web_port'], vnc_port))
    if lan:
        print(tr('  Ağ Erişimi        : Yerel Ağ (0.0.0.0) -> http://{}:{}').format(get_lan_ip(), cfg['web_port']))
    else:
        print(tr('  Ağ Erişimi        : Yalnızca Localhost (127.0.0.1)'))
    print(tr('  KVM Hızı          : {}').format(tr('AKTİF') if use_kvm else tr('KAPALI')))
    if not arch_native(vm_arch, host_arch):
        print(tr('[!] UYARI: Çapraz mimari emülasyonu ({} -> {}) KVM olmadan TCG ile çalışır ve belirgin şekilde YAVAŞ olacaktır.').format(host_arch, vm_arch))
    if item.get("image") == "dockurr/windows-arm:latest" and host_arch != "arm64":
        print(tr('[i] Bu sistem arm64 mimarisi için; x86_64 üzerinde Docker binfmt/QEMU emülasyonu gerekir.'))
    if item["family"] == "macos" and not kvm_enabled:
        print(tr('[i] macOS VM emülatör modunda çalışıyor (Docker /dev/kvm yok); bu host üzerinde beklenen yavaşlık.'))
    hint = tr(item.get("hint") or cfg.get("hint", ""))
    if hint:
        print(tr('  Giriş İpucu       : {}').format(hint))
    print("==================================================\n")

    run_cmd = docker + [
        "run", "-d",
        "--name", container_name,
        "-p", f"{bind_host}:{cfg['web_port']}:8006",
        "-e", f"RAM_SIZE={cfg['ram_gb']}G",
        "-e", f"CPU_CORES={cfg['cpu_cores']}",
        "-e", f"DISK_SIZE={cfg['disk_gb']}G",
        "-e", "DISK_FMT=qcow2",
        "-e", f"AUDIO={'N' if cfg.get('audio_type') == 'none' else 'Y'}",
        "-v", f"{storage_dir}:/storage",
        "--cap-add", "NET_ADMIN",
        "--stop-timeout", "120"
    ]
    for host_port, guest_port in extra_port_pairs:
        run_cmd.extend(["-p", f"{bind_host}:{host_port}:{guest_port}"])
    if item["family"] != "bsd" and cfg.get("shared", True):
        run_cmd.extend(["-v", f"{get_shared_dir(item)}:/shared"])
    if os.path.exists("/dev/net/tun"):
        run_cmd.extend(["--device", "/dev/net/tun"])
    if iso_path:
        run_cmd.extend(["-v", f"{iso_path}:/boot.iso"])
    elif item.get("version"):
        if item["family"] in ["macos", "windows"]:
            run_cmd.extend(["-e", f"VERSION={item['version']}"])
        else:
            run_cmd.extend(["-e", f"BOOT={item['version']}"])
    boot_mode = cfg.get("boot_mode") or item.get("boot_mode") or ("uefi" if item["family"] == "android" else "")
    if boot_mode:
        run_cmd.extend(["-e", f"BOOT_MODE={boot_mode}"])
    disk_type = cfg.get("disk_type") or item.get("disk_type", "")
    if disk_type:
        run_cmd.extend(["-e", f"DISK_TYPE={disk_type}"])
    vga = cfg.get("vga") or item.get("vga") or ("vmware" if item["family"] == "android" else "")
    gpu3d = bool(cfg.get("gpu3d")) and gpu3d_status(item, cfg)[0]
    if gpu3d:
        # qemux imajı virtio-vga'yı virtio-vga-gl'ye çevirir
        vga = "virtio-vga"
        run_cmd.extend(["-e", "GPU=Y", "--device", "/dev/dri"])
    if vga:
        run_cmd.extend(["-e", f"VGA={vga}"])
    extra_qemu_args = build_docker_qemu_args(cfg, item)
    if cfg.get("gpu_pci"):
        group = vfio_devices(cfg["gpu_pci"])[0]
        run_cmd.extend(["--device", "/dev/vfio/vfio", "--device", f"/dev/vfio/{group}", "--ulimit", "memlock=-1:-1"])
        extra_qemu_args = " ".join([extra_qemu_args, *passthrough_qemu_args(cfg["gpu_pci"])]).strip()
    if extra_qemu_args:
        run_cmd.extend(["-e", f"ARGUMENTS={extra_qemu_args}"])
    if item["family"] == "windows":
        run_cmd.extend(["-p", f"{bind_host}:{rdp_port}:3389"])
    else:
        run_cmd.extend(["-p", f"{bind_host}:{vnc_port}:5900"])
    if use_kvm:
        run_cmd.extend(["--device", "/dev/kvm"])
    else:
        run_cmd.extend(["-e", "KVM=N"])
    if item.get("image") == "dockurr/windows-arm:latest" and host_arch != "arm64":
        run_cmd.extend(["--platform", "linux/arm64"])
    run_cmd.append(item["image"])

    if not running:
        fp_path = os.path.join(storage_dir, ".container_fp")
        fp_now = _container_fp(cfg, item, use_kvm, bind_host, iso_path)
        prev_fp = ""
        try:
            with open(fp_path, "r", encoding="utf-8") as f:
                prev_fp = f.read().strip()
        except OSError:
            pass
        c_state = container_state(docker, container_name)
        started_existing = False
        if c_state in ("exited", "created") and prev_fp == fp_now:
            print(tr('[*] Mevcut konteyner kaldığı yerden devam ettiriliyor...'))
            res = subprocess.run(docker + ["start", container_name], stderr=subprocess.PIPE, text=True)
            started_existing = (res.returncode == 0)
        if not started_existing:
            # -f yok: çalışan bir konteyner asla zorla kapatılmaz.
            subprocess.run(docker + ["rm", container_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            res = subprocess.run(run_cmd, stderr=subprocess.PIPE, text=True)
            if res.returncode != 0 and use_kvm and "/dev/kvm" in (res.stderr or ""):
                print(tr('[i] /dev/kvm Docker içinde erişilemiyor, KVM=N ile yeniden deneniyor...'))
                subprocess.run(docker + ["rm", container_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                i = run_cmd.index("/dev/kvm")
                del run_cmd[i - 1:i + 1]
                run_cmd.insert(-1, "-e")
                run_cmd.insert(-1, "KVM=N")
                res = subprocess.run(run_cmd, stderr=subprocess.PIPE, text=True)
            if res.returncode != 0:
                if res.stderr:
                    print(res.stderr)
                print(tr('\n[!] Konteyner başlatılırken hata oluştu.'))
                return
            try:
                with open(fp_path, "w", encoding="utf-8") as f:
                    f.write(fp_now)
            except OSError:
                pass

    url = f"http://127.0.0.1:{cfg['web_port']}"
    print(tr('[*] Sanal makine başlatılıyor ({})').format(url), end="", flush=True)
    ready = wait_for_web(docker, container_name, url)
    if ready:
        print(tr(' -> HAZIR!'))

    if ready:
        if conn_choice == "2":
            if item["family"] == "windows":
                if open_windows_rdp(rdp_port):
                    return
            else:
                if open_local_vnc(vnc_port, item["name"]):
                    return
        lan_u = f"http://{get_lan_ip()}:{cfg['web_port']}" if lan else None
        if is_headless():
            open_url(url, lan_url=lan_u)
            if item["family"] == "windows":
                host_ip = get_lan_ip() if lan else "127.0.0.1"
                print(f"    RDP: {host_ip}:{rdp_port} (Docker / admin)")
            else:
                host_ip = get_lan_ip() if lan else "127.0.0.1"
                print(f"    VNC: {host_ip}:{vnc_port}")
            if not lan:
                print(f"    SSH Tunnel: ssh -L {cfg['web_port']}:127.0.0.1:{cfg['web_port']} <user>@<server>")
        else:
            print(tr('\n[+] Başarılı! {} tarayıcınızda açılıyor: {}').format(item['name'], url))
            if item["family"] != "windows":
                print(tr('[i] Tarayıcıda ses almak için sağ üstteki: Settings -> Advanced -> Audio seçeneğini açın.'))
            open_url(url, lan_url=lan_u)
    else:
        print(tr('\n[!] Web sunucusu zamanında yanıt vermedi. Kontrol için: docker logs {}').format(container_name))


def get_family_label(family):
    labels = {
        "macos": "macOS",
        "windows": "Windows",
        "linux": "Linux",
        "bsd": "BSD",
        "android": "Android",
        "ios": "iOS",
        "other": tr('Diğer / Retro'),
        "custom": tr('Özel ISO')
    }
    return labels.get(family, family.upper())


def _unlock_and_retry(func, path, _exc):
    try:
        os.chmod(path, 0o700)
        func(path)
    except OSError:
        pass


def _kill_locking_zerovm_procs(path):
    """Windows'ta silinemeyen dosyalari tutan sahipsiz ZeroVM VNC proxy / QEMU sureclerini kapatir."""
    if os.name != "nt":
        return False
    files = []
    if os.path.isfile(path):
        files = [path]
    elif os.path.isdir(path):
        for root, _, names in os.walk(path):
            for n in names:
                files.append(os.path.join(root, n))
                if len(files) >= 32:
                    break
            if len(files) >= 32:
                break
    if not files:
        return False
    try:
        from ctypes import wintypes
        rm = ctypes.WinDLL("rstrtmgr")
        session = wintypes.DWORD()
        key = (ctypes.c_wchar * 64)()
        if rm.RmStartSession(ctypes.byref(session), 0, key) != 0:
            return False
        try:
            arr = (ctypes.c_wchar_p * len(files))(*files)
            if rm.RmRegisterResources(session, len(files), arr, 0, None, 0, None) != 0:
                return False

            class _RM_UNIQUE_PROCESS(ctypes.Structure):
                _fields_ = [("dwProcessId", wintypes.DWORD), ("ProcessStartTime", wintypes.FILETIME)]

            class _RM_PROCESS_INFO(ctypes.Structure):
                _fields_ = [
                    ("Process", _RM_UNIQUE_PROCESS),
                    ("strAppName", wintypes.WCHAR * 256),
                    ("strServiceShortName", wintypes.WCHAR * 64),
                    ("ApplicationType", wintypes.DWORD),
                    ("AppStatus", wintypes.ULONG),
                    ("TSSessionId", wintypes.DWORD),
                    ("bRestartable", wintypes.BOOL),
                ]

            needed = wintypes.UINT(0)
            count = wintypes.UINT(32)
            info = (_RM_PROCESS_INFO * 32)()
            reason = wintypes.DWORD(0)
            res = rm.RmGetList(session, ctypes.byref(needed), ctypes.byref(count), info, ctypes.byref(reason))
            if res not in (0, 234):  # ERROR_SUCCESS or ERROR_MORE_DATA
                return False
            pids = {info[i].Process.dwProcessId for i in range(count.value)} - {0, os.getpid()}
        finally:
            rm.RmEndSession(session)
    except Exception:
        return False

    killed = False
    for pid in pids:
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command",
                 f"(Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}').CommandLine"],
                text=True, stderr=subprocess.DEVNULL, timeout=5, creationflags=_WIN_FLAGS
            ).strip()
        except Exception:
            out = ""
        if any(tok in out for tok in ("ZVM_BIND", "websockify", "qemu-system-")):
            _kill_pid_clean(pid)
            killed = True
    return killed


def _rmtree_once(path):
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_unlock_and_retry)
    else:
        shutil.rmtree(path, onerror=_unlock_and_retry)


def remove_tree(path, docker=None):
    """Dosya veya klasörü tamamen siler.

    Docker'ın root olarak oluşturduğu dosyalar normal kullanıcıyla silinemez; bu durumda
    (Docker açıksa) silme işi geçici bir konteynerde root olarak yapılır."""
    if not os.path.lexists(path):
        return True
    if os.path.islink(path) or os.path.isfile(path):
        delays = (0.0, 0.25, 0.5, 1.0) if os.name == "nt" else (0.0,)
        tried_kill = False
        for delay in delays:
            if delay:
                time.sleep(delay)
            try:
                os.chmod(path, 0o700)
            except OSError:
                pass
            try:
                os.remove(path)
                return True
            except OSError:
                if not os.path.lexists(path):
                    return True
                if os.name == "nt" and not tried_kill:
                    tried_kill = True
                    _kill_locking_zerovm_procs(path)
        return not os.path.lexists(path)
    delays = (0.0, 0.25, 0.5, 0.75, 1.0) if os.name == "nt" else (0.0,)
    tried_kill = False
    for delay in delays:
        if delay:
            time.sleep(delay)
        _rmtree_once(path)
        if not os.path.lexists(path):
            return True
        if os.name == "nt" and not tried_kill:
            tried_kill = True
            _kill_locking_zerovm_procs(path)
    if os.path.lexists(path) and docker:
        parent, name = os.path.split(os.path.abspath(path))
        for image in KNOWN_IMAGES:
            subprocess.run(docker + ["run", "--rm", "--pull", "never", "--entrypoint", "rm",
                                     "-v", f"{parent}:/zerovm_parent", image, "-rf", f"/zerovm_parent/{name}"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if not os.path.lexists(path):
                break
        if os.path.lexists(path) and os.name == "nt":
            time.sleep(0.3)
            _rmtree_once(path)
    return not os.path.lexists(path)


def docker_usable(docker):
    try:
        return subprocess.run(docker + ["info"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def owns_vm_dir(vm):
    """Klasör yalnızca bu sisteme mi ait (adı sistem kimliği mi)?"""
    path = vm.get("path") or vm.get("config", {}).get("storage_dir", "")
    return bool(path) and os.path.basename(os.path.normpath(path)) == get_vm_id(vm)


# ZeroVM'in ve kullandığı konteynerlerin sistem klasörüne yazdığı dosyalar.
_VM_FILE_RE = re.compile(
    r"(config\.json|\.container_fp|\.docker_osx|(data|disk)\d*\.(img|qcow2)|boot\.(iso|img|qcow2)|"
    r"(custom|android)\.iso|(android|boot)\.iso\.part|efivars\.fd|vmlinuz-lts|initramfs-lts|"
    r"(qemu|ws|wsl|vm)\.pid|\.backup\.lock|(qemu|ws|novnc)\.log|qemu\.err\.log|serial\.log|qmp\.sock|native\.args\.json|"
    r"Disk\.img|[a-z]+\.(rom|vars|ver|mode|mac|base|type))")


def remove_vm_files(vm, docker=None):
    """Sisteme ait klasörü siler. Klasör kullanıcıya aitse yalnızca ZeroVM dosyaları silinir."""
    path = vm["path"]
    if owns_vm_dir(vm):
        return remove_tree(path, docker)
    if not os.path.isdir(path):
        return True
    ok = True
    for name in os.listdir(path):
        full = os.path.join(path, name)
        if _VM_FILE_RE.fullmatch(name) and os.path.isfile(full):
            ok = remove_tree(full) and ok
    try:
        os.rmdir(path)
    except OSError:
        print(tr('[i] {} klasöründeki diğer dosyalara dokunulmadı.').format(path))
    return ok


@logged("delete", 1)
def remove_vm(docker, vm):
    close_lan_firewall_ports(get_vm_id(vm))
    if vm.get("engine") == "docker-osx":
        remove_docker_osx_proxy(docker, get_container_name(vm))
    if is_arm32(vm) or is_ios_vm(vm) or is_wsl_qemu_vm(vm) or is_host_qemu_vm(vm) or native_vm_state(vm) == "running":
        if is_wsl_qemu_vm(vm):
            power_action(docker, vm, "kill")
        else:
            if vm_state(docker, vm) == "running":
                power_action(docker, vm, "kill")
            _kill_pid_clean(_native_read_pid(vm, NATIVE_QEMU_PID))
            _native_clear_pids(vm)
        removed = remove_vm_files(vm)
        if not removed:
            online = docker if docker_usable(docker) else None
            if os.name == "nt":
                time.sleep(0.5)
            removed = remove_vm_files(vm, online)
        remove_tree(os.path.join(SNAPSHOT_ROOT, get_vm_id(vm)), None)
        if not removed:
            print(tr('[!] Silinemedi: {}').format(vm['path']))
            return False
        update_registry(get_vm_id(vm))
        return True
    subprocess.run(docker + ["rm", "-f", get_container_name(vm)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    _native_clear_pids(vm)
    online = docker if docker_usable(docker) else None
    removed = remove_vm_files(vm, online)
    if not removed and os.name == "nt":
        time.sleep(0.5)
        removed = remove_vm_files(vm, online)
    remove_tree(os.path.join(SNAPSHOT_ROOT, get_vm_id(vm)), online)
    if not removed:
        print(tr('[!] Silinemedi: {}').format(vm['path']))
        return False
    update_registry(get_vm_id(vm))
    return True


def _uninstall_linux_server_files(interactive=False):
    if not sys.platform.startswith("linux"):
        return
    has_sys = any(os.path.lexists(p) for p in (
        "/etc/systemd/system/zerovm-web.service",
        "/usr/local/bin/zerovm",
        "/usr/local/bin/zerovm-web",
        "/etc/zerovm",
        "/opt/zerovm",
    ))
    if not has_sys:
        return
    install_dir = "/opt/zerovm"
    if os.path.isfile("/usr/local/bin/zerovm"):
        try:
            with open("/usr/local/bin/zerovm", "r", encoding="utf-8", errors="ignore") as f:
                m = re.search(r'exec python3 "([^"]+)/zerovm\.py"', f.read())
                if m:
                    install_dir = m.group(1)
        except OSError:
            pass
    old_port = ""
    if os.path.isfile("/etc/zerovm/zerovm-web.env"):
        try:
            with open("/etc/zerovm/zerovm-web.env", "r", encoding="utf-8", errors="ignore") as f:
                m = re.search(r'^ZEROVM_WEB_PORT=(\d+)', f.read(), re.M)
                if m:
                    old_port = m.group(1)
        except OSError:
            pass
    # A dashboard running under systemd must finish its HTTP response before exiting.
    own_service = bool(os.environ.get("INVOCATION_ID") and os.environ.get("ZEROVM_WEB_PORT"))
    disable = "disable" if own_service else "disable --now"
    script = (
        "if command -v systemctl >/dev/null 2>&1; then "
        f"systemctl {disable} zerovm-web.service 2>/dev/null || true; "
        "rm -f /etc/systemd/system/zerovm-web.service; "
        "systemctl daemon-reload 2>/dev/null || true; fi; "
        + (f"if command -v ufw >/dev/null 2>&1; then ufw delete allow {old_port}/tcp >/dev/null 2>&1 || true; fi; " if old_port else "")
        + "rm -rf /usr/local/bin/zerovm /usr/local/bin/zerovm-web /etc/profile.d/zerovm.sh /etc/zerovm; "
        + "rm -rf " + " ".join(shlex.quote(os.path.join(install_dir, n)) for n in
                               ("zerovm.py", "zerovm_core.py", "zerovm_gui.py", "install.sh", "README.md", "LICENSE", "__pycache__"))
        + f"; rmdir {shlex.quote(install_dir)} 2>/dev/null || true"
    )
    if is_admin():
        subprocess.run(["sh", "-c", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        return
    if shutil.which("sudo"):
        if interactive:
            print(tr('[*] Sistem servisi ve /usr/local/bin dosyaları için yönetici izni isteniyor...'))
            rc = subprocess.run(["sudo", "sh", "-c", script], check=False).returncode
            if rc == 0:
                return
        elif subprocess.run(["sudo", "-n", "true"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            subprocess.run(["sudo", "-n", "sh", "-c", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            return
    print(tr('[i] Sistem genelindeki kurulum dosyalarını kaldırmak için: sudo rm -rf /usr/local/bin/zerovm /usr/local/bin/zerovm-web /etc/zerovm /etc/systemd/system/zerovm-web.service {}').format(install_dir))


def unused_engine_deps_label(new_engine):
    """Yeni motora göre artık gerekmeyen bağımlılık adını döndürür (yoksa boş)."""
    if is_android_host():
        return ""
    if new_engine == "qemu":
        has_docker = bool(shutil.which("docker"))
        if os.name == "nt":
            has_wsl = _wsl_ready() or os.path.isfile(os.path.expandvars(r"%UserProfile%\.wslconfig"))
            if has_docker and has_wsl:
                return "Docker Desktop / WSL2"
            if has_docker:
                return "Docker Desktop"
            if has_wsl:
                return "WSL2"
            return ""
        if has_docker:
            return "Docker Desktop" if sys.platform == "darwin" else "Docker"
    if new_engine == "docker" and host_qemu_ready():
        return "QEMU"
    return ""


def _remove_docker_host():
    system, distro = get_os_info()
    if distro == "termux":
        return
    if system == "windows":
        _ensure_docker_in_path()
        for proc_name in ("Docker Desktop.exe", "com.docker.backend.exe", "com.docker.build.exe", "docker.exe"):
            subprocess.run(["taskkill", "/F", "/IM", proc_name],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS)
        time.sleep(1)
        inst = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Docker", "Docker", "Docker Desktop Installer.exe")
        if os.path.isfile(inst):
            _run_elevated_ps([f"Start-Process '{inst.replace(chr(39), chr(39)*2)}' -ArgumentList 'uninstall','--quiet' -WindowStyle Hidden -Wait"])
        elif shutil.which("winget"):
            subprocess.run(["winget", "uninstall", "-e", "--id", "Docker.DockerDesktop", "--silent",
                            "--accept-source-agreements"], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS, check=False)
        for distro_name in ("docker-desktop", "docker-desktop-data"):
            subprocess.run(["wsl", "--unregister", distro_name], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS, check=False)
    elif system == "darwin":
        if shutil.which("brew"):
            subprocess.run(["brew", "uninstall", "--cask", "docker"], check=False)
        if os.path.exists("/Applications/Docker.app"):
            subprocess.run(["osascript", "-e", 'tell application "Docker" to quit'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            remove_tree("/Applications/Docker.app")
    else:
        sudo = "" if is_admin() else ("sudo -n " if is_headless() else "sudo ")
        cmd = {
            "ubuntu": f"{sudo}apt-get remove -y docker.io docker-ce docker-ce-cli containerd.io || true",
            "debian": f"{sudo}apt-get remove -y docker.io docker-ce docker-ce-cli containerd.io || true",
            "arch": f"{sudo}pacman -Rns --noconfirm docker || true",
            "fedora": f"{sudo}dnf remove -y moby-engine docker-ce || true",
            "opensuse": f"{sudo}zypper remove -y docker || true",
            "alpine": f"{sudo}apk del docker || true",
        }.get(distro, "")
        if cmd:
            subprocess.run(["sh", "-c", cmd], check=False)


def _remove_qemu_host():
    system, distro = get_os_info()
    if distro == "termux":
        subprocess.run(["pkg", "uninstall", "-y", "qemu-system-x86-64-headless", "qemu-system-aarch64-headless",
                        "qemu-system-arm-headless", "qemu-utils"], check=False)
        return
    if system == "windows":
        for proc_name in ("qemu-system-x86_64.exe", "qemu-system-aarch64.exe", "qemu-system-i386.exe", "qemu-system-arm.exe"):
            subprocess.run(["taskkill", "/F", "/IM", proc_name],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS)
        uninst = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "qemu", "qemu-uninstall.exe")
        if os.path.isfile(uninst):
            _run_elevated_ps([f"Start-Process '{uninst.replace(chr(39), chr(39)*2)}' -ArgumentList '/S' -WindowStyle Hidden -Wait"])
        elif shutil.which("winget"):
            subprocess.run(["winget", "uninstall", "-e", "--id", "SoftwareFreedomConservancy.QEMU", "--silent",
                            "--accept-source-agreements"], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS, check=False)
    elif system == "darwin":
        if shutil.which("brew"):
            subprocess.run(["brew", "uninstall", "qemu", "websockify", "novnc"], check=False)
    else:
        sudo = "" if is_admin() else ("sudo -n " if is_headless() else "sudo ")
        cmd = {
            "ubuntu": f"{sudo}apt-get remove -y qemu-system-x86 qemu-system-arm qemu-utils novnc websockify || true",
            "debian": f"{sudo}apt-get remove -y qemu-system-x86 qemu-system-arm qemu-utils novnc websockify || true",
            "arch": f"{sudo}pacman -Rns --noconfirm qemu-base python-websockify || true",
            "fedora": f"{sudo}dnf remove -y qemu-kvm qemu-img novnc python3-websockify || true",
            "opensuse": f"{sudo}zypper remove -y qemu-kvm qemu-tools novnc python3-websockify || true",
            "alpine": f"{sudo}apk del qemu-system-x86_64 qemu-system-aarch64 qemu-img novnc websockify || true",
        }.get(distro, "")
        if cmd:
            subprocess.run(["sh", "-c", cmd], check=False)


def cleanup_unused_dependencies(new_engine):
    lbl = unused_engine_deps_label(new_engine)
    if not lbl:
        return False
    print(tr('[*] Gereksiz bağımlılıklar kaldırılıyor: {}...').format(lbl))
    if new_engine == "qemu":
        _remove_docker_host()
        _remove_wsl_host()
    elif new_engine == "docker":
        _remove_qemu_host()
    print(tr('[+] Gereksiz bağımlılıklar kaldırıldı.'))
    return True


def _remove_wsl_host():
    if os.name != "nt":
        return
    wslconfig = os.path.expandvars(r"%UserProfile%\.wslconfig")
    if os.path.isfile(wslconfig):
        try:
            os.remove(wslconfig)
        except OSError:
            pass
    docker_wsl = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Docker", "wsl")
    if docker_wsl and os.path.isdir(docker_wsl):
        remove_tree(docker_wsl)
    if shutil.which("wsl"):
        subprocess.run(["wsl", "--shutdown"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS, check=False)
        for distro_name in ("docker-desktop", "docker-desktop-data"):
            subprocess.run(["wsl", "--unregister", distro_name], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS, check=False)
        subprocess.run(["wsl", "--uninstall"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS, check=False)
    if shutil.which("winget"):
        subprocess.run(["winget", "uninstall", "-e", "--id", "Microsoft.WSL", "--silent",
                        "--accept-source-agreements"], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=_WIN_FLAGS, check=False)
    _run_elevated_ps([
        "wsl.exe --shutdown 2>$null",
        "wsl.exe --uninstall 2>$null",
        "Get-AppxPackage -AllUsers *WindowsSubsystemForLinux* -ErrorAction SilentlyContinue | Remove-AppxPackage -AllUsers -ErrorAction SilentlyContinue",
        "Get-AppxPackage *WindowsSubsystemForLinux* -ErrorAction SilentlyContinue | Remove-AppxPackage -ErrorAction SilentlyContinue",
        "dism.exe /online /disable-feature /featurename:Microsoft-Windows-Subsystem-Linux /norestart | Out-Null",
        "dism.exe /online /disable-feature /featurename:VirtualMachinePlatform /norestart | Out-Null",
    ])


def remove_installed_dependencies():
    print(tr('[*] İndirilen bağımlılıklar kaldırılıyor (Docker / QEMU)...'))
    _remove_qemu_host()
    _remove_docker_host()
    _remove_wsl_host()
    print(tr('[+] İndirilen bağımlılıklar kaldırıldı.'))


def uninstall_all(docker, installed, interactive=False, remove_deps=False):
    """ZeroVM klasöründeki her şeyi, konteynerleri, imajları ve kullanıcı hesaplarını siler. Docker kapalıysa dosyalar yine silinir."""
    request_download_stop()
    for vm in installed:
        if (is_arm32(vm) or is_ios_vm(vm) or is_wsl_qemu_vm(vm) or is_host_qemu_vm(vm) or native_vm_state(vm) == "running") and vm_state(docker, vm) in ("running", "paused"):
            power_action(docker, vm, "kill")
    _uninstall_linux_server_files(interactive=interactive)
    online = docker if docker_usable(docker) else None
    if online:
        print("\n[*] Konteynerler temizleniyor...")
        names = {get_container_name(i) for i in list(OS_CATALOG.values()) + list(installed)}
        res = subprocess.run(docker + ["ps", "-a", "--filter", "name=zerovm-", "--format", "{{.Names}}"],
                             capture_output=True, text=True)
        names.update(n for n in res.stdout.split() if n.startswith("zerovm-"))  # klonlar ve özel sistemler dahil
        for name in sorted(names):
            subprocess.run(docker + ["rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        print(tr('\n[!] Docker çalışmıyor: konteyner ve imajlar atlanıyor, dosyalar yine de silinecek.'))

    # Önce her sistemin kendi klasörü (özel konumlar dahil), sonra ZeroVM klasörünün tamamı.
    shared_home = home_is_shared(HOME_DIR)  # ör. eski sürümde ev dizini seçilmişse
    vms = {i["path"]: i for i in installed}
    for vm_id, path in load_registry().items():
        vms.setdefault(path, {"id": vm_id, "path": path})
    if os.path.isdir(DEFAULT_STORAGE_ROOT) and not shared_home:
        for n in os.listdir(DEFAULT_STORAGE_ROOT):
            path = os.path.join(DEFAULT_STORAGE_ROOT, n)
            vms.setdefault(path, {"id": n, "path": path})
    failed = []
    for path, vm in sorted(vms.items()):
        print(tr('[*] Siliniyor: {}').format(path))
        if not remove_vm_files(vm, online):
            failed.append(path)
    if shared_home:
        ids = [get_vm_id(v) for v in vms.values()]
        roots = [os.path.join(r, i) for r in (SHARED_ROOT, SNAPSHOT_ROOT) for i in ids]
        print(tr("[i] {} içinde size ait dosyalar var; yalnızca ZeroVM sistemleri siliniyor.").format(HOME_DIR))
    else:
        roots = [DEFAULT_STORAGE_ROOT, SHARED_ROOT, SNAPSHOT_ROOT, BACKUP_ROOT, ICON_ROOT, TOOLS_ROOT,
                 os.path.join(HOME_DIR, "novnc"), os.path.join(HOME_DIR, "activity")]
    for root in roots + [o for o, _ in OLD_DIRS]:
        if os.path.lexists(root):
            print(tr('[*] Siliniyor: {}').format(root))
            if not remove_tree(root, online):
                failed.append(root)
    leftovers = [REGISTRY_FILE, ENV_READY_FLAG, WELCOME_DONE_FLAG, SETTINGS_FILE, _HOME_PTR, ACCOUNTS_FILE] + [o for o, _ in OLD_FILES]
    leftovers += [os.path.join(HOME_DIR, n) for n in ("web-cert.pem", "web-key.pem", ".macos_certs.pem")]
    if os.path.isdir(HOME_DIR):
        leftovers += [os.path.join(HOME_DIR, n) for n in os.listdir(HOME_DIR) if n.startswith("registry.json.")]
    for path in leftovers:
        if not remove_tree(path):
            failed.append(path)
    _LAST_RECOVERY_KEYS.clear()
    _SSL_CTX.clear()
    try:
        os.rmdir(HOME_DIR)
    except FileNotFoundError:
        pass
    except OSError:
        print(tr("[i] {} içinde ZeroVM'e ait olmayan dosyalar var; klasör korundu.").format(HOME_DIR))

    if online:
        subprocess.run(docker + ["rmi", "-f", *KNOWN_IMAGES], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if platform.system().lower() == "windows" and shutil.which("cmdkey"):
        subprocess.run(["cmdkey", "/delete:TERMSRV/127.0.0.1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if remove_deps:
        remove_installed_dependencies()
    if failed:
        print(tr('\n[!] Şunlar silinemedi (başka bir program kullanıyor veya izin yok):'))
        for path in failed:
            print(f"    {path}")
        print(tr("    Docker'ı açıp tekrar deneyin ya da klasörleri elle silin."))
    else:
        print(tr('\n[+] ZeroVM ve kurulan tüm sistemler, dosyalar ve yedekler bilgisayarınızdan tamamen kaldırıldı!'))
    return not failed


_DOCKER_KVM_CACHE = {"at": 0.0, "value": False}
_LOGIN_AGENT_ENSURED = False


def _ensure_docker_in_path():
    if os.name == "nt" and not shutil.which("docker"):
        bin_dir = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Docker", "Docker", "resources", "bin")
        if os.path.isfile(os.path.join(bin_dir, "docker.exe")):
            os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")
    elif sys.platform == "darwin":
        for d in ("/opt/homebrew/bin", "/usr/local/bin", "/Applications/Docker.app/Contents/Resources/bin"):
            if os.path.isdir(d) and d not in os.environ.get("PATH", "").split(os.pathsep):
                os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")


def _wsl_ready():
    if not shutil.which("wsl"):
        return False
    if os.name == "nt":
        try:
            import winreg
            has_svc = False
            for svc in (r"SYSTEM\CurrentControlSet\Services\WSLService", r"SYSTEM\CurrentControlSet\Services\LxssManager"):
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, svc) as k:
                        start_val, _ = winreg.QueryValueEx(k, "Start")
                        if start_val != 4:
                            has_svc = True
                except OSError:
                    pass
            if not has_svc:
                return False
        except Exception:
            pass
    try:
        res = subprocess.run(["wsl", "--status"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, timeout=10, creationflags=_WIN_FLAGS)
        return res.returncode == 0
    except Exception:
        return False


def _run_elevated_ps(lines):
    script = "\n".join([
        "$exitCode = 0",
        "$needReboot = $false",
        *lines,
        "if ($exitCode -eq 0 -and $needReboot) { exit 3010 }",
        "exit $exitCode",
    ])
    ps_path = os.path.join(tempfile.gettempdir(), f"zerovm_setup_{os.getpid()}.ps1")
    with open(ps_path, "w", encoding="utf-8") as f:
        f.write(script)
    try:
        cmd = f"$p = Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','{ps_path.replace(chr(39), chr(39)*2)}' -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        rc = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], stdin=subprocess.DEVNULL, creationflags=flags).returncode
        return rc in (0, 3010), (rc == 3010)
    finally:
        try:
            os.remove(ps_path)
        except OSError:
            pass


def _prepare_docker_installer():
    installer = os.path.join(tempfile.gettempdir(), "DockerDesktopInstaller.exe")
    if os.path.isfile(installer) and os.path.getsize(installer) > 100 * 1024 * 1024:
        return installer
    arch = "arm64" if get_host_arch() == "arm64" else "amd64"
    url = f"https://desktop.docker.com/win/main/{arch}/Docker%20Desktop%20Installer.exe"
    print(tr('[*] Docker Desktop indiriliyor: {}').format(url))
    try:
        _download_file(url, installer, progress=True, label="Docker Desktop")
        return installer
    except Exception as e:
        print(tr('[!] İndirme başarısız ({}): {}').format(url, e))
        return ""


def ensure_wsl_ubuntu():
    distro = find_wsl_distro()
    if distro:
        return distro
    if not shutil.which("wsl"):
        return ""
    print(tr('[*] WSL2 Ubuntu-22.04 dağıtımı bulunamadı, kuruluyor...'))
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0
    for extra in ([], ["--web-download"]):
        proc = subprocess.run(
            ["wsl", "--install", "-d", "Ubuntu-22.04", *extra, "--no-launch"],
            stdin=subprocess.DEVNULL, capture_output=True, creationflags=flags, check=False
        )
        out = (proc.stdout or b"").decode("utf-16-le", errors="ignore").strip()
        if out:
            print(out)
        if find_wsl_distro():
            break
    ub_exe = shutil.which("ubuntu2204.exe") or os.path.join(
        os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps", "ubuntu2204.exe"
    )
    if ub_exe and os.path.isfile(ub_exe):
        subprocess.run([ub_exe, "install", "--root"], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags, check=False)
    subprocess.run(["wsl", "-d", "Ubuntu-22.04", "-u", "root", "--", "true"],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags, check=False)
    return find_wsl_distro()


def _ensure_wsl_nested_virtualization(rec_ram=None, rec_cpu=None):
    config = os.path.expandvars(r"%UserProfile%\.wslconfig")
    try:
        existing = ""
        if os.path.exists(config):
            with open(config, encoding="utf-8-sig", errors="ignore") as f:
                existing = f.read()
        if not existing:
            if rec_ram is None or rec_cpu is None:
                return False
            new = f"[wsl2]\nnestedVirtualization=true\nmemory={rec_ram}GB\nprocessors={rec_cpu}\n"
            with open(config, "w", encoding="utf-8", newline="\n") as f:
                f.write(new)
            return True
        lines = existing.splitlines()
        if lines:
            lines[0] = lines[0].lstrip("\ufeff")
        out = []
        i = 0
        saw_wsl2 = False
        while i < len(lines):
            if re.match(r"^\s*\[wsl2\]\s*$", lines[i], re.I):
                if saw_wsl2:
                    j = i + 1
                    while j < len(lines) and not re.match(r"^\s*\[", lines[j]):
                        j += 1
                    i = j
                    continue
                saw_wsl2 = True
                section = []
                j = i + 1
                while j < len(lines) and not re.match(r"^\s*\[", lines[j]):
                    section.append(lines[j])
                    j += 1
                new_section = []
                done = False
                for line in section:
                    if re.match(r"^\s*nestedVirtualization\s*", line, re.I):
                        new_section.append("nestedVirtualization=true")
                        done = True
                    else:
                        new_section.append(line)
                if not done:
                    new_section.append("nestedVirtualization=true")
                out.append("[wsl2]")
                out.extend(new_section)
                i = j
                continue
            out.append(lines[i])
            i += 1
        if not saw_wsl2:
            if out and out[-1].strip():
                out.append("")
            out.append("[wsl2]")
            out.append("nestedVirtualization=true")
        new = "\n".join(out).rstrip() + "\n"
        if new == existing:
            return False
        with open(config, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        return True
    except Exception as e:
        print(tr('[!] .wslconfig güncellenemedi: {}').format(e))
        return False


def _enable_docker_autostart_windows():
    exe = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Docker", "Docker", "Docker Desktop.exe")
    if not os.path.exists(exe):
        return False
    try:
        import winreg
        key = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as k:
            try:
                current, _ = winreg.QueryValueEx(k, "Docker Desktop")
            except FileNotFoundError:
                current = ""
            if current and os.path.normcase(current.strip('"')) == os.path.normcase(exe):
                return False
            winreg.SetValueEx(k, "Docker Desktop", 0, winreg.REG_SZ, f'"{exe}"')
        return True
    except Exception as e:
        print(tr('[!] Docker otomatik başlatma ayarlanamadı: {}').format(e))
        return False


def check_macos_hvf():
    if sys.platform != "darwin":
        return False
    try:
        out = subprocess.check_output(["sysctl", "-n", "kern.hv_support"], text=True, stderr=subprocess.DEVNULL, timeout=5).strip()
        return out == "1"
    except Exception:
        return False


def check_docker_kvm(docker=None, force=False):
    if sys.platform != "darwin":
        return check_windows_kvm() if os.name == "nt" else os.path.exists("/dev/kvm")
    # macOS'te /dev/kvm Linux'a özgüdür; Docker Desktop'ın Linux makinesinde
    # genellikle bu cihaz yerleşmez. HVF donanım desteği olsa da konteyner içi
    # QEMU bunu kullanamaz, bu yüzden HVF ile KVM kararını karıştırmıyoruz.
    now = time.time()
    if not force and now - _DOCKER_KVM_CACHE["at"] < 30:
        return _DOCKER_KVM_CACHE["value"]
    cmd = docker or get_docker_cmd()
    try:
        res = subprocess.run(cmd + ["run", "--rm", "--device", "/dev/kvm", "--entrypoint", "true", "alpine"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        value = res.returncode == 0
    except Exception:
        # Docker yanıt vermediyse KVM varsayma; emülatör modunda çalışmak daha güvenli.
        value = False
    _DOCKER_KVM_CACHE["at"] = time.time()
    _DOCKER_KVM_CACHE["value"] = value
    return value


def _install_docker_dmg_macos(gui=True):
    arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "amd64"
    url = f"https://desktop.docker.com/mac/main/{arch}/Docker.dmg"
    dmg = os.path.join(tempfile.gettempdir(), "Docker.dmg")
    if not (os.path.isfile(dmg) and os.path.getsize(dmg) > 100 * 1024 * 1024):
        print(tr('[*] Docker Desktop (.dmg) indiriliyor: {}').format(url))
        try:
            _download_file(url, dmg, progress=True, label="Docker Desktop")
        except Exception as e:
            print(tr('[!] İndirme başarısız ({}): {}').format(url, e))
            return False
    print(tr('[*] Docker Desktop kuruluyor...'))
    mnt = os.path.join(tempfile.gettempdir(), f"zerovm_docker_mnt_{os.getpid()}")
    os.makedirs(mnt, exist_ok=True)
    if subprocess.run(["hdiutil", "attach", dmg, "-nobrowse", "-quiet", "-mountpoint", mnt], check=False).returncode != 0:
        print(tr('[!] Docker Desktop .dmg kurulumu başarısız oldu.'))
        return False
    try:
        inst = os.path.join(mnt, "Docker.app", "Contents", "MacOS", "install")
        user = os.environ.get("USER") or getpass.getuser()
        if os.path.isfile(inst):
            cmd = [inst, "--accept-license"]
            if user:
                cmd.append(f"--user={user}")
        else:
            cmd = ["ditto", os.path.join(mnt, "Docker.app"), "/Applications/Docker.app"]
        if gui:
            sh_cmd = shlex.join(cmd).replace("\\", "\\\\").replace('"', '\\"')
            rc = subprocess.run(["osascript", "-e", f'do shell script "{sh_cmd}" with administrator privileges'], check=False).returncode
        else:
            rc = subprocess.run(([] if is_admin() else ["sudo"]) + cmd, check=False).returncode
        return rc == 0 and os.path.exists("/Applications/Docker.app")
    finally:
        subprocess.run(["hdiutil", "detach", mnt, "-quiet"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        try:
            os.rmdir(mnt)
        except OSError:
            pass


def _install_homebrew_macos():
    if shutil.which("brew"):
        return True
    print(tr('[*] Homebrew kuruluyor...'))
    cmd = ["/bin/bash", "-c", 'NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"']
    rc = run_stream(cmd)
    _ensure_docker_in_path()
    if shutil.which("brew"):
        return True
    if rc != 0:
        print(tr('[i] Homebrew kurulamadı; doğrudan Docker.dmg ile devam ediliyor.'))
    return False


def _ensure_docker_login_item_macos():
    """Docker Desktop'ı oturum açılışında başlatmak için LaunchAgent kurar."""
    global _LOGIN_AGENT_ENSURED
    if _LOGIN_AGENT_ENSURED:
        return
    _LOGIN_AGENT_ENSURED = True
    label = "com.zerovm.docker"
    plist = os.path.expanduser("~/Library/LaunchAgents/com.zerovm.docker.plist")
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0"><dict>\n'
        f'    <key>Label</key><string>{label}</string>\n'
        '    <key>ProgramArguments</key><array>\n'
        '        <string>/usr/bin/open</string>\n'
        '        <string>-ga</string>\n'
        '        <string>Docker</string>\n'
        '    </array>\n'
        '    <key>RunAtLoad</key><true/>\n'
        '    <key>KeepAlive</key><false/>\n'
        '    <key>StandardOutPath</key><string>/tmp/zerovm-docker.log</string>\n'
        '    <key>StandardErrorPath</key><string>/tmp/zerovm-docker.log</string>\n'
        '</dict></plist>\n'
    )
    try:
        old = ""
        if os.path.exists(plist):
            with open(plist, encoding="utf-8") as f:
                old = f.read()
        if old != xml:
            os.makedirs(os.path.dirname(plist), exist_ok=True)
            with open(plist, "w", encoding="utf-8") as f:
                f.write(xml)
        subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{label}"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        res = subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", plist],
                             capture_output=True, text=True)
        if res.returncode != 0:
            print(tr('[!] Docker oturum açılışı ayarlanamadı: {}').format((res.stderr or res.stdout).strip()))
    except Exception as e:
        print(tr('[!] Docker oturum açılışı ayarlanamadı: {}').format(e))


def _wsl_qemu_ready(distro):
    if not distro:
        return False
    qbin = "qemu-system-aarch64" if get_host_arch() == "arm64" else "qemu-system-x86_64"
    try:
        res = subprocess.run(
            ["wsl", "-d", distro, "-u", "root", "--", "bash", "-c",
             f"command -v {qbin} >/dev/null && command -v qemu-img >/dev/null && command -v websockify >/dev/null && test -d /usr/share/novnc"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10
        )
        return res.returncode == 0
    except Exception:
        return False


def get_detailed_specs():
    system, distro = get_os_info()
    cpu_cores, ram_gb = get_host_specs()
    os_label = f"{system.upper()} ({distro.capitalize()})"
    cpu_name = platform.processor() or platform.machine() or "x86_64"
    gpu_name = "Bilinmiyor"
    if os.name == "nt":
        try:
            ver = sys.getwindowsversion()
            os_label = f"Windows {'11' if ver.build >= 22000 else '10'} ({platform.machine()})"
        except Exception:
            pass
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                cpu_name = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        except Exception:
            pass
        try:
            import winreg
            gpus = []
            cls_key = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, cls_key) as ck:
                for idx in range(8):
                    try:
                        sub = winreg.EnumKey(ck, idx)
                        if not sub.isdigit():
                            continue
                        with winreg.OpenKey(ck, sub) as sk:
                            desc = winreg.QueryValueEx(sk, "DriverDesc")[0].strip()
                            if desc and desc not in gpus:
                                gpus.append(desc)
                    except OSError:
                        pass
            if gpus:
                gpu_name = ", ".join(gpus)
        except Exception:
            pass
        if gpu_name == "Bilinmiyor":
            try:
                res = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) -join ', '"],
                    capture_output=True, text=True, timeout=8
                )
                if res.returncode == 0 and res.stdout.strip():
                    gpu_name = res.stdout.strip()
            except Exception:
                pass
        kvm_ok = bool(check_windows_kvm() or check_windows_whpx())
    elif system == "darwin":
        mac_ver = platform.mac_ver()[0]
        os_label = f"macOS {mac_ver} ({platform.machine()})".strip()
        for key in ("machdep.cpu.brand_string", "hw.model"):
            try:
                out = subprocess.check_output(["sysctl", "-n", key], text=True, stderr=subprocess.DEVNULL, timeout=5).strip()
                if out:
                    cpu_name = out
                    break
            except Exception:
                pass
        try:
            out = subprocess.check_output(["system_profiler", "SPDisplaysDataType"], text=True, stderr=subprocess.DEVNULL, timeout=8)
            gpus = [l.split(":", 1)[1].strip() for l in out.splitlines() if "Chipset Model:" in l]
            if gpus:
                gpu_name = ", ".join(gpus)
        except Exception:
            pass
        kvm_ok = check_macos_hvf() or check_docker_kvm()
    else:
        if is_android_host():
            os_label = f"Android Termux ({platform.machine()})"
            kvm_ok = check_android_kvm()
            return {
                "os": os_label, "cpu_name": cpu_name, "cpu_cores": cpu_cores,
                "ram_gb": ram_gb, "gpu_name": gpu_name, "kvm": kvm_ok, "arch": get_host_arch(), "home_dir": HOME_DIR
            }
        try:
            with open("/proc/cpuinfo", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.lower().startswith("model name"):
                        cpu_name = line.split(":", 1)[1].strip()
                        break
        except OSError:
            pass
        if shutil.which("lspci"):
            try:
                res = subprocess.run(["lspci"], capture_output=True, text=True, timeout=5)
                gpus = [l.split(":", 2)[-1].strip() for l in res.stdout.splitlines() if any(t in l for t in ("VGA", "3D", "Display"))]
                if gpus:
                    gpu_name = ", ".join(gpus)
            except Exception:
                pass
        kvm_ok = os.path.exists("/dev/kvm")
    return {
        "os": os_label, "cpu_name": cpu_name, "cpu_cores": cpu_cores,
        "ram_gb": ram_gb, "gpu_name": gpu_name, "kvm": kvm_ok, "arch": get_host_arch(), "home_dir": HOME_DIR
    }


def get_dependency_status():
    if is_android_host():
        return _platform_dependency_status()
    deps = []
    if uses_docker():
        deps = [d for d in _platform_dependency_status() if d["id"] not in ("qemu", "brew", "wsl_ubuntu", "wsl_qemu")]
    if uses_qemu():
        deps += [{"id": "qemu", "name": "QEMU", "ok": bool(find_qemu("qemu-system-x86_64") or find_qemu("qemu-system-aarch64"))},
                 {"id": "qemu_img", "name": "qemu-img", "ok": bool(find_qemu("qemu-img"))}]
        if sys.platform.startswith("linux") and not uses_docker():
            deps.append({"id": "kvm", "name": "KVM (/dev/kvm)", "ok": os.path.exists("/dev/kvm")})
    return deps


def _platform_dependency_status():
    _ensure_docker_in_path()
    if os.name == "nt":
        wsl_ok = _wsl_ready()
        wslconfig_ok = os.path.exists(os.path.expandvars(r"%UserProfile%\.wslconfig"))
        return [
            {"id": "wsl", "name": "WSL2", "ok": wsl_ok},
            {"id": "wslconfig", "name": ".wslconfig (Nested Virtualization)", "ok": wslconfig_ok},
            {"id": "docker", "name": "Docker Desktop", "ok": bool(shutil.which("docker"))},
        ]
    if sys.platform == "darwin":
        has_rdp = os.path.exists("/Applications/Windows App.app") or os.path.exists("/Applications/Microsoft Remote Desktop.app") or bool(find_rdp_bin())
        is_arm = platform.machine().lower() in ("arm64", "aarch64")
        has_brew = bool(shutil.which("brew"))
        deps = [
            {"id": "docker", "name": "Docker Desktop", "ok": bool(shutil.which("docker") or os.path.exists("/Applications/Docker.app"))},
            {"id": "hvf", "name": "Hypervisor.framework (HVF)", "ok": check_macos_hvf()},
        ]
        if is_arm or has_brew:
            deps.append({"id": "brew", "name": "Homebrew", "ok": has_brew})
            q_ok = bool(shutil.which("qemu-system-aarch64") or shutil.which("qemu-system-x86_64")) if is_arm else bool(shutil.which("qemu-system-x86_64"))
            q_lbl = "QEMU (qemu-system-aarch64 / x86_64)" if is_arm else "QEMU (qemu-system-x86_64)"
            deps.append({"id": "qemu", "name": q_lbl, "ok": q_ok})
        deps.append({"id": "vnc", "name": tr('macOS Ekran Paylaşımı (VNC)'), "ok": os.path.exists("/System/Library/CoreServices/Applications/Screen Sharing.app")})
        if is_arm or has_brew or has_rdp:
            deps.append({"id": "rdp", "name": tr('Windows App / RDP İstemcisi'), "ok": has_rdp})
        return deps
    if is_android_host():
        q_ok = bool(shutil.which("qemu-system-aarch64") or shutil.which("qemu-system-x86_64"))
        return [
            {"id": "qemu", "name": "QEMU (Termux)", "ok": q_ok},
            {"id": "qemu_img", "name": "qemu-img", "ok": bool(shutil.which("qemu-img"))},
            {"id": "root", "name": "Root (su - KVM hızlandırma)", "ok": has_android_root()},
            {"id": "kvm", "name": "KVM (/dev/kvm)", "ok": check_android_kvm()},
        ]
    deps = [
        {"id": "docker", "name": "Docker", "ok": bool(shutil.which("docker"))},
        {"id": "kvm", "name": "KVM (/dev/kvm)", "ok": os.path.exists("/dev/kvm")},
    ]
    if not is_headless():
        deps.append({"id": "rdp", "name": "FreeRDP / Remmina", "ok": bool(find_rdp_bin())})
    return deps


def get_vm_recommendations(specs):
    ram, cpu, kvm = specs["ram_gb"], specs["cpu_cores"], specs["kvm"]
    return [
        {"name": "Linux & BSD", "ok": kvm and ram >= 4 and cpu >= 2,
         "note": tr('Akıcı') if (kvm and ram >= 4) else tr('Yavaş (KVM kapalı / düşük kaynak)')},
        {"name": "Android (WSL2 KVM / QEMU)", "ok": kvm and ram >= 8,
         "note": tr('Akıcı') if (kvm and ram >= 8) else tr('Yavaş (KVM kapalı / düşük kaynak)')},
        {"name": "Windows 10 / 11", "ok": kvm and ram >= 8 and cpu >= 4,
         "note": tr('Akıcı') if (kvm and ram >= 8 and cpu >= 4) else tr('Yavaş (KVM kapalı / düşük kaynak)')},
        {"name": "macOS", "ok": kvm and ram >= 8 and cpu >= 4,
         "note": tr('Akıcı') if (kvm and ram >= 8 and cpu >= 4) else tr('Yavaş (KVM kapalı / düşük kaynak)')},
        {"name": "iOS (vphone / qemu-ios)", "ok": ram >= 16 and cpu >= 8,
         "note": tr('Akıcı') if (ram >= 16 and cpu >= 8) else tr('Kısıtlı (16 GB+ RAM & Vulkan GPU önerilir)')},
        {"name": tr('Linux & BSD (ARM64)'), "ok": (specs.get("arch") == "arm64" and kvm and ram >= 4 and cpu >= 2),
         "note": tr('Akıcı (yerel ARM64 KVM)') if (specs.get("arch") == "arm64" and kvm and ram >= 4) else tr('Yavaş (TCG çapraz emülasyon / KVM kapalı)')},
        {"name": tr('Windows 11 (ARM64)'), "ok": (specs.get("arch") == "arm64" and kvm and ram >= 8 and cpu >= 4),
         "note": tr('Akıcı (yerel ARM64 KVM)') if (specs.get("arch") == "arm64" and kvm and ram >= 8 and cpu >= 4) else tr('Yavaş (TCG çapraz emülasyon / KVM kapalı)')},
    ]


__all__ = [k for k in list(globals()) if not k.startswith("__")]


# ---------------- hesaplar (web paneli ve terminal ortak) ----------------
ACCOUNTS_FILE = os.path.join(os.path.expanduser("~"), ".zerovm_accounts.json")
CURRENT_USER = ""  # yalnızca terminal menüsü kullanır


_ACCOUNTS_LOCK = threading.RLock()


def _locked(func):
    """Oku-değiştir-yaz işlemleri birbirinin kaydını ezmesin."""
    def run(*args, **kwargs):
        with _ACCOUNTS_LOCK:
            return func(*args, **kwargs)
    return run


def _account_settings():
    for path in (ACCOUNTS_FILE, SETTINGS_FILE):  # ikincisi: eski sürümden taşıma
        for attempt in range(50):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
                error = "JSON object expected"
            except FileNotFoundError:
                break
            except PermissionError as e:  # Windows: dosya o an değiştiriliyor olabilir
                error = e
                if attempt < 49:
                    time.sleep(0.02)
                    continue
            except (OSError, ValueError) as e:
                error = e
            # Var olan ama okunamayan hesap dosyası "hesap yok" sayılırsa biri yeni yönetici açabilir.
            if path == ACCOUNTS_FILE:
                raise RuntimeError(f"Cannot read account file {path}: {error}")
            break
    return {}


def _save_account_settings(data):
    data = {k: data[k] for k in ("users", "owners", "admin") if k in data}
    # önce geçici dosyaya yaz, sonra tek adımda değiştir: yarım dosya hiç okunmaz
    tmp = f"{ACCOUNTS_FILE}.{os.getpid()}.tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    for attempt in range(50):
        try:
            os.replace(tmp, ACCOUNTS_FILE)
            break
        except PermissionError:  # Windows: dosya o an okunuyor olabilir
            if attempt == 49:
                raise
            time.sleep(0.02)


def _password_hash(password, salt):
    import hashlib
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8", "replace"), bytes.fromhex(salt), 600000).hex()


def has_accounts():
    return bool(_account_settings().get("users"))


PASSWORD_MIN, PASSWORD_MAX = 12, 128
_COMMON_WORDS = {"password", "passw", "pssword", "parola", "sifre", "şifre", "qwerty", "qwertyuiop",
                 "admin", "administrator", "welcome", "letmein", "iloveyou", "zerovm", "asdfgh"}


def password_issues(password, name=""):
    """Parolanın karşılamadığı kurallar (boş liste: güçlü)."""
    en = get_lang() == "en"
    letters = "".join(ch for ch in password.lower() if ch.isalpha())
    name = name.strip().lower()
    rules = (
        (PASSWORD_MIN <= len(password) <= PASSWORD_MAX, f"en az {PASSWORD_MIN} karakter", f"at least {PASSWORD_MIN} characters"),
        (any(ch.isupper() for ch in password), "bir büyük harf", "an uppercase letter"),
        (any(ch.islower() for ch in password), "bir küçük harf", "a lowercase letter"),
        (any(ch.isdigit() for ch in password), "bir rakam", "a digit"),
        (any(not ch.isalnum() for ch in password), "bir sembol", "a symbol"),
        (not (name and name in password.lower()), "kullanıcı adını içermemeli", "must not contain the username"),
        (letters not in _COMMON_WORDS, "yaygın bir parola olmamalı", "must not be a common password"),
    )
    return [en_text if en else tr_text for ok, tr_text, en_text in rules if not ok]


def password_error(password, name=""):
    """Yalnızca boş veya aşırı uzun parolayı reddeder; güvenlik kriterleri uyarı amaçlıdır."""
    en = get_lang() == "en"
    if not password:
        return "Password cannot be empty." if en else "Parola boş olamaz."
    if len(password) > PASSWORD_MAX:
        return f"Password must be at most {PASSWORD_MAX} characters." if en else f"Parola en fazla {PASSWORD_MAX} karakter olabilir."
    return ""


def password_strength_info(password, name=""):
    """Parolanın güvenlik seviyesini (engellemeden) döndürür: (seviye, açıklama)."""
    issues = password_issues(password, name)
    en = get_lang() == "en"
    if not issues:
        return "strong", ("Strong password." if en else "Güçlü parola.")
    if len(issues) <= 2 and len(password) >= 8:
        lvl = "medium"
        head = "Medium security" if en else "Orta güvenlik"
    else:
        lvl = "weak"
        head = "Weak password" if en else "Zayıf parola"
    hint = ("Recommended: " if en else "Önerilen: ") + ", ".join(issues)
    return lvl, f"{head} ({hint})"


_LAST_RECOVERY_KEYS = {}


def _generate_recovery_key():
    import secrets
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    parts = ["".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(4)]
    return "ZVM-" + "-".join(parts)


def _norm_recovery_key(key):
    return re.sub(r"[^A-Z0-9]", "", str(key or "").upper())


def pop_recovery_key(name):
    return _LAST_RECOVERY_KEYS.pop((name or "").strip().lower(), "")


@_locked
def regenerate_recovery_key(user):
    user = (user or "").strip().lower()
    data = _account_settings()
    rec = data.get("users", {}).get(user)
    if not rec:
        return ""
    key = _generate_recovery_key()
    r_salt = os.urandom(16).hex()
    rec["recovery_salt"] = r_salt
    rec["recovery_hash"] = _password_hash(_norm_recovery_key(key), r_salt)
    _save_account_settings(data)
    record("recovery_key_regen", user, user=user)
    return key


@_locked
def recover_password_with_key(name, recovery_key, new_password):
    """Güvenlik anahtarı ile parolayı sıfırlar. (hata, yeni_güvenlik_anahtarı) döndürür."""
    import hmac
    en = get_lang() == "en"
    name = (name or "").strip().lower()
    data = _account_settings()
    rec = data.get("users", {}).get(name)
    r_salt = rec.get("recovery_salt", "") if rec else ""
    r_hash = rec.get("recovery_hash", "") if rec else ""
    norm = _norm_recovery_key(recovery_key)
    hashed = _password_hash(norm, r_salt or "00" * 16)
    if not rec or not r_hash or not hmac.compare_digest(hashed, r_hash):
        return ("Invalid username or recovery key." if en else "Kullanıcı adı veya güvenlik anahtarı yanlış."), ""
    err = password_error(new_password, name)
    if err:
        return err, ""
    rec["salt"] = os.urandom(16).hex()
    rec["hash"] = _password_hash(new_password, rec["salt"])
    new_key = _generate_recovery_key()
    new_r_salt = os.urandom(16).hex()
    rec["recovery_salt"] = new_r_salt
    rec["recovery_hash"] = _password_hash(_norm_recovery_key(new_key), new_r_salt)
    _save_account_settings(data)
    record("password_recover", name, user=name)
    return "", new_key


def account_stamp(user):
    """Parola değişince veya hesap silinince değişir; eski oturumlar buna göre düşer."""
    return _account_settings().get("users", {}).get(user, {}).get("salt", "")


def list_users():
    return sorted(_account_settings().get("users", {}))


def _admin_target(actor, target):
    en = get_lang() == "en"
    if actor != admin_user():
        return "Administrator only." if en else "Yalnızca yönetici yapabilir."
    if target == actor or target not in list_users():
        return "User not found." if en else "Kullanıcı bulunamadı."
    return ""


@_locked
def delete_account(actor, target):
    """Hesabı siler; sistemleri ve yedekleri yöneticiye geçer. Hata mesajı ya da boş metin döndürür."""
    error = _admin_target(actor, target)
    if error:
        return error
    data = _account_settings()
    data["admin"] = actor
    del data["users"][target]
    data["owners"] = {k: actor if v == target else v for k, v in data.get("owners", {}).items()}
    _save_account_settings(data)
    move_activity(target)
    record("account_delete", target, user=actor)
    return ""


@_locked
def reset_password(actor, target, password):
    error = _admin_target(actor, target) or password_error(password, target)
    if error:
        return error
    data = _account_settings()
    data.setdefault("admin", actor)
    rec = data["users"][target]
    rec["salt"] = os.urandom(16).hex()
    rec["hash"] = _password_hash(password, rec["salt"])
    _save_account_settings(data)
    record("password_reset", target, user=actor)
    return ""


@_locked
def create_account(name, password):
    """Hata varsa mesajını, başarılıysa boş metin döndürür."""
    import re
    en = get_lang() == "en"
    name = name.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,32}", name):
        return "Username: 3-32 characters (a-z, 0-9, . _ -)." if en else "Kullanıcı adı: 3-32 karakter (a-z, 0-9, . _ -)."
    error = password_error(password, name)
    if error:
        return error
    data = _account_settings()
    users = data.setdefault("users", {})
    if name in users:
        return "This username is taken." if en else "Bu kullanıcı adı alınmış."
    salt = os.urandom(16).hex()
    r_key = _generate_recovery_key()
    r_salt = os.urandom(16).hex()
    users[name] = {
        "salt": salt,
        "hash": _password_hash(password, salt),
        "recovery_salt": r_salt,
        "recovery_hash": _password_hash(_norm_recovery_key(r_key), r_salt),
    }
    _LAST_RECOVERY_KEYS[name] = r_key
    data.setdefault("admin", next(iter(users)))
    _save_account_settings(data)
    move_activity(name)
    record("account_create", name, user=name)
    return ""


def check_account(name, password):
    import hmac
    rec = _account_settings().get("users", {}).get(name.strip().lower())
    hashed = _password_hash(password, rec["salt"] if rec else "00" * 16)
    return bool(rec) and hmac.compare_digest(hashed, rec["hash"])


@_locked
def reset_accounts():
    data = _account_settings()
    for user in data.get("users", {}):
        move_activity(user)
    for key in ("users", "owners", "admin"):
        data.pop(key, None)
    _save_account_settings(data)

__all__ = [k for k in list(globals()) if not k.startswith("__")]


def admin_user():
    data = _account_settings()
    return data.get("admin") or next(iter(data.get("users", {})), "")


def owner_of(key):
    """Sahibi kaydedilmemiş (eski) sistemler ve yedekler yöneticiye aittir."""
    return _account_settings().get("owners", {}).get(key) or admin_user()


@_locked
def set_owner(key, user):
    data = _account_settings()
    data.setdefault("owners", {})[key] = user
    _save_account_settings(data)


def my_vms(vms, user):
    return [v for v in vms if owner_of(get_vm_id(v)) == user]


def display_name(user):
    return _account_settings().get("users", {}).get(user, {}).get("display") or user


@_locked
def update_account(user, display, name, current, password):
    """(hata, yeni kullanıcı adı) döndürür."""
    import re
    en = get_lang() == "en"
    name = name.strip().lower() or user
    if (name != user or password) and not check_account(user, current):
        return ("Current password is wrong." if en else "Mevcut parola yanlış."), user
    data = _account_settings()
    users = data["users"]
    if name != user and (name in users or not re.fullmatch(r"[a-z0-9_.-]{3,32}", name)):
        return ("Username is taken or invalid." if en else "Kullanıcı adı alınmış ya da geçersiz."), user
    if password and password_error(password, name):
        return password_error(password, name), user
    data["admin"] = data.get("admin") or next(iter(users))
    rec = users.pop(user)
    rec["display"] = display.strip()[:40]
    if password:
        rec["salt"] = os.urandom(16).hex()
        rec["hash"] = _password_hash(password, rec["salt"])
    users[name] = rec
    if data["admin"] == user:
        data["admin"] = name
    data["owners"] = {k: name if v == user else v for k, v in data.get("owners", {}).items()}
    _save_account_settings(data)
    if name != user:
        move_activity(user, name)
    record("account_update", name, user=name)
    return "", name


def id_free(vm_id, user):
    """Kimlik bu hesapça kullanılabilir mi? Silinen sistemden kalan paylaşım/anlık görüntü
    dosyaları olduğu için sahibi kayıtlı bir kimlik başka hesaba verilmez."""
    owner = _account_settings().get("owners", {}).get(vm_id)
    if owner:
        return owner == user
    folders = (load_registry().get(vm_id) or find_vm_dir(vm_id),
               os.path.join(SHARED_ROOT, vm_id), os.path.join(SNAPSHOT_ROOT, vm_id))
    return user == admin_user() or not any(os.path.isdir(d) and os.listdir(d) for d in folders)


# ---------------- otomatik yedek (hesaba özel) ----------------
AUTO_MARK = "-oto-"


def get_auto_backup(user):
    saved = _account_settings().get("users", {}).get(user, {}).get("auto_backup") or {}
    return {"hours": int(saved.get("hours", 0)), "keep": int(saved.get("keep", 3))}


@_locked
def set_auto_backup(user, hours, keep):
    hours, keep = int(hours), int(keep)
    if not 0 <= hours <= 720 or not 1 <= keep <= 30:
        raise ValueError("Interval: 0-720 hours, keep: 1-30." if get_lang() == "en" else "Aralık: 0-720 saat, saklanan: 1-30.")
    data = _account_settings()
    data["users"][user]["auto_backup"] = {"hours": hours, "keep": keep}
    _save_account_settings(data)
    record("auto_backup_settings", f"{hours}h/{keep}", user=user)


def auto_backups(vm_id):
    """Bu sistemin otomatik yedekleri, eskiden yeniye. Elle alınanlar listeye girmez."""
    pattern = re.compile(re.escape(vm_id + AUTO_MARK) + r"\d{8}-\d{6}\.tar")
    names = os.listdir(BACKUP_ROOT) if os.path.isdir(BACKUP_ROOT) else []
    return [os.path.join(BACKUP_ROOT, n) for n in sorted(names) if pattern.fullmatch(n)]


def due_backups(docker, user):
    """Süresi gelmiş ve kapalı sistemler. Açık sistem bir sonraki denetimde yeniden ele alınır."""
    hours = get_auto_backup(user)["hours"]
    if not hours:
        return []
    due = []
    for vm in my_vms(get_installed_vms(*get_host_specs()), user):
        if vm.get("engine") == "docker-osx" or os.path.isfile(os.path.join(vm["path"], ".docker_osx")):
            continue
        old = auto_backups(get_vm_id(vm))
        if old and time.time() - os.path.getmtime(old[-1]) < hours * 3600:
            continue
        if vm_state(docker, vm) not in ("running", "paused", "restarting"):
            due.append(vm)
    return due


def run_auto_backups(docker, user, vms):
    keep, ok = get_auto_backup(user)["keep"], True
    os.makedirs(BACKUP_ROOT, exist_ok=True)
    for vm in vms:
        vm_id = get_vm_id(vm)
        try:
            if shutil.disk_usage(BACKUP_ROOT).free < vm["size_gb"] * 1.1 * 1024 ** 3:
                record("auto_backup", vm_id, "başarısız", user, "yetersiz disk alanı")
                ok = False
                continue
            name = f"{vm_id}{AUTO_MARK}{time.strftime('%Y%m%d-%H%M%S')}.tar"
            set_owner("backup:" + name, user)
            if not backup_vm(docker, vm, os.path.join(BACKUP_ROOT, name)):
                ok = False
                continue
            for old in auto_backups(vm_id)[:-keep]:  # yenisi alınmadan eskisi silinmez
                os.remove(old)
        except (OSError, tarfile.TarError) as e:
            record("auto_backup", vm_id, "hata", user, e)
            print(f"[!] {vm_id}: {e}")
            ok = False
    return ok


def instance_for(item, user):
    """Katalog sistemi başka hesaptaysa bu hesaba özel kimlikli bir kopya tanımı döndürür."""
    base = get_vm_id(item)
    vm_id, n = base, 0
    while True:
        probe = dict(item, id=vm_id)
        if id_free(vm_id, user):
            return probe if n else item
        n += 1
        vm_id = f"{base}_u_{user}" + (str(n) if n > 1 else "")


# --- Kurulum menüsü: aynı ürünün sürümleri tek başlıkta, en güncel olan üstte ---
# Yalnızca görünümü etkiler; katalog anahtarları ve sistem kimlikleri değişmez.
_WINDOWS_ORDER = ("Windows 11", "Windows 10", "Windows Server", "Windows 8 / 8.1", "Windows 7", "Windows Vista",
                  "Windows XP", "Windows 2000", "Windows ME", "Windows 98", "Windows 95", "Windows NT", "Windows 1.x - 3.x")
_IOS_ORDER = ("i2", "i1", "i3", "i4")


def _version_tuple(text):
    found = re.search(r"\d+(?:\.\d+)*", text)
    return tuple(int(n) for n in found.group().split(".")) if found else ()


def _menu_group(item):
    family, name = item["family"], item["name"]
    if family == "windows":
        if item.get("retro") == "dos":
            return "Windows 1.x - 3.x"
        if name.startswith("Windows 8"):
            return "Windows 8 / 8.1"
        return next((g for g in _WINDOWS_ORDER if name.startswith(g)), name)
    if family == "bsd":
        return next((g for g in ("FreeBSD", "OpenBSD", "NetBSD") if name.startswith(g)), name)
    if family == "android":
        return next((g for g in ("Bliss OS", "Android-x86") if name.startswith(g)), name)
    if family == "macos" and (item.get("retro") == "m68k" or (item.get("retro") == "ppc" and "OS X" not in name)):
        return "Mac OS Classic"
    return name


def _release_rank(group, label):
    """Büyük değer = daha güncel. Windows 10/11 sürüm adları yayın tarihine çevrilir."""
    if group in ("Windows 10", "Windows 11"):
        official = 0 if any(w in label for w in ("Tiny", "Ghost")) else 1
        half = re.search(r"(\d\d)H([12])", label)
        if half:
            return ((2000 + int(half[1])) * 100 + (10 if half[2] == "2" else 5), official)
        lts = re.search(r"LTS[BC] (\d{4})", label)
        if lts:
            return ({"2024": 202410, "2021": 202111, "2019": 201811, "2016": 201608, "2015": 201507}.get(lts[1], int(lts[1]) * 100), official)
        yymm = re.match(r"\d{4}", label)
        return (200000 + int(yymm[0]), official) if yymm else ()
    if group == "Windows Server":
        vt = _version_tuple(label)
        return (vt[0], 2 if "R2" in label else 1) if vt else ()
    return _version_tuple(label)


def _menu_entries(key, item, group):
    """Bir katalog kaydının menü satırları: (etiket, anahtar, alt sürüm, ayrıca başta mı)."""
    variants = variants_for(item)
    if not variants:
        label = re.sub(r" \((?:32-bit|64-bit|ARM64)\)", "", item["name"])
        for prefix in (group + " ", "Windows "):
            if label.startswith(prefix):
                label = label[len(prefix):]
                break
        if item.get("own_iso"):
            label += " (your own ISO)" if get_lang() == "en" else " (kendi ISO'nuz)"
        return [(label, key, "", False)]
    url = _item_iso_url(item)
    same = next((v for v in variants if v["key"] == "default"), None) or next((v for v in variants if url and v["url"] == url), None)
    rows = [(v["label"], key, "" if v is same else v["key"], False) for v in variants]
    if same is None:  # varsayılan kurulum listedeki hiçbir satırla aynı değil
        if item.get("retro"):  # otomatik indirme yok
            label = variants[0]["key"].rsplit(".", 1)[0] + (" (your own ISO)" if get_lang() == "en" else " (kendi ISO'nuz)")
        elif item["family"] == "macos":
            major = variants[0]["key"].rsplit(".", 1)[0]
            label = f"{major} ({'latest, downloaded automatically' if get_lang() == 'en' else 'en güncel, otomatik indirilir'})"
        else:
            label = "Default (latest)" if get_lang() == "en" else "Varsayılan (en güncel)"
        rows.insert(0, (label, key, "", True))
    return rows


def menu_tree(pairs):
    """(anahtar, tanım) çiftlerinden [{family, arch, name, entries}] listesi; her düzeyde en güncel üstte."""
    groups = {}
    for key, item in pairs:
        name = _menu_group(item)
        spot = (item["family"], get_vm_arch(item), name)
        group = groups.setdefault(spot, {"family": spot[0], "arch": spot[1], "name": name, "items": [], "rows": []})
        group["items"].append(item)
        group["rows"] += _menu_entries(key, item, name)
    tree = list(groups.values())  # Linux ve diğerleri katalog sırasını korur
    for group in tree:
        rows = sorted(group["rows"], key=lambda r: (r[3], _release_rank(group["name"], r[0])), reverse=True)
        group["entries"] = [{"label": r[0], "key": r[1], "variant": r[2]} for r in rows]
        items = group.pop("items")
        if len(group.pop("rows")) == 1:
            group["name"] = items[0]["name"]

    def order(group):
        family, name, first = group["family"], group["name"], group["entries"][0]["key"]
        if family == "windows":
            base = _menu_group(OS_CATALOG[first])
            return _WINDOWS_ORDER.index(base) if base in _WINDOWS_ORDER else len(_WINDOWS_ORDER)
        if family == "macos":
            version = () if name == "Mac OS Classic" else _version_tuple(name.rsplit("(", 1)[-1])
            return tuple(-n for n in version) if version else (0,)
        if family == "ios":
            return _IOS_ORDER.index(first) if first in _IOS_ORDER else len(_IOS_ORDER)
        return 0

    by_family = {}
    for group in tree:
        by_family.setdefault(group["family"], []).append(group)
    return [g for members in by_family.values() for g in sorted(members, key=order)]


__all__ = [k for k in list(globals()) if not k.startswith("__")]
