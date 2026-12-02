VPS BAĞLANTI VE GÜVENLİK BİLGİLERİ
====================================
Oluşturulma tarihi: 2026-10-28
Son güncelleme: 2026-10-28 (SSH port 22'ye geri alındı — Hostinger cloud firewall 2222'yi engelliyor)
VPS IP: 187.126.16.113
Hostname: srv2097541
İşletim sistemi: Ubuntu 24.04 (Noble)

SSH BAĞLANTI BİLGİLERİ
-----------------------
SSH port: 22 (varsayılan) — NOT: 2222 denendi ama Hostinger cloud firewall engelledi, port 22'ye geri dönüldü
Kullanıcı: deploy
Kimlik doğrulama: SSH anahtarı (key-based)
SSH anahtarı konumu (Hermes konteyneri): /opt/data/.ssh/id_ed25519
Bağlantı komutu:
  ssh -p 22 -i /opt/data/.ssh/id_ed25519 deploy@187.126.16.113

Sudo: Passwordless (NOPASSWD) — deploy kullanıcısı sudo ile root yetkisi alabiliyor

GÜVENLİK AYARLARI
-------------------
Root SSH login: Kapalı (PermitRootLogin no)
Password authentication: Kapalı (PasswordAuthentication no) — tüm config dosyalarında tutarlı
Firewall (ufw): Aktif
  - Açık portlar: 80/tcp (HTTP), 443/tcp (HTTPS), 22/tcp (SSH)
  - Kapalı portlar: 2222/tcp (Hostinger cloud firewall engelliyor)
Fail2ban: Aktif (SSH jail, port 22, maxretry=5, bantime=3600s)
Otomatik güncellemeler: Aktif (unattended-upgrades)

YEDEK ERİŞİM
------------
VPS sağlayıcısının web konsolu her zaman root erişimi sağlar (Hostinger paneli).
Yedek dosyalar:
  - /etc/ssh/sshd_config.bak (SSH config yedeği)
  - /etc/ssh/sshd_config.portbackup (port değişikliği yedeği)

SSH ANAHTARI (Public Key)
-------------------------
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAILZdnztQxUaFI6Mk8IAee3eorJtUDrcD8fiSLw7glI24 hermes@container

ÖNEMLİ NOTLAR
--------------
- SSH port 2222 denendi ama Hostinger cloud firewall engelledi, port 22'ye geri dönüldü
- Root şifresi Hostinger panelinden sıfırlandı (yeni şifre belirlendi)
- Root SSH login kapalı — sadece deploy kullanıcısı ile key-based erişim
- deploy kullanıcısı sudo grubunda, passwordless sudo yapılandırılmış
- Web konsol (Hostinger paneli) her zaman yedek erişim sağlar
- SSH bağlantısı koparsa: Hostinger paneli → VPS → Console ile root erişimi
- Bu dosya şifre veya gizli bilgi içermez
