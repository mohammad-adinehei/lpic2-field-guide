# LPIC-2 Exam 201-450 Command Reference

Original command notes for all 201-450 objectives. Start with the [field guide](README.md) and practice with the [201 lab workbook](labs-201.md). The [official objectives](https://www.lpi.org/our-certifications/exam-201-202-objectives/) are the exam checklist. Read first; examples that change the host belong on a disposable VM with a snapshot. Replace example interfaces, files, release names and devices with verified lab values. Report observed output; do not assume that a missing utility is a broken subsystem.

## 200. Capacity planning

**In this section:** Compare resource demand with available capacity and turn historical observations into a practical forecast.

### 200.1 Measure and troubleshoot resource use

| Command | What it tells you |
|---|---|
| `uptime`, `top -H`, `ps -eo pid,ppid,stat,%cpu,%mem,comm --sort=-%cpu` | See load trend, busy threads and process state. A high load with idle CPU can indicate uninterruptible waits, not CPU saturation. |
| `vmstat 1 5`, `free -h` | Compare runnable/blocked processes (`r`/`b`), swap-in/out (`si`/`so`), and available memory. Ignore the first vmstat row when comparing intervals. |
| `iostat -xz -y 1 5`, `pidstat -d 1 5` | Identify device latency (`await`), queue depth and process I/O; utilization alone can mislead on parallel devices. |
| `sar -n DEV,EDEV 1 5`, `ip -s link`, `ss -ti` | Compare interface traffic and errors with TCP retransmission/RTT observations. |

Start with the included [read-only snapshot](capacity-snapshot.sh). Correlate timestamps rather than attributing one counter to a root cause.

### 200.2 Estimate future capacity

`sar -f PATH_TO_SA_FILE -u` reads historical CPU data and `sar -f PATH_TO_SA_FILE -r` reads memory data; verify the collector and retention first. Common paths are `/var/log/sysstat/` (Debian-family) and `/var/log/sa/` (RHEL-family). Use `df -P -B1` and `df -Pi` for comparable byte and inode samples. If a volume has 240 GiB usable headroom above a chosen reserve and consumes 12 GiB per week, it reaches the reserve in about 20 weeks at that rate. Recheck around release peaks and anomalous events.

## 201. Kernel and modules

**In this section:** Relate a running kernel to its image, source build, modules and initramfs.

### 201.1 Inspect kernel components

`uname -r` identifies the booted release; `ls -l /boot` and `ls /lib/modules` show installed artifacts, which may include older kernels. Inspect `/boot/config-$(uname -r)` if your distro provides it; some expose `/proc/config.gz`. In a config, `=y` means built in, `=m` means a loadable module, and a disabled option provides neither. `cat /proc/cmdline` reports the arguments actually used during boot.

### 201.2 Build a kernel and inspect early userspace

From a verified kernel source tree in a build VM, use `make O="$HOME/kbuild" defconfig` or `make O="$HOME/kbuild" olddefconfig` after staging a compatible `.config` in the output directory. Review options with `make O="$HOME/kbuild" menuconfig`, build with `make O="$HOME/kbuild" -j2`, and inspect the resulting release with `make -s O="$HOME/kbuild" kernelrelease`. Keep build dependencies outside production and prefer a distro package over a manual install. A bootable result also needs matching modules, initramfs as applicable, and a boot entry. Keep the known-good entry.

`lsinitramfs /boot/initrd.img-RELEASE` (Debian-family) or `lsinitrd /boot/initramfs-RELEASE.img` (dracut) lists contents. Identify required disk, LVM or encryption support before rebuilding with the distro tool in a recoverable lab.

### 201.3 Diagnose kernel runtime and modules

`lsmod` lists loaded modules; `modinfo -F filename MODULE` and `modinfo -F depends MODULE` inspect the on-disk object. `modprobe -n -v MODULE` previews dependency resolution; `journalctl -k -b` or `dmesg` helps distinguish an unavailable module, a signature failure and an actual hardware error. `depmod -n` previews dependency records; `dkms status` checks out-of-tree builds. Inspect `/etc/modprobe.d/` for persistent options and `sysctl -n vm.swappiness` for a runtime setting. A runtime change and its persistent configuration are separate; avoid tuning by trial on a busy host.

## 202. Boot and recovery

**In this section:** Locate startup failures, interpret unit dependencies and compare bootloader types.

### 202.1 Understand and customize startup

`systemctl get-default` reports the default target; `systemctl list-dependencies multi-user.target` shows its dependency tree. Compare `systemctl is-enabled UNIT`, `systemctl is-active UNIT` and `systemctl cat UNIT`; activation now is not the same as being enabled at boot. `systemd-analyze critical-chain` identifies delayed dependencies, not all concurrent startup time. Use `systemctl edit UNIT` for a lab drop-in and `systemd-analyze verify /PATH/UNIT.service` on a candidate unit. Legacy SysV: distinguish runlevel scripts and links (`/etc/init.d/`, `/etc/rc*.d/`) from systemd targets.

### 202.2 Recover from boot failures

From the VM console start with `journalctl --list-boots`, `journalctl -b -1 -p warning`, `systemctl --failed` and `findmnt --verify --verbose`. If the root filesystem never mounted, current systemd journals may not exist; verify the UUID and early storage drivers from rescue media. `lsblk -f`, `blkid` and `findmnt -no SOURCE,FSTYPE /` distinguish the rescue root from the installed root. Use read-only inspection until you know which filesystem you are touching.

GRUB commonly reads files generated from `/etc/default/grub` and `/etc/grub.d/`. Confirm the distro's generation command and destination before writing; current firmware mode can be observed via `test -d /sys/firmware/efi`. Keep a working fallback entry and know how to reach rescue mode from the VM console.

### 202.3 Recognize other boot paths

In an existing systemd-boot lab, `bootctl status` and `bootctl list` identify the active loader and entries. On UEFI, `efibootmgr -v` lists firmware boot entries; it does not list the kernel arguments for the running Linux instance. PXE chains firmware network boot, DHCP discovery, a network boot program (often TFTP), then loading the installer or OS. Review the mechanisms behind Syslinux family tools (e.g. ISOLINUX for bootable ISO media) rather than trying to install an older loader onto a working workstation.

## 203. Filesystems and mounts

**In this section:** Identify devices and mounts, pick filesystem-specific tools and validate lab mount configuration.

### 203.1 Inspect filesystems and swap

`lsblk -f` shows devices and filesystems; `findmnt -R /var` shows active mount topology; `findmnt --fstab` shows configured entries. `findmnt --verify --verbose` checks fstab without activating every entry. `swapon --show` displays active swap. For a known lab device, compare `blkid DEVICE` with the UUID in fstab; a label/UUID is more stable than device enumeration. A mount hides the previous contents of its mountpoint until unmounted.

### 203.2 Diagnose filesystem issues

`df -hT /PATH` checks filesystem occupancy and type; `df -i /PATH` exposes inode exhaustion. `du -xhd1 /PATH` sums reachable entries on one filesystem; `sudo lsof +L1` finds deleted-but-open files that still consume bytes. Inspect ext metadata using `tune2fs -l DEVICE` and XFS geometry with `xfs_info MOUNTPOINT`. Offline, `e2fsck -fn DEVICE` or `xfs_repair -n DEVICE` can report candidate problems without a repair; do not run repair tools on mounted writable filesystems. Use a snapshot or backup first.

### 203.3 Choose formats and mount options

In a lab, a sample fstab line is `UUID=LAB_UUID /mnt/lab ext4 defaults,nofail 0 2`; replace the UUID and verify the flags before use. `mkfs.ext4` and `mkfs.xfs` initialize media and destroy existing data: only select a verified empty disposable device. `mkswap` is also destructive. Compare typical roles of `mount -o ro`, autofs maps and systemd automount units. `automount -m` prints autofs maps when installed; `systemctl list-units --type=automount --all` shows systemd automount unit state.

## 204. RAID LVM and remote block storage

**In this section:** Trace storage layers and inspect RAID, block device health, iSCSI and LVM.

### 204.1 Inspect RAID

`cat /proc/mdstat` shows arrays, healthy member markers and rebuild progress. `sudo mdadm --detail /dev/md0` reports active, failed and spare members for that array; replace the name with the verified one. `sudo mdadm --examine DEVICE` reads a member's metadata. A missing member can leave RAID1 online but degraded. Don't run create/assemble commands against a live disk to find out which is correct.

### 204.2 Inspect and tune storage access

`lsblk -d -o NAME,ROTA,TRAN,SIZE,MODEL` distinguishes transport and device properties; `lsblk -D` lists discard capabilities. `sudo smartctl -a DEVICE` inspects SMART status where supported and `sudo nvme list` identifies NVMe devices. Read the device's `/sys/block/NAME/queue/scheduler`; brackets identify the selected scheduler. `iscsiadm -m session` shows existing initiator sessions and `iscsiadm -m node` shows configured targets. Confirm remote LUN identity before assigning a filesystem; remote block access is not shared filesystem coordination.

### 204.3 Trace and size LVM

Use `sudo pvs`, `sudo vgs` and `sudo lvs -a -o +devices` to identify backing extents, free VG space and LV placement. For a disposable lab, extending the LV with `lvextend` and growing the contained filesystem are two steps unless you explicitly use supported resize integration. Grow ext with `resize2fs` on the LV device or XFS with `xfs_growfs` on the mounted filesystem, as appropriate; inspect the actual filesystem first. Verify both `lvs` and `df -hT` afterwards. A snapshot of a volume is not an independent backup.

## 205. Networking and troubleshooting

**In this section:** Follow packet paths from interface configuration to the service, then locate the failing layer.

### 205.1 Inspect links and addresses

`ip -br link` shows interface state; `ip -br addr` shows addresses; `ip route show` lists the main routing table. `ip neigh` inspects adjacent hosts. When available, `ethtool IFACE` shows negotiation and `ethtool -S IFACE` shows driver counters. A runtime `ip` change is not a persistent distro configuration; compare NetworkManager (`nmcli connection show`), systemd-networkd (`networkctl status`), or the actual Debian-family configuration layer.

### 205.2 Inspect advanced routing and topology

`ip route get 192.0.2.10` reports chosen path and source address for an example destination; substitute a host-only peer in practice. `ip rule show` and `ip route show table all` reveal policy routing beyond the main table. `ip -d link show` and `bridge link show` identify VLAN and bridge details; `cat /proc/net/bonding/bond0` (where present) shows bond mode and members. A VLAN tags a broadcast domain, a bridge forwards frames, and a bond groups links.

### 205.3 Isolate connectivity failures

On a network you administer, compare `ping -c 3 LAB_PEER`, `tracepath LAB_PEER`, `getent ahosts LAB_NAME` and `ss -lntup` on the server. ICMP loss alone is not proof of TCP failure. Compare `curl --connect-timeout 3 http://LAB_NAME:PORT/` with an explicitly chosen address when DNS is suspect and preserve the Host header when testing virtual hosts. Capture only your lab traffic, for instance `sudo tcpdump -ni LAB_IFACE -c 10 'icmp'` during your own ping test; distinguish absent replies from an absent local transmit. Revisit MTU, return routes and ACLs only after examining those basics.

## 206. Maintenance builds and backups

**In this section:** Stage source builds, verify restores and safely notify users.

### 206.1 Stage a source build

Read upstream build instructions and verify the archive's published integrity first. For an Autotools project which supports these targets, use `./configure --prefix=/usr/local`, `make -j2` and `make check`. From inside the source directory, `stage=$(mktemp -d); make DESTDIR="$stage" install` stages output for inspection rather than replacing packaged binaries. Inspect `find "$stage" -type f` to check what the package would install. Other build systems may use different workflows.

### 206.2 Verify a backup and restore

Run the [archive-and-restore lab](labs-201.md#maintenance). `tar -tzf backup.tgz` lists members but does not restore them; compare restored bytes and relevant ownership/permissions. `rsync -ani SOURCE/ DEST/` previews synchronization, including path semantics (a trailing slash on the source copies its contents). Test recoverability on a fresh directory or VM. Consider file attributes and application consistency, and distinguish differential from incremental chains.

### 206.3 Notify users about maintenance

`who` or `loginctl list-sessions` identifies active sessions; on a private lab console `wall 'Lab maintenance in 10 minutes'` broadcasts to eligible terminals. `/etc/motd` covers post-login notices where configured; `/etc/issue` is generally a local pre-login banner, while SSH banners depend on sshd configuration. Communicate maintenance window, impact, expected recovery and rollback, and don't test notification or shutdown commands on shared machines.
