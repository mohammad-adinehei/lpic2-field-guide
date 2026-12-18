# Exam 202 Lab Workbook

In this section: validate DNS, HTTP, file sharing, identity, mail, and access controls from client and server perspectives. See the [chapter index](README.md#contents). Use isolated VMs and snapshot before any changes. Do not expose these services to the public internet.

## DNS

In this section: validate an authoritative zone without changing system DNS.

Run `named-checkzone fieldguide.test db.fieldguide.test` with BIND utilities installed. In an isolated BIND VM, add this file as the primary zone for `fieldguide.test` using your distribution's configuration layout, and run `sudo named-checkconf -z` before reloading. The sample answers use documentation-only IPs; change them to your host-only addresses if you want to test service connectivity. Increment the SOA serial any time you edit zone contents. From the client run `dig @DNS_SERVER fieldguide.test SOA +norecurse` and `dig @DNS_SERVER www.fieldguide.test A +norecurse` with the lab DNS IP. Expect an authoritative answer.

## HTTP

In this section: distinguish a reverse proxy response from a direct upstream response.

With NGINX and Python available, start the backend in an empty directory with `python3 -m http.server 8081 --bind 127.0.0.1`. From this repository's root, in another shell run:

```sh
lab=$(mktemp -d)
nginx -t -p "$lab/" -c "$PWD/nginx-lab.conf"
nginx -p "$lab/" -c "$PWD/nginx-lab.conf"
curl -fsS http://127.0.0.1:8081/
curl -fsS http://127.0.0.1:8080/
nginx -p "$lab/" -c "$PWD/nginx-lab.conf" -s quit
```

Run the launch only if the syntax test succeeded; use free ports and stop the backend afterward. The example listens on loopback only. In an Apache lab use the distribution's syntax checker (`apachectl configtest` or `apache2ctl configtest`) and compare virtual host output with the Host header sent by a client. For TLS, use a lab CA trusted by the client rather than turning off verification.

## Sharing

In this section: distinguish file ownership from share or export policy.

On configured lab servers, inspect NFS with `sudo exportfs -v` and Samba with `testparm -s`. From a client with a preconfigured lab share, inspect `findmnt -t nfs,nfs4,cifs` and run `id` and `stat -c '%U %G %a %n' LAB_PATH` as the intended user. Test file creation in a disposable share as both a permitted and a denied test user. Confirm each result matches the documented policy.

## Clients

In this section: compare the DHCP lease, identity result, and authentication path.

On a host-only client, record `ip -br address`, `ip route`, and the DNS settings from your network manager after acquiring a lease from the isolated lab DHCP server. Compare them to the intended scope. For a configured LDAP directory, try a read-only query such as `ldapsearch -x -H ldap://127.0.0.1 -b dc=fieldguide,dc=test '(uid=labuser)' dn` on the directory VM if anonymous lab reads are allowed, or use the lab's authenticated TLS configuration. Compare this with `getent passwd labuser` on the client and identify which result tests the directory versus NSS. Inspect the relevant PAM stack without editing it.

## Mail

In this section: follow a local test message across submission, delivery, and mailbox access.

On a Postfix/Dovecot VM restricted to the lab, inspect `postconf -n`, `postqueue -p`, and `doveconf -n`. Submit a message between two local lab users using the installed mail client, then trace its queue ID in the appropriate journal or mail log. Confirm receipt as the target lab user. An empty queue can mean delivery or rejection; use the log and mailbox to distinguish them. Do not send to an external domain.

## Security

In this section: compare intended access with what services and firewall rules expose.

In a lab VM, compare `sudo ss -lntup` and the firewall manager's read-only rule listing, for example `sudo nft list ruleset` on an nftables host. Inspect SSH server syntax using `sudo sshd -t`. Connect from the authorized lab client and verify the host key fingerprint using the server console. Do not disable host key validation. In an existing lab VPN, compare `ip route get LAB_PEER_IP` before and after connecting, then test an intended service; use the real host-only peer address in place of LAB_PEER_IP.

## Capstone

In this section: verify a private DNS name and the HTTP service behind it.

Load the validated lab zone on a DNS VM and assign its web record an actual host-only web VM address. Start a test site listening only on the host-only interface on that VM. Verify an authoritative response and make an HTTP request from the client. If the IP works but the name does not, check the client's resolver; if both resolve but HTTP fails, check socket binding, firewall policy, and server logs. Cleanly stop the test services afterward.
