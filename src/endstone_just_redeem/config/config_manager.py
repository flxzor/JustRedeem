"""Configuration manager for JustRedeem plugin."""

import os
import logging
import toml
from typing import Dict, Any

from .defaults import DEFAULT_CONFIG, DEFAULT_CONFIG_TOML

logger = logging.getLogger("JustRedeem")


class ConfigManager:
    """Manages plugin configuration loading, saving, and access."""

    def __init__(self, data_folder: str):
        """Initialize configuration manager.
        
        Args:
            data_folder: Path to plugin data directory
        """
        self.data_folder = data_folder
        self.config_path = os.path.join(data_folder, "config.toml")
        self.config: Dict[str, Any] = {}
        
        self._load_or_create_config()

    def _load_or_create_config(self):
        """Load configuration from file or create default if not exists."""
        os.makedirs(self.data_folder, exist_ok=True)
        
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    loaded = toml.load(f)
                self.config = self._merge_with_defaults(loaded)
                logger.info("Configuration loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load config: {e}")
                self.config = DEFAULT_CONFIG.copy()
        else:
            # Create default config file
            try:
                with open(self.config_path, "w", encoding="utf-8") as f:
                    f.write(DEFAULT_CONFIG_TOML)
                self.config = DEFAULT_CONFIG.copy()
                logger.info("Created default configuration file")
            except Exception as e:
                logger.error(f"Failed to create config file: {e}")
                self.config = DEFAULT_CONFIG.copy()

    def _merge_with_defaults(self, loaded: Dict[str, Any]) -> Dict[str, Any]:
        """Merge loaded config with defaults.
        
        Args:
            loaded: Configuration loaded from file
            
        Returns:
            Merged configuration dictionary
        """
        result = DEFAULT_CONFIG.copy()
        
        for section, values in loaded.items():
            if section in result and isinstance(values, dict):
                result[section] = {**result[section], **values}
            else:
                result[section] = values
        
        return result

    def reload(self):
        """Reload configuration from file."""
        self._load_or_create_config()
        logger.info("Configuration reloaded")

    def get(self, *keys, default=None):
        """Get configuration value by key path.
        
        Args:
            *keys: Key path (e.g., 'general', 'prefix')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        value = self.config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def get_prefix(self) -> str:
        """Get the plugin message prefix."""
        return self.get("general", "prefix", default="§6[JustRedeem]§r")

    def get_message(self, message_key: str, **format_args) -> str:
        """Get message template by key with optional formatting.
        
        Args:
            message_key: Message identifier
            **format_args: Format arguments for the message
            
        Returns:
            Formatted message string
        """
        template = self.get("messages", message_key, default=f"Missing message: {message_key}")
        
        # Add prefix to format args if not provided
        if "prefix" not in format_args:
            format_args["prefix"] = self.get_prefix()
        
        try:
            return template.format(**format_args)
        except KeyError as e:
            logger.warning(f"Missing format key in message '{message_key}': {e}")
            return template
