"""
CloudPulse Cache Manager Module
Implements Redis-like caching for AI optimization results and VM metrics
"""

import time
import json
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from cachetools import TTLCache, LRUCache
import os


class CacheManager:
    """
    High-performance caching system for CloudPulse
    Implements TTL and LRU caching strategies
    """
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 300):
        self.max_size = max_size
        self.default_ttl = default_ttl
        
        # Different cache types for different data
        self.ai_cache = TTLCache(maxsize=max_size, ttl=default_ttl)
        self.vm_metrics_cache = TTLCache(maxsize=max_size, ttl=60)  # 1 minute TTL
        self.blockchain_cache = LRUCache(maxsize=500)
        self.alert_cache = TTLCache(maxsize=100, ttl=30)  # 30 seconds TTL
        
        # Cache statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'evictions': 0
        }
        
        # Thread lock for thread safety
        self.lock = threading.Lock()
        
        # Cache metadata
        self.metadata = {}
    
    def _get_cache(self, cache_type: str):
        """Get appropriate cache based on type"""
        cache_map = {
            'ai': self.ai_cache,
            'vm_metrics': self.vm_metrics_cache,
            'blockchain': self.blockchain_cache,
            'alerts': self.alert_cache
        }
        return cache_map.get(cache_type, self.ai_cache)
    
    def set(self, key: str, value: Any, cache_type: str = 'ai', ttl: Optional[int] = None) -> bool:
        """
        Set a value in the cache
        
        Args:
            key: Cache key
            value: Value to cache
            cache_type: Type of cache (ai, vm_metrics, blockchain, alerts)
            ttl: Time to live in seconds (uses default if None)
        
        Returns:
            True if successful
        """
        try:
            with self.lock:
                cache = self._get_cache(cache_type)
                
                # Create cache entry with metadata
                cache_entry = {
                    'value': value,
                    'timestamp': datetime.now().isoformat(),
                    'ttl': ttl or self.default_ttl,
                    'cache_type': cache_type
                }
                
                # Store in cache
                cache[key] = cache_entry
                
                # Update metadata
                self.metadata[key] = {
                    'created_at': datetime.now().isoformat(),
                    'access_count': 0,
                    'last_accessed': datetime.now().isoformat()
                }
                
                self.stats['sets'] += 1
                return True
                
        except Exception as e:
            print(f"Cache set error: {e}")
            return False
    
    def get(self, key: str, cache_type: str = 'ai') -> Optional[Any]:
        """
        Get a value from the cache
        
        Args:
            key: Cache key
            cache_type: Type of cache
        
        Returns:
            Cached value or None if not found/expired
        """
        try:
            with self.lock:
                cache = self._get_cache(cache_type)
                
                if key in cache:
                    cache_entry = cache[key]
                    
                    # Check if expired
                    if self._is_expired(cache_entry):
                        del cache[key]
                        self.stats['misses'] += 1
                        return None
                    
                    # Update access metadata
                    if key in self.metadata:
                        self.metadata[key]['access_count'] += 1
                        self.metadata[key]['last_accessed'] = datetime.now().isoformat()
                    
                    self.stats['hits'] += 1
                    return cache_entry['value']
                else:
                    self.stats['misses'] += 1
                    return None
                    
        except Exception as e:
            print(f"Cache get error: {e}")
            self.stats['misses'] += 1
            return None
    
    def _is_expired(self, cache_entry: Dict) -> bool:
        """Check if cache entry is expired"""
        if 'timestamp' not in cache_entry:
            return True
        
        created_time = datetime.fromisoformat(cache_entry['timestamp'])
        ttl = cache_entry.get('ttl', self.default_ttl)
        expiry_time = created_time + timedelta(seconds=ttl)
        
        return datetime.now() > expiry_time
    
    def delete(self, key: str, cache_type: str = 'ai') -> bool:
        """Delete a key from cache"""
        try:
            with self.lock:
                cache = self._get_cache(cache_type)
                if key in cache:
                    del cache[key]
                    if key in self.metadata:
                        del self.metadata[key]
                    self.stats['deletes'] += 1
                    return True
                return False
        except Exception as e:
            print(f"Cache delete error: {e}")
            return False
    
    def clear(self, cache_type: str = None) -> bool:
        """Clear cache or specific cache type"""
        try:
            with self.lock:
                if cache_type:
                    cache = self._get_cache(cache_type)
                    cache.clear()
                else:
                    self.ai_cache.clear()
                    self.vm_metrics_cache.clear()
                    self.blockchain_cache.clear()
                    self.alert_cache.clear()
                    self.metadata.clear()
                return True
        except Exception as e:
            print(f"Cache clear error: {e}")
            return False
    
    def exists(self, key: str, cache_type: str = 'ai') -> bool:
        """Check if key exists in cache"""
        cache = self._get_cache(cache_type)
        return key in cache and not self._is_expired(cache[key])
    
    def get_keys(self, cache_type: str = 'ai', pattern: str = None) -> List[str]:
        """Get all keys in cache, optionally filtered by pattern"""
        cache = self._get_cache(cache_type)
        keys = list(cache.keys())
        
        if pattern:
            import re
            pattern_re = re.compile(pattern)
            keys = [key for key in keys if pattern_re.search(key)]
        
        return keys
    
    def get_cache_info(self, cache_type: str = 'ai') -> Dict:
        """Get information about specific cache"""
        cache = self._get_cache(cache_type)
        
        return {
            'size': len(cache),
            'max_size': cache.maxsize if hasattr(cache, 'maxsize') else 'unlimited',
            'ttl': getattr(cache, 'ttl', 'N/A'),
            'keys': list(cache.keys())[:10],  # First 10 keys
            'type': cache_type
        }
    
    def get_stats(self) -> Dict:
        """Get cache statistics"""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'hits': self.stats['hits'],
            'misses': self.stats['misses'],
            'hit_rate': round(hit_rate, 2),
            'sets': self.stats['sets'],
            'deletes': self.stats['deletes'],
            'evictions': self.stats['evictions'],
            'total_requests': total_requests
        }
    
    def cache_ai_results(self, vm_metrics: List[Dict], results: Dict) -> bool:
        """Cache AI optimization results"""
        cache_key = f"ai_results_{hash(str(vm_metrics))}"
        return self.set(cache_key, results, cache_type='ai', ttl=600)  # 10 minutes
    
    def get_cached_ai_results(self, vm_metrics: List[Dict]) -> Optional[Dict]:
        """Get cached AI optimization results"""
        cache_key = f"ai_results_{hash(str(vm_metrics))}"
        return self.get(cache_key, cache_type='ai')
    
    def get_ai_results(self, vm_metrics: List[Dict]) -> Optional[Dict]:
        """Get cached AI optimization results (alias for get_cached_ai_results)"""
        return self.get_cached_ai_results(vm_metrics)
    
    def cache_vm_metrics(self, vm_id: str, metrics: Dict) -> bool:
        """Cache VM metrics"""
        cache_key = f"vm_metrics_{vm_id}"
        return self.set(cache_key, metrics, cache_type='vm_metrics', ttl=60)
    
    def get_cached_vm_metrics(self, vm_id: str) -> Optional[Dict]:
        """Get cached VM metrics"""
        cache_key = f"vm_metrics_{vm_id}"
        return self.get(cache_key, cache_type='vm_metrics')
    
    def cache_blockchain_events(self, events: List[Dict]) -> bool:
        """Cache blockchain events"""
        cache_key = "blockchain_events"
        return self.set(cache_key, events, cache_type='blockchain', ttl=3600)  # 1 hour
    
    def get_cached_blockchain_events(self) -> Optional[List[Dict]]:
        """Get cached blockchain events"""
        cache_key = "blockchain_events"
        return self.get(cache_key, cache_type='blockchain')
    
    def cache_alert(self, alert_id: str, alert_data: Dict) -> bool:
        """Cache alert data"""
        cache_key = f"alert_{alert_id}"
        return self.set(cache_key, alert_data, cache_type='alerts', ttl=300)
    
    def get_cached_alert(self, alert_id: str) -> Optional[Dict]:
        """Get cached alert data"""
        cache_key = f"alert_{alert_id}"
        return self.get(cache_key, cache_type='alerts')
    
    def warm_up_cache(self, vm_metrics: List[Dict]):
        """Warm up cache with initial data"""
        print("🔥 Warming up cache...")
        
        # Cache VM metrics
        for vm in vm_metrics:
            self.cache_vm_metrics(vm['vm_id'], vm)
        
        # Cache some default values
        self.set('system_status', 'running', cache_type='ai')
        self.set('last_optimization', datetime.now().isoformat(), cache_type='ai')
        
        print(f"✅ Cache warmed up with {len(vm_metrics)} VM metrics")
    
    def save_cache_to_file(self, filepath: str = "data/cache_data.json"):
        """Save cache data to file (for persistence)"""
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            cache_data = {
                'ai_cache': dict(self.ai_cache),
                'vm_metrics_cache': dict(self.vm_metrics_cache),
                'blockchain_cache': dict(self.blockchain_cache),
                'alert_cache': dict(self.alert_cache),
                'metadata': self.metadata,
                'stats': self.stats,
                'saved_at': datetime.now().isoformat()
            }
            
            with open(filepath, 'w') as f:
                json.dump(cache_data, f, indent=2, default=str)
            
            return True
        except Exception as e:
            print(f"Cache save error: {e}")
            return False
    
    def load_cache_from_file(self, filepath: str = "data/cache_data.json"):
        """Load cache data from file"""
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r') as f:
                    cache_data = json.load(f)
                
                # Restore caches
                self.ai_cache.update(cache_data.get('ai_cache', {}))
                self.vm_metrics_cache.update(cache_data.get('vm_metrics_cache', {}))
                self.blockchain_cache.update(cache_data.get('blockchain_cache', {}))
                self.alert_cache.update(cache_data.get('alert_cache', {}))
                
                # Restore metadata and stats
                self.metadata = cache_data.get('metadata', {})
                self.stats = cache_data.get('stats', self.stats)
                
                return True
        except Exception as e:
            print(f"Cache load error: {e}")
            return False
    
    def print_cache_status(self):
        """Print cache status and statistics"""
        print("\n" + "="*60)
        print("💾 CACHE MANAGER STATUS")
        print("="*60)
        
        # Cache info for each type
        cache_types = ['ai', 'vm_metrics', 'blockchain', 'alerts']
        for cache_type in cache_types:
            info = self.get_cache_info(cache_type)
            print(f"\n{cache_type.upper()} Cache:")
            print(f"  Size: {info['size']}/{info['max_size']}")
            print(f"  TTL: {info['ttl']}")
            print(f"  Keys: {len(info['keys'])}")
        
        # Statistics
        stats = self.get_stats()
        print(f"\n📊 Cache Statistics:")
        print(f"  Hit Rate: {stats['hit_rate']}%")
        print(f"  Total Requests: {stats['total_requests']}")
        print(f"  Cache Sets: {stats['sets']}")
        print(f"  Cache Deletes: {stats['deletes']}")


