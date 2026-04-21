"""
Fix Memory Module for AI Self-Healing System

Stores proven fixes to avoid repeated trial-and-error.
Enables learning from past debugging sessions.
"""

import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class FixRecord:
    """Represents a stored fix in memory."""
    error_signature: str
    error_message: str
    fix_applied: str
    fix_description: str
    success: bool
    times_used: int
    last_used: str
    created_at: str
    risk_level: str
    affected_modules: List[str]


class FixMemory:
    """
    Persistent memory for AI fixes.
    
    Features:
    - Stores error signatures and proven fixes
    - Tracks fix success rates
    - Reuses fixes for recurring errors
    - Prevents repeated failed attempts
    """
    
    def __init__(self, memory_file: str = "ai-engine/memory/fixes.json"):
        self.memory_file = Path(memory_file)
        self.fixes: Dict[str, FixRecord] = {}
        self._load()
    
    def _generate_signature(self, error_message: str) -> str:
        """
        Generate a stable signature for an error.
        Uses hashing to create consistent identifiers.
        """
        # Normalize error message (remove timestamps, IDs, etc.)
        normalized = error_message.strip().lower()
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]
    
    def _load(self):
        """Load fix memory from disk."""
        if self.memory_file.exists():
            try:
                with open(self.memory_file, 'r') as f:
                    data = json.load(f)
                    self.fixes = {
                        sig: FixRecord(**record) 
                        for sig, record in data.items()
                    }
                logger.info(f"Loaded {len(self.fixes)} fix records from memory")
            except Exception as e:
                logger.error(f"Failed to load fix memory: {e}")
                self.fixes = {}
        else:
            # Create empty memory file
            self.memory_file.parent.mkdir(parents=True, exist_ok=True)
            self._save()
            logger.info("Created new fix memory file")
    
    def _save(self):
        """Save fix memory to disk."""
        try:
            with open(self.memory_file, 'w') as f:
                data = {
                    sig: asdict(record) 
                    for sig, record in self.fixes.items()
                }
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save fix memory: {e}")
    
    def store_fix(
        self,
        error_message: str,
        fix_applied: str,
        fix_description: str,
        success: bool,
        risk_level: str = "medium",
        affected_modules: Optional[List[str]] = None
    ) -> str:
        """
        Store a fix attempt in memory.
        
        Args:
            error_message: The original error message
            fix_applied: The patch/diff that was applied
            fix_description: Human-readable description of the fix
            success: Whether the fix resolved the issue
            risk_level: low/medium/high/critical
            affected_modules: List of modules impacted
            
        Returns:
            Error signature for future lookup
        """
        signature = self._generate_signature(error_message)
        
        now = datetime.utcnow().isoformat()
        
        if signature in self.fixes:
            # Update existing record
            record = self.fixes[signature]
            record.times_used += 1
            record.last_used = now
            record.success = success  # Update with latest result
            record.fix_applied = fix_applied  # Update with latest fix
        else:
            # Create new record
            record = FixRecord(
                error_signature=signature,
                error_message=error_message[:500],  # Truncate long messages
                fix_applied=fix_applied,
                fix_description=fix_description,
                success=success,
                times_used=1,
                last_used=now,
                created_at=now,
                risk_level=risk_level,
                affected_modules=affected_modules or []
            )
            self.fixes[signature] = record
        
        self._save()
        logger.info(f"Stored fix: signature={signature}, success={success}")
        return signature
    
    def get_proven_fix(self, error_message: str) -> Optional[FixRecord]:
        """
        Look up a proven fix for a given error.
        
        Returns:
            FixRecord if a successful fix exists, None otherwise
        """
        signature = self._generate_signature(error_message)
        
        # Exact match
        if signature in self.fixes:
            record = self.fixes[signature]
            if record.success and record.times_used > 0:
                logger.info(f"Found proven fix for error signature: {signature}")
                return record
        
        # Partial match (check similar errors)
        # This could be enhanced with fuzzy matching or embeddings
        for sig, record in self.fixes.items():
            if (record.success and 
                record.error_message in error_message or 
                error_message in record.error_message):
                logger.info(f"Found similar proven fix: {sig}")
                return record
        
        return None
    
    def get_failed_attempts(self, error_message: str) -> List[FixRecord]:
        """
        Get all failed fix attempts for an error.
        Helps AI avoid repeating mistakes.
        """
        signature = self._generate_signature(error_message)
        failed = []
        
        if signature in self.fixes and not self.fixes[signature].success:
            failed.append(self.fixes[signature])
        
        # Check for similar failed attempts
        for sig, record in self.fixes.items():
            if not record.success:
                if (record.error_message in error_message or 
                    error_message in record.error_message):
                    failed.append(record)
        
        return failed
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about fix memory."""
        total = len(self.fixes)
        successful = sum(1 for r in self.fixes.values() if r.success)
        failed = total - successful
        total_uses = sum(r.times_used for r in self.fixes.values())
        
        # Risk distribution
        risk_dist = {}
        for record in self.fixes.values():
            risk = record.risk_level
            risk_dist[risk] = risk_dist.get(risk, 0) + 1
        
        return {
            "total_fixes": total,
            "successful_fixes": successful,
            "failed_fixes": failed,
            "success_rate": successful / total if total > 0 else 0,
            "total_uses": total_uses,
            "risk_distribution": risk_dist,
            "memory_file": str(self.memory_file)
        }
    
    def cleanup_old_records(self, days_old: int = 90):
        """Remove records older than specified days."""
        cutoff = datetime.utcnow()
        from datetime import timedelta
        cutoff = cutoff - timedelta(days=days_old)
        
        to_remove = []
        for sig, record in self.fixes.items():
            created = datetime.fromisoformat(record.created_at)
            if created < cutoff and record.times_used == 0:
                to_remove.append(sig)
        
        for sig in to_remove:
            del self.fixes[sig]
        
        if to_remove:
            self._save()
            logger.info(f"Cleaned up {len(to_remove)} old unused fix records")
        
        return len(to_remove)
    
    def export_for_training(self) -> List[Dict[str, Any]]:
        """
        Export successful fixes for ML training.
        Format suitable for fine-tuning or RAG.
        """
        training_data = []
        
        for record in self.fixes.values():
            if record.success:
                training_data.append({
                    "error": record.error_message,
                    "fix": record.fix_applied,
                    "description": record.fix_description,
                    "modules": record.affected_modules,
                    "risk": record.risk_level
                })
        
        return training_data


# Global instance for easy access
_fix_memory: Optional[FixMemory] = None


def get_fix_memory() -> FixMemory:
    """Get or create global fix memory instance."""
    global _fix_memory
    if _fix_memory is None:
        _fix_memory = FixMemory()
    return _fix_memory


def remember_fix(
    error_message: str,
    fix_applied: str,
    fix_description: str,
    success: bool,
    **kwargs
) -> str:
    """Convenience function to store a fix."""
    return get_fix_memory().store_fix(
        error_message, fix_applied, fix_description, success, **kwargs
    )


def find_fix(error_message: str) -> Optional[FixRecord]:
    """Convenience function to find a proven fix."""
    return get_fix_memory().get_proven_fix(error_message)
