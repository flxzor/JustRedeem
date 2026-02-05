"""Player redeem form for JustRedeem plugin."""

import logging
from endstone.form import ModalForm, ActionForm, TextInput
from endstone.plugin import Plugin
from endstone import Player

logger = logging.getLogger("JustRedeem")


class RedeemForm:
    """Form for players to redeem codes."""

    def __init__(self, config_manager, code_manager, history_manager, reward_executor, plugin: Plugin):
        """Initialize redeem form.
        
        Args:
            config_manager: Configuration manager
            code_manager: Code storage manager
            history_manager: History manager
            reward_executor: Reward executor
            plugin: Plugin instance
        """
        self.config = config_manager
        self.codes = code_manager
        self.history = history_manager
        self.rewards = reward_executor
        self.plugin = plugin

    def show(self, player: Player):
        """Show the code entry form.
        
        Args:
            player: Player to show form to
        """
        form = ModalForm(
            title="§l§2Redeem Code",
            submit_button="§2Redeem",
            on_submit=lambda p, data: self._handle_submit(p, data),
            on_close=lambda p: None
        )
        
        form.add_control(TextInput(
            label="Enter your redeem code:",
            placeholder="Example: WELCOME2026",
            default_value=""
        ))
        
        player.send_form(form)

    def _handle_submit(self, player: Player, data):
        """Handle form submission."""
        if not data:
            return
        
        try:
            import json
            if isinstance(data, str):
                data = json.loads(data)
            
            code_str = str(data[0]).strip().upper()
            
            if not code_str:
                player.send_message(self.config.get_message("redeem_invalid"))
                return
            
            # Get code
            code = self.codes.get_code(code_str)
            if not code:
                player.send_message(self.config.get_message("redeem_invalid"))
                return
            
            # Show preview form
            self._show_preview(player, code)
            
        except Exception as e:
            logger.error(f"Error handling redeem form: {e}")
            player.send_message("§c[JustRedeem] An error occurred.")

    def _show_preview(self, player: Player, code):
        """Show reward preview before confirming redemption.
        
        Args:
            player: Player
            code: RedeemCodeData object
        """
        # Check if can redeem first
        can_redeem, reason = code.can_redeem(player.name)
        
        # Use get_all_reward_names for display
        reward_desc = code.get_all_reward_names()
        
        if not can_redeem:
            # Show error info
            if reason == "disabled":
                status_msg = "§cThis code is currently disabled"
            elif reason == "expired":
                status_msg = "§cThis code has expired"
            elif reason == "limit_reached":
                status_msg = "§cThis code has reached its usage limit"
            elif reason == "already_used":
                status_msg = "§cYou have already used this code"
            else:
                status_msg = "§cInvalid code"
            
            content = (
                f"§l§eCode: §f{code.code}\n\n"
                f"§eReward: §f{reward_desc}\n\n"
                f"{status_msg}"
            )
            
            form = ActionForm(
                title="§l§cCannot Redeem",
                content=content,
                on_submit=lambda p, i: self.show(p) if i == 0 else None
            )
            form.add_button("§l§7Back", icon="textures/ui/back_button_default")
            form.add_button("§l§cClose", icon="textures/ui/cancel")
            
            player.send_form(form)
            return
        
        # Show preview for valid code
        content = (
            f"§l§eCode: §f{code.code}\n\n"
            f"§eReward you will receive:\n"
            f"§a- {reward_desc}\n\n"
            f"§7Click 'Redeem' to claim your reward."
        )
        
        form = ActionForm(
            title="§l§6Confirm Redemption",
            content=content,
            on_submit=lambda p, i: self._handle_preview_action(p, i, code)
        )
        
        form.add_button("§l§2Redeem", icon="textures/ui/confirm")
        form.add_button("§l§7Back", icon="textures/ui/back_button_default")
        form.add_button("§l§cClose", icon="textures/ui/cancel")
        
        player.send_form(form)

    def _handle_preview_action(self, player: Player, index: int, code):
        """Handle preview form action."""
        if index == 0:  # Redeem
            self._execute_redeem(player, code)
        elif index == 1:  # Back
            self.show(player)
        # else: Close - do nothing

    def _execute_redeem(self, player: Player, code):
        """Execute the redemption."""
        # Re-check if can redeem
        can_redeem, reason = code.can_redeem(player.name)
        
        if not can_redeem:
            if reason == "disabled":
                player.send_message(self.config.get_message("redeem_disabled"))
            elif reason == "expired":
                player.send_message(self.config.get_message("redeem_expired"))
            elif reason == "limit_reached":
                player.send_message(self.config.get_message("redeem_limit_reached"))
            elif reason == "already_used":
                player.send_message(self.config.get_message("redeem_already_used"))
            else:
                player.send_message(self.config.get_message("redeem_invalid"))
            return
        
        # Execute all rewards
        success = self.rewards.execute_all(player, code.rewards)
        
        if success:
            # Record usage
            self.codes.record_redemption(code.code, player.name)
            
            # Get reward description
            reward_desc = code.get_all_reward_names()
            
            # Add to history
            self.history.add_entry(player.name, code.code, reward_desc)
            
            # Send success message
            player.send_message(self.config.get_message("redeem_success", rewards=reward_desc))
            
            # Broadcast if enabled
            if code.broadcast:
                broadcast_msg = self.config.get_message(
                    "broadcast_redeem",
                    player=player.name,
                    rewards=reward_desc
                )
                self.plugin.server.broadcast_message(broadcast_msg)
        else:
            player.send_message("§c[JustRedeem] Failed to execute reward.")
