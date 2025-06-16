#!/usr/bin/env python3
"""
Cached VM State Manager - Thread-safe state management with performance optimization
"""

import json
import threading
from pathlib import Path
from typing import Dict, Optional, Set
from dataclasses import dataclass, asdict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class VMStatus:
    """Status information for a VM"""
    name: str
    state: str  # running, stopped, creating, error
    ip_address: Optional[str] = None
    created_at: Optional[datetime] = None
    profile: Optional[str] = None
    error: Optional[str] = None


class CachedVMStateManager:
    """Thread-safe VM state manager with caching and performance optimizations"""
    
    def __init__(self, state_file: Path):
        self.state_file = state_file
        self._cache: Dict[str, VMStatus] = {}
        self._dirty: Set[str] = set()
        self._lock = threading.RLock()
        self._load_initial_state()
    
    def _load_initial_state(self):
        """Load initial state from disk"""
        if not self.state_file.exists():
            logger.info("State file not found, starting with empty cache")
            return
        
        try:
            with open(self.state_file, 'r') as f:
                data = json.load(f)
                
            with self._lock:
                for name, info in data.items():
                    # Convert datetime string back to datetime object
                    if info.get('created_at'):
                        info['created_at'] = datetime.fromisoformat(info['created_at'])
                    self._cache[name] = VMStatus(**info)
                    
            logger.info(f"Loaded {len(self._cache)} VM states from cache")
            
        except FileNotFoundError:
            logger.info("State file not found, starting fresh")
        except json.JSONDecodeError as e:
            logger.error(f"Corrupted state file: {e}")
            # Backup corrupted file and start fresh
            backup_file = self.state_file.with_suffix('.json.backup')
            self.state_file.rename(backup_file)
            logger.info(f"Corrupted state file backed up to {backup_file}")
        except Exception as e:
            logger.error(f"Failed to load state: {e}")
            raise
    
    def get_state(self, vm_name: str) -> Optional[VMStatus]:
        """Get VM state from cache"""
        with self._lock:
            return self._cache.get(vm_name)
    
    def get_all_states(self) -> Dict[str, VMStatus]:
        """Get all VM states from cache"""
        with self._lock:
            return self._cache.copy()
    
    def update_state(self, vm_name: str, status: VMStatus):
        """Update VM state in cache and mark as dirty"""
        with self._lock:
            self._cache[vm_name] = status
            self._dirty.add(vm_name)
    
    def remove_state(self, vm_name: str):
        """Remove VM state from cache"""
        with self._lock:
            if vm_name in self._cache:
                del self._cache[vm_name]
                self._dirty.add(vm_name)  # Still need to persist the removal
    
    def flush(self):
        """Write dirty entries to disk atomically"""
        if not self._dirty:
            return
        
        with self._lock:
            try:
                # Serialize all states
                data = {}
                for name, status in self._cache.items():
                    status_dict = asdict(status)
                    # Convert datetime to string for JSON serialization
                    if status_dict.get('created_at'):
                        status_dict['created_at'] = status_dict['created_at'].isoformat()
                    data[name] = status_dict
                
                # Atomic write with temp file
                temp_file = self.state_file.with_suffix('.tmp')
                with open(temp_file, 'w') as f:
                    json.dump(data, f, indent=2)
                
                # Atomic replace
                temp_file.replace(self.state_file)
                self._dirty.clear()
                
                logger.debug(f"Flushed {len(data)} VM states to disk")
                
            except Exception as e:
                logger.error(f"Failed to flush state to disk: {e}")
                raise
    
    def is_dirty(self) -> bool:
        """Check if cache has unsaved changes"""
        with self._lock:
            return bool(self._dirty)
    
    def sync(self):
        """Force synchronization with disk (flush if dirty)"""
        if self.is_dirty():
            self.flush()
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - auto-flush on exit"""
        try:
            self.sync()
        except Exception as e:
            logger.error(f"Failed to sync state on exit: {e}")
            # Don't suppress the original exception
            if exc_type is None:
                raise