---
name: vps-ssh-hardening
description: "Use when hardening VPS SSH: user, keys, sudo, disable root, firewall, fail2ban, port change."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [vps, ssh, security, hardening, sudo]
---

# VPS SSH Security Hardening

## When to Use

Use when the user wants to secure VPS SSH access: create a dedicated user, set up key-based auth, configure passwordless sudo, disable root login. Also use when the user asks about VPS security, SSH hardening, or server access management.

Procedure for hardening SSH access on a VPS: dedicated user, key-based auth, passwordless sudo, disable root login. Always test each step before proceeding.

## Standing rules

1. **Never lose access.** Keep the root session open until the new user + key + sudo are verified working. Never close the working session before confirming the new one.
2. **Test before committing.** Every configuration change must be verified (connection test, syntax check) before moving to the next step.
3. **Backup first.** Always back up config files (`cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak`) before editing.
4. **No secrets in chat.** Passwords and keys are never pasted in chat. Keys are generated in the container, public key is shared, private key stays in the container.
5. **Step-by-step with confirmation.** For users unfamiliar with VPS administration, present the plan, get approval, execute one step at a time, report results.
6. **Yedek erişim:** VPS sağlayıcısının web konsolu her zaman root erişimi sağlar — SSH bozulsa bile oradan düzeltilir.

## Procedure

### 1. Generate SSH key pair (in Hermes container)

```bash
mkdir -p /opt/data/.ssh && chmod 700 /opt/data/.ssh
ssh-keygen -t ed25519 -f /opt/data/.ssh/id_ed25519 -N "" -C "hermes@container"
chmod 600 /opt/data/.ssh/id_ed25519
```

Share the public key (`cat /opt/data/.ssh/id_ed25519.pub`) with the user.

**SSH key location:** Private key at `/opt/data/.ssh/id_ed25519` (container only, never share). Public key at `/opt/data/.ssh/id_ed25519.pub`.

**Connection command format:** `ssh -p PORT -i /opt/data/.ssh/id_ed25519 deploy@VPS_IP` — always include `-p` (port may not be 22) and `-i` (key path).

### 2. Add public key to VPS

On VPS (as root):
```bash
mkdir -p /root/.ssh && chmod 700 /root/.ssh
echo 'PUBLIC_KEY_HERE' >> /root/.ssh/authorized_keys
chmod 600 /root/.ssh/authorized_keys
```

Test connection from container:
```bash
ssh -i /opt/data/.ssh/id_ed25519 -o StrictHostKeyChecking=no root@VPS_IP whoami
```

### 3. Create dedicated user

On VPS (as root):
```bash
useradd -m -s /bin/bash deploy
mkdir -p /home/deploy/.ssh && chmod 700 /home/deploy/.ssh
echo 'PUBLIC_KEY_HERE' >> /home/deploy/.ssh/authorized_keys
chmod 600 /home/deploy/.ssh/authorized_keys
chown -R deploy:deploy /home/deploy/.ssh
usermod -aG sudo deploy
```

### 4. Configure passwordless sudo

On VPS (as root):
```bash
echo 'deploy ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/deploy
chmod 440 /etc/sudoers.d/deploy
visudo -c  # syntax check
```

### 5. Test deploy SSH + sudo (from container)

```bash
ssh -i /opt/data/.ssh/id_ed25519 -o StrictHostKeyChecking=no deploy@VPS_IP "sudo whoami && sudo hostname"
```

Must return `root` and hostname. If this fails, do NOT proceed to step 6.

### 6. Disable root SSH login

On VPS (as root):
```bash
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak
# Set PermitRootLogin no
sed -i 's/^#*PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
grep -q '^PermitRootLogin' /etc/ssh/sshd_config || echo 'PermitRootLogin no' >> /etc/ssh/sshd_config
# Set PasswordAuthentication no
sed -i 's/^#*PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
grep -q '^PasswordAuthentication' /etc/ssh/sshd_config || echo 'PasswordAuthentication no' >> /etc/ssh/sshd_config
# Syntax check
sshd -t
# If OK, restart
systemctl restart ssh
```

### 7. Verify deploy access still works

```bash
ssh -i /opt/data/.ssh/id_ed25519 -o StrictHostKeyChecking=no deploy@VPS_IP "sudo whoami"
```

If this fails: restore backup and restart:
```bash
cp /etc/ssh/sshd_config.bak /etc/ssh/sshd_config
systemctl restart ssh
```

