"""
CloudPulse Load Balancer Module
Simulates intelligent load balancing across VM pool with multiple algorithms
"""

import random
import time
import threading
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from enum import Enum
import json
import os


class LoadBalancingAlgorithm(Enum):
    """Load balancing algorithms"""
    ROUND_ROBIN = "round_robin"
    RANDOM = "random"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    LEAST_RESPONSE_TIME = "least_response_time"
    CPU_BASED = "cpu_based"
    MEMORY_BASED = "memory_based"


class Request:
    """Represents a simulated request"""
    
    def __init__(self, request_id: str, size: int = 1, priority: str = "normal"):
        self.request_id = request_id
        self.size = size  # Request size/complexity
        self.priority = priority  # normal, high, critical
        self.created_at = datetime.now()
        self.assigned_vm = None
        self.processing_time = 0
        self.status = "pending"  # pending, processing, completed, failed
        
    def to_dict(self) -> Dict:
        """Convert request to dictionary"""
        return {
            'request_id': self.request_id,
            'size': self.size,
            'priority': self.priority,
            'created_at': self.created_at.isoformat(),
            'assigned_vm': self.assigned_vm,
            'processing_time': self.processing_time,
            'status': self.status
        }


class LoadBalancer:
    """
    Intelligent load balancer with multiple algorithms and health monitoring
    """
    
    def __init__(self, algorithm: LoadBalancingAlgorithm = LoadBalancingAlgorithm.ROUND_ROBIN):
        self.algorithm = algorithm
        self.vm_pool: List[Dict] = []
        self.request_queue: List[Request] = []
        self.request_history: List[Request] = []
        self.vm_stats: Dict[str, Dict] = {}
        self.current_vm_index = 0
        self.running = False
        self.request_counter = 0
        
        # Load balancing statistics
        self.stats = {
            'total_requests': 0,
            'completed_requests': 0,
            'failed_requests': 0,
            'average_response_time': 0,
            'requests_per_vm': {},
            'algorithm_switches': 0
        }
        
        # Health check settings
        self.health_check_interval = 5  # seconds
        self.health_check_thread = None
        
    def set_vm_pool(self, vm_pool: List[Dict]):
        """Set the VM pool for load balancing"""
        self.vm_pool = vm_pool
        self._initialize_vm_stats()
    
    def _initialize_vm_stats(self):
        """Initialize statistics for each VM"""
        for vm in self.vm_pool:
            vm_id = vm['vm_id']
            self.vm_stats[vm_id] = {
                'total_requests': 0,
                'active_requests': 0,
                'completed_requests': 0,
                'failed_requests': 0,
                'average_response_time': 0,
                'last_health_check': datetime.now().isoformat(),
                'is_healthy': True,
                'weight': 1.0,
                'response_times': []
            }
            self.stats['requests_per_vm'][vm_id] = 0
    
    def start_balancer(self):
        """Start the load balancer"""
        if not self.running:
            self.running = True
            self.health_check_thread = threading.Thread(target=self._health_check_loop, daemon=True)
            self.health_check_thread.start()
            print(f"🔄 Load balancer started with {self.algorithm.value} algorithm")
    
    def stop_balancer(self):
        """Stop the load balancer"""
        self.running = False
        if self.health_check_thread:
            self.health_check_thread.join()
        print("🛑 Load balancer stopped")
    
    def _health_check_loop(self):
        """Background health check for VMs"""
        while self.running:
            self._perform_health_checks()
            time.sleep(self.health_check_interval)
    
    def _perform_health_checks(self):
        """Perform health checks on all VMs"""
        for vm in self.vm_pool:
            vm_id = vm['vm_id']
            is_healthy = self._check_vm_health(vm)
            self.vm_stats[vm_id]['is_healthy'] = is_healthy
            self.vm_stats[vm_id]['last_health_check'] = datetime.now().isoformat()
    
    def _check_vm_health(self, vm: Dict) -> bool:
        """Check if VM is healthy based on metrics"""
        cpu_usage = vm.get('cpu_usage', 0)
        memory_usage = vm.get('memory_usage', 0)
        
        # VM is unhealthy if CPU > 95% or Memory > 98%
        return cpu_usage < 95 and memory_usage < 98
    
    def get_healthy_vms(self) -> List[Dict]:
        """Get list of healthy VMs"""
        healthy_vms = []
        for vm in self.vm_pool:
            vm_id = vm['vm_id']
            if self.vm_stats.get(vm_id, {}).get('is_healthy', True):
                healthy_vms.append(vm)
        return healthy_vms
    
    def create_request(self, size: int = 1, priority: str = "normal") -> Request:
        """Create a new request"""
        self.request_counter += 1
        request_id = f"req-{self.request_counter:06d}"
        request = Request(request_id, size, priority)
        self.request_queue.append(request)
        self.stats['total_requests'] += 1
        return request
    
    def process_requests(self, num_requests: int = 10):
        """Process a batch of requests"""
        for _ in range(num_requests):
            if self.request_queue:
                request = self.request_queue.pop(0)
                self._assign_request_to_vm(request)
    
    def _assign_request_to_vm(self, request: Request):
        """Assign request to VM using selected algorithm"""
        healthy_vms = self.get_healthy_vms()
        
        if not healthy_vms:
            request.status = "failed"
            self.stats['failed_requests'] += 1
            return
        
        # Select VM based on algorithm
        selected_vm = self._select_vm(healthy_vms, request)
        
        if selected_vm:
            request.assigned_vm = selected_vm['vm_id']
            request.status = "processing"
            
            # Update VM statistics
            self._update_vm_stats(selected_vm['vm_id'], request)
            
            # Simulate processing time
            processing_time = self._calculate_processing_time(selected_vm, request)
            request.processing_time = processing_time
            
            # Complete the request
            request.status = "completed"
            self.stats['completed_requests'] += 1
            self.stats['requests_per_vm'][selected_vm['vm_id']] += 1
            
            # Update average response time
            self._update_average_response_time(processing_time)
        else:
            request.status = "failed"
            self.stats['failed_requests'] += 1
        
        # Add to history
        self.request_history.append(request)
    
    def _select_vm(self, healthy_vms: List[Dict], request: Request) -> Optional[Dict]:
        """Select VM based on load balancing algorithm"""
        if not healthy_vms:
            return None
        
        if self.algorithm == LoadBalancingAlgorithm.ROUND_ROBIN:
            return self._round_robin_selection(healthy_vms)
        elif self.algorithm == LoadBalancingAlgorithm.RANDOM:
            return self._random_selection(healthy_vms)
        elif self.algorithm == LoadBalancingAlgorithm.LEAST_CONNECTIONS:
            return self._least_connections_selection(healthy_vms)
        elif self.algorithm == LoadBalancingAlgorithm.WEIGHTED_ROUND_ROBIN:
            return self._weighted_round_robin_selection(healthy_vms)
        elif self.algorithm == LoadBalancingAlgorithm.LEAST_RESPONSE_TIME:
            return self._least_response_time_selection(healthy_vms)
        elif self.algorithm == LoadBalancingAlgorithm.CPU_BASED:
            return self._cpu_based_selection(healthy_vms)
        elif self.algorithm == LoadBalancingAlgorithm.MEMORY_BASED:
            return self._memory_based_selection(healthy_vms)
        else:
            return self._round_robin_selection(healthy_vms)
    
    def _round_robin_selection(self, healthy_vms: List[Dict]) -> Dict:
        """Round robin VM selection"""
        vm = healthy_vms[self.current_vm_index % len(healthy_vms)]
        self.current_vm_index += 1
        return vm
    
    def _random_selection(self, healthy_vms: List[Dict]) -> Dict:
        """Random VM selection"""
        return random.choice(healthy_vms)
    
    def _least_connections_selection(self, healthy_vms: List[Dict]) -> Dict:
        """Select VM with least active connections"""
        min_connections = float('inf')
        selected_vm = None
        
        for vm in healthy_vms:
            vm_id = vm['vm_id']
            active_connections = self.vm_stats[vm_id]['active_requests']
            if active_connections < min_connections:
                min_connections = active_connections
                selected_vm = vm
        
        return selected_vm
    
    def _weighted_round_robin_selection(self, healthy_vms: List[Dict]) -> Dict:
        """Weighted round robin based on VM capacity"""
        # Calculate weights based on available resources
        weights = []
        for vm in healthy_vms:
            cpu_usage = vm.get('cpu_usage', 0)
            memory_usage = vm.get('memory_usage', 0)
            # Higher weight for VMs with more available resources
            weight = (100 - cpu_usage) * (100 - memory_usage) / 10000
            weights.append(max(0.1, weight))  # Minimum weight of 0.1
        
        # Weighted random selection
        total_weight = sum(weights)
        if total_weight > 0:
            rand = random.uniform(0, total_weight)
            cumulative = 0
            for i, weight in enumerate(weights):
                cumulative += weight
                if rand <= cumulative:
                    return healthy_vms[i]
        
        return healthy_vms[0]
    
    def _least_response_time_selection(self, healthy_vms: List[Dict]) -> Dict:
        """Select VM with least average response time"""
        min_response_time = float('inf')
        selected_vm = None
        
        for vm in healthy_vms:
            vm_id = vm['vm_id']
            avg_response_time = self.vm_stats[vm_id]['average_response_time']
            if avg_response_time < min_response_time:
                min_response_time = avg_response_time
                selected_vm = vm
        
        return selected_vm
    
    def _cpu_based_selection(self, healthy_vms: List[Dict]) -> Dict:
        """Select VM with lowest CPU usage"""
        min_cpu = float('inf')
        selected_vm = None
        
        for vm in healthy_vms:
            cpu_usage = vm.get('cpu_usage', 0)
            if cpu_usage < min_cpu:
                min_cpu = cpu_usage
                selected_vm = vm
        
        return selected_vm
    
    def _memory_based_selection(self, healthy_vms: List[Dict]) -> Dict:
        """Select VM with lowest memory usage"""
        min_memory = float('inf')
        selected_vm = None
        
        for vm in healthy_vms:
            memory_usage = vm.get('memory_usage', 0)
            if memory_usage < min_memory:
                min_memory = memory_usage
                selected_vm = vm
        
        return selected_vm
    
    def _calculate_processing_time(self, vm: Dict, request: Request) -> float:
        """Calculate processing time based on VM capacity and request size"""
        base_time = 0.1  # Base processing time in seconds
        
        # Factor in VM load
        cpu_usage = vm.get('cpu_usage', 50)
        memory_usage = vm.get('memory_usage', 50)
        load_factor = (cpu_usage + memory_usage) / 200  # Normalize to 0-1
        
        # Factor in request size and priority
        size_factor = request.size
        priority_factor = {'normal': 1.0, 'high': 0.7, 'critical': 0.5}[request.priority]
        
        # Calculate processing time
        processing_time = base_time * (1 + load_factor) * size_factor * priority_factor
        
        # Add some randomness
        processing_time *= random.uniform(0.8, 1.2)
        
        return round(processing_time, 3)
    
    def _update_vm_stats(self, vm_id: str, request: Request):
        """Update VM statistics"""
        if vm_id in self.vm_stats:
            self.vm_stats[vm_id]['total_requests'] += 1
            self.vm_stats[vm_id]['active_requests'] += 1
            self.vm_stats[vm_id]['completed_requests'] += 1
            self.vm_stats[vm_id]['response_times'].append(request.processing_time)
            
            # Keep only last 100 response times
            if len(self.vm_stats[vm_id]['response_times']) > 100:
                self.vm_stats[vm_id]['response_times'] = self.vm_stats[vm_id]['response_times'][-100:]
            
            # Update average response time
            response_times = self.vm_stats[vm_id]['response_times']
            self.vm_stats[vm_id]['average_response_time'] = sum(response_times) / len(response_times)
    
    def _update_average_response_time(self, processing_time: float):
        """Update overall average response time"""
        total_completed = self.stats['completed_requests']
        if total_completed > 0:
            current_avg = self.stats['average_response_time']
            new_avg = ((current_avg * (total_completed - 1)) + processing_time) / total_completed
            self.stats['average_response_time'] = round(new_avg, 3)
        else:
            self.stats['average_response_time'] = processing_time
    
    def switch_algorithm(self, new_algorithm: LoadBalancingAlgorithm):
        """Switch load balancing algorithm"""
        old_algorithm = self.algorithm
        self.algorithm = new_algorithm
        self.current_vm_index = 0  # Reset round robin index
        self.stats['algorithm_switches'] += 1
        print(f"🔄 Load balancing algorithm changed: {old_algorithm.value} → {new_algorithm.value}")
    
    def get_balancer_stats(self) -> Dict:
        """Get load balancer statistics"""
        return {
            'algorithm': self.algorithm.value,
            'total_requests': self.stats['total_requests'],
            'completed_requests': self.stats['completed_requests'],
            'failed_requests': self.stats['failed_requests'],
            'success_rate': round((self.stats['completed_requests'] / max(1, self.stats['total_requests'])) * 100, 2),
            'average_response_time': self.stats['average_response_time'],
            'requests_per_vm': self.stats['requests_per_vm'],
            'algorithm_switches': self.stats['algorithm_switches'],
            'queue_length': len(self.request_queue),
            'healthy_vms': len(self.get_healthy_vms()),
            'total_vms': len(self.vm_pool)
        }
    
    def get_vm_performance(self) -> List[Dict]:
        """Get performance metrics for each VM"""
        performance = []
        for vm in self.vm_pool:
            vm_id = vm['vm_id']
            stats = self.vm_stats.get(vm_id, {})
            
            performance.append({
                'vm_id': vm_id,
                'region': vm.get('region', 'unknown'),
                'cpu_usage': vm.get('cpu_usage', 0),
                'memory_usage': vm.get('memory_usage', 0),
                'is_healthy': stats.get('is_healthy', True),
                'total_requests': stats.get('total_requests', 0),
                'active_requests': stats.get('active_requests', 0),
                'average_response_time': round(stats.get('average_response_time', 0), 3),
                'load_balancer_requests': self.stats['requests_per_vm'].get(vm_id, 0)
            })
        
        return performance
    
    def save_balancer_data(self, filepath: str = "data/load_balancer.json"):
        """Save load balancer data to file"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        data = {
            'algorithm': self.algorithm.value,
            'stats': self.stats,
            'vm_stats': self.vm_stats,
            'request_history': [req.to_dict() for req in self.request_history[-100:]],  # Last 100 requests
            'saved_at': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_balancer_data(self, filepath: str = "data/load_balancer.json"):
        """Load load balancer data from file"""
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                data = json.load(f)
                self.stats = data.get('stats', self.stats)
                self.vm_stats = data.get('vm_stats', {})
    
    def print_balancer_status(self):
        """Print load balancer status"""
        print("\n" + "="*80)
        print("⚖️  LOAD BALANCER STATUS")
        print("="*80)
        
        stats = self.get_balancer_stats()
        print(f"Algorithm: {stats['algorithm']}")
        print(f"Total Requests: {stats['total_requests']}")
        print(f"Success Rate: {stats['success_rate']}%")
        print(f"Average Response Time: {stats['average_response_time']}s")
        print(f"Healthy VMs: {stats['healthy_vms']}/{stats['total_vms']}")
        print(f"Queue Length: {stats['queue_length']}")
        
        print(f"\n📊 VM Performance:")
        print(f"{'VM ID':<10} {'Region':<12} {'CPU%':<8} {'Memory%':<10} {'Healthy':<8} {'Requests':<10} {'Avg Time':<10}")
        print("-"*80)
        
        performance = self.get_vm_performance()
        for vm_perf in performance:
            healthy_icon = "✅" if vm_perf['is_healthy'] else "❌"
            print(f"{vm_perf['vm_id']:<10} {vm_perf['region']:<12} {vm_perf['cpu_usage']:<8.1f} {vm_perf['memory_usage']:<10.1f} {healthy_icon:<8} {vm_perf['total_requests']:<10} {vm_perf['average_response_time']:<10}")


# Example usage and testing
if __name__ == "__main__":
    # Create sample VM pool
    sample_vms = [
        {'vm_id': 'vm-001', 'region': 'us-east-1', 'cpu_usage': 45.2, 'memory_usage': 52.1},
        {'vm_id': 'vm-002', 'region': 'us-west-2', 'cpu_usage': 78.5, 'memory_usage': 82.3},
        {'vm_id': 'vm-003', 'region': 'eu-west-1', 'cpu_usage': 25.1, 'memory_usage': 35.4},
        {'vm_id': 'vm-004', 'region': 'ap-southeast-1', 'cpu_usage': 92.3, 'memory_usage': 88.7}
    ]
    
    # Create load balancer
    lb = LoadBalancer(algorithm=LoadBalancingAlgorithm.ROUND_ROBIN)
    lb.set_vm_pool(sample_vms)
    lb.start_balancer()
    
    print("⚖️ Load Balancer Demo")
    print("="*40)
    
    # Create and process requests
    for i in range(20):
        request = lb.create_request(size=random.randint(1, 3), priority=random.choice(['normal', 'high', 'critical']))
        lb.process_requests(1)
        time.sleep(0.1)  # Small delay to see progression
    
    # Print status
    lb.print_balancer_status()
    
    # Test algorithm switching
    lb.switch_algorithm(LoadBalancingAlgorithm.LEAST_CONNECTIONS)
    
    # Process more requests with new algorithm
    for i in range(10):
        request = lb.create_request()
        lb.process_requests(1)
    
    # Print final status
    lb.print_balancer_status()
    
    # Save data
    lb.save_balancer_data()
    print(f"\n💾 Load balancer data saved")
    
    lb.stop_balancer()

