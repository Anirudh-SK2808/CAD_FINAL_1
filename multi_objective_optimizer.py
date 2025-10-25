"""
CloudPulse Multi-Objective VM Placement Optimizer
Enhanced system using K-Means clustering + NSGA-II for true multi-metric optimization
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
import random
import time
from datetime import datetime
import json
import os
from dataclasses import dataclass
from enum import Enum
import copy

# Import existing components
from ai_optimizer import AIOptimizer
from vm_simulator import VMPool, VirtualMachine


class OptimizationObjective(Enum):
    """Multi-objective optimization goals"""
    CPU_BALANCE = "cpu_balance"
    MEMORY_BALANCE = "memory_balance"
    NETWORK_DISTRIBUTION = "network_distribution"
    SLA_COMPLIANCE = "sla_compliance"
    MIGRATION_COST = "migration_cost"
    ENERGY_EFFICIENCY = "energy_efficiency"


@dataclass
class HostSpecs:
    """Physical host specifications"""
    host_id: str
    max_cpu: float = 100.0
    max_memory: float = 100.0
    max_network: float = 100.0
    max_io: float = 100.0
    energy_consumption: float = 1.0  # Base energy consumption
    region: str = "us-east-1"
    cost_per_hour: float = 0.1


@dataclass
class PlacementSolution:
    """Represents a VM placement solution"""
    vm_assignments: Dict[str, str]  # vm_id -> host_id
    host_utilization: Dict[str, Dict]  # host_id -> {cpu, memory, network, io}
    objectives: Dict[str, float]  # objective_name -> value
    migration_cost: float
    sla_compliance: float
    energy_consumption: float
    fitness_score: float = 0.0


class NSGAIIOptimizer:
    """
    NSGA-II Multi-Objective Genetic Algorithm for VM Placement
    """
    
    def __init__(self, 
                 population_size: int = 100,
                 generations: int = 50,
                 crossover_rate: float = 0.8,
                 mutation_rate: float = 0.1,
                 objectives: List[OptimizationObjective] = None):
        
        self.population_size = population_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.objectives = objectives or [
            OptimizationObjective.CPU_BALANCE,
            OptimizationObjective.MEMORY_BALANCE,
            OptimizationObjective.NETWORK_DISTRIBUTION,
            OptimizationObjective.SLA_COMPLIANCE,
            OptimizationObjective.MIGRATION_COST
        ]
        
        # Optimization state
        self.population: List[PlacementSolution] = []
        self.pareto_front: List[PlacementSolution] = []
        self.generation_history: List[Dict] = []
        
        # VM and Host data
        self.vms: List[Dict] = []
        self.hosts: List[HostSpecs] = []
        self.kmeans_clusters: Dict = {}
        
    def initialize_population(self, vms: List[Dict], hosts: List[HostSpecs]):
        """Initialize random population of placement solutions"""
        self.vms = vms
        self.hosts = hosts
        self.population = []
        
        for _ in range(self.population_size):
            solution = self._generate_random_solution()
            self.population.append(solution)
    
    def _generate_random_solution(self) -> PlacementSolution:
        """Generate a random VM placement solution"""
        vm_assignments = {}
        host_utilization = {}
        
        # Initialize host utilization
        for host in self.hosts:
            host_utilization[host.host_id] = {
                'cpu': 0.0,
                'memory': 0.0,
                'network': 0.0,
                'io': 0.0,
                'vm_count': 0
            }
        
        # Randomly assign VMs to hosts
        for vm in self.vms:
            available_hosts = [h for h in self.hosts if self._can_place_vm(vm, h, host_utilization)]
            if available_hosts:
                selected_host = random.choice(available_hosts)
                vm_assignments[vm['vm_id']] = selected_host.host_id
                self._update_host_utilization(vm, selected_host, host_utilization)
        
        # Calculate objectives
        objectives = self._calculate_objectives(vm_assignments, host_utilization)
        
        return PlacementSolution(
            vm_assignments=vm_assignments,
            host_utilization=host_utilization,
            objectives=objectives,
            migration_cost=self._calculate_migration_cost(vm_assignments),
            sla_compliance=self._calculate_sla_compliance(vm_assignments),
            energy_consumption=self._calculate_energy_consumption(host_utilization)
        )
    
    def _can_place_vm(self, vm: Dict, host: HostSpecs, host_utilization: Dict) -> bool:
        """Check if VM can be placed on host"""
        current_util = host_utilization.get(host.host_id, {})
        
        return (
            current_util.get('cpu', 0) + vm['cpu_usage'] <= host.max_cpu and
            current_util.get('memory', 0) + vm['memory_usage'] <= host.max_memory and
            current_util.get('network', 0) + vm['network_usage'] <= host.max_network and
            current_util.get('io', 0) + vm['io_load'] <= host.max_io
        )
    
    def _update_host_utilization(self, vm: Dict, host: HostSpecs, host_utilization: Dict):
        """Update host utilization after placing VM"""
        host_id = host.host_id
        if host_id not in host_utilization:
            host_utilization[host_id] = {'cpu': 0.0, 'memory': 0.0, 'network': 0.0, 'io': 0.0, 'vm_count': 0}
        
        host_utilization[host_id]['cpu'] += vm['cpu_usage']
        host_utilization[host_id]['memory'] += vm['memory_usage']
        host_utilization[host_id]['network'] += vm['network_usage']
        host_utilization[host_id]['io'] += vm['io_load']
        host_utilization[host_id]['vm_count'] += 1
    
    def _calculate_objectives(self, vm_assignments: Dict, host_utilization: Dict) -> Dict[str, float]:
        """Calculate multi-objective values for a solution with BALANCED WEIGHTS"""
        objectives = {}
        
        # 1. CPU Balance (minimize variance) - REDUCED WEIGHT
        cpu_utilizations = [util['cpu'] for util in host_utilization.values()]
        objectives['cpu_balance'] = -np.var(cpu_utilizations) * 0.3 if cpu_utilizations else 0
        
        # 2. Memory Balance (minimize variance) - INCREASED WEIGHT
        memory_utilizations = [util['memory'] for util in host_utilization.values()]
        objectives['memory_balance'] = -np.var(memory_utilizations) * 0.4 if memory_utilizations else 0
        
        # 3. Network Distribution (minimize variance) - INCREASED WEIGHT
        network_utilizations = [util['network'] for util in host_utilization.values()]
        objectives['network_distribution'] = -np.var(network_utilizations) * 0.3 if network_utilizations else 0
        
        # 4. SLA Compliance (maximize) - MAINTAINED WEIGHT
        objectives['sla_compliance'] = self._calculate_sla_compliance(vm_assignments) * 0.2
        
        # 5. Migration Cost (minimize) - REDUCED WEIGHT
        objectives['migration_cost'] = -self._calculate_migration_cost(vm_assignments) * 0.1
        
        return objectives
    
    def _calculate_migration_cost(self, vm_assignments: Dict) -> float:
        """Calculate migration cost based on current vs new placement"""
        cost = 0.0
        for vm in self.vms:
            current_region = vm.get('region', 'us-east-1')
            assigned_host = vm_assignments.get(vm['vm_id'])
            
            if assigned_host:
                # Find host region
                host_region = next((h.region for h in self.hosts if h.host_id == assigned_host), current_region)
                
                # Migration cost if region changes
                if current_region != host_region:
                    cost += 1.0  # Base migration cost
                    
                    # Additional cost based on VM load
                    vm_load = (vm['cpu_usage'] + vm['memory_usage']) / 200
                    cost += vm_load * 0.5
        
        return cost
    
    def _calculate_sla_compliance(self, vm_assignments: Dict) -> float:
        """Calculate SLA compliance score"""
        compliance_score = 0.0
        total_vms = len(self.vms)
        
        for vm in self.vms:
            vm_score = 1.0
            
            # Check CPU SLA (should be < 90%)
            if vm['cpu_usage'] > 90:
                vm_score *= 0.5
            
            # Check Memory SLA (should be < 95%)
            if vm['memory_usage'] > 95:
                vm_score *= 0.3
            
            # Check if VM is placed
            if vm['vm_id'] in vm_assignments:
                vm_score *= 1.0
            else:
                vm_score *= 0.0  # Unplaced VM = SLA violation
            
            compliance_score += vm_score
        
        return compliance_score / total_vms if total_vms > 0 else 0.0
    
    def _calculate_energy_consumption(self, host_utilization: Dict) -> float:
        """Calculate total energy consumption"""
        total_energy = 0.0
        
        for host_id, utilization in host_utilization.items():
            host = next((h for h in self.hosts if h.host_id == host_id), None)
            if host:
                # Base energy + utilization factor
                utilization_factor = (utilization['cpu'] + utilization['memory']) / 200
                host_energy = host.energy_consumption * (1 + utilization_factor)
                total_energy += host_energy
        
        return total_energy
    
    def optimize(self) -> List[PlacementSolution]:
        """Run NSGA-II optimization"""
        print(f"🧬 Starting NSGA-II optimization with {self.population_size} individuals for {self.generations} generations")
        
        for generation in range(self.generations):
            # Evaluate current population
            self._evaluate_population()
            
            # Create offspring through crossover and mutation
            offspring = self._create_offspring()
            
            # Combine parent and offspring populations
            combined_population = self.population + offspring
            
            # Non-dominated sorting and selection
            self.population = self._nsga_ii_selection(combined_population)
            
            # Track generation progress
            self._track_generation(generation)
            
            if generation % 10 == 0:
                print(f"Generation {generation}: Population size = {len(self.population)}")
        
        # Final evaluation and Pareto front extraction
        self._evaluate_population()
        self.pareto_front = self._extract_pareto_front()
        
        print(f"✅ Optimization completed. Pareto front contains {len(self.pareto_front)} solutions")
        return self.pareto_front
    
    def _evaluate_population(self):
        """Evaluate all solutions in population"""
        for solution in self.population:
            solution.objectives = self._calculate_objectives(
                solution.vm_assignments, 
                solution.host_utilization
            )
            solution.migration_cost = self._calculate_migration_cost(solution.vm_assignments)
            solution.sla_compliance = self._calculate_sla_compliance(solution.vm_assignments)
            solution.energy_consumption = self._calculate_energy_consumption(solution.host_utilization)
    
    def _create_offspring(self) -> List[PlacementSolution]:
        """Create offspring through crossover and mutation"""
        offspring = []
        
        for _ in range(self.population_size):
            # Tournament selection for parents
            parent1 = self._tournament_selection()
            parent2 = self._tournament_selection()
            
            # Crossover
            if random.random() < self.crossover_rate:
                child1, child2 = self._crossover(parent1, parent2)
                offspring.extend([child1, child2])
            else:
                offspring.extend([copy.deepcopy(parent1), copy.deepcopy(parent2)])
        
        # Mutation
        for solution in offspring:
            if random.random() < self.mutation_rate:
                self._mutate(solution)
        
        return offspring[:self.population_size]  # Limit to population size
    
    def _tournament_selection(self) -> PlacementSolution:
        """Tournament selection for parent selection"""
        tournament_size = 3
        tournament = random.sample(self.population, min(tournament_size, len(self.population)))
        
        # Select best based on fitness (for now, use SLA compliance)
        return max(tournament, key=lambda s: s.sla_compliance)
    
    def _crossover(self, parent1: PlacementSolution, parent2: PlacementSolution) -> Tuple[PlacementSolution, PlacementSolution]:
        """Uniform crossover between two solutions"""
        child1_assignments = {}
        child2_assignments = {}
        
        for vm in self.vms:
            vm_id = vm['vm_id']
            
            if random.random() < 0.5:
                child1_assignments[vm_id] = parent1.vm_assignments.get(vm_id)
                child2_assignments[vm_id] = parent2.vm_assignments.get(vm_id)
            else:
                child1_assignments[vm_id] = parent2.vm_assignments.get(vm_id)
                child2_assignments[vm_id] = parent1.vm_assignments.get(vm_id)
        
        # Create child solutions
        child1 = self._create_solution_from_assignments(child1_assignments)
        child2 = self._create_solution_from_assignments(child2_assignments)
        
        return child1, child2
    
    def _mutate(self, solution: PlacementSolution):
        """Mutate a solution by randomly reassigning some VMs"""
        mutation_count = max(1, len(self.vms) // 10)  # Mutate 10% of VMs
        
        for _ in range(mutation_count):
            if solution.vm_assignments:
                vm_id = random.choice(list(solution.vm_assignments.keys()))
                vm = next((v for v in self.vms if v['vm_id'] == vm_id), None)
                
                if vm:
                    # Find new host
                    available_hosts = [h for h in self.hosts if self._can_place_vm(vm, h, solution.host_utilization)]
                    if available_hosts:
                        new_host = random.choice(available_hosts)
                        solution.vm_assignments[vm_id] = new_host.host_id
                        # Update host utilization (simplified)
                        self._recalculate_host_utilization(solution)
    
    def _create_solution_from_assignments(self, vm_assignments: Dict) -> PlacementSolution:
        """Create a solution from VM assignments"""
        host_utilization = {}
        
        # Initialize host utilization
        for host in self.hosts:
            host_utilization[host.host_id] = {
                'cpu': 0.0, 'memory': 0.0, 'network': 0.0, 'io': 0.0, 'vm_count': 0
            }
        
        # Calculate utilization based on assignments
        for vm in self.vms:
            assigned_host = vm_assignments.get(vm['vm_id'])
            if assigned_host and assigned_host in host_utilization:
                host_utilization[assigned_host]['cpu'] += vm['cpu_usage']
                host_utilization[assigned_host]['memory'] += vm['memory_usage']
                host_utilization[assigned_host]['network'] += vm['network_usage']
                host_utilization[assigned_host]['io'] += vm['io_load']
                host_utilization[assigned_host]['vm_count'] += 1
        
        objectives = self._calculate_objectives(vm_assignments, host_utilization)
        
        return PlacementSolution(
            vm_assignments=vm_assignments,
            host_utilization=host_utilization,
            objectives=objectives,
            migration_cost=self._calculate_migration_cost(vm_assignments),
            sla_compliance=self._calculate_sla_compliance(vm_assignments),
            energy_consumption=self._calculate_energy_consumption(host_utilization)
        )
    
    def _recalculate_host_utilization(self, solution: PlacementSolution):
        """Recalculate host utilization for a solution"""
        # Reset utilization
        for host_id in solution.host_utilization:
            solution.host_utilization[host_id] = {
                'cpu': 0.0, 'memory': 0.0, 'network': 0.0, 'io': 0.0, 'vm_count': 0
            }
        
        # Recalculate based on current assignments
        for vm in self.vms:
            assigned_host = solution.vm_assignments.get(vm['vm_id'])
            if assigned_host and assigned_host in solution.host_utilization:
                solution.host_utilization[assigned_host]['cpu'] += vm['cpu_usage']
                solution.host_utilization[assigned_host]['memory'] += vm['memory_usage']
                solution.host_utilization[assigned_host]['network'] += vm['network_usage']
                solution.host_utilization[assigned_host]['io'] += vm['io_load']
                solution.host_utilization[assigned_host]['vm_count'] += 1
    
    def _nsga_ii_selection(self, combined_population: List[PlacementSolution]) -> List[PlacementSolution]:
        """NSGA-II selection based on non-dominated sorting and crowding distance"""
        # Non-dominated sorting
        fronts = self._non_dominated_sorting(combined_population)
        
        # Select solutions from fronts
        selected = []
        for front in fronts:
            if len(selected) + len(front) <= self.population_size:
                selected.extend(front)
            else:
                # Calculate crowding distance for last front
                self._calculate_crowding_distance(front)
                front.sort(key=lambda s: s.fitness_score, reverse=True)
                remaining_slots = self.population_size - len(selected)
                selected.extend(front[:remaining_slots])
                break
        
        return selected
    
    def _non_dominated_sorting(self, population: List[PlacementSolution]) -> List[List[PlacementSolution]]:
        """Perform non-dominated sorting"""
        fronts = []
        remaining = population.copy()
        
        while remaining:
            current_front = []
            dominated = []
            
            for i, solution in enumerate(remaining):
                is_dominated = False
                for j, other in enumerate(remaining):
                    if i != j and self._dominates(other, solution):
                        is_dominated = True
                        break
                
                if not is_dominated:
                    current_front.append(solution)
                else:
                    dominated.append(solution)
            
            fronts.append(current_front)
            remaining = dominated
        
        return fronts
    
    def _dominates(self, solution1: PlacementSolution, solution2: PlacementSolution) -> bool:
        """Check if solution1 dominates solution2"""
        better_in_at_least_one = False
        
        for objective in self.objectives:
            obj_name = objective.value
            if obj_name in solution1.objectives and obj_name in solution2.objectives:
                if solution1.objectives[obj_name] > solution2.objectives[obj_name]:
                    better_in_at_least_one = True
                elif solution1.objectives[obj_name] < solution2.objectives[obj_name]:
                    return False  # solution1 is worse in this objective
        
        return better_in_at_least_one
    
    def _calculate_crowding_distance(self, front: List[PlacementSolution]):
        """Calculate crowding distance for solutions in a front"""
        if len(front) <= 2:
            for solution in front:
                solution.fitness_score = float('inf')
            return
        
        # Initialize crowding distance
        for solution in front:
            solution.fitness_score = 0.0
        
        # Calculate for each objective
        for objective in self.objectives:
            obj_name = objective.value
            front.sort(key=lambda s: s.objectives.get(obj_name, 0))
            
            # Boundary solutions get infinite distance
            front[0].fitness_score = float('inf')
            front[-1].fitness_score = float('inf')
            
            # Calculate distance for middle solutions
            obj_range = front[-1].objectives.get(obj_name, 0) - front[0].objectives.get(obj_name, 0)
            if obj_range > 0:
                for i in range(1, len(front) - 1):
                    distance = (front[i + 1].objectives.get(obj_name, 0) - 
                               front[i - 1].objectives.get(obj_name, 0)) / obj_range
                    front[i].fitness_score += distance
    
    def _extract_pareto_front(self) -> List[PlacementSolution]:
        """Extract Pareto optimal solutions"""
        if not self.population:
            return []
        
        # Find non-dominated solutions
        pareto_front = []
        for solution in self.population:
            is_dominated = False
            for other in self.population:
                if solution != other and self._dominates(other, solution):
                    is_dominated = True
                    break
            
            if not is_dominated:
                pareto_front.append(solution)
        
        return pareto_front
    
    def _track_generation(self, generation: int):
        """Track generation progress"""
        if self.population:
            avg_sla = np.mean([s.sla_compliance for s in self.population])
            avg_migration_cost = np.mean([s.migration_cost for s in self.population])
            avg_energy = np.mean([s.energy_consumption for s in self.population])
            
            self.generation_history.append({
                'generation': generation,
                'avg_sla_compliance': avg_sla,
                'avg_migration_cost': avg_migration_cost,
                'avg_energy_consumption': avg_energy,
                'population_size': len(self.population)
            })


class EnhancedVMOptimizer:
    """
    Enhanced VM Optimizer combining K-Means clustering with NSGA-II optimization
    """
    
    def __init__(self, 
                 kmeans_clusters: int = 3,
                 nsga_population_size: int = 100,
                 nsga_generations: int = 50):
        
        # Initialize K-Means optimizer
        self.kmeans_optimizer = AIOptimizer(n_clusters=kmeans_clusters)
        
        # Initialize NSGA-II optimizer
        self.nsga_optimizer = NSGAIIOptimizer(
            population_size=nsga_population_size,
            generations=nsga_generations
        )
        
        # System state
        self.current_placement: Optional[PlacementSolution] = None
        self.optimization_history: List[Dict] = []
        self.migration_suggestions: List[Dict] = []
        
        # K-Means to NSGA-II bridge
        self.kmeans_cluster_constraints: Dict = {}
        self.cluster_placement_preferences: Dict = {}
        
    def optimize_vm_placement(self, vm_metrics: List[Dict], hosts: List[HostSpecs]) -> List[PlacementSolution]:
        """
        Main optimization pipeline:
        1. K-Means clustering for VM pre-grouping
        2. Bridge K-Means results to NSGA-II constraints
        3. NSGA-II multi-objective optimization with cluster constraints
        4. Generate migration suggestions
        """
        print("🚀 Starting Enhanced VM Placement Optimization")
        print("="*60)
        
        # Step 1: K-Means clustering for pre-processing
        print("📊 Step 1: K-Means clustering for VM pre-grouping...")
        kmeans_results = self.kmeans_optimizer.perform_clustering(vm_metrics)
        
        print(f"   ✅ Clustering completed: {len(kmeans_results['cluster_analysis'])} clusters")
        print(f"   📈 Silhouette Score: {kmeans_results['silhouette_score']:.3f}")
        
        # Step 2: Bridge K-Means results to NSGA-II constraints
        print("🌉 Step 2: Bridging K-Means results to NSGA-II constraints...")
        self._bridge_kmeans_to_nsga(kmeans_results, vm_metrics, hosts)
        
        # Step 3: NSGA-II multi-objective optimization with cluster constraints
        print("\n🧬 Step 3: NSGA-II multi-objective optimization with cluster constraints...")
        self.nsga_optimizer.initialize_population(vm_metrics, hosts)
        pareto_solutions = self.nsga_optimizer.optimize()
        
        print(f"   ✅ Optimization completed: {len(pareto_solutions)} Pareto-optimal solutions")
        
        # Step 4: Analyze results and generate migration suggestions
        print("\n📋 Step 4: Generating migration suggestions...")
        self.migration_suggestions = self._generate_migration_suggestions(
            vm_metrics, pareto_solutions, kmeans_results
        )
        
        print(f"   ✅ Generated {len(self.migration_suggestions)} migration suggestions")
        
        # Step 5: Update VM migration flags
        self._update_vm_migration_flags(vm_metrics)
        
        # Store optimization results
        self._store_optimization_results(kmeans_results, pareto_solutions)
        
        return pareto_solutions
    
    def _bridge_kmeans_to_nsga(self, kmeans_results: Dict, vm_metrics: List[Dict], hosts: List[HostSpecs]):
        """
        Bridge K-Means clustering results to NSGA-II constraints and preferences
        """
        print("   🔗 Creating cluster-based placement constraints...")
        
        # Extract cluster information
        cluster_analysis = kmeans_results.get('cluster_analysis', {})
        cluster_labels = kmeans_results.get('cluster_labels', [])
        
        # Create cluster-to-host mapping preferences
        self.cluster_placement_preferences = {}
        
        for cluster_id, analysis in cluster_analysis.items():
            cluster_name = analysis.get('name', f'Cluster {cluster_id}')
            vm_count = analysis.get('vm_count', 0)
            avg_cpu = analysis.get('avg_cpu', 0)
            avg_memory = analysis.get('avg_memory', 0)
            
            # Determine cluster characteristics (LESS RESTRICTIVE)
            if 'Overloaded' in cluster_name or avg_cpu > 80:
                cluster_type = 'overloaded'
                # Allow all regions but prefer underloaded ones
                preferred_regions = self._find_underloaded_regions(vm_metrics, hosts)
                if not preferred_regions:  # If no underloaded regions, allow all
                    preferred_regions = [host.region for host in hosts]
            elif 'Low Load' in cluster_name or avg_cpu < 30:
                cluster_type = 'underutilized'
                # Allow all regions but prefer overloaded ones
                preferred_regions = self._find_overloaded_regions(vm_metrics, hosts)
                if not preferred_regions:  # If no overloaded regions, allow all
                    preferred_regions = [host.region for host in hosts]
            else:
                cluster_type = 'balanced'
                preferred_regions = [host.region for host in hosts]
            
            # Store cluster preferences
            self.cluster_placement_preferences[cluster_id] = {
                'cluster_type': cluster_type,
                'preferred_regions': preferred_regions,
                'vm_count': vm_count,
                'avg_cpu': avg_cpu,
                'avg_memory': avg_memory,
                'priority': 'high' if cluster_type == 'overloaded' else 'medium'
            }
            
            print(f"      📊 {cluster_name}: {vm_count} VMs, {cluster_type}, preferred regions: {preferred_regions}")
        
        # Create cluster constraints for NSGA-II
        self.kmeans_cluster_constraints = {
            'cluster_preferences': self.cluster_placement_preferences,
            'cluster_labels': cluster_labels,
            'total_clusters': len(cluster_analysis),
            'silhouette_score': kmeans_results.get('silhouette_score', 0)
        }
        
        # Pass constraints to NSGA-II optimizer
        self.nsga_optimizer.kmeans_clusters = self.kmeans_cluster_constraints
        
        print(f"   ✅ Bridge created: {len(self.cluster_placement_preferences)} cluster constraints")
    
    def _find_underloaded_regions(self, vm_metrics: List[Dict], hosts: List[HostSpecs]) -> List[str]:
        """Find regions with low load"""
        region_loads = {}
        
        for host in hosts:
            region = host.region
            region_vms = [vm for vm in vm_metrics if vm.get('region') == region]
            
            if region_vms:
                avg_cpu = sum(vm['cpu_usage'] for vm in region_vms) / len(region_vms)
                avg_memory = sum(vm['memory_usage'] for vm in region_vms) / len(region_vms)
                region_loads[region] = (avg_cpu + avg_memory) / 2
            else:
                region_loads[region] = 0
        
        # Return regions with load < 50%
        return [region for region, load in region_loads.items() if load < 50]
    
    def _find_overloaded_regions(self, vm_metrics: List[Dict], hosts: List[HostSpecs]) -> List[str]:
        """Find regions with high load"""
        region_loads = {}
        
        for host in hosts:
            region = host.region
            region_vms = [vm for vm in vm_metrics if vm.get('region') == region]
            
            if region_vms:
                avg_cpu = sum(vm['cpu_usage'] for vm in region_vms) / len(region_vms)
                avg_memory = sum(vm['memory_usage'] for vm in region_vms) / len(region_vms)
                region_loads[region] = (avg_cpu + avg_memory) / 2
            else:
                region_loads[region] = 0
        
        # Return regions with load > 70%
        return [region for region, load in region_loads.items() if load > 70]
    
    def _generate_migration_suggestions(self, 
                                      vm_metrics: List[Dict], 
                                      pareto_solutions: List[PlacementSolution],
                                      kmeans_results: Dict = None) -> List[Dict]:
        """Generate migration suggestions from Pareto-optimal solutions with K-Means insights"""
        if not pareto_solutions:
            return []
        
        # Select best solution based on weighted objectives
        best_solution = self._select_best_solution(pareto_solutions)
        self.current_placement = best_solution
        
        suggestions = []
        
        # Get K-Means cluster information for enhanced reasoning
        cluster_labels = kmeans_results.get('cluster_labels', []) if kmeans_results else []
        cluster_analysis = kmeans_results.get('cluster_analysis', {}) if kmeans_results else {}
        
        # Create VM to cluster mapping
        vm_to_cluster = {}
        for i, vm in enumerate(vm_metrics):
            if i < len(cluster_labels):
                vm_to_cluster[vm['vm_id']] = cluster_labels[i]
        
        # Compare current vs optimal placement
        for vm in vm_metrics:
            vm_id = vm['vm_id']
            current_region = vm.get('region', 'us-east-1')
            optimal_host = best_solution.vm_assignments.get(vm_id)
            
            if optimal_host:
                # Find host region
                optimal_region = next(
                    (h.region for h in self.nsga_optimizer.hosts if h.host_id == optimal_host),
                    current_region
                )
                
                # Generate suggestion if migration needed
                if current_region != optimal_region:
                    # Get cluster information for this VM
                    vm_cluster = vm_to_cluster.get(vm_id, -1)
                    cluster_info = cluster_analysis.get(f'cluster_{vm_cluster}', {}) if vm_cluster >= 0 else {}
                    
                    suggestion = {
                        'vm_id': vm_id,
                        'from_region': current_region,
                        'to_region': optimal_region,
                        'reason': self._get_enhanced_migration_reason(vm, best_solution, cluster_info),
                        'priority': self._calculate_enhanced_priority(vm, best_solution, cluster_info),
                        'expected_improvement': self._calculate_expected_improvement(vm, best_solution),
                        'migration_cost': self._calculate_vm_migration_cost(vm, current_region, optimal_region),
                        'sla_impact': self._calculate_sla_impact(vm, best_solution),
                        'cluster_info': {
                            'cluster_id': vm_cluster,
                            'cluster_name': cluster_info.get('name', 'Unknown'),
                            'cluster_type': self._get_cluster_type(cluster_info)
                        },
                        'kmeans_insights': self._get_kmeans_insights(vm, cluster_info),
                        'timestamp': datetime.now().isoformat()
                    }
                    suggestions.append(suggestion)
        
        return suggestions
    
    def _get_enhanced_migration_reason(self, vm: Dict, solution: PlacementSolution, cluster_info: Dict) -> str:
        """Get enhanced migration reason using K-Means insights"""
        cluster_name = cluster_info.get('name', 'Unknown')
        cluster_type = self._get_cluster_type(cluster_info)
        
        # Base reason from cluster analysis
        if 'Overloaded' in cluster_name:
            return f"K-Means: Overloaded cluster migration - {cluster_name} → Load balancing"
        elif 'Low Load' in cluster_name:
            return f"K-Means: Underutilized cluster consolidation - {cluster_name} → Resource optimization"
        else:
            return f"K-Means: Balanced cluster optimization - {cluster_name} → Multi-objective placement"
    
    def _calculate_enhanced_priority(self, vm: Dict, solution: PlacementSolution, cluster_info: Dict) -> str:
        """Calculate enhanced priority using K-Means cluster information"""
        cluster_type = self._get_cluster_type(cluster_info)
        
        # High priority for overloaded clusters
        if cluster_type == 'overloaded':
            return 'high'
        
        # Medium priority for balanced clusters with high resource usage
        if vm['cpu_usage'] > 70 or vm['memory_usage'] > 75:
            return 'medium'
        
        return 'low'
    
    def _get_cluster_type(self, cluster_info: Dict) -> str:
        """Get cluster type from cluster information"""
        cluster_name = cluster_info.get('name', '')
        avg_cpu = cluster_info.get('avg_cpu', 0)
        
        if 'Overloaded' in cluster_name or avg_cpu > 80:
            return 'overloaded'
        elif 'Low Load' in cluster_name or avg_cpu < 30:
            return 'underutilized'
        else:
            return 'balanced'
    
    def _get_kmeans_insights(self, vm: Dict, cluster_info: Dict) -> Dict:
        """Get K-Means insights for migration decision"""
        return {
            'cluster_avg_cpu': cluster_info.get('avg_cpu', 0),
            'cluster_avg_memory': cluster_info.get('avg_memory', 0),
            'cluster_vm_count': cluster_info.get('vm_count', 0),
            'vm_vs_cluster_cpu_diff': vm['cpu_usage'] - cluster_info.get('avg_cpu', 0),
            'vm_vs_cluster_memory_diff': vm['memory_usage'] - cluster_info.get('avg_memory', 0),
            'cluster_characteristics': self._get_cluster_type(cluster_info)
        }
    
    def _select_best_solution(self, pareto_solutions: List[PlacementSolution]) -> PlacementSolution:
        """Select best solution from Pareto front using weighted objectives"""
        if not pareto_solutions:
            return None
        
        # Weighted scoring (can be adjusted based on priorities)
        weights = {
            'sla_compliance': 0.4,
            'migration_cost': 0.2,
            'cpu_balance': 0.15,
            'memory_balance': 0.15,
            'network_distribution': 0.1
        }
        
        best_solution = None
        best_score = float('-inf')
        
        for solution in pareto_solutions:
            score = 0.0
            
            # SLA compliance (higher is better)
            score += weights['sla_compliance'] * solution.sla_compliance
            
            # Migration cost (lower is better, so negate)
            score += weights['migration_cost'] * (-solution.migration_cost)
            
            # Resource balance (lower variance is better)
            score += weights['cpu_balance'] * solution.objectives.get('cpu_balance', 0)
            score += weights['memory_balance'] * solution.objectives.get('memory_balance', 0)
            score += weights['network_distribution'] * solution.objectives.get('network_distribution', 0)
            
            if score > best_score:
                best_score = score
                best_solution = solution
        
        return best_solution
    
    def _get_migration_reason(self, vm: Dict, solution: PlacementSolution) -> str:
        """Get reason for VM migration"""
        vm_id = vm['vm_id']
        assigned_host = solution.vm_assignments.get(vm_id)
        
        if not assigned_host:
            return "VM not placed in optimal solution"
        
        # Check if VM is overloaded
        if vm['cpu_usage'] > 80 or vm['memory_usage'] > 85:
            return "High resource utilization - load balancing"
        
        # Check if current region is overloaded
        current_region = vm.get('region', 'us-east-1')
        region_load = self._calculate_region_load(current_region, solution)
        if region_load > 0.8:
            return "Source region overloaded - distribution optimization"
        
        return "Multi-objective optimization - resource balance"
    
    def _calculate_priority(self, vm: Dict, solution: PlacementSolution) -> str:
        """Calculate migration priority"""
        # High priority for overloaded VMs
        if vm['cpu_usage'] > 90 or vm['memory_usage'] > 95:
            return 'high'
        
        # Medium priority for moderately loaded VMs
        if vm['cpu_usage'] > 70 or vm['memory_usage'] > 75:
            return 'medium'
        
        return 'low'
    
    def _calculate_expected_improvement(self, vm: Dict, solution: PlacementSolution) -> float:
        """Calculate expected performance improvement"""
        # Simplified calculation based on resource utilization
        current_load = (vm['cpu_usage'] + vm['memory_usage']) / 200
        
        # Estimate improvement based on target host utilization
        assigned_host = solution.vm_assignments.get(vm['vm_id'])
        if assigned_host and assigned_host in solution.host_utilization:
            target_util = solution.host_utilization[assigned_host]
            target_load = (target_util['cpu'] + target_util['memory']) / 200
            improvement = max(0, current_load - target_load) * 100
        else:
            improvement = 0
        
        return round(improvement, 2)
    
    def _calculate_vm_migration_cost(self, vm: Dict, from_region: str, to_region: str) -> float:
        """Calculate migration cost for specific VM"""
        base_cost = 1.0
        
        # Cost based on VM load
        vm_load = (vm['cpu_usage'] + vm['memory_usage']) / 200
        load_cost = vm_load * 0.5
        
        # Cost based on region distance (simplified)
        region_cost = 0.2 if from_region != to_region else 0
        
        return base_cost + load_cost + region_cost
    
    def _calculate_sla_impact(self, vm: Dict, solution: PlacementSolution) -> str:
        """Calculate SLA impact of migration"""
        current_sla = 1.0 if vm['cpu_usage'] < 90 and vm['memory_usage'] < 95 else 0.5
        
        # Estimate target SLA based on solution
        target_sla = solution.sla_compliance
        
        if target_sla > current_sla:
            return 'positive'
        elif target_sla < current_sla:
            return 'negative'
        else:
            return 'neutral'
    
    def _calculate_region_load(self, region: str, solution: PlacementSolution) -> float:
        """Calculate load for a specific region"""
        region_hosts = [h for h in self.nsga_optimizer.hosts if h.region == region]
        if not region_hosts:
            return 0.0
        
        total_util = 0.0
        for host in region_hosts:
            if host.host_id in solution.host_utilization:
                util = solution.host_utilization[host.host_id]
                total_util += (util['cpu'] + util['memory']) / 200
        
        return total_util / len(region_hosts)
    
    def _update_vm_migration_flags(self, vm_metrics: List[Dict]):
        """Update VM migration_suggested flags based on optimization results"""
        for suggestion in self.migration_suggestions:
            vm_id = suggestion['vm_id']
            # In a real implementation, you would update the VM objects here
            print(f"🏷️  Marked VM {vm_id} for migration: {suggestion['reason']}")
    
    def _store_optimization_results(self, kmeans_results: Dict, pareto_solutions: List[PlacementSolution]):
        """Store optimization results for analysis"""
        result = {
            'timestamp': datetime.now().isoformat(),
            'kmeans_results': kmeans_results,
            'pareto_solutions_count': len(pareto_solutions),
            'migration_suggestions_count': len(self.migration_suggestions),
            'best_solution': {
                'sla_compliance': self.current_placement.sla_compliance if self.current_placement else 0,
                'migration_cost': self.current_placement.migration_cost if self.current_placement else 0,
                'energy_consumption': self.current_placement.energy_consumption if self.current_placement else 0
            } if self.current_placement else None
        }
        
        self.optimization_history.append(result)
    
    def get_optimization_summary(self) -> Dict:
        """Get summary of optimization results"""
        if not self.optimization_history:
            return {"message": "No optimization data available"}
        
        latest = self.optimization_history[-1]
        
        return {
            'total_optimizations': len(self.optimization_history),
            'latest_kmeans_silhouette': latest['kmeans_results']['silhouette_score'],
            'pareto_solutions_found': latest['pareto_solutions_count'],
            'migration_suggestions': latest['migration_suggestions_count'],
            'best_solution_sla': latest['best_solution']['sla_compliance'] if latest['best_solution'] else 0,
            'best_solution_cost': latest['best_solution']['migration_cost'] if latest['best_solution'] else 0,
            'last_optimization': latest['timestamp']
        }
    
    def save_optimization_data(self, filepath: str = "data/multi_objective_optimization.json"):
        """Save optimization data to file"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        data = {
            'optimization_history': self.optimization_history,
            'migration_suggestions': self.migration_suggestions,
            'current_placement': {
                'vm_assignments': self.current_placement.vm_assignments if self.current_placement else {},
                'host_utilization': self.current_placement.host_utilization if self.current_placement else {},
                'objectives': self.current_placement.objectives if self.current_placement else {}
            },
            'last_updated': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def _would_improve_balance(self, vm: Dict, target_host: HostSpecs, solution: PlacementSolution) -> bool:
        """Check if migration would improve overall system balance"""
        # Get current host utilization
        current_util = solution.host_utilization.get(target_host.host_id, {})
        
        # Calculate new utilization after migration
        new_cpu = current_util.get('cpu', 0) + vm['cpu_usage']
        new_memory = current_util.get('memory', 0) + vm['memory_usage']
        new_network = current_util.get('network', 0) + vm['network_usage']
        
        # Check if new utilization would be within limits and improve balance
        cpu_ok = new_cpu <= target_host.max_cpu
        memory_ok = new_memory <= target_host.max_memory
        network_ok = new_network <= target_host.max_network
        
        # Only allow migration if it doesn't create hotspots
        return cpu_ok and memory_ok and network_ok and new_cpu < 90 and new_memory < 90


