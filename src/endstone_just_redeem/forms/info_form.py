"""Code info form for JustRedeem plugin."""

import logging
from endstone.form import ActionForm
from endstone.plugin import Plugin
from endstone import Player

logger = logging.getLogger("JustRedeem")


class InfoForm:
    """Form to display code information."""

    def __init__(self, config_manager, code_manager, plugin: Plugin):
        """Initialize info form.
        
        Args:
            config_manager: Configuration manager
            code_manager: Code storage manager
            plugin: Plugin instance
        """
        self.config = config_manager
        self.codes = code_manager
        self.plugin = plugin

    def show(self, player: Player, code_str: str):
        """Show code information form.
        
        Args:
            player: Player to show form to
            code_str: Code identifier
        """
        code = self.codes.get_code(code_str)
        
        if not code:
            player.send_message(self.config.get_message("code_not_found"))
            return
        
        # Build content
        status_text = code.get_status_text()
        
        # Build rewards display
        rewards_list = ""
        if code.rewards:
            rewards_desc = []
            for i, r in enumerate(code.rewards):
                name = r.reward_name if r.reward_name else f"{r.reward_type}: {r.reward_value}"
                rewards_desc.append(f"§f- {name}")
            rewards_list = "\n".join(rewards_desc)
        else:
            rewards_list = "§f- No rewards"

        # Usage type
        if code.usage_limit == 0:
            usage_type = "Multi-use (Unlimited)"
        elif code.usage_limit == 1:
            usage_type = "One-time"
        else:
            usage_type = f"Limited ({code.usage_limit}x)"

        if player.is_op:
            content = (
                f"§l§eCode: §f{code.code}\n\n"
                f"§eStatus: {status_text}\n\n"
                f"§eRewards:\n{rewards_list}\n\n"
                f"§eUsage Type: §f{usage_type}\n"
                f"§eUsage Count: §f{code.usage_count}\n"
                f"§eRemaining: §f{code.get_remaining_uses()}\n\n"
                f"§eExpiration: §f{code.get_expiration_text()}\n"
                f"§eBroadcast: §f{'Yes' if code.broadcast else 'No'}"
            )
        else:
            content = (
                f"§l§eCode: §f{code.code}\n\n"
                f"§eStatus: {status_text}\n\n"
                f"§eRewards:\n{rewards_list}"
            )
        
        form = ActionForm(
            title=f"§l§6Info: {code.code}",
            content=content,
            on_submit=lambda p, i: None
        )
        
        form.add_button("§l§7Close", icon="textures/ui/cancel")
        
        player.send_form(form)
