"""ZeroVM çekirdek modülü: ortak sabitler, katalog ve sanal makine yönetimi."""
import ctypes
import getpass
import http.client
import hashlib
import json
import os
import platform
import re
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
import urllib.request
import webbrowser

OS_CATALOG = {
    # macOS Sürümleri
    "m1": {"family": "macos", "name": "macOS Sequoia (15)", "version": "15", "image": "dockurr/macos:latest", "default_disk": 64},
    "m2": {"family": "macos", "name": "macOS Sonoma (14)", "version": "14", "image": "dockurr/macos:latest", "default_disk": 64},
    "m3": {"family": "macos", "name": "macOS Ventura (13)", "version": "13", "image": "dockurr/macos:latest", "default_disk": 64},
    "m4": {"family": "macos", "name": "macOS Monterey (12)", "version": "12", "image": "dockurr/macos:latest", "default_disk": 64},
    "m5": {"family": "macos", "name": "macOS Big Sur (11)", "version": "11", "image": "dockurr/macos:latest", "default_disk": 64},
    "m6": {"family": "macos", "name": "macOS Tahoe (26)", "version": "26", "image": "dockurr/macos:latest", "default_disk": 64, "hint": "Deneysel: sanal makinede çok yavaş çalışabilir"},
    "m7": {"family": "macos", "name": "macOS Catalina (10.15)", "version": "catalina", "image": "sickcodes/docker-osx:latest", "default_disk": 64,
           "engine": "docker-osx", "hint": "Deneysel: parolasız, yalnızca localhost"},
    "m8": {"family": "macos", "name": "macOS Mojave (10.14)", "version": "mojave", "image": "sickcodes/docker-osx:latest", "default_disk": 64,
           "engine": "docker-osx", "hint": "Deneysel: parolasız, yalnızca localhost"},
    "m9": {"family": "macos", "name": "macOS High Sierra (10.13)", "version": "high-sierra", "image": "sickcodes/docker-osx:latest", "default_disk": 64,
           "engine": "docker-osx", "hint": "Deneysel: parolasız, yalnızca localhost"},
    # Windows Sürümleri
    "w1": {"family": "windows", "name": "Windows 11 Pro", "version": "11", "image": "dockurr/windows:latest", "default_disk": 64},
    "w2": {"family": "windows", "name": "Windows 10 Pro", "version": "10", "image": "dockurr/windows:latest", "default_disk": 64},
    "w3": {"family": "windows", "name": "Windows 10 LTSC", "version": "10l", "image": "dockurr/windows:latest", "default_disk": 40},
    "w4": {"family": "windows", "name": "Windows 8.1 Pro", "version": "8", "image": "dockurr/windows:latest", "default_disk": 40},
    "w5": {"family": "windows", "name": "Windows 7 Ultimate", "version": "7u", "image": "dockurr/windows:latest", "default_disk": 32, "disk_type": "ide", "boot_mode": "windows_legacy"},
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
    # Linux Dağıtımları (qemux/qemu tam listesi)
    "l1": {"family": "linux", "name": "Ubuntu Desktop", "version": "ubuntu", "image": "qemux/qemu:latest", "default_disk": 32},
    "l2": {"family": "linux", "name": "Ubuntu Server", "version": "ubuntus", "image": "qemux/qemu:latest", "default_disk": 24},
    "l3": {"family": "linux", "name": "Kubuntu", "version": "kubuntu", "image": "qemux/qemu:latest", "default_disk": 32},
    "l4": {"family": "linux", "name": "Xubuntu", "version": "xubuntu", "image": "qemux/qemu:latest", "default_disk": 32},
    "l5": {"family": "linux", "name": "Linux Mint", "version": "mint", "image": "qemux/qemu:latest", "default_disk": 32},
    "l6": {"family": "linux", "name": "Zorin OS", "version": "zorin", "image": "qemux/qemu:latest", "default_disk": 32},
    "l7": {"family": "linux", "name": "Debian", "version": "debian", "image": "qemux/qemu:latest", "default_disk": 32},
    "l8": {"family": "linux", "name": "Fedora", "version": "fedora", "image": "qemux/qemu:latest", "default_disk": 32},
    "l9": {"family": "linux", "name": "Arch Linux", "version": "arch", "image": "qemux/qemu:latest", "default_disk": 32, "hint": "Kullanıcı: arch | Şifre: arch"},
    "l10": {"family": "linux", "name": "CachyOS", "version": "cachy", "image": "qemux/qemu:latest", "default_disk": 32},
    "l11": {"family": "linux", "name": "Manjaro", "version": "manjaro", "image": "qemux/qemu:latest", "default_disk": 32},
    "l12": {"family": "linux", "name": "Gentoo", "version": "gentoo", "image": "qemux/qemu:latest", "default_disk": 40},
    "l13": {"family": "linux", "name": "NixOS", "version": "nixos", "image": "qemux/qemu:latest", "default_disk": 32},
    "l14": {"family": "linux", "name": "Kali Linux", "version": "kali", "image": "qemux/qemu:latest", "default_disk": 40},
    "l15": {"family": "linux", "name": "Tails", "version": "tails", "image": "qemux/qemu:latest", "default_disk": 16},
    "l16": {"family": "linux", "name": "OpenSUSE", "version": "suse", "image": "qemux/qemu:latest", "default_disk": 32},
    "l17": {"family": "linux", "name": "MX Linux", "version": "mx", "image": "qemux/qemu:latest", "default_disk": 24},
    "l18": {"family": "linux", "name": "AlmaLinux", "version": "alma", "image": "qemux/qemu:latest", "default_disk": 24},
    "l19": {"family": "linux", "name": "Rocky Linux", "version": "rocky", "image": "qemux/qemu:latest", "default_disk": 24},
    "l20": {"family": "linux", "name": "CentOS", "version": "centos", "image": "qemux/qemu:latest", "default_disk": 32},
    "l21": {"family": "linux", "name": "Slackware", "version": "slack", "image": "qemux/qemu:latest", "default_disk": 32},
    "l22": {"family": "linux", "name": "Alpine Linux", "version": "alpine", "image": "qemux/qemu:latest", "default_disk": 12, "hint": "Kullanıcı: root (Şifre yok)"},
    "l23": {"family": "linux", "name": "ZimaOS", "version": "zima", "image": "qemux/qemu:latest", "default_disk": 20},
    # Linux ARM64 Dağıtımları (qemux/qemu-arm)
    "la1": {"family": "linux", "arch": "arm64", "id_slug": "ubuntu_arm64", "name": "Ubuntu Desktop (ARM64)", "version": "ubuntu", "image": "qemux/qemu-arm:latest", "default_disk": 32},
    "la2": {"family": "linux", "arch": "arm64", "id_slug": "ubuntus_arm64", "name": "Ubuntu Server (ARM64)", "version": "ubuntus", "image": "qemux/qemu-arm:latest", "default_disk": 24},
    "la3": {"family": "linux", "arch": "arm64", "id_slug": "debian_arm64", "name": "Debian (ARM64)", "version": "debian", "image": "qemux/qemu-arm:latest", "default_disk": 32},
    "la4": {"family": "linux", "arch": "arm64", "id_slug": "fedora_arm64", "name": "Fedora (ARM64)", "version": "fedora", "image": "qemux/qemu-arm:latest", "default_disk": 32},
    "la5": {"family": "linux", "arch": "arm64", "id_slug": "arch_arm64", "name": "Arch Linux (ARM64)", "version": "arch", "image": "qemux/qemu-arm:latest", "default_disk": 32, "hint": "Kullanıcı: arch | Şifre: arch"},
    "la6": {"family": "linux", "arch": "arm64", "id_slug": "kali_arm64", "name": "Kali Linux (ARM64)", "version": "kali", "image": "qemux/qemu-arm:latest", "default_disk": 40},
    "la7": {"family": "linux", "arch": "arm64", "id_slug": "suse_arm64", "name": "OpenSUSE (ARM64)", "version": "suse", "image": "qemux/qemu-arm:latest", "default_disk": 32},
    "la8": {"family": "linux", "arch": "arm64", "id_slug": "alma_arm64", "name": "AlmaLinux (ARM64)", "version": "alma", "image": "qemux/qemu-arm:latest", "default_disk": 24},
    "la9": {"family": "linux", "arch": "arm64", "id_slug": "rocky_arm64", "name": "Rocky Linux (ARM64)", "version": "rocky", "image": "qemux/qemu-arm:latest", "default_disk": 24},
    "la10": {"family": "linux", "arch": "arm64", "id_slug": "alpine_arm64", "name": "Alpine Linux (ARM64)", "version": "alpine", "image": "qemux/qemu-arm:latest", "default_disk": 12, "hint": "Kullanıcı: root (Şifre yok)"},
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
             "image": "dockurr/windows:latest", "default_disk": 32, "disk_type": "ide", "boot_mode": "windows_legacy"},
    "x32_win2003": {"family": "windows", "arch": "i386", "id_slug": "windows2003_i386", "name": "Windows Server 2003 R2 (32-bit)",
             "version": "https://archive.org/download/en_win_srv_2003_r2_standard_with_sp2_cd1_X13-04790/en_win_srv_2003_r2_standard_with_sp2_cd1_X13-04790.iso",
             "image": "dockurr/windows:latest", "default_disk": 32, "max_ram": 2, "max_cpu": 2},
    "x32_winxp": {"family": "windows", "arch": "i386", "id_slug": "windowsxp_i386", "name": "Windows XP Professional (32-bit)", "version": "xp",
             "image": "dockurr/windows:latest", "default_disk": 32, "max_ram": 2, "max_cpu": 2},
    "x32_win2000": {"family": "windows", "arch": "i386", "id_slug": "windows2000_i386", "name": "Windows 2000 Professional (32-bit)", "version": "2k",
             "image": "dockurr/windows:latest", "default_disk": 16, "max_ram": 1, "max_cpu": 2},
    "x32_winme": {"family": "windows", "arch": "i386", "id_slug": "windowsme_i386", "name": "Windows ME (32-bit)", "version": "me",
             "image": "dockurr/windows:latest", "default_disk": 16, "max_ram": 1, "max_cpu": 1},
    "x32_win98": {"family": "windows", "arch": "i386", "id_slug": "windows98_i386", "name": "Windows 98 (32-bit)", "version": "98",
             "image": "dockurr/windows:latest", "default_disk": 16, "max_ram": 1, "max_cpu": 1},
    "x32_win95": {"family": "windows", "arch": "i386", "id_slug": "windows95_i386", "name": "Windows 95 (32-bit)", "version": "95",
             "image": "dockurr/windows:latest", "default_disk": 8, "max_ram": 1, "max_cpu": 1},
    # Diğer 32-bit Linux dağıtımları
    "x32_slack": {"family": "linux", "arch": "i386", "id_slug": "slack_i386", "name": "Slackware 15.0 (x86 32-bit)",
             "version": "https://mirrors.slackware.com/slackware/slackware-iso/slackware-15.0-iso/slackware-15.0-install-dvd.iso",
             "image": "qemux/qemu:latest", "default_disk": 32},
    "x32_antix": {"family": "linux", "arch": "i386", "id_slug": "antix_i386", "name": "antiX 23.2 (x86 32-bit)",
             "version": "https://downloads.sourceforge.net/project/antix-linux/Final/antiX-23.2/antiX-23.2_386-full.iso",
             "image": "qemux/qemu:latest", "default_disk": 16},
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
}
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