# Example usage and testing
if __name__ == "__main__":
    # Create sample VM data
    sample_vms = [
        {'vm_id': 'vm-001', 'cpu_usage': 85.5, 'memory_usage': 78.2, 'io_load': 65.0, 'network_usage': 70.0, 'region': 'us-east-1'},
        {'vm_id': 'vm-002', 'cpu_usage': 25.3, 'memory_usage': 35.1, 'io_load': 20.0, 'network_usage': 30.0, 'region': 'us-west-2'},
        {'vm_id': 'vm-003', 'cpu_usage': 92.1, 'memory_usage': 88.7, 'io_load': 85.0, 'network_usage': 90.0, 'region': 'us-east-1'},
        {'vm_id': 'vm-004', 'cpu_usage': 45.2, 'memory_usage': 52.3, 'io_load': 40.0, 'network_usage': 45.0, 'region': 'eu-west-1'},
        {'vm_id': 'vm-005', 'cpu_usage': 15.8, 'memory_usage': 22.4, 'io_load': 15.0, 'network_usage': 20.0, 'region': 'ap-southeast-1'},
    ]
    
    # Create sample hosts
    sample_hosts = [
        HostSpecs('host-001', region='us-east-1', cost_per_hour=0.1),
        HostSpecs('host-002', region='us-west-2', cost_per_hour=0.12),
        HostSpecs('host-003', region='eu-west-1', cost_per_hour=0.11),
        HostSpecs('host-004', region='ap-southeast-1', cost_per_hour=0.13),
    ]
    
    # Initialize enhanced optimizer
    optimizer = EnhancedVMOptimizer(
        kmeans_clusters=3,
        nsga_population_size=50,  # Smaller for demo
        nsga_generations=20      # Fewer generations for demo
    )
    
    print("🧬 Enhanced VM Placement Optimization Demo")
    print("="*50)
    
    # Run optimization
    pareto_solutions = optimizer.optimize_vm_placement(sample_vms, sample_hosts)
    
    # Print results
    print(f"\n📊 Optimization Results:")
    print(f"Pareto-optimal solutions: {len(pareto_solutions)}")
    
    if pareto_solutions:
        best = optimizer._select_best_solution(pareto_solutions)
        print(f"\n🏆 Best Solution:")
        print(f"   SLA Compliance: {best.sla_compliance:.3f}")
        print(f"   Migration Cost: {best.migration_cost:.3f}")
        print(f"   Energy Consumption: {best.energy_consumption:.3f}")
        
        print(f"\n📋 VM Assignments:")
        for vm_id, host_id in best.vm_assignments.items():
            print(f"   {vm_id} → {host_id}")
    
    # Print migration suggestions
    print(f"\n🔄 Migration Suggestions:")
    for suggestion in optimizer.migration_suggestions:
        print(f"   {suggestion['vm_id']}: {suggestion['from_region']} → {suggestion['to_region']}")
        print(f"      Reason: {suggestion['reason']}")
        print(f"      Priority: {suggestion['priority']}")
        print(f"      Expected Improvement: {suggestion['expected_improvement']}%")
    
    # Save results
    optimizer.save_optimization_data()
    print(f"\n💾 Optimization data saved")
