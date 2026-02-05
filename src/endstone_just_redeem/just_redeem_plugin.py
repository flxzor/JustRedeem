"""JustRedeem - Code Redemption Plugin for Endstone."""

from endstone.plugin import Plugin
from endstone.command import Command, CommandSender
from endstone import Player
import logging

from .config import ConfigManager
from .storage import CodeManager, HistoryManager
from .commands import RedeemCommandHandler
from .forms import RedeemForm, InfoForm, HistoryForm, AdminForms
from .rewards import RewardExecutor

logger = logging.getLogger("JustRedeem")


class JustRedeemPlugin(Plugin):
    """Main plugin class for JustRedeem."""

    api_version = "0.5"

    commands = {
        "redeem": {
            "description": "Redeem a code or manage codes",
            "usages": [
                "/redeem [code: message]",
                "/redeem info [code: message]",
                "/redeem history",
                "/redeem manage",
                "/redeem reload"
            ],
            "permissions": ["just.redeem.use"]
        }
    }

    permissions = {
        "just.redeem.use": {
            "description": "Redeem codes using /redeem",
            "default": "true"
        },
        "just.redeem.info": {
            "description": "View code info with /redeem info",
            "default": "true"
        },
        "just.redeem.history": {
            "description": "View redeem history with /redeem history",
            "default": "true"
        },
        "just.redeem.manage": {
            "description": "Admin: manage codes with /redeem manage",
            "default": "op"
        }
    }

    def on_load(self):
        """Initialize plugin components when loaded."""
        self._data_folder = getattr(self, "data_folder", "./data/justredeem")
        
        # Initialize managers
        self.config_manager = ConfigManager(self._data_folder)
        self.code_manager = CodeManager(self._data_folder)
        self.history_manager = HistoryManager(self._data_folder)
        self.reward_executor = RewardExecutor(self)
        
        # Initialize forms
        self._init_forms()
        
        # Initialize command handler
        self.command_handler = RedeemCommandHandler(
            config_manager=self.config_manager,
            code_manager=self.code_manager,
            history_manager=self.history_manager,
            reward_executor=self.reward_executor,
            redeem_form=self.redeem_form,
            info_form=self.info_form,
            history_form=self.history_form,
            admin_forms=self.admin_forms,
            plugin=self
        )
        
        logger.info("JustRedeem plugin loaded successfully")

    def _init_forms(self):
        """Initialize all UI forms."""
        self.redeem_form = RedeemForm(
            self.config_manager,
            self.code_manager,
            self.history_manager,
            self.reward_executor,
            self
        )
        self.info_form = InfoForm(self.config_manager, self.code_manager, self)
        self.history_form = HistoryForm(self.config_manager, self.history_manager, self)
        self.admin_forms = AdminForms(self.config_manager, self.code_manager, self)

    def on_enable(self):
        """Start plugin systems when enabled."""
        logger.info("JustRedeem plugin enabled")

    def on_disable(self):
        """Stop plugin systems when disabled."""
        # Save any pending data
        try:
            self.code_manager.save_all()
            self.history_manager.save_all()
        except Exception as e:
            logger.error(f"Error saving data on disable: {e}")
        
        logger.info("JustRedeem plugin disabled")

    def on_command(self, sender: CommandSender, command: Command, args: list[str]) -> bool:
        """Handle plugin commands."""
        cmd_name = command.name.lower()

        if cmd_name == "redeem":
            return self.command_handler.handle(sender, args)

        return False