### 8. Firewall (ufw)

On VPS (as root via deploy + sudo):
```bash
apt install -y ufw
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp        # SSH current port (change later if port changes)
ufw allow 80/tcp        # HTTP
ufw allow 443/tcp       # HTTPS
ufw --force enable
ufw status verbose
```

**Important:** Always allow the current SSH port BEFORE enabling ufw, or you lock yourself out.

### 9. Fail2ban

On VPS (as root via deploy + sudo):
```bash
apt install -y fail2ban
```

Create `/etc/fail2ban/jail.local`:
```ini
[sshd]
enabled = true
port = 22          # update if SSH port changes
maxretry = 5
bantime = 3600
```

```bash
systemctl enable fail2ban
systemctl restart fail2ban
fail2ban-client status sshd
```

### 10. Unattended-Upgrades

On VPS (as root via deploy + sudo):
```bash
apt install -y unattended-upgrades
```

Create `/etc/apt/apt.conf.d/20auto-upgrades`:
```
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
```

```bash
systemctl status unattended-upgrades
```

### 11. SSH port change (22 → 2222)

**Risk: HIGH.** Follow this exact order:

On VPS (as root via deploy + sudo):
```bash
# 1. Allow new port in firewall FIRST
ufw allow 2222/tcp

# 2. Backup config
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.portbackup

# 3. Set new port
sed -i 's/^#*Port.*/Port 2222/' /etc/ssh/sshd_config
grep -q '^Port' /etc/ssh/sshd_config || echo 'Port 2222' >> /etc/ssh/sshd_config

# 4. Syntax check
sshd -t

# 5. Ubuntu 24.04 socket activation: create override
mkdir -p /etc/systemd/system/ssh.socket.d
cat > /etc/systemd/system/ssh.socket.d/port.conf << 'EOF'
[Socket]
ListenStream=
ListenStream=2222
EOF
systemctl daemon-reload
systemctl restart ssh.socket
systemctl restart ssh

# 6. Test on new port (from container)
# ssh -p 2222 -i /opt/data/.ssh/id_ed25519 deploy@VPS_IP "sudo whoami"

# 7. If successful, remove old port from firewall
ufw delete allow 22/tcp
```

**Ubuntu 24.04 note:** SSH uses socket activation. Changing `Port` in sshd_config alone is NOT enough — you must also create the systemd socket override and restart `ssh.socket`. Without this, sshd still listens on port 22.

**If test fails:** Restore backup and restart:
```bash
cp /etc/ssh/sshd_config.portbackup /etc/ssh/sshd_config
systemctl restart ssh.socket
systemctl restart ssh
```

**If new port is blocked externally (cloud firewall):**
The port change may succeed locally (sshd listens, ufw allows) but external connections are refused. This means the VPS provider's cloud firewall blocks the new port. Recovery:
```bash
# Revert to port 22
sed -i 's/^Port 2222/Port 22/' /etc/ssh/sshd_config
echo "[Socket]
ListenStream=
ListenStream=0.0.0.0:22
ListenStream=[::]:22" > /etc/systemd/system/ssh.socket.d/port.conf
systemctl daemon-reload
systemctl restart ssh.socket
systemctl restart ssh
ufw allow 22/tcp
```
Then open port 2222 in the provider's cloud firewall panel before retrying.

Update fail2ban port to match:
```bash
sed -i 's/^port = .*/port = 2222/' /etc/fail2ban/jail.local
systemctl restart fail2ban
```

### 12. Cloud-init config conflict fix

On Ubuntu 24.04, `/etc/ssh/sshd_config.d/` may contain conflicting files:
- `50-cloud-init.conf` often has `PasswordAuthentication yes`
- `60-cloudimg-settings.conf` may have `PasswordAuthentication no`

This creates a conflict. Fix:
```bash
sed -i 's/^PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config.d/50-cloud-init.conf
sshd -t
systemctl restart ssh
```

Verify password auth is truly disabled:
```bash
# From container — should fail with "Permission denied (publickey)"
ssh -p 2222 -o PasswordAuthentication=yes -o PubkeyAuthentication=no deploy@VPS_IP
```

### 13. Recovery: SSH access lost

If SSH connection is refused or times out after changes:

