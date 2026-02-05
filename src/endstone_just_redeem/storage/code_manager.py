"""Code storage manager for JustRedeem plugin."""

import os
import json
import logging
import random
import string
import re
from datetime import datetime, timezone, timedelta
from typing import Dict, Optional, List

from .code import RedeemCodeData

logger = logging.getLogger("JustRedeem")


class CodeManager:
    """Manages redeem code storage and operations."""

    def __init__(self, data_folder: str):
        """Initialize code manager.
        
        Args:
            data_folder: Path to plugin data directory
        """
        self.data_folder = data_folder
        self.codes_folder = os.path.join(data_folder, "codes")
        self._codes: Dict[str, RedeemCodeData] = {}
        
        os.makedirs(self.codes_folder, exist_ok=True)
        self._load_all_codes()

    def _load_all_codes(self):
        """Load all codes from the codes folder."""
        self._codes = {}
        
        if not os.path.exists(self.codes_folder):
            return
        
        for filename in os.listdir(self.codes_folder):
            if filename.endswith(".json"):
                filepath = os.path.join(self.codes_folder, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    code = RedeemCodeData.from_dict(data)
                    self._codes[code.code.upper()] = code
                except Exception as e:
                    logger.error(f"Failed to load code from {filename}: {e}")
        
        logger.info(f"Loaded {len(self._codes)} codes")

    def reload(self):
        """Reload all codes from disk."""
        self._load_all_codes()
        logger.info("Codes reloaded")

    def save_all(self):
        """Save all codes to disk."""
        for code in self._codes.values():
            self._save_code(code)

    def _save_code(self, code: RedeemCodeData):
        """Save a single code to disk."""
        filename = f"{code.code.upper()}.json"
        filepath = os.path.join(self.codes_folder, filename)
        
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(code.to_dict(), f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save code {code.code}: {e}")

    def get_code(self, code_str: str) -> Optional[RedeemCodeData]:
        """Get a code by its identifier.
        
        Args:
            code_str: Code identifier
            
        Returns:
            RedeemCodeData or None if not found
        """
        return self._codes.get(code_str.upper())

    def get_all_codes(self) -> List[RedeemCodeData]:
        """Get all codes."""
        return list(self._codes.values())

    def get_active_codes(self) -> List[RedeemCodeData]:
        """Get active (enabled and not expired) codes."""
        return [c for c in self._codes.values() if c.active and not c.is_expired()]

    def get_expired_codes(self) -> List[RedeemCodeData]:
        """Get expired codes."""
        return [c for c in self._codes.values() if c.is_expired()]

    def get_disabled_codes(self) -> List[RedeemCodeData]:
        """Get disabled codes."""
        return [c for c in self._codes.values() if not c.active]

    def create_code(
        self,
        code: str,
        rewards: list = None,
        usage_limit: int = 1,
        expiration: Optional[str] = None,
        active: bool = True,
        broadcast: bool = False,
        # Legacy params for backward compatibility
        reward_type: str = "",
        reward_value: str = "",
        reward_name: str = ""
    ) -> RedeemCodeData:
        """Create a new redeem code.
        
        Args:
            code: Code identifier
            rewards: List of RewardItem dicts [{reward_type, reward_value, reward_name}]
            usage_limit: Usage limit (0=unlimited)
            expiration: Expiration (duration like "7d" or date "dd/mm/yyyy")
            active: Whether code is active
            broadcast: Whether to broadcast redemption
            reward_type: DEPRECATED - single reward type
            reward_value: DEPRECATED - single reward value
            reward_name: DEPRECATED - single reward name
            
        Returns:
            Created RedeemCodeData
        """
        from .code import RewardItem
        
        code_upper = code.upper()
        
        # Parse expiration
        exp_iso = self._parse_expiration(expiration) if expiration else None
        
        # Build rewards list
        reward_items = []
        if rewards:
            for r in rewards:
                if isinstance(r, dict):
                    reward_items.append(RewardItem(
                        reward_type=r.get("reward_type", "command"),
                        reward_value=r.get("reward_value", ""),
                        reward_name=r.get("reward_name", "")
                    ))
                elif isinstance(r, RewardItem):
                    reward_items.append(r)
        elif reward_type and reward_value:
            # Legacy single reward
            reward_items.append(RewardItem(
                reward_type=reward_type,
                reward_value=reward_value,
                reward_name=reward_name
            ))
        
        redeem_code = RedeemCodeData(
            code=code_upper,
            rewards=reward_items,
            usage_limit=usage_limit,
            expiration=exp_iso,
            active=active,
            broadcast=broadcast
        )
        
        self._codes[code_upper] = redeem_code
        self._save_code(redeem_code)
        
        logger.info(f"Created code: {code_upper}")
        return redeem_code

    def _parse_expiration(self, expiration: str) -> Optional[str]:
        """Parse expiration string to ISO timestamp.
        
        Args:
            expiration: Duration (7d, 24h, 30m) or date (dd/mm/yyyy)
            
        Returns:
            ISO timestamp string or None
        """
        if not expiration or expiration.strip() == "":
            return None
        
        expiration = expiration.strip()
        
        # Check for duration format (7d, 24h, 30m)
        duration_match = re.match(r'^(\d+)([dhm])$', expiration.lower())
        if duration_match:
            value = int(duration_match.group(1))
            unit = duration_match.group(2)
            
            now = datetime.now(timezone.utc)
            
            if unit == 'd':
                exp_time = now + timedelta(days=value)
            elif unit == 'h':
                exp_time = now + timedelta(hours=value)
            elif unit == 'm':
                exp_time = now + timedelta(minutes=value)
            else:
                return None
            
            return exp_time.isoformat()
        
        # Check for date format (dd/mm/yyyy)
        date_match = re.match(r'^(\d{1,2})/(\d{1,2})/(\d{4})$', expiration)
        if date_match:
            day = int(date_match.group(1))
            month = int(date_match.group(2))
            year = int(date_match.group(3))
            
            try:
                exp_time = datetime(year, month, day, 23, 59, 59, tzinfo=timezone.utc)
                return exp_time.isoformat()
            except ValueError:
                return None
        
        # Already ISO format?
        try:
            datetime.fromisoformat(expiration.replace("Z", "+00:00"))
            return expiration
        except Exception:
            pass
        
        return None

    def update_code(self, code_str: str, **kwargs) -> Optional[RedeemCodeData]:
        """Update an existing code.
        
        Args:
            code_str: Code identifier
            **kwargs: Fields to update
            
        Returns:
            Updated RedeemCodeData or None if not found
        """
        code = self.get_code(code_str)
        if not code:
            return None
        
        # Parse expiration if provided
        if "expiration" in kwargs and kwargs["expiration"]:
            kwargs["expiration"] = self._parse_expiration(kwargs["expiration"])
        
        for key, value in kwargs.items():
            if hasattr(code, key):
                setattr(code, key, value)
        
        self._save_code(code)
        return code

    def delete_code(self, code_str: str) -> bool:
        """Delete a code.
        
        Args:
            code_str: Code identifier
            
        Returns:
            True if deleted, False if not found
        """
        code_upper = code_str.upper()
        
        if code_upper not in self._codes:
            return False
        
        del self._codes[code_upper]
        
        # Delete file
        filepath = os.path.join(self.codes_folder, f"{code_upper}.json")
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
        except Exception as e:
            logger.error(f"Failed to delete code file {code_upper}: {e}")
        
        logger.info(f"Deleted code: {code_upper}")
        return True

    def record_redemption(self, code_str: str, player_name: str) -> bool:
        """Record that a player has redeemed a code.
        
        Args:
            code_str: Code identifier
            player_name: Player name
            
        Returns:
            True if recorded, False if code not found
        """
        code = self.get_code(code_str)
        if not code:
            return False
        
        code.record_usage(player_name)
        self._save_code(code)
        return True

    def generate_random_code(self, length: int = 8) -> str:
        """Generate a random code string.
        
        Args:
            length: Length of code
            
        Returns:
            Random code string
        """
        chars = string.ascii_uppercase + string.digits
        while True:
            code = ''.join(random.choices(chars, k=length))
            if code not in self._codes:
                return code

    def get_statistics(self) -> dict:
        """Get code statistics.
        
        Returns:
            Dictionary with statistics
        """
        all_codes = self.get_all_codes()
        active = [c for c in all_codes if c.active and not c.is_expired()]
        expired = [c for c in all_codes if c.is_expired()]
        disabled = [c for c in all_codes if not c.active]
        
        total_redemptions = sum(c.usage_count for c in all_codes)
        
        # Top redeemed codes
        sorted_codes = sorted(all_codes, key=lambda c: c.usage_count, reverse=True)[:5]
        
        return {
            "total_codes": len(all_codes),
            "active_codes": len(active),
            "expired_codes": len(expired),
            "disabled_codes": len(disabled),
            "total_redemptions": total_redemptions,
            "top_codes": sorted_codes
        }

    def search_codes(self, query: str) -> List[RedeemCodeData]:
        """Search codes by code identifier.
        
        Args:
            query: Search query
            
        Returns:
            List of matching codes
        """
        query = query.upper()
        return [c for c in self._codes.values() if query in c.code]
