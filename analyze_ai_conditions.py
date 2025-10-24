#!/usr/bin/env python3
"""
Analyze why AI migration suggestions are 0
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from vm_simulator import VMPool
from ai_optimizer import AIOptimizer
import numpy as np

def analyze_ai_conditions():
    """Analyze why AI migration suggestions are 0"""
    print("🔍 Analyzing AI Migration Suggestions Conditions")
    print("=" * 50)
    
    # Create test components
    vm_pool = VMPool(num_vms=12)
    ai_optimizer = AIOptimizer()
    
    # Start simulation
    vm_pool.start_simulation()
    
    # Simulate different load scenarios
    scenarios = [
        ("Light Load", 20, 30),
        ("Moderate Load", 50, 60),
        ("High Load", 70, 80),
        ("Critical Load", 85, 90)
    ]
    
    for scenario_name, cpu_increase, memory_increase in scenarios:
        print(f"\n📊 Testing Scenario: {scenario_name}")
        print("-" * 30)
        
        # Reset VMs
        for vm in vm_pool.vms:
            vm.cpu_usage = 30 + np.random.uniform(-10, 10)
            vm.memory_usage = 40 + np.random.uniform(-10, 10)
        
        # Apply scenario load
        for vm in vm_pool.vms:
            vm.cpu_usage += cpu_increase
            vm.memory_usage += memory_increase
            vm.cpu_usage = min(vm.cpu_usage, 100)
            vm.memory_usage = min(vm.memory_usage, 100)
        
        # Get VM metrics
        vm_metrics = vm_pool.get_all_metrics()
        
        # Show current VM loads
        print("Current VM Loads:")
        for vm in vm_metrics[:5]:
            print(f"  {vm['vm_id']}: CPU {vm['cpu_usage']:.1f}%, Memory {vm['memory_usage']:.1f}%")
        
        # Run AI optimization
        ai_results = ai_optimizer.perform_clustering(vm_metrics)
        
        # Check cluster analysis
        if 'cluster_analysis' in ai_results:
            print("\nCluster Analysis:")
            for cluster_id, analysis in ai_results['cluster_analysis'].items():
                print(f"  Cluster {cluster_id} ({analysis['name']}):")
                print(f"    VMs: {analysis['vm_count']}")
                print(f"    Avg CPU: {analysis['avg_cpu']:.1f}%")
                print(f"    Avg Memory: {analysis['avg_memory']:.1f}%")
        
        # Check migration suggestions
        suggestions = ai_results.get('migration_suggestions', [])
        print(f"\nMigration Suggestions: {len(suggestions)}")
        
        if suggestions:
            for suggestion in suggestions:
                print(f"  - {suggestion['vm_id']}: {suggestion['reason']}")
        else:
            print("  No suggestions generated")
            
            # Analyze why no suggestions
            print("\n🔍 Why No Suggestions:")
            
            # Check cluster conditions
            if 'cluster_analysis' in ai_results:
                cluster_analysis = ai_results['cluster_analysis']
                
                # Find overloaded and underutilized clusters
                overloaded_cluster = None
                underutilized_cluster = None
                max_avg = 0
                min_avg = 100
                
                for cluster_id, analysis in cluster_analysis.items():
                    avg_cpu = analysis['avg_cpu']
                    if avg_cpu > max_avg:
                        max_avg = avg_cpu
                        overloaded_cluster = cluster_id
                    if avg_cpu < min_avg:
                        min_avg = avg_cpu
                        underutilized_cluster = cluster_id
                
                print(f"  Overloaded cluster: {overloaded_cluster} (avg CPU: {max_avg:.1f}%)")
                print(f"  Underutilized cluster: {underutilized_cluster} (avg CPU: {min_avg:.1f}%)")
                
                # Check conditions
                condition1 = max_avg > 60
                condition2 = min_avg < 60
                
                print(f"  Condition 1 (overloaded > 60%): {condition1} ({max_avg:.1f}% > 60%)")
                print(f"  Condition 2 (underutilized < 60%): {condition2} ({min_avg:.1f}% < 60%)")
                
                if not condition1:
                    print("  ❌ Overloaded cluster average CPU is not > 60%")
                if not condition2:
                    print("  ❌ Underutilized cluster average CPU is not < 60%")
                
                if condition1 and condition2:
                    print("  ✅ Cluster conditions met, checking individual VMs...")
                    
                    # Check individual VM conditions
                    overloaded_vms = 0
                    for vm in vm_metrics:
                        if vm['cpu_usage'] > 70 or vm['memory_usage'] > 75:
                            overloaded_vms += 1
                            print(f"    VM {vm['vm_id']}: CPU {vm['cpu_usage']:.1f}%, Memory {vm['memory_usage']:.1f}% (qualifies)")
                        else:
                            print(f"    VM {vm['vm_id']}: CPU {vm['cpu_usage']:.1f}%, Memory {vm['memory_usage']:.1f}% (doesn't qualify)")
                    
                    print(f"  Individual VMs qualifying: {overloaded_vms}")
                    
                    if overloaded_vms == 0:
                        print("  ❌ No individual VMs meet the criteria (CPU > 70% OR Memory > 75%)")
            
            # Check for critical individual VMs
            critical_vms = 0
            for vm in vm_metrics:
                if vm['cpu_usage'] > 85 or vm['memory_usage'] > 90:
                    critical_vms += 1
                    print(f"  Critical VM: {vm['vm_id']} (CPU: {vm['cpu_usage']:.1f}%, Memory: {vm['memory_usage']:.1f}%)")
            
            if critical_vms == 0:
                print("  ❌ No critical VMs found (CPU > 85% OR Memory > 90%)")
        
        print("\n" + "="*50)

if __name__ == "__main__":
    analyze_ai_conditions()
