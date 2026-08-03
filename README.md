# Valetudo Update Companion — Home Assistant app repository

A Home Assistant add-on that makes a [Valetudo](https://valetudo.cloud) fork's GitHub releases
available to robots on a network **without direct internet access** (for example, an isolated
Home Assistant Wi-Fi hotspot the robot is connected to).

Home Assistant reaches GitHub over its normal internet connection; this add-on re-serves the
releases on the local network as a GitHub-releases-API-compatible endpoint. Point Valetudo's
`self_hosted` update provider at it and the robot can check for, download, and apply updates.

## Apps

### [Valetudo Update Companion](./valetudo-update-companion)

![Supports aarch64 Architecture][aarch64-shield]
![Supports amd64 Architecture][amd64-shield]
![Supports armhf Architecture][armhf-shield]
![Supports armv7 Architecture][armv7-shield]
![Supports i386 Architecture][i386-shield]

_Mirrors a Valetudo fork's GitHub releases onto an isolated network so robots without internet
access can self-update._

See [the app's docs](./valetudo-update-companion/DOCS.md) for configuration and for the robot-side
`config.json` snippet.

<!--
Developer notes:
- While developing, comment out the 'image' key in 'valetudo-update-companion/config.yaml' so the
  supervisor builds the app locally. Put it back before pushing.
- Merging to 'main' triggers a build. Bump 'version' in config.yaml and update CHANGELOG.md.
- The 'github.repository' guard in '.github/workflows/build-app.yaml' must match this repo.
-->

[aarch64-shield]: https://img.shields.io/badge/aarch64-yes-green.svg
[amd64-shield]: https://img.shields.io/badge/amd64-yes-green.svg
[armhf-shield]: https://img.shields.io/badge/armhf-yes-green.svg
[armv7-shield]: https://img.shields.io/badge/armv7-yes-green.svg
[i386-shield]: https://img.shields.io/badge/i386-yes-green.svg
