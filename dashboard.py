"""
CloudPulse Streamlit Dashboard
Real-time visualization of VM metrics, AI optimization, blockchain, and alerts
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
import json
from datetime import datetime, timedelta
import os
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import CloudPulse modules
try:
    from vm_simulator import VMPool
    from ai_optimizer import AIOptimizer
    from blockchain_logger import Blockchain
    # Cache manager removed - not needed
    from load_balancer import LoadBalancer, LoadBalancingAlgorithm
    from alert_system import AlertSystem, AlertSeverity
    # Import enhanced optimizer for K-Means + NSGA-II integration
    from multi_objective_optimizer import (
        EnhancedVMOptimizer, 
        HostSpecs, 
        PlacementSolution,
        OptimizationObjective
    )
except ImportError as e:
    st.error(f"Import error: {e}")
    st.stop()


class CloudPulseDashboard:
    """
    Streamlit dashboard for CloudPulse system
    """
    
    def __init__(self):
        self.setup_page_config()
        self.initialize_session_state()
    
    def setup_page_config(self):
        """Configure Streamlit page"""
        st.set_page_config(
            page_title="CloudPulse Dashboard",
            page_icon="☁️",
            layout="wide",
            initial_sidebar_state="expanded"
        )
    
    def load_config(self):
        """Load configuration from file"""
        try:
            with open('config.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            # Return default config if file not found
            return {
                "alert_thresholds": {
                    "cpu_critical": 85,
                    "memory_critical": 90,
                    "cpu_emergency": 95,
                    "memory_emergency": 98,
                    "io_critical": 90,
                    "network_critical": 95,
                    "underutilization_cpu": 10,
                    "underutilization_memory": 20
                }
            }
    
    def initialize_session_state(self):
        """Initialize session state variables"""
        # Initialize components but DON'T start simulation
        if 'vm_pool' not in st.session_state:
            st.session_state.vm_pool = VMPool(num_vms=12)
            # DO NOT start simulation initially
        
        if 'ai_optimizer' not in st.session_state:
            st.session_state.ai_optimizer = AIOptimizer()
        
        if 'enhanced_optimizer' not in st.session_state:
            st.session_state.enhanced_optimizer = EnhancedVMOptimizer()
        
        if 'hosts' not in st.session_state:
            # Initialize host specifications for NSGA-II
            regions = ['us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1']
            st.session_state.hosts = []
            for i, region in enumerate(regions):
                host = HostSpecs(
                    host_id=f"host-{i+1:03d}",
                    region=region,
                    max_cpu=100.0,
                    max_memory=100.0,
                    max_network=100.0,
                    max_io=100.0,
                    energy_consumption=1.0
                )
                st.session_state.hosts.append(host)
        
        if 'blockchain' not in st.session_state:
            st.session_state.blockchain = Blockchain()
        
        # Cache manager removed - not needed for core functionality
        
        if 'load_balancer' not in st.session_state:
            st.session_state.load_balancer = LoadBalancer()
            # Load balancer will be started when simulation starts
        
        if 'alert_system' not in st.session_state:
            # Load config for alert thresholds
            config = self.load_config()
            st.session_state.alert_system = AlertSystem(config)
            # Load existing alerts from file if available
            st.session_state.alert_system.load_alerts_from_file()
            # DO NOT start monitoring initially
        
        # Simulation control state
        if 'simulation_running' not in st.session_state:
            st.session_state.simulation_running = False
        
        if 'simulation_started' not in st.session_state:
            st.session_state.simulation_started = False
        
        if 'last_update' not in st.session_state:
            st.session_state.last_update = datetime.now()
        
        if 'update_counter' not in st.session_state:
            st.session_state.update_counter = 0
        
        if 'last_ai_results' not in st.session_state:
            st.session_state.last_ai_results = None
        
        if 'total_migrations_executed' not in st.session_state:
            st.session_state.total_migrations_executed = 0
        
        if 'last_optimization' not in st.session_state:
            st.session_state.last_optimization = datetime.now()
        
        # Configuration state
        if 'current_config' not in st.session_state:
            st.session_state.current_config = {
                'num_vms': 12,
                'regions': ['us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1'],
                'optimization_interval': 30,
                'monitoring_interval': 10,
                'simulation_speed': 'Normal (1x)',
                'simulation_duration': 120,
                'algorithm': 'round_robin',
                'cpu_critical': 85,
                'memory_critical': 90,
                'cpu_emergency': 95,
                'memory_emergency': 98,
                'io_critical': 90,
                'network_critical': 95
            }
        
        # Simulation timer state
        if 'simulation_start_time' not in st.session_state:
            st.session_state.simulation_start_time = None
        
        if 'simulation_end_time' not in st.session_state:
            st.session_state.simulation_end_time = None
        
        # Simulation summary state
        if 'initial_vm_state' not in st.session_state:
            st.session_state.initial_vm_state = None
        
        if 'final_vm_state' not in st.session_state:
            st.session_state.final_vm_state = None
        
        if 'simulation_completed' not in st.session_state:
            st.session_state.simulation_completed = False
    
    def render_sidebar(self):
        """Render sidebar with unified controls"""
        st.sidebar.title("☁️ CloudPulse Configuration")
        
        # System Configuration Section
        st.sidebar.subheader("🔧 System Configuration")
        
        # VM Pool Configuration
        st.sidebar.write("**VM Pool Settings:**")
        num_vms = st.sidebar.slider("Number of VMs", 5, 50, st.session_state.current_config['num_vms'], help="Total number of virtual machines to simulate")
        regions = st.sidebar.multiselect(
            "AWS Regions", 
            ["us-east-1", "us-west-2", "eu-west-1", "ap-southeast-1", "ap-northeast-1", "ca-central-1"],
            default=st.session_state.current_config['regions'],
            help="Select regions for VM distribution"
        )
        
        # Scheduling Configuration
        st.sidebar.write("**Scheduling Settings:**")
        optimization_interval = st.sidebar.slider("Optimization Interval (seconds)", 10, 300, st.session_state.current_config['optimization_interval'], help="How often AI optimization runs")
        monitoring_interval = st.sidebar.slider("Monitoring Interval (seconds)", 5, 60, st.session_state.current_config['monitoring_interval'], help="How often system metrics are checked")
        
        # Simulation Timing
        st.sidebar.write("**Simulation Timing:**")
        simulation_speed = st.sidebar.selectbox(
            "Simulation Speed",
            ["Normal (1x)"],
            index=0,
            help="Simulation runs at normal speed"
        )
        
        # Simulation Duration Timer
        simulation_duration = st.sidebar.slider(
            "Simulation Duration (seconds)", 
            60, 300, st.session_state.current_config['simulation_duration'], 
            help="How long the simulation will run (60-300 seconds)"
        )
        
        # Load Balancer Configuration
        st.sidebar.write("**Load Balancer:**")
        algorithm = st.sidebar.selectbox(
            "Algorithm",
            [alg.value for alg in LoadBalancingAlgorithm],
            index=[alg.value for alg in LoadBalancingAlgorithm].index(st.session_state.current_config['algorithm']),
            help="Load balancing algorithm to use"
        )
        
        # Alert Configuration
        st.sidebar.write("**Alert Thresholds:**")
        cpu_critical = st.sidebar.slider("CPU Critical (%)", 70, 95, st.session_state.current_config['cpu_critical'], help="CPU usage threshold for critical alerts")
        memory_critical = st.sidebar.slider("Memory Critical (%)", 80, 98, st.session_state.current_config['memory_critical'], help="Memory usage threshold for critical alerts")
        
        # Additional alert thresholds
        cpu_emergency = st.sidebar.slider("CPU Emergency (%)", 90, 99, st.session_state.current_config.get('cpu_emergency', 95), help="CPU usage threshold for emergency alerts")
        memory_emergency = st.sidebar.slider("Memory Emergency (%)", 95, 99, st.session_state.current_config.get('memory_emergency', 98), help="Memory usage threshold for emergency alerts")
        io_critical = st.sidebar.slider("IO Critical (%)", 70, 95, st.session_state.current_config.get('io_critical', 90), help="IO load threshold for critical alerts")
        network_critical = st.sidebar.slider("Network Critical (%)", 75, 95, st.session_state.current_config.get('network_critical', 95), help="Network usage threshold for critical alerts")
        
        # Underutilization thresholds
        underutilization_cpu = st.sidebar.slider("Underutilization CPU (%)", 5, 30, st.session_state.current_config.get('underutilization_cpu', 10), help="CPU usage threshold for underutilization alerts")
        underutilization_memory = st.sidebar.slider("Underutilization Memory (%)", 10, 50, st.session_state.current_config.get('underutilization_memory', 20), help="Memory usage threshold for underutilization alerts")
        
        # Current Alert Thresholds Display
        st.sidebar.subheader("🚨 Current Alert Thresholds")
        st.sidebar.write(f"**CPU Critical:** {cpu_critical}%")
        st.sidebar.write(f"**Memory Critical:** {memory_critical}%")
        st.sidebar.write(f"**CPU Emergency:** {cpu_emergency}%")
        st.sidebar.write(f"**Memory Emergency:** {memory_emergency}%")
        st.sidebar.write(f"**IO Critical:** {io_critical}%")
        st.sidebar.write(f"**Network Critical:** {network_critical}%")
        st.sidebar.write(f"**Underutilization CPU:** {underutilization_cpu}%")
        st.sidebar.write(f"**Underutilization Memory:** {underutilization_memory}%")
        
        # System Status
        st.sidebar.subheader("📊 System Status")
        if st.session_state.simulation_running:
            st.sidebar.success("🟢 Simulation Running")
        else:
            st.sidebar.warning("⏸️ Simulation Stopped")
        
        # Main Control Button
        st.sidebar.subheader("🎮 Simulation Control")
        
        if not st.session_state.simulation_running:
            if st.sidebar.button("🚀 START SIMULATION", type="primary", help="Start the simulation with current settings", key="start_simulation_btn"):
                self._start_simulation()
                st.sidebar.success("✅ Simulation started!")
                st.rerun()
        else:
            if st.sidebar.button("⏹️ STOP SIMULATION", type="secondary", help="Stop the simulation", key="stop_simulation_btn"):
                self._stop_simulation()
                st.sidebar.warning("⏹️ Simulation stopped!")
                st.rerun()
        
        # No manual controls needed - everything is automated
        
        # Update configuration immediately when values change
        new_config = {
            'num_vms': num_vms,
            'regions': regions,
            'optimization_interval': optimization_interval,
            'monitoring_interval': monitoring_interval,
            'simulation_speed': simulation_speed,
            'simulation_duration': simulation_duration,
            'algorithm': algorithm,
            'cpu_critical': cpu_critical,
            'memory_critical': memory_critical,
            'cpu_emergency': cpu_emergency,
            'memory_emergency': memory_emergency,
            'io_critical': io_critical,
            'network_critical': network_critical,
            'underutilization_cpu': underutilization_cpu,
            'underutilization_memory': underutilization_memory
        }
        
        # Check if configuration has changed
        config_changed = any(
            st.session_state.current_config.get(key) != value 
            for key, value in new_config.items()
        )
        
        if config_changed:
            # Update current configuration
            st.session_state.current_config.update(new_config)
            
            # Apply configuration if simulation is running
            if st.session_state.simulation_running:
                self._apply_configuration(new_config)
                st.sidebar.info("🔄 Configuration updated!")
        
        # Apply Configuration Button
        if st.sidebar.button("⚙️ Apply Configuration", type="primary", help="Apply all configuration changes", key="apply_config_btn"):
            self._apply_configuration(new_config)
            st.sidebar.success("✅ Configuration applied!")
            st.rerun()
        
        # Auto-refresh is fixed at 3 seconds - no user control needed
        
        # Show current active configuration
        if st.session_state.simulation_running:
            st.sidebar.subheader("📊 Active Configuration")
            st.sidebar.write(f"**VM Count:** {st.session_state.current_config['num_vms']}")
            st.sidebar.write(f"**Regions:** {len(st.session_state.current_config['regions'])}")
            st.sidebar.write(f"**Optimization:** Every {st.session_state.current_config['optimization_interval']}s")
            st.sidebar.write(f"**Monitoring:** Every {st.session_state.current_config['monitoring_interval']}s")
            st.sidebar.write(f"**Algorithm:** {st.session_state.current_config['algorithm']}")
            st.sidebar.write(f"**CPU Alert:** {st.session_state.current_config['cpu_critical']}%")
            st.sidebar.write(f"**Memory Alert:** {st.session_state.current_config['memory_critical']}%")
            
            # Show timer countdown
            if st.session_state.simulation_start_time and st.session_state.simulation_end_time:
                now = datetime.now()
                remaining_seconds = int((st.session_state.simulation_end_time - now).total_seconds())
                if remaining_seconds > 0:
                    minutes = remaining_seconds // 60
                    seconds = remaining_seconds % 60
                    st.sidebar.info(f"⏰ Timer: {minutes:02d}:{seconds:02d} remaining")
                else:
                    st.sidebar.warning("⏰ Timer expired!")
        
        # Everything is automated - no manual actions needed
    
    def render_header(self):
        """Render dashboard header"""
        st.title("☁️ CloudPulse - Intelligent Cloud VM Optimization")
        
        # Simulation Status
        if st.session_state.simulation_running:
            # Calculate remaining time
            if st.session_state.simulation_start_time and st.session_state.simulation_end_time:
                now = datetime.now()
                remaining_seconds = int((st.session_state.simulation_end_time - now).total_seconds())
                if remaining_seconds > 0:
                    minutes = remaining_seconds // 60
                    seconds = remaining_seconds % 60
                    st.success(f"🟢 **SIMULATION RUNNING** - Time remaining: {minutes:02d}:{seconds:02d}")
                else:
                    st.warning("⏰ **SIMULATION TIME EXPIRED** - Will stop automatically")
            else:
                st.success("🟢 **SIMULATION RUNNING** - All systems operational")
        else:
            st.warning("⏸️ **SIMULATION STOPPED** - Configure settings and press START")
        
        st.markdown("**Real-time VM monitoring, AI optimization, and blockchain traceability**")
        
        # Key metrics row (only show when simulation is running)
        if st.session_state.simulation_running:
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                vm_count = len(st.session_state.vm_pool.vms)
                st.metric("Total VMs", vm_count)
            
            with col2:
                overloaded = len(st.session_state.vm_pool.get_overloaded_vms())
                st.metric("Overloaded VMs", overloaded, delta=f"-{overloaded}" if overloaded > 0 else None)
            
            with col3:
                active_alerts = len(st.session_state.alert_system.get_active_alerts())
                st.metric("Active Alerts", active_alerts, delta=f"+{active_alerts}" if active_alerts > 0 else None)
            
            with col4:
                blockchain_blocks = len(st.session_state.blockchain.chain)
                st.metric("Blockchain Blocks", blockchain_blocks)
            
            with col5:
                # Cache removed - show migration candidates instead
                migration_candidates = len(st.session_state.vm_pool.get_migration_candidates())
                st.metric("Migration Candidates", migration_candidates)
        else:
            st.info("📋 **Configure your settings in the sidebar and press START SIMULATION to begin**")
        
        # Migration statistics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            migration_candidates = len(st.session_state.vm_pool.get_migration_candidates())
            st.metric("Migration Candidates", migration_candidates)
        
        with col2:
            # Show cumulative migrations from session state
            st.metric("Executed Migrations", st.session_state.total_migrations_executed)
        
        with col3:
            # Get migration suggestions from AI results
            if hasattr(st.session_state, 'last_ai_results') and st.session_state.last_ai_results:
                migration_suggestions = st.session_state.last_ai_results.get('migration_suggestions', [])
                st.metric("Migration Suggestions", len(migration_suggestions))
            else:
                st.metric("Migration Suggestions", 0)
        
        with col4:
            # Get region load distribution
            region_load = st.session_state.vm_pool.get_region_load()
            st.metric("Active Regions", len(region_load))
    
    def render_vm_metrics(self):
        """Render VM metrics dashboard"""
        st.header("🖥️ Virtual Machine Metrics")
        
        # Get current VM metrics
        vm_metrics = st.session_state.vm_pool.get_all_metrics()
        df = pd.DataFrame(vm_metrics)
        
        if df.empty:
            st.warning("No VM metrics available")
            return
        
        # VM metrics table
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("VM Status Table")
            
            # Create status column
            df['status'] = df.apply(lambda row: 
                '🔴 Overloaded' if row['cpu_usage'] > 85 or row['memory_usage'] > 90 else
                '🟢 Optimal' if 30 <= row['cpu_usage'] <= 70 and 40 <= row['memory_usage'] <= 80 else
                '🟡 Warning', axis=1)
            
            # Display table
            display_df = df[['vm_id', 'region', 'cpu_usage', 'memory_usage', 'io_load', 'status']].copy()
            display_df.columns = ['VM ID', 'Region', 'CPU %', 'Memory %', 'IO Load %', 'Status']
            st.dataframe(display_df, use_container_width=True)
        
        with col2:
            st.subheader("Quick Stats")
            
            # CPU distribution
            cpu_stats = df['cpu_usage'].describe()
            st.metric("Avg CPU Usage", f"{cpu_stats['mean']:.1f}%")
            st.metric("Max CPU Usage", f"{cpu_stats['max']:.1f}%")
            
            # Memory distribution
            memory_stats = df['memory_usage'].describe()
            st.metric("Avg Memory Usage", f"{memory_stats['mean']:.1f}%")
            st.metric("Max Memory Usage", f"{memory_stats['max']:.1f}%")
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("CPU Usage by VM")
            fig_cpu = px.bar(df, x='vm_id', y='cpu_usage', 
                           title="CPU Usage Distribution",
                           color='cpu_usage',
                           color_continuous_scale='RdYlGn_r')
            fig_cpu.add_hline(y=85, line_dash="dash", line_color="red", 
                            annotation_text="Critical Threshold (85%)")
            st.plotly_chart(fig_cpu, use_container_width=True)
        
        with col2:
            st.subheader("Memory Usage by VM")
            fig_memory = px.bar(df, x='vm_id', y='memory_usage',
                              title="Memory Usage Distribution",
                              color='memory_usage',
                              color_continuous_scale='RdYlGn_r')
            fig_memory.add_hline(y=90, line_dash="dash", line_color="red",
                               annotation_text="Critical Threshold (90%)")
            st.plotly_chart(fig_memory, use_container_width=True)
        
        # Scatter plot
        st.subheader("CPU vs Memory Usage")
        fig_scatter = px.scatter(df, x='cpu_usage', y='memory_usage',
                               color='region', size='io_load',
                               hover_data=['vm_id'],
                               title="Resource Utilization Scatter Plot")
        fig_scatter.add_hline(y=90, line_dash="dash", line_color="red")
        fig_scatter.add_vline(x=85, line_dash="dash", line_color="red")
        st.plotly_chart(fig_scatter, use_container_width=True)
        
        # Migration status
        st.subheader("🔄 Migration Status")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Migration candidates
            migration_candidates = st.session_state.vm_pool.get_migration_candidates()
            if migration_candidates:
                st.write("**Migration Candidates:**")
                for vm in migration_candidates:
                    status_icon = "🔴" if vm.is_overloaded() else "🟡"
                    st.write(f"{status_icon} {vm.vm_id} ({vm.region}) - CPU: {vm.cpu_usage:.1f}%, Memory: {vm.memory_usage:.1f}%")
            else:
                st.success("✅ No VMs currently marked for migration")
        
        with col2:
            # Recent migrations
            migration_events = st.session_state.blockchain.get_events_by_type('vm_migrated')
            if migration_events:
                st.write("**Recent Migrations:**")
                for event in migration_events[-5:]:  # Show last 5
                    vm_data = event['data'].get('metadata', {})
                    from_region = vm_data.get('from_region', 'Unknown')
                    to_region = vm_data.get('to_region', 'Unknown')
                    st.write(f"🔄 {event['data']['vm_id']}: {from_region} → {to_region}")
            else:
                st.info("No migrations executed yet")
        
        # Region load distribution
        st.subheader("🌍 Region Load Distribution")
        region_load = st.session_state.vm_pool.get_region_load()
        
        if region_load:
            region_df = pd.DataFrame([
                {
                    'Region': region,
                    'VM Count': stats['vm_count'],
                    'Avg CPU': round(stats['avg_cpu'], 1),
                    'Avg Memory': round(stats['avg_memory'], 1),
                    'Avg Network': round(stats['avg_network'], 1),
                    'Avg IO': round(stats['avg_io'], 1),
                    'Overloaded VMs': stats['overloaded_vms']
                }
                for region, stats in region_load.items()
            ])
            
            st.dataframe(region_df, use_container_width=True)
            
            # Region load charts
            col1, col2 = st.columns(2)
            
            with col1:
                # CPU and Memory chart
                fig_cpu_mem = px.bar(region_df, x='Region', y=['Avg CPU', 'Avg Memory'],
                                    title="CPU & Memory Usage by Region",
                                    barmode='group')
                st.plotly_chart(fig_cpu_mem, use_container_width=True)
            
            with col2:
                # Network and IO chart
                fig_network_io = px.bar(region_df, x='Region', y=['Avg Network', 'Avg IO'],
                                      title="Network & IO Usage by Region",
                                      barmode='group')
                st.plotly_chart(fig_network_io, use_container_width=True)
        
        # Migration Log Section
        st.subheader("📋 Migration Activity Log")
        
        # Get all migration-related events
        migration_events = st.session_state.blockchain.get_events_by_type('vm_migrated')
        suggestion_events = st.session_state.blockchain.get_events_by_type('migration_suggested')
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**🔄 Executed Migrations:**")
            if migration_events:
                for event in migration_events[-10:]:  # Show last 10
                    vm_data = event['data'].get('metadata', {})
                    from_region = vm_data.get('from_region', 'Unknown')
                    to_region = vm_data.get('to_region', 'Unknown')
                    reason = vm_data.get('reason', 'Load balancing')
                    timestamp = event['timestamp'][:19]
                    
                    st.write(f"🔄 **{event['data']['vm_id']}**: {from_region} → {to_region}")
                    st.write(f"   📅 {timestamp} | 💡 {reason}")
                    st.write("---")
            else:
                st.info("No migrations executed yet")
        
        with col2:
            st.write("**💡 Migration Suggestions:**")
            if suggestion_events:
                for event in suggestion_events[-10:]:  # Show last 10
                    vm_data = event['data'].get('metadata', {})
                    reason = vm_data.get('reason', 'Load balancing')
                    priority = vm_data.get('priority', 'medium')
                    timestamp = event['timestamp'][:19]
                    
                    priority_icon = "🔴" if priority == 'high' else "🟡" if priority == 'medium' else "🟢"
                    st.write(f"{priority_icon} **{event['data']['vm_id']}**: {reason}")
                    st.write(f"   📅 {timestamp} | ⚡ {priority.upper()}")
                    st.write("---")
            else:
                st.info("No migration suggestions yet")
        
        # Migration Statistics
        st.subheader("📊 Migration Statistics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_migrations = len(migration_events)
            st.metric("Total Migrations", total_migrations)
        
        with col2:
            total_suggestions = len(suggestion_events)
            st.metric("Total Suggestions", total_suggestions)
        
        with col3:
            # Calculate migration success rate
            if total_suggestions > 0:
                success_rate = (total_migrations / total_suggestions) * 100
                st.metric("Migration Success Rate", f"{success_rate:.1f}%")
            else:
                st.metric("Migration Success Rate", "N/A")
        
        with col4:
            # Get unique regions involved in migrations
            regions_involved = set()
            for event in migration_events:
                vm_data = event['data'].get('metadata', {})
                regions_involved.add(vm_data.get('from_region', ''))
                regions_involved.add(vm_data.get('to_region', ''))
            regions_involved.discard('')  # Remove empty strings
            st.metric("Regions Involved", len(regions_involved))
    
    def render_ai_optimization(self):
        """Render AI optimization dashboard"""
        st.header("🤖 AI Optimization & Clustering")
        
        # Get VM metrics and perform clustering
        vm_metrics = st.session_state.vm_pool.get_all_metrics()
        
        if not vm_metrics:
            st.warning("No VM metrics available for AI analysis")
            return
        
        # Perform enhanced AI optimization (K-Means + NSGA-II)
        print("📊 Step 1: K-Means clustering for VM pre-grouping...")
        kmeans_results = st.session_state.ai_optimizer.perform_clustering(vm_metrics)
        
        print("🧬 Step 2: NSGA-II multi-objective optimization...")
        pareto_solutions = st.session_state.enhanced_optimizer.optimize_vm_placement(vm_metrics, st.session_state.hosts)
        
        # Use enhanced results if available, otherwise fall back to K-Means only
        if pareto_solutions:
            ai_results = {
                'cluster_labels': kmeans_results.get('cluster_labels', []),
                'cluster_analysis': kmeans_results.get('cluster_analysis', {}),
                'silhouette_score': kmeans_results.get('silhouette_score', 0),
                'migration_suggestions': st.session_state.enhanced_optimizer.migration_suggestions,
                'enhanced_optimization': True,
                'pareto_solutions_count': len(pareto_solutions),
                'best_solution': st.session_state.enhanced_optimizer._select_best_solution(pareto_solutions)
            }
        else:
            ai_results = kmeans_results
            ai_results['enhanced_optimization'] = False
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            if ai_results.get('enhanced_optimization', False):
                st.subheader("🧬 Enhanced AI Optimization (K-Means + NSGA-II)")
                st.success(f"✅ Enhanced optimization active - {ai_results.get('pareto_solutions_count', 0)} Pareto-optimal solutions found")
            else:
                st.subheader("📊 AI Clustering Results (K-Means Only)")
                st.warning("⚠️ Enhanced optimization not available - using K-Means only")
            
            if 'cluster_analysis' in ai_results:
                # Create cluster visualization
                df = pd.DataFrame(vm_metrics)
                df['cluster'] = ai_results['cluster_labels']
                df['cluster_name'] = df['cluster'].map({
                    0: "Low Load",
                    1: "Optimal Load", 
                    2: "Overloaded"
                })
                
                # Scatter plot with clusters
                fig_clusters = px.scatter(df, x='cpu_usage', y='memory_usage',
                                        color='cluster_name',
                                        size='io_load',
                                        hover_data=['vm_id', 'region'],
                                        title="AI Clustering Results")
                st.plotly_chart(fig_clusters, use_container_width=True)
                
                # Cluster statistics
                cluster_stats = []
                for cluster_id, analysis in ai_results['cluster_analysis'].items():
                    cluster_stats.append({
                        'Cluster': analysis['name'],
                        'VM Count': analysis['vm_count'],
                        'Avg CPU': analysis['avg_cpu'],
                        'Avg Memory': analysis['avg_memory']
                    })
                
                cluster_df = pd.DataFrame(cluster_stats)
                st.dataframe(cluster_df, use_container_width=True)
        
        with col2:
            st.subheader("AI Metrics")
            
            if 'silhouette_score' in ai_results:
                st.metric("Silhouette Score", f"{ai_results['silhouette_score']:.3f}")
            
            migration_count = len(ai_results.get('migration_suggestions', []))
            st.metric("Migration Suggestions", migration_count)
            
            # Migration suggestions
            if ai_results.get('migration_suggestions'):
                st.subheader("Migration Suggestions")
                for suggestion in ai_results['migration_suggestions'][:5]:  # Show first 5
                    st.write(f"**{suggestion['vm_id']}**: {suggestion['reason']}")
                    st.write(f"Priority: {suggestion['priority']}")
                    st.write("---")
    
    def render_blockchain(self):
        """Render blockchain dashboard"""
        st.header("⛓️ Blockchain Traceability")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("Blockchain Ledger")
            
            # Filter for migration-related events
            migration_filter = st.checkbox("Show only migration events", value=False)
            
            if migration_filter:
                # Get migration events
                migration_events = st.session_state.blockchain.get_events_by_type('vm_migrated')
                suggestion_events = st.session_state.blockchain.get_events_by_type('migration_suggested')
                all_migration_events = migration_events + suggestion_events
                # Sort by timestamp
                all_migration_events.sort(key=lambda x: x['timestamp'], reverse=True)
                recent_events = all_migration_events[:20]
            else:
                # Get recent events
                recent_events = st.session_state.blockchain.get_recent_events(20)
            
            if recent_events:
                # Create events dataframe
                events_data = []
                for event in recent_events:
                    event_type = event['data']['event_type']
                    
                    # Add special formatting for migration events
                    if event_type == 'vm_migrated':
                        vm_data = event['data'].get('metadata', {})
                        from_region = vm_data.get('from_region', 'Unknown')
                        to_region = vm_data.get('to_region', 'Unknown')
                        description = f"VM migrated: {from_region} → {to_region}"
                    elif event_type == 'migration_suggested':
                        vm_data = event['data'].get('metadata', {})
                        reason = vm_data.get('reason', 'Load balancing')
                        priority = vm_data.get('priority', 'medium')
                        description = f"Migration suggested: {reason} ({priority})"
                    else:
                        description = event['data']['description'][:50] + "..." if len(event['data']['description']) > 50 else event['data']['description']
                    
                    events_data.append({
                        'Block': event['index'],
                        'Timestamp': event['timestamp'][:19],
                        'Event Type': event_type,
                        'VM ID': event['data'].get('vm_id', 'N/A'),
                        'Description': description,
                        'Hash': event['hash'][:16] + "..."
                    })
                
                events_df = pd.DataFrame(events_data)
                st.dataframe(events_df, use_container_width=True)
            else:
                st.info("No blockchain events available")
        
        with col2:
            st.subheader("Blockchain Stats")
            
            chain_length = len(st.session_state.blockchain.chain)
            st.metric("Total Blocks", chain_length)
            
            # Chain integrity
            is_valid = st.session_state.blockchain.verify_chain()
            st.metric("Chain Integrity", "✅ Valid" if is_valid else "❌ Invalid")
            
            # Event types
            event_types = {}
            for block in st.session_state.blockchain.chain:
                event_type = block.data.get('event_type', 'unknown')
                event_types[event_type] = event_types.get(event_type, 0) + 1
            
            if event_types:
                st.subheader("Event Types")
                for event_type, count in event_types.items():
                    st.write(f"**{event_type}**: {count}")
            
            # Audit button
            if st.button("🔍 Run Audit", key="audit_btn"):
                audit_result = st.session_state.blockchain.audit_chain()
                st.json(audit_result)
            
            # Migration Timeline
            st.subheader("📈 Migration Timeline")
            
            # Get all migration events
            all_migration_events = []
            migration_events = st.session_state.blockchain.get_events_by_type('vm_migrated')
            suggestion_events = st.session_state.blockchain.get_events_by_type('migration_suggested')
            
            for event in migration_events:
                all_migration_events.append({
                    'timestamp': event['timestamp'],
                    'type': 'Executed',
                    'vm_id': event['data']['vm_id'],
                    'description': f"VM migrated: {event['data'].get('metadata', {}).get('from_region', 'Unknown')} → {event['data'].get('metadata', {}).get('to_region', 'Unknown')}"
                })
            
            for event in suggestion_events:
                all_migration_events.append({
                    'timestamp': event['timestamp'],
                    'type': 'Suggested',
                    'vm_id': event['data']['vm_id'],
                    'description': f"Migration suggested: {event['data'].get('metadata', {}).get('reason', 'Load balancing')}"
                })
            
            if all_migration_events:
                # Sort by timestamp
                all_migration_events.sort(key=lambda x: x['timestamp'])
                
                # Create timeline dataframe
                timeline_df = pd.DataFrame(all_migration_events)
                timeline_df['timestamp'] = pd.to_datetime(timeline_df['timestamp'])
                
                # Create timeline chart
                fig_timeline = px.scatter(timeline_df, x='timestamp', y='type',
                                        color='vm_id', size=[1]*len(timeline_df),
                                        hover_data=['description'],
                                        title="Migration Activity Timeline")
                st.plotly_chart(fig_timeline, use_container_width=True)
                
                # Show timeline table
                st.write("**Migration Timeline:**")
                for event in all_migration_events[-10:]:  # Show last 10
                    event_type_icon = "🔄" if event['type'] == 'Executed' else "💡"
                    st.write(f"{event_type_icon} **{event['vm_id']}** ({event['type']}): {event['description']}")
                    st.write(f"   📅 {event['timestamp'][:19]}")
                    st.write("---")
            else:
                st.info("No migration events in timeline yet")
    
    def render_load_balancer(self):
        """Render load balancer dashboard"""
        st.header("⚖️ Load Balancer")
        
        # Update load balancer with current VM metrics
        vm_metrics = st.session_state.vm_pool.get_all_metrics()
        st.session_state.load_balancer.set_vm_pool(vm_metrics)
        
        # Start load balancer if simulation is running
        if st.session_state.simulation_running and not st.session_state.load_balancer.running:
            st.session_state.load_balancer.start_balancer()
        
        # Process some requests if simulation is running
        if st.session_state.simulation_running:
            # Process more requests to generate response time data
            for _ in range(5):
                request = st.session_state.load_balancer.create_request()
                st.session_state.load_balancer.process_requests(1)
            
            # Debug: Show request processing info
            if st.checkbox("🔍 Debug Load Balancer", key="debug_lb"):
                st.write("**Debug Info:**")
                st.write(f"Total requests processed: {st.session_state.load_balancer.stats['total_requests']}")
                st.write(f"Completed requests: {st.session_state.load_balancer.stats['completed_requests']}")
                st.write(f"Average response time: {st.session_state.load_balancer.stats['average_response_time']}s")
        
        # Get load balancer stats
        lb_stats = st.session_state.load_balancer.get_balancer_stats()
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Algorithm", lb_stats['algorithm'])
            st.metric("Success Rate", f"{lb_stats['success_rate']}%")
        
        with col2:
            st.metric("Total Requests", lb_stats['total_requests'])
            st.metric("Completed Requests", lb_stats['completed_requests'])
        
        with col3:
            st.metric("Avg Response Time", f"{lb_stats['average_response_time']}s")
            st.metric("Healthy VMs", f"{lb_stats['healthy_vms']}/{lb_stats['total_vms']}")
        
        # Show load balancer status
        if st.session_state.simulation_running:
            st.success(f"🟢 Load Balancer Active - Processing requests with {lb_stats['algorithm']} algorithm")
        else:
            st.info("⏸️ Load Balancer Stopped - Start simulation to see activity")
        
        # VM Performance
        st.subheader("VM Performance")
        vm_performance = st.session_state.load_balancer.get_vm_performance()
        
        # Debug: Show VM performance data
        if st.checkbox("🔍 Debug VM Performance", key="debug_vm_perf"):
            st.write("**VM Performance Data:**")
            if vm_performance:
                perf_df = pd.DataFrame(vm_performance)
                st.write(perf_df)
                st.write(f"**Columns:** {list(perf_df.columns)}")
                st.write(f"**Response time data:** {perf_df['average_response_time'].tolist()}")
            else:
                st.write("No VM performance data available")
        
        if vm_performance:
            perf_df = pd.DataFrame(vm_performance)
            
            # Performance metrics
            col1, col2 = st.columns(2)
            
            with col1:
                fig_requests = px.bar(perf_df, x='vm_id', y='total_requests',
                                   title="Requests per VM", color='region')
                st.plotly_chart(fig_requests, use_container_width=True)
            
            with col2:
                # Check if we have response time data
                if 'average_response_time' in perf_df.columns and not perf_df['average_response_time'].isna().all():
                    # Check if all response times are zero (no requests processed yet)
                    if perf_df['average_response_time'].sum() > 0:
                        fig_response = px.bar(perf_df, x='vm_id', y='average_response_time',
                                             title="Average Response Time per VM", color='region')
                        st.plotly_chart(fig_response, use_container_width=True)
                    else:
                        # Show a message that requests need to be processed
                        st.info("📊 Response time data will appear after requests are processed")
                        # Show a placeholder chart with sample data
                        sample_data = pd.DataFrame({
                            'vm_id': perf_df['vm_id'],
                            'average_response_time': ([0.1, 0.2, 0.15, 0.3, 0.25] * (len(perf_df) // 5 + 1))[:len(perf_df)]
                        })
                        fig_placeholder = px.bar(sample_data, x='vm_id', y='average_response_time',
                                               title="Average Response Time per VM (Sample Data)", 
                                               color_discrete_sequence=['lightblue'])
                        st.plotly_chart(fig_placeholder, use_container_width=True)
                else:
                    st.warning("⚠️ No response time data available")
                    # Show raw data for debugging
                    st.write("**Debug - VM Performance Data:**")
                    st.write(perf_df[['vm_id', 'average_response_time']].head())
            
            # VM Health Status
            st.subheader("VM Health Status")
            health_df = perf_df[['vm_id', 'region', 'is_healthy', 'cpu_usage', 'memory_usage', 'total_requests']].copy()
            health_df['status'] = health_df['is_healthy'].map({True: 'Healthy', False: 'Unhealthy'})
            
            fig_health = px.scatter(health_df, x='cpu_usage', y='memory_usage', 
                                 color='status', size='total_requests',
                                 hover_data=['vm_id', 'region'],
                                 title="VM Health Status (CPU vs Memory)")
            st.plotly_chart(fig_health, use_container_width=True)
            
            # Request Distribution
            st.subheader("Request Distribution")
            if lb_stats['requests_per_vm']:
                requests_data = []
                for vm_id, count in lb_stats['requests_per_vm'].items():
                    vm_info = next((vm for vm in vm_performance if vm['vm_id'] == vm_id), {})
                    requests_data.append({
                        'vm_id': vm_id,
                        'region': vm_info.get('region', 'unknown'),
                        'requests': count
                    })
                
                if requests_data:
                    requests_df = pd.DataFrame(requests_data)
                    fig_dist = px.pie(requests_df, values='requests', names='vm_id', 
                                     title="Request Distribution Across VMs")
                    st.plotly_chart(fig_dist, use_container_width=True)
        else:
            st.warning("No VM performance data available. Start simulation to see load balancer activity.")
    
    def render_alerts(self):
        """Render alerts dashboard"""
        st.header("🚨 Alert System")
        
        # Refresh alert data from file to get latest alerts
        st.session_state.alert_system.load_alerts_from_file()
        
        # Manual refresh button
        col_refresh, col_info = st.columns([1, 3])
        with col_refresh:
            if st.button("🔄 Refresh Alerts", key="refresh_alerts_btn"):
                st.session_state.alert_system.load_alerts_from_file()
                st.rerun()
        
        with col_info:
            st.info("💡 Alerts are automatically refreshed. Click 'Refresh Alerts' to manually reload.")
        
        # Get alert stats
        alert_stats = st.session_state.alert_system.get_alert_stats()
        
        # Debug: Show alert system status
        if st.checkbox("🔍 Debug Alert System", key="debug_alert_system"):
            st.write("**Alert System Debug Info:**")
            st.write(f"Total alerts in system: {len(st.session_state.alert_system.alerts)}")
            st.write(f"Alert system running: {st.session_state.alert_system.running}")
            st.write(f"Alert thresholds: {st.session_state.alert_system.thresholds}")
            
            # Show recent VM metrics
            vm_metrics = st.session_state.vm_pool.get_all_metrics()
            st.write("**Recent VM Metrics:**")
            for vm in vm_metrics[:3]:  # Show first 3 VMs
                st.write(f"VM {vm['vm_id']}: CPU {vm['cpu_usage']:.1f}%, Memory {vm['memory_usage']:.1f}%, IO {vm['io_load']:.1f}%, Network {vm['network_usage']:.1f}%")
            
            # Test alert button
            if st.button("🧪 Test Alert Generation", key="test_alert_btn"):
                st.session_state.alert_system.check_vm_metrics(vm_metrics)
                st.success("Alert check completed! Check console for details.")
                st.rerun()
            
            # Create sample alert if none exist
            if st.button("📝 Create Sample Alert", key="create_sample_alert_btn"):
                import time
                from alert_system import Alert, AlertSeverity
                sample_alert = Alert(
                    alert_id=f"sample-{int(time.time())}",
                    alert_type="cpu_critical",
                    vm_id="vm-sample-001",
                    severity=AlertSeverity.CRITICAL,
                    message="Sample CPU alert for testing",
                    metadata={'cpu_usage': 95.0, 'threshold': 85.0}
                )
                st.session_state.alert_system.alerts.append(sample_alert)
                st.session_state.alert_system._update_stats(sample_alert)
                st.session_state.alert_system.save_alerts_to_file()
                st.success("Sample alert created!")
                st.rerun()
            
            # Generate alerts from current VM metrics with lower thresholds
            if st.button("🚨 Generate Real Alerts", key="generate_real_alerts_btn"):
                # Temporarily lower thresholds for testing
                original_cpu_threshold = st.session_state.alert_system.thresholds['cpu_critical']
                original_memory_threshold = st.session_state.alert_system.thresholds['memory_critical']
                
                st.session_state.alert_system.thresholds['cpu_critical'] = 30  # Lower threshold
                st.session_state.alert_system.thresholds['memory_critical'] = 50  # Lower threshold
                
                # Check current VM metrics
                vm_metrics = st.session_state.vm_pool.get_all_metrics()
                st.session_state.alert_system.check_vm_metrics(vm_metrics)
                
                # Restore original thresholds
                st.session_state.alert_system.thresholds['cpu_critical'] = original_cpu_threshold
                st.session_state.alert_system.thresholds['memory_critical'] = original_memory_threshold
                
                st.success(f"Generated alerts from {len(vm_metrics)} VMs with lowered thresholds!")
                st.rerun()
            
            # Clear all alerts
            if st.button("🗑️ Clear All Alerts", key="clear_all_alerts_btn"):
                st.session_state.alert_system.alerts = []
                st.session_state.alert_system.stats = {
                    'total_alerts': 0,
                    'acknowledged_alerts': 0,
                    'resolved_alerts': 0,
                    'escalated_alerts': 0,
                    'alerts_by_severity': {},
                    'alerts_by_type': {}
                }
                st.session_state.alert_system.save_alerts_to_file()
                st.success("All alerts cleared!")
                st.rerun()
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Alerts", alert_stats['total_alerts'])
        
        with col2:
            st.metric("Active Alerts", alert_stats['active_alerts'])
        
        with col3:
            st.metric("Critical Alerts", alert_stats['critical_alerts'])
        
        with col4:
            st.metric("Resolved Alerts", alert_stats['resolved_alerts'])
        
        # Active alerts
        active_alerts = st.session_state.alert_system.get_active_alerts()
        
        # Debug: Show what we're getting
        if st.checkbox("🔍 Debug Active Alerts", key="debug_active_alerts"):
            st.write(f"**Active Alerts Debug:**")
            st.write(f"Total alerts in system: {len(st.session_state.alert_system.alerts)}")
            st.write(f"Active alerts returned: {len(active_alerts)}")
            if st.session_state.alert_system.alerts:
                st.write("**All Alerts:**")
                for i, alert in enumerate(st.session_state.alert_system.alerts):
                    st.write(f"Alert {i+1}: ID={alert.alert_id}, Resolved={alert.resolved}, Severity={alert.severity.value}")
        
        # Show alerts (active or all if no active)
        if active_alerts:
            st.subheader("Active Alerts")
            alerts_to_show = active_alerts
        elif st.session_state.alert_system.alerts:
            st.subheader("All Alerts (No Active Alerts Found)")
            alerts_to_show = st.session_state.alert_system.alerts
        else:
            alerts_to_show = []
        
        if alerts_to_show:
            alerts_data = []
            for alert in alerts_to_show[-10:]:  # Show last 10
                age = datetime.now() - alert.created_at
                age_str = f"{age.seconds//60}m" if age.seconds < 3600 else f"{age.seconds//3600}h"
                
                alerts_data.append({
                    'Alert ID': alert.alert_id,
                    'VM ID': alert.vm_id,
                    'Severity': alert.severity.value,
                    'Message': alert.message,
                    'Age': age_str,
                    'Status': 'Resolved' if alert.resolved else 'Active',
                    'Escalation': alert.escalation_level
                })
            
            alerts_df = pd.DataFrame(alerts_data)
            st.dataframe(alerts_df, use_container_width=True)
            
            # Alert actions
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Acknowledge All", key="acknowledge_all_btn"):
                    for alert in alerts_to_show:
                        if not alert.resolved:
                            st.session_state.alert_system.acknowledge_alert(alert.alert_id)
                    st.rerun()
            
            with col2:
                if st.button("Resolve All", key="resolve_all_btn"):
                    for alert in alerts_to_show:
                        if not alert.resolved:
                            st.session_state.alert_system.resolve_alert(alert.alert_id)
                    st.rerun()
        else:
            st.success("✅ No active alerts")
        
        # Alert trends
        if alert_stats['alerts_by_severity']:
            st.subheader("Alerts by Severity")
            severity_df = pd.DataFrame(list(alert_stats['alerts_by_severity'].items()),
                                     columns=['Severity', 'Count'])
            fig_severity = px.pie(severity_df, values='Count', names='Severity',
                                title="Alert Distribution by Severity")
            st.plotly_chart(fig_severity, use_container_width=True)
    
    # Cache method removed - not needed for core functionality
    
    def run_dashboard(self):
        """Run the main dashboard"""
        # Update data on each page load
        self._update_data_on_load()
        
        # Render sidebar
        self.render_sidebar()
        
        # Render header
        self.render_header()
        
        # Auto-refresh mechanism - fixed at 3 seconds
        if st.session_state.simulation_running:
            # Check if we need to refresh
            now = datetime.now()
            if 'last_auto_refresh' not in st.session_state:
                st.session_state.last_auto_refresh = now
            
            # Fixed 3-second refresh interval
            time_since_refresh = (now - st.session_state.last_auto_refresh).total_seconds()
            
            if time_since_refresh >= 3:  # Fixed 3-second refresh
                st.session_state.last_auto_refresh = now
                # Force refresh by rerunning
                st.rerun()
        
        # Create tabs
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "🖥️ VM Metrics", "🤖 AI Optimization", "⛓️ Blockchain", 
            "⚖️ Load Balancer", "🚨 Alerts", "🎯 Summary"
        ])
        
        with tab1:
            self.render_vm_metrics()
        
        with tab2:
            self.render_ai_optimization()
        
        with tab3:
            self.render_blockchain()
        
        with tab4:
            self.render_load_balancer()
        
        with tab5:
            self.render_alerts()
        
        with tab6:
            self.render_simulation_summary()
        
        # Footer
        st.markdown("---")
        st.markdown("**CloudPulse Dashboard** - Real-time cloud infrastructure monitoring and optimization")
    
    def _force_update_components(self):
        """Force update all system components"""
        try:
            # Update VM metrics
            for vm in st.session_state.vm_pool.vms:
                vm.update_metrics()
            
            # Run AI optimization
            vm_metrics = st.session_state.vm_pool.get_all_metrics()
            # Perform enhanced AI optimization (K-Means + NSGA-II)
            kmeans_results = st.session_state.ai_optimizer.perform_clustering(vm_metrics)
            pareto_solutions = st.session_state.enhanced_optimizer.optimize_vm_placement(vm_metrics, st.session_state.hosts)
            
            if pareto_solutions:
                ai_results = {
                    'cluster_labels': kmeans_results.get('cluster_labels', []),
                    'cluster_analysis': kmeans_results.get('cluster_analysis', {}),
                    'silhouette_score': kmeans_results.get('silhouette_score', 0),
                    'migration_suggestions': st.session_state.enhanced_optimizer.migration_suggestions,
                    'enhanced_optimization': True,
                    'pareto_solutions_count': len(pareto_solutions)
                }
            else:
                ai_results = kmeans_results
                ai_results['enhanced_optimization'] = False
            
            # Check for alerts
            st.session_state.alert_system.check_vm_metrics(vm_metrics)
            
            # Update load balancer with fresh VM metrics
            st.session_state.load_balancer.set_vm_pool(vm_metrics)
            
            # Show load balancer status
            lb_stats = st.session_state.load_balancer.get_balancer_stats()
            st.sidebar.info(f"⚖️ Load Balancer: {lb_stats['requests_processed']} requests processed")
            
            # VM metrics and AI results processed directly
            
        except Exception as e:
            st.error(f"Error updating components: {e}")
    
    def _update_all_data(self):
        """Update all data sources"""
        try:
            # Force VM metrics update
            for vm in st.session_state.vm_pool.vms:
                vm.update_metrics()
            
            # Get fresh metrics
            vm_metrics = st.session_state.vm_pool.get_all_metrics()
            
            # Run AI optimization
            # Perform enhanced AI optimization (K-Means + NSGA-II)
            kmeans_results = st.session_state.ai_optimizer.perform_clustering(vm_metrics)
            pareto_solutions = st.session_state.enhanced_optimizer.optimize_vm_placement(vm_metrics, st.session_state.hosts)
            
            if pareto_solutions:
                ai_results = {
                    'cluster_labels': kmeans_results.get('cluster_labels', []),
                    'cluster_analysis': kmeans_results.get('cluster_analysis', {}),
                    'silhouette_score': kmeans_results.get('silhouette_score', 0),
                    'migration_suggestions': st.session_state.enhanced_optimizer.migration_suggestions,
                    'enhanced_optimization': True,
                    'pareto_solutions_count': len(pareto_solutions)
                }
            else:
                ai_results = kmeans_results
                ai_results['enhanced_optimization'] = False
            
            # Check alerts
            st.session_state.alert_system.check_vm_metrics(vm_metrics)
            
            # Update load balancer with fresh VM metrics
            st.session_state.load_balancer.set_vm_pool(vm_metrics)
            
            # Show load balancer status
            lb_stats = st.session_state.load_balancer.get_balancer_stats()
            st.sidebar.info(f"⚖️ Load Balancer: {lb_stats['requests_processed']} requests processed")
            
            # Process some requests
            for _ in range(5):
                request = st.session_state.load_balancer.create_request()
                st.session_state.load_balancer.process_requests(1)
            
            # VM metrics and AI results processed directly
            
            # Save data
            st.session_state.vm_pool.save_metrics_to_file()
            st.session_state.ai_optimizer.save_optimization_data()
            st.session_state.blockchain.save_to_file()
            st.session_state.alert_system.save_alerts_to_file()
            st.session_state.load_balancer.save_balancer_data()
            # Cache removed - no need to save
            
        except Exception as e:
            st.error(f"Error updating data: {e}")
    
    def _update_data_on_load(self):
        """Update data on each page load - only when simulation is running"""
        try:
            # Only update if simulation is running
            if not st.session_state.simulation_running:
                return
            
            # Check if simulation time has expired
            if st.session_state.simulation_end_time and datetime.now() >= st.session_state.simulation_end_time:
                self._stop_simulation()
                st.warning("⏰ Simulation time expired - automatically stopped!")
                return
            
            # Get configured intervals
            optimization_interval = getattr(st.session_state, 'optimization_interval', 30)
            monitoring_interval = getattr(st.session_state, 'monitoring_interval', 10)
            
            # Check if we should update (use monitoring interval for VM updates)
            now = datetime.now()
            time_since_update = (now - st.session_state.last_update).total_seconds()
            
            if time_since_update >= monitoring_interval:  # Update based on monitoring interval
                # Update VM metrics
                for vm in st.session_state.vm_pool.vms:
                    vm.update_metrics()
                
                # Update load balancer with fresh VM metrics
                vm_metrics = st.session_state.vm_pool.get_all_metrics()
                st.session_state.load_balancer.set_vm_pool(vm_metrics)
                
                # Process some load balancer requests to generate activity
                for _ in range(2):  # Process 2 requests per update cycle
                    request = st.session_state.load_balancer.create_request()
                    st.session_state.load_balancer.process_requests(1)
                
                # Check if we should run AI optimization based on optimization interval
                time_since_optimization = (now - st.session_state.last_optimization).total_seconds()
                
                if time_since_optimization >= optimization_interval:
                    # Run AI optimization based on slider setting
                    # Perform enhanced AI optimization (K-Means + NSGA-II)
                    kmeans_results = st.session_state.ai_optimizer.perform_clustering(vm_metrics)
                    pareto_solutions = st.session_state.enhanced_optimizer.optimize_vm_placement(vm_metrics, st.session_state.hosts)
                    
                    if pareto_solutions:
                        ai_results = {
                            'cluster_labels': kmeans_results.get('cluster_labels', []),
                            'cluster_analysis': kmeans_results.get('cluster_analysis', {}),
                            'silhouette_score': kmeans_results.get('silhouette_score', 0),
                            'migration_suggestions': st.session_state.enhanced_optimizer.migration_suggestions,
                            'enhanced_optimization': True,
                            'pareto_solutions_count': len(pareto_solutions)
                        }
                    else:
                        ai_results = kmeans_results
                        ai_results['enhanced_optimization'] = False
                    st.session_state.last_ai_results = ai_results
                    st.session_state.last_optimization = now
                    
                    # Apply AI suggestions and execute migrations immediately
                    suggestions_count = len(ai_results.get('migration_suggestions', []))
                    if suggestions_count > 0:
                        st.session_state.ai_optimizer.apply_suggestions_to_vm_pool(st.session_state.vm_pool, ai_results)
                        
                        # Execute migrations immediately
                        migration_candidates = st.session_state.vm_pool.get_migration_candidates()
                        if migration_candidates:
                            migration_plan = st.session_state.ai_optimizer.generate_migration_plan(vm_metrics, ai_results)
                            if migration_plan:
                                executed_migrations = st.session_state.vm_pool.execute_migrations(migration_plan[:2])
                                
                                # Log migrations to blockchain
                                for migration in executed_migrations:
                                    st.session_state.blockchain.add_migration_event(
                                        migration_type='automatic_migration',
                                        vm_id=migration['vm_id'],
                                        from_region=migration['from_region'],
                                        to_region=migration['to_region'],
                                        reason=migration['reason'],
                                        priority=migration.get('priority', 'medium')
                                    )
                                
                                # Update total migrations counter
                                st.session_state.total_migrations_executed += len(executed_migrations)
                                st.sidebar.success(f"🚀 Executed {len(executed_migrations)} migrations!")
                
                # Update counter
                st.session_state.update_counter += 1
                st.session_state.last_update = now
                
                # Show update status with timing info
                lb_stats = st.session_state.load_balancer.get_balancer_stats()
                st.sidebar.success(f"🔄 VM Metrics Updated #{st.session_state.update_counter} (every {monitoring_interval}s)")
                st.sidebar.info(f"⚖️ Load Balancer: {lb_stats['total_requests']} requests processed")
            
            # Optimization is now handled within the monitoring cycle above
                
        except Exception as e:
            st.sidebar.error(f"Update error: {e}")
    
    def _run_automatic_optimization(self):
        """Run automatic optimization and migrations when simulation is running"""
        try:
            if not st.session_state.simulation_running:
                return
            
            # Get current VM metrics
            vm_metrics = st.session_state.vm_pool.get_all_metrics()
            
            # Run AI optimization
            # Perform enhanced AI optimization (K-Means + NSGA-II)
            kmeans_results = st.session_state.ai_optimizer.perform_clustering(vm_metrics)
            pareto_solutions = st.session_state.enhanced_optimizer.optimize_vm_placement(vm_metrics, st.session_state.hosts)
            
            if pareto_solutions:
                ai_results = {
                    'cluster_labels': kmeans_results.get('cluster_labels', []),
                    'cluster_analysis': kmeans_results.get('cluster_analysis', {}),
                    'silhouette_score': kmeans_results.get('silhouette_score', 0),
                    'migration_suggestions': st.session_state.enhanced_optimizer.migration_suggestions,
                    'enhanced_optimization': True,
                    'pareto_solutions_count': len(pareto_solutions)
                }
            else:
                ai_results = kmeans_results
                ai_results['enhanced_optimization'] = False
            
            # Store AI results in session state for dashboard display
            st.session_state.last_ai_results = ai_results
            
            # Debug: Show AI analysis
            suggestions_count = len(ai_results.get('migration_suggestions', []))
            st.sidebar.info(f"🤖 AI Analysis: {suggestions_count} migration suggestions")
            
            # Debug: Show why suggestions might be 0
            if suggestions_count == 0:
                st.sidebar.write("   Debug: No AI suggestions - checking conditions...")
                if 'cluster_analysis' in ai_results:
                    cluster_analysis = ai_results['cluster_analysis']
                    for cluster_id, analysis in cluster_analysis.items():
                        st.sidebar.write(f"   Cluster {cluster_id}: {analysis['name']} - {analysis['vm_count']} VMs, avg CPU: {analysis['avg_cpu']:.1f}%")
                else:
                    st.sidebar.write("   Debug: No cluster analysis available")
            
            # Apply AI suggestions to VM pool (this marks VMs for migration)
            st.session_state.ai_optimizer.apply_suggestions_to_vm_pool(st.session_state.vm_pool, ai_results)
            
            # Execute migrations immediately if suggestions were generated
            if suggestions_count > 0:
                st.sidebar.info(f"🚀 Executing migrations for {suggestions_count} suggestions...")
                
                # Get migration candidates
                migration_candidates = st.session_state.vm_pool.get_migration_candidates()
                if migration_candidates:
                    # Generate migration plan
                    migration_plan = st.session_state.ai_optimizer.generate_migration_plan(vm_metrics, ai_results)
                    
                    if migration_plan:
                        # Execute up to 2 migrations immediately
                        executed_migrations = st.session_state.vm_pool.execute_migrations(migration_plan[:2])
                        
                        # Log each migration to blockchain
                        for migration in executed_migrations:
                            st.session_state.blockchain.add_migration_event(
                                migration_type='automatic_migration',
                                vm_id=migration['vm_id'],
                                from_region=migration['from_region'],
                                to_region=migration['to_region'],
                                reason=migration['reason'],
                                priority=migration.get('priority', 'medium')
                            )
                        
                        # Update total migrations counter
                        st.session_state.total_migrations_executed += len(executed_migrations)
                        st.sidebar.success(f"✅ Executed {len(executed_migrations)} migrations immediately!")
                    else:
                        st.sidebar.warning("⚠️ Migration plan generation failed")
                else:
                    st.sidebar.warning("⚠️ No migration candidates found")
            
            # Log optimization to blockchain
            st.session_state.blockchain.add_optimization_event(
                optimization_type='automatic_clustering',
                suggestions=ai_results.get('migration_suggestions', []),
                performance_metrics={'silhouette_score': ai_results.get('silhouette_score', 0)}
            )
            
            # Check for alerts
            st.session_state.alert_system.check_vm_metrics(vm_metrics)
            
            # Update load balancer with fresh VM metrics
            st.session_state.load_balancer.set_vm_pool(vm_metrics)
            
            # Show load balancer status
            lb_stats = st.session_state.load_balancer.get_balancer_stats()
            st.sidebar.info(f"⚖️ Load Balancer: {lb_stats['requests_processed']} requests processed")
            
            # Migration execution is now handled immediately when AI suggestions are generated above
            
            # AI results processed directly
            
        except Exception as e:
            st.error(f"Automatic optimization error: {e}")
    
    def _apply_configuration(self, config):
        """Apply configuration changes to the system"""
        try:
            # Update VM Pool if needed
            if config['num_vms'] != len(st.session_state.vm_pool.vms):
                st.session_state.vm_pool.stop_simulation()
                st.session_state.vm_pool = VMPool(num_vms=config['num_vms'], regions=config['regions'])
                st.session_state.vm_pool.start_simulation()
            
            # Update load balancer algorithm
            if config['algorithm'] != st.session_state.load_balancer.algorithm.value:
                st.session_state.load_balancer.switch_algorithm(LoadBalancingAlgorithm(config['algorithm']))
            
            # Update alert thresholds dynamically
            st.session_state.alert_system.thresholds['cpu_critical'] = config['cpu_critical']
            st.session_state.alert_system.thresholds['memory_critical'] = config['memory_critical']
            st.session_state.alert_system.thresholds['cpu_emergency'] = config.get('cpu_emergency', 95)
            st.session_state.alert_system.thresholds['memory_emergency'] = config.get('memory_emergency', 98)
            st.session_state.alert_system.thresholds['io_critical'] = config.get('io_critical', 90)
            st.session_state.alert_system.thresholds['network_critical'] = config.get('network_critical', 95)
            st.session_state.alert_system.thresholds['underutilization_cpu'] = config.get('underutilization_cpu', 10)
            st.session_state.alert_system.thresholds['underutilization_memory'] = config.get('underutilization_memory', 20)
            
            # Show updated thresholds in sidebar
            st.sidebar.info(f"🔧 Alert thresholds updated: CPU {config['cpu_critical']}%, Memory {config['memory_critical']}%")
            
            # Store intervals for dashboard optimization cycles
            st.session_state.optimization_interval = config['optimization_interval']
            st.session_state.monitoring_interval = config['monitoring_interval']
            
            # Log configuration change to blockchain
            st.session_state.blockchain.add_event(
                event_type='configuration_updated',
                vm_id=None,
                description='System configuration updated via dashboard',
                metadata=config,
                severity='info'
            )
            
        except Exception as e:
            st.error(f"Error applying configuration: {e}")
    
    def _run_optimization_cycle(self):
        """Run a complete optimization cycle"""
        try:
            # Get current VM metrics
            vm_metrics = st.session_state.vm_pool.get_all_metrics()
            
            # Perform AI optimization
            # Perform enhanced AI optimization (K-Means + NSGA-II)
            kmeans_results = st.session_state.ai_optimizer.perform_clustering(vm_metrics)
            pareto_solutions = st.session_state.enhanced_optimizer.optimize_vm_placement(vm_metrics, st.session_state.hosts)
            
            if pareto_solutions:
                ai_results = {
                    'cluster_labels': kmeans_results.get('cluster_labels', []),
                    'cluster_analysis': kmeans_results.get('cluster_analysis', {}),
                    'silhouette_score': kmeans_results.get('silhouette_score', 0),
                    'migration_suggestions': st.session_state.enhanced_optimizer.migration_suggestions,
                    'enhanced_optimization': True,
                    'pareto_solutions_count': len(pareto_solutions)
                }
            else:
                ai_results = kmeans_results
                ai_results['enhanced_optimization'] = False
            
            # Log optimization to blockchain
            st.session_state.blockchain.add_optimization_event(
                optimization_type='manual_clustering',
                suggestions=ai_results.get('migration_suggestions', []),
                performance_metrics={'silhouette_score': ai_results.get('silhouette_score', 0)}
            )
            
            # AI results processed directly
            
            # Check for alerts
            st.session_state.alert_system.check_vm_metrics(vm_metrics)
            
        except Exception as e:
            st.error(f"Error running optimization: {e}")
    
    def _execute_pending_migrations(self):
        """Execute pending migrations"""
        try:
            # Get migration candidates
            migration_candidates = st.session_state.vm_pool.get_migration_candidates()
            
            if migration_candidates:
                # Generate migration plan
                vm_metrics = st.session_state.vm_pool.get_all_metrics()
                migration_plan = st.session_state.ai_optimizer.generate_migration_plan(vm_metrics, st.session_state.vm_pool.regions)
                
                # Execute migrations
                executed_migrations = st.session_state.vm_pool.execute_migrations(migration_plan)
                
                # Log each migration to blockchain
                for migration in executed_migrations:
                    st.session_state.blockchain.add_vm_event(
                        event_type='vm_migrated',
                        vm_id=migration['vm_id'],
                        vm_data={
                            'from_region': migration['from_region'],
                            'to_region': migration['to_region'],
                            'reason': migration['reason'],
                            'new_cpu': migration['new_cpu'],
                            'new_memory': migration['new_memory']
                        },
                        description=f"VM migrated: {migration['from_region']} → {migration['to_region']}",
                        severity='info'
                    )
                
                return len(executed_migrations)
            else:
                return 0
                
        except Exception as e:
            st.error(f"Error executing migrations: {e}")
            return 0
    
    def _generate_performance_report(self):
        """Generate a comprehensive performance report"""
        try:
            # Get system metrics
            vm_metrics = st.session_state.vm_pool.get_all_metrics()
            alert_stats = st.session_state.alert_system.get_alert_stats()
            # Cache removed - using load balancer stats instead
            lb_stats = st.session_state.load_balancer.get_balancer_stats()
            
            # Create report data
            report = {
                'timestamp': datetime.now().isoformat(),
                'vm_metrics': {
                    'total_vms': len(vm_metrics),
                    'overloaded_vms': len([vm for vm in vm_metrics if vm['cpu_usage'] > 85 or vm['memory_usage'] > 90]),
                    'avg_cpu': sum(vm['cpu_usage'] for vm in vm_metrics) / len(vm_metrics) if vm_metrics else 0,
                    'avg_memory': sum(vm['memory_usage'] for vm in vm_metrics) / len(vm_metrics) if vm_metrics else 0
                },
                'alert_stats': alert_stats,
                'load_balancer_stats': lb_stats,
                'blockchain_events': len(st.session_state.blockchain.chain)
            }
            
            # Save report to file
            with open('data/performance_report.json', 'w') as f:
                json.dump(report, f, indent=2)
            
            # Log report generation to blockchain
            st.session_state.blockchain.add_event(
                event_type='performance_report_generated',
                vm_id=None,
                description='Performance report generated',
                metadata={'report_file': 'data/performance_report.json'},
                severity='info'
            )
            
        except Exception as e:
            st.error(f"Error generating report: {e}")
    
    def _start_simulation(self):
        """Start the simulation with current settings"""
        try:
            # Apply current configuration first
            config = st.session_state.current_config
            self._apply_configuration(config)
            
            # Start all components
            st.session_state.vm_pool.start_simulation()
            
            # Initialize and start load balancer with VM metrics
            vm_metrics = st.session_state.vm_pool.get_all_metrics()
            st.session_state.load_balancer.set_vm_pool(vm_metrics)
            st.session_state.load_balancer.start_balancer()
            
            # Start alert system
            st.session_state.alert_system.start_monitoring()
            
            # Set simulation state and timer
            st.session_state.simulation_running = True
            st.session_state.simulation_started = True
            st.session_state.simulation_start_time = datetime.now()
            st.session_state.simulation_end_time = datetime.now() + timedelta(seconds=config['simulation_duration'])
            
            # Store initial VM state for comparison
            st.session_state.initial_vm_state = self._capture_vm_state()
            st.session_state.simulation_completed = False
            
            # Reset migration counter for new simulation
            st.session_state.total_migrations_executed = 0
            
            # Log simulation start to blockchain
            st.session_state.blockchain.add_system_event(
                event_type='simulation_started',
                description=f'CloudPulse simulation started for {config["simulation_duration"]} seconds',
                metadata=config,
                severity='info'
            )
            
            st.success("🚀 Simulation started successfully!")
            
        except Exception as e:
            st.error(f"Error starting simulation: {e}")
    
    def _stop_simulation(self):
        """Stop the simulation"""
        try:
            # Stop all components
            st.session_state.vm_pool.stop_simulation()
            st.session_state.load_balancer.stop_balancer()
            st.session_state.alert_system.stop_monitoring()
            
            # Capture final VM state for comparison
            st.session_state.final_vm_state = self._capture_vm_state()
            st.session_state.simulation_completed = True
            
            # Set simulation state and clear timer
            st.session_state.simulation_running = False
            st.session_state.simulation_start_time = None
            st.session_state.simulation_end_time = None
            
            # Log simulation stop to blockchain
            st.session_state.blockchain.add_system_event(
                event_type='simulation_stopped',
                description='CloudPulse simulation stopped',
                metadata={'stopped_at': datetime.now().isoformat()},
                severity='info'
            )
            
            st.warning("⏹️ Simulation stopped!")
            
        except Exception as e:
            st.error(f"Error stopping simulation: {e}")
    
    def _capture_vm_state(self):
        """Capture current VM state for comparison"""
        try:
            vm_metrics = st.session_state.vm_pool.get_all_metrics()
            region_load = st.session_state.vm_pool.get_region_load()
            
            return {
                'vm_metrics': vm_metrics,
                'region_load': region_load,
                'timestamp': datetime.now().isoformat(),
                'total_vms': len(vm_metrics),
                'migration_events': len(st.session_state.blockchain.get_events_by_type('vm_migrated')),
                'suggestion_events': len(st.session_state.blockchain.get_events_by_type('migration_suggested'))
            }
        except Exception as e:
            st.error(f"Error capturing VM state: {e}")
            return None
    
    def render_simulation_summary(self):
        """Render simulation end summary"""
        if not st.session_state.simulation_completed:
            return
        
        st.header("🎯 Simulation Summary")
        
        # Get initial and final states
        initial_state = st.session_state.initial_vm_state
        final_state = st.session_state.final_vm_state
        
        if not initial_state or not final_state:
            st.warning("Simulation summary data not available")
            return
        
        # Simulation overview
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            duration = (datetime.fromisoformat(final_state['timestamp']) - 
                       datetime.fromisoformat(initial_state['timestamp'])).total_seconds()
            st.metric("Simulation Duration", f"{duration:.0f}s")
        
        with col2:
            # Use cumulative counter from session state
            total_migrations = st.session_state.total_migrations_executed
            st.metric("Total Migrations", total_migrations)
        
        with col3:
            total_suggestions = final_state['suggestion_events'] - initial_state['suggestion_events']
            st.metric("Total Suggestions", total_suggestions)
        
        with col4:
            success_rate = (total_migrations / total_suggestions * 100) if total_suggestions > 0 else 0
            st.metric("Success Rate", f"{success_rate:.1f}%")
        
        # Migration Summary
        st.subheader("🚀 Migration Summary")
        st.info(f"**Total Migrations Executed Throughout Simulation: {total_migrations}**")
        
        if total_migrations > 0:
            st.success(f"✅ {total_migrations} migrations successfully executed during the simulation!")
        else:
            st.warning("⚠️ No migrations were executed during this simulation.")
        
        # Initial vs Final VM Distribution
        st.subheader("📊 Initial vs Final VM Distribution")
        
        # Create comparison table
        initial_metrics = initial_state['vm_metrics']
        final_metrics = final_state['vm_metrics']
        
        # Group by region for comparison
        initial_regions = {}
        final_regions = {}
        
        for vm in initial_metrics:
            region = vm['region']
            if region not in initial_regions:
                initial_regions[region] = {'vms': [], 'total_cpu': 0, 'total_memory': 0, 'count': 0}
            initial_regions[region]['vms'].append(vm)
            initial_regions[region]['total_cpu'] += vm['cpu_usage']
            initial_regions[region]['total_memory'] += vm['memory_usage']
            initial_regions[region]['count'] += 1
        
        for vm in final_metrics:
            region = vm['region']
            if region not in final_regions:
                final_regions[region] = {'vms': [], 'total_cpu': 0, 'total_memory': 0, 'count': 0}
            final_regions[region]['vms'].append(vm)
            final_regions[region]['total_cpu'] += vm['cpu_usage']
            final_regions[region]['total_memory'] += vm['memory_usage']
            final_regions[region]['count'] += 1
        
        # Calculate averages
        for region in initial_regions:
            initial_regions[region]['avg_cpu'] = initial_regions[region]['total_cpu'] / initial_regions[region]['count']
            initial_regions[region]['avg_memory'] = initial_regions[region]['total_memory'] / initial_regions[region]['count']
        
        for region in final_regions:
            final_regions[region]['avg_cpu'] = final_regions[region]['total_cpu'] / final_regions[region]['count']
            final_regions[region]['avg_memory'] = final_regions[region]['total_memory'] / final_regions[region]['count']
        
        # Display comparison
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🏁 Initial Arrangement")
            initial_data = []
            for region, stats in initial_regions.items():
                initial_data.append({
                    'Region': region,
                    'VM Count': stats['count'],
                    'Avg CPU %': f"{stats['avg_cpu']:.1f}",
                    'Avg Memory %': f"{stats['avg_memory']:.1f}"
                })
            
            if initial_data:
                initial_df = pd.DataFrame(initial_data)
                st.dataframe(initial_df, use_container_width=True)
        
        with col2:
            st.subheader("🏆 Final Arrangement")
            final_data = []
            for region, stats in final_regions.items():
                final_data.append({
                    'Region': region,
                    'VM Count': stats['count'],
                    'Avg CPU %': f"{stats['avg_cpu']:.1f}",
                    'Avg Memory %': f"{stats['avg_memory']:.1f}"
                })
            
            if final_data:
                final_df = pd.DataFrame(final_data)
                st.dataframe(final_df, use_container_width=True)
        
        # Migration Details
        st.subheader("🔄 Migration Details")
        
        # Get migration events
        migration_events = st.session_state.blockchain.get_events_by_type('vm_migrated')
        
        if migration_events:
            migration_data = []
            for event in migration_events:
                vm_data = event['data'].get('metadata', {})
                migration_data.append({
                    'VM ID': event['data']['vm_id'],
                    'From Region': vm_data.get('from_region', 'Unknown'),
                    'To Region': vm_data.get('to_region', 'Unknown'),
                    'Reason': vm_data.get('reason', 'Load balancing'),
                    'Timestamp': event['timestamp'][:19]
                })
            
            migration_df = pd.DataFrame(migration_data)
            st.dataframe(migration_df, use_container_width=True)
            
            # Migration visualization
            if len(migration_data) > 0:
                st.subheader("📈 Migration Flow")
                
                # Create migration flow chart
                flow_data = []
                for migration in migration_data:
                    flow_data.append({
                        'From': migration['From Region'],
                        'To': migration['To Region'],
                        'VM': migration['VM ID']
                    })
                
                if flow_data:
                    flow_df = pd.DataFrame(flow_data)
                    
                    # Count migrations between regions
                    flow_counts = flow_df.groupby(['From', 'To']).size().reset_index(name='Count')
                    
                    # Create sankey diagram
                    fig_sankey = go.Figure(data=[go.Sankey(
                        node=dict(
                            pad=15,
                            thickness=20,
                            line=dict(color="black", width=0.5),
                            label=list(set(flow_df['From'].tolist() + flow_df['To'].tolist()))
                        ),
                        link=dict(
                            source=[list(set(flow_df['From'].tolist() + flow_df['To'].tolist())).index(from_region) 
                                   for from_region in flow_counts['From']],
                            target=[list(set(flow_df['From'].tolist() + flow_df['To'].tolist())).index(to_region) 
                                   for to_region in flow_counts['To']],
                            value=flow_counts['Count'].tolist()
                        )
                    )])
                    
                    fig_sankey.update_layout(title_text="VM Migration Flow", font_size=10)
                    st.plotly_chart(fig_sankey, use_container_width=True)
        else:
            st.info("No migrations were executed during this simulation")
        
        # Performance Improvements
        st.subheader("📈 Performance Improvements")
        
        # Calculate load balancing improvements
        initial_avg_cpu = sum(initial_regions[region]['avg_cpu'] for region in initial_regions) / len(initial_regions)
        final_avg_cpu = sum(final_regions[region]['avg_cpu'] for region in final_regions) / len(final_regions)
        
        initial_avg_memory = sum(initial_regions[region]['avg_memory'] for region in initial_regions) / len(initial_regions)
        final_avg_memory = sum(final_regions[region]['avg_memory'] for region in final_regions) / len(final_regions)
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            cpu_improvement = ((initial_avg_cpu - final_avg_cpu) / initial_avg_cpu * 100) if initial_avg_cpu > 0 else 0
            st.metric("CPU Load Balance", f"{cpu_improvement:.1f}%", 
                     delta=f"{final_avg_cpu:.1f}% avg" if cpu_improvement > 0 else None)
        
        with col2:
            memory_improvement = ((initial_avg_memory - final_avg_memory) / initial_avg_memory * 100) if initial_avg_memory > 0 else 0
            st.metric("Memory Load Balance", f"{memory_improvement:.1f}%",
                     delta=f"{final_avg_memory:.1f}% avg" if memory_improvement > 0 else None)
        
        with col3:
            # Calculate standard deviation to measure load distribution
            initial_std = pd.Series([initial_regions[region]['avg_cpu'] for region in initial_regions]).std()
            final_std = pd.Series([final_regions[region]['avg_cpu'] for region in final_regions]).std()
            distribution_improvement = ((initial_std - final_std) / initial_std * 100) if initial_std > 0 else 0
            st.metric("Load Distribution", f"{distribution_improvement:.1f}%",
                     delta=f"σ={final_std:.1f}" if distribution_improvement > 0 else None)
        
        with col4:
            # Calculate regions involved in migrations
            regions_involved = set()
            for event in migration_events:
                vm_data = event['data'].get('metadata', {})
                from_region = vm_data.get('from_region', '')
                to_region = vm_data.get('to_region', '')
                if from_region:
                    regions_involved.add(from_region)
                if to_region:
                    regions_involved.add(to_region)
            
            # Debug: Show detected regions
            if st.checkbox("🔍 Debug Regions", key="debug_regions"):
                st.write("**Migration Events:**")
                for i, event in enumerate(migration_events[:3]):  # Show first 3 events
                    vm_data = event['data'].get('metadata', {})
                    st.write(f"Event {i+1}: {vm_data.get('from_region', 'N/A')} → {vm_data.get('to_region', 'N/A')}")
                st.write(f"**Detected Regions:** {list(regions_involved)}")
            
            st.metric("Regions Optimized", len(regions_involved))
        
        # Summary message
        if total_migrations > 0:
            st.success(f"🎉 Simulation completed successfully! {total_migrations} VMs were migrated to optimize load distribution.")
        else:
            st.info("ℹ️ Simulation completed. No migrations were needed as the system was already well-balanced.")


def main():
    """Main function to run the dashboard"""
    dashboard = CloudPulseDashboard()
    dashboard.run_dashboard()


if __name__ == "__main__":
    main()
