"""
CloudPulse Blockchain Traceability Module
Implements immutable blockchain-based logging for VM events and actions
"""

import hashlib
import json
import time
from datetime import datetime
from typing import List, Dict, Optional, Any
import os


class Block:
    """
    Represents a single block in the blockchain
    """
    
    def __init__(self, index: int, timestamp: str, data: Dict, previous_hash: str = ""):
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = 0
        self.hash = self.calculate_hash()
    
    def calculate_hash(self) -> str:
        """Calculate SHA-256 hash of the block"""
        block_string = f"{self.index}{self.timestamp}{json.dumps(self.data, sort_keys=True)}{self.previous_hash}{self.nonce}"
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def mine_block(self, difficulty: int = 4):
        """Mine block with proof-of-work (simplified)"""
        target = "0" * difficulty
        while self.hash[:difficulty] != target:
            self.nonce += 1
            self.hash = self.calculate_hash()
    
    def to_dict(self) -> Dict:
        """Convert block to dictionary"""
        return {
            'index': self.index,
            'timestamp': self.timestamp,
            'data': self.data,
            'previous_hash': self.previous_hash,
            'hash': self.hash,
            'nonce': self.nonce
        }
    
    def verify_block(self) -> bool:
        """Verify block integrity"""
        return self.hash == self.calculate_hash()


