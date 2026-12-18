# LPIC-2 Field Guide

A concise, independent study companion for Linux administrators with LPIC-1-level skills. It maps to [LPI's official LPIC-2 v4.5 objectives](https://www.lpi.org/our-certifications/exam-201-202-objectives/) for **201-450** and **202-450**. For a deeper textbook treatment, see the [Bresnahan and Blum study guide, second edition](https://www.wiley.com/en-gb/lpic-2-linux-professional-institute-certification-study-guide-exam-201-and-exam-202-2nd-edition-p-9781119150794). This guide uses original explanations and examples, does not reproduce the book, and is not a substitute for the full objective checklist.

Use disposable VMs with snapshots. Keep the two VMs on a host-only network for server, firewall, and DHCP practice. Package names, service names, config paths, and security defaults vary by distribution. Read commands before running them; no example needs access to a production system.

## Contents

**Command references:** [Exam 201](commands-201.md) · [Exam 202](commands-202.md) · [NGINX deep dive and lab](nginx-guide.md).

**In this section:** Start with the exam you are studying, or jump straight to its lab workbook.

**Exam 201:** [Lab workbook](labs-201.md)

- [200. Capacity planning](#200-capacity-planning)
- [201. Kernel and modules](#201-kernel-and-modules)
- [202. Boot and recovery](#202-boot-and-recovery)
- [203. Filesystems and mounts](#203-filesystems-and-mounts)
- [204. RAID LVM and remote block storage](#204-raid-lvm-and-remote-block-storage)
- [205. Networking and troubleshooting](#205-networking-and-troubleshooting)
- [206. Maintenance builds and backups](#206-maintenance-builds-and-backups)

**Exam 202:** [Lab workbook](labs-202.md)

- [207. DNS with BIND](#207-dns-with-bind)
- [208. HTTP TLS and proxies](#208-http-tls-and-proxies)
- [209. File sharing](#209-file-sharing)
- [210. DHCP PAM and LDAP](#210-dhcp-pam-and-ldap)
- [211. Mail services](#211-mail-services)
- [212. System security and secure access](#212-system-security-and-secure-access)

## 200. Capacity planning

**In this section:** CPU saturation, reclaim pressure, disk latency, network throughput, and growth forecasts.

**Example files:** [200 lab and verification steps](labs-201.md#capacity), [`capacity-snapshot.sh`](capacity-snapshot.sh).

**Command reference:** [200 commands and output checks](commands-201.md#200-capacity-planning).

Start with a baseline under a known workload. Load average includes runnable and uninterruptible tasks; high load with idle CPU can point to tasks waiting on I/O. Use vmstat to compare the run queue, swap activity, and I/O wait; use iostat to correlate storage latency with application slowdown. Network throughput is not the same as retransmits, drops, or round-trip latency.

Forecast against measured peaks and a defined headroom target. Compare like-for-like time windows and retain historical data with sar when sysstat collection is configured. A single screenshot cannot establish a trend.

## 201. Kernel and modules

**In this section:** Kernel configuration, kernel images, modules, dependencies, and initramfs.

**Example files:** [201 lab and verification steps](labs-201.md#kernel).

**Command reference:** [201 commands and output checks](commands-201.md#201-kernel-and-modules).

The booted kernel release and the module tree must match. modinfo reads metadata, lsmod shows loaded modules, and modprobe resolves dependencies. depmod rebuilds dependency information. Use the kernel log to distinguish a missing module from a load rejected by policy or a driver that failed to bind.

An initramfs gives early userspace access to tools and modules needed before the real root filesystem can mount. If building a kernel, keep the known-good kernel and initramfs as a recovery path. Debian-family systems often use update-initramfs; dracut is common on RHEL-family systems. Know what DKMS does for out-of-tree modules after a kernel upgrade.

## 202. Boot and recovery

**In this section:** BIOS/UEFI, GRUB, kernel command line, systemd targets, and recovery.

**Example files:** [202 lab and verification steps](labs-201.md#boot).

**Command reference:** [202 commands and output checks](commands-201.md#202-boot-and-recovery).

Follow the chain: firmware → bootloader → kernel and initramfs → real root → PID 1 → units. A GRUB error, missing root device, and failed userspace mount occur at different stages. current boot logs, previous boot logs when available, and the kernel command line tell you which stage was reached.

On a systemd host, unit state is not the same as enablement. A dependency can bring a disabled service into the current boot, and a failed service can still be enabled. Know legacy SysV runlevels for the syllabus, but use targets and the journal on modern systemd hosts. Use the console and a snapshot when testing recovery.

## 203. Filesystems and mounts

**In this section:** Mount discovery, filesystem checks, UUIDs, ext-family tools, XFS, and automounting.

**Example files:** [203 lab and verification steps](labs-201.md#filesystems).

**Command reference:** [203 commands and output checks](commands-201.md#203-filesystems-and-mounts).

Use lsblk -f to map devices, findmnt to see the active hierarchy, df to see filesystem allocation, and du to attribute files under a path. Unlinked files held open by a process can explain a df/du mismatch. UUIDs in fstab avoid assumptions about device enumeration. A configured mount is not necessarily an active mount.

Choose repair tools by filesystem type and do not repair a mounted read/write filesystem. ext filesystems and XFS differ in their check, repair, and grow tools; XFS cannot generally be shrunk in place. Practice the difference between autofs, an ordinary persistent mount, and a systemd automount.

## 204. RAID LVM and remote block storage

**In this section:** Software RAID levels, LVM layers, iSCSI initiators, and device tuning.

**Example files:** [204 lab and verification steps](labs-201.md#storage).

**Command reference:** [204 commands and output checks](commands-201.md#204-raid-lvm-and-remote-block-storage).

Trace the layers before resizing: device or RAID array → LVM physical volume → volume group → logical volume → filesystem. Extending an LV does not by itself grow the filesystem unless your tooling explicitly does both. A RAID array may remain online while degraded; inspect member state rather than treating availability as health.

RAID improves resilience against some disk failures, not accidental deletion or corruption. A snapshot is not an independent backup. iSCSI presents remote block storage; partitioning, formatting, and multi-host access still need coordination. Know what lsblk, mdadm, pvs/vgs/lvs, and iscsiadm report before making changes.

## 205. Networking and troubleshooting

**In this section:** Addresses, routes, source selection, neighbors, bonds and bridges, sockets, and DNS.

**Example files:** [205 lab and verification steps](labs-201.md#networking).

**Command reference:** [205 commands and output checks](commands-201.md#205-networking-and-troubleshooting).

Work outward: link → address and neighbor → route → name resolution → listening socket and application. ip route get predicts the path and source address for a destination; it does not prove a packet was delivered. ss shows listening and connected sockets, not whether a peer can reach them.

Use two controlled endpoints and test an actual application protocol. Check MTU and firewall policy only after the simpler checks. Distinguish a bond (combines links) from a bridge (forwards at Layer 2), and remember that a runtime ip change is not persistent configuration. Recognize historical tools for the exam; use iproute2 for day-to-day inspection.

## 206. Maintenance builds and backups

**In this section:** Source builds, backup types, restore verification, and planned maintenance.

**Example files:** [206 lab and verification steps](labs-201.md#maintenance).

**Command reference:** [206 commands and output checks](commands-201.md#206-maintenance-builds-and-backups).

For a traditional source build, configure selects build options, make builds targets, and make install writes artifacts. Read the upstream instructions first; use a staging prefix or package instead of installing over distribution-managed binaries. Record versions and build flags so a rollback is possible.

Define recovery point and recovery time targets. A full backup plus incrementals requires an intact chain; a differential depends on the full backup and the selected differential. Verify a restore to a fresh directory, not just archive creation. For a maintenance window, communicate impact, validation steps, and the rollback trigger.

## 207. DNS with BIND

**In this section:** Authoritative zones, recursive resolution, DNS records, zone transfers, and DNSSEC.

**Example files:** [207 lab and verification steps](labs-202.md#dns), [`db.fieldguide.test`](db.fieldguide.test).

**Command reference:** [207 commands and output checks](commands-202.md#207-dns-with-bind).

An authoritative server answers for the zones it owns; a recursive resolver follows delegations and caches answers for clients. SOA serials matter to secondaries; NS records identify authority; PTR records belong in reverse zones. A successful response for one record does not prove the authority, recursion, or delegation is correct.

Validate configuration with named-checkconf and zone content with named-checkzone. Query the intended server explicitly and inspect flags and authority. Restrict recursion to trusted clients where it is enabled. Restrict zone transfers to designated secondaries; TSIG authenticates server-to-server messages, whereas DNSSEC signs DNS data for validation.

## 208. HTTP TLS and proxies

**In this section:** Apache virtual hosts and TLS, NGINX reverse proxying, and Squid forward proxying.

**Example files:** [208 lab and verification steps](labs-202.md#http), [`nginx-lab.conf`](nginx-lab.conf).

**Command reference:** [208 commands and output checks](commands-202.md#208-http-tls-and-proxies) · [NGINX deep dive and lab](nginx-guide.md).

Apache or NGINX can serve a site; a reverse proxy selects an upstream on behalf of the server side. Squid commonly forwards requests on behalf of clients, with rules about who may use it and what may be cached. Differentiate a 404 from an upstream failure such as 502 by checking server logs and then querying the upstream directly.

On HTTPS, verify the hostname, certificate chain and trust store, not just that TCP 443 accepts connections. Check the selected virtual host and config syntax before a reload. Validate from the client after the change; the HTTP Host header and TLS SNI can each affect which site you reach.

## 209. File sharing

**In this section:** NFS exports, Samba shares, client mounts, access controls, and identity mapping.

**Example files:** [209 lab and verification steps](labs-202.md#sharing).

**Command reference:** [209 commands and output checks](commands-202.md#209-file-sharing).

An NFS export and a Samba share both expose remote files, but authorization depends on the protocol and local filesystem permissions. In a simple NFS lab, understand numeric UID/GID mapping and root squashing. With Samba, distinguish share rules, authenticated users, and the filesystem ACL underneath.

Check configuration and test as the intended non-admin user. A successful mount is not proof of write permission. Keep exports and shares confined to the lab network and document which identities should be able to read, write, and list files.

## 210. DHCP PAM and LDAP

**In this section:** Address leases, PAM stacks, LDAP queries and schema, and OpenLDAP configuration.

**Example files:** [210 lab and verification steps](labs-202.md#clients).

**Command reference:** [210 commands and output checks](commands-202.md#210-dhcp-pam-and-ldap).

DHCP supplies configuration such as address, router and DNS; a relay forwards client requests across routed networks. PAM evaluates a service-specific stack for authentication and other policy checks. LDAP provides directory entries; NSS answers identity lookups and is not equivalent to authenticating a login.

For LDAP, distinguish bind DN, base DN, search scope, schema and ACL. Know the cn=config model and LDIF changes. Inspect identity resolution with getent and query the directory itself with ldapsearch; only then test the login path. Never stand up a practice DHCP service on a network that is not isolated.

## 211. Mail services

**In this section:** SMTP routing and queues, local delivery and filtering, and IMAP/POP access.

**Example files:** [211 lab and verification steps](labs-202.md#mail).

**Command reference:** [211 commands and output checks](commands-202.md#211-mail-services).

SMTP moves messages between clients or servers; a delivery agent writes them to their destination; IMAP or POP retrieves mail. Trace a single test message through these stages with a queue ID. A successful SMTP conversation does not prove a mailbox received it.

Read relay and authentication policy separately. Postfix next-hop and destination rules determine routing; Dovecot mailbox and auth settings affect client access. Distinguish transport TLS from mail content encryption. Keep exercises local, with no route for sending outside the test environment.

## 212. System security and secure access

**In this section:** Routing and firewall policy, FTP, SSH, updates, and OpenVPN fundamentals.

**Example files:** [212 lab and verification steps](labs-202.md#security).

**Command reference:** [212 commands and output checks](commands-202.md#212-system-security-and-secure-access).

Design filtering from known flows: inbound to the host differs from forwarding between interfaces; NAT is not a substitute for policy. Recognize iptables and its chains for the exam; on a current distribution, check whether you are using nftables, a compatibility frontend, or a firewall manager before changing rules.

Validate SSH configuration before reload and keep a recovery console. Understand that SFTP runs over SSH and is not FTPS. For OpenVPN, distinguish tunnel setup, certificate trust, forwarding, and route selection; a connected client is not proof of access to the intended subnet. Use update and exposure reviews as routine defensive checks.

## Final review

**In this section:** Combine diagnostics across exams and judge success from the client, not just the service status.

**Example files:** [Exam 201 capstone](labs-201.md#capstone), [Exam 202 capstone](labs-202.md#capstone).

For each exercise, record the symptom, test, output, change, and rollback. Treat an active daemon, a listening port, and a successful client transaction as three different pieces of evidence. Revisit higher-weight objectives in the official checklist after completing the labs.
