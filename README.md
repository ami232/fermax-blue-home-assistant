# Fermax Blue Home Assistant Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/custom-components/hacs)

A Home Assistant custom component to integrate Fermax Blue intercoms.

Based on the excellent work from [marcosav/fermax-blue-intercom](https://github.com/marcosav/fermax-blue-intercom).

## Features

- **Lock Entities**: Each door in your Fermax Blue system appears as a lock entity. Unlock to open the door.
- **Button Entities**: Direct button controls for opening doors and calling F1.
- **Multiple Devices**: Supports multiple intercoms/pairings in your account.
- **Auto Refresh**: Automatically refreshes authentication tokens.

## Installation

### HACS (Recommended)

1. Open HACS in Home Assistant
2. Click on "Integrations"
3. Click the three dots in the top right corner
4. Select "Custom repositories"
5. Add the repository URL: `https://github.com/ami232/fermax-blue-home-assistant`
6. Select category "Integration"
7. Click "Add"
8. Search for "Fermax Blue" and install it
9. Restart Home Assistant

### Manual Installation

1. Copy the `custom_components/fermax_blue` folder to your Home Assistant's `custom_components` directory.
2. Restart Home Assistant.

## Configuration

1. Go to **Settings** → **Devices & Services** → **Add Integration**
2. Search for "Fermax Blue"
3. Enter your Fermax Blue account credentials (email and password)
4. The integration will discover your devices and create entities

## Entities

### Lock Entities

Each visible door creates a lock entity:

- **Locked State**: The door is in its normal closed state
- **Unlock Action**: Opens the door (sends the open command)
- The lock automatically returns to "locked" state after 5 seconds

### Button Entities

- **Open [Door Name]**: Button to directly open a specific door
- **F1**: Button to call the F1 function on the intercom

## Automation Examples

### Open door from a button press

```yaml
automation:
  - alias: "Open main door from button"
    trigger:
      - platform: state
        entity_id: binary_sensor.doorbell_button
        to: "on"
    action:
      - service: lock.unlock
        target:
          entity_id: lock.fermax_blue_main_door
```

### Open door with a voice command (Google Home / Alexa)

Once the lock entity is exposed to your voice assistant, you can say:
- "Hey Google, unlock the main door"
- "Alexa, unlock the main door"

## Troubleshooting

### Authentication Issues

If you see authentication errors:

1. Verify your credentials work in the official Fermax Blue app
2. Check that your account is properly set up with device pairings
3. Try removing and re-adding the integration

### No Devices Found

If no devices are found:

1. Ensure you have at least one device paired in the Fermax Blue app
2. The device must be properly configured and online

### Connection Errors

The integration uses the Fermax Blue cloud servers. Ensure:

1. Your Home Assistant instance has internet access
2. The Fermax Blue servers are online (test with the official app)

## API Notes

This integration uses the same API as the Fermax Blue mobile app:

- Authentication: OAuth2 with password grant
- Endpoints: `https://pro-duoxme.fermax.io`
- Token refresh: Automatic when expired

## Credits

- [marcosav](https://github.com/marcosav) for the original [fermax-blue-intercom](https://github.com/marcosav/fermax-blue-intercom) script
- Contributors to the original project


## Disclaimer

This is an unofficial integration and is not affiliated with Fermax. Use at your own risk.
