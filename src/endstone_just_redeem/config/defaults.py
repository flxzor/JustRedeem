"""Default configuration for JustRedeem plugin."""

DEFAULT_CONFIG = {
    "general": {
        "prefix": "§6[JustRedeem]§r"
    },
    "messages": {
        "redeem_success": "{prefix} §aCode redeemed successfully! You received: {rewards}",
        "redeem_invalid": "{prefix} §cInvalid or unknown code.",
        "redeem_expired": "{prefix} §cThis code has expired.",
        "redeem_already_used": "{prefix} §cYou have already used this code.",
        "redeem_limit_reached": "{prefix} §cThis code has reached its usage limit.",
        "redeem_disabled": "{prefix} §cThis code is currently disabled.",
        "broadcast_redeem": "§e{player} just redeemed and received: {rewards}!",
        "no_permission": "{prefix} §cYou don't have permission to use this command.",
        "player_only": "{prefix} §cThis command can only be used by players.",
        "reload_success": "{prefix} §aConfiguration and codes reloaded successfully!",
        "reload_error": "{prefix} §cFailed to reload configuration.",
        "code_not_found": "{prefix} §cCode not found.",
        "history_empty": "{prefix} §7You haven't redeemed any codes yet."
    }
}

DEFAULT_CONFIG_TOML = '''# JustRedeem Configuration

[general]
# Prefix for all plugin messages
prefix = "§6[JustRedeem]§r"

[messages]
# Message when redemption is successful. Placeholders: {prefix}, {rewards}
redeem_success = "{prefix} §aCode redeemed successfully! You received: {rewards}"

# Message when code is invalid
redeem_invalid = "{prefix} §cInvalid or unknown code."

# Message when code has expired
redeem_expired = "{prefix} §cThis code has expired."

# Message when player has already used the code
redeem_already_used = "{prefix} §cYou have already used this code."

# Message when code has reached usage limit
redeem_limit_reached = "{prefix} §cThis code has reached its usage limit."

# Message when code is disabled
redeem_disabled = "{prefix} §cThis code is currently disabled."

# Broadcast message when player redeems. Placeholders: {player}, {rewards}
broadcast_redeem = "§e{player} just redeemed and received: {rewards}!"

# No permission message
no_permission = "{prefix} §cYou don't have permission to use this command."

# Player only message
player_only = "{prefix} §cThis command can only be used by players."

# Reload success message
reload_success = "{prefix} §aConfiguration and codes reloaded successfully!"

# Reload error message
reload_error = "{prefix} §cFailed to reload configuration."

# Code not found message
code_not_found = "{prefix} §cCode not found."

# Empty history message
history_empty = "{prefix} §7You haven't redeemed any codes yet."
'''
