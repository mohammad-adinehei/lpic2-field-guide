# NGINX: From First Request to Reverse-Proxy Troubleshooting

**In this section:** read an NGINX configuration, predict which virtual server and location will handle a request, serve static files, proxy traffic, verify TLS, and distinguish a proxy failure from an application failure.

**New to NGINX?** Start with the [step-by-step course walkthrough](nginx-course-labs.md). Run each checkpoint before moving on: [first static site](nginx-course-labs.md#1-first-web-server), [reverse proxy](nginx-course-labs.md#2-reverse-proxy), [Docker Compose](nginx-course-labs.md#3-nginx-in-docker), [HTTPS](nginx-course-labs.md#4-https), [load balancing](nginx-course-labs.md#5-load-balancing), [cache and gzip](nginx-course-labs.md#6-cache-and-gzip), and [security and troubleshooting](nginx-course-labs.md#7-security-and-troubleshooting). The walkthrough includes expected responses, cleanup, and timestamped links to the video.

**Docker example files:** [Compose stack](nginx-course.compose.yaml), [NGINX configuration](nginx-course.conf), and [test backend](nginx-course-backend.py).

This chapter expands the NGINX part of [LPIC-2 objective 208.4](https://www.lpi.org/our-certifications/exam-201-202-objectives/). The exam objective centers on basic web serving and reverse proxying. TLS diagnosis, reproducible failure cases, and operational reload checks below are extra practice. Apache objectives 208.1 and 208.2 and Squid objective 208.3 remain separate; this is not a replacement for them.

**Example files:** [standalone NGINX configuration](nginx-field-lab.conf) and [Python test backend](nginx-lab-backend.py).

## Read the configuration tree

**In this section:** identify directives, scope, inheritance, and distribution-specific file layout.

| Context | Examples | What it answers |
|---|---|---|
| Main / global | `worker_processes`, `pid`, `error_log` | How the NGINX instance runs |
| `events` | `worker_connections` | How workers handle connections |
| `http` | `log_format`, `upstream`, HTTP-wide defaults | Settings shared by HTTP servers |
| `server` | `listen`, `server_name`, `ssl_certificate` | Which IP/port and virtual host receive a request |
| `location` | `try_files`, `proxy_pass`, access rules | What to do with a matching URI |

A simple directive ends in a semicolon; a block contains other directives. `include` inserts additional configuration. On many Debian-family installs, `sites-enabled` contains links to files in `sites-available`; other packages favor `conf.d/*.conf`. Start with the actual configuration rather than assuming either convention. `nginx -V` shows build options; `sudo nginx -T` tests and dumps the loaded config and includes to stdout. Treat that output as sensitive until reviewed. Inheritance is per directive, not universal. For example, adding a `proxy_set_header` in a location means the parent level's `proxy_set_header` directives are not inherited there.

## Choose a virtual host and location

**In this section:** work out which configuration block handles a given request.

1. The connection's local address and port select the listener. If no server name matches, the listener's default server handles the request; `default_server` is a property of the listener, not a special hostname.
2. On TLS listeners, SNI is available during the handshake and affects which certificate is served. At the HTTP layer, the request's host information is used to select a virtual server. Don't assume changing an HTTP `Host` header also changes SNI.
3. For ordinary sibling locations like the ones in this lab, NGINX checks exact matches (`location = /healthz`) first, then remembers the longest matching prefix. If that prefix uses `^~`, it skips regular expressions at that level. Otherwise the first matching regex in config order wins; if none matches, NGINX uses the remembered prefix. Nested locations and internal redirects add complexity, so predict and test them separately. Arguments such as `?debug=1` don't choose a location.

For a simple file request, `root /srv/www;` with `/assets/logo.png` maps to `/srv/www/assets/logo.png`. A prefix `location /assets/ { alias /srv/media/; }` instead maps that URI to `/srv/media/logo.png`. `try_files $uri $uri/ =404;` tries a file, then a directory, before declaring it missing. The file must be readable by the worker, and every parent directory must be traversable. A matching directory with no index can return 403 without any failed file permissions. Check the error log before guessing.

## Reverse proxy and URI mapping

**In this section:** map incoming paths to the upstream and understand forwarded request metadata.

A reverse proxy receives the client request, selects an upstream, and returns its response. A named `upstream` can contain several backend endpoints; with default round-robin, requests rotate among available endpoints. A proxy does not make fragile sessions shared between backends, and an upstream declaration by itself does not provide active health checks.

| Incoming request | Matching location and proxy destination | URI at the lab backend |
|---|---|---|
| `/api/items?limit=2` | `location /api/` + `proxy_pass http://demo_backend/;` | `/items?limit=2` |
| `/keep/items?limit=2` | `location /keep/` + `proxy_pass http://demo_backend;` | `/keep/items?limit=2` |

The first destination contains a URI component, even if it is only `/`; the second does not. This is the ordinary prefix-location behavior. Don't generalize the table to regex locations, variable-based destinations, and routes rewritten before proxying. Validate exact paths with a test backend that reports the received URI.

The example passes the selected host as `Host`, sets `X-Forwarded-Proto` from the client-facing scheme, and replaces incoming `X-Forwarded-For` at the trust boundary. For a known trusted proxy chain, `$proxy_add_x_forwarded_for` appends the immediate client address to the received chain; downstream systems must still know which hops to trust. Do not treat arbitrary client-supplied forwarding headers as identity. Backend connection and response-read timeouts cover different stages; `proxy_read_timeout` measures inactivity between reads, not a global request deadline.

## Run the lab on loopback

**In this section:** start an independent instance without editing installed configuration, test HTTP and HTTPS, and clean it up safely.

Prerequisites: a Linux lab VM, a modern NGINX build with HTTP TLS support, OpenSSL, Python 3, curl, and free loopback ports **18080**, **18081**, and **18443**. Run as an ordinary user from the repository root. No site configuration or trust store is modified. If an allocated port is taken, stop and choose another lab VM or update every corresponding port in the lab files and commands.

In **terminal A**, start the local upstream:

```bash
python3 nginx-lab-backend.py
```

In **terminal B**, stage a separate instance. Run the steps in the same shell so the paths remain available:

```bash
lab="$(mktemp -d)"
mkdir -p "$lab"/{logs,tmp,tls,site}
cp nginx-field-lab.conf "$lab/lab.conf"
printf '%s\n' '<!doctype html><title>Field Guide</title><h1>Static page</h1>' \
  > "$lab/site/index.html"
(
  umask 077
  openssl req -x509 -newkey rsa:2048 -nodes -days 2 \
    -subj '/CN=fieldguide.test' \
    -addext 'subjectAltName=DNS:fieldguide.test' \
    -keyout "$lab/tls/fieldguide.key" -out "$lab/tls/fieldguide.crt"
)
nginx -e stderr -p "$lab/" -c "$lab/lab.conf" -t &&
nginx -e stderr -p "$lab/" -c "$lab/lab.conf"
```

Only proceed if NGINX reported valid configuration and started. The short-lived self-signed certificate is for this lab only. Pass it to this client command rather than installing it globally or weakening verification:

```bash
curl -si http://127.0.0.1:18080/
curl -fsS --noproxy '*' --resolve fieldguide.test:18080:127.0.0.1 \
  http://fieldguide.test:18080/
curl -fsS --noproxy '*' --resolve fieldguide.test:18080:127.0.0.1 \
  'http://fieldguide.test:18080/api/items?limit=2'
curl -fsS --noproxy '*' --resolve fieldguide.test:18080:127.0.0.1 \
  'http://fieldguide.test:18080/keep/items?limit=2'
curl -fsS --noproxy '*' --cacert "$lab/tls/fieldguide.crt" \
  --resolve fieldguide.test:18443:127.0.0.1 \
  https://fieldguide.test:18443/api/echo
```

Expected results: the raw-IP request gets the default virtual host's 404; the named HTTP request sees the static page; the two JSON responses report the different upstream URIs shown above; the last response reports `"scheme": "https"`. `curl --resolve` changes the address for this request while preserving the name for host routing and TLS verification.

## Read the certificate and verify the handshake

**In this section:** check the name, validity dates, and trust path without ignoring TLS errors.

```bash
openssl x509 -in "$lab/tls/fieldguide.crt" -noout   -subject -issuer -dates -ext subjectAltName
openssl s_client -connect 127.0.0.1:18443 \
  -servername fieldguide.test -verify_hostname fieldguide.test \
  -CAfile "$lab/tls/fieldguide.crt" -verify_return_error </dev/null
```

Check the subject alternative name and a verification return code of 0. In production, `ssl_certificate` normally points to the leaf followed by any required intermediate certificates in PEM order; the private key is a separate protected file. Check what the listener actually serves as well as what is on disk. A successful TCP connection says nothing about certificate expiry, hostname match, or trust.

## Diagnose by symptom, then verify the fix

**In this section:** build evidence from socket, request, upstream, and logs instead of restarting blindly.

| Symptom | First checks |
|---|---|
| 404 | Correct port and host? Which location matched? For static requests, trace `root` or `alias`; for proxy requests, reproduce the mapped URI directly on the upstream. |
| 403 | Check access rules, directory index, worker permissions and mandatory access controls. Don't use broad permission changes as a diagnostic shortcut. |
| 502 | Check error log for a refused upstream connection, handshake failure, or invalid HTTP response. Confirm upstream scheme, address and port. |
| 504 | Compare proxy timing with direct upstream behavior. Investigate latency or resource contention first; increasing a timeout alone doesn't fix a slow backend. |
| TLS error | Check SNI, SAN, expiry, full chain and client trust. Check TLS before investigating redirects or HTTP status. |

Try these deterministic failures in the lab:

```bash
for path in /not-found /private/demo /api/slow; do
  curl -sS --noproxy '*' -o /dev/null -w "%{http_code} $path\n" \
    --resolve fieldguide.test:18080:127.0.0.1 "http://fieldguide.test:18080$path"
done
tail -n 12 "$lab/logs/access.log"
tail -n 12 "$lab/logs/error.log"
```

Expect **404**, **403**, and **504**. Stop Python in terminal A with Ctrl+C and request `/api/echo` once more to see a lab **502**; restart Python to recover. Requests handled solely by NGINX have no upstream timing, while proxied requests log an upstream address, status, and response time where available. To inspect sockets before changing a configuration, use `ss -lnt`. On an installed systemd service, supplement the configured logs with `journalctl -u nginx -b`.

## Change, reload, and clean up

**In this section:** validate a change before activating it, and verify behavior afterward.

For the isolated lab, edit only `"$lab/lab.conf"` and validate before a graceful reload:

```bash
nginx -e stderr -p "$lab/" -c "$lab/lab.conf" -t &&
nginx -e stderr -p "$lab/" -c "$lab/lab.conf" -s reload
```

Repeat the client request and inspect the logs; a successful syntax check or signal does not prove the intended route works. On a packaged service, confirm you are using the same config as the actual unit before scheduling a reload, usually `sudo nginx -t` followed by `sudo systemctl reload nginx` on a systemd host. Keep a known-good copy and restore, revalidate, reload, and retest if you need to roll back. Restarting is not the first step for routine config changes.

Stop only this standalone instance and stop the Python process in terminal A:

```bash
nginx -e stderr -p "$lab/" -c "$lab/lab.conf" -s quit
```

Wait until the lab listeners are gone and its PID file has been removed. The temporary directory is yours to delete when you no longer need the logs and certificate; leave all packaged NGINX paths untouched.

## References

**In this section:** check the upstream reference when behavior depends on version or configuration context.

- [NGINX beginner's guide](https://nginx.org/en/docs/beginners_guide.html)
- [Request processing and location selection](https://nginx.org/en/docs/http/request_processing.html)
- [HTTP proxy directives](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [Configuring HTTPS servers](https://nginx.org/en/docs/http/configuring_https_servers.html)
