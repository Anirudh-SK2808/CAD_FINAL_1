"""
CloudPulse AI Optimization Module
Uses machine learning to optimize VM placement and resource allocation
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from typing import List, Dict, Tuple, Optional
import json
import time
from datetime import datetime


class AIOptimizer:
    """
    AI-powered VM optimization using clustering and predictive analytics
    """
    
    def __init__(self, n_clusters: int = 3):
        self.n_clusters = n_clusters
        self.kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        self.scaler = StandardScaler()
        self.cluster_labels = None
        self.cluster_centers = None
        self.cluster_names = {
            0: "Low Load",
            1: "Optimal Load", 
            2: "Overloaded"
        }
        self.migration_suggestions = []
        self.optimization_history = []
        
    def prepare_data(self, vm_metrics: List[Dict]) -> np.ndarray:
        """Prepare VM metrics data for clustering"""
        data = []
        for vm in vm_metrics:
            # Use CPU, memory, and IO load as features
            features = [
                vm['cpu_usage'],
                vm['memory_usage'],
                vm['io_load']
            ]
            data.append(features)
        
        return np.array(data)
    
    def perform_clustering(self, vm_metrics: List[Dict]) -> Dict:
        """
        Perform K-means clustering on VM metrics
        Returns cluster assignments and analysis
        """
        if len(vm_metrics) < self.n_clusters:
            # Adjust number of clusters if we have fewer VMs
            actual_clusters = min(self.n_clusters, len(vm_metrics))
            if actual_clusters < 2:
                actual_clusters = 2
            self.kmeans = KMeans(n_clusters=actual_clusters, random_state=42, n_init=10)
        
        # Prepare data
        X = self.prepare_data(vm_metrics)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Perform clustering
        cluster_labels = self.kmeans.fit_predict(X_scaled)
        self.cluster_labels = cluster_labels
        self.cluster_centers = self.kmeans.cluster_centers_
        
        # Calculate silhouette score for cluster quality
        silhouette_avg = silhouette_score(X_scaled, cluster_labels)
        
        # Analyze clusters
        cluster_analysis = self._analyze_clusters(vm_metrics, cluster_labels)
        
        # Generate migration suggestions
        migration_suggestions = self._generate_migration_suggestions(
            vm_metrics, cluster_labels
        )
        
        result = {
            'cluster_labels': cluster_labels.tolist(),
            'cluster_centers': self.cluster_centers.tolist(),
            'silhouette_score': silhouette_avg,
            'cluster_analysis': cluster_analysis,
            'migration_suggestions': migration_suggestions,
            'timestamp': datetime.now().isoformat()
        }
        
        # Store in history
        self.optimization_history.append(result)
        self.migration_suggestions = migration_suggestions
        
        return result
    
    def _analyze_clusters(self, vm_metrics: List[Dict], cluster_labels: np.ndarray) -> Dict:
        """Analyze cluster characteristics"""
        analysis = {}
        
        for cluster_id in range(self.n_clusters):
            cluster_vms = [vm_metrics[i] for i, label in enumerate(cluster_labels) if label == cluster_id]
            
            if cluster_vms:
                cpu_avg = np.mean([vm['cpu_usage'] for vm in cluster_vms])
                memory_avg = np.mean([vm['memory_usage'] for vm in cluster_vms])
                io_avg = np.mean([vm['io_load'] for vm in cluster_vms])
                
                analysis[f'cluster_{cluster_id}'] = {
                    'name': self.cluster_names[cluster_id],
                    'vm_count': len(cluster_vms),
                    'avg_cpu': round(cpu_avg, 2),
                    'avg_memory': round(memory_avg, 2),
                    'avg_io': round(io_avg, 2),
                    'vm_ids': [vm['vm_id'] for vm in cluster_vms]
                }
        
        return analysis
    
    def _generate_migration_suggestions(self, vm_metrics: List[Dict], cluster_labels: np.ndarray) -> List[Dict]:
        """Generate VM migration suggestions based on cluster analysis"""
        suggestions = []
        
        # Find overloaded and underutilized clusters
        cluster_stats = {}
        for cluster_id in range(self.n_clusters):
            cluster_vms = [vm_metrics[i] for i, label in enumerate(cluster_labels) if label == cluster_id]
            if cluster_vms:
                avg_cpu = np.mean([vm['cpu_usage'] for vm in cluster_vms])
                avg_memory = np.mean([vm['memory_usage'] for vm in cluster_vms])
                cluster_stats[cluster_id] = {
                    'avg_cpu': avg_cpu,
                    'avg_memory': avg_memory,
                    'vms': cluster_vms
                }
        
        # Find overloaded cluster (highest average CPU + memory)
        overloaded_cluster = max(cluster_stats.keys(), 
                               key=lambda x: cluster_stats[x]['avg_cpu'] + cluster_stats[x]['avg_memory'])
        
        # Find underutilized cluster (lowest average CPU + memory)
        underutilized_cluster = min(cluster_stats.keys(),
                                  key=lambda x: cluster_stats[x]['avg_cpu'] + cluster_stats[x]['avg_memory'])
        
        # Ensure we have different clusters
        if overloaded_cluster == underutilized_cluster:
            # If only one cluster, skip cluster-based migrations
            print(f"❌ AI Debug: Only one cluster detected - skipping cluster-based migrations")
            return suggestions
        
        # Get actual cluster averages
        cluster1_avg = cluster_stats[overloaded_cluster]['avg_cpu']
        cluster2_avg = cluster_stats[underutilized_cluster]['avg_cpu']
        
        # Debug: Print cluster analysis
        print(f"🔍 AI Debug: Cluster {overloaded_cluster} avg: {cluster1_avg:.1f}%, Cluster {underutilized_cluster} avg: {cluster2_avg:.1f}%")
        
        # Determine which cluster is actually overloaded vs underutilized
        if cluster1_avg > cluster2_avg:
            # Cluster 1 is overloaded, Cluster 2 is underutilized
            actual_overloaded = overloaded_cluster
            actual_underutilized = underutilized_cluster
            overloaded_avg = cluster1_avg
            underutilized_avg = cluster2_avg
        else:
            # Cluster 2 is overloaded, Cluster 1 is underutilized (clusters were mislabeled)
            actual_overloaded = underutilized_cluster
            actual_underutilized = overloaded_cluster
            overloaded_avg = cluster2_avg
            underutilized_avg = cluster1_avg
            print(f"🔄 AI Debug: Clusters were mislabeled - swapping overloaded/underutilized")
        
        # Smart migration logic: If there's a significant load difference, allow migrations
        load_difference = abs(overloaded_avg - underutilized_avg)  # Use absolute value (mod)
        print(f"🔍 AI Debug: Load difference between clusters: {load_difference:.1f}%")
        
        # Allow migrations if there's a meaningful load difference (15% or more)
        if load_difference >= 15:  # Smart condition: meaningful load difference
            print(f"✅ AI Debug: Significant load difference detected - migration conditions met")
            
            # Suggest migrating VMs from the ACTUALLY overloaded cluster
            for vm in cluster_stats[actual_overloaded]['vms']:
                # Migrate VMs that are above the underutilized cluster average
                if vm['cpu_usage'] > underutilized_avg + 10:  # 10% buffer above underutilized cluster
                    suggestion = {
                        'vm_id': vm['vm_id'],
                        'current_cluster': self.cluster_names[actual_overloaded],
                        'suggested_cluster': self.cluster_names[actual_underutilized],
                        'reason': f"High resource usage (CPU: {vm['cpu_usage']:.1f}%, Memory: {vm['memory_usage']:.1f}%)",
                        'priority': 'high' if vm['cpu_usage'] > 85 or vm['memory_usage'] > 85 else 'medium',
                        'timestamp': datetime.now().isoformat()
                    }
                    suggestions.append(suggestion)
                    print(f"🤖 AI Debug: Added cluster-based suggestion for VM {vm['vm_id']}")
        else:
            print(f"❌ AI Debug: Load difference too small ({load_difference:.1f}% < 15%) - no cluster-based migrations")
        
        # Also suggest migrations for individual overloaded VMs regardless of cluster analysis
        individual_suggestions = 0
        for vm in vm_metrics:
            if vm['cpu_usage'] > 70 or vm['memory_usage'] > 75:  # Lowered from 75/80 to 70/75
                # Check if not already suggested
                if not any(s['vm_id'] == vm['vm_id'] for s in suggestions):
                    suggestion = {
                        'vm_id': vm['vm_id'],
                        'current_cluster': 'Individual Analysis',
                        'suggested_cluster': 'Load Balancing',
                        'reason': f"Critical resource usage (CPU: {vm['cpu_usage']:.1f}%, Memory: {vm['memory_usage']:.1f}%)",
                        'priority': 'high',
                        'timestamp': datetime.now().isoformat()
                    }
                    suggestions.append(suggestion)
                    individual_suggestions += 1
                    print(f"🤖 AI Debug: Added individual suggestion for VM {vm['vm_id']} (CPU: {vm['cpu_usage']:.1f}%, Memory: {vm['memory_usage']:.1f}%)")
        
        print(f"🤖 AI Debug: Total suggestions generated: {len(suggestions)} (cluster-based: {len(suggestions) - individual_suggestions}, individual: {individual_suggestions})")
        
        return suggestions
    
    def generate_migration_plan(self, vm_metrics: List[Dict], ai_results: Dict) -> List[Dict]:
        """Generate a complete migration plan with target regions"""
        migration_plan = []
        
        # Use provided AI results instead of re-running clustering
        migration_suggestions = ai_results.get('migration_suggestions', [])
        
        # Enhanced migration planning with multiple criteria
        # Get available regions from VM metrics
        available_regions = list(set(vm['region'] for vm in vm_metrics))
        
        for suggestion in migration_suggestions:
            vm_id = suggestion['vm_id']
            vm_data = next((vm for vm in vm_metrics if vm['vm_id'] == vm_id), None)
            
            if vm_data:
                # Find best target region using multiple criteria
                target_region = self._find_optimal_target_region(vm_metrics, available_regions, vm_data)
                
                # Calculate expected performance improvement
                performance_improvement = self._calculate_performance_improvement(vm_data, target_region, vm_metrics)
                
                migration_plan.append({
                    'vm_id': vm_id,
                    'from_region': vm_data['region'],
                    'to_region': target_region,
                    'reason': suggestion['reason'],
                    'priority': suggestion['priority'],
                    'current_cpu': vm_data['cpu_usage'],
                    'current_memory': vm_data['memory_usage'],
                    'new_cpu': max(10, vm_data['cpu_usage'] * 0.7),  # Simulate load reduction
                    'new_memory': max(20, vm_data['memory_usage'] * 0.8),  # Simulate memory optimization
                    'performance_improvement': performance_improvement,
                    'estimated_downtime': self._estimate_migration_downtime(vm_data),
                    'timestamp': datetime.now().isoformat()
                })
        
        # Sort by priority and performance improvement
        migration_plan.sort(key=lambda x: (
            {'high': 3, 'medium': 2, 'low': 1}.get(x['priority'], 1),
            x['performance_improvement']
        ), reverse=True)
        
        return migration_plan
    
    def apply_suggestions_to_vm_pool(self, vm_pool, ai_results: Dict) -> None:
        """Apply AI suggestions to VM pool by marking VMs for migration"""
        # Get migration suggestions from existing results
        suggestions = ai_results.get('migration_suggestions', [])
        
        # Mark VMs as migration candidates
        for suggestion in suggestions:
            vm_id = suggestion['vm_id']
            vm = vm_pool.get_vm_by_id(vm_id)
            if vm:
                vm.migration_suggested = True
                print(f"🤖 AI marked VM {vm_id} for migration: {suggestion['reason']}")
        
        print(f"🤖 AI applied {len(suggestions)} migration suggestions to VM pool")
    
    def _find_optimal_target_region(self, vm_metrics: List[Dict], regions: List[str], vm_data: Dict) -> str:
        """Find optimal target region using multiple criteria"""
        region_scores = {}
        
        for region in regions:
            if region == vm_data['region']:
                continue  # Skip current region
                
            # Calculate region load
            region_vms = [vm for vm in vm_metrics if vm['region'] == region]
            if not region_vms:
                region_scores[region] = 100  # Empty region gets highest score
                continue
            
            # Calculate average load
            avg_cpu = np.mean([vm['cpu_usage'] for vm in region_vms])
            avg_memory = np.mean([vm['memory_usage'] for vm in region_vms])
            avg_io = np.mean([vm['io_load'] for vm in region_vms])
            
            # Calculate score (lower load = higher score)
            cpu_score = max(0, 100 - avg_cpu)
            memory_score = max(0, 100 - avg_memory)
            io_score = max(0, 100 - avg_io)
            
            # Weighted score
            region_scores[region] = (cpu_score * 0.4 + memory_score * 0.4 + io_score * 0.2)
        
        # Return region with highest score
        return max(region_scores.keys(), key=lambda x: region_scores[x])
    
    def _calculate_performance_improvement(self, vm_data: Dict, target_region: str, vm_metrics: List[Dict]) -> float:
        """Calculate expected performance improvement from migration"""
        # Get target region load
        target_vms = [vm for vm in vm_metrics if vm['region'] == target_region]
        if not target_vms:
            return 50.0  # High improvement for empty region
        
        target_avg_cpu = np.mean([vm['cpu_usage'] for vm in target_vms])
        target_avg_memory = np.mean([vm['memory_usage'] for vm in target_vms])
        
        # Calculate improvement
        cpu_improvement = max(0, vm_data['cpu_usage'] - target_avg_cpu)
        memory_improvement = max(0, vm_data['memory_usage'] - target_avg_memory)
        
        return (cpu_improvement + memory_improvement) / 2
    
    def _estimate_migration_downtime(self, vm_data: Dict) -> float:
        """Estimate migration downtime in seconds"""
        # Base downtime on VM load
        base_downtime = 30  # 30 seconds base
        load_factor = (vm_data['cpu_usage'] + vm_data['memory_usage']) / 200  # 0-1 scale
        
        return base_downtime + (load_factor * 60)  # Additional time based on load
    
    def _find_best_target_region(self, vm_metrics: List[Dict], regions: List[str], current_region: str) -> str:
        """Find the best target region for migration"""
        # Calculate load per region
        region_loads = {}
        for region in regions:
            region_vms = [vm for vm in vm_metrics if vm['region'] == region]
            if region_vms:
                avg_cpu = sum(vm['cpu_usage'] for vm in region_vms) / len(region_vms)
                avg_memory = sum(vm['memory_usage'] for vm in region_vms) / len(region_vms)
                region_loads[region] = (avg_cpu + avg_memory) / 2
            else:
                region_loads[region] = 0  # Empty region is best
        
        # Find region with lowest load (excluding current region)
        available_regions = [r for r in regions if r != current_region]
        if not available_regions:
            return current_region
        
        best_region = min(available_regions, key=lambda r: region_loads.get(r, 0))
        return best_region
    
    def predict_resource_needs(self, vm_metrics: List[Dict]) -> Dict:
        """Predict future resource needs based on current metrics"""
        predictions = {}
        
        for vm in vm_metrics:
            # Simple trend analysis (in real scenario, use time series models)
            cpu_trend = "increasing" if vm['cpu_usage'] > 70 else "stable"
            memory_trend = "increasing" if vm['memory_usage'] > 80 else "stable"
            
            # Predict if VM will need scaling
            needs_scaling = (vm['cpu_usage'] > 75 and vm['memory_usage'] > 75)
            
            predictions[vm['vm_id']] = {
                'cpu_trend': cpu_trend,
                'memory_trend': memory_trend,
                'needs_scaling': needs_scaling,
                'confidence': min(95, max(60, vm['cpu_usage'] + vm['memory_usage']) / 2)
            }
        
        return predictions
    
    def optimize_vm_placement(self, vm_metrics: List[Dict], regions: List[str]) -> Dict:
        """Optimize VM placement across regions"""
        # Group VMs by region
        region_loads = {}
        for region in regions:
            region_vms = [vm for vm in vm_metrics if vm['region'] == region]
            if region_vms:
                total_cpu = sum(vm['cpu_usage'] for vm in region_vms)
                total_memory = sum(vm['memory_usage'] for vm in region_vms)
                region_loads[region] = {
                    'vm_count': len(region_vms),
                    'total_cpu': total_cpu,
                    'total_memory': total_memory,
                    'avg_cpu': total_cpu / len(region_vms),
                    'avg_memory': total_memory / len(region_vms)
                }
        
        # Find overloaded and underloaded regions
        overloaded_regions = [r for r, stats in region_loads.items() 
                             if stats['avg_cpu'] > 70 or stats['avg_memory'] > 80]
        underloaded_regions = [r for r, stats in region_loads.items() 
                              if stats['avg_cpu'] < 40 and stats['avg_memory'] < 50]
        
        placement_suggestions = []
        for overloaded_region in overloaded_regions:
            for underloaded_region in underloaded_regions:
                if overloaded_region != underloaded_region:
                    # Find VMs to migrate
                    vms_to_migrate = [vm for vm in vm_metrics 
                                    if vm['region'] == overloaded_region and vm['cpu_usage'] > 80]
                    
                    for vm in vms_to_migrate[:2]:  # Limit to 2 VMs per suggestion
                        placement_suggestions.append({
                            'vm_id': vm['vm_id'],
                            'from_region': overloaded_region,
                            'to_region': underloaded_region,
                            'reason': f"Load balancing: {vm['cpu_usage']:.1f}% CPU usage",
                            'priority': 'high' if vm['cpu_usage'] > 90 else 'medium'
                        })
        
        return {
            'region_loads': region_loads,
            'overloaded_regions': overloaded_regions,
            'underloaded_regions': underloaded_regions,
            'placement_suggestions': placement_suggestions
        }
    
    def get_optimization_summary(self) -> Dict:
        """Get summary of optimization results"""
        if not self.optimization_history:
            return {"message": "No optimization data available"}
        
        latest = self.optimization_history[-1]
        
        return {
            'total_vms': len(latest['cluster_labels']),
            'clusters_found': len(set(latest['cluster_labels'])),
            'silhouette_score': latest['silhouette_score'],
            'migration_suggestions_count': len(latest['migration_suggestions']),
            'high_priority_suggestions': len([s for s in latest['migration_suggestions'] 
                                           if s['priority'] == 'high']),
            'last_optimization': latest['timestamp']
        }
    
    def save_optimization_data(self, filepath: str = "data/ai_optimization.json"):
        """Save optimization data to file"""
        import os
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        data = {
            'optimization_history': self.optimization_history,
            'migration_suggestions': self.migration_suggestions,
            'cluster_centers': self.cluster_centers.tolist() if self.cluster_centers is not None else None,
            'last_updated': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_optimization_data(self, filepath: str = "data/ai_optimization.json"):
        """Load optimization data from file"""
        import os
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                data = json.load(f)
                self.optimization_history = data.get('optimization_history', [])
                self.migration_suggestions = data.get('migration_suggestions', [])
                if data.get('cluster_centers'):
                    self.cluster_centers = np.array(data['cluster_centers'])


# Example usage and testing
if __name__ == "__main__":
    # Create sample VM data
    sample_vms = [
        {'vm_id': 'vm-001', 'cpu_usage': 85.5, 'memory_usage': 78.2, 'io_load': 65.0, 'region': 'us-east-1'},
        {'vm_id': 'vm-002', 'cpu_usage': 25.3, 'memory_usage': 35.1, 'io_load': 20.0, 'region': 'us-west-2'},
        {'vm_id': 'vm-003', 'cpu_usage': 92.1, 'memory_usage': 88.7, 'io_load': 85.0, 'region': 'us-east-1'},
        {'vm_id': 'vm-004', 'cpu_usage': 45.2, 'memory_usage': 52.3, 'io_load': 40.0, 'region': 'eu-west-1'},
        {'vm_id': 'vm-005', 'cpu_usage': 15.8, 'memory_usage': 22.4, 'io_load': 15.0, 'region': 'ap-southeast-1'},
    ]
    
    # Initialize AI optimizer
    optimizer = AIOptimizer(n_clusters=3)
    
    # Perform clustering
    print("🤖 AI Optimization Results:")
    print("="*50)
    
    results = optimizer.perform_clustering(sample_vms)
    
    print(f"Silhouette Score: {results['silhouette_score']:.3f}")
    print(f"Migration Suggestions: {len(results['migration_suggestions'])}")
    
    # Print cluster analysis
    for cluster_id, analysis in results['cluster_analysis'].items():
        print(f"\n{analysis['name']}: {analysis['vm_count']} VMs")
        print(f"  Avg CPU: {analysis['avg_cpu']}%")
        print(f"  Avg Memory: {analysis['avg_memory']}%")
        print(f"  VMs: {', '.join(analysis['vm_ids'])}")
    
    # Print migration suggestions
    if results['migration_suggestions']:
        print(f"\n🔄 Migration Suggestions:")
        for suggestion in results['migration_suggestions']:
            print(f"  {suggestion['vm_id']}: {suggestion['current_cluster']} → {suggestion['suggested_cluster']}")
            print(f"    Reason: {suggestion['reason']} (Priority: {suggestion['priority']})")
    
    # Save optimization data
    optimizer.save_optimization_data()
    print(f"\n💾 Optimization data saved")
