import time
import logging
from functools import wraps
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone, timedelta
import asyncio
from collections import defaultdict, deque

logger = logging.getLogger(__name__)

class PerformanceMonitor:
    def __init__(self, max_samples: int = 1000):
        self.max_samples = max_samples
        self.endpoint_metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_samples))
        self.slow_queries: List[Dict] = []
        
    def record_request(self, endpoint: str, duration: float, status_code: int):
        """Record request metrics"""
        timestamp = datetime.now(timezone.utc)
        metric = {
            'timestamp': timestamp,
            'duration': duration,
            'status_code': status_code
        }
        
        self.endpoint_metrics[endpoint].append(metric)
        
        # Log slow requests
        if duration > 1.0:  # > 1 second
            slow_query = {
                'endpoint': endpoint,
                'duration': duration,
                'timestamp': timestamp,
                'status_code': status_code
            }
            self.slow_queries.append(slow_query)
            # Keep only last 100 slow queries
            if len(self.slow_queries) > 100:
                self.slow_queries = self.slow_queries[-100:]
    
    def get_stats(self, endpoint: Optional[str] = None) -> Dict[str, Any]:
        """Get performance statistics"""
        if endpoint:
            return self._get_endpoint_stats(endpoint)
        
        # Overall stats
        all_stats = {}
        for ep, metrics in self.endpoint_metrics.items():
            all_stats[ep] = self._calculate_metrics(list(metrics))
        
        return {
            'endpoints': all_stats,
            'slow_queries': self.slow_queries[-10:],  # Last 10 slow queries
            'total_requests': sum(len(metrics) for metrics in self.endpoint_metrics.values())
        }
    
    def _get_endpoint_stats(self, endpoint: str) -> Dict[str, Any]:
        """Get stats for specific endpoint"""
        metrics = list(self.endpoint_metrics.get(endpoint, []))
        return self._calculate_metrics(metrics)
    
    def _calculate_metrics(self, metrics: List[Dict]) -> Dict[str, Any]:
        """Calculate statistical metrics"""
        if not metrics:
            return {
                'count': 0,
                'avg_duration': 0,
                'p95_duration': 0,
                'p99_duration': 0,
                'error_rate': 0
            }
        
        durations = [m['duration'] for m in metrics]
        status_codes = [m['status_code'] for m in metrics]
        
        durations.sort()
        count = len(durations)
        
        # Calculate percentiles
        p95_idx = int(count * 0.95)
        p99_idx = int(count * 0.99)
        
        error_count = sum(1 for code in status_codes if code >= 400)
        
        return {
            'count': count,
            'avg_duration': sum(durations) / count,
            'p95_duration': durations[p95_idx] if p95_idx < count else durations[-1],
            'p99_duration': durations[p99_idx] if p99_idx < count else durations[-1],
            'error_rate': (error_count / count) * 100 if count > 0 else 0,
            'last_hour_requests': self._count_recent_requests(metrics, hours=1)
        }
    
    def _count_recent_requests(self, metrics: List[Dict], hours: int = 1) -> int:
        """Count requests in the last N hours"""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        return sum(1 for m in metrics if m['timestamp'] > cutoff)

# Global performance monitor
perf_monitor = PerformanceMonitor()

def monitor_performance(endpoint_name: Optional[str] = None):
    """Decorator to monitor endpoint performance"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            status_code = 200
            endpoint = endpoint_name or func.__name__
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status_code = getattr(e, 'status_code', 500)
                raise
            finally:
                duration = time.time() - start_time
                perf_monitor.record_request(endpoint, duration, status_code)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            status_code = 200
            endpoint = endpoint_name or func.__name__
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                status_code = getattr(e, 'status_code', 500)
                raise
            finally:
                duration = time.time() - start_time
                perf_monitor.record_request(endpoint, duration, status_code)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator