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
        """Generate a VM placement solution using K-means constraints"""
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
        
        # Use K-means constraints if available
        if self.kmeans_clusters and 'bridge_constraints' in self.kmeans_clusters:
            # Generate solution guided by K-means cluster preferences
            vm_assignments = self._generate_kmeans_guided_solution(host_utilization)
        else:
            # Fallback to random assignment
            vm_assignments = self._generate_random_assignments(host_utilization)
        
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
    
    def _generate_kmeans_guided_solution(self, host_utilization: Dict) -> Dict:
        """Generate VM placement solution guided by K-means cluster constraints"""
        print("      🧬 Generating K-means guided solution...")
        vm_assignments = {}
        bridge_constraints = self.kmeans_clusters.get('bridge_constraints', [])
        cluster_labels = self.kmeans_clusters.get('cluster_labels', [])
        
        print(f"         📊 Using {len(bridge_constraints)} bridge constraints for {len(self.vms)} VMs")
        
        # Create VM to cluster mapping
        vm_to_cluster = {}
        for i, vm in enumerate(self.vms):
            if i < len(cluster_labels):
                vm_to_cluster[vm['vm_id']] = cluster_labels[i]
        
        # Sort VMs by constraint priority (HIGH priority first)
        vms_by_priority = []
        for vm in self.vms:
            vm_id = vm['vm_id']
            cluster_id = vm_to_cluster.get(vm_id, 0)
            
            # Find constraint for this cluster
            cluster_constraint = None
            for constraint in bridge_constraints:
                if constraint['cluster_id'] == cluster_id:
                    cluster_constraint = constraint
                    break
            
            priority_score = 0
            if cluster_constraint:
                if cluster_constraint['priority'] == 'HIGH':
                    priority_score = 3
                elif cluster_constraint['priority'] == 'MEDIUM':
                    priority_score = 2
                else:
                    priority_score = 1
                priority_score *= cluster_constraint.get('constraint_weight', 1.0)
            
            vms_by_priority.append((vm, priority_score, cluster_constraint))
        
        # Sort by priority (highest first)
        vms_by_priority.sort(key=lambda x: x[1], reverse=True)
        print(f"         📋 Sorted {len(vms_by_priority)} VMs by priority")
        
        # Assign VMs based on priority and constraints
        constraint_guided = 0
        random_fallback = 0
        for vm, priority_score, cluster_constraint in vms_by_priority:
            vm_id = vm['vm_id']
            
            if cluster_constraint:
                # Use constraint-guided placement
                selected_host = self._select_host_with_constraints(vm, cluster_constraint, host_utilization)
                if selected_host:
                    constraint_guided += 1
            else:
                # Fallback to random assignment
                available_hosts = [h for h in self.hosts if self._can_place_vm(vm, h, host_utilization)]
                selected_host = random.choice(available_hosts) if available_hosts else None
                if selected_host:
                    random_fallback += 1
            
            if selected_host:
                vm_assignments[vm_id] = selected_host.host_id
                self._update_host_utilization(vm, selected_host, host_utilization)
        
        print(f"         ✅ Assigned {constraint_guided} VMs with constraints, {random_fallback} with random fallback")
        
        return vm_assignments
    
    def _select_host_with_constraints(self, vm: Dict, constraint: Dict, host_utilization: Dict):
        """Select host for VM based on cluster constraints with ENHANCED fallback logic"""
        preferred_region = constraint['preferred_region']
        allowed_regions = constraint.get('allowed_regions', [])
        forbidden_regions = constraint.get('forbidden_regions', [])
        migration_strategy = constraint.get('migration_strategy', 'MAINTAIN')
        
        # Debug logging for constraint application
        print(f"            🔍 VM {vm['vm_id']}: {constraint['cluster_name']} → {preferred_region} ({migration_strategy})")
        print(f"            📊 Available regions: {[h.region for h in self.hosts]}")
        print(f"            📊 Preferred: {preferred_region}, Allowed: {allowed_regions}, Forbidden: {forbidden_regions}")
        
        # ENHANCED: Multi-tier host selection with better fallbacks
        candidate_hosts = []
        
        # Tier 1: Preferred region hosts
        preferred_hosts = [h for h in self.hosts if h.region == preferred_region]
        print(f"            🎯 Preferred region hosts: {len(preferred_hosts)}")
        for host in preferred_hosts:
            can_place = self._can_place_vm(vm, host, host_utilization)
            print(f"            🔍 Host {host.host_id} ({host.region}): can_place={can_place}")
            if can_place:
                candidate_hosts.append((host, 3.0))  # High preference score
        
        # Tier 2: Allowed regions (if preferred didn't work)
        if not candidate_hosts:
            print(f"            🔄 No preferred hosts available, trying allowed regions...")
            for region in allowed_regions:
                if region != preferred_region:
                    region_hosts = [h for h in self.hosts if h.region == region]
                    print(f"            🎯 Allowed region {region} hosts: {len(region_hosts)}")
                    for host in region_hosts:
                        can_place = self._can_place_vm(vm, host, host_utilization)
                        if can_place:
                            candidate_hosts.append((host, 2.0))  # Medium preference score
        
        # Tier 3: Any available hosts (avoiding forbidden regions)
        if not candidate_hosts:
            print(f"            🔄 No allowed hosts available, trying any available hosts...")
            for host in self.hosts:
                if (host.region not in forbidden_regions and 
                    self._can_place_vm(vm, host, host_utilization)):
                    candidate_hosts.append((host, 1.0))  # Low preference score
        
        # Tier 4: EMERGENCY FALLBACK - any host with capacity (ignore constraints)
        if not candidate_hosts:
            print(f"            🚨 EMERGENCY FALLBACK: Ignoring all constraints, finding any available host...")
            for host in self.hosts:
                if self._can_place_vm(vm, host, host_utilization):
                    candidate_hosts.append((host, 0.5))  # Emergency score
        
        print(f"            📊 Found {len(candidate_hosts)} candidate hosts")
        if not candidate_hosts:
            print(f"            ❌ CRITICAL: No suitable hosts found for VM {vm['vm_id']} - this should not happen!")
            return None
        
        # ENHANCED: Select host based on migration strategy with better logic
        if migration_strategy == 'DISTRIBUTE':
            # For distribution, prefer hosts with lower utilization
            candidate_hosts.sort(key=lambda x: self._get_host_utilization(x[0], host_utilization))
        elif migration_strategy == 'CONSOLIDATE':
            # For consolidation, prefer hosts with higher utilization (to fill them up)
            candidate_hosts.sort(key=lambda x: -self._get_host_utilization(x[0], host_utilization))
        else:  # MAINTAIN
            # For maintenance, use preference scores
            candidate_hosts.sort(key=lambda x: x[1], reverse=True)
        
        # ENHANCED: Weighted random selection with better distribution
        total_weight = sum(score for _, score in candidate_hosts)
        if total_weight > 0:
            # Use weighted selection but with some randomness for exploration
            rand_val = random.uniform(0, total_weight)
            current_weight = 0
            for host, score in candidate_hosts:
                current_weight += score
                if rand_val <= current_weight:
                    print(f"            ✅ Selected host {host.host_id} ({host.region}) with score {score:.1f}")
                    return host
        
        # Final fallback to first candidate
        selected_host = candidate_hosts[0][0] if candidate_hosts else None
        if selected_host:
            print(f"            ✅ Fallback selected host {selected_host.host_id} ({selected_host.region})")
        return selected_host
    
    def _get_host_utilization(self, host: HostSpecs, host_utilization: Dict) -> float:
        """Get current utilization of a host"""
        util = host_utilization.get(host.host_id, {})
        cpu_util = util.get('cpu', 0) / host.max_cpu if host.max_cpu > 0 else 0
        mem_util = util.get('memory', 0) / host.max_memory if host.max_memory > 0 else 0
        return (cpu_util + mem_util) / 2
    
    def _generate_random_assignments(self, host_utilization: Dict) -> Dict:
        """Generate random VM assignments (fallback method)"""
        vm_assignments = {}
        
        for vm in self.vms:
            available_hosts = [h for h in self.hosts if self._can_place_vm(vm, h, host_utilization)]
            if available_hosts:
                selected_host = random.choice(available_hosts)
                vm_assignments[vm['vm_id']] = selected_host.host_id
                self._update_host_utilization(vm, selected_host, host_utilization)
        
        return vm_assignments
    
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
        
        # 1. CPU Balance (minimize variance) - INCREASED WEIGHT for better CPU balance
        cpu_utilizations = [util['cpu'] for util in host_utilization.values()]
        objectives['cpu_balance'] = -np.var(cpu_utilizations) * 0.5 if cpu_utilizations else 0
        
        # 2. Memory Balance (minimize variance) - BALANCED WEIGHT
        memory_utilizations = [util['memory'] for util in host_utilization.values()]
        objectives['memory_balance'] = -np.var(memory_utilizations) * 0.4 if memory_utilizations else 0
        
        # 3. Network Distribution (minimize variance) - REDUCED WEIGHT
        network_utilizations = [util['network'] for util in host_utilization.values()]
        objectives['network_distribution'] = -np.var(network_utilizations) * 0.2 if network_utilizations else 0
        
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
        if not self.population:
            # If population is empty, generate a random solution
            print("         ⚠️ Empty population detected, generating random solution")
            host_utilization = self._get_host_utilization()
            vm_assignments = self._generate_kmeans_guided_solution(host_utilization)
            return PlacementSolution(
                vm_assignments=vm_assignments,
                cpu_balance=self._calculate_cpu_balance(vm_assignments),
                memory_balance=self._calculate_memory_balance(vm_assignments),
                network_distribution=self._calculate_network_distribution(vm_assignments),
                migration_cost=self._calculate_migration_cost(vm_assignments),
                sla_compliance=self._calculate_sla_compliance(vm_assignments),
                energy_consumption=self._calculate_energy_consumption(host_utilization)
            )
        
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
        """ENHANCED: Mutate a solution by reassigning VMs while respecting K-means constraints"""
        mutation_count = max(1, len(self.vms) // 10)  # Mutate 10% of VMs
        
        # ENHANCED: Track mutation success for debugging
        constraint_mutations = 0
        random_mutations = 0
        failed_mutations = 0
        
        for _ in range(mutation_count):
            if solution.vm_assignments:
                vm_id = random.choice(list(solution.vm_assignments.keys()))
                vm = next((v for v in self.vms if v['vm_id'] == vm_id), None)
                
                if vm:
                    # ENHANCED: Try K-means constraints first with better logic
                    new_host = None
                    if self.kmeans_clusters and 'bridge_constraints' in self.kmeans_clusters:
                        new_host = self._find_constrained_host(vm, solution.host_utilization)
                        if new_host:
                            constraint_mutations += 1
                            print(f"         🧬 Constraint-guided mutation: {vm_id} → {new_host.host_id}")
                    
                    # ENHANCED: If constraint-guided mutation failed, try smart random
                    if not new_host:
                        # Smart random: prefer hosts that improve balance
                        available_hosts = [h for h in self.hosts if self._can_place_vm(vm, h, solution.host_utilization)]
                        if available_hosts:
                            # Score hosts by how much they improve balance
                            scored_hosts = []
                            for host in available_hosts:
                                score = self._calculate_host_balance_score(vm, host, solution)
                                scored_hosts.append((host, score))
                            
                            # Sort by balance improvement score
                            scored_hosts.sort(key=lambda x: x[1], reverse=True)
                            
                            # Select from top 50% of hosts (weighted random)
                            top_hosts = scored_hosts[:max(1, len(scored_hosts)//2)]
                            if top_hosts:
                                new_host = random.choice([h for h, _ in top_hosts])
                                random_mutations += 1
                                print(f"         🎲 Smart random mutation: {vm_id} → {new_host.host_id}")
                    
                    # ENHANCED: Final fallback to any available host
                    if not new_host:
                        available_hosts = [h for h in self.hosts if self._can_place_vm(vm, h, solution.host_utilization)]
                        if available_hosts:
                            new_host = random.choice(available_hosts)
                            random_mutations += 1
                            print(f"         🎲 Fallback random mutation: {vm_id} → {new_host.host_id}")
                        else:
                            failed_mutations += 1
                            print(f"         ❌ Failed mutation: {vm_id} - no available hosts")
                    
                    if new_host:
                        solution.vm_assignments[vm_id] = new_host.host_id
                        # Update host utilization (simplified)
                        self._recalculate_host_utilization(solution)
        
        # ENHANCED: Log mutation statistics
        if mutation_count > 0:
            print(f"         📊 Mutation stats: {constraint_mutations} constraint-guided, {random_mutations} random, {failed_mutations} failed")
    
    def _find_constrained_host(self, vm: Dict, host_utilization: Dict):
        """Find a host for VM based on K-means cluster constraints"""
        bridge_constraints = self.kmeans_clusters.get('bridge_constraints', [])
        cluster_labels = self.kmeans_clusters.get('cluster_labels', [])
        
        # Find VM's cluster
        vm_index = next((i for i, v in enumerate(self.vms) if v['vm_id'] == vm['vm_id']), 0)
        cluster_id = cluster_labels[vm_index] if vm_index < len(cluster_labels) else 0
        
        # Find constraint for this cluster
        cluster_constraint = None
        for constraint in bridge_constraints:
            if constraint['cluster_id'] == cluster_id:
                cluster_constraint = constraint
                break
        
        if cluster_constraint:
            # Use the enhanced constraint selection
            return self._select_host_with_constraints(vm, cluster_constraint, host_utilization)
        
        # Fallback to any available host
        all_available = [h for h in self.hosts if self._can_place_vm(vm, h, host_utilization)]
        return random.choice(all_available) if all_available else None
    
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
        print(f"📊 Input: {len(vm_metrics)} VMs, {len(hosts)} hosts")
        
        # Step 1: K-Means clustering for pre-processing
        print("📊 Step 1: K-Means clustering for VM pre-grouping...")
        print(f"   🔍 Analyzing {len(vm_metrics)} VMs for clustering...")
        kmeans_results = self.kmeans_optimizer.perform_clustering(vm_metrics)
        
        print(f"   ✅ Clustering completed: {len(kmeans_results['cluster_analysis'])} clusters")
        print(f"   📈 Silhouette Score: {kmeans_results['silhouette_score']:.3f}")
        
        # Log cluster details
        for cluster_id, analysis in kmeans_results['cluster_analysis'].items():
            print(f"   📊 {analysis['name']}: {analysis['vm_count']} VMs, CPU: {analysis['avg_cpu']:.1f}%, Memory: {analysis['avg_memory']:.1f}%")
        
        # Step 2: Bridge K-Means results to NSGA-II constraints
        print("🌉 Step 2: Bridging K-Means results to NSGA-II constraints...")
        print(f"   🔗 Creating bridge constraints for {len(kmeans_results['cluster_analysis'])} clusters...")
        bridge_constraints = self.kmeans_to_nsga_bridge(kmeans_results, hosts, vm_metrics)
        
        print(f"   ✅ Bridge created: {len(bridge_constraints)} logical constraints")
        for constraint in bridge_constraints:
            print(f"   📋 {constraint['cluster_name']}: {constraint['cluster_type']} → {constraint['preferred_region']} ({constraint['migration_strategy']}) [Weight: {constraint['constraint_weight']:.2f}]")
        
        # Step 3: NSGA-II multi-objective optimization with cluster constraints
        print("\n🧬 Step 3: NSGA-II multi-objective optimization with cluster constraints...")
        print(f"   🧬 Initializing NSGA-II with {self.nsga_optimizer.population_size} population, {self.nsga_optimizer.generations} generations...")
        self.nsga_optimizer.initialize_population(vm_metrics, hosts)
        print(f"   🔄 Running NSGA-II optimization...")
        pareto_solutions = self.nsga_optimizer.optimize()
        
        print(f"   ✅ Optimization completed: {len(pareto_solutions)} Pareto-optimal solutions")
        if pareto_solutions:
            best_solution = self._select_best_solution(pareto_solutions)
            print(f"   🏆 Best solution: SLA: {best_solution.sla_compliance:.2f}, Migration Cost: {best_solution.migration_cost:.2f}")
        
        # Step 4: Analyze results and generate migration suggestions
        print("\n📋 Step 4: Generating migration suggestions...")
        print(f"   🔍 Analyzing {len(vm_metrics)} VMs for migration opportunities...")
        self.migration_suggestions = self._generate_migration_suggestions(
            vm_metrics, pareto_solutions, kmeans_results
        )
        
        print(f"   ✅ Generated {len(self.migration_suggestions)} migration suggestions")
        for i, suggestion in enumerate(self.migration_suggestions[:3]):  # Show first 3
            print(f"   📋 Suggestion {i+1}: {suggestion['vm_id']} {suggestion['from_region']} → {suggestion['to_region']} ({suggestion['priority']})")
        
        # Step 5: Update VM migration flags
        print("🏷️ Step 5: Updating VM migration flags...")
        self._update_vm_migration_flags(vm_metrics)
        
        # Store optimization results
        print("💾 Step 6: Storing optimization results...")
        self._store_optimization_results(kmeans_results, pareto_solutions)
        
        print("🎉 Enhanced VM Placement Optimization completed successfully!")
        return pareto_solutions
    
    def kmeans_to_nsga_bridge(self, kmeans_results: Dict, hosts: List[HostSpecs], vm_metrics: List[Dict] = None):
        """
        Bridge K-Means clustering results to NSGA-II constraints with FLEXIBLE and REALISTIC constraints
        """
        print("   🔗 Creating K-Means to NSGA-II bridge with FLEXIBLE constraints...")
        
        bridge_constraints = []

        # Calculate ACTUAL region loads from current VM metrics
        region_loads = self._calculate_actual_region_loads(vm_metrics, hosts)
        
        # Extract cluster information
        cluster_analysis = kmeans_results.get('cluster_analysis', {})
        cluster_labels = kmeans_results.get('cluster_labels', [])
        
        # Get available regions from hosts
        available_regions = list(set(h.region for h in hosts))
        print(f"   📍 Available regions: {available_regions}")
        
        # Create FLEXIBLE constraints based on cluster characteristics
        for cluster_id, cluster_info in cluster_analysis.items():
            cluster_name = cluster_info.get('name', f'Cluster {cluster_id}')
            avg_cpu = cluster_info.get('avg_cpu', 0)
            avg_memory = cluster_info.get('avg_memory', 0)
            vm_count = cluster_info.get('vm_count', 0)
            
            # FIXED: More flexible constraint generation
            if 'Overloaded' in cluster_name or avg_cpu > 80:
                cluster_type = "Overloaded"
                # Overloaded clusters prefer UNDERLOADED regions but allow others
                preferred_region = self._find_underloaded_region(region_loads)
                migration_strategy = "DISTRIBUTE"
                priority = "HIGH"
                
            elif 'Low Load' in cluster_name or avg_cpu < 30:
                cluster_type = "Underloaded" 
                # Underloaded clusters prefer COST-EFFICIENT regions but allow others
                preferred_region = self._find_cost_efficient_region(region_loads)
                migration_strategy = "CONSOLIDATE"
                priority = "MEDIUM"
                
            else:
                cluster_type = "Balanced"
                # Balanced clusters prefer BALANCED regions but allow others
                preferred_region = self._find_balanced_region(region_loads)
                migration_strategy = "MAINTAIN"
                priority = "LOW"

            # FIXED: Ensure preferred region exists in available hosts
            if preferred_region not in available_regions:
                preferred_region = available_regions[0]  # Fallback to first available
                print(f"      ⚠️ Preferred region {preferred_region} not available, using {available_regions[0]}")

            # Create FLEXIBLE constraint with realistic constraints
            constraint = {
                "cluster_id": cluster_id,
                "cluster_name": cluster_name,
                "cluster_type": cluster_type,
                "preferred_region": preferred_region,
                "migration_strategy": migration_strategy,
                "priority": priority,
                "cpu_target": avg_cpu,
                "memory_target": avg_memory,
                "vm_count": vm_count,
                "constraint_weight": self._calculate_constraint_weight(cluster_type, avg_cpu, vm_count),
                # FIXED: More permissive region constraints
                "allowed_regions": self._get_flexible_allowed_regions(cluster_type, region_loads, available_regions),
                "forbidden_regions": self._get_minimal_forbidden_regions(cluster_type, region_loads)
            }
            
            bridge_constraints.append(constraint)
            
            print(f"      📊 {cluster_name}: {cluster_type} → {preferred_region} ({migration_strategy}) [Weight: {constraint['constraint_weight']:.2f}]")
            print(f"         ✅ Allowed regions: {constraint['allowed_regions']}")
            print(f"         ❌ Forbidden regions: {constraint['forbidden_regions']}")

        # Store enhanced bridge constraints
        self.kmeans_cluster_constraints = {
            'bridge_constraints': bridge_constraints,
            'cluster_labels': cluster_labels,
            'region_loads': region_loads,
            'available_regions': available_regions,
            'total_clusters': len(cluster_analysis),
            'silhouette_score': kmeans_results.get('silhouette_score', 0),
            'constraint_summary': self._create_constraint_summary(bridge_constraints)
        }
        
        # ENHANCED: Validate constraints before passing to NSGA-II
        self._validate_constraints(bridge_constraints, hosts, vm_metrics)
        
        # Pass constraints to NSGA-II optimizer
        self.nsga_optimizer.kmeans_clusters = self.kmeans_cluster_constraints
        
        print(f"   ✅ Bridge created: {len(bridge_constraints)} FLEXIBLE cluster constraints")
        
        return bridge_constraints
    
    def _calculate_actual_region_loads(self, vm_metrics: List[Dict], hosts: List[HostSpecs]) -> Dict:
        """Calculate actual region loads from current VM metrics"""
        region_loads = {}
        
        # Initialize regions from hosts
        for host in hosts:
            if host.region not in region_loads:
                region_loads[host.region] = {
                    "cpu_total": 0,
                    "mem_total": 0,
                    "cpu_used": 0,
                    "mem_used": 0,
                    "vm_count": 0,
                    "avg_cost": 0,
                    "host_count": 0
                }
            region_loads[host.region]["cpu_total"] += host.max_cpu
            region_loads[host.region]["mem_total"] += host.max_memory
            region_loads[host.region]["avg_cost"] += host.cost_per_hour
            region_loads[host.region]["host_count"] += 1

        # Calculate actual usage from VM metrics
        for vm in vm_metrics:
            region = vm.get('region', 'us-east-1')
            if region in region_loads:
                region_loads[region]["cpu_used"] += vm.get('cpu_usage', 0)
                region_loads[region]["mem_used"] += vm.get('memory_usage', 0)
                region_loads[region]["vm_count"] += 1

        # Compute utilization percentages
        for region, data in region_loads.items():
            data["avg_cost"] /= data["host_count"]
            data["cpu_util"] = (data["cpu_used"] / data["cpu_total"]) * 100 if data["cpu_total"] > 0 else 0
            data["mem_util"] = (data["mem_used"] / data["mem_total"]) * 100 if data["mem_total"] > 0 else 0
            data["overall_util"] = (data["cpu_util"] + data["mem_util"]) / 2

        return region_loads
    
    def _validate_constraints(self, bridge_constraints: List[Dict], hosts: List[HostSpecs], vm_metrics: List[Dict]):
        """Validate constraints and provide debugging information"""
        print("   🔍 Validating constraints...")
        
        available_regions = list(set(h.region for h in hosts))
        total_hosts = len(hosts)
        total_capacity = sum(h.max_cpu + h.max_memory for h in hosts)
        total_vm_demand = sum(vm.get('cpu_usage', 0) + vm.get('memory_usage', 0) for vm in vm_metrics)
        
        print(f"   📊 System capacity: {total_capacity:.1f}, VM demand: {total_vm_demand:.1f}, Utilization: {(total_vm_demand/total_capacity)*100:.1f}%")
        
        for constraint in bridge_constraints:
            cluster_name = constraint['cluster_name']
            preferred_region = constraint['preferred_region']
            allowed_regions = constraint['allowed_regions']
            forbidden_regions = constraint['forbidden_regions']
            
            # Check if preferred region exists
            if preferred_region not in available_regions:
                print(f"   ⚠️ {cluster_name}: Preferred region {preferred_region} not available in hosts")
            
            # Check if allowed regions are realistic
            invalid_allowed = [r for r in allowed_regions if r not in available_regions]
            if invalid_allowed:
                print(f"   ⚠️ {cluster_name}: Invalid allowed regions: {invalid_allowed}")
            
            # Check if forbidden regions make sense
            invalid_forbidden = [r for r in forbidden_regions if r not in available_regions]
            if invalid_forbidden:
                print(f"   ⚠️ {cluster_name}: Invalid forbidden regions: {invalid_forbidden}")
            
            # Check if constraint is too restrictive
            valid_allowed = [r for r in allowed_regions if r in available_regions]
            if len(valid_allowed) < 2:
                print(f"   ⚠️ {cluster_name}: Only {len(valid_allowed)} valid allowed regions - may be too restrictive")
            
            print(f"   ✅ {cluster_name}: {len(valid_allowed)} valid allowed regions, {len(forbidden_regions)} forbidden")
        
        print("   🔍 Constraint validation completed")
    
    def _find_underloaded_region(self, region_loads: Dict) -> str:
        """Find region with lowest utilization for overloaded clusters with FALLBACK"""
        if not region_loads:
            return "us-east-1"  # Default fallback
        
        # Find region with lowest utilization
        min_util_region = min(region_loads.keys(), key=lambda r: region_loads[r].get("overall_util", 0))
        min_util = region_loads[min_util_region].get("overall_util", 0)
        
        # If all regions are highly utilized, pick the least bad one
        if min_util > 80:
            print(f"      ⚠️ All regions overloaded (min: {min_util:.1f}%), using least bad: {min_util_region}")
        
        return min_util_region
    
    def _find_cost_efficient_region(self, region_loads: Dict) -> str:
        """Find region with lowest cost for underloaded clusters with FALLBACK"""
        if not region_loads:
            return "us-east-1"  # Default fallback
        
        # Find region with lowest cost
        min_cost_region = min(region_loads.keys(), key=lambda r: region_loads[r].get("avg_cost", 0))
        min_cost = region_loads[min_cost_region].get("avg_cost", 0)
        
        print(f"      💰 Most cost-efficient region: {min_cost_region} (${min_cost:.3f}/hour)")
        return min_cost_region
    
    def _find_balanced_region(self, region_loads: Dict) -> str:
        """Find region closest to average utilization for balanced clusters with FALLBACK"""
        if not region_loads:
            return "us-east-1"  # Default fallback
        
        # Calculate average utilization
        avg_util = sum(r.get("overall_util", 0) for r in region_loads.values()) / max(len(region_loads), 1)
        
        # Find region closest to average
        balanced_region = min(region_loads.keys(), key=lambda r: abs(region_loads[r].get("overall_util", 0) - avg_util))
        
        print(f"      ⚖️ Most balanced region: {balanced_region} (target: {avg_util:.1f}%)")
        return balanced_region
    
    def _calculate_constraint_weight(self, cluster_type: str, avg_cpu: float, vm_count: int) -> float:
        """Calculate constraint weight based on cluster importance"""
        base_weight = 1.0
        
        # Higher weight for overloaded clusters
        if cluster_type == "Overloaded":
            base_weight = 2.0
        elif cluster_type == "Underloaded":
            base_weight = 1.5
        else:
            base_weight = 1.0
            
        # Scale by CPU usage and VM count
        cpu_factor = avg_cpu / 100.0
        vm_factor = min(vm_count / 10.0, 2.0)  # Cap at 2.0
        
        return base_weight * (1 + cpu_factor + vm_factor)
    
    def _get_flexible_allowed_regions(self, cluster_type: str, region_loads: Dict, available_regions: List[str]) -> List[str]:
        """Get FLEXIBLE allowed regions - more permissive than before"""
        if cluster_type == "Overloaded":
            # Overloaded clusters prefer underloaded regions but allow most regions
            underloaded = [r for r in available_regions if region_loads.get(r, {}).get("overall_util", 0) < 70]
            if not underloaded:  # If no underloaded regions, allow all
                return available_regions
            return underloaded + [r for r in available_regions if r not in underloaded][:2]  # Add 2 more options
        elif cluster_type == "Underloaded":
            # Underloaded clusters prefer cost-efficient regions but allow most
            cost_efficient = [r for r in available_regions if region_loads.get(r, {}).get("avg_cost", 0) < 
                            sum(d.get("avg_cost", 0) for d in region_loads.values()) / max(len(region_loads), 1)]
            if not cost_efficient:  # If no cost-efficient regions, allow all
                return available_regions
            return cost_efficient + [r for r in available_regions if r not in cost_efficient][:2]  # Add 2 more options
        else:
            # Balanced clusters can go anywhere
            return available_regions
    
    def _get_minimal_forbidden_regions(self, cluster_type: str, region_loads: Dict) -> List[str]:
        """Get MINIMAL forbidden regions - only truly problematic ones"""
        if cluster_type == "Overloaded":
            # Only forbid severely overloaded regions (>90%)
            return [r for r, data in region_loads.items() if data.get("overall_util", 0) > 90]
        else:
            return []  # No forbidden regions for other types
    
    def _create_constraint_summary(self, bridge_constraints: List[Dict]) -> Dict:
        """Create summary of all constraints"""
        return {
            "total_constraints": len(bridge_constraints),
            "overloaded_clusters": len([c for c in bridge_constraints if c["cluster_type"] == "Overloaded"]),
            "underloaded_clusters": len([c for c in bridge_constraints if c["cluster_type"] == "Underloaded"]),
            "balanced_clusters": len([c for c in bridge_constraints if c["cluster_type"] == "Balanced"]),
            "high_priority": len([c for c in bridge_constraints if c["priority"] == "HIGH"]),
            "avg_constraint_weight": sum(c["constraint_weight"] for c in bridge_constraints) / len(bridge_constraints)
        }
    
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
        """Get reason for VM migration with CPU balance focus"""
        vm_id = vm['vm_id']
        assigned_host = solution.vm_assignments.get(vm_id)
        
        if not assigned_host:
            return "VM not placed in optimal solution"
        
        # Check if VM is overloaded
        if vm['cpu_usage'] > 80 or vm['memory_usage'] > 85:
            return "High resource utilization - load balancing"
        
        # Check CPU balance specifically
        if vm['cpu_usage'] > 70:
            return "CPU load balancing - reducing CPU hotspots"
        
        # Check if current region is overloaded
        current_region = vm.get('region', 'us-east-1')
        region_load = self._calculate_region_load(current_region, solution)
        if region_load > 0.8:
            return "Source region overloaded - distribution optimization"
        
        # Check for CPU balance improvement
        current_cpu_utilizations = [util['cpu'] for util in solution.host_utilization.values()]
        if current_cpu_utilizations and np.var(current_cpu_utilizations) > 100:
            return "CPU balance optimization - reducing CPU variance"
        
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
        """Check if migration would improve overall system balance with CPU balance validation"""
        # Get current host utilization
        current_util = solution.host_utilization.get(target_host.host_id, {})
        
        # Calculate new utilization after migration
        new_cpu = current_util.get('cpu', 0) + vm['cpu_usage']
        new_memory = current_util.get('memory', 0) + vm['memory_usage']
        new_network = current_util.get('network', 0) + vm['network_usage']
        
        # Check if new utilization would be within limits
        cpu_ok = new_cpu <= target_host.max_cpu
        memory_ok = new_memory <= target_host.max_memory
        network_ok = new_network <= target_host.max_network
        
        # Basic capacity checks
        if not (cpu_ok and memory_ok and network_ok):
            return False
        
        # CPU Balance Validation - Check if migration improves CPU distribution
        current_cpu_utilizations = [util['cpu'] for util in solution.host_utilization.values()]
        if current_cpu_utilizations:
            current_cpu_variance = np.var(current_cpu_utilizations)
            
            # Calculate new CPU variance after migration
            new_cpu_utilizations = current_cpu_utilizations.copy()
            # Find the target host index and update its CPU usage
            host_ids = list(solution.host_utilization.keys())
            if target_host.host_id in host_ids:
                host_index = host_ids.index(target_host.host_id)
                new_cpu_utilizations[host_index] = new_cpu
            else:
                new_cpu_utilizations.append(new_cpu)
            
            new_cpu_variance = np.var(new_cpu_utilizations)
            
            # Only allow migration if it improves or maintains CPU balance
            cpu_balance_improved = new_cpu_variance <= current_cpu_variance * 1.1  # Allow 10% tolerance
        else:
            cpu_balance_improved = True
        
        # Hotspot prevention
        no_hotspots = new_cpu < 90 and new_memory < 90
        
        return cpu_balance_improved and no_hotspots
    
    def _calculate_host_balance_score(self, vm: Dict, host: HostSpecs, solution: PlacementSolution) -> float:
        """Calculate how much placing VM on host would improve system balance"""
        current_util = solution.host_utilization.get(host.host_id, {})
        
        # Calculate new utilization after placing VM
        new_cpu = current_util.get('cpu', 0) + vm['cpu_usage']
        new_memory = current_util.get('memory', 0) + vm['memory_usage']
        
        # Calculate current system variance
        current_cpu_utils = [util['cpu'] for util in solution.host_utilization.values()]
        current_mem_utils = [util['memory'] for util in solution.host_utilization.values()]
        
        current_cpu_var = np.var(current_cpu_utils) if current_cpu_utils else 0
        current_mem_var = np.var(current_mem_utils) if current_mem_utils else 0
        
        # Calculate new system variance if VM is placed on this host
        new_cpu_utils = current_cpu_utils.copy()
        new_mem_utils = current_mem_utils.copy()
        
        if host.host_id in solution.host_utilization:
            # Update existing host utilization
            host_index = list(solution.host_utilization.keys()).index(host.host_id)
            new_cpu_utils[host_index] = new_cpu
            new_mem_utils[host_index] = new_memory
        else:
            # Add new host
            new_cpu_utils.append(new_cpu)
            new_mem_utils.append(new_memory)
        
        new_cpu_var = np.var(new_cpu_utils) if new_cpu_utils else 0
        new_mem_var = np.var(new_mem_utils) if new_mem_utils else 0
        
        # Calculate balance improvement (negative variance is better)
        cpu_improvement = current_cpu_var - new_cpu_var
        mem_improvement = current_mem_var - new_mem_var
        
        # Weight CPU balance more heavily (as per the system's focus)
        balance_score = cpu_improvement * 0.7 + mem_improvement * 0.3
        
        # Bonus for avoiding hotspots
        hotspot_penalty = 0
        if new_cpu > 90 or new_memory > 90:
            hotspot_penalty = -10  # Heavy penalty for creating hotspots
        
        return balance_score + hotspot_penalty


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
