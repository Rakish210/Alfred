# Disk cleanup command recipes

Verified recipes for the Hermes container and the VPS host. The agent container runs ON the host (`srv2097541`, 187.126.16.113); host access from the container: `ssh -p 22 -i /opt/data/.ssh/id_ed25519 deploy@<ip>`.

## 1. Inventory

```bash
# Container, top-level usage
cd /opt/data && du -sh --exclude=.git */ .[!.]* 2>/dev/null | sort -rh | head -20

# Files over 50 MB with sizes
find /opt/data -type f -size +50M -not -path "*/node_modules/*" -not -path "*/.git/*" \
  -printf "%s\t%p\n" 2>/dev/null | sort -rn \
  | awk '{printf "%8.1f MB  %s\n", $1/1048576, $2}'

# Host side
ssh -p 22 -i /opt/data/.ssh/id_ed25519 deploy@<ip> \
  'sudo -n du -sh /tmp /var/cache/apt /opt/data 2>/dev/null; sudo -n docker system df'
```

## 2. Package caches — use the vendor purge, not `rm`

| Target | Command | Notes |
|---|---|---|
| pip (user site) | `python3 -m pip cache purge` | Active Hermes venv may lack pip; the tools/system python sees the user site where editable installs live. |
| apt (host) | `sudo apt-get clean` | Preview first: `sudo apt-get -s clean`. Also removes `pkgcache.bin` / `srcpkgcache.bin`; regenerates on next `apt update`. |
| npm | `npm cache clean --force` | Global npm installs fail under the `hermes` user (EACCES); use `npx` or a project-local install. |
| pnpm | `pnpm store prune` | Removes unreferenced packages only. |

## 3. Log rotation stripes

Keep the active file; remove only older stripes, after checking mtime:

```bash
cd /opt/data/logs && ls -la --time-style=long-iso *.log*
rm -f agent.log.1 agent.log.2 errors.log.1
```

## 4. Duplicate elimination (identical copies)

Hash before deleting; collapse to the single name the loader resolves:

```bash
sha256sum lib/libfoo.so lib/libfoo.so.0 lib/libfoo.so.0.0.0
cat bin/foo            # wrapper usually sets LD_LIBRARY_PATH
ldd bin/foo.real | grep foo   # exact SONAME the binary needs
# keep libfoo.so.0, remove the identical siblings, then re-run the tool
```

## 5. Removing root-owned files inside the container

The `hermes` user has no sudo in-container. Go through the host:

```bash
ssh -p 22 -i /opt/data/.ssh/id_ed25519 deploy@<ip> \
  'sudo -n docker ps --format "{{.Names}}"'      # find the container name
ssh -p 22 -i /opt/data/.ssh/id_ed25519 deploy@<ip> \
  'sudo -n docker exec <container-name> rm -rf /tmp/<root-owned-dir>'
ssh -p 22 -i /opt/data/.ssh/id_ed25519 deploy@<ip> \
  'sudo -n docker exec <container-name> ls -d /tmp/<root-owned-dir> 2>&1'   # verify
```

Never attempt `sudo` inside the container — it is not installed and the attempt just wastes a step.

## 6. Verification and reporting

```bash
# per-path proof, never trust rm's exit status alone
[ -e "$f" ] && echo "HALA VAR: $f" || echo "silindi: $f"

# totals
before=$(du -sh /opt/data | cut -f1); ... ; after=$(du -sh /opt/data | cut -f1)
df -h / | tail -1        # run on BOTH container and host
```

Report as: table of deleted items with before/after sizes, total freed, final `df -h` per environment, and anything deliberately kept.

## 7. Preserve list (never delete in /tmp)

`.X11-unix`, `.ICE-unix`, `.XIM-unix`, `.font-unix`, `.X99-lock`, `uv-*.lock`, `scratchpad`, `hermes-runtime`, `lo_out`, `systemd-private-*`. These are runtime sockets/locks of the desktop/X and service machinery.
