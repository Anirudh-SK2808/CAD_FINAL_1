"""
CloudPulse VM Simulation Module
Simulates virtual machines with dynamic metrics and lifecycle management
"""

import random
import time
import json
import threading
from datetime import datetime
from typing import List, Dict, Optional
import psutil
import os


class VirtualMachine:
    """
    Represents a virtual machine with dynamic metrics and state management
    """
    
    def __init__(self, vm_id: str, region: str = "us-east-1"):
        self.vm_id = vm_id
        self.region = region
        self.cpu_usage = 0.0
        self.memory_usage = 0.0
        self.io_load = 0.0
        self.network_usage = 0.0
        self.status = "running"
        self.created_at = datetime.now()
        self.last_updated = datetime.now()
        self.cluster_assignment = None
        self.migration_suggested = False
        
    def update_metrics(self):
        """Update VM metrics with realistic random values"""
        # Simulate realistic cloud VM behavior
        base_cpu = random.uniform(10, 80)
        base_memory = random.uniform(20, 85)
        
        # Add some correlation between metrics
        correlation_factor = random.uniform(0.7, 1.3)
        
        self.cpu_usage = max(0, min(100, base_cpu * correlation_factor))
        self.memory_usage = max(0, min(100, base_memory * correlation_factor))
        self.io_load = random.uniform(5, 95)
        self.network_usage = random.uniform(10, 80)
        self.last_updated = datetime.now()
        
    def get_metrics(self) -> Dict:
        """Return current VM metrics as dictionary"""
        return {
            'vm_id': self.vm_id,
            'region': self.region,
            'cpu_usage': round(self.cpu_usage, 2),
            'memory_usage': round(self.memory_usage, 2),
            'io_load': round(self.io_load, 2),
            'network_usage': round(self.network_usage, 2),
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'last_updated': self.last_updated.isoformat(),
            'cluster_assignment': self.cluster_assignment,
            'migration_suggested': self.migration_suggested
        }
    
    def is_overloaded(self) -> bool:
        """Check if VM is overloaded based on thresholds"""
        return self.cpu_usage > 85 or self.memory_usage > 90
    
    def is_underutilized(self) -> bool:
        """Check if VM is underutilized"""
        return self.cpu_usage < 30 and self.memory_usage < 40
    
    def suggest_migration(self, target_region: str = None):
        """Mark VM for migration suggestion"""
        self.migration_suggested = True
        if target_region:
            self.region = target_region
    
    def execute_migration(self, target_region: str, reason: str = "Load balancing"):
        """Execute VM migration to target region"""
        old_region = self.region
        self.region = target_region
        self.migration_suggested = False
        
        # Simulate migration impact on metrics
        # Reduce load slightly after migration
        self.cpu_usage = max(10, self.cpu_usage * 0.8)
        self.memory_usage = max(15, self.memory_usage * 0.85)
        
        print(f"🔄 VM {self.vm_id} migrated: {old_region} → {target_region} ({reason})")
        return {
            'vm_id': self.vm_id,
            'from_region': old_region,
            'to_region': target_region,
            'reason': reason,
            'new_cpu': self.cpu_usage,
            'new_memory': self.memory_usage
        }
    
    def to_dict(self):
        """Convert VM to dictionary format for optimization"""
        return {
            'vm_id': self.vm_id,
            'region': self.region,
            'cpu_usage': self.cpu_usage,
            'memory_usage': self.memory_usage,
            'network_usage': self.network_usage,
            'io_load': self.io_load,
            'status': self.status,
            'cluster_assignment': self.cluster_assignment,
            'migration_suggested': self.migration_suggested
        }