def run_stream(cmd, **kw):
    if STREAM_FN is not None:
        return STREAM_FN(cmd)
    return subprocess.run(cmd, **kw).returncode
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
    '[+] Web arayüzü / ekranı: {}': '[+] Web interface / screen: {}',
    '[+] Yerel ağdan erişim: http://{}:{} (parolasız!)': '[+] Access from the local network: http://{}:{} (no password!)',
    '[!] Bu konteyner web ekranı olmadan oluşturulmuş. Silmek için: docker rm -f {} (içindeki disk de silinir)': '[!] This container was created without a web screen. To remove it: docker rm -f {} (its disk is deleted too)',
    'Ekrana bağlanılıyor... İlk açılış birkaç dakika sürebilir.': 'Connecting to the screen... The first boot can take a few minutes.',
    '[+] Web ekranı: {}': '[+] Web screen: {}',
    '[i] Bu sistemin web ekranı yok. Bir VNC istemcisi (ör. TigerVNC) kurup 127.0.0.1:{} adresine bağlanın.': '[i] This system has no web screen. Install a VNC client (e.g. TigerVNC) and connect to 127.0.0.1:{}.',
    '[i] Sistem zaten çalışıyor. Açık terminal penceresine bakın.': '[i] The system is already running. Check the open terminal window.',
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


