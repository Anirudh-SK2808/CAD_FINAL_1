"""
CloudPulse Main Orchestrator
Coordinates all system components and provides CLI interface
"""

import time
import threading
import signal
import sys
import os
from datetime import datetime
from typing import Dict, List
import json
import argparse

# Import CloudPulse modules
from vm_simulator import VMPool
from ai_optimizer import AIOptimizer
from blockchain_logger import Blockchain
from cache_manager import CacheManager
from load_balancer import LoadBalancer, LoadBalancingAlgorithm
from alert_system import AlertSystem, AlertSeverity


class CloudPulseOrchestrator:
    """
    Main orchestrator for CloudPulse system
    Coordinates all components and manages system lifecycle
    """
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config = self.load_config()
        
        # Initialize components
        self.vm_pool = None
        self.ai_optimizer = None
        self.blockchain = None
        self.cache_manager = None
        self.load_balancer = None
        self.alert_system = None
        
        # System state
        self.running = False
        self.optimization_interval = self.config.get('optimization_interval', 30)
        self.monitoring_interval = self.config.get('monitoring_interval', 10)
        
        # Threads
        self.optimization_thread = None
        self.monitoring_thread = None
        
        # Statistics
        self.stats = {
            'start_time': None,
            'optimization_cycles': 0,
            'alerts_generated': 0,
            'migrations_suggested': 0,
            'migrations_executed': 0,
            'blockchain_events': 0
        }
    
    def load_config(self) -> Dict:
        """Load configuration from file"""
        default_config = {
            'num_vms': 12,
            'regions': ['us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1'],
            'optimization_interval': 30,
            'monitoring_interval': 10,
            'load_balancer_algorithm': 'round_robin',
            'alert_thresholds': {
                'cpu_critical': 85,
                'memory_critical': 90,
                'cpu_emergency': 95,
                'memory_emergency': 98
            },
            'cache_ttl': 300,
            'blockchain_difficulty': 4
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    # Merge with defaults
                    for key, value in default_config.items():
                        if key not in config:
                            config[key] = value
                    return config
            except Exception as e:
                print(f"Error loading config: {e}")
                return default_config
        else:
            # Create default config file
            self.save_config(default_config)
            return default_config
    
    def save_config(self, config: Dict):
        """Save configuration to file"""
        os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def initialize_components(self):
        """Initialize all system components"""
        print("🚀 Initializing CloudPulse components...")
        
        # Initialize VM Pool
        self.vm_pool = VMPool(
            num_vms=self.config['num_vms'],
            regions=self.config['regions']
        )
        print(f"✅ VM Pool initialized with {self.config['num_vms']} VMs")
        
        # Initialize AI Optimizer
        self.ai_optimizer = AIOptimizer(n_clusters=3)
        print("✅ AI Optimizer initialized")
        
        # Initialize Blockchain
        self.blockchain = Blockchain(difficulty=self.config['blockchain_difficulty'])
        print("✅ Blockchain initialized")
        
        # Initialize Cache Manager
        self.cache_manager = CacheManager(
            max_size=1000,
            default_ttl=self.config['cache_ttl']
        )
        print("✅ Cache Manager initialized")
        
        # Initialize Load Balancer
        algorithm = LoadBalancingAlgorithm(self.config['load_balancer_algorithm'])
        self.load_balancer = LoadBalancer(algorithm=algorithm)
        print(f"✅ Load Balancer initialized with {algorithm.value} algorithm")
        
        # Initialize Alert System
        self.alert_system = AlertSystem()
        print("✅ Alert System initialized")
        
        # Log system initialization
        self.blockchain.add_event(
            event_type='system_initialized',
            vm_id=None,
            description='CloudPulse system initialized',
            metadata={'components': ['vm_pool', 'ai_optimizer', 'blockchain', 'cache_manager', 'load_balancer', 'alert_system']},
            severity='info'
        )
        
        print("🎉 All components initialized successfully!")
    
    def start_system(self):
        """Start the CloudPulse system"""
        if self.running:
            print("⚠️ System is already running")
            return
        
        print("🚀 Starting CloudPulse system...")
        self.running = True
        self.stats['start_time'] = datetime.now()
        
        # Start VM simulation
        self.vm_pool.start_simulation()
        
        # Start load balancer
        self.load_balancer.set_vm_pool(self.vm_pool.get_all_metrics())
        self.load_balancer.start_balancer()
        
        # Start alert system
        self.alert_system.start_monitoring()
        
        # Start background threads
        self.optimization_thread = threading.Thread(target=self._optimization_loop, daemon=True)
        self.optimization_thread.start()
        
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        print("✅ CloudPulse system started successfully!")
        self._print_system_status()
    
    def stop_system(self):
        """Stop the CloudPulse system"""
        if not self.running:
            print("⚠️ System is not running")
            return
        
        print("🛑 Stopping CloudPulse system...")
        self.running = False
        
        # Stop components
        self.vm_pool.stop_simulation()
        self.load_balancer.stop_balancer()
        self.alert_system.stop_monitoring()
        
        # Wait for threads to finish
        if self.optimization_thread:
            self.optimization_thread.join(timeout=5)
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        # Save system state
        self._save_system_state()
        
        print("✅ CloudPulse system stopped")
    
    def _optimization_loop(self):
        """Background optimization loop"""
        while self.running:
            try:
                self._perform_optimization_cycle()
                self.stats['optimization_cycles'] += 1
                time.sleep(self.optimization_interval)
            except Exception as e:
                print(f"Error in optimization loop: {e}")
                time.sleep(5)
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.running:
            try:
                self._perform_monitoring_cycle()
                time.sleep(self.monitoring_interval)
            except Exception as e:
                print(f"Error in monitoring loop: {e}")
                time.sleep(5)
    
    def _perform_optimization_cycle(self):
        """Perform one optimization cycle"""
        print(f"\n🔄 Optimization Cycle #{self.stats['optimization_cycles'] + 1}")
        
        # Get current VM metrics
        vm_metrics = self.vm_pool.get_all_metrics()
        
        # Update load balancer
        self.load_balancer.set_vm_pool(vm_metrics)
        
        # Perform AI optimization
        ai_results = self.ai_optimizer.perform_clustering(vm_metrics)
        
        # Cache AI results
        self.cache_manager.cache_ai_results(vm_metrics, ai_results)
        
        # Log optimization event
        self.blockchain.add_optimization_event(
            optimization_type='clustering',
            suggestions=ai_results.get('migration_suggestions', []),
            performance_metrics={'silhouette_score': ai_results.get('silhouette_score', 0)}
        )
        self.stats['blockchain_events'] += 1
        
        # Process migration suggestions and execute migrations
        migration_suggestions = ai_results.get('migration_suggestions', [])
        if migration_suggestions:
            self.stats['migrations_suggested'] += len(migration_suggestions)
            print(f"📋 Generated {len(migration_suggestions)} migration suggestions")
            
            # Generate comprehensive migration plan with target regions
            migration_plan = self.ai_optimizer.generate_migration_plan(vm_metrics, ai_results)
            
            # Execute migrations based on priority and system load
            executed_migrations = self._execute_live_migrations(migration_plan)
            
            if executed_migrations:
                print(f"✅ Executed {len(executed_migrations)} live migrations")
                self.stats['migrations_executed'] += len(executed_migrations)
                
                # Generate alerts for successful migrations
                for migration in executed_migrations:
                    self.alert_system.create_alert(
                        alert_type='migration_completed',
                        vm_id=migration['vm_id'],
                        severity='info',
                        message=f"VM {migration['vm_id']} successfully migrated from {migration['from_region']} to {migration['to_region']}",
                        metadata=migration
                    )
            
            # Log all migration suggestions to blockchain
            for suggestion in migration_suggestions:
                self.blockchain.add_vm_event(
                    event_type='migration_suggested',
                    vm_id=suggestion['vm_id'],
                    vm_data={'reason': suggestion['reason'], 'priority': suggestion['priority']},
                    description=f"Migration suggested: {suggestion['reason']}",
                    severity='info'
                )
                self.stats['blockchain_events'] += 1
        
        # Save optimization data
        self.ai_optimizer.save_optimization_data()
        self.cache_manager.save_cache_to_file()
        self.blockchain.save_to_file()
    
    def _execute_live_migrations(self, migration_plan: List[Dict]) -> List[Dict]:
        """Execute live migrations with comprehensive logging and monitoring"""
        executed_migrations = []
        
        # Filter migrations by priority and system conditions
        high_priority_migrations = [m for m in migration_plan if m.get('priority') == 'high']
        medium_priority_migrations = [m for m in migration_plan if m.get('priority') == 'medium']
        
        # Execute high-priority migrations first
        if high_priority_migrations:
            print(f"🔄 Executing {len(high_priority_migrations)} high-priority live migrations...")
            
            for migration in high_priority_migrations:
                try:
                    # Pre-migration validation
                    if self._validate_migration(migration):
                        # Execute migration
                        migration_result = self.vm_pool.execute_migrations([migration])
                        
                        if migration_result:
                            executed_migration = migration_result[0]
                            executed_migrations.append(executed_migration)
                            
                            # Log migration to blockchain
                            self.blockchain.add_migration_event(
                                migration_type='live_migration',
                                vm_id=executed_migration['vm_id'],
                                from_region=executed_migration['from_region'],
                                to_region=executed_migration['to_region'],
                                reason=executed_migration['reason'],
                                priority='high'
                            )
                            self.stats['blockchain_events'] += 1
                            
                            # Update load balancer
                            self.load_balancer.update_vm_location(
                                executed_migration['vm_id'],
                                executed_migration['to_region']
                            )
                            
                            print(f"✅ Live migration completed: {executed_migration['vm_id']} → {executed_migration['to_region']}")
                        
                except Exception as e:
                    print(f"❌ Migration failed for {migration['vm_id']}: {e}")
                    
                    # Log migration failure
                    self.blockchain.add_system_event(
                        event_type='migration_failed',
                        description=f"Migration failed for VM {migration['vm_id']}: {str(e)}",
                        metadata={'vm_id': migration['vm_id'], 'error': str(e)},
                        severity='warning'
                    )
        
        # Execute medium-priority migrations if system load allows
        if medium_priority_migrations and len(executed_migrations) < 3:  # Limit concurrent migrations
            remaining_slots = 3 - len(executed_migrations)
            medium_migrations = medium_priority_migrations[:remaining_slots]
            
            print(f"🔄 Executing {len(medium_migrations)} medium-priority live migrations...")
            
            for migration in medium_migrations:
                try:
                    if self._validate_migration(migration):
                        migration_result = self.vm_pool.execute_migrations([migration])
                        
                        if migration_result:
                            executed_migration = migration_result[0]
                            executed_migrations.append(executed_migration)
                            
                            # Log migration to blockchain
                            self.blockchain.add_migration_event(
                                migration_type='live_migration',
                                vm_id=executed_migration['vm_id'],
                                from_region=executed_migration['from_region'],
                                to_region=executed_migration['to_region'],
                                reason=executed_migration['reason'],
                                priority='medium'
                            )
                            self.stats['blockchain_events'] += 1
                            
                            print(f"✅ Live migration completed: {executed_migration['vm_id']} → {executed_migration['to_region']}")
                        
                except Exception as e:
                    print(f"❌ Migration failed for {migration['vm_id']}: {e}")
        
        return executed_migrations
    
    def _validate_migration(self, migration: Dict) -> bool:
        """Validate if migration should proceed"""
        # Check if target region is available
        target_region = migration.get('to_region')
        if target_region not in self.config['regions']:
            return False
        
        # Check if VM exists and is not already migrating
        vm = self.vm_pool.get_vm_by_id(migration['vm_id'])
        if not vm or vm.status != 'running':
            return False
        
        # Check system load - don't migrate if system is under stress
        current_load = len(self.alert_system.get_active_alerts())
        if current_load > 5:  # Too many active alerts
            return False
        
        return True
    
    def _perform_monitoring_cycle(self):
        """Perform one monitoring cycle"""
        # Check VM metrics for alerts
        vm_metrics = self.vm_pool.get_all_metrics()
        self.alert_system.check_vm_metrics(vm_metrics)
        
        # Update cache with VM metrics
        for vm in vm_metrics:
            self.cache_manager.cache_vm_metrics(vm['vm_id'], vm)
        
        # Check for new alerts
        new_alerts = len(self.alert_system.get_active_alerts())
        if new_alerts > 0:
            self.stats['alerts_generated'] += new_alerts
        
        # Save monitoring data
        self.vm_pool.save_metrics_to_file()
        self.alert_system.save_alerts_to_file()
        self.load_balancer.save_balancer_data()
    
    def _print_system_status(self):
        """Print current system status"""
        print("\n" + "="*80)
        print("☁️ CLOUDPULSE SYSTEM STATUS")
        print("="*80)
        
        # VM Pool status
        vm_count = len(self.vm_pool.vms)
        overloaded = len(self.vm_pool.get_overloaded_vms())
        underutilized = len(self.vm_pool.get_underutilized_vms())
        
        print(f"🖥️  VM Pool: {vm_count} VMs ({overloaded} overloaded, {underutilized} underutilized)")
        
        # Load Balancer status
        lb_stats = self.load_balancer.get_balancer_stats()
        print(f"⚖️  Load Balancer: {lb_stats['algorithm']} ({lb_stats['success_rate']}% success rate)")
        
        # Alert System status
        alert_stats = self.alert_system.get_alert_stats()
        print(f"🚨 Alerts: {alert_stats['active_alerts']} active, {alert_stats['total_alerts']} total")
        
        # Blockchain status
        chain_length = len(self.blockchain.chain)
        is_valid = self.blockchain.verify_chain()
        print(f"⛓️  Blockchain: {chain_length} blocks ({'✅ Valid' if is_valid else '❌ Invalid'})")
        
        # Cache status
        cache_stats = self.cache_manager.get_stats()
        print(f"💾 Cache: {cache_stats['hit_rate']}% hit rate")
        
        # System statistics
        uptime = datetime.now() - self.stats['start_time'] if self.stats['start_time'] else timedelta(0)
        print(f"📊 Statistics:")
        print(f"   Uptime: {uptime}")
        print(f"   Optimization Cycles: {self.stats['optimization_cycles']}")
        print(f"   Alerts Generated: {self.stats['alerts_generated']}")
        print(f"   Migrations Suggested: {self.stats['migrations_suggested']}")
        print(f"   Migrations Executed: {self.stats['migrations_executed']}")
        print(f"   Blockchain Events: {self.stats['blockchain_events']}")
    
    def _save_system_state(self):
        """Save current system state"""
        state = {
            'stats': self.stats,
            'config': self.config,
            'saved_at': datetime.now().isoformat()
        }
        
        with open('data/system_state.json', 'w') as f:
            json.dump(state, f, indent=2)
    
    def run_interactive_mode(self):
        """Run interactive CLI mode"""
        print("🎮 CloudPulse Interactive Mode")
        print("Type 'help' for available commands")
        
        while self.running:
            try:
                command = input("\ncloudpulse> ").strip().lower()
                
                if command == 'help':
                    self._print_help()
                elif command == 'status':
                    self._print_system_status()
                elif command == 'vms':
                    self.vm_pool.print_status()
                elif command == 'alerts':
                    self.alert_system.print_alert_status()
                elif command == 'blockchain':
                    self.blockchain.print_chain_summary()
                elif command == 'cache':
                    self.cache_manager.print_cache_status()
                elif command == 'lb':
                    self.load_balancer.print_balancer_status()
                elif command == 'optimize':
                    self._perform_optimization_cycle()
                elif command == 'dashboard':
                    print("🌐 Starting Streamlit dashboard...")
                    print("Run: streamlit run dashboard.py")
                elif command == 'quit' or command == 'exit':
                    break
                else:
                    print("Unknown command. Type 'help' for available commands.")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error: {e}")
    
    def _print_help(self):
        """Print help information"""
        print("\n📋 Available Commands:")
        print("  status      - Show system status")
        print("  vms         - Show VM metrics")
        print("  alerts      - Show alert status")
        print("  blockchain  - Show blockchain status")
        print("  cache       - Show cache status")
        print("  lb          - Show load balancer status")
        print("  optimize    - Run optimization cycle")
        print("  dashboard   - Start Streamlit dashboard")
        print("  quit/exit   - Exit the system")
    
    def run_dashboard_mode(self):
        """Run in dashboard mode - NO automatic simulation start"""
        print("🌐 Starting Streamlit dashboard...")
        print("📋 Dashboard will open with simulation STOPPED")
        print("   Configure your settings in the sidebar")
        print("   Press START SIMULATION when ready")
        os.system("streamlit run dashboard.py")
    
    def run_demo_mode(self, duration: int = 300):
        """Run demo mode for specified duration"""
        print(f"🎬 Starting CloudPulse demo for {duration} seconds...")
        
        self.start_system()
        
        try:
            # Run demo
            start_time = time.time()
            while time.time() - start_time < duration and self.running:
                time.sleep(10)
                self._print_system_status()
                
        except KeyboardInterrupt:
            print("\n🛑 Demo interrupted by user")
        finally:
            self.stop_system()
            print("✅ Demo completed")


def signal_handler(signum, frame):
    """Handle system signals"""
    print("\n🛑 Received interrupt signal. Shutting down...")
    if 'orchestrator' in globals():
        orchestrator.stop_system()
    sys.exit(0)


def main():
    """Main function - Single Unified Mode"""
    print("☁️ CloudPulse - Intelligent Cloud VM Optimization")
    print("=" * 60)
    print("🚀 Starting Unified Dashboard Mode")
    print("   - Configure VM count, scheduling, and simulation timing")
    print("   - Real-time monitoring and optimization")
    print("   - Blockchain logging of all actions")
    print("   - Automated alerts and live migrations")
    print("=" * 60)
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create orchestrator
    global orchestrator
    orchestrator = CloudPulseOrchestrator(config_file='config.json')
    
    try:
        # Initialize components
        orchestrator.initialize_components()
        
        # Start the unified dashboard mode
        print("\n🌐 Launching Unified Dashboard...")
        print("   Dashboard will open at: http://localhost:8501")
        print("   Configure your settings in the sidebar")
        print("   All actions will be logged to blockchain automatically")
        print("\n📋 Available in Dashboard:")
        print("   ✅ VM Pool Configuration (5-50 VMs)")
        print("   ✅ Scheduling Settings (optimization/monitoring intervals)")
        print("   ✅ Simulation Timing (1x to 10x speed)")
        print("   ✅ AWS Region Selection")
        print("   ✅ Load Balancer Configuration")
        print("   ✅ Alert Threshold Settings")
        print("   ✅ Real-time System Monitoring")
        print("   ✅ AI Optimization Results")
        print("   ✅ Live Migration Execution")
        print("   ✅ Blockchain Event Logging")
        print("   ✅ Performance Reports")
        
        # Run dashboard mode
        orchestrator.run_dashboard_mode()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    finally:
        if orchestrator.running:
            orchestrator.stop_system()


if __name__ == "__main__":
    main()
