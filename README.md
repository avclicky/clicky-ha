# Clicky Web Analytics for Home Assistant

A Home Assistant integration for [Clicky Web Analytics](https://clicky.com/). It polls the Clicky API every minute and adds a service device per website with these sensors:

| Sensor | Description | Enabled by default |
| --- | --- | --- |
| Visitors Online | Number of visitors currently on the site | Yes |
| Total Time Spent | Total time visitors have spent on the site today (seconds) | Yes |
| Visitors Today | Number of visitors today | Yes |
| Actions Today | Page views, downloads, and outbound links today | Yes |
| Bounce Rate | Percentage of today's visitors who viewed only one page | Yes |
| Unique Visitors Today | Number of unique visitors today | No |
| New Visitors Today | Number of first-time visitors today | No |
| Page Views Today | Number of page views today | No |
| Downloads Today | Number of downloads today | No |
| Outbound Links Today | Number of outbound link clicks today | No |
| Clicks Today | Number of clicks (JavaScript events) today | No |
| Average Actions per Visitor | Average number of actions per visitor today | No |
| Average Time per Visitor | Average time on site per visitor today (seconds) | No |

To turn on a sensor that is not enabled by default, go to **Settings → Devices & services → Clicky Web Analytics**, open the device for your website, select the sensor under the disabled entities, and enable it.

"Today" follows the time zone set for the site in Clicky. Clicky caches API results for 1 minute on premium accounts and 15 minutes on free accounts, so on a free account the values change at most every 15 minutes.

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