# Example usage and testing
if __name__ == "__main__":
    # Create cache manager
    cache = CacheManager(max_size=100, default_ttl=60)
    
    print("💾 Cache Manager Demo")
    print("="*40)
    
    # Test basic operations
    cache.set('test_key', {'data': 'test_value'}, cache_type='ai')
    result = cache.get('test_key', cache_type='ai')
    print(f"Set/Get test: {result}")
    
    # Test VM metrics caching
    vm_metrics = [
        {'vm_id': 'vm-001', 'cpu_usage': 45.2, 'memory_usage': 52.1},
        {'vm_id': 'vm-002', 'cpu_usage': 78.5, 'memory_usage': 82.3}
    ]
    
    for vm in vm_metrics:
        cache.cache_vm_metrics(vm['vm_id'], vm)
    
    # Test AI results caching
    ai_results = {
        'clusters': [0, 1, 0, 1],
        'silhouette_score': 0.75,
        'migration_suggestions': ['vm-001', 'vm-002']
    }
    cache.cache_ai_results(vm_metrics, ai_results)
    
    # Test cache retrieval
    cached_results = cache.get_cached_ai_results(vm_metrics)
    print(f"Cached AI results: {cached_results is not None}")
    
    # Print cache status
    cache.print_cache_status()
    
    # Test cache persistence
    cache.save_cache_to_file()
    print(f"\n💾 Cache saved to file")

