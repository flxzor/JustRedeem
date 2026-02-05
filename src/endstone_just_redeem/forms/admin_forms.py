"""Admin management forms for JustRedeem plugin."""

import logging
from endstone.form import ActionForm, ModalForm, TextInput, Toggle, Dropdown
from endstone.plugin import Plugin
from endstone import Player

logger = logging.getLogger("JustRedeem")


class AdminForms:
    """Admin panel for managing redeem codes."""

    def __init__(self, config_manager, code_manager, plugin: Plugin):
        """Initialize AdminForms.
        
        Args:
            config_manager: Configuration manager
            code_manager: Code storage manager
            plugin: Plugin instance
        """
        self.config = config_manager
        self.codes = code_manager
        self.plugin = plugin

    def show_main(self, player: Player):
        """Show the main admin panel.
        
        Args:
            player: Player instance
        """
        if not player.has_permission("just.redeem.manage"):
            player.send_message(self.config.get_message("no_permission"))
            return

        stats = self.codes.get_statistics()
        
        content = (
            f"§eTotal Codes: §f{stats['total_codes']}\n"
            f"§eActive: §a{stats['active_codes']} §7| "
            f"§eExpired: §7{stats['expired_codes']} §7| "
            f"§eDisabled: §c{stats['disabled_codes']}\n"
            f"§eTotal Redemptions: §f{stats['total_redemptions']}"
        )

        form = ActionForm(
            title="§lJustRedeem Admin",
            content=content,
            on_submit=self._handle_main_submit
        )

        form.add_button("§l§2Create Code", icon="textures/ui/color_plus")
        form.add_button("§l§eList Codes", icon="textures/ui/book_edit_default")
        form.add_button("§l§3Statistics", icon="textures/items/map_filled")
        form.add_button("§l§6Reload", icon="textures/ui/refresh")
        form.add_button("§l§4Close", icon="textures/ui/cancel")

        player.send_form(form)

    def _handle_main_submit(self, player: Player, index: int):
        """Handle main panel submission."""
        if index == 0:
            self._show_create_code(player)
        elif index == 1:
            self._show_list_codes(player)
        elif index == 2:
            self._show_statistics(player)
        elif index == 3:
            self._handle_reload(player)
        # else: close

    # ==================== CREATE CODE ====================

    # ==================== CREATE CODE FLOW (DRAFT HUB) ====================

    def _show_create_code(self, player: Player, draft=None):
        """Show the create code draft hub."""
        # Initialize draft if new
        if draft is None:
            draft = {
                "code": "",
                "usage_limit": "1",
                "expiration": "",
                "active": True,
                "broadcast": False,
                "rewards": []
            }
            # Auto-generate code initially but allow edit
            draft["code"] = self.codes.generate_random_code()

        # Build content
        code_display = draft["code"] if draft["code"] else "§7[Not Set]"
        rewards_count = len(draft["rewards"])
        
        rewards_list = ""
        for i, r in enumerate(draft["rewards"]):
            reward_name = r.get("reward_name") if r.get("reward_name") else f"{r.get('reward_type')}: {r.get('reward_value')}"
            rewards_list += f"§f- {reward_name}\n"
        
        if not rewards_list:
            rewards_list = "§7- None (Add at least 1 reward)\n"

        content = (
            f"§l§eDraft Code: §f{code_display}\n\n"
            f"§eSettings:\n"
            f"§7- Usage Limit: {draft['usage_limit']}\n"
            f"§7- Expiration: {draft['expiration'] if draft['expiration'] else 'Never'}\n"
            f"§7- Active: {'Yes' if draft['active'] else 'No'}\n\n"
            f"§eCurrent Rewards ({rewards_count}):\n"
            f"{rewards_list}\n"
            f"§7Configure code details and add rewards below."
        )
        
        form = ActionForm(
            title="§l§2Create Code Wizard",
            content=content,
            on_submit=lambda p, i: self._handle_draft_hub_action(p, i, draft)
        )
        
        form.add_button("§l§eEdit Details", icon="textures/ui/editIcon")
        form.add_button("§l§aAdd Reward", icon="textures/ui/color_plus")
        form.add_button("§l§2Create Code", icon="textures/ui/confirm")
        form.add_button("§l§cCancel", icon="textures/ui/cancel")
        
        player.send_form(form)

    def _handle_draft_hub_action(self, player: Player, index: int, draft):
        """Handle draft hub actions."""
        if index == 0:  # Edit Details
            self._show_draft_details(player, draft)
        elif index == 1:  # Add Reward
            self._show_draft_add_reward(player, draft)
        elif index == 2:  # Create Code
            self._finalize_create_code(player, draft)
        else:  # Cancel
            self.show_main(player)

    def _show_draft_details(self, player: Player, draft):
        """Show form to edit draft details."""
        form = ModalForm(
            title="§l§eEdit Code Details",
            submit_button="§2Save",
            on_submit=lambda p, d: self._handle_draft_details(p, d, draft),
            on_close=lambda p: self._show_create_code(p, draft)
        )
        
        form.add_control(TextInput(
            label="Code (leave empty to auto-generate):",
            placeholder="WELCOME2026",
            default_value=draft["code"]
        ))
        
        form.add_control(TextInput(
            label="Usage Limit (1=one-time, 0=unlimited):",
            placeholder="1",
            default_value=str(draft["usage_limit"])
        ))
        
        form.add_control(TextInput(
            label="Expiration (7d/24h or dd/mm/yyyy, empty=never):",
            placeholder="7d or 31/12/2026",
            default_value=draft["expiration"]
        ))
        
        form.add_control(Toggle(
            label="Active",
            default_value=draft["active"]
        ))
        
        form.add_control(Toggle(
            label="Broadcast on redeem",
            default_value=draft["broadcast"]
        ))
        
        player.send_form(form)

    def _handle_draft_details(self, player: Player, data, draft):
        """Handle saving draft details."""
        if not data:
            self._show_create_code(player, draft)
            return
        
        # Parse data if string
        try:
            import json
            if isinstance(data, str):
                data = json.loads(data)
        except Exception:
            pass

        # Update draft
        if len(data) > 0:
            draft["code"] = str(data[0]).strip().upper()
        if not draft["code"]:
             draft["code"] = self.codes.generate_random_code()
             
        draft["usage_limit"] = data[1] if data[1] else "1"
        draft["expiration"] = str(data[2]).strip()
        draft["active"] = bool(data[3])
        draft["broadcast"] = bool(data[4])
        
        self._show_create_code(player, draft)

    def _show_draft_add_reward(self, player: Player, draft):
        """Show form to add reward to draft."""
        form = ModalForm(
            title="§l§aAdd Reward to Draft",
            submit_button="§2Add",
            on_submit=lambda p, d: self._handle_draft_add_reward(p, d, draft),
            on_close=lambda p: self._show_create_code(p, draft)
        )
        
        form.add_control(TextInput(
            label="Reward Name (display text):",
            placeholder="5x Diamond",
            default_value=""
        ))
        
        form.add_control(Dropdown(
            label="Reward Type:",
            options=["Command", "Item", "Experience", "Custom"],
            default_index=0
        ))
        
        form.add_control(TextInput(
            label="Reward Value:",
            placeholder="give {player} diamond 5",
            default_value=""
        ))
        
        player.send_form(form)

    def _handle_draft_add_reward(self, player: Player, data, draft):
        """Handle adding reward to draft."""
        if not data:
            self._show_create_code(player, draft)
            return
        
        # Parse data if string
        try:
            import json
            if isinstance(data, str):
                data = json.loads(data)
        except Exception:
            pass

        reward_name = str(data[0]).strip()
        reward_type_idx = int(data[1])
        reward_value = str(data[2]).strip()
        
        if not reward_value:
            player.send_message("§c[JustRedeem] Reward value cannot be empty!")
            self._show_draft_add_reward(player, draft)
            return

        reward_types = ["command", "item", "exp", "custom"]
        reward_type = reward_types[reward_type_idx] if reward_type_idx < len(reward_types) else "command"
        
        # Add to draft rewards
        draft["rewards"].append({
            "reward_type": reward_type,
            "reward_value": reward_value,
            "reward_name": reward_name
        })
        
        self._show_create_code(player, draft)

    def _finalize_create_code(self, player: Player, draft):
        """Finalize and create the code."""
        # Validation
        if not draft["rewards"]:
            player.send_message("§c[JustRedeem] You must add at least one reward!")
            self._show_create_code(player, draft)
            return

        code_str = draft["code"]
        if not code_str:
            code_str = self.codes.generate_random_code()

        if self.codes.get_code(code_str):
            player.send_message(f"§c[JustRedeem] Code '{code_str}' already exists!")
            draft["code"] = "" # Reset invalid code
            self._show_create_code(player, draft)
            return

        try:
            # Parse limits
            usage_limit = int(draft["usage_limit"]) if draft["usage_limit"] else 1
            expiration = draft["expiration"] if draft["expiration"] else None
            
            # Create code
            code = self.codes.create_code(
                code=code_str,
                rewards=draft["rewards"],
                usage_limit=usage_limit,
                expiration=expiration,
                active=draft["active"],
                broadcast=draft["broadcast"]
            )
            
            player.send_message(f"§a[JustRedeem] Code '{code.code}' created with {len(draft['rewards'])} rewards!")
            self.show_main(player)
            
        except Exception as e:
            logger.error(f"Error creating code: {e}")
            player.send_message("§c[JustRedeem] Failed to create code.")
            self.show_main(player)

    # ==================== LIST CODES ====================

    def _show_list_codes(self, player: Player, filter_type: str = "all", page: int = 0):
        """Show list of codes with filter and pagination."""
        # Get codes based on filter
        if filter_type == "active":
            codes = self.codes.get_active_codes()
        elif filter_type == "expired":
            codes = self.codes.get_expired_codes()
        elif filter_type == "disabled":
            codes = self.codes.get_disabled_codes()
        else:
            codes = self.codes.get_all_codes()
        
        # Sort by created date (newest first)
        codes.sort(key=lambda c: c.created_at, reverse=True)
        
        # Pagination
        per_page = 8
        total_pages = max(1, (len(codes) + per_page - 1) // per_page)
        page = min(max(0, page), total_pages - 1)
        
        start = page * per_page
        end = min(start + per_page, len(codes))
        page_codes = codes[start:end]
        
        # Filter display
        filter_labels = {
            "all": "All",
            "active": "§aActive",
            "expired": "§7Expired",
            "disabled": "§cDisabled"
        }
        
        content = (
            f"§eFilter: {filter_labels.get(filter_type, 'All')}\n"
            f"§7Total: {len(codes)} | Page {page + 1}/{total_pages}"
        )
        
        form = ActionForm(
            title="List Codes",
            content=content,
            on_submit=lambda p, i: self._handle_list_action(p, i, filter_type, page, page_codes, len(codes), total_pages)
        )
        
        # Filter buttons
        form.add_button("§lFilter", icon="textures/ui/magnifyingGlass")
        
        # Code buttons
        for code in page_codes:
            status_icon = code.get_status_icon()
            remaining = code.get_remaining_uses()
            form.add_button(
                f"{status_icon} {code.code}\n§eUses: {code.usage_count}/{remaining}",
                icon="textures/items/map_filled"
            )
        
        # Navigation
        if page > 0:
            form.add_button("§lPrevious", icon="textures/ui/arrow_left")
        if page < total_pages - 1:
            form.add_button("§lNext", icon="textures/ui/arrow_right")
        
        form.add_button("§lBack", icon="textures/ui/back_button_default")
        
        player.send_form(form)

    def _handle_list_action(self, player: Player, index: int, filter_type: str, page: int, page_codes: list, total_codes: int, total_pages: int):
        """Handle list codes actions."""
        if index == 0:  # Filter
            self._show_filter_menu(player)
            return
        
        # Calculate button positions
        code_count = len(page_codes)
        code_end = 1 + code_count
        
        # Check if it's a code button
        if 1 <= index < code_end:
            code_idx = index - 1
            if code_idx < len(page_codes):
                self._show_code_actions(player, page_codes[code_idx])
            return
        
        # Navigation buttons
        nav_index = index - code_end
        nav_buttons = []
        if page > 0:
            nav_buttons.append("prev")
        if page < total_pages - 1:
            nav_buttons.append("next")
        nav_buttons.append("back")
        
        if nav_index < len(nav_buttons):
            action = nav_buttons[nav_index]
            if action == "prev":
                self._show_list_codes(player, filter_type, page - 1)
            elif action == "next":
                self._show_list_codes(player, filter_type, page + 1)
            elif action == "back":
                self.show_main(player)

    def _show_filter_menu(self, player: Player):
        """Show filter selection menu."""
        form = ActionForm(
            title="Filter",
            content="Select a filter to display codes:",
            on_submit=lambda p, i: self._handle_filter_select(p, i)
        )
        
        form.add_button("§lAll", icon=None)
        form.add_button("§l§aActive", icon=None)
        form.add_button("§l§6Expired", icon=None)
        form.add_button("§l§cDisabled", icon=None)
        form.add_button("§lBack", icon="textures/ui/back_button_default")
        
        player.send_form(form)

    def _handle_filter_select(self, player: Player, index: int):
        """Handle filter selection."""
        filters = ["all", "active", "expired", "disabled", "back"]
        if index < len(filters):
            filter_type = filters[index]
            if filter_type == "back":
                self._show_list_codes(player)
            else:
                self._show_list_codes(player, filter_type)

    # ==================== CODE ACTIONS ====================

    def _show_code_actions(self, player: Player, code):
        """Show actions for a specific code."""
        status_text = code.get_status_text()
        toggle_text = "§cDisable" if code.active else "§aEnable"
        toggle_icon = "textures/ui/offline" if code.active else "textures/ui/online"
        
        # Build rewards display
        rewards_display = code.get_all_reward_names()
        rewards_count = len(code.rewards) if code.rewards else 0
        
        content = (
            f"§l§eCode: §f{code.code}\n\n"
            f"§eStatus: {code.get_status_icon()} {status_text}\n"
            f"§eRewards ({rewards_count}): §f{rewards_display}\n"
            f"§eUsage: §f{code.usage_count}/{code.get_remaining_uses()}\n"
            f"§eExpiration: §f{code.get_expiration_text()}\n"
            f"§eBroadcast: §f{'Yes' if code.broadcast else 'No'}"
        )
        
        form = ActionForm(
            title=f"§l§6{code.code}",
            content=content,
            on_submit=lambda p, i: self._handle_code_action(p, i, code)
        )
        
        form.add_button("§lEdit Settings", icon="textures/ui/editIcon")
        form.add_button("§l§bManage Rewards", icon="textures/ui/icon_recipe_item")
        form.add_button(f"§l{toggle_text}", icon=toggle_icon)
        form.add_button("§l§cDelete", icon="textures/ui/cancel")
        form.add_button("§lBack", icon="textures/ui/back_button_default")
        
        player.send_form(form)

    def _handle_code_action(self, player: Player, index: int, code):
        """Handle code action selection."""
        if index == 0:  # Edit Settings
            self._show_edit_code(player, code)
        elif index == 1:  # Manage Rewards
            self._show_manage_rewards(player, code)
        elif index == 2:  # Toggle
            new_state = not code.active
            self.codes.update_code(code.code, active=new_state)
            status = "§aEnabled" if new_state else "§cDisabled"
            player.send_message(f"§a[JustRedeem] Code '{code.code}' {status}")
            # Refresh code data
            updated_code = self.codes.get_code(code.code)
            if updated_code:
                self._show_code_actions(player, updated_code)
            else:
                self._show_list_codes(player)
        elif index == 3:  # Delete
            self._show_delete_confirm(player, code)
        else:  # Back
            self._show_list_codes(player)

    # ==================== MANAGE REWARDS ====================

    def _show_manage_rewards(self, player: Player, code):
        """Show manage rewards form for a code."""
        rewards = code.rewards if code.rewards else []
        rewards_count = len(rewards)
        
        # Build rewards list display
        rewards_list = ""
        for i, reward in enumerate(rewards):
            reward_display = reward.reward_name if reward.reward_name else f"{reward.reward_type}: {reward.reward_value}"
            rewards_list += f"§f{i+1}. §e{reward.reward_type.title()} - §f{reward_display}\n"
        
        if not rewards_list:
            rewards_list = "§7No rewards configured\n"
        
        content = (
            f"§l§eCode: §f{code.code}\n\n"
            f"§eRewards ({rewards_count}):\n"
            f"{rewards_list}\n"
            f"§7Select an action below."
        )
        
        form = ActionForm(
            title=f"§l§bManage Rewards",
            content=content,
            on_submit=lambda p, i: self._handle_manage_rewards(p, i, code)
        )
        
        form.add_button("§l§aAdd Reward", icon="textures/ui/color_plus")
        
        # Add edit buttons for each reward
        for i, reward in enumerate(rewards):
            reward_name = reward.reward_name if reward.reward_name else f"{reward.reward_type}"
            form.add_button(f"§lEdit #{i+1}: {reward_name}", icon="textures/ui/editIcon")
        
        form.add_button("§lBack", icon="textures/ui/back_button_default")
        
        player.send_form(form)

    def _handle_manage_rewards(self, player: Player, index: int, code):
        """Handle manage rewards action."""
        rewards_count = len(code.rewards) if code.rewards else 0
        
        if index == 0:  # Add Reward
            self._show_add_reward(player, code)
        elif index <= rewards_count:  # Edit specific reward
            reward_index = index - 1
            self._show_edit_reward(player, code, reward_index)
        else:  # Back
            self._show_code_actions(player, code)

    def _show_add_reward(self, player: Player, code):
        """Show add reward form."""
        form = ModalForm(
            title="§l§aAdd Reward",
            submit_button="§2Add",
            on_submit=lambda p, d: self._handle_add_reward(p, d, code),
            on_close=lambda p: self._show_manage_rewards(p, code)
        )
        
        form.add_control(TextInput(
            label="Reward Name (display text for players):",
            placeholder="5x Diamond",
            default_value=""
        ))
        
        form.add_control(Dropdown(
            label="Reward Type:",
            options=["Command", "Item", "Experience", "Custom"],
            default_index=0
        ))
        
        form.add_control(TextInput(
            label="Reward Value:\n(Command: give {player} diamond 5)\n(Item: diamond:5)\n(Exp: 100)",
            placeholder="give {player} diamond 5",
            default_value=""
        ))
        
        player.send_form(form)

    def _handle_add_reward(self, player: Player, data, code):
        """Handle add reward form submission."""
        if not data:
            self._show_manage_rewards(player, code)
            return
        
        try:
            import json
            if isinstance(data, str):
                data = json.loads(data)
            
            from ..storage.code import RewardItem
            
            reward_name = str(data[0]).strip() if data[0] else ""
            reward_type_idx = int(data[1])
            reward_value = str(data[2]).strip()
            
            reward_types = ["command", "item", "exp", "custom"]
            reward_type = reward_types[reward_type_idx] if reward_type_idx < len(reward_types) else "command"
            
            if not reward_value:
                player.send_message("§c[JustRedeem] Reward value cannot be empty!")
                self._show_add_reward(player, code)
                return
            
            # Add new reward to list
            new_reward = RewardItem(
                reward_type=reward_type,
                reward_value=reward_value,
                reward_name=reward_name
            )
            
            # Get current rewards and append
            current_rewards = list(code.rewards) if code.rewards else []
            current_rewards.append(new_reward)
            
            # Update code
            self.codes.update_code(code.code, rewards=current_rewards)
            
            player.send_message(f"§a[JustRedeem] Reward added successfully!")
            
            # Refresh and show manage rewards
            updated_code = self.codes.get_code(code.code)
            if updated_code:
                self._show_manage_rewards(player, updated_code)
            else:
                self._show_list_codes(player)
                
        except Exception as e:
            logger.error(f"Error adding reward: {e}")
            player.send_message("§c[JustRedeem] Failed to add reward.")
            self._show_manage_rewards(player, code)

    def _show_edit_reward(self, player: Player, code, reward_index: int):
        """Show edit reward form."""
        if reward_index < 0 or reward_index >= len(code.rewards):
            self._show_manage_rewards(player, code)
            return
        
        reward = code.rewards[reward_index]
        
        reward_type_map = {"command": 0, "item": 1, "exp": 2, "custom": 3}
        reward_type_idx = reward_type_map.get(reward.reward_type, 0)
        
        form = ModalForm(
            title=f"§l§eEdit Reward #{reward_index + 1}",
            submit_button="§2Save",
            on_submit=lambda p, d: self._handle_edit_reward(p, d, code, reward_index),
            on_close=lambda p: self._show_manage_rewards(p, code)
        )
        
        form.add_control(TextInput(
            label="Reward Name (display text):",
            placeholder="5x Diamond",
            default_value=reward.reward_name
        ))
        
        form.add_control(Dropdown(
            label="Reward Type:",
            options=["Command", "Item", "Experience", "Custom"],
            default_index=reward_type_idx
        ))
        
        form.add_control(TextInput(
            label="Reward Value:",
            placeholder="give {player} diamond 5",
            default_value=reward.reward_value
        ))
        
        form.add_control(Toggle(
            label="§c Delete this reward",
            default_value=False
        ))
        
        player.send_form(form)

    def _handle_edit_reward(self, player: Player, data, code, reward_index: int):
        """Handle edit reward form submission."""
        if not data:
            self._show_manage_rewards(player, code)
            return
        
        try:
            import json
            if isinstance(data, str):
                data = json.loads(data)
            
            from ..storage.code import RewardItem
            
            reward_name = str(data[0]).strip() if data[0] else ""
            reward_type_idx = int(data[1])
            reward_value = str(data[2]).strip()
            delete_reward = bool(data[3])
            
            reward_types = ["command", "item", "exp", "custom"]
            reward_type = reward_types[reward_type_idx] if reward_type_idx < len(reward_types) else "command"
            
            # Get current rewards
            current_rewards = list(code.rewards) if code.rewards else []
            
            if delete_reward:
                # Delete this reward
                if len(current_rewards) <= 1:
                    player.send_message("§c[JustRedeem] Cannot delete the last reward!")
                    self._show_edit_reward(player, code, reward_index)
                    return
                
                current_rewards.pop(reward_index)
                player.send_message(f"§a[JustRedeem] Reward deleted!")
            else:
                # Update reward
                if not reward_value:
                    player.send_message("§c[JustRedeem] Reward value cannot be empty!")
                    self._show_edit_reward(player, code, reward_index)
                    return
                
                current_rewards[reward_index] = RewardItem(
                    reward_type=reward_type,
                    reward_value=reward_value,
                    reward_name=reward_name
                )
                player.send_message(f"§a[JustRedeem] Reward updated!")
            
            # Update code
            self.codes.update_code(code.code, rewards=current_rewards)
            
            # Refresh and show manage rewards
            updated_code = self.codes.get_code(code.code)
            if updated_code:
                self._show_manage_rewards(player, updated_code)
            else:
                self._show_list_codes(player)
                
        except Exception as e:
            logger.error(f"Error editing reward: {e}")
            player.send_message("§c[JustRedeem] Failed to edit reward.")
            self._show_manage_rewards(player, code)

    def _show_edit_code(self, player: Player, code):
        """Show edit code form."""
        # Get first reward for editing (or empty defaults)
        first_reward = code.rewards[0] if code.rewards else None
        reward_type = first_reward.reward_type if first_reward else "command"
        reward_value = first_reward.reward_value if first_reward else ""
        reward_name = first_reward.reward_name if first_reward else ""
        
        # Map reward type to index
        reward_type_map = {"command": 0, "item": 1, "exp": 2, "custom": 3}
        reward_type_idx = reward_type_map.get(reward_type, 0)
        
        form = ModalForm(
            title=f"§l§eEdit: {code.code}",
            submit_button="§2Save",
            on_submit=lambda p, d: self._handle_edit_code(p, d, code),
            on_close=lambda p: self._show_code_actions(p, code)
        )
        
        # Reward Name (display text)
        form.add_control(TextInput(
            label="Reward Name (display text for players):",
            placeholder="1x Diamond",
            default_value=reward_name
        ))
        
        # Reward Type dropdown
        form.add_control(Dropdown(
            label="Reward Type:",
            options=["Command", "Item", "Experience", "Custom"],
            default_index=reward_type_idx
        ))
        
        # Reward Value
        form.add_control(TextInput(
            label="Reward Value:",
            placeholder="give {player} diamond 5",
            default_value=reward_value
        ))
        
        # Usage Limit
        form.add_control(TextInput(
            label="Usage Limit (1=one-time, 0=unlimited):",
            placeholder="1",
            default_value=str(code.usage_limit)
        ))
        
        # Expiration (show current or empty)
        exp_display = ""
        if code.expiration:
            try:
                from datetime import datetime
                exp_time = datetime.fromisoformat(code.expiration.replace("Z", "+00:00"))
                exp_display = exp_time.strftime("%d/%m/%Y")
            except Exception:
                exp_display = ""
        
        form.add_control(TextInput(
            label="Expiration (7d/24h or dd/mm/yyyy, empty=never):",
            placeholder="7d or 31/12/2026",
            default_value=exp_display
        ))
        
        # Active toggle
        form.add_control(Toggle(
            label="Active",
            default_value=code.active
        ))
        
        # Broadcast toggle
        form.add_control(Toggle(
            label="Broadcast on redeem",
            default_value=code.broadcast
        ))
        
        player.send_form(form)

    def _handle_edit_code(self, player: Player, data, code):
        """Handle edit code form submission."""
        if not data:
            self._show_code_actions(player, code)
            return
        
        try:
            import json
            if isinstance(data, str):
                data = json.loads(data)
            
            reward_name = str(data[0]).strip() if data[0] else ""
            reward_type_idx = int(data[1])
            reward_value = str(data[2]).strip()
            usage_limit = int(data[3]) if data[3] else 1
            expiration = str(data[4]).strip() if data[4] else None
            active = bool(data[5])
            broadcast = bool(data[6])
            
            # Map reward type
            reward_types = ["command", "item", "exp", "custom"]
            reward_type = reward_types[reward_type_idx] if reward_type_idx < len(reward_types) else "command"
            
            # Validate reward value
            if not reward_value:
                player.send_message("§c[JustRedeem] Reward value cannot be empty!")
                self._show_edit_code(player, code)
                return
            
            # Update code with rewards list
            from ..storage.code import RewardItem
            rewards = [RewardItem(
                reward_type=reward_type,
                reward_value=reward_value,
                reward_name=reward_name
            )]
            
            self.codes.update_code(
                code.code,
                rewards=rewards,
                usage_limit=usage_limit,
                expiration=expiration,
                active=active,
                broadcast=broadcast
            )
            
            player.send_message(f"§a[JustRedeem] Code '{code.code}' updated successfully!")
            updated_code = self.codes.get_code(code.code)
            if updated_code:
                self._show_code_actions(player, updated_code)
            else:
                self._show_list_codes(player)
            
        except Exception as e:
            logger.error(f"Error editing code: {e}")
            player.send_message("§c[JustRedeem] Failed to edit code.")
            self._show_code_actions(player, code)

    def _show_delete_confirm(self, player: Player, code):
        """Show delete confirmation form."""
        form = ActionForm(
            title="§l§cConfirm Delete",
            content=f"Are you sure you want to delete code:\n§l{code.code}§r\n\n§cThis action cannot be undone!",
            on_submit=lambda p, i: self._handle_delete_confirm(p, i, code)
        )
        
        form.add_button("§l§cYes, Delete", icon="textures/ui/cancel")
        form.add_button("§lCancel", icon="textures/ui/back_button_default")
        
        player.send_form(form)

    def _handle_delete_confirm(self, player: Player, index: int, code):
        """Handle delete confirmation."""
        if index == 0:  # Confirm delete
            self.codes.delete_code(code.code)
            player.send_message(f"§a[JustRedeem] Code '{code.code}' deleted successfully!")
            self._show_list_codes(player)
        else:  # Cancel
            self._show_code_actions(player, code)

    # ==================== STATISTICS ====================

    def _show_statistics(self, player: Player):
        """Show statistics panel."""
        stats = self.codes.get_statistics()
        
        content_lines = [
            "§l§b=== Statistics ===\n\n",
            f"§eTotal Codes: §f{stats['total_codes']}\n",
            f"§eActive: §a{stats['active_codes']}\n",
            f"§eExpired: §7{stats['expired_codes']}\n",
            f"§eDisabled: §c{stats['disabled_codes']}\n\n",
            f"§eTotal Redemptions: §f{stats['total_redemptions']}\n\n"
        ]
        
        # Top codes
        if stats['top_codes']:
            content_lines.append("§l§eTop Redeemed Codes:\n")
            for i, code in enumerate(stats['top_codes'][:5], 1):
                content_lines.append(f"§a{i}. §f{code.code} §7({code.usage_count}x)\n")
        else:
            content_lines.append("§7No codes have been redeemed yet.\n")
        
        content = "".join(content_lines)
        
        form = ActionForm(
            title="§l§3Statistics",
            content=content,
            on_submit=lambda p, i: self.show_main(p)
        )
        
        form.add_button("§lBack", icon="textures/ui/back_button_default")
        
        player.send_form(form)

    # ==================== RELOAD ====================

    def _handle_reload(self, player: Player):
        """Handle reload action."""
        try:
            self.config.reload()
            self.codes.reload()
            player.send_message(self.config.get_message("reload_success"))
        except Exception as e:
            logger.error(f"Error reloading: {e}")
            player.send_message(self.config.get_message("reload_error"))
        
        self.show_main(player)
