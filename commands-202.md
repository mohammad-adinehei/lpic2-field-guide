# LPIC-2 Exam 202-450 Command Reference

Original notes against the [LPI objective checklist](https://www.lpi.org/our-certifications/exam-201-202-objectives/). Pair with the [field guide](README.md) and [202 lab workbook](labs-202.md). Use disposable VMs on a host-only network, with console access and snapshots. Substitute your lab names, addresses and service units. Commands to reload, modify firewall policy or create an account are lab-only; check syntax first and keep rollback available.

## 207. DNS with BIND

**In this section:** Inspect named, validate zone data, test authoritative answers and distinguish transfer policy from DNSSEC.

### 207.1 Verify server and resolver behavior

`named-checkconf` checks configuration syntax; `named-checkconf -z` also test-loads primary zones. `rndc status` queries the running control channel, which can fail even while DNS queries work. Check `ss -lnut` for UDP and TCP listeners on port 53. Debian-family BIND typically uses `/etc/bind/named.conf`; RHEL-family often uses `/etc/named.conf`. Use `dig @LAB_DNS fieldguide.test SOA +norecurse` for authoritative behavior and `dig @LAB_RESOLVER fieldguide.test A` for resolver behavior. `getent ahosts HOSTNAME` tests host name resolution through NSS, not just DNS.

### 207.2 Validate records, serials and delegation

Run `named-checkzone fieldguide.test db.fieldguide.test` on the included [zone file](db.fieldguide.test). An SOA serial records a new version of zone data; increase it on changes. Use `dig @LAB_DNS fieldguide.test NS +norecurse`, `dig @LAB_DNS www.fieldguide.test A +norecurse` and `dig @LAB_DNS -x LAB_IP +norecurse`. A correct forward record does not imply a PTR exists. The `aa` flag indicates an authoritative answer; check status and answer/authority sections rather than reading only `+short` output.

### 207.3 Review BIND protections

Check `allow-recursion` and `allow-transfer` independently: a public authoritative service need not provide public recursion or unrestricted transfers. `rndc zonestatus fieldguide.test` reports loaded zone metadata. Compare the SOA serial from the authorized primary and secondary before and after a lab change. TSIG authenticates eligible peer transactions (such as transfers); DNSSEC provides signed data and a validation chain. `dig @LAB_VALIDATING_RESOLVER www.fieldguide.test A +dnssec` asks for DNSSEC data; the checking-disabled flag and validated-data flag are different signals, and requesting signatures alone does not establish trust.

## 208. HTTP TLS and proxies

**In this section:** Separate web server configuration from upstream, TLS, caching and proxy behavior.

### 208.1 Check Apache configuration

Use `apachectl configtest` (or `apache2ctl configtest`), `apachectl -S` for vhost selection and `apachectl -M` for loaded modules. On Debian-family hosts `a2ensite` and `a2enmod` manage site/module links; RHEL-family systems commonly use `/etc/httpd/conf.d/` and the `httpd` service. Test a known HTTP-only lab address with `curl -I -H 'Host: app.fieldguide.test' http://127.0.0.1:8080/`. Match the request to its effective virtual host, document root and error log.

### 208.2 Validate Apache HTTPS

An SSL vhost generally specifies `ServerName`, `SSLEngine on`, `SSLCertificateFile` and `SSLCertificateKeyFile`. Never commit a key. Test a lab site with `curl --resolve app.fieldguide.test:443:127.0.0.1 --cacert lab-ca.pem https://app.fieldguide.test/`. This preserves hostname validation and SNI. For handshake details use `openssl s_client -connect 127.0.0.1:443 -servername app.fieldguide.test -verify_hostname app.fieldguide.test -CAfile lab-ca.pem -verify_return_error </dev/null`. Verify hostname, trust chain and expiry independently rather than suppressing validation.

### 208.3 Control Squid access and caching

On the isolated Squid VM run `sudo squid -k parse` before any reconfiguration. A minimal policy concept is `acl lab_clients src LAB_SUBNET`, followed by the appropriate `http_access allow lab_clients` and final `http_access deny all`, keeping the distro's safety restrictions first. Rule order matters. Test from an authorized client with `curl --proxy http://LAB_PROXY:3128 http://LAB_WEB/`, then inspect the access log for result codes such as `TCP_MISS` or `TCP_HIT`. A deliberately noncacheable response is expected to miss; do not make a proxy publicly reachable.

### 208.4 Inspect NGINX and an upstream

`nginx -t` validates syntax; `nginx -T` also prints the effective includes, so inspect privately if configurations contain credentials. The [loopback proxy example](nginx-lab.conf) forwards 8080 to 8081; use the [lab steps](labs-202.md#http) to run it without changing installed configuration. Test the upstream directly and through the proxy. A proxy-side 502 frequently indicates inability to connect to, or get a valid reply from, the upstream; compare upstream listener, error log and direct client output.

## 209. File sharing

**In this section:** Map authorization on Samba and NFS from the service policy through local identities and file permissions.

### 209.1 Configure and validate Samba

`testparm -s` parses Samba configuration and prints effective shares. `smbclient -L //LAB_SAMBA -U labuser` tests listing and prompts for credentials; `smbclient //LAB_SAMBA/labshare -U labuser` tests access to a specific share. On a domain-joined lab, `getent passwd 'DOMAIN\labuser'` and `wbinfo -i 'DOMAIN\labuser'` can help check Unix identity mapping when winbind is used. Avoid passwords in arguments. Inspect a share's `path`, `read only` and `valid users`, then use `namei -l /srv/labshare` and `getfacl /srv/labshare` to check filesystem traversal and ACLs. Confirm reads/writes as the intended non-admin test identity.

### 209.2 Configure and validate NFS

`sudo exportfs -v` lists active exports/options; verify against `/etc/exports`. A lab export may use `/srv/labshare LAB_CLIENT(ro,sync,root_squash)` with the verified client address. `findmnt -t nfs,nfs4` or `nfsstat -m` shows mounted client options. `showmount -e LAB_NFS` only reports what the server's mount service exposes and is not conclusive for NFSv4-only setups. In the lab, compare `id` and `stat -c '%u %g %a %n' LAB_PATH` on both endpoints; a mount can succeed while file operations fail due to mapping or permission differences.

## 210. DHCP PAM and LDAP

**In this section:** Verify addressing, authentication and identity at each boundary, not just at login.

### 210.1 Validate a DHCP lease

For an ISC dhcpd lab, `dhcpd -t -cf /PATH/dhcpd.conf` tests config syntax; review subnet declaration, address range, lease times, DNS and gateway options. On the client inspect `ip -br addr` and `ip route`, then read the current lease and DNS settings using the installed manager (e.g. `nmcli device show LAB_IFACE`). Compare offer scope and intended router/DNS; the presence of a lease does not verify connectivity. ISC configuration is part of the exam; use your platform's supported DHCP implementation for new deployments. Never launch a lab DHCP server on a shared LAN.

### 210.2 Read PAM service stacks

`grep -nE '^[[:space:]]*[^#[:space:]]' /etc/pam.d/sshd` identifies active entries for SSH; follow include/substack references. Compare the `auth`, `account`, `password` and `session` groups; controls such as `required` and `requisite` differ in where evaluation stops. `getent passwd labuser` checks identity availability, which is not an authentication test. Prefer generated configuration tools when required by the distro (e.g. inspect `authselect current` on RHEL-family systems). Snapshot and keep a working console before any lab PAM change.

### 210.3 Query LDAP as a client

Given the lab CA and approved identity, `ldapsearch -x -ZZ -H ldap://ldap.fieldguide.test -D 'uid=labuser,ou=people,dc=fieldguide,dc=test' -W -b 'dc=fieldguide,dc=test' '(uid=labuser)' dn uid` performs a simple bind over required StartTLS and prompts interactively. Use the actual lab DN and verified certificate. Distinguish invalid bind credentials, a wrong search base and an ACL that hides an entry; they can require different fixes even if the user's symptom is “can't log in.” Compare `getent passwd labuser` from the relying client to isolate NSS integration.

### 210.4 Inspect an OpenLDAP server

`sudo slaptest -u -F /etc/ldap/slapd.d` validates the configuration if that is the server's configured directory (other distros can use `/etc/openldap/slapd.d`). On the lab server, if its local policy permits, `sudo ldapsearch -Q -Y EXTERNAL -H ldapi:/// -b cn=config '(objectClass=olcDatabaseConfig)' dn olcSuffix` inspects database configuration using local peer credentials. Review LDIF DN/objectClasses, required attributes and ACLs before using `ldapadd` or `ldapmodify` in a snapshotted lab. Validate schema and verify results with a search from the intended client account, not only the administrator.

## 211. Mail services

**In this section:** Trace SMTP submission, relay, local delivery and mailbox access separately.

### 211.1 Review SMTP and routing

`postconf -n` shows nondefaults and `postconf myhostname mydestination relayhost mynetworks` reports selected routing and trust settings. `sudo postfix check` validates Postfix configuration and permissions; `postqueue -p` reports deferred messages and reasons. Read routing and relay permissions separately; a queue ID ties submission to delivery log entries. Compare Postfix roles with other MTAs named by the objectives, not configuration syntax between products. Use only internal lab recipients.

### 211.2 Follow local delivery and aliases

Check `postconf alias_maps alias_database mailbox_transport home_mailbox` and the lab journal or mail log. `postalias -q labalias hash:/etc/aliases` queries an installed hash map if configured. `newaliases` rebuilds the configured alias index after an approved lab edit. Recognize local mailbox formats and the distinction between an MTA, a local delivery agent, and a delivery filter such as Sieve. Check the recipient mailbox or expected folder after tracing the queue ID; a disappeared queue entry may be delivery, rejection or expiry.

### 211.3 Verify IMAP/POP access

`doveconf -n` shows effective nondefaults for Dovecot; `ss -lnt` shows listening sockets. Use `openssl s_client -connect LAB_MAIL:993 -servername LAB_MAIL -verify_hostname LAB_MAIL -verify_return_error -CAfile lab-ca.pem </dev/null` to distinguish TLS handshake failure from mailbox login failure. On a configured lab server, `sudo doveadm user labuser` inspects user mapping and location information. Compare the authenticated test user's observed messages with what local delivery reports.

## 212. System security and secure access

**In this section:** Audit exposure and routing, keep administrative access recoverable, and verify VPN access without weakening security controls.

### 212.1 Inspect router and firewall behavior

`sysctl net.ipv4.ip_forward` reads IPv4 forwarding state. `sudo iptables -S` and `sudo iptables -t nat -S` inspect rules where the iptables frontend is in use; `sudo nft list ruleset` reports native or compatibility rules on nftables systems. A locally destined packet and a forwarded packet traverse different filtering paths; NAT and allow policy are different. Inspect route selection with `ip route get LAB_PEER` and compare the rules against an approved lab connectivity matrix. On remote hosts maintain out-of-band access before changes.

### 212.2 Review FTP server policy

For a configured FTP lab, identify the installed daemon and read its actual service configuration. In vsftpd examine `anonymous_enable`, `local_enable`, `write_enable`, `ssl_enable` and any passive port range. `ss -lnt` confirms the control listener, not passive data transfer. Verify that only intended lab identities can list/read files, and that write access is denied where required. Plain FTP does not protect credentials; distinguish FTPS (FTP over TLS) from SFTP (part of SSH).

### 212.3 Validate SSH administration

`sudo sshd -t` validates server syntax; `sudo sshd -T` shows effective settings; `sudo sshd -T -C user=labuser,host=client.fieldguide.test,addr=192.0.2.10` evaluates applicable Match rules for supplied client criteria. Use `ssh -G LAB_HOST` to inspect client settings and verify the host key fingerprint through the console (e.g. `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` on the server where present). After an approved lab reload, keep the old session open and verify a new trusted session before closing it. Tune agent or port forwarding policy to actual needs instead of globally disabling host checks.

### 212.4 Audit exposure and patch status

`sudo ss -lntup` maps local listening sockets to processes; `systemctl list-unit-files --state=enabled` reviews startup surface; `journalctl -p warning -b` shows current-boot warnings. Use your distribution security advisories and package tooling (e.g. `dnf updateinfo list --security` where supported) to prioritize updates. Package versions alone can mislead because distributions backport patches; check vendor status. Record required listeners and expected clients, and verify from an authorized lab client that those services, and only intended ones, are reachable.

### 212.5 Verify OpenVPN state and routing

`systemctl list-units 'openvpn*' --all` locates installed unit instances; examine the chosen unit with `journalctl -u UNIT -b`, substituting its real name. `ip -br address` checks tunnel interfaces, `ip route get LAB_PEER` confirms chosen path, and an application test validates the intended service. `openssl x509 -in client.crt -noout -subject -issuer -dates` checks public certificate metadata without handling the private key. Distinguish successful authentication from missing pushed routes, forwarding policy or return paths; never copy live profiles or private keys into a practice repository.
