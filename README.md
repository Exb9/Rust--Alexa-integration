# Rust+ to Alexa Bridge

A robust Python application running in Docker on a Raspberry Pi that bridges Rust+ game events (Smart Alarm) to Amazon Alexa via Webhook.

## Features

- **Real-time Detection**: Listens for Smart Alarm triggers via Rust+.
- **Alexa Integration**: Fires a webhook (e.g., VoiceMonkey) to trigger Alexa Routines.
- **Robustness**: Automatically reconnects to the Rust+ server if the connection drops.
- **Polling Fallback**: Handles servers that reject push subscriptions by polling the alarm state every 5 seconds.
- **Dockerized**: Easy deployment on Raspberry Pi (ARM64 supported).

## Setup

### Prerequisites

1.  **Rust+**: Pair your phone with the Rust server and get your `STEAM_ID` and `PLAYER_TOKEN` (e.g., using `@RustPlusBot` on Discord).
2.  **Smart Alarm**: Place a Smart Alarm in-game, pair it, and note its Entity ID.
3.  **Alexa Webhook**: Use a service like [VoiceMonkey](https://voicemonkey.io/) to creates a URL that triggers an Alexa Routine.

### Installation

1.  Clone this repository.
2.  Copy `.env.example` to `.env` and fill in your details:
    ```bash
    STEAM_ID=your_steam_id64
    RUST_TOKEN=your_player_token
    RUST_SERVER_IP=1.2.3.4
    RUST_PORT=28015
    ALARM_ENTITY_ID=12345678
    ALEXA_WEBHOOK_URL=https://api.voicemonkey.io/trigger...
    ```
3.  Build and run with Docker Compose:
    ```bash
    docker compose up --build -d
    ```

## Troubleshooting

- **"too_many_subscribers" Warning**: This is normal on some servers. The bot automatically switches to polling mode (5s interval) so you won't miss raid alerts.
- **Logs**: Check logs with `docker compose logs -f`.

## License

MIT
