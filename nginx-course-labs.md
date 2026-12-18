# NGINX From First Request to Deployment

This walkthrough assumes you know basic Linux commands but have never configured NGINX. Do the exercises in order. Each one tells you what to check before moving on. Use a disposable Ubuntu VM or a dedicated local Docker lab; do not copy changes onto a server that already serves traffic.

| Start here | What you will prove |
| --- | --- |
| [1. First web server](#1-first-web-server) | NGINX can serve a file you created. |
| [2. Reverse proxy](#2-reverse-proxy) | A request reaches the right process with the expected path. |
| [3. NGINX in Docker](#3-nginx-in-docker) | Only the proxy publishes a port; it reaches services by name. |
| [4. HTTPS](#4-https) | The client trusts the certificate and receives an HTTP-to-HTTPS redirect. |
| [5. Load balancing](#5-load-balancing) | Requests alternate between backends and survive one backend failure. |
| [6. Cache and gzip](#6-cache-and-gzip) | A cached response is reused, and a compressed response moves fewer bytes. |
| [7. Security and troubleshooting](#7-security-and-troubleshooting) | Headers are present, rate limits affect only the intended route, and logs explain errors. |

## 1. First web server

**In this section:** See what the browser asks for, learn the configuration hierarchy, and publish one static page without replacing an existing site.

A browser sends a request such as `GET /` with a host name. NGINX matches the listening address/port and virtual host, then picks a `location` for the request path. It can return a local file or send the request to another application. A reverse proxy sits in front of **your servers**; a forward proxy sits on the **client side** and forwards on behalf of clients.

In Ubuntu's packaged layout, `/etc/nginx/nginx.conf` is the entry point; `http` holds web settings, `server` defines a virtual host, and `location` defines routing inside it. `events` is separate from HTTP routing. `sites-available` is where you keep Ubuntu site definitions; `sites-enabled` is normally what the main configuration includes, via symlinks. Use `sudo nginx -T` locally to see what the running layout includes. Review output before sharing it because it may contain private configuration.

On a **fresh Ubuntu VM** where NGINX is not installed and port 8090 is free:

```bash
sudo apt update
sudo apt install nginx
nginx -v
sudo systemctl status nginx --no-pager
sudo install -d -m 755 /var/www/lpic2-first
printf '<h1>My first NGINX site</h1>\n' | sudo tee /var/www/lpic2-first/index.html
sudo tee /etc/nginx/sites-available/lpic2-first >/dev/null <<'EOF'
server {
    listen 127.0.0.1:8090;
    server_name localhost;
    root /var/www/lpic2-first;
    index index.html;
    location / {
        try_files $uri $uri/ =404;
    }
}
EOF
sudo ln -s /etc/nginx/sites-available/lpic2-first /etc/nginx/sites-enabled/lpic2-first
sudo nginx -t && sudo systemctl reload nginx
curl -fsS http://127.0.0.1:8090/
```

The bind address is loopback, so run curl inside the VM. You should see your H1. If you see the welcome page, check the exact port, `Host`, default site and loaded config. The directives end in semicolons; if `nginx -t` fails, fix the file and test again before reload. When finished, remove only the lab symlink with `sudo unlink /etc/nginx/sites-enabled/lpic2-first` and test/reload again.

## 2. Reverse proxy

**In this section:** Trace one request from client to NGINX to backend and learn when a trailing slash changes the forwarded URI.

Start with the [existing loopback walkthrough](nginx-guide.md#run-the-lab-on-loopback) and its [NGINX config](nginx-field-lab.conf) and [echo backend](nginx-lab-backend.py). Test the backend directly before testing the proxy. The lab separates a static route from upstream traffic; an upstream can be a Python, Node.js or other HTTP app.

In a prefix location `location /api/`, these are **alternatives**, not two directives to paste into one location:

| Directive | Upstream path for `/api/who?x=1` |
| --- | --- |
| `proxy_pass http://backend;` | `/api/who?x=1` |
| `proxy_pass http://backend/;` | `/who?x=1` |

If the upstream is healthy but replies 404, inspect the path it received before changing timeouts. Separately, an app under a prefix such as `/admin/` may have to be configured to generate links under that prefix. Proxying a request does not automatically rewrite every link in the response. Forwarded headers tell a backend about the original request; a public edge must define which incoming forwarding headers it trusts.

## 3. NGINX in Docker

**In this section:** Bring up two private backends, understand Compose DNS, and send your first request through a containerized proxy.

**Example files:** [Compose](nginx-course.compose.yaml), [proxy configuration](nginx-course.conf), and [toy backend](nginx-course-backend.py). This reproduces the video's architectural ideas without its demo domain, database or credentials.

Open a terminal from the root of this repository, with Docker and the Compose plugin installed and loopback port 8088 free. Each backend listens on 8000 inside the Compose project. They have no host port mappings. The proxy uses service names `backend-a` and `backend-b`, not `localhost` (which would mean the proxy container itself). The official NGINX image includes the mounted server configuration from `/etc/nginx/conf.d/default.conf`.

```bash
docker compose -f nginx-course.compose.yaml config --quiet
docker compose -f nginx-course.compose.yaml up -d
docker compose -f nginx-course.compose.yaml ps
docker compose -f nginx-course.compose.yaml exec nginx nginx -t
curl -fsS http://127.0.0.1:8088/
curl -fsS 'http://127.0.0.1:8088/api/who?probe=1'
```

Expect a greeting on `/` and JSON on `/api/who`. The JSON should say the upstream path was `/who`, demonstrating the slash rule. We use health checks as startup conditions; `depends_on` without a health condition does not check application readiness. Port 8088 binds to loopback; do not change it to a public listener just to make a local test work.

## 4. HTTPS

**In this section:** Understand trust, prove a TLS handshake, and distinguish a local certificate exercise from a real domain rollout.

For a **local** certificate and SNI exercise, use the [TLS steps in the original lab](nginx-guide.md#read-the-certificate-and-verify-the-handshake). You do not need a public DNS record or a real certificate to learn where certificates are configured, how a client chooses the hostname, and what verification checks.

For a **public** service, the usual flow is: point the domain's DNS at the server, choose a supported ACME challenge, obtain a certificate for every intended hostname, configure the certificate chain and key, then verify HTTPS and redirects independently. On Ubuntu with host NGINX, the video's example uses `sudo certbot --nginx` with the NGINX plugin installed. On a Compose deployment, the video mounts a certificate store into NGINX read-only, publishes port 443, and defines separate HTTP and HTTPS server blocks. A redirect such as `return 301 https://$host$request_uri;` belongs in the **known domain's** port-80 block, not a catch-all for arbitrary hostnames.

For a domain **you control**, these are verification commands, not a deployment script:

```bash
host=app.example.com # Replace with your own hostname.
curl -I "http://$host/"
curl -I "https://$host/"
openssl s_client -connect "$host:443" -servername "$host" -verify_hostname "$host" -verify_return_error </dev/null
```

HTTP should redirect to your expected HTTPS URL. HTTPS should serve the intended site and present a trusted chain for the correct hostname. The private key proves the server's identity in the handshake; do not commit it. TLS on the proxy does not encrypt the separate upstream leg automatically. Test renewals with `certbot renew --dry-run` when you own the applicable Certbot setup, and document who reloads the proxy after successful renewal.

## 5. Load balancing

**In this section:** See where requests go, stop one container, and distinguish container failover from server redundancy.

**Example configuration:** [upstream group and retry settings](nginx-course.conf). The group lists both backend service names. Equal-weight round robin is the default. `least_conn` prefers a peer with fewer active connections; `weight` gives a peer a greater share; `backup` reserves a peer until normal peers are unavailable. These are not replacements for application health and state design.

```bash
for i in 1 2 3 4; do curl -fsS http://127.0.0.1:8088/api/who; echo; done
docker compose -f nginx-course.compose.yaml stop backend-b
curl -fsS http://127.0.0.1:8088/api/who
docker compose -f nginx-course.compose.yaml start backend-b
```

Look for both names before the stop and a successful response from backend A afterward. Inspect the error log if the first request reports a failed peer. Allow for the passive failure window before expecting restored traffic. This is safe only in this lab; do not stop a production instance just to demonstrate failure. Both containers use one host, so this is not multi-host high availability. Use read-only GETs for this demo; don't assume an interrupted write can be replayed safely.

## 6. Cache and gzip

**In this section:** Measure backend time, cache reuse, freshness and transfer size separately.

**Example configuration:** [cache and gzip directives](nginx-course.conf). Cache reuses a complete response; gzip reduces encoded bytes on the network; neither alters application data. Chunked transfer encoding in HTTP/1.1 is about framing a response whose length need not be known up front, not about compression or cache reuse. NGINX can buffer upstream responses, which affects when chunks reach the client.

```bash
# Use a new query value if you already warmed the default key.
probe=$(date +%s)
for i in 1 2; do
  curl -sS -D - -o /dev/null -w 'time=%{time_total}\n' "http://127.0.0.1:8088/api/slow?probe=$probe"
done
curl -sS -D - -o /dev/null -w 'bytes=%{size_download}\n' http://127.0.0.1:8088/api/large
curl -sS -H 'Accept-Encoding: gzip' -D - -o /dev/null -w 'bytes=%{size_download}\n' http://127.0.0.1:8088/api/large
```

The first slow response should show `X-Lab-Cache: MISS` and take about three quarters of a second; the second should show `HIT` and be faster. The cache's shared-memory zone stores metadata and its named volume stores response files. The 30-second validity is not the same as the idle eviction interval. A response can be faithfully cached and still be the wrong answer for a user who needs fresh data. Cache only the demo's public slow route; requests with cookies or Authorization bypass it. In real applications review upstream Cache-Control, identity and the cache key.

The gzip request should show `Content-Encoding: gzip` and fewer downloaded bytes, while the decoded JSON is unchanged. Curl with `--compressed` asks for a supported encoding and automatically decompresses the content for reading. Higher compression levels can use more CPU; measure time and bytes rather than assuming level 9 is best.

## 7. Security and troubleshooting

**In this section:** Decide what the proxy can protect, check visible proof of that policy, and read logs when a test fails.

**Example configuration:** [headers and a dedicated local rate-limit route](nginx-course.conf). `server_tokens off` suppresses the version, not all identification. `nosniff` constrains MIME sniffing, `X-Frame-Options` restricts framing, and `Referrer-Policy` limits URL details passed to other sites. A Permissions Policy restricts browser features such as camera and microphone. CSP controls allowed sources; inventory required scripts, styles and frames before enforcing it, and test with Report-Only where appropriate. A policy that indiscriminately blocks external styles can break a real site.

The lab limits only `/limited/health`. A few back-to-back requests on **your own local lab** should occasionally return HTTP 429; the ordinary API route is unchanged. The configured rate is an average; exact ordering depends on timing. With stock NGINX, rejected requests use 503 unless you set `limit_req_status` explicitly. Behind a CDN or proxy, configure trusted source addresses before believing a forwarded client IP.

```bash
curl -sS -D - -o /dev/null http://127.0.0.1:8088/api/who
for i in 1 2 3 4; do
  curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8088/limited/health
done
docker compose -f nginx-course.compose.yaml logs --tail=40 nginx backend-a backend-b
```

On an Internet-facing origin, use an explicit default server to handle unmatched hostnames. The video demonstrates closing unmatched HTTP connections with `return 444`. That is HTTP behavior: HTTPS has a TLS handshake first. A TLS default server can reject unexpected handshakes with `ssl_reject_handshake on;` where supported. Neither setting replaces a firewall, origin access controls, patched software or application authorization.

| Symptom | First check |
| --- | --- |
| Connection refused | Listener, bind address, Compose port mapping, and service status. |
| Welcome page or wrong site | Which port and hostname selected which server block? |
| 404 | Compare the expected upstream URI against its logs; check `root` and `location` for static routes. |
| 403 | File/directory permissions, access rules, and the error log. |
| 502 | Upstream process, service DNS, port, and connection evidence from the proxy. |
| 504 | Upstream latency and timeouts; do not mask a slow service blindly. |
| Wrong certificate | SNI hostname, chain, certificate paths and TLS server block selection. |
| Old data | Cache status and whether you cached a route that should be fresh. |

**Clean up:** Run `docker compose -f nginx-course.compose.yaml down`. The named cache volume stays unless you intentionally pass `-v` for this disposable project.

## Course and reference material

**In this section:** Find the corresponding source demonstration and read the official definitions for behavior that matters on real systems.

- [Sarvin Style Coding course](https://youtu.be/-sY9OBgohX0): [basics](https://www.youtube.com/watch?v=-sY9OBgohX0&t=149s), [reverse proxy](https://www.youtube.com/watch?v=-sY9OBgohX0&t=1022s), [Docker](https://www.youtube.com/watch?v=-sY9OBgohX0&t=2815s), [HTTPS](https://www.youtube.com/watch?v=-sY9OBgohX0&t=3574s), [balancing](https://www.youtube.com/watch?v=-sY9OBgohX0&t=4575s), [cache](https://www.youtube.com/watch?v=-sY9OBgohX0&t=5512s), [gzip](https://www.youtube.com/watch?v=-sY9OBgohX0&t=6337s), [security](https://www.youtube.com/watch?v=-sY9OBgohX0&t=6986s).
- [Course source project](https://github.com/sarvinstylecoding/NginxTestApp). The files in this repository are independent exercises, not a copy of that project.
- NGINX docs: [beginner's guide](https://nginx.org/en/docs/beginners_guide.html), [request routing](https://nginx.org/en/docs/http/request_processing.html), [proxy/cache](https://nginx.org/en/docs/http/ngx_http_proxy_module.html), [upstreams](https://nginx.org/en/docs/http/ngx_http_upstream_module.html), [gzip](https://nginx.org/en/docs/http/ngx_http_gzip_module.html), [rate limiting](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html), and [SSL/TLS](https://nginx.org/en/docs/http/ngx_http_ssl_module.html). Also see [Compose networking](https://docs.docker.com/compose/how-tos/networking/) and [Certbot renewal](https://eff-certbot.readthedocs.io/en/stable/using.html#renewing-certificates).