def get_docker_cmd():
    if platform.system().lower() in ("windows", "darwin") or is_admin():
        return ["docker"]
    try:
        groups = subprocess.check_output(["id", "-nG"], text=True).split()
        if "docker" in groups:
            return ["docker"]
    except Exception:
        pass
    return ["sudo", "docker"]


def is_android_host():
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
            subprocess.run([su, "-c", "chmod 666 /dev/kvm"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            return os.access("/dev/kvm", os.R_OK | os.W_OK) or (
                subprocess.run([su, "-c", "test -e /dev/kvm"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5).returncode == 0
            )
    return False


def get_os_info():
    system = platform.system().lower()
    distro = "unknown"
    if is_android_host():
        return "linux", "termux"
    if system == "linux" and os.path.exists("/etc/os-release"):
        with open("/etc/os-release", encoding="utf-8", errors="ignore") as f:
            content = f.read().lower()
            for d in ["gentoo", "nixos", "opensuse", "alpine", "ubuntu", "debian", "arch", "fedora"]:
                if d in content:
                    distro = d
                    break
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


def load_registry():
    with _REG_LOCK:
        return _load_registry()


def _load_registry():
    migrate_old_layout()
    reg = read_registry_file(REGISTRY_FILE) if os.path.exists(REGISTRY_FILE) else {}
    before = dict(reg)
    for item in OS_CATALOG.values():
        vm_id = get_vm_id(item)
        check_dir = os.path.join(DEFAULT_STORAGE_ROOT, vm_id)
        if vm_id not in reg and os.path.isdir(check_dir) and any(f != "config.json" for f in os.listdir(check_dir)):
            reg[vm_id] = check_dir
    if reg != before:  # değişmediyse yazma: kaldırdıktan sonra boş kayıt dosyası geri gelmesin
        save_registry(reg)
    return reg


def save_registry(reg):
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
    v_dir = custom_dir or get_vm_storage_dir(item) or os.path.join(DEFAULT_STORAGE_ROOT, vm_id)
    cfg_path = os.path.join(v_dir, "config.json")
    default_cfg = {
        "ram_gb": max(2 if item["family"] in ["linux", "bsd", "custom"] else 4, min(8, total_ram // 2)),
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


def save_vm_config(item, cfg):
    vm_id = get_vm_id(item)
    v_dir = cfg["storage_dir"]
    os.makedirs(v_dir, exist_ok=True)
    cfg["name"] = item["name"]
    cfg["family"] = item["family"]
    cfg["version"] = item["version"]
    cfg["image"] = item["image"]
    cfg["arch"] = get_vm_arch(item, cfg)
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
                    if saved.get("vga"):
                        entry["vga"] = saved["vga"]
                    installed.append(entry)
                except Exception:
                    pass
    return installed


def check_windows_kvm():
    try:
        res = subprocess.run(["wsl", "-d", "docker-desktop", "test", "-e", "/dev/kvm"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if res.returncode == 0:
            return True
        chk = subprocess.run(["wsl", "-l", "-q"], capture_output=True, text=True)
        if "docker-desktop" in (chk.stdout or "").replace("\x00", ""):
            return False
        res2 = subprocess.run(["wsl", "test", "-e", "/dev/kvm"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
    for v_dir in (get_vm_storage_dir(item), os.path.join(DEFAULT_STORAGE_ROOT, vm_id)):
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
        return "running"
    if is_ios_vm(vm):
        return ios_vm_state(vm)
    if is_wsl_qemu_vm(vm):
        return wsl_qemu_state(vm)
    if is_android_host():
        return "running" if _native_read_pid(vm, NATIVE_QEMU_PID) else ""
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


def _verify_downloaded_file(part, dest, expected_total=0, check_html=False):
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
    if low.endswith(".iso") and not is_valid_iso(part):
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


def _download_with_curl(url, dest, progress=False, headers=None, check_html=False, label=""):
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
    _verify_downloaded_file(part, dest, expected_total=0, check_html=check_html)
    os.replace(part, dest)
    return True


def _download_file(url, dest, progress=False, headers=None, check_html=False, label="", timeout=120, retries=3):
    bar = progress_state()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    last_err = None
    for attempt in range(retries):
        existing = os.path.getsize(part) if os.path.isfile(part) else 0
        req_headers = {"User-Agent": "ZeroVM"}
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
                    _verify_downloaded_file(part, dest, expected_total=0, check_html=check_html)
                    os.replace(part, dest)
                    return
                raise
            except Exception as e:
                if ("CERTIFICATE_VERIFY_FAILED" in str(e) or isinstance(e, ssl.SSLError)) and _download_with_curl(
                    url, dest, progress=progress, headers=headers, check_html=check_html, label=label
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
                with open(part, mode) as f:
                    if not progress:
                        while True:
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
                            chunk = r.read(1024 * 1024)
                            if not chunk:
                                break
                            f.write(chunk)
                            done += len(chunk)
                            done_mb = done // (1024 * 1024)
                            total_mb = total // (1024 * 1024)
                            pct = min(99, int(done * 100 / total)) if total > 0 else 0
                            bar.update({"active": True, "pct": pct, "done_mb": done_mb, "total_mb": total_mb})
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
            _verify_downloaded_file(part, dest, expected_total=expected_total, check_html=check_html)
            os.replace(part, dest)
            return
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
        if action in ("pause", "unpause"):
            print(tr('[i] Duraklatma/Devam Ettirme Termux QEMU için desteklenmiyor.'))
            return False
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
    print(f"[*] {vm['name']} {messages[action]}...")
    res = subprocess.run(docker + [action, get_container_name(vm)], capture_output=True, text=True)
    print(tr('[+] Tamam.') if res.returncode == 0 else f"[!] {res.stderr.strip()}")
    return res.returncode == 0


@logged("restart", 2)
def restart_vm(docker, kvm, vm):
    """Kapatıp yeniden oluşturur; değişen ayarlar da uygulanır."""
    if native_backend(vm, docker) == "native":
        native_power_action(vm, "stop")
        launch_native_vm(vm, vm["config"], "1")
        return
    state = vm_state(docker, vm)
    if state == "paused":
        power_action(docker, vm, "unpause")
    if state in ("running", "paused", "restarting") and not power_action(docker, vm, "stop"):
        return
    launch_container(kvm, vm, vm["config"], capture_errors=True)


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
            while not id_free(vm_id, user) or os.path.exists(os.path.join(DEFAULT_STORAGE_ROOT, vm_id)):
                n += 1
                vm_id = f"{source_id}_u_{user}{n}"
        target = os.path.join(DEFAULT_STORAGE_ROOT, vm_id)
        reg = load_registry()
        if os.path.exists(target) or os.path.exists(reg.get(vm_id, target)):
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
            os.rename(extracted, target)
    update_registry(vm_id, target)
    set_owner(vm_id, user)
    print(tr('[+] Geri yüklendi: {}').format(cfg.get('name', vm_id)))
    return True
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
    if is_android_host():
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
    if is_android_host():
        if not _native_read_pid(vm, NATIVE_QEMU_PID):
            print(tr('[!] Sistem çalışmıyor. Önce başlatın.'))
            return
        port = vm["config"]["web_port"]
        if native_websockify_path() and native_novnc_dir():
            lan_u = f"http://{get_lan_ip()}:{port}/vnc.html?autoconnect=1&resize=scale" if vm["config"].get("lan_access") else None
            open_url(f"http://127.0.0.1:{port}/vnc.html?autoconnect=1&resize=scale", lan_url=lan_u)
        else:
            print(tr('[i] VNC adresi: 127.0.0.1:{}').format(vm["config"].get("vnc_port", DEFAULT_VNC_PORT)))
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
    return re.sub(r"[^\w .-]", "_", name).strip(" .")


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
    new, old = path + ".yeni", path + ".eski"
    print(tr("[*] '{}' durumuna dönülüyor...").format(name))
    try:
        shutil.copytree(src, new)
        os.rename(path, old)
        os.rename(new, path)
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
    while os.path.exists(os.path.join(DEFAULT_STORAGE_ROOT, f"{get_vm_id(vm)}_klon{n}")) \
            or not id_free(f"{get_vm_id(vm)}_klon{n}", owner_of(get_vm_id(vm))):
        n += 1
    new_id = f"{get_vm_id(vm)}_klon{n}"
    target = os.path.join(DEFAULT_STORAGE_ROOT, new_id)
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
               "extra_ports", "shared", "lan_access", "qemu_args", *(key for key, _, _ in QEMU_HW_FIELDS)}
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
            if is_valid_iso(candidate, min_size=50 * 1024 * 1024):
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


def _native_clear_pids(vm):
    for fn in (NATIVE_QEMU_PID, NATIVE_WS_PID):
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
    for candidate in ("/usr/share/novnc", "/opt/homebrew/share/novnc",
                      "/usr/local/share/novnc", os.path.join(HOME_DIR, "novnc")):
        if os.path.isfile(os.path.join(candidate, "vnc.html")):
            return candidate
    return ""


def native_vm_state(vm):
    if sys.platform != "darwin" or vm.get("family") != "macos":
        return ""
    if _native_read_pid(vm, NATIVE_QEMU_PID):
        return "running"
    _native_clear_pids(vm)
    return ""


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
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            sock.connect(path)
            f = sock.makefile("rwb")
            f.readline()
            req = {"execute": "qmp_capabilities"}
            f.write((json.dumps(req) + "\n").encode())
            f.readline()
            req = {"execute": command}
            if args:
                req["arguments"] = args
            f.write((json.dumps(req) + "\n").encode())
            return json.loads(f.readline())
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def native_power_action(vm, action):
    if action == "pause":
        return _native_qmp(vm, "stop") is not None
    if action == "unpause":
        return _native_qmp(vm, "cont") is not None
    if action in ("stop", "kill"):
        if action == "stop":
            _native_qmp(vm, "system_powerdown")
            end = time.time() + 30
            while time.time() < end and _native_read_pid(vm, NATIVE_QEMU_PID):
                time.sleep(1)
        pid = _native_read_pid(vm, NATIVE_QEMU_PID)
        if pid:
            try:
                os.kill(pid, signal.SIGKILL if action == "kill" else signal.SIGTERM)
            except OSError:
                pass
            end = time.time() + 5
            while time.time() < end and _native_read_pid(vm, NATIVE_QEMU_PID):
                time.sleep(0.5)
        _native_clear_pids(vm)
        return True
    return False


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
    ws_log = open(os.path.join(storage, NATIVE_WS_LOG), "ab")
    ws = native_websockify_path()
    novnc = native_novnc_dir()
    web_url = None
    ws_bind = f"0.0.0.0:{cfg['web_port']}" if cfg.get("lan_access") else f"127.0.0.1:{cfg['web_port']}"
    if ws and novnc:
        proc = subprocess.Popen([ws, "--web", novnc, ws_bind,
                                f"127.0.0.1:{cfg['vnc_port']}"],
                               stdout=ws_log, stderr=ws_log, start_new_session=True)
        try:
            with open(os.path.join(storage, NATIVE_WS_PID), "w", encoding="utf-8") as f:
                f.write(str(proc.pid))
        except OSError:
            pass
        web_url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
    else:
        print(tr('[i] noVNC/websockify yok; yerel VNC (Screen Sharing) kullanılacak.'))
        print(tr('    Kurulum: brew install novnc websockify'))

    qemu_args = _rewrite_native_args(args, cfg, item, storage, get_shared_dir(item), cfg["vnc_port"])
    log = open(os.path.join(storage, NATIVE_LOG), "wb")
    try:
        proc = subprocess.Popen([native_qemu_path(), *qemu_args], stdout=log, stderr=log,
                                start_new_session=True)
    except OSError as e:
        print(tr('[!] QEMU başlatılamadı: {}').format(e))
        log.close(); ws_log.close()
        _native_clear_pids(item)
        return False
    if not _wait_for_port(cfg["vnc_port"], timeout=25):
        print(tr('[!] QEMU VNC kapamadı. Son log satırları:'))
        native_logs(item, 40)
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        _native_clear_pids(item)
        log.close(); ws_log.close()
        return False

    ready = False
    if web_url:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        end = time.time() + 20
        while time.time() < end:
            try:
                opener.open(web_url, timeout=2).close()
                ready = True
                break
            except Exception:
                time.sleep(0.5)
    if not ready:
        ready = _wait_for_port(cfg["vnc_port"], timeout=3)
    if not ready:
        print(tr('[!] Sanal makine hazır olamadı. Log: {}').format(os.path.join(storage, NATIVE_LOG)))
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        _native_clear_pids(item)
        log.close(); ws_log.close()
        return False

    print(tr('\n[+] {} HVF ile başlatıldı (PID {}).').format(item["name"], _native_read_pid(item, NATIVE_QEMU_PID) or proc.pid))
    if conn_choice == "2":
        if open_local_vnc(cfg["vnc_port"], item["name"]):
            return True
    if web_url:
        print(tr('  Web: {}').format(web_url))
        open_url(web_url)
    else:
        subprocess.Popen(["open", f"vnc://127.0.0.1:{cfg['vnc_port']}"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def ensure_url_boot_iso(item, storage_dir):
    url = item.get("version") or ""
    if not url.startswith(("http://", "https://")) or item.get("family") == "android":
        return None
    low_url = url.split("?", 1)[0].lower()
    if not low_url.endswith(".iso"):
        return None
    for name in ("boot.iso", "custom.iso"):
        cand = os.path.join(storage_dir, name)
        if is_valid_iso(cand):
            return cand
    if has_installed_disk(storage_dir):
        return None
    dest = os.path.join(storage_dir, "boot.iso")
    print(tr('[*] {} ISO indiriliyor: {}').format(item['name'], url))
    try:
        _download_file(url, dest, progress=True, check_html=True, label=item["name"], timeout=30)
        return dest
    except Exception as e:
        print(tr('[!] İndirme başarısız ({}): {}').format(url, e))
        return None


def _container_fp(cfg, item, use_kvm, bind_host, iso_path):
    return json.dumps({
        "image": item.get("image"), "ram": cfg.get("ram_gb"), "cpu": cfg.get("cpu_cores"),
        "disk": cfg.get("disk_gb"), "web": cfg.get("web_port"),
        "rdp": cfg.get("rdp_port"), "vnc": cfg.get("vnc_port"),
        "extra": cfg.get("extra_ports", ""), "shared": cfg.get("shared", True),
        "kvm": bool(use_kvm), "bind": bind_host, "iso": iso_path or "",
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


def launch_termux_qemu_vm(item, cfg, conn_choice="1"):
    """Android (Termux) host üzerinde Docker olmadan doğrudan QEMU ile sanal makine başlatır."""
    storage_dir = cfg["storage_dir"]
    os.makedirs(storage_dir, exist_ok=True)
    vm_arch = get_vm_arch(item, cfg)
    host_arch = get_host_arch()
    qbin = "qemu-system-aarch64" if vm_arch == "arm64" else ("qemu-system-arm" if vm_arch == "arm32" else ("qemu-system-i386" if vm_arch == "i386" else "qemu-system-x86_64"))
    qemu = shutil.which(qbin) or (shutil.which("qemu-system-x86_64") if vm_arch == "i386" else "")
    if not qemu:
        print(tr('[!] {} bulunamadı. Termux için: pkg install qemu-system-x86-64-headless qemu-system-aarch64-headless qemu-utils').format(qbin))
        return False

    if _native_read_pid({"path": storage_dir, "config": cfg}, NATIVE_QEMU_PID):
        print(tr('\n[i] {} zaten çalışıyor, yalnızca bağlanılacak. Yeni ayarlar, durdurup tekrar başlatınca geçerli olur.').format(item['name']))
        open_web(None, {"path": storage_dir, "config": cfg, "family": item["family"], "name": item["name"]})
        return True

    taken = set()
    cfg.setdefault("vnc_port", DEFAULT_VNC_PORT + 1)
    for key in ("web_port", "vnc_port"):
        port = free_port(local_port_start(key, cfg[key]), taken)
        cfg[key] = port
        taken.add(port)
    save_vm_config(item, cfg)

    iso_path = None
    if item["family"] == "android":
        iso_path = ensure_android_iso(item, storage_dir)
    elif str(item.get("version", "")).startswith(("http://", "https://")):
        iso_path = ensure_url_boot_iso(item, storage_dir)

    disk_path = os.path.join(storage_dir, "data.qcow2")
    if not os.path.isfile(disk_path):
        qimg = shutil.which("qemu-img")
        if qimg:
            subprocess.run([qimg, "create", "-f", "qcow2", disk_path, f"{cfg.get('disk_gb', 16)}G"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    use_kvm = check_android_kvm() and arch_native(vm_arch, host_arch)
    lan = bool(cfg.get("lan_access"))
    bind_host = "0.0.0.0" if lan else "127.0.0.1"
    vnc_disp = max(0, int(cfg["vnc_port"]) - 5900)
    threads = max(1, int(cfg.get("cpu_cores", 2)))
    machine = cfg.get("machine_type") or ("virt" if vm_arch in ("arm64", "arm32") else "q35")
    cpu_type = cfg.get("cpu_type") or ("host" if use_kvm else ("cortex-a57" if vm_arch == "arm64" else "max"))
    accel = "kvm" if use_kvm else "tcg,thread=multi"

    cmd = [
        qemu, "-accel", accel, "-machine", machine, "-cpu", cpu_type,
        "-smp", str(threads), "-m", f"{int(cfg.get('ram_gb', 2))}G",
        "-drive", f"file={disk_path},if=virtio,format=qcow2",
        "-netdev", "user,id=net0", "-device", "virtio-net-pci,netdev=net0",
        "-vnc", f"127.0.0.1:{vnc_disp}",
        "-pidfile", os.path.join(storage_dir, NATIVE_QEMU_PID),
    ]
    if iso_path and os.path.isfile(iso_path):
        cmd.extend(["-cdrom", iso_path, "-boot", "d"])
    extra_args = (cfg.get("qemu_args") or "").strip()
    if extra_args:
        cmd.extend(shlex.split(extra_args))

    _native_clear_pids({"path": storage_dir})
    ws = native_websockify_path()
    novnc = native_novnc_dir()
    if ws and novnc:
        ws_log = open(os.path.join(storage_dir, NATIVE_WS_LOG), "ab")
        ws_bind = f"{bind_host}:{cfg['web_port']}"
        ws_proc = subprocess.Popen([ws, "--web", novnc, ws_bind, f"127.0.0.1:{cfg['vnc_port']}"],
                                   stdout=ws_log, stderr=ws_log, start_new_session=True)
        try:
            with open(os.path.join(storage_dir, NATIVE_WS_PID), "w", encoding="utf-8") as f:
                f.write(str(ws_proc.pid))
        except OSError:
            pass

    log = open(os.path.join(storage_dir, NATIVE_LOG), "wb")
    if use_kvm and not os.access("/dev/kvm", os.R_OK | os.W_OK) and has_android_root():
        cmd = ["su", "-c", shlex.join(cmd)]
    subprocess.Popen(cmd, stdout=log, stderr=log, start_new_session=True)
    speed_note = tr('KVM (Root Hızlandırma)') if use_kvm else tr('TCG (Çok Çekirdek)')
    print(tr('[+] {} Termux QEMU ile başlatıldı ({}).').format(item['name'], speed_note))
    print(f"    VNC: 127.0.0.1:{cfg['vnc_port']}")
    if lan:
        print(tr('[!] LAN web ekranı parolasızdır; yalnızca güvendiğiniz ağda kullanın.') if ws and novnc
              else tr('[!] websockify/noVNC yok: LAN erişimi açılamadı, VNC yalnızca localhost.'))
    if ws and novnc:
        url = f"http://127.0.0.1:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale"
        lan_u = f"http://{get_lan_ip()}:{cfg['web_port']}/vnc.html?autoconnect=1&resize=scale" if lan else None
        open_url(url, lan_url=lan_u)
    return True


@logged("start", 1)
def launch_container(kvm_enabled, item, cfg, conn_choice="1", capture_errors=False):
    if backup_running(item):
        print("[!] A backup of this system is in progress." if get_lang() == "en" else "[!] Bu sistemin yedeği alınıyor.")
        return False
    if item.get("engine") == "docker-osx":
        launch_docker_osx(kvm_enabled, item, cfg, conn_choice)
        return
    if is_arm32(item):
        launch_arm32_vm(item, cfg)
        return
    if is_ios_vm(item):
        launch_ios_vm(item, cfg, safe_mode=(conn_choice == "2"))
        return
    if is_wsl_qemu_vm(item):
        launch_wsl_qemu_vm(item, cfg, conn_choice=conn_choice)
        return
    if is_android_host():
        launch_termux_qemu_vm(item, cfg, conn_choice=conn_choice)
        return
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
    if vga:
        run_cmd.extend(["-e", f"VGA={vga}"])
    extra_qemu_args = build_docker_qemu_args(cfg, item)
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
        "custom": tr('Özel ISO')
    }
    return labels.get(family, family.upper())


def _unlock_and_retry(func, path, _exc):
    try:
        os.chmod(path, 0o700)
        func(path)
    except OSError:
        pass


def remove_tree(path, docker=None):
    """Dosya veya klasörü tamamen siler.

    Docker'ın root olarak oluşturduğu dosyalar normal kullanıcıyla silinemez; bu durumda
    (Docker açıksa) silme işi geçici bir konteynerde root olarak yapılır."""
    if not os.path.lexists(path):
        return True
    if os.path.islink(path) or os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass
        return not os.path.lexists(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_unlock_and_retry)
    else:
        shutil.rmtree(path, onerror=_unlock_and_retry)
    if os.path.lexists(path) and docker:
        parent, name = os.path.split(os.path.abspath(path))
        for image in KNOWN_IMAGES:
            subprocess.run(docker + ["run", "--rm", "--pull", "never", "--entrypoint", "rm",
                                     "-v", f"{parent}:/zerovm_parent", image, "-rf", f"/zerovm_parent/{name}"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if not os.path.lexists(path):
                break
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
    r"(qemu|ws|wsl|vm)\.pid|\.backup\.lock|(qemu|ws)\.log|qemu\.err\.log|serial\.log|qmp\.sock|native\.args\.json|"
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
    if is_arm32(vm) or is_ios_vm(vm) or is_wsl_qemu_vm(vm) or is_android_host() or native_vm_state(vm) == "running":
        if vm_state(docker, vm) == "running":
            power_action(docker, vm, "kill")
        _native_clear_pids(vm)
        removed = remove_vm_files(vm)
        remove_tree(os.path.join(SNAPSHOT_ROOT, get_vm_id(vm)), None)
        if not removed:
            print(tr('[!] Silinemedi: {}').format(vm['path']))
            return False
        update_registry(get_vm_id(vm))
        return True
    subprocess.run(docker + ["rm", "-f", get_container_name(vm)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    online = docker if docker_usable(docker) else None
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
    script = (
        "if command -v systemctl >/dev/null 2>&1; then "
        "systemctl disable --now zerovm-web.service 2>/dev/null || true; "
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


def uninstall_all(docker, installed, interactive=False):
    """ZeroVM klasöründeki her şeyi, konteynerleri ve imajları siler. Docker kapalıysa dosyalar yine silinir."""
    for vm in installed:
        if (is_arm32(vm) or is_ios_vm(vm) or is_wsl_qemu_vm(vm) or is_android_host() or native_vm_state(vm) == "running") and vm_state(docker, vm) == "running":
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
                 os.path.join(HOME_DIR, "activity")]
    for root in roots + [o for o, _ in OLD_DIRS]:
        if os.path.lexists(root):
            print(tr('[*] Siliniyor: {}').format(root))
            if not remove_tree(root, online):
                failed.append(root)
    leftovers = [REGISTRY_FILE, ENV_READY_FLAG, WELCOME_DONE_FLAG, SETTINGS_FILE, _HOME_PTR] + [o for o, _ in OLD_FILES]
    leftovers += [os.path.join(HOME_DIR, n) for n in ("web-cert.pem", "web-key.pem")]
    if os.path.isdir(HOME_DIR):
        leftovers += [os.path.join(HOME_DIR, n) for n in os.listdir(HOME_DIR) if n.startswith("registry.json.")]
    for path in leftovers:
        remove_tree(path)
    try:
        os.rmdir(HOME_DIR)
    except FileNotFoundError:
        pass
    except OSError:
        print(tr("[i] {} içinde ZeroVM'e ait olmayan dosyalar var; klasör korundu.").format(HOME_DIR))

    if online:
        subprocess.run(docker + ["rmi", "-f", *KNOWN_IMAGES], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if platform.system().lower() == "windows":
        subprocess.run(["cmdkey", "/delete:TERMSRV/127.0.0.1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if failed:
        print(tr('\n[!] Şunlar silinemedi (başka bir program kullanıyor veya izin yok):'))
        for path in failed:
            print(f"    {path}")
        print(tr("    Docker'ı açıp tekrar deneyin ya da klasörleri elle silin."))
    else:
        print(tr('\n[+] ZeroVM ve kurulan tüm sistemler, dosyalar ve yedekler bilgisayarınızdan tamamen kaldırıldı!'))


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
    try:
        res = subprocess.run(["wsl", "--status"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        if res.returncode == 0:
            return True
        res2 = subprocess.run(["wsl", "-l", "-q"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        return res2.returncode == 0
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
        kvm_ok = bool(check_windows_kvm())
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
    _ensure_docker_in_path()
    if os.name == "nt":
        wsl_ok = _wsl_ready()
        distro, qemu_ok = "", False
        if wsl_ok:
            try:
                res = subprocess.run(["wsl", "-l", "-q"], capture_output=True, text=True, timeout=5)
                raw = (res.stdout or "").replace("\x00", "")
                for d in [l.strip() for l in raw.splitlines() if l.strip() and "docker-desktop" not in l.lower()]:
                    chk = subprocess.run(
                        ["wsl", "-d", d, "-u", "root", "--", "bash", "-c",
                         "test -e /dev/kvm && echo KVM_OK; command -v qemu-system-x86_64 >/dev/null && command -v qemu-img >/dev/null && command -v websockify >/dev/null && test -d /usr/share/novnc && echo QEMU_OK"],
                        capture_output=True, text=True, timeout=8
                    )
                    out = chk.stdout or ""
                    if "KVM_OK" in out:
                        distro = d
                        qemu_ok = "QEMU_OK" in out
                        break
            except Exception:
                pass
        wslconfig_ok = os.path.exists(os.path.expandvars(r"%UserProfile%\.wslconfig"))
        return [
            {"id": "wsl", "name": "WSL2", "ok": wsl_ok},
            {"id": "wslconfig", "name": ".wslconfig (Nested Virtualization)", "ok": wslconfig_ok},
            {"id": "wsl_ubuntu", "name": "WSL2 Ubuntu-22.04 (KVM)", "ok": bool(distro)},
            {"id": "wsl_qemu", "name": "WSL2 QEMU + OVMF + noVNC", "ok": qemu_ok},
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
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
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
    issues = password_issues(password, name)
    if not issues:
        return ""
    return ("Weak password. Needed: " if get_lang() == "en" else "Parola zayıf. Gerekli: ") + ", ".join(issues) + "."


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
    users[name] = {"salt": salt, "hash": _password_hash(password, salt)}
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
    folders = (load_registry().get(vm_id) or os.path.join(DEFAULT_STORAGE_ROOT, vm_id),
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


__all__ = [k for k in list(globals()) if not k.startswith("__")]
