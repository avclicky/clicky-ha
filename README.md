# Clicky Web Analytics for Home Assistant

A Home Assistant integration for [Clicky Web Analytics](https://clicky.com/). It polls the Clicky API every minute and adds a service device per website with two sensors:

| Sensor | Description |
| --- | --- |
| Visitors Online | Number of visitors currently on the site |
| Total Time Spent | Total time visitors have spent on the site today (seconds) |

## Installation

Requires Home Assistant 2024.12 or newer.

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=avclicky&repository=clicky-ha&category=integration)

Or, in Home Assistant, go to **Settings → Marketplace**, search for **Clicky Web Analytics**, and install it.
<!-- ha-marketplace:exclude-end -->

On Home Assistant 2026.11 and newer, the integration is ready to set up right after you install it. Updates take effect after a restart, and Home Assistant shows a repair to remind you.

On older versions, install it through [HACS](https://hacs.xyz/) and restart Home Assistant afterwards.

### Manual installation

Copy `custom_components/clicky` into the `custom_components` folder of your Home Assistant configuration directory, then restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & services → Add integration** and choose **Clicky Web Analytics**.
2. Enter your **Site ID** and **Site Key**. To find them, log in to Clicky, choose your site in the dashboard, and open the **Prefs** tab.

Add the integration once for each website you want to track.

If Clicky later rejects the Site Key, for example after you change it, Home Assistant asks you to re-authenticate. Open the notification, or go to **Settings → Devices & services**, and enter the new Site Key. You don't need to remove the integration.

## Removal

Go to **Settings → Devices & services**, open **Clicky Web Analytics**, and delete the entry for the website. To remove the code too, uninstall it from the Marketplace.

## Development

```sh
uv run --group test pytest
```

## License

Licensed under the [Apache License 2.0](LICENSE).
