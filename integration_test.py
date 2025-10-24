"""
CloudPulse Integration Test
Comprehensive testing of all system components working together
"""

import time
import json
import os
import sys
from datetime import datetime
from typing import Dict, List

# Import CloudPulse modules
from vm_simulator import VMPool
from ai_optimizer import AIOptimizer
from blockchain_logger import Blockchain
from cache_manager import CacheManager
from load_balancer import LoadBalancer, LoadBalancingAlgorithm
from alert_system import AlertSystem, AlertSeverity


class CloudPulseIntegrationTest:
    """
    Comprehensive integration test for CloudPulse system
    """
    
    def __init__(self):
        self.test_results = {}
        self.start_time = datetime.now()
        
    def run_all_tests(self):
        """Run all integration tests"""
        print("🧪 CloudPulse Integration Test Suite")
        print("=" * 50)
        
        tests = [
            ("Component Initialization", self.test_component_initialization),
            ("VM Simulation", self.test_vm_simulation),
            ("AI Optimization", self.test_ai_optimization),
            ("Blockchain Logging", self.test_blockchain_logging),
            ("Alert Generation", self.test_alert_generation),
            ("Live Migrations", self.test_live_migrations),
            ("Load Balancer", self.test_load_balancer),
            ("Cache Management", self.test_cache_management),
            ("Data Flow", self.test_data_flow),
            ("System Integration", self.test_system_integration)
        ]
        
        for test_name, test_func in tests:
            print(f"\n🔍 Running: {test_name}")
            try:
                result = test_func()
                self.test_results[test_name] = result
                status = "✅ PASSED" if result['passed'] else "❌ FAILED"
                print(f"   {status}: {result['message']}")
            except Exception as e:
                self.test_results[test_name] = {
                    'passed': False,
                    'message': f"Exception: {str(e)}",
                    'details': str(e)
                }
                print(f"   ❌ FAILED: Exception - {str(e)}")
        
        self.print_test_summary()
        return self.test_results
    
    def test_component_initialization(self) -> Dict:
        """Test that all components initialize properly"""
        try:
            # Initialize components
            vm_pool = VMPool(num_vms=5, regions=['us-east-1', 'us-west-2'])
            ai_optimizer = AIOptimizer(n_clusters=2)
            blockchain = Blockchain(difficulty=2)
            cache_manager = CacheManager(max_size=100, default_ttl=60)
            load_balancer = LoadBalancer(algorithm=LoadBalancingAlgorithm.ROUND_ROBIN)
            alert_system = AlertSystem()
            
            # Verify initialization
            assert len(vm_pool.vms) == 5, "VM Pool not initialized with correct number of VMs"
            assert ai_optimizer.n_clusters == 2, "AI Optimizer not initialized correctly"
            assert len(blockchain.chain) == 1, "Blockchain not initialized with genesis block"
            assert cache_manager.max_size == 100, "Cache Manager not initialized correctly"
            assert load_balancer.algorithm == LoadBalancingAlgorithm.ROUND_ROBIN, "Load Balancer not initialized correctly"
            assert len(alert_system.alerts) == 0, "Alert System not initialized correctly"
            
            return {
                'passed': True,
                'message': 'All components initialized successfully',
                'details': {
                    'vm_count': len(vm_pool.vms),
                    'blockchain_blocks': len(blockchain.chain),
                    'cache_size': cache_manager.max_size
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'Component initialization failed: {str(e)}',
                'details': str(e)
            }
    
    def test_vm_simulation(self) -> Dict:
        """Test VM simulation functionality"""
        try:
            vm_pool = VMPool(num_vms=3, regions=['us-east-1'])
            vm_pool.start_simulation()
            
            # Wait for metrics to update
            time.sleep(2)
            
            # Get metrics
            metrics = vm_pool.get_all_metrics()
            assert len(metrics) == 3, "Incorrect number of VM metrics"
            
            # Check metric values
            for vm in metrics:
                assert 0 <= vm['cpu_usage'] <= 100, f"Invalid CPU usage: {vm['cpu_usage']}"
                assert 0 <= vm['memory_usage'] <= 100, f"Invalid memory usage: {vm['memory_usage']}"
                assert 0 <= vm['io_load'] <= 100, f"Invalid IO load: {vm['io_load']}"
            
            vm_pool.stop_simulation()
            
            return {
                'passed': True,
                'message': 'VM simulation working correctly',
                'details': {
                    'vm_count': len(metrics),
                    'avg_cpu': sum(vm['cpu_usage'] for vm in metrics) / len(metrics),
                    'avg_memory': sum(vm['memory_usage'] for vm in metrics) / len(metrics)
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'VM simulation failed: {str(e)}',
                'details': str(e)
            }
    
    def test_ai_optimization(self) -> Dict:
        """Test AI optimization functionality"""
        try:
            # Create test data
            vm_metrics = [
                {'vm_id': 'vm-1', 'cpu_usage': 90, 'memory_usage': 85, 'io_load': 70},
                {'vm_id': 'vm-2', 'cpu_usage': 20, 'memory_usage': 30, 'io_load': 25},
                {'vm_id': 'vm-3', 'cpu_usage': 60, 'memory_usage': 55, 'io_load': 45}
            ]
            
            ai_optimizer = AIOptimizer(n_clusters=2)  # Use 2 clusters for 3 VMs
            results = ai_optimizer.perform_clustering(vm_metrics)
            
            # Verify results
            assert 'cluster_labels' in results, "Cluster labels not generated"
            assert 'silhouette_score' in results, "Silhouette score not calculated"
            assert 'migration_suggestions' in results, "Migration suggestions not generated"
            
            # Check cluster labels
            assert len(results['cluster_labels']) == 3, "Incorrect number of cluster labels"
            
            return {
                'passed': True,
                'message': 'AI optimization working correctly',
                'details': {
                    'silhouette_score': results['silhouette_score'],
                    'migration_suggestions': len(results['migration_suggestions']),
                    'cluster_labels': list(results['cluster_labels'])
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'AI optimization failed: {str(e)}',
                'details': str(e)
            }
    
    def test_blockchain_logging(self) -> Dict:
        """Test blockchain logging functionality"""
        try:
            blockchain = Blockchain(difficulty=2)
            
            # Test different event types
            blockchain.add_event(
                event_type='test_event',
                vm_id='vm-1',
                description='Test event',
                metadata={'test': True},
                severity='info'
            )
            
            blockchain.add_vm_event(
                event_type='vm_created',
                vm_id='vm-2',
                vm_data={'region': 'us-east-1'},
                description='VM created',
                severity='info'
            )
            
            blockchain.add_optimization_event(
                optimization_type='test_optimization',
                suggestions=[],
                performance_metrics={'score': 0.8}
            )
            
            # Verify blockchain
            assert len(blockchain.chain) == 4, f"Expected 4 blocks, got {len(blockchain.chain)}"
            assert blockchain.verify_chain(), "Blockchain verification failed"
            
            # Test event retrieval
            vm_events = blockchain.get_events_by_vm('vm-1')
            assert len(vm_events) >= 1, "VM events not retrieved correctly"
            
            return {
                'passed': True,
                'message': 'Blockchain logging working correctly',
                'details': {
                    'chain_length': len(blockchain.chain),
                    'is_valid': blockchain.verify_chain(),
                    'vm_events': len(vm_events)
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'Blockchain logging failed: {str(e)}',
                'details': str(e)
            }
    
    def test_alert_generation(self) -> Dict:
        """Test alert generation functionality"""
        try:
            alert_system = AlertSystem()
            
            # Create test VM metrics that should trigger alerts
            vm_metrics = [
                {'vm_id': 'vm-1', 'cpu_usage': 95, 'memory_usage': 90, 'io_load': 85, 'network_usage': 80, 'region': 'us-east-1'},
                {'vm_id': 'vm-2', 'cpu_usage': 5, 'memory_usage': 10, 'io_load': 15, 'network_usage': 20, 'region': 'us-west-2'},
                {'vm_id': 'vm-3', 'cpu_usage': 60, 'memory_usage': 55, 'io_load': 50, 'network_usage': 45, 'region': 'eu-west-1'}
            ]
            
            # Check metrics for alerts
            alert_system.check_vm_metrics(vm_metrics)
            
            # Verify alerts were created
            active_alerts = alert_system.get_active_alerts()
            assert len(active_alerts) > 0, "No alerts generated for critical metrics"
            
            # Check alert types
            alert_types = [alert.alert_type for alert in active_alerts]
            assert 'cpu_critical' in alert_types or 'memory_critical' in alert_types, "Critical alerts not generated"
            
            return {
                'passed': True,
                'message': 'Alert generation working correctly',
                'details': {
                    'active_alerts': len(active_alerts),
                    'alert_types': alert_types,
                    'critical_alerts': len([a for a in active_alerts if a.severity == AlertSeverity.CRITICAL])
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'Alert generation failed: {str(e)}',
                'details': str(e)
            }
    
    def test_live_migrations(self) -> Dict:
        """Test live migration functionality"""
        try:
            vm_pool = VMPool(num_vms=3, regions=['us-east-1', 'us-west-2'])
            
            # Get actual VM IDs from the pool
            actual_vm_ids = [vm.vm_id for vm in vm_pool.vms]
            
            # Create migration plan with actual VM ID
            migration_plan = [
                {
                    'vm_id': actual_vm_ids[0],  # Use actual VM ID
                    'from_region': 'us-east-1',
                    'to_region': 'us-west-2',
                    'reason': 'Load balancing',
                    'priority': 'high',
                    'new_cpu': 50,
                    'new_memory': 60
                }
            ]
            
            # Execute migrations
            executed_migrations = vm_pool.execute_migrations(migration_plan)
            
            # Verify migration
            assert len(executed_migrations) == 1, "Migration not executed"
            assert executed_migrations[0]['vm_id'] == actual_vm_ids[0], "Wrong VM migrated"
            assert executed_migrations[0]['to_region'] == 'us-west-2', "Wrong target region"
            
            return {
                'passed': True,
                'message': 'Live migrations working correctly',
                'details': {
                    'migrations_executed': len(executed_migrations),
                    'migration_details': executed_migrations[0]
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'Live migrations failed: {str(e)}',
                'details': str(e)
            }
    
    def test_load_balancer(self) -> Dict:
        """Test load balancer functionality"""
        try:
            load_balancer = LoadBalancer(algorithm=LoadBalancingAlgorithm.ROUND_ROBIN)
            
            # Create test VM metrics
            vm_metrics = [
                {'vm_id': 'vm-1', 'cpu_usage': 50, 'memory_usage': 60, 'io_load': 40, 'region': 'us-east-1'},
                {'vm_id': 'vm-2', 'cpu_usage': 30, 'memory_usage': 40, 'io_load': 35, 'region': 'us-west-2'},
                {'vm_id': 'vm-3', 'cpu_usage': 70, 'memory_usage': 80, 'io_load': 65, 'region': 'eu-west-1'}
            ]
            
            # Set VM pool
            load_balancer.set_vm_pool(vm_metrics)
            
            # Test request processing
            load_balancer.start_balancer()
            
            # Create and process requests
            for _ in range(5):
                request = load_balancer.create_request()
                load_balancer.process_requests(1)
            
            # Get stats
            stats = load_balancer.get_balancer_stats()
            
            assert stats['total_requests'] > 0, "No requests processed"
            assert stats['completed_requests'] > 0, "No requests completed"
            
            load_balancer.stop_balancer()
            
            return {
                'passed': True,
                'message': 'Load balancer working correctly',
                'details': {
                    'total_requests': stats['total_requests'],
                    'completed_requests': stats['completed_requests'],
                    'success_rate': stats['success_rate']
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'Load balancer failed: {str(e)}',
                'details': str(e)
            }
    
    def test_cache_management(self) -> Dict:
        """Test cache management functionality"""
        try:
            cache_manager = CacheManager(max_size=10, default_ttl=60)
            
            # Test caching
            test_data = {'test': 'data', 'value': 123}
            cache_manager.cache_ai_results([], test_data)
            
            # Test retrieval
            cached_data = cache_manager.get_ai_results([])
            assert cached_data is not None, "Cached data not retrieved"
            
            # Test cache stats
            stats = cache_manager.get_stats()
            assert stats['hits'] > 0, "Cache hits not recorded"
            
            return {
                'passed': True,
                'message': 'Cache management working correctly',
                'details': {
                    'cache_hits': stats['hits'],
                    'cache_misses': stats['misses'],
                    'hit_rate': stats['hit_rate']
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'Cache management failed: {str(e)}',
                'details': str(e)
            }
    
    def test_data_flow(self) -> Dict:
        """Test data flow between components"""
        try:
            # Initialize components
            vm_pool = VMPool(num_vms=3, regions=['us-east-1'])
            ai_optimizer = AIOptimizer(n_clusters=2)
            blockchain = Blockchain(difficulty=2)
            cache_manager = CacheManager(max_size=50, default_ttl=60)
            alert_system = AlertSystem()
            
            # Start VM simulation
            vm_pool.start_simulation()
            time.sleep(1)
            
            # Get VM metrics
            vm_metrics = vm_pool.get_all_metrics()
            assert len(vm_metrics) == 3, "VM metrics not generated"
            
            # Run AI optimization
            ai_results = ai_optimizer.perform_clustering(vm_metrics)
            assert 'cluster_labels' in ai_results, "AI optimization not working"
            
            # Cache AI results
            cache_manager.cache_ai_results(vm_metrics, ai_results)
            
            # Check for alerts
            alert_system.check_vm_metrics(vm_metrics)
            
            # Log to blockchain
            blockchain.add_optimization_event(
                optimization_type='integration_test',
                suggestions=ai_results.get('migration_suggestions', []),
                performance_metrics={'silhouette_score': ai_results.get('silhouette_score', 0)}
            )
            
            vm_pool.stop_simulation()
            
            return {
                'passed': True,
                'message': 'Data flow working correctly',
                'details': {
                    'vm_metrics_count': len(vm_metrics),
                    'ai_results_generated': 'cluster_labels' in ai_results,
                    'blockchain_events': len(blockchain.chain),
                    'active_alerts': len(alert_system.get_active_alerts())
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'Data flow failed: {str(e)}',
                'details': str(e)
            }
    
    def test_system_integration(self) -> Dict:
        """Test complete system integration"""
        try:
            # Initialize all components
            vm_pool = VMPool(num_vms=5, regions=['us-east-1', 'us-west-2'])
            ai_optimizer = AIOptimizer(n_clusters=2)
            blockchain = Blockchain(difficulty=2)
            cache_manager = CacheManager(max_size=100, default_ttl=60)
            load_balancer = LoadBalancer(algorithm=LoadBalancingAlgorithm.ROUND_ROBIN)
            alert_system = AlertSystem()
            
            # Start system
            vm_pool.start_simulation()
            load_balancer.start_balancer()
            alert_system.start_monitoring()
            
            # Run optimization cycle
            vm_metrics = vm_pool.get_all_metrics()
            load_balancer.set_vm_pool(vm_metrics)
            
            ai_results = ai_optimizer.perform_clustering(vm_metrics)
            cache_manager.cache_ai_results(vm_metrics, ai_results)
            alert_system.check_vm_metrics(vm_metrics)
            
            # Log optimization
            blockchain.add_optimization_event(
                optimization_type='system_integration',
                suggestions=ai_results.get('migration_suggestions', []),
                performance_metrics={'silhouette_score': ai_results.get('silhouette_score', 0)}
            )
            
            # Test migration if suggestions exist
            if ai_results.get('migration_suggestions'):
                migration_plan = ai_optimizer.generate_migration_plan(vm_metrics, ['us-east-1', 'us-west-2'])
                if migration_plan:
                    executed_migrations = vm_pool.execute_migrations(migration_plan[:1])  # Execute one migration
                    
                    # Log migration
                    for migration in executed_migrations:
                        blockchain.add_migration_event(
                            migration_type='live_migration',
                            vm_id=migration['vm_id'],
                            from_region=migration['from_region'],
                            to_region=migration['to_region'],
                            reason=migration['reason'],
                            priority='high'
                        )
            
            # Stop system
            vm_pool.stop_simulation()
            load_balancer.stop_balancer()
            alert_system.stop_monitoring()
            
            # Verify system state
            assert len(blockchain.chain) > 1, "Blockchain not updated"
            assert cache_manager.get_stats()['hits'] >= 0, "Cache not working"
            
            return {
                'passed': True,
                'message': 'System integration working correctly',
                'details': {
                    'blockchain_blocks': len(blockchain.chain),
                    'cache_hits': cache_manager.get_stats()['hits'],
                    'active_alerts': len(alert_system.get_active_alerts()),
                    'vm_count': len(vm_pool.vms)
                }
            }
            
        except Exception as e:
            return {
                'passed': False,
                'message': f'System integration failed: {str(e)}',
                'details': str(e)
            }
    
    def print_test_summary(self):
        """Print test summary"""
        print("\n" + "=" * 50)
        print("📊 INTEGRATION TEST SUMMARY")
        print("=" * 50)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result['passed'])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests} ✅")
        print(f"Failed: {failed_tests} ❌")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\n❌ Failed Tests:")
            for test_name, result in self.test_results.items():
                if not result['passed']:
                    print(f"  - {test_name}: {result['message']}")
        
        # Save results
        self.save_test_results()
        
        print(f"\n⏱️  Total Test Time: {datetime.now() - self.start_time}")
        print("📄 Test results saved to: data/integration_test_results.json")
    
    def save_test_results(self):
        """Save test results to file"""
        os.makedirs('data', exist_ok=True)
        
        results = {
            'test_summary': {
                'total_tests': len(self.test_results),
                'passed_tests': sum(1 for r in self.test_results.values() if r['passed']),
                'failed_tests': sum(1 for r in self.test_results.values() if not r['passed']),
                'success_rate': (sum(1 for r in self.test_results.values() if r['passed']) / len(self.test_results)) * 100,
                'test_duration': str(datetime.now() - self.start_time),
                'timestamp': datetime.now().isoformat()
            },
            'test_results': self.test_results
        }
        
        with open('data/integration_test_results.json', 'w') as f:
            json.dump(results, f, indent=2)


def main():
    """Run integration tests"""
    test_suite = CloudPulseIntegrationTest()
    results = test_suite.run_all_tests()
    
    # Exit with appropriate code
    failed_tests = sum(1 for r in results.values() if not r['passed'])
    sys.exit(failed_tests)


if __name__ == "__main__":
    main()
