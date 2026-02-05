"""Redeem command handler for JustRedeem plugin."""

import logging
from endstone.command import CommandSender
from endstone import Player
from endstone.plugin import Plugin

logger = logging.getLogger("JustRedeem")


class RedeemCommandHandler:
    """Handler for /redeem command and subcommands."""

    def __init__(
        self,
        config_manager,
        code_manager,
        history_manager,
        reward_executor,
        redeem_form,
        info_form,
        history_form,
        admin_forms,
        plugin: Plugin
    ):
        """Initialize redeem command handler.
        
        Args:
            config_manager: Configuration manager
            code_manager: Code storage manager
            history_manager: History manager
            reward_executor: Reward executor
            redeem_form: Redeem form instance
            info_form: Info form instance
            history_form: History form instance
            admin_forms: Admin forms instance
            plugin: Plugin instance
        """
        self.config = config_manager
        self.codes = code_manager
        self.history = history_manager
        self.rewards = reward_executor
        self.redeem_form = redeem_form
        self.info_form = info_form
        self.history_form = history_form
        self.admin_forms = admin_forms
        self.plugin = plugin

    def handle(self, sender: CommandSender, args: list[str]) -> bool:
        """Handle /redeem command.
        
        Args:
            sender: Command sender
            args: Command arguments
            
        Returns:
            True if command handled
        """
        try:
            # Robust argument parsing: join all args and re-split to handle 'message' type args
            # which might come as a single string (e.g., ["info CMD1"])
            clean_args = " ".join(args).split()

            # No args: show redeem form (player only)
            if not clean_args:
                return self._handle_no_args(sender)
            
            subcommand = clean_args[0].lower()
            
            # /redeem manage - Admin panel
            if subcommand == "manage":
                return self._handle_manage(sender)
            
            # /redeem reload - Reload config
            if subcommand == "reload":
                return self._handle_reload(sender)
            
            # /redeem info <code> - Show code info
            if subcommand == "info":
                if len(clean_args) < 2:
                    sender.send_message(self.config.get_message("code_not_found"))
                    return True
                # Join remaining args to support codes with spaces
                code_str = " ".join(clean_args[1:])
                return self._handle_info(sender, code_str)
            
            # /redeem history - Show player history
            if subcommand == "history":
                return self._handle_history(sender)
            
            # /redeem <code> - Attempt to redeem (join args for spaces)
            code_str = " ".join(clean_args)
            return self._handle_redeem(sender, code_str)
            
        except Exception as e:
            logger.error(f"Error in redeem command: {e}", exc_info=True)
            sender.send_message("§c[JustRedeem] An error occurred.")
            return True

    def _handle_no_args(self, sender: CommandSender) -> bool:
        """Handle /redeem with no arguments - show form."""
        if not isinstance(sender, Player):
            sender.send_message(self.config.get_message("player_only"))
            return True
        
        if not sender.has_permission("just.redeem.use"):
            sender.send_message(self.config.get_message("no_permission"))
            return True
        
        self.redeem_form.show(sender)
        return True

    def _handle_manage(self, sender: CommandSender) -> bool:
        """Handle /redeem manage - show admin panel."""
        if not isinstance(sender, Player):
            sender.send_message(self.config.get_message("player_only"))
            return True
        
        if not sender.has_permission("just.redeem.manage"):
            sender.send_message(self.config.get_message("no_permission"))
            return True
        
        self.admin_forms.show_main(sender)
        return True

    def _handle_reload(self, sender: CommandSender) -> bool:
        """Handle /redeem reload - reload configuration."""
        if not sender.has_permission("just.redeem.manage"):
            sender.send_message(self.config.get_message("no_permission"))
            return True
        
        try:
            self.config.reload()
            self.codes.reload()
            self.history.reload()
            sender.send_message(self.config.get_message("reload_success"))
        except Exception as e:
            logger.error(f"Error reloading: {e}")
            sender.send_message(self.config.get_message("reload_error"))
        
        return True

    def _handle_info(self, sender: CommandSender, code_str: str) -> bool:
        """Handle /redeem info <code> - show code info."""
        if not isinstance(sender, Player):
            # Console can also see info
            code = self.codes.get_code(code_str)
            if not code:
                sender.send_message(self.config.get_message("code_not_found"))
                return True
            
            # Show text info for console
            sender.send_message(f"§6=== Code Info: {code.code} ===")
            sender.send_message(f"§eStatus: {code.get_status_text()}")
            
            if code.rewards:
                sender.send_message("§eRewards:")
                for r in code.rewards:
                    name = r.reward_name if r.reward_name else f"{r.reward_type}: {r.reward_value}"
                    sender.send_message(f"  - {name}")
            else:
                sender.send_message("§eRewards: None")

            sender.send_message(f"§eExpiration: §f{code.get_expiration_text()}")
            sender.send_message(f"§eUsage: §f{code.usage_count}/{code.get_remaining_uses()}")
            sender.send_message(f"§eBroadcast: §f{'Yes' if code.broadcast else 'No'}")
            return True
        
        if not sender.has_permission("just.redeem.info"):
            sender.send_message(self.config.get_message("no_permission"))
            return True
        
        self.info_form.show(sender, code_str)
        return True

    def _handle_history(self, sender: CommandSender) -> bool:
        """Handle /redeem history - show player history."""
        if not isinstance(sender, Player):
            sender.send_message(self.config.get_message("player_only"))
            return True
        
        if not sender.has_permission("just.redeem.history"):
            sender.send_message(self.config.get_message("no_permission"))
            return True
        
        self.history_form.show(sender)
        return True

    def _handle_redeem(self, sender: CommandSender, code_str: str) -> bool:
        """Handle /redeem <code> - attempt to redeem."""
        if not isinstance(sender, Player):
            sender.send_message(self.config.get_message("player_only"))
            return True
        
        if not sender.has_permission("just.redeem.use"):
            sender.send_message(self.config.get_message("no_permission"))
            return True
        
        # Get code
        code = self.codes.get_code(code_str)
        if not code:
            sender.send_message(self.config.get_message("redeem_invalid"))
            return True
        
        # Check if can redeem
        can_redeem, reason = code.can_redeem(sender.name)
        
        if not can_redeem:
            if reason == "disabled":
                sender.send_message(self.config.get_message("redeem_disabled"))
            elif reason == "expired":
                sender.send_message(self.config.get_message("redeem_expired"))
            elif reason == "limit_reached":
                sender.send_message(self.config.get_message("redeem_limit_reached"))
            elif reason == "already_used":
                sender.send_message(self.config.get_message("redeem_already_used"))
            else:
                sender.send_message(self.config.get_message("redeem_invalid"))
            return True
        
        # Execute all rewards
        success = self.rewards.execute_all(sender, code.rewards)
        
        if success:
            # Record usage
            self.codes.record_redemption(code_str, sender.name)
            
            # Get reward description
            reward_desc = code.get_all_reward_names()
            
            # Add to history
            self.history.add_entry(sender.name, code.code, reward_desc)
            
            # Send success message
            sender.send_message(self.config.get_message("redeem_success", rewards=reward_desc))
            
            # Broadcast if enabled
            if code.broadcast:
                broadcast_msg = self.config.get_message(
                    "broadcast_redeem",
                    player=sender.name,
                    rewards=reward_desc
                )
                self.plugin.server.broadcast_message(broadcast_msg)
        else:
            sender.send_message("§c[JustRedeem] Failed to execute reward.")
        
        return True
