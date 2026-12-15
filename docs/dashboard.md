# A dashboard

PiAware's map, flights and SkyAware-style controls come from a card made for them: the
[**SkyAware Card**](https://github.com/jchisholm59/adsb-monitor) by jchisholm59. This integration adds what that
card does not keep: your receiver's health, its numbers as Home Assistant sensors, and their history. Together
they make one dashboard:

- **PiAware's health:** PiAware, the FlightAware connection, MLAT and the radio, each a pill that turns amber or
  red as on the SkyAware page. Tap one for its message and history.
- **Links:** your **My ADS-B Statistics** page on FlightAware, your **SkyAware** page, and FlightAware's live map.
- **The numbers:** aircraft, with a position, by MLAT, messages per second, range and signal. Tap a tile for its
  history.
- **The SkyAware Card:** the live map with range rings and trails (show or hide them, reset the view), the
  aircraft list, each flight's page with its route, estimated arrival, photo and its links to FlightAware, and
  your original SkyAware page in a tab.
- **History:** aircraft and messages over 24 hours, and the signal, noise and range over 7 days.

![The PiAware dashboard: PiAware's, FlightAware's, MLAT's and the radio's statuses, links to My ADS-B Statistics, SkyAware and FlightAware's live map, the aircraft counts, message rate, range and signal, and their history. The SkyAware Card's live map, which goes between the counts and the history, is left out of this picture.](https://raw.githubusercontent.com/jcassar/ha-piaware/main/images/screenshot_dashboard.png)

## What it needs

Four cards from the Marketplace (HACS). Thanks to their authors:

- [**SkyAware Card**](https://github.com/jchisholm59/adsb-monitor) by jchisholm59, for the map and the flights
  (search the Marketplace for *SkyAware Card*);
- [**button-card**](https://github.com/custom-cards/button-card) by the custom-cards team, for the pills, tiles and
  links;
- [**ApexCharts Card**](https://github.com/RomRider/apexcharts-card) by RomRider, for the 24-hour chart;
- [**mini-graph-card**](https://github.com/kalkih/mini-graph-card) by kalkih, for the 7-day graphs.

The SkyAware Card reads your receiver straight from your browser. So open Home Assistant over plain `http` on your
LAN (`http://<home assistant>:8123`): from an `https` address, the browser refuses to read an `http` receiver. Its
own [README](https://github.com/jchisholm59/adsb-monitor#readme) explains how to get around that with its optional
monitor service, and everything else it can do (phone alerts, coverage, the cockpit view).

## Add it

1. **Settings → Dashboards → Add dashboard → New dashboard from scratch**, named for example *PiAware*, with the
   icon `piaware:logo`.
2. Open it, **✏️ → ⋮ → Raw configuration editor**, and paste the YAML below.
3. Replace, everywhere:
   - `piaware_192_168_1_50` with your receiver's prefix. Open **Settings → Devices & services → PiAware**, the
     receiver's device, and look at one of its sensors' entity IDs, for example
     `sensor.piaware_192_168_1_50_aircraft`. If you put the device in an area, the area's name comes first.
   - `http://192.168.1.50` with your receiver's address.
   - `https://flightaware.com/adsb/stats/user/YOU#stats-12345` with your own statistics page: it is on the
     SkyAware page, under *My ADS-B Statistics*.

```yaml
button_card_templates:
  # PiAware's statuses: a coloured pill, as on the SkyAware page.
  piaware_status:
    show_icon: true
    show_name: true
    show_state: true
    tap_action:
      action: more-info
    variables:
      color: >-
        [[[ return {green: '#2e7d32', amber: '#e0a100', red: '#c62828'}[entity?.state] || 'var(--disabled-color)' ]]]
    state_display: >-
      [[[ return {green: 'OK', amber: 'Warning', red: 'Error'}[entity?.state] || 'Unknown' ]]]
    styles:
      card:
        - padding: 10px 14px
        - border-radius: 10px
        - border-left: "[[[ return `4px solid ${variables.color}` ]]]"
      grid:
        - grid-template-areas: '"i n" "i s"'
        - grid-template-columns: min-content 1fr
        - column-gap: 10px
        - justify-items: start
      icon:
        - width: 22px
        - color: "[[[ return variables.color ]]]"
      name:
        - font-size: 11px
        - text-transform: uppercase
        - letter-spacing: .05em
        - color: var(--secondary-text-color)
      state:
        - font-size: 15px
        - font-weight: 700
        - color: "[[[ return variables.color ]]]"

  # A number over a small label, with a coloured top edge.
  piaware_tile:
    show_icon: false
    show_state: true
    show_name: true
    tap_action:
      action: more-info
    variables:
      color: "#085DAD"
      decimals: 0
    state_display: >-
      [[[ const v = Number(entity?.state);
          if (!isFinite(v)) return '–';
          const unit = entity.attributes.unit_of_measurement;
          return v.toFixed(variables.decimals) + (unit ? ` <small>${unit}</small>` : '') ]]]
    styles:
      card:
        - padding: 10px 14px
        - border-radius: 10px
        - border-top: "[[[ return `3px solid ${variables.color}` ]]]"
      grid:
        - grid-template-areas: '"s" "n"'
        - grid-template-columns: 1fr
        - grid-template-rows: min-content min-content
        - justify-items: start
      state:
        - font-size: 24px
        - font-weight: 700
        - font-variant-numeric: tabular-nums
        - color: var(--primary-text-color)
        - justify-self: start
      name:
        - font-size: 11px
        - text-transform: uppercase
        - letter-spacing: .05em
        - color: var(--secondary-text-color)
        - justify-self: start

  # A link button.
  piaware_link:
    show_icon: true
    show_name: true
    show_state: false
    layout: icon_name
    styles:
      card:
        - padding: 10px 14px
        - border-radius: 10px
      icon:
        - width: 20px
        - color: var(--primary-color)
      name:
        - font-size: 13px
        - font-weight: 600
        - justify-self: start

views:
  - title: PiAware
    path: piaware
    icon: piaware:logo
    type: sections
    max_columns: 3
    sections:
      - type: grid
        column_span: 3
        cards:
          - type: heading
            heading: PiAware
            heading_style: title
            icon: mdi:radar

          # PiAware's health. Tap: the status's message and history.
          - type: grid
            columns: 4
            square: false
            grid_options:
              columns: full
            cards:
              - type: custom:button-card
                template: piaware_status
                entity: sensor.piaware_192_168_1_50_piaware
                name: PiAware
                icon: mdi:raspberry-pi
              - type: custom:button-card
                template: piaware_status
                entity: sensor.piaware_192_168_1_50_flightaware_connection
                name: FlightAware
                icon: mdi:cloud-check
              - type: custom:button-card
                template: piaware_status
                entity: sensor.piaware_192_168_1_50_mlat
                name: MLAT
                icon: mdi:vector-triangle
              - type: custom:button-card
                template: piaware_status
                entity: sensor.piaware_192_168_1_50_radio
                name: Radio
                icon: mdi:antenna

          # The links.
          - type: grid
            columns: 3
            square: false
            grid_options:
              columns: full
            cards:
              - type: custom:button-card
                template: piaware_link
                name: My ADS-B Statistics
                icon: mdi:chart-box-outline
                tap_action:
                  action: url
                  url_path: https://flightaware.com/adsb/stats/user/YOU#stats-12345
              - type: custom:button-card
                template: piaware_link
                name: SkyAware
                icon: mdi:radar
                tap_action:
                  action: url
                  url_path: http://192.168.1.50/skyaware/
              - type: custom:button-card
                template: piaware_link
                name: FlightAware live map
                icon: mdi:earth
                tap_action:
                  action: url
                  url_path: https://flightaware.com/live/

          # The numbers. Tap: their history.
          - type: grid
            columns: 6
            square: false
            grid_options:
              columns: full
            cards:
              - type: custom:button-card
                template: piaware_tile
                entity: sensor.piaware_192_168_1_50_aircraft
                name: Aircraft
              - type: custom:button-card
                template: piaware_tile
                entity: sensor.piaware_192_168_1_50_aircraft_with_position
                name: With position
                variables:
                  color: "#2e7d32"
              - type: custom:button-card
                template: piaware_tile
                entity: sensor.piaware_192_168_1_50_aircraft_by_mlat
                name: By MLAT
                variables:
                  color: "#1e88e5"
              - type: custom:button-card
                template: piaware_tile
                entity: sensor.piaware_192_168_1_50_message_rate
                name: Messages
                variables:
                  color: "#7a4fb0"
                  decimals: 1
              - type: custom:button-card
                template: piaware_tile
                entity: sensor.piaware_192_168_1_50_range
                name: Range
                variables:
                  color: "#e0a100"
              - type: custom:button-card
                template: piaware_tile
                entity: sensor.piaware_192_168_1_50_signal
                name: Signal
                variables:
                  color: "#00897b"
                  decimals: 1

          # The map, the aircraft and the flights (SkyAware Card).
          - type: custom:skyaware-card
            urls:
              - http://192.168.1.50
            grid_options:
              columns: full

          # Aircraft and messages over 24 hours (ApexCharts Card).
          - type: custom:apexcharts-card
            grid_options:
              columns: full
              rows: 4
            header:
              show: true
              title: Traffic, last 24 hours
              show_states: false
            graph_span: 24h
            apex_config:
              chart:
                height: 200
              legend:
                show: true
                position: bottom
              stroke:
                width: 2
            yaxis:
              - id: aircraft
                min: 0
                decimals: 0
              - id: messages
                opposite: true
                min: 0
                decimals: 0
            series:
              - entity: sensor.piaware_192_168_1_50_aircraft
                name: Aircraft
                yaxis_id: aircraft
                color: "#085DAD"
                type: area
                opacity: 0.25
                group_by: &every10min
                  func: avg
                  duration: 10min
              - entity: sensor.piaware_192_168_1_50_aircraft_with_position
                name: With position
                yaxis_id: aircraft
                color: "#2e7d32"
                type: line
                group_by: *every10min
              - entity: sensor.piaware_192_168_1_50_message_rate
                name: Messages/s
                yaxis_id: messages
                color: "#7a4fb0"
                type: line
                group_by: *every10min

          # Signal, noise and range over 7 days (mini-graph-card), side by side.
          - type: grid
            columns: 2
            square: false
            grid_options:
              columns: full
            cards:
              # Signal and noise over 7 days (mini-graph-card).
              - type: custom:mini-graph-card
                name: Signal and noise, 7 days
                icon: mdi:signal
                hours_to_show: 168
                points_per_hour: 1
                aggregate_func: avg
                group_by: hour
                line_width: 2
                show:
                  fill: false
                  legend: true
                  labels: false
                  points: false
                  state: true
                entities:
                  - entity: sensor.piaware_192_168_1_50_signal
                    name: Signal
                    color: "#00897b"
                  - entity: sensor.piaware_192_168_1_50_noise
                    name: Noise
                    color: "#9e9e9e"
                  - entity: sensor.piaware_192_168_1_50_peak_signal
                    name: Peak
                    color: "#e0a100"

              # Range over 7 days: the farthest aircraft of each hour (mini-graph-card).
              - type: custom:mini-graph-card
                name: Range, 7 days
                icon: mdi:map-marker-distance
                hours_to_show: 168
                points_per_hour: 1
                aggregate_func: max
                group_by: hour
                line_width: 2
                lower_bound: 0
                show:
                  fill: fade
                  legend: false
                  labels: false
                  points: false
                  state: true
                entities:
                  - entity: sensor.piaware_192_168_1_50_range
                    color: "#e0a100"
```

## Notes

- **The SkyAware Card's own settings** (range rings, trail length, refresh rate, internet lookups, its optional
  monitor service) are in [its README](https://github.com/jchisholm59/adsb-monitor#card-options).
- **The PiAware icon** is there for any icon field: `piaware:logo`, the CSI monitor with the radar, in one colour
  that follows your theme. For the dashboard in the sidebar: **Settings → Dashboards**, the dashboard, **Icon**:
  `piaware:logo`. Restart Home Assistant once after installing or updating the integration, and reload the page.
- **On a phone**, the sections view stacks the cards: the pills and tiles come first, then the map.
- **The Problem sensor** (`binary_sensor.piaware_192_168_1_50_problem`) is on when any of the four pills is not
  green: one automation can tell you, with its `problems` attribute saying which and why.

[← Back to the README](../README.md)
