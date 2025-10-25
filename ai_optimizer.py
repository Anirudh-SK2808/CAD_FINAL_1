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
            # Use CPU, memory, network, and IO load as features (matching NSGA-II)
            features = [
                vm['cpu_usage'],
                vm['memory_usage'],
                vm['network_usage'],
                vm['io_load']
            ]
            data.append(features)
        
        return np.array(data)
    
    def perform_clustering(self, vm_metrics: List[Dict]) -> Dict:
        """
        Perform K-means clustering on VM metrics
        Returns cluster assignments and analysis
        """
        print("   🔍 Starting K-means clustering analysis...")
        print(f"   📊 Analyzing {len(vm_metrics)} VMs for clustering...")
        
        if len(vm_metrics) < self.n_clusters:
            # Adjust number of clusters if we have fewer VMs
            actual_clusters = min(self.n_clusters, len(vm_metrics))
            if actual_clusters < 2:
                actual_clusters = 2
            print(f"   ⚠️ Adjusted clusters from {self.n_clusters} to {actual_clusters} (insufficient VMs)")
            self.kmeans = KMeans(n_clusters=actual_clusters, random_state=42, n_init=10)
        else:
            actual_clusters = self.n_clusters
            print(f"   🎯 Using {actual_clusters} clusters for {len(vm_metrics)} VMs")
        
        # Prepare data
        print("   📈 Preparing VM metrics data...")
        X = self.prepare_data(vm_metrics)
        print(f"   📊 Extracted {X.shape[1]} features from VM metrics")
        
        # Scale features
        print("   🔧 Scaling features for clustering...")
        X_scaled = self.scaler.fit_transform(X)
        
        # Perform clustering
        print(f"   🧬 Performing K-means clustering with k={actual_clusters}...")
        cluster_labels = self.kmeans.fit_predict(X_scaled)
        self.cluster_labels = cluster_labels
        self.cluster_centers = self.kmeans.cluster_centers_
        
        # Calculate silhouette score for cluster quality
        print("   📈 Calculating cluster quality metrics...")
        silhouette_avg = silhouette_score(X_scaled, cluster_labels)
        print(f"   📊 Silhouette Score: {silhouette_avg:.3f}")
        
        # Analyze clusters
        print("   📊 Analyzing cluster characteristics...")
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
                network_avg = np.mean([vm['network_usage'] for vm in cluster_vms])
                io_avg = np.mean([vm['io_load'] for vm in cluster_vms])
                
                analysis[f'cluster_{cluster_id}'] = {
                    'name': self.cluster_names[cluster_id],
                    'vm_count': len(cluster_vms),
                    'avg_cpu': round(cpu_avg, 2),
                    'avg_memory': round(memory_avg, 2),
                    'avg_network': round(network_avg, 2),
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
                avg_network = np.mean([vm['network_usage'] for vm in cluster_vms])
                cluster_stats[cluster_id] = {
                    'avg_cpu': avg_cpu,
                    'avg_memory': avg_memory,
                    'avg_network': avg_network,
                    'vms': cluster_vms
                }
        
        # Find overloaded cluster (highest average CPU + memory + network)
        overloaded_cluster = max(cluster_stats.keys(), 
                               key=lambda x: cluster_stats[x]['avg_cpu'] + cluster_stats[x]['avg_memory'] + cluster_stats[x]['avg_network'])
        
        # Find underutilized cluster (lowest average CPU + memory + network)
        underutilized_cluster = min(cluster_stats.keys(),
                                  key=lambda x: cluster_stats[x]['avg_cpu'] + cluster_stats[x]['avg_memory'] + cluster_stats[x]['avg_network'])
        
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
        
        # Note: Individual VM suggestions are now handled by NSGA-II multi-objective optimization
        # K-Means only provides clustering for the enhanced system
        print(f"🤖 AI Debug: Total suggestions generated: {len(suggestions)} (cluster-based: {len(suggestions)}, individual: 0 - handled by NSGA-II)")
        
        return suggestions
    
    def generate_migration_plan(self, vm_metrics: List[Dict], ai_results: Dict) -> List[Dict]:
        """Generate a simplified migration plan (enhanced optimizer handles detailed planning)"""
        migration_plan = []
        
        # Use provided AI results instead of re-running clustering
        migration_suggestions = ai_results.get('migration_suggestions', [])
        
        # Simplified migration planning - detailed planning is handled by enhanced optimizer
        for suggestion in migration_suggestions:
            vm_id = suggestion['vm_id']
            vm_data = next((vm for vm in vm_metrics if vm['vm_id'] == vm_id), None)
            
            if vm_data:
                migration_plan.append({
                    'vm_id': vm_id,
                    'from_region': vm_data['region'],
                    'to_region': suggestion.get('to_region', vm_data['region']),
                    'reason': suggestion['reason'],
                    'priority': suggestion['priority'],
                    'current_cpu': vm_data['cpu_usage'],
                    'current_memory': vm_data['memory_usage'],
                    'timestamp': datetime.now().isoformat()
                })
        
        # Sort by priority
        migration_plan.sort(key=lambda x: {'high': 3, 'medium': 2, 'low': 1}.get(x['priority'], 1), reverse=True)
        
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
    