class Blockchain:
    """
    Blockchain implementation for VM event traceability
    """
    
    def __init__(self, difficulty: int = 4):
        self.chain: List[Block] = []
        self.difficulty = difficulty
        self.pending_events: List[Dict] = []
        self.create_genesis_block()
    
    def create_genesis_block(self):
        """Create the first block in the chain"""
        genesis_data = {
            'event_type': 'genesis',
            'description': 'CloudPulse Blockchain Initialized',
            'system_info': {
                'version': '1.0.0',
                'initialization_time': datetime.now().isoformat()
            }
        }
        genesis_block = Block(0, datetime.now().isoformat(), genesis_data, "0")
        genesis_block.mine_block(self.difficulty)
        self.chain.append(genesis_block)
    
    def add_event(self, event_type: str, vm_id: str = None, description: str = "", 
                  metadata: Dict = None, severity: str = "info") -> str:
        """
        Add a new event to the blockchain
        
        Args:
            event_type: Type of event (vm_created, vm_migrated, alert_triggered, etc.)
            vm_id: ID of the VM involved
            description: Human-readable description
            metadata: Additional event data
            severity: Event severity (info, warning, critical)
        
        Returns:
            Hash of the created block
        """
        event_data = {
            'event_type': event_type,
            'vm_id': vm_id,
            'description': description,
            'metadata': metadata or {},
            'severity': severity,
            'timestamp': datetime.now().isoformat()
        }
        
        # Add to pending events
        self.pending_events.append(event_data)
        
        # Create new block
        previous_hash = self.chain[-1].hash
        new_block = Block(
            index=len(self.chain),
            timestamp=datetime.now().isoformat(),
            data=event_data,
            previous_hash=previous_hash
        )
        
        # Mine the block
        new_block.mine_block(self.difficulty)
        
        # Add to chain
        self.chain.append(new_block)
        
        return new_block.hash
    
    def add_vm_event(self, event_type: str, vm_id: str, vm_data: Dict = None, 
                    description: str = "", severity: str = "info") -> str:
        """Add VM-specific event to blockchain"""
        metadata = {
            'vm_data': vm_data or {},
            'event_category': 'vm_management'
        }
        
        return self.add_event(
            event_type=event_type,
            vm_id=vm_id,
            description=description,
            metadata=metadata,
            severity=severity
        )
    
    def add_alert_event(self, alert_type: str, vm_id: str, threshold: float, 
                       current_value: float, description: str = "") -> str:
        """Add alert event to blockchain"""
        metadata = {
            'alert_type': alert_type,
            'threshold': threshold,
            'current_value': current_value,
            'event_category': 'alert'
        }
        
        return self.add_event(
            event_type='alert_triggered',
            vm_id=vm_id,
            description=description,
            metadata=metadata,
            severity='critical'
        )
    
    def add_optimization_event(self, optimization_type: str, suggestions: List[Dict], 
                              performance_metrics: Dict = None) -> str:
        """Add AI optimization event to blockchain"""
        metadata = {
            'optimization_type': optimization_type,
            'suggestions_count': len(suggestions),
            'suggestions': suggestions,
            'performance_metrics': performance_metrics or {},
            'event_category': 'ai_optimization'
        }
        
        return self.add_event(
            event_type='optimization_performed',
            vm_id=None,
            description=f"AI optimization performed: {optimization_type}",
            metadata=metadata,
            severity='info'
        )
    
    def add_migration_event(self, migration_type: str, vm_id: str, from_region: str, 
                          to_region: str, reason: str, priority: str = "medium") -> str:
        """Add VM migration event to blockchain"""
        metadata = {
            'migration_type': migration_type,
            'from_region': from_region,
            'to_region': to_region,
            'reason': reason,
            'priority': priority,
            'event_category': 'vm_migration'
        }
        
        return self.add_event(
            event_type='vm_migrated',
            vm_id=vm_id,
            description=f"VM migration: {from_region} → {to_region} ({reason})",
            metadata=metadata,
            severity='info'
        )
    
    def add_load_balancer_event(self, event_type: str, vm_id: str, request_id: str = None,
                               response_time: float = None, status: str = None) -> str:
        """Add load balancer event to blockchain"""
        metadata = {
            'request_id': request_id,
            'response_time': response_time,
            'status': status,
            'event_category': 'load_balancing'
        }
        
        return self.add_event(
            event_type=event_type,
            vm_id=vm_id,
            description=f"Load balancer event: {event_type}",
            metadata=metadata,
            severity='info'
        )
    
    def add_cache_event(self, event_type: str, cache_key: str, cache_type: str = None,
                       hit: bool = None, ttl: int = None) -> str:
        """Add cache event to blockchain"""
        metadata = {
            'cache_key': cache_key,
            'cache_type': cache_type,
            'hit': hit,
            'ttl': ttl,
            'event_category': 'cache_management'
        }
        
        return self.add_event(
            event_type=event_type,
            vm_id=None,
            description=f"Cache event: {event_type} for key {cache_key}",
            metadata=metadata,
            severity='info'
        )
    
    def add_system_event(self, event_type: str, description: str, metadata: Dict = None,
                        severity: str = "info") -> str:
        """Add system-level event to blockchain"""
        return self.add_event(
            event_type=event_type,
            vm_id=None,
            description=description,
            metadata=metadata or {},
            severity=severity
        )
    
    def get_chain(self) -> List[Dict]:
        """Get entire blockchain as list of dictionaries"""
        return [block.to_dict() for block in self.chain]
    
    def get_events_by_type(self, event_type: str) -> List[Dict]:
        """Get all events of specific type"""
        events = []
        for block in self.chain:
            if block.data.get('event_type') == event_type:
                events.append(block.to_dict())
        return events
    
    def get_events_by_vm(self, vm_id: str) -> List[Dict]:
        """Get all events for specific VM"""
        events = []
        for block in self.chain:
            if block.data.get('vm_id') == vm_id:
                events.append(block.to_dict())
        return events
    
    def get_recent_events(self, limit: int = 10) -> List[Dict]:
        """Get most recent events"""
        return [block.to_dict() for block in self.chain[-limit:]]
    
    def verify_chain(self) -> bool:
        """Verify entire blockchain integrity"""
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            
            # Verify current block hash
            if not current_block.verify_block():
                return False
            
            # Verify chain linkage
            if current_block.previous_hash != previous_block.hash:
                return False
        
        return True
    
    def audit_chain(self) -> Dict:
        """Perform comprehensive blockchain audit"""
        audit_result = {
            'total_blocks': len(self.chain),
            'chain_integrity': self.verify_chain(),
            'event_types': {},
            'vm_events': {},
            'alert_events': 0,
            'optimization_events': 0,
            'tampering_detected': False,
            'audit_timestamp': datetime.now().isoformat()
        }
        
        # Analyze event types
        for block in self.chain:
            event_type = block.data.get('event_type', 'unknown')
            audit_result['event_types'][event_type] = audit_result['event_types'].get(event_type, 0) + 1
            
            # Count specific event types
            if event_type == 'alert_triggered':
                audit_result['alert_events'] += 1
            elif event_type == 'optimization_performed':
                audit_result['optimization_events'] += 1
            
            # Track VM events
            vm_id = block.data.get('vm_id')
            if vm_id:
                audit_result['vm_events'][vm_id] = audit_result['vm_events'].get(vm_id, 0) + 1
        
        # Check for tampering (simplified check)
        if not audit_result['chain_integrity']:
            audit_result['tampering_detected'] = True
        
        return audit_result
    
    def save_to_file(self, filepath: str = "data/blockchain_ledger.json"):
        """Save blockchain to JSON file"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        blockchain_data = {
            'chain': self.get_chain(),
            'difficulty': self.difficulty,
            'total_blocks': len(self.chain),
            'last_updated': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(blockchain_data, f, indent=2)
    
    def load_from_file(self, filepath: str = "data/blockchain_ledger.json"):
        """Load blockchain from JSON file"""
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                data = json.load(f)
                
                # Reconstruct blockchain
                self.chain = []
                for block_data in data.get('chain', []):
                    block = Block(
                        index=block_data['index'],
                        timestamp=block_data['timestamp'],
                        data=block_data['data'],
                        previous_hash=block_data['previous_hash']
                    )
                    block.hash = block_data['hash']
                    block.nonce = block_data['nonce']
                    self.chain.append(block)
                
                self.difficulty = data.get('difficulty', 4)
                
                # Verify loaded chain integrity
                if not self.verify_chain():
                    print("⚠️ Warning: Loaded blockchain has integrity issues. Recreating...")
                    self.chain = []
                    self.create_genesis_block()
    
    def print_chain_summary(self):
        """Print blockchain summary"""
        print("\n" + "="*80)
        print("⛓️  BLOCKCHAIN LEDGER SUMMARY")
        print("="*80)
        print(f"Total Blocks: {len(self.chain)}")
        print(f"Chain Integrity: {'✅ Valid' if self.verify_chain() else '❌ Invalid'}")
        print(f"Difficulty: {self.difficulty}")
        
        # Event type summary
        event_types = {}
        for block in self.chain:
            event_type = block.data.get('event_type', 'unknown')
            event_types[event_type] = event_types.get(event_type, 0) + 1
        
        print(f"\n📊 Event Types:")
        for event_type, count in event_types.items():
            print(f"  {event_type}: {count}")
        
        # Recent events
        print(f"\n🕒 Recent Events (last 5):")
        recent_events = self.get_recent_events(5)
        for event in recent_events:
            timestamp = event['timestamp'][:19]  # Remove microseconds
            event_type = event['data']['event_type']
            vm_id = event['data'].get('vm_id', 'N/A')
            description = event['data']['description'][:50] + "..." if len(event['data']['description']) > 50 else event['data']['description']
            print(f"  [{timestamp}] {event_type} | {vm_id} | {description}")
    
    def export_audit_report(self, filepath: str = "data/audit_report.json"):
        """Export comprehensive audit report"""
        audit_result = self.audit_chain()
        
        with open(filepath, 'w') as f:
            json.dump(audit_result, f, indent=2)
        
        return audit_result


# Example usage and testing
if __name__ == "__main__":
    # Create blockchain
    blockchain = Blockchain(difficulty=2)  # Lower difficulty for testing
    
    print("🔗 CloudPulse Blockchain Demo")
    print("="*50)
    
    # Add some sample events
    blockchain.add_vm_event(
        event_type='vm_created',
        vm_id='vm-001',
        vm_data={'cpu_usage': 45.2, 'memory_usage': 52.1},
        description='VM created in us-east-1',
        severity='info'
    )
    
    blockchain.add_alert_event(
        alert_type='cpu_high',
        vm_id='vm-002',
        threshold=85.0,
        current_value=92.5,
        description='CPU usage exceeded threshold'
    )
    
    blockchain.add_optimization_event(
        optimization_type='clustering',
        suggestions=[
            {'vm_id': 'vm-001', 'action': 'migrate', 'reason': 'high_load'},
            {'vm_id': 'vm-003', 'action': 'scale_up', 'reason': 'resource_shortage'}
        ],
        performance_metrics={'silhouette_score': 0.75}
    )
    
    blockchain.add_vm_event(
        event_type='vm_migrated',
        vm_id='vm-001',
        vm_data={'from_region': 'us-east-1', 'to_region': 'us-west-2'},
        description='VM migrated for load balancing',
        severity='info'
    )
    
    # Print summary
    blockchain.print_chain_summary()
    
    # Perform audit
    print(f"\n🔍 Audit Results:")
    audit = blockchain.audit_chain()
    print(f"Total Events: {audit['total_blocks']}")
    print(f"Chain Integrity: {'✅ Valid' if audit['chain_integrity'] else '❌ Invalid'}")
    print(f"Alert Events: {audit['alert_events']}")
    print(f"Optimization Events: {audit['optimization_events']}")
    
    # Save blockchain
    blockchain.save_to_file()
    print(f"\n💾 Blockchain saved to file")

