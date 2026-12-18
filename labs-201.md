# Exam 201 Lab Workbook

In this section: inspect and troubleshoot a Linux VM, verify a backup, and connect observations across subsystems. See the [chapter index](README.md#contents). Utilities such as sysstat, LVM and mdadm may need to be installed in the lab VM. Do not repair, reformat or reconfigure devices from this workbook.

## Capacity

In this section: compare CPU, memory, I/O and network measurements before and during a controlled workload.

Run `bash capacity-snapshot.sh` while the VM is idle and again while compiling a small program or copying a test file inside the VM. Compare run queue, paging and disk latency; if `iostat` is unavailable, install the distribution's sysstat package. The first vmstat line is an average since boot: compare later intervals. Record which metric moved at the same time as the symptom.

## Kernel

In this section: map the running kernel, modules, and early boot artifacts.

Run `uname -r`, `ls /boot`, `lsmod`, and `journalctl -k -b --no-pager | tail -40`. Pick a loaded module and run `modinfo MODULE`, replacing MODULE with its name. Identify its filename and dependencies. Locate the initramfs for the current kernel and explain why a storage driver in early userspace may be needed. Do not unload a module to test the hypothesis.

## Boot

In this section: distinguish a boot failure from a failed user-space unit.

From the VM console, run `cat /proc/cmdline`, `systemctl get-default`, `systemctl --failed`, and `journalctl -b -p warning --no-pager`. With a known service, compare `systemctl is-enabled NAME` and `systemctl is-active NAME`. A disabled unit can still be active. If persistent logging is configured, use `journalctl -b -1` to compare the previous boot.

## Filesystems

In this section: map active mounts back to the device and persistent configuration.

Compare `findmnt -no SOURCE,FSTYPE,OPTIONS /`, `lsblk -f`, and `findmnt --verify --verbose`. Use `df -h /` and `df -ih /` to distinguish block exhaustion from inode exhaustion. In a disposable VM, identify the appropriate repair tool for the root filesystem and explain why you'd boot into rescue media before attempting a repair. No repair is part of this exercise.

## Storage

In this section: recognize the storage stack and verify whether an array is degraded.

Draw the actual device hierarchy with `lsblk -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS`. On an LVM VM, use `sudo pvs`, `sudo vgs`, and `sudo lvs -a -o +devices` to find available VG space and LV placement. On a prepared mdraid VM, compare `cat /proc/mdstat` with `sudo mdadm --detail /dev/md0` (use the actual array name). A host without those layers is not a failed result; use a prepared VM for those observations. Explain what you would verify before growing the filesystem after extending an LV.

## Networking

In this section: separate DNS, routing, and service reachability.

On a host-only network, set `PEER` in your shell to the actual peer IP. Run `ip -br link`, `ip -br address`, `ip route get "$PEER"`, and `ip neigh`. On the server, compare `ss -lnt` with what you expect to reach. Use `getent ahosts HOSTNAME` for the name and `curl --connect-timeout 3 http://HOSTNAME:PORT/` for a known HTTP service. Substitute your lab host and port. Compare direct-IP and hostname tests, accounting for virtual-host routing if used.

## Maintenance

In this section: prove a small archive can be restored independently of its source.

```sh
lab=$(mktemp -d)
mkdir "$lab/source" "$lab/restored"
printf 'LPIC-2 restore test\n' > "$lab/source/status.txt"
tar -C "$lab/source" -czf "$lab/backup.tgz" status.txt
tar -tzf "$lab/backup.tgz"
tar -C "$lab/restored" -xzf "$lab/backup.tgz"
cmp "$lab/source/status.txt" "$lab/restored/status.txt"
```

Record whether the contents match. For real data, check ownership, ACLs, extended attributes and application consistency as applicable. A content comparison alone does not establish a full system restore.

## Capstone

In this section: investigate a slow service and prepare a recovery check.

Take a capacity baseline, identify the underlying mount and available space, then test the service locally and from a second VM. Record one piece of evidence that rules out each of CPU saturation, storage exhaustion, and a missing route. Restore the service's sample configuration to a separate directory and confirm it matches your saved version.
