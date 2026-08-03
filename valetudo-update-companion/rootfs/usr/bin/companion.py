#!/usr/bin/env python3
"""
Valetudo Update Companion

A tiny GitHub-releases-API-compatible reverse proxy that mirrors a configurable
GitHub repository's releases onto a network without direct internet access
(e.g. an isolated Home Assistant hotspot that a robot is connected to).

It talks HTTPS to api.github.com / github.com upstream and plain HTTP to the
robot downstream. The robot runs Valetudo's "self_hosted" update provider
pointed at this service, e.g.:

    http://<ha-host-ip>:<port>/releases

Why a rewriting proxy and not a plain pass-through:
GitHub's release JSON embeds absolute URLs (the per-release API `url` and each
asset's `browser_download_url`) that point at other hosts the robot also cannot
reach. This service rewrites those two fields to point back at itself and
streams the actual binaries from GitHub on demand. Because it mimics GitHub's
JSON shape 1:1, the robot can reuse Valetudo's stock GitHub provider logic.

The rewrite base is derived from the incoming request's Host header, so this
service never needs to know its own IP address.

Configuration (via environment, set by the s6 run script from add-on options):
    GITHUB_REPO          e.g. "monosoul/Ecovacs-Valetudo" (required)
    PORT                 listen port (default 8080)
    INCLUDE_PRERELEASES  "true" to also expose prereleases/drafts (default false)
"""

import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

GITHUB_API = "https://api.github.com"
USER_AGENT = "valetudo-update-companion"
STREAM_CHUNK = 64 * 1024

GITHUB_REPO = os.environ.get("GITHUB_REPO", "").strip()
PORT = int(os.environ.get("PORT", "8080"))
INCLUDE_PRERELEASES = os.environ.get("INCLUDE_PRERELEASES", "false").strip().lower() == "true"

# Matches /releases/<id> and /download/<id>/<asset-name>
RELEASE_RE = re.compile(r"^/releases/(\d+)/?$")
DOWNLOAD_RE = re.compile(r"^/download/(\d+)/(.+)$")


def github_get(url):
    """GET a GitHub URL and return (status, parsed_json). Raises on transport errors."""
    req = Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/vnd.github+json",
    })
    with urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def base_url_for(handler):
    host = handler.headers.get("Host")
    if not host:
        host = "{}:{}".format(*handler.server.server_address)
    return "http://{}".format(host)


class CompanionHandler(BaseHTTPRequestHandler):
    server_version = "ValetudoUpdateCompanion"

    # ---- helpers -----------------------------------------------------------

    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status, message):
        self.log_message("error %s: %s", status, message)
        self._send_json({"error": message}, status=status)

    # ---- routing -----------------------------------------------------------

    def do_GET(self):
        path = self.path.split("?", 1)[0]

        try:
            if path == "/releases" or path == "/releases/":
                return self._handle_releases()

            m = RELEASE_RE.match(path)
            if m:
                return self._handle_single_release(m.group(1))

            m = DOWNLOAD_RE.match(path)
            if m:
                return self._handle_download(m.group(1), m.group(2))

            return self._send_error(404, "Not found")
        except HTTPError as e:
            return self._send_error(502, "Upstream GitHub error: {} {}".format(e.code, e.reason))
        except URLError as e:
            return self._send_error(502, "Upstream GitHub unreachable: {}".format(e.reason))
        except Exception as e:  # noqa: BLE001 - surface anything else as a 500
            return self._send_error(500, "Internal error: {}".format(e))

    # ---- handlers ----------------------------------------------------------

    def _handle_releases(self):
        base = base_url_for(self)
        releases = github_get("{}/repos/{}/releases".format(GITHUB_API, GITHUB_REPO))

        if not isinstance(releases, list):
            return self._send_error(502, "Unexpected releases response from GitHub")

        out = []
        for rel in releases:
            if not INCLUDE_PRERELEASES and (rel.get("prerelease") or rel.get("draft")):
                continue
            # Rewrite the per-release API url so the robot fetches it back through us.
            rel["url"] = "{}/releases/{}".format(base, rel.get("id"))
            out.append(rel)

        return self._send_json(out)

    def _handle_single_release(self, release_id):
        base = base_url_for(self)
        release = github_get("{}/repos/{}/releases/{}".format(GITHUB_API, GITHUB_REPO, release_id))

        assets = release.get("assets")
        if not isinstance(assets, list):
            return self._send_error(502, "Unexpected release response from GitHub")

        for asset in assets:
            # Rewrite each asset download url to stream back through us.
            asset["browser_download_url"] = "{}/download/{}/{}".format(
                base, release_id, asset.get("name")
            )

        return self._send_json(release)

    def _handle_download(self, release_id, asset_name):
        release = github_get("{}/repos/{}/releases/{}".format(GITHUB_API, GITHUB_REPO, release_id))
        assets = release.get("assets") or []

        target = next((a for a in assets if a.get("name") == asset_name), None)
        if target is None:
            return self._send_error(404, "Asset not found: {}".format(asset_name))

        real_url = target.get("browser_download_url")
        req = Request(real_url, headers={"User-Agent": USER_AGENT, "Accept": "application/octet-stream"})

        # urlopen follows GitHub's redirect to the CDN automatically for GET.
        with urlopen(req, timeout=60) as upstream:
            self.send_response(200)
            content_type = upstream.headers.get("Content-Type", "application/octet-stream")
            content_length = upstream.headers.get("Content-Length")
            self.send_header("Content-Type", content_type)
            if content_length:
                self.send_header("Content-Length", content_length)
            self.end_headers()

            while True:
                chunk = upstream.read(STREAM_CHUNK)
                if not chunk:
                    break
                self.wfile.write(chunk)


def main():
    if not GITHUB_REPO:
        print("GITHUB_REPO is not configured", file=sys.stderr)
        sys.exit(1)

    server = ThreadingHTTPServer(("0.0.0.0", PORT), CompanionHandler)
    print(
        "Valetudo Update Companion listening on 0.0.0.0:{} mirroring {} (prereleases: {})".format(
            PORT, GITHUB_REPO, INCLUDE_PRERELEASES
        ),
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
