"""Redeem code data structure."""

from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import json


@dataclass
class RewardItem:
    """Data class representing a single reward."""
    
    reward_type: str   # "item", "command", "exp", "custom"
    reward_value: str  # Value based on type
    reward_name: str = ""  # Display name (e.g., "1x Diamond")
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "RewardItem":
        """Create from dictionary."""
        return cls(
            reward_type=data.get("reward_type", "command"),
            reward_value=data.get("reward_value", ""),
            reward_name=data.get("reward_name", "")
        )


@dataclass
class RedeemCodeData:
    """Data class representing a redeem code."""
    
    code: str                           # Code identifier (unique)
    rewards: List[RewardItem] = field(default_factory=list)  # List of rewards
    usage_limit: int = 1                # 1=one-time, 0=unlimited
    usage_count: int = 0                # Current usage count
    used_by: List[str] = field(default_factory=list)  # Players who used this
    expiration: Optional[str] = None    # ISO timestamp or None
    active: bool = True                 # Enabled/disabled
    broadcast: bool = False             # Broadcast when redeemed
    created_at: str = ""                # ISO timestamp
    
    # Legacy fields for backward compatibility
    reward_type: str = ""               # Deprecated, use rewards list
    reward_value: str = ""              # Deprecated, use rewards list
    reward_name: str = ""               # Deprecated, use rewards list
    
    def __post_init__(self):
        """Set created_at if not provided and migrate legacy data."""
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()
        
        # Migrate legacy single reward to rewards list
        if not self.rewards and self.reward_type and self.reward_value:
            self.rewards = [RewardItem(
                reward_type=self.reward_type,
                reward_value=self.reward_value,
                reward_name=self.reward_name
            )]
    
    def get_all_reward_names(self) -> str:
        """Get combined display names of all rewards."""
        names = []
        for reward in self.rewards:
            if reward.reward_name:
                names.append(reward.reward_name)
            else:
                # Auto-generate based on type
                names.append(f"{reward.reward_type}: {reward.reward_value}")
        return ", ".join(names) if names else "No rewards"
    
    def is_expired(self) -> bool:
        """Check if code has expired."""
        if not self.expiration:
            return False
        
        try:
            exp_time = datetime.fromisoformat(self.expiration.replace("Z", "+00:00"))
            return datetime.now(timezone.utc) > exp_time
        except Exception:
            return False
    
    def is_usage_limit_reached(self) -> bool:
        """Check if usage limit has been reached."""
        if self.usage_limit == 0:
            return False  # Unlimited
        return self.usage_count >= self.usage_limit
    
    def has_player_used(self, player_name: str) -> bool:
        """Check if player has already used this code."""
        return player_name.lower() in [p.lower() for p in self.used_by]
    
    def can_redeem(self, player_name: str) -> tuple[bool, str]:
        """Check if player can redeem this code.
        
        Returns:
            Tuple of (can_redeem, reason)
        """
        if not self.active:
            return False, "disabled"
        
        if self.is_expired():
            return False, "expired"
        
        if self.is_usage_limit_reached():
            return False, "limit_reached"
        
        if self.has_player_used(player_name):
            return False, "already_used"
        
        return True, "ok"
    
    def record_usage(self, player_name: str):
        """Record that a player has used this code."""
        self.usage_count += 1
        if player_name.lower() not in [p.lower() for p in self.used_by]:
            self.used_by.append(player_name)
    
    def get_status_text(self) -> str:
        """Get status text for display."""
        if not self.active:
            return "§cDisabled"
        if self.is_expired():
            return "§7Expired"
        return "§aActive"
    
    def get_status_icon(self) -> str:
        """Get status icon for display."""
        if not self.active:
            return "§c[X]"
        if self.is_expired():
            return "§7[!]"
        return "§2[ON]"
    
    def get_expiration_text(self) -> str:
        """Get expiration text for display."""
        if not self.expiration:
            return "Never"
        
        try:
            exp_time = datetime.fromisoformat(self.expiration.replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            
            if exp_time < now:
                return "§cExpired"
            
            delta = exp_time - now
            days = delta.days
            hours = delta.seconds // 3600
            
            if days > 0:
                return f"{days}d {hours}h"
            elif hours > 0:
                return f"{hours}h"
            else:
                minutes = delta.seconds // 60
                return f"{minutes}m"
        except Exception:
            return "Unknown"
    
    def get_remaining_uses(self) -> str:
        """Get remaining uses text."""
        if self.usage_limit == 0:
            return "∞"
        remaining = max(0, self.usage_limit - self.usage_count)
        return str(remaining)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        data = {
            "code": self.code,
            "rewards": [r.to_dict() for r in self.rewards],
            "usage_limit": self.usage_limit,
            "usage_count": self.usage_count,
            "used_by": self.used_by,
            "expiration": self.expiration,
            "active": self.active,
            "broadcast": self.broadcast,
            "created_at": self.created_at
        }
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> "RedeemCodeData":
        """Create from dictionary."""
        # Handle both new format (rewards list) and legacy format (single reward)
        rewards = []
        if "rewards" in data and data["rewards"]:
            rewards = [RewardItem.from_dict(r) for r in data["rewards"]]
        elif data.get("reward_type") and data.get("reward_value"):
            # Legacy format - convert to new format
            rewards = [RewardItem(
                reward_type=data.get("reward_type", "command"),
                reward_value=data.get("reward_value", ""),
                reward_name=data.get("reward_name", "")
            )]
        
        return cls(
            code=data.get("code", ""),
            rewards=rewards,
            usage_limit=data.get("usage_limit", 1),
            usage_count=data.get("usage_count", 0),
            used_by=data.get("used_by", []),
            expiration=data.get("expiration"),
            active=data.get("active", True),
            broadcast=data.get("broadcast", False),
            created_at=data.get("created_at", "")
        )