class VMPool:
    """
    Manages a pool of virtual machines with dynamic updates
    """
    
    def __init__(self, num_vms: int = 12, regions: List[str] = None):
        self.vms: List[VirtualMachine] = []
        self.regions = regions or ["us-east-1", "us-west-2", "eu-west-1", "ap-southeast-1"]
        self.update_interval = 3  # seconds
        self.running = False
        self.update_thread = None
        
        # Initialize VM pool
        self._create_vm_pool(num_vms)
        
    def _create_vm_pool(self, num_vms: int):
        """Create initial pool of VMs"""
        for i in range(num_vms):
            vm_id = f"vm-{i+1:03d}"
            region = random.choice(self.regions)
            vm = VirtualMachine(vm_id, region)
            vm.update_metrics()  # Initialize with random metrics
            self.vms.append(vm)
    
    def start_simulation(self):
        """Start the VM metrics simulation"""
        if not self.running:
            self.running = True
            self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
            self.update_thread.start()
            print(f"VM Pool simulation started with {len(self.vms)} VMs")
    
    def stop_simulation(self):
        """Stop the VM metrics simulation"""
        self.running = False
        if self.update_thread:
            self.update_thread.join()
        print("VM Pool simulation stopped")
    
    def _update_loop(self):
        """Background thread to continuously update VM metrics"""
        while self.running:
            for vm in self.vms:
                vm.update_metrics()
            time.sleep(self.update_interval)
    
    def get_all_metrics(self) -> List[Dict]:
        """Get metrics for all VMs"""
        return [vm.get_metrics() for vm in self.vms]
    
    def get_vm_by_id(self, vm_id: str) -> Optional[VirtualMachine]:
        """Get specific VM by ID"""
        for vm in self.vms:
            if vm.vm_id == vm_id:
                return vm
        return None
    
    def get_overloaded_vms(self) -> List[VirtualMachine]:
        """Get list of overloaded VMs"""
        return [vm for vm in self.vms if vm.is_overloaded()]
    
    def get_underutilized_vms(self) -> List[VirtualMachine]:
        """Get list of underutilized VMs"""
        return [vm for vm in self.vms if vm.is_underutilized()]
    
    def get_vms_by_region(self, region: str) -> List[VirtualMachine]:
        """Get VMs in specific region"""
        return [vm for vm in self.vms if vm.region == region]
    
    def get_cluster_data(self) -> List[List[float]]:
        """Get CPU and memory data for clustering"""
        return [[vm.cpu_usage, vm.memory_usage] for vm in self.vms]
    
    def execute_migration(self, vm_id: str, target_region: str, reason: str = "Load balancing") -> Dict:
        """Execute migration for specific VM"""
        vm = self.get_vm_by_id(vm_id)
        if vm:
            return vm.execute_migration(target_region, reason)
        return None
    
    def execute_migrations(self, migration_plan: List[Dict]) -> List[Dict]:
        """Execute multiple VM migrations"""
        executed_migrations = []
        
        for migration in migration_plan:
            vm_id = migration.get('vm_id')
            target_region = migration.get('target_region')
            reason = migration.get('reason', 'Load balancing')
            
            if vm_id and target_region:
                result = self.execute_migration(vm_id, target_region, reason)
                if result:
                    executed_migrations.append(result)
        
        return executed_migrations
    
    def get_migration_candidates(self) -> List[VirtualMachine]:
        """Get VMs that are candidates for migration"""
        return [vm for vm in self.vms if vm.migration_suggested or vm.is_overloaded()]
    
    def get_available_regions(self) -> List[str]:
        """Get list of available regions"""
        return list(set([vm.region for vm in self.vms]))
    
    def get_region_load(self) -> Dict[str, Dict]:
        """Get load statistics by region"""
        region_stats = {}
        
        for vm in self.vms:
            region = vm.region
            if region not in region_stats:
                region_stats[region] = {
                    'vm_count': 0,
                    'total_cpu': 0,
                    'total_memory': 0,
                    'total_network': 0,
                    'total_io': 0,
                    'avg_cpu': 0,
                    'avg_memory': 0,
                    'avg_network': 0,
                    'avg_io': 0,
                    'overloaded_vms': 0
                }
            
            stats = region_stats[region]
            stats['vm_count'] += 1
            stats['total_cpu'] += vm.cpu_usage
            stats['total_memory'] += vm.memory_usage
            stats['total_network'] += vm.network_usage
            stats['total_io'] += vm.io_load
            
            if vm.is_overloaded():
                stats['overloaded_vms'] += 1
        
        # Calculate averages
        for region, stats in region_stats.items():
            if stats['vm_count'] > 0:
                stats['avg_cpu'] = stats['total_cpu'] / stats['vm_count']
                stats['avg_memory'] = stats['total_memory'] / stats['vm_count']
                stats['avg_network'] = stats['total_network'] / stats['vm_count']
                stats['avg_io'] = stats['total_io'] / stats['vm_count']
        
        return region_stats
    
    def execute_migrations(self, migration_plan: List[Dict]) -> List[Dict]:
        """Execute VM migrations based on migration plan"""
        executed_migrations = []
        
        for migration in migration_plan:
            vm_id = migration['vm_id']
            vm = self.get_vm_by_id(vm_id)
            
            if vm:
                # Store original state
                original_region = vm.region
                original_cpu = vm.cpu_usage
                original_memory = vm.memory_usage
                
                # Perform migration
                vm.region = migration['to_region']
                vm.cpu_usage = migration.get('new_cpu', vm.cpu_usage)
                vm.memory_usage = migration.get('new_memory', vm.memory_usage)
                vm.migration_suggested = False
                
                # Create migration record
                migration_record = {
                    'vm_id': vm_id,
                    'from_region': original_region,
                    'to_region': migration['to_region'],
                    'reason': migration.get('reason', 'Load balancing'),
                    'new_cpu': vm.cpu_usage,
                    'new_memory': vm.memory_usage,
                    'timestamp': datetime.now().isoformat()
                }
                
                executed_migrations.append(migration_record)
        
        return executed_migrations
    
    def save_metrics_to_file(self, filepath: str = "data/vm_metrics.json"):
        """Save current metrics to JSON file"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(self.get_all_metrics(), f, indent=2)
    
    def load_metrics_from_file(self, filepath: str = "data/vm_metrics.json"):
        """Load metrics from JSON file"""
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                data = json.load(f)
                # Update existing VMs with loaded data
                for vm_data in data:
                    vm = self.get_vm_by_id(vm_data['vm_id'])
                    if vm:
                        vm.cpu_usage = vm_data['cpu_usage']
                        vm.memory_usage = vm_data['memory_usage']
                        vm.io_load = vm_data['io_load']
                        vm.network_usage = vm_data['network_usage']
                        vm.cluster_assignment = vm_data.get('cluster_assignment')
                        vm.migration_suggested = vm_data.get('migration_suggested', False)
    
    def print_status(self):
        """Print current status of all VMs"""
        print("\n" + "="*80)
        print("🖥️  VIRTUAL MACHINE POOL STATUS")
        print("="*80)
        print(f"{'VM ID':<10} {'Region':<12} {'CPU%':<8} {'Memory%':<10} {'Status':<12} {'Cluster':<10}")
        print("-"*80)
        
        for vm in self.vms:
            status_icon = "🔴" if vm.is_overloaded() else "🟢" if vm.is_underutilized() else "🟡"
            cluster = vm.cluster_assignment or "N/A"
            print(f"{vm.vm_id:<10} {vm.region:<12} {vm.cpu_usage:<8.1f} {vm.memory_usage:<10.1f} {status_icon:<12} {cluster:<10}")
        
        overloaded = len(self.get_overloaded_vms())
        underutilized = len(self.get_underutilized_vms())
        print(f"\n📊 Summary: {overloaded} overloaded, {underutilized} underutilized, {len(self.vms)} total")


# Example usage and testing
if __name__ == "__main__":
    # Create VM pool
    vm_pool = VMPool(num_vms=12)
    
    # Start simulation
    vm_pool.start_simulation()
    
    try:
        # Run for 30 seconds to see dynamic updates
        for i in range(10):
            time.sleep(3)
            vm_pool.print_status()
            
            # Save metrics
            vm_pool.save_metrics_to_file()
            
    except KeyboardInterrupt:
        print("\n🛑 Simulation interrupted by user")
    finally:
        vm_pool.stop_simulation()
        print("✅ VM simulation completed")
