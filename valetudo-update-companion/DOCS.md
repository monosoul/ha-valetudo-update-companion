# Home Assistant App: Valetudo Update Companion

Makes a Valetudo fork's GitHub releases available to robots on a network that has
**no direct internet access** (for example, an isolated Home Assistant Wi-Fi hotspot).

The Home Assistant machine reaches GitHub over its normal internet connection, and this
app re-serves the releases on the local/isolated network as a GitHub-releases-API-compatible
endpoint. Point Valetudo's `self_hosted` update provider at it and the robot can check for,
download, and apply updates as usual.

## How it works

It is a small reverse proxy that mimics the GitHub releases API for a single repository:

- `GET /releases` — the release list (each release's API `url` is rewritten to point back here).
- `GET /releases/<id>` — a single release (each asset's `browser_download_url` is rewritten to point back here).
- `GET /download/<id>/<asset>` — streams the actual asset (manifest or binary) from GitHub.

The public download base is derived from the request's `Host` header, so the app never needs
to know its own IP address — whatever address the robot connects to is what gets advertised.

## Configuration

| Option | Description |
| --- | --- |
| `github_repo` | The `owner/name` of the repository to mirror, e.g. `monosoul/Ecovacs-Valetudo`. |
| `include_prereleases` | Also expose prereleases and drafts. Off by default, matching Valetudo's stable channel. |

Example:

```yaml
github_repo: "monosoul/Ecovacs-Valetudo"
include_prereleases: false
```

### Port

The service listens on port `8080` inside the container. To change the port the robot connects to,
open the add-on's **Network** tab and set a different host port for `8080/tcp` — this is the
standard Home Assistant way to expose an add-on on a custom port. The examples below assume `8080`.

## Point the robot at it

On the robot, set the updater to the `self_hosted` provider and give it this app's URL. Edit
Valetudo's `config.json`:

```json
"updater": {
  "enabled": true,
  "updateProvider": {
    "type": "self_hosted",
    "implementationSpecificConfig": {
      "url": "http://<home-assistant-ip>:8080/releases"
    }
  }
}
```

Replace `<home-assistant-ip>` with the Home Assistant machine's address on the network the
robot is connected to, and the port with whatever you set above. After that, the "Self-Hosted"
channel can also be selected from Valetudo's update settings.

Then, in Valetudo: **Settings → Updater** → check → download → apply. The robot must be docked.

## Verifying

From any machine on the same network as the app:

```
curl http://<home-assistant-ip>:8080/releases
```

should return a JSON array of releases whose `url` fields point back at the companion.
