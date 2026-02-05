"""Reward executor for JustRedeem plugin."""

import logging
from endstone.plugin import Plugin
from endstone import Player

logger = logging.getLogger("JustRedeem")


class RewardExecutor:
    """Executes rewards based on type and value."""

    def __init__(self, plugin: Plugin):
        """Initialize reward executor.
        
        Args:
            plugin: Plugin instance
        """
        self.plugin = plugin

    def _quote_player_name(self, name: str) -> str:
        """Quote player name if it contains spaces.
        
        Args:
            name: Player name
            
        Returns:
            Quoted name if contains spaces, otherwise original name
        """
        if " " in name:
            return f'"{name}"'
        return name

    def execute(self, player: Player, reward_type: str, reward_value: str) -> bool:
        """Execute a reward for a player.
        
        Args:
            player: Player to give reward to
            reward_type: Type of reward (command, item, exp, custom)
            reward_value: Reward value
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if reward_type == "command":
                return self._execute_command(player, reward_value)
            elif reward_type == "item":
                return self._execute_item(player, reward_value)
            elif reward_type == "exp":
                return self._execute_exp(player, reward_value)
            elif reward_type == "custom":
                return self._execute_custom(player, reward_value)
            else:
                logger.warning(f"Unknown reward type: {reward_type}")
                return False
        except Exception as e:
            logger.error(f"Error executing reward: {e}")
            return False

    def execute_all(self, player: Player, rewards: list) -> bool:
        """Execute all rewards for a player.
        
        Args:
            player: Player to give rewards to
            rewards: List of RewardItem objects
            
        Returns:
            True if all successful, False if any failed
        """
        if not rewards:
            logger.warning("No rewards to execute")
            return False
        
        success = True
        for reward in rewards:
            result = self.execute(
                player,
                reward.reward_type,
                reward.reward_value
            )
            if not result:
                success = False
        
        return success

    def _execute_command(self, player: Player, command: str) -> bool:
        """Execute a command as reward.
        
        Args:
            player: Player
            command: Command to execute (without leading /)
            
        Returns:
            True if successful
        """
        try:
            # Replace {player} placeholder with quoted name for spaces
            quoted_name = self._quote_player_name(player.name)
            cmd = command.replace("{player}", quoted_name)
            
            # Remove leading / if present
            if cmd.startswith("/"):
                cmd = cmd[1:]
            
            # Execute command as server
            self.plugin.server.dispatch_command(
                self.plugin.server.command_sender,
                cmd
            )
            
            logger.debug(f"Executed command reward for {player.name}: {cmd}")
            return True
        except Exception as e:
            logger.error(f"Error executing command reward: {e}")
            return False

    def _execute_item(self, player: Player, item_str: str) -> bool:
        """Execute an item reward.
        
        Args:
            player: Player
            item_str: Item string in format "ITEM_ID:COUNT" or "ITEM_ID"
            
        Returns:
            True if successful
        """
        try:
            # Parse item string
            parts = item_str.split(":")
            item_id = parts[0].strip()
            count = int(parts[1]) if len(parts) > 1 else 1
            
            # Use give command with quoted name for spaces
            quoted_name = self._quote_player_name(player.name)
            cmd = f"give {quoted_name} {item_id} {count}"
            self.plugin.server.dispatch_command(
                self.plugin.server.command_sender,
                cmd
            )
            
            logger.debug(f"Gave item reward to {player.name}: {item_id} x{count}")
            return True
        except Exception as e:
            logger.error(f"Error executing item reward: {e}")
            return False

    def _execute_exp(self, player: Player, exp_str: str) -> bool:
        """Execute an experience reward.
        
        Args:
            player: Player
            exp_str: Experience amount as string
            
        Returns:
            True if successful
        """
        try:
            exp_amount = int(exp_str)
            
            # Use xp command with quoted name for spaces
            quoted_name = self._quote_player_name(player.name)
            cmd = f"xp {exp_amount} {quoted_name}"
            self.plugin.server.dispatch_command(
                self.plugin.server.command_sender,
                cmd
            )
            
            logger.debug(f"Gave exp reward to {player.name}: {exp_amount}")
            return True
        except Exception as e:
            logger.error(f"Error executing exp reward: {e}")
            return False

    def _execute_custom(self, player: Player, custom_value: str) -> bool:
        """Execute a custom reward (same as command for now).
        
        Args:
            player: Player
            custom_value: Custom command to execute
            
        Returns:
            True if successful
        """
        return self._execute_command(player, custom_value)

    def get_reward_description(self, reward_type: str, reward_value: str) -> str:
        """Get a human-readable description of a reward.
        
        Args:
            reward_type: Type of reward
            reward_value: Reward value
            
        Returns:
            Human-readable description
        """
        if reward_type == "command":
            # Try to make command description more readable
            return reward_value.replace("{player}", "<player>")
        elif reward_type == "item":
            parts = reward_value.split(":")
            item_id = parts[0].strip()
            count = parts[1] if len(parts) > 1 else "1"
            return f"{count}x {item_id.replace('_', ' ').title()}"
        elif reward_type == "exp":
            return f"{reward_value} Experience Points"
        elif reward_type == "custom":
            return reward_value
        else:
            return reward_value
