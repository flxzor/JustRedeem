# JustRedeem
![GitHub Downloads (all releases)](https://img.shields.io/github/downloads/flxzor/JustRedeem/total)
![GitHub Release](https://img.shields.io/github/v/release/flxzor/JustRedeem)

A code redemption plugin for Endstone servers. Players can redeem codes to receive rewards, and admins can create and manage codes through an intuitive UI.

## Features

- **Player Commands**
  - `/redeem` - Open redeem form UI
  - `/redeem <code>` - Redeem a code directly
  - `/redeem info <code>` - View code information
  - `/redeem history` - View your redeem history

- **Admin Commands**
  - `/redeem manage` - Open admin dashboard UI
  - `/redeem reload` - Reload configuration and codes

- **Reward Types**
  - Command - Execute any server command
  - Item - Give items (format: `item_id:count`)
  - Experience - Give XP points
  - Custom - Custom commands

- **Code Features**
  - Usage limits (one-time, unlimited, or custom)
  - Expiration (duration like `7d`, `24h` or date `dd/mm/yyyy`, **UTC Time**) 
  - Enable/disable codes
  - Broadcast message when redeemed

## Permissions

| Permission | Description | Default |
|------------|-------------|---------|
| `just.redeem.use` | Redeem codes | true |
| `just.redeem.info` | View code info | true |
| `just.redeem.history` | View history | true |
| `just.redeem.manage` | Admin features | op |

## Installation

1. [Download from release](https://github.com/flxzor/JustRedeem/releases/latest)
2. Copy to server plugins folder
3. Restart server

## Configuration

Configuration is stored in `config.toml` and auto-generated on first run.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.