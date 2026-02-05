"""Player history form for JustRedeem plugin."""

import logging
from endstone.form import ActionForm
from endstone.plugin import Plugin
from endstone import Player

logger = logging.getLogger("JustRedeem")


class HistoryForm:
    """Form to display player's redeem history."""

    def __init__(self, config_manager, history_manager, plugin: Plugin):
        """Initialize history form.
        
        Args:
            config_manager: Configuration manager
            history_manager: History manager
            plugin: Plugin instance
        """
        self.config = config_manager
        self.history = history_manager
        self.plugin = plugin

    def show(self, player: Player, page: int = 0):
        """Show player's redeem history.
        
        Args:
            player: Player to show form to
            page: Page number (for pagination)
        """
        entries = self.history.get_history(player.name, limit=50)
        
        if not entries:
            player.send_message(self.config.get_message("history_empty"))
            return
        
        # Pagination
        per_page = 10
        total_pages = (len(entries) + per_page - 1) // per_page
        page = min(max(0, page), total_pages - 1)
        
        start = page * per_page
        end = min(start + per_page, len(entries))
        page_entries = entries[start:end]
        
        # Build content
        content_lines = [
            f"§l§eRedeem History ({len(entries)} total)\n",
            f"§7Page {page + 1}/{total_pages}\n\n"
        ]
        
        for entry in page_entries:
            content_lines.append(
                f"§a- {entry.code}\n"
                f"  §7{entry.get_display_date()}\n"
                f"  §f{entry.rewards}\n\n"
            )
        
        content = "".join(content_lines)
        
        form = ActionForm(
            title="§l§6Redeem History",
            content=content,
            on_submit=lambda p, i: self._handle_navigation(p, i, page, total_pages)
        )
        
        # Navigation buttons
        if page > 0:
            form.add_button("§lPrevious", icon="textures/ui/arrow_left")
        
        if page < total_pages - 1:
            form.add_button("§lNext", icon="textures/ui/arrow_right")
        
        form.add_button("§l§7Close", icon="textures/ui/cancel")
        
        player.send_form(form)

    def _handle_navigation(self, player: Player, index: int, current_page: int, total_pages: int):
        """Handle navigation button press."""
        # Calculate which button was pressed based on available buttons
        buttons = []
        if current_page > 0:
            buttons.append("prev")
        if current_page < total_pages - 1:
            buttons.append("next")
        buttons.append("close")
        
        if index >= len(buttons):
            return
        
        action = buttons[index]
        
        if action == "prev":
            self.show(player, current_page - 1)
        elif action == "next":
            self.show(player, current_page + 1)
        # else: close - do nothing
