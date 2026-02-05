"""Player redeem history manager for JustRedeem plugin."""

import os
import json
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional

logger = logging.getLogger("JustRedeem")


class HistoryEntry:
    """Represents a single history entry."""
    
    def __init__(self, code: str, redeemed_at: str, rewards: str):
        self.code = code
        self.redeemed_at = redeemed_at
        self.rewards = rewards
    
    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "redeemed_at": self.redeemed_at,
            "rewards": self.rewards
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "HistoryEntry":
        return cls(
            code=data.get("code", ""),
            redeemed_at=data.get("redeemed_at", ""),
            rewards=data.get("rewards", "")
        )
    
    def get_display_date(self) -> str:
        """Get formatted date for display."""
        try:
            dt = datetime.fromisoformat(self.redeemed_at.replace("Z", "+00:00"))
            return dt.strftime("%d/%m/%Y %H:%M")
        except Exception:
            return self.redeemed_at


class HistoryManager:
    """Manages player redeem history."""

    def __init__(self, data_folder: str):
        """Initialize history manager.
        
        Args:
            data_folder: Path to plugin data directory
        """
        self.data_folder = data_folder
        self.history_folder = os.path.join(data_folder, "history")
        self._cache: Dict[str, List[HistoryEntry]] = {}
        
        os.makedirs(self.history_folder, exist_ok=True)

    def _get_player_file(self, player_name: str) -> str:
        """Get file path for player history."""
        safe_name = player_name.lower().replace(" ", "_")
        return os.path.join(self.history_folder, f"{safe_name}.json")

    def _load_player_history(self, player_name: str) -> List[HistoryEntry]:
        """Load history for a player."""
        player_key = player_name.lower()
        
        if player_key in self._cache:
            return self._cache[player_key]
        
        filepath = self._get_player_file(player_name)
        
        if not os.path.exists(filepath):
            self._cache[player_key] = []
            return []
        
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            entries = [HistoryEntry.from_dict(e) for e in data.get("entries", [])]
            self._cache[player_key] = entries
            return entries
        except Exception as e:
            logger.error(f"Failed to load history for {player_name}: {e}")
            return []

    def _save_player_history(self, player_name: str):
        """Save history for a player."""
        player_key = player_name.lower()
        
        if player_key not in self._cache:
            return
        
        entries = self._cache[player_key]
        filepath = self._get_player_file(player_name)
        
        try:
            data = {
                "player": player_name,
                "entries": [e.to_dict() for e in entries]
            }
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save history for {player_name}: {e}")

    def add_entry(self, player_name: str, code: str, rewards: str):
        """Add a new history entry for a player.
        
        Args:
            player_name: Player name
            code: Redeemed code
            rewards: Rewards description
        """
        entries = self._load_player_history(player_name)
        
        entry = HistoryEntry(
            code=code,
            redeemed_at=datetime.now(timezone.utc).isoformat(),
            rewards=rewards
        )
        
        entries.insert(0, entry)  # Add to beginning (newest first)
        
        # Keep only last 50 entries
        if len(entries) > 50:
            entries = entries[:50]
        
        self._cache[player_name.lower()] = entries
        self._save_player_history(player_name)

    def get_history(self, player_name: str, limit: int = 20) -> List[HistoryEntry]:
        """Get player's redeem history.
        
        Args:
            player_name: Player name
            limit: Maximum entries to return
            
        Returns:
            List of history entries (newest first)
        """
        entries = self._load_player_history(player_name)
        return entries[:limit]

    def has_history(self, player_name: str) -> bool:
        """Check if player has any history."""
        entries = self._load_player_history(player_name)
        return len(entries) > 0

    def save_all(self):
        """Save all cached history to disk."""
        for player_name in self._cache.keys():
            self._save_player_history(player_name)

    def reload(self):
        """Clear cache and reload on next access."""
        self._cache = {}