**Via VPS provider web console (always works):**
1. Log in to VPS provider panel → open "Console" / "VNC" / "Terminal"
2. Log in as root (root password still works — SSH changes don't affect console login)
3. If root password is unknown: use provider's "Reset Root Password" feature
4. Run recovery commands:
```bash
systemctl daemon-reload
systemctl restart ssh.socket
systemctl restart ssh
ufw allow 2222/tcp   # or whatever port should be open
ss -tlnp | grep -E '22|2222'
```

**If root password is lost:**
- Use provider's "Reset Root Password" (sends new password to email)
- Or "Reinstall" / "Rebuild" (last resort — data loss risk)
- Or "Rescue Mode" to access filesystem without booting

**Common causes of SSH failure after hardening:**
- Socket override not created (Ubuntu 24.04) → sshd still listens on old port
- Socket override not persisted after reboot → recreate port.conf
- Firewall blocked new port before testing → always allow new port first
- sshd_config syntax error → restore from backup, run `sshd -t` first

## Pitfalls

- **Container vs VPS are separate environments.** The Hermes container runs as `hermes` user with no sudo. The VPS is a separate machine. Files created in the container are not on the VPS.
- **useradd creates passwordless user.** `sudo` will ask for a password that doesn't exist. Either set a password or use NOPASSWD.
- **sshd_config may use Include directives.** On Ubuntu 24.04, `/etc/ssh/sshd_config` may include `/etc/ssh/sshd_config.d/*.conf`. Check for conflicting settings there. Cloud-init files often override with `PasswordAuthentication yes`.
- **SSH service name varies.** Ubuntu uses `ssh`, Debian may use `sshd`. Check with `systemctl status ssh` or `systemctl status sshd`.
- **Ubuntu 24.04 socket activation.** Changing `Port` in sshd_config alone is NOT enough. Must create `/etc/systemd/system/ssh.socket.d/port.conf` and restart `ssh.socket`. Without this, sshd still listens on port 22.
- **Don't close the root session** until deploy access is verified. If SSH breaks, the open root session is your lifeline.
- **VPS web console** is always available as fallback — root login via browser terminal works even if SSH is broken.
- **Firewall before enable.** Always allow the current SSH port BEFORE enabling ufw. Locking yourself out means using the web console to fix.
- **Port change order matters.** Allow new port in firewall → change config → test on new port → remove old port. Never remove old port before confirming new port works.
- **Cloud-init overrides.** On Ubuntu cloud images, `50-cloud-init.conf` may re-enable PasswordAuthentication. Always check and fix after hardening.
- **Fail2ban port sync.** When changing SSH port, update fail2ban's `jail.local` port setting and restart fail2ban. Otherwise it monitors the wrong port.
- **Hostinger cloud firewall.** Even if ufw allows a port, Hostinger's cloud firewall (VPS panel → Security → Firewall) may block it. After changing SSH port, verify the new port is also allowed in the provider's cloud firewall. If SSH is refused despite sshd listening and ufw allowing, check the provider's external firewall. **Prevention:** Before attempting a port change, verify the provider's cloud firewall allows the target port. If unsure, test with a temporary rule or contact support. **Fallback:** If the new port is blocked and cannot be opened, revert SSH to port 22 (which is typically allowed by default) and retry the port change after resolving the cloud firewall issue. **Experience:** Port 2222 was blocked by Hostinger's cloud firewall even though ufw allowed it. SSH connection was refused externally. Recovery: reverted to port 22 via web console (systemctl restart ssh.socket + ssh). Root password was reset via Hostinger panel. Lesson: always test external connectivity immediately after port change; if refused, check cloud firewall before assuming config error.
- **CPU throttling / memory pressure from heavy operations.** Building software from source (LibreDWG ~2h compile), running apt installs, or heavy processing can exhaust CPU credits on VPS providers with CPU credit systems (Hostinger, AWS t-series, etc.). Symptoms: `kswapd0` consuming high CPU (swap/page reclaim), load average elevated, Hostinger "CPU capacity temporarily limited" warning. **Prevention:** Avoid running long builds and heavy operations consecutively. Monitor with `top`/`htop`. **Recovery:** Stop heavy processes, wait for CPU credit replenishment (hours). **Mitigation:** Create a swap file (e.g., 2GB) to reduce memory pressure and kswapd0 CPU usage: `fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile`. **Experience:** LibreDWG source build (~2h) + consecutive apt installs triggered Hostinger CPU throttling. kswapd0 consumed 93 minutes of CPU. Recovery required stopping builds and waiting for credit replenishment.