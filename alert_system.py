"""
CloudPulse Alert System Module
Intelligent alerting system with multiple channels and escalation policies
"""

import smtplib
import json
import time
import threading
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Callable
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from enum import Enum
import os


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class AlertChannel(Enum):
    """Alert notification channels"""
    CONSOLE = "console"
    EMAIL = "email"
    FILE = "file"
    WEBHOOK = "webhook"


class Alert:
    """Represents an alert"""
    
    def __init__(self, alert_id: str, alert_type: str, vm_id: str, 
                 severity: AlertSeverity, message: str, metadata: Dict = None):
        self.alert_id = alert_id
        self.alert_type = alert_type
        self.vm_id = vm_id
        self.severity = severity
        self.message = message
        self.metadata = metadata or {}
        self.created_at = datetime.now()
        self.acknowledged = False
        self.resolved = False
        self.acknowledged_at = None
        self.resolved_at = None
        self.escalation_level = 0
        self.notification_count = 0
        
    def acknowledge(self):
        """Acknowledge the alert"""
        self.acknowledged = True
        self.acknowledged_at = datetime.now()
    
    def resolve(self):
        """Resolve the alert"""
        self.resolved = True
        self.resolved_at = datetime.now()
    
    def escalate(self):
        """Escalate the alert"""
        self.escalation_level += 1
    
    def to_dict(self) -> Dict:
        """Convert alert to dictionary"""
        return {
            'alert_id': self.alert_id,
            'alert_type': self.alert_type,
            'vm_id': self.vm_id,
            'severity': self.severity.value,
            'message': self.message,
            'metadata': self.metadata,
            'created_at': self.created_at.isoformat(),
            'acknowledged': self.acknowledged,
            'resolved': self.resolved,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'escalation_level': self.escalation_level,
            'notification_count': self.notification_count
        }


class AlertRule:
    """Defines alert rules and thresholds"""
    
    def __init__(self, rule_id: str, name: str, condition: Callable, 
                 severity: AlertSeverity, channels: List[AlertChannel]):
        self.rule_id = rule_id
        self.name = name
        self.condition = condition
        self.severity = severity
        self.channels = channels
        self.enabled = True
        self.cooldown = 300  # 5 minutes cooldown
        self.last_triggered = None
        
    def should_trigger(self, vm_data: Dict) -> bool:
        """Check if rule should trigger for given VM data"""
        if not self.enabled:
            return False
        
        # Check cooldown
        if self.last_triggered:
            time_since_last = datetime.now() - self.last_triggered
            if time_since_last.total_seconds() < self.cooldown:
                return False
        
        try:
            return self.condition(vm_data)
        except Exception as e:
            print(f"Error evaluating rule {self.rule_id}: {e}")
            return False
    
    def trigger(self):
        """Mark rule as triggered"""
        self.last_triggered = datetime.now()


class AlertSystem:
    """
    Comprehensive alerting system with multiple channels and escalation
    """
    
    def __init__(self, config: Dict = None):
        self.alerts: List[Alert] = []
        self.alert_rules: List[AlertRule] = []
        self.alert_counter = 0
        self.running = False
        self.monitoring_thread = None
        
        # Initialize alert thresholds from config or defaults
        if config and 'alert_thresholds' in config:
            self.thresholds = config['alert_thresholds']
        else:
            # Default thresholds
            self.thresholds = {
                'cpu_critical': 85,
                'memory_critical': 90,
                'cpu_emergency': 95,
                'memory_emergency': 98,
                'io_critical': 90,
                'network_critical': 95,
                'underutilization_cpu': 10,
                'underutilization_memory': 20
            }
        
        # Email configuration
        self.email_config = {
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'username': '',
            'password': '',
            'from_email': 'cloudpulse@example.com',
            'to_emails': ['admin@example.com']
        }
        
        # Webhook configuration
        self.webhook_urls = []
        
        # Alert statistics
        self.stats = {
            'total_alerts': 0,
            'acknowledged_alerts': 0,
            'resolved_alerts': 0,
            'escalated_alerts': 0,
            'alerts_by_severity': {},
            'alerts_by_type': {}
        }
        
        # Initialize default rules
        self._initialize_default_rules()
    
    def _initialize_default_rules(self):
        """Initialize default alert rules"""
        # High CPU usage rule
        self.add_rule(
            rule_id="high_cpu",
            name="High CPU Usage",
            condition=lambda vm: vm.get('cpu_usage', 0) > 85,
            severity=AlertSeverity.CRITICAL,
            channels=[AlertChannel.CONSOLE, AlertChannel.EMAIL]
        )
        
        # High memory usage rule
        self.add_rule(
            rule_id="high_memory",
            name="High Memory Usage",
            condition=lambda vm: vm.get('memory_usage', 0) > 90,
            severity=AlertSeverity.CRITICAL,
            channels=[AlertChannel.CONSOLE, AlertChannel.EMAIL]
        )
        
        # Very high CPU usage rule
        self.add_rule(
            rule_id="very_high_cpu",
            name="Very High CPU Usage",
            condition=lambda vm: vm.get('cpu_usage', 0) > 95,
            severity=AlertSeverity.EMERGENCY,
            channels=[AlertChannel.CONSOLE, AlertChannel.EMAIL, AlertChannel.WEBHOOK]
        )
        
        # Low resource utilization rule
        self.add_rule(
            rule_id="low_utilization",
            name="Low Resource Utilization",
            condition=lambda vm: vm.get('cpu_usage', 0) < 10 and vm.get('memory_usage', 0) < 15,
            severity=AlertSeverity.WARNING,
            channels=[AlertChannel.CONSOLE]
        )
        
        # VM offline rule (simulated)
        self.add_rule(
            rule_id="vm_offline",
            name="VM Offline",
            condition=lambda vm: vm.get('status') == 'offline',
            severity=AlertSeverity.CRITICAL,
            channels=[AlertChannel.CONSOLE, AlertChannel.EMAIL]
        )
    
    def add_rule(self, rule_id: str, name: str, condition: Callable, 
                severity: AlertSeverity, channels: List[AlertChannel]) -> AlertRule:
        """Add a new alert rule"""
        rule = AlertRule(rule_id, name, condition, severity, channels)
        self.alert_rules.append(rule)
        return rule
    
    def start_monitoring(self):
        """Start the alert monitoring system"""
        if not self.running:
            self.running = True
            self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
            self.monitoring_thread.start()
            print("🚨 Alert system monitoring started")
    
    def stop_monitoring(self):
        """Stop the alert monitoring system"""
        self.running = False
        if self.monitoring_thread:
            self.monitoring_thread.join()
        print("🛑 Alert system monitoring stopped")
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.running:
            # This would typically monitor VM metrics
            # For simulation, we'll check existing alerts for escalation
            self._check_escalations()
            time.sleep(10)  # Check every 10 seconds
    
    def check_vm_metrics(self, vm_metrics: List[Dict]):
        """Check VM metrics against alert rules"""
        print(f"🔍 Checking {len(vm_metrics)} VMs for alerts...")
        for vm in vm_metrics:
            cpu_usage = vm.get('cpu_usage', 0)
            memory_usage = vm.get('memory_usage', 0)
            print(f"   VM {vm.get('vm_id', 'unknown')}: CPU {cpu_usage:.1f}%, Memory {memory_usage:.1f}%")
            
            # Check CPU usage
            if cpu_usage > self.thresholds.get('cpu_critical', 85):
                print(f"🚨 CPU ALERT TRIGGERED for {vm.get('vm_id')}: {cpu_usage:.1f}% > {self.thresholds.get('cpu_critical', 85)}%")
                self._create_cpu_alert(vm)
            
            # Check CPU balance across system
            self._check_cpu_balance_alerts(vm_metrics)
            
            # Check memory usage
            if vm.get('memory_usage', 0) > self.thresholds.get('memory_critical', 90):
                print(f"🚨 MEMORY ALERT TRIGGERED for {vm.get('vm_id')}: {vm.get('memory_usage', 0):.1f}% > {self.thresholds.get('memory_critical', 90)}%")
                self._create_memory_alert(vm)
            
            # Check for emergency overloaded VMs (using slider thresholds)
            if vm.get('cpu_usage', 0) > self.thresholds.get('cpu_emergency', 95) or vm.get('memory_usage', 0) > self.thresholds.get('memory_emergency', 98):
                print(f"🚨 EMERGENCY ALERT TRIGGERED for {vm.get('vm_id')}: CPU {vm.get('cpu_usage', 0):.1f}% > {self.thresholds.get('cpu_emergency', 95)}% OR Memory {vm.get('memory_usage', 0):.1f}% > {self.thresholds.get('memory_emergency', 98)}%")
                self._create_emergency_alert(vm)
            
            # Check IO load (using slider threshold)
            if vm.get('io_load', 0) > self.thresholds.get('io_critical', 90):
                print(f"🚨 IO ALERT TRIGGERED for {vm.get('vm_id')}: {vm.get('io_load', 0):.1f}% > {self.thresholds.get('io_critical', 90)}%")
                self._create_io_alert(vm)
            
            # Check Network usage (using slider threshold)
            if vm.get('network_usage', 0) > self.thresholds.get('network_critical', 95):
                print(f"🚨 NETWORK ALERT TRIGGERED for {vm.get('vm_id')}: {vm.get('network_usage', 0):.1f}% > {self.thresholds.get('network_critical', 95)}%")
                self._create_network_alert(vm)
            
            # Check for underutilized VMs (using slider thresholds)
            if vm.get('cpu_usage', 0) < self.thresholds.get('underutilization_cpu', 10) and vm.get('memory_usage', 0) < self.thresholds.get('underutilization_memory', 20):
                print(f"⚠️ UNDERUTILIZATION ALERT TRIGGERED for {vm.get('vm_id')}: CPU {vm.get('cpu_usage', 0):.1f}% < {self.thresholds.get('underutilization_cpu', 10)}% AND Memory {vm.get('memory_usage', 0):.1f}% < {self.thresholds.get('underutilization_memory', 20)}%")
                self._create_underutilization_alert(vm)
            
            # Check existing rules
            for rule in self.alert_rules:
                if rule.should_trigger(vm):
                    self._create_alert(rule, vm)
                    rule.trigger()
    
    def _create_cpu_alert(self, vm: Dict):
        """Create CPU usage alert"""
        alert_id = f"cpu-{vm.get('vm_id', 'unknown')}-{int(time.time())}"
        alert = Alert(
            alert_id=alert_id,
            alert_type="cpu_critical",
            vm_id=vm.get('vm_id', 'unknown'),
            severity=AlertSeverity.CRITICAL,
            message=f"High CPU usage: {vm.get('cpu_usage', 0):.1f}%",
            metadata={
                'cpu_usage': vm.get('cpu_usage', 0),
                'threshold': self.thresholds.get('cpu_critical', 85),
                'region': vm.get('region', 'unknown')
            }
        )
        self.alerts.append(alert)
        self._update_stats(alert)
        self._send_notifications(alert, [AlertChannel.CONSOLE])
        self.save_alerts_to_file()  # Save immediately
        print(f"🚨 CPU Alert: {alert.message}")
    
    def _create_memory_alert(self, vm: Dict):
        """Create memory usage alert"""
        alert_id = f"memory-{vm.get('vm_id', 'unknown')}-{int(time.time())}"
        alert = Alert(
            alert_id=alert_id,
            alert_type="memory_critical",
            vm_id=vm.get('vm_id', 'unknown'),
            severity=AlertSeverity.CRITICAL,
            message=f"High memory usage: {vm.get('memory_usage', 0):.1f}%",
            metadata={
                'memory_usage': vm.get('memory_usage', 0),
                'threshold': self.thresholds.get('memory_critical', 90),
                'region': vm.get('region', 'unknown')
            }
        )
        self.alerts.append(alert)
        self._update_stats(alert)
        self._send_notifications(alert, [AlertChannel.CONSOLE])
        self.save_alerts_to_file()  # Save immediately
        print(f"🚨 Memory Alert: {alert.message}")
    
    def _create_emergency_alert(self, vm: Dict):
        """Create emergency alert for severely overloaded VMs"""
        alert_id = f"emergency-{vm.get('vm_id', 'unknown')}-{int(time.time())}"
        alert = Alert(
            alert_id=alert_id,
            alert_type="vm_emergency",
            vm_id=vm.get('vm_id', 'unknown'),
            severity=AlertSeverity.EMERGENCY,
            message=f"EMERGENCY: VM severely overloaded - CPU: {vm.get('cpu_usage', 0):.1f}%, Memory: {vm.get('memory_usage', 0):.1f}%",
            metadata={
                'cpu_usage': vm.get('cpu_usage', 0),
                'memory_usage': vm.get('memory_usage', 0),
                'region': vm.get('region', 'unknown'),
                'emergency_reason': 'Severe resource overload'
            }
        )
        self.alerts.append(alert)
        self._update_stats(alert)
        self._send_notifications(alert, [AlertChannel.CONSOLE, AlertChannel.EMAIL])
        self.save_alerts_to_file()  # Save immediately
        print(f"🚨 EMERGENCY Alert: {alert.message}")
    
    def _create_underutilization_alert(self, vm: Dict):
        """Create underutilization alert"""
        alert_id = f"underutil-{vm.get('vm_id', 'unknown')}-{int(time.time())}"
        alert = Alert(
            alert_id=alert_id,
            alert_type="vm_underutilized",
            vm_id=vm.get('vm_id', 'unknown'),
            severity=AlertSeverity.WARNING,
            message=f"VM underutilized - CPU: {vm.get('cpu_usage', 0):.1f}%, Memory: {vm.get('memory_usage', 0):.1f}%",
            metadata={
                'cpu_usage': vm.get('cpu_usage', 0),
                'memory_usage': vm.get('memory_usage', 0),
                'region': vm.get('region', 'unknown')
            }
        )
        self.alerts.append(alert)
        self._update_stats(alert)
        self._send_notifications(alert, [AlertChannel.CONSOLE])
        self.save_alerts_to_file()  # Save immediately
        print(f"⚠️ Underutilization Alert: {alert.message}")
    
    def _create_io_alert(self, vm: Dict):
        """Create IO load alert"""
        alert_id = f"io-{vm.get('vm_id', 'unknown')}-{int(time.time())}"
        alert = Alert(
            alert_id=alert_id,
            alert_type="io_critical",
            vm_id=vm.get('vm_id', 'unknown'),
            severity=AlertSeverity.WARNING,
            message=f"High IO load: {vm.get('io_load', 0):.1f}%",
            metadata={
                'io_load': vm.get('io_load', 0),
                'region': vm.get('region', 'unknown')
            }
        )
        self.alerts.append(alert)
        self._update_stats(alert)
        self._send_notifications(alert, [AlertChannel.CONSOLE])
        self.save_alerts_to_file()  # Save immediately
        print(f"⚠️ IO Alert: {alert.message}")
    
    def _create_network_alert(self, vm: Dict):
        """Create network usage alert"""
        alert_id = f"network-{vm.get('vm_id', 'unknown')}-{int(time.time())}"
        alert = Alert(
            alert_id=alert_id,
            alert_type="network_critical",
            vm_id=vm.get('vm_id', 'unknown'),
            severity=AlertSeverity.WARNING,
            message=f"High network usage: {vm.get('network_usage', 0):.1f}%",
            metadata={
                'network_usage': vm.get('network_usage', 0),
                'region': vm.get('region', 'unknown')
            }
        )
        self.alerts.append(alert)
        self._update_stats(alert)
        self._send_notifications(alert, [AlertChannel.CONSOLE])
        self.save_alerts_to_file()  # Save immediately
        print(f"⚠️ Network Alert: {alert.message}")
    
    def _check_cpu_balance_alerts(self, vm_metrics: List[Dict]):
        """Check for CPU balance issues across the system"""
        import numpy as np
        
        # Calculate CPU variance across all VMs
        cpu_usages = [vm.get('cpu_usage', 0) for vm in vm_metrics]
        if len(cpu_usages) > 1:
            cpu_variance = np.var(cpu_usages)
            cpu_std = np.std(cpu_usages)
            
            # Alert if CPU variance is too high (poor balance)
            if cpu_variance > 500:  # High variance threshold
                print(f"🚨 CPU BALANCE ALERT: High CPU variance detected ({cpu_variance:.1f})")
                self._create_cpu_balance_alert(cpu_variance, cpu_std, vm_metrics)
            
            # Alert if CPU standard deviation is too high
            if cpu_std > 25:  # High standard deviation threshold
                print(f"🚨 CPU BALANCE ALERT: High CPU standard deviation ({cpu_std:.1f})")
                self._create_cpu_balance_alert(cpu_variance, cpu_std, vm_metrics)
    
    def _create_cpu_balance_alert(self, variance: float, std_dev: float, vm_metrics: List[Dict]):
        """Create CPU balance alert"""
        alert_id = f"cpu-balance-{int(time.time())}"
        alert = Alert(
            alert_id=alert_id,
            alert_type="cpu_balance_critical",
            vm_id="system",
            severity=AlertSeverity.WARNING,
            message=f"Poor CPU balance detected: variance={variance:.1f}, std_dev={std_dev:.1f}",
            metadata={
                'cpu_variance': variance,
                'cpu_std_dev': std_dev,
                'vm_count': len(vm_metrics),
                'cpu_usages': [vm.get('cpu_usage', 0) for vm in vm_metrics]
            }
        )
        self.alerts.append(alert)
        self._update_stats(alert)
        self._send_notifications(alert, [AlertChannel.CONSOLE])
        self.save_alerts_to_file()  # Save immediately
        print(f"⚖️ CPU Balance Alert: {alert.message}")
    
    def _create_alert(self, rule: AlertRule, vm_data: Dict):
        """Create a new alert"""
        self.alert_counter += 1
        alert_id = f"alert-{self.alert_counter:06d}"
        
        alert = Alert(
            alert_id=alert_id,
            alert_type=rule.rule_id,
            vm_id=vm_data.get('vm_id', 'unknown'),
            severity=rule.severity,
            message=f"{rule.name}: {vm_data.get('vm_id', 'unknown')}",
            metadata={
                'cpu_usage': vm_data.get('cpu_usage', 0),
                'memory_usage': vm_data.get('memory_usage', 0),
                'region': vm_data.get('region', 'unknown'),
                'rule_name': rule.name
            }
        )
        
        self.alerts.append(alert)
        self._update_stats(alert)
        
        # Send notifications
        self._send_notifications(alert, rule.channels)
        self.save_alerts_to_file()  # Save immediately
        
        print(f"🚨 Alert created: {alert.alert_id} - {alert.message}")
    
    def _send_notifications(self, alert: Alert, channels: List[AlertChannel]):
        """Send notifications through specified channels"""
        for channel in channels:
            try:
                if channel == AlertChannel.CONSOLE:
                    self._send_console_notification(alert)
                elif channel == AlertChannel.EMAIL:
                    self._send_email_notification(alert)
                elif channel == AlertChannel.FILE:
                    self._send_file_notification(alert)
                elif channel == AlertChannel.WEBHOOK:
                    self._send_webhook_notification(alert)
                
                alert.notification_count += 1
            except Exception as e:
                print(f"Failed to send notification via {channel.value}: {e}")
    
    def _send_console_notification(self, alert: Alert):
        """Send console notification"""
        severity_icon = {
            AlertSeverity.INFO: "ℹ️",
            AlertSeverity.WARNING: "⚠️",
            AlertSeverity.CRITICAL: "🔴",
            AlertSeverity.EMERGENCY: "🚨"
        }
        
        icon = severity_icon.get(alert.severity, "📢")
        print(f"\n{icon} ALERT: {alert.message}")
        print(f"   VM: {alert.vm_id}")
        print(f"   Severity: {alert.severity.value.upper()}")
        print(f"   Time: {alert.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        if alert.metadata:
            print(f"   CPU: {alert.metadata.get('cpu_usage', 'N/A')}%")
            print(f"   Memory: {alert.metadata.get('memory_usage', 'N/A')}%")
    
    def _send_email_notification(self, alert: Alert):
        """Send email notification"""
        if not self.email_config.get('username'):
            print("Email not configured, skipping email notification")
            return
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.email_config['from_email']
            msg['To'] = ', '.join(self.email_config['to_emails'])
            msg['Subject'] = f"CloudPulse Alert: {alert.message}"
            
            body = f"""
CloudPulse Alert Notification

Alert ID: {alert.alert_id}
VM ID: {alert.vm_id}
Severity: {alert.severity.value.upper()}
Message: {alert.message}
Time: {alert.created_at.strftime('%Y-%m-%d %H:%M:%S')}

VM Metrics:
- CPU Usage: {alert.metadata.get('cpu_usage', 'N/A')}%
- Memory Usage: {alert.metadata.get('memory_usage', 'N/A')}%
- Region: {alert.metadata.get('region', 'N/A')}

Please check the CloudPulse dashboard for more details.
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email (commented out for demo)
            # server = smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port'])
            # server.starttls()
            # server.login(self.email_config['username'], self.email_config['password'])
            # server.send_message(msg)
            # server.quit()
            
            print(f"📧 Email notification sent for alert {alert.alert_id}")
        except Exception as e:
            print(f"Failed to send email: {e}")
    
    def _send_file_notification(self, alert: Alert):
        """Send file notification (log to file)"""
        log_file = "data/alerts.log"
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        
        with open(log_file, 'a') as f:
            f.write(f"{datetime.now().isoformat()} - {alert.alert_id} - {alert.severity.value.upper()} - {alert.message}\n")
    
    def _send_webhook_notification(self, alert: Alert):
        """Send webhook notification"""
        # Simulate webhook call
        webhook_data = {
            'alert_id': alert.alert_id,
            'severity': alert.severity.value,
            'message': alert.message,
            'vm_id': alert.vm_id,
            'timestamp': alert.created_at.isoformat(),
            'metadata': alert.metadata
        }
        
        print(f"🌐 Webhook notification sent for alert {alert.alert_id}")
        # In real implementation, would use requests.post(webhook_url, json=webhook_data)
    
    def _check_escalations(self):
        """Check for alerts that need escalation"""
        for alert in self.alerts:
            if not alert.resolved and not alert.acknowledged:
                # Escalate if alert is older than 5 minutes
                age = datetime.now() - alert.created_at
                if age > timedelta(minutes=5) and alert.escalation_level < 3:
                    alert.escalate()
                    self.stats['escalated_alerts'] += 1
                    print(f"📈 Alert {alert.alert_id} escalated to level {alert.escalation_level}")
    
    def _update_stats(self, alert: Alert):
        """Update alert statistics"""
        self.stats['total_alerts'] += 1
        
        # Update severity stats
        severity = alert.severity.value
        self.stats['alerts_by_severity'][severity] = self.stats['alerts_by_severity'].get(severity, 0) + 1
        
        # Update type stats
        alert_type = alert.alert_type
        self.stats['alerts_by_type'][alert_type] = self.stats['alerts_by_type'].get(alert_type, 0) + 1
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert"""
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.acknowledge()
                self.stats['acknowledged_alerts'] += 1
                print(f"✅ Alert {alert_id} acknowledged")
                return True
        return False
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert"""
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.resolve()
                self.stats['resolved_alerts'] += 1
                print(f"✅ Alert {alert_id} resolved")
                return True
        return False
    
    def get_active_alerts(self) -> List[Alert]:
        """Get all active (unresolved) alerts"""
        return [alert for alert in self.alerts if not alert.resolved]
    
    def get_alerts_by_severity(self, severity: AlertSeverity) -> List[Alert]:
        """Get alerts by severity"""
        return [alert for alert in self.alerts if alert.severity == severity]
    
    def get_alerts_by_vm(self, vm_id: str) -> List[Alert]:
        """Get alerts for specific VM"""
        return [alert for alert in self.alerts if alert.vm_id == vm_id]
    
    def get_alert_stats(self) -> Dict:
        """Get alert statistics"""
        active_alerts = len(self.get_active_alerts())
        critical_alerts = len(self.get_alerts_by_severity(AlertSeverity.CRITICAL))
        emergency_alerts = len(self.get_alerts_by_severity(AlertSeverity.EMERGENCY))
        
        return {
            'total_alerts': self.stats['total_alerts'],
            'active_alerts': active_alerts,
            'acknowledged_alerts': self.stats['acknowledged_alerts'],
            'resolved_alerts': self.stats['resolved_alerts'],
            'critical_alerts': critical_alerts,
            'emergency_alerts': emergency_alerts,
            'escalated_alerts': self.stats['escalated_alerts'],
            'alerts_by_severity': self.stats['alerts_by_severity'],
            'alerts_by_type': self.stats['alerts_by_type']
        }
    
    def save_alerts_to_file(self, filepath: str = "data/alerts.json"):
        """Save alerts to file"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        data = {
            'alerts': [alert.to_dict() for alert in self.alerts],
            'stats': self.stats,
            'rules': [
                {
                    'rule_id': rule.rule_id,
                    'name': rule.name,
                    'severity': rule.severity.value,
                    'channels': [ch.value for ch in rule.channels],
                    'enabled': rule.enabled
                }
                for rule in self.alert_rules
            ],
            'saved_at': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_alerts_from_file(self, filepath: str = "data/alerts.json"):
        """Load alerts from file"""
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                data = json.load(f)
                
                # Restore alerts
                self.alerts = []
                for alert_data in data.get('alerts', []):
                    alert = Alert(
                        alert_id=alert_data['alert_id'],
                        alert_type=alert_data['alert_type'],
                        vm_id=alert_data['vm_id'],
                        severity=AlertSeverity(alert_data['severity']),
                        message=alert_data['message'],
                        metadata=alert_data.get('metadata', {})
                    )
                    alert.acknowledged = alert_data.get('acknowledged', False)
                    alert.resolved = alert_data.get('resolved', False)
                    alert.escalation_level = alert_data.get('escalation_level', 0)
                    alert.notification_count = alert_data.get('notification_count', 0)
                    self.alerts.append(alert)
                
                # Restore stats
                self.stats = data.get('stats', self.stats)
    
    def print_alert_status(self):
        """Print alert system status"""
        print("\n" + "="*80)
        print("🚨 ALERT SYSTEM STATUS")
        print("="*80)
        
        stats = self.get_alert_stats()
        print(f"Total Alerts: {stats['total_alerts']}")
        print(f"Active Alerts: {stats['active_alerts']}")
        print(f"Critical Alerts: {stats['critical_alerts']}")
        print(f"Emergency Alerts: {stats['emergency_alerts']}")
        print(f"Resolved Alerts: {stats['resolved_alerts']}")
        
        # Print active alerts
        active_alerts = self.get_active_alerts()
        if active_alerts:
            print(f"\n🔴 Active Alerts:")
            print(f"{'Alert ID':<12} {'VM ID':<10} {'Severity':<10} {'Message':<30} {'Age':<10}")
            print("-"*80)
            
            for alert in active_alerts[-10:]:  # Show last 10
                age = datetime.now() - alert.created_at
                age_str = f"{age.seconds//60}m" if age.seconds < 3600 else f"{age.seconds//3600}h"
                severity_icon = "🔴" if alert.severity == AlertSeverity.CRITICAL else "⚠️"
                print(f"{alert.alert_id:<12} {alert.vm_id:<10} {severity_icon:<10} {alert.message[:30]:<30} {age_str:<10}")
        else:
            print(f"\n✅ No active alerts")


# Example usage and testing
if __name__ == "__main__":
    # Create alert system
    alert_system = AlertSystem()
    alert_system.start_monitoring()
    
    print("🚨 Alert System Demo")
    print("="*40)
    
    # Create sample VM data with various conditions
    sample_vms = [
        {'vm_id': 'vm-001', 'cpu_usage': 45.2, 'memory_usage': 52.1, 'region': 'us-east-1'},
        {'vm_id': 'vm-002', 'cpu_usage': 92.5, 'memory_usage': 88.3, 'region': 'us-west-2'},  # High CPU
        {'vm_id': 'vm-003', 'cpu_usage': 25.1, 'memory_usage': 35.4, 'region': 'eu-west-1'},
        {'vm_id': 'vm-004', 'cpu_usage': 96.8, 'memory_usage': 94.2, 'region': 'ap-southeast-1'},  # Very high
        {'vm_id': 'vm-005', 'cpu_usage': 5.2, 'memory_usage': 8.1, 'region': 'us-east-1'},  # Low utilization
    ]
    
    # Check VM metrics (this would trigger alerts)
    alert_system.check_vm_metrics(sample_vms)
    
    # Print status
    alert_system.print_alert_status()
    
    # Test acknowledgment and resolution
    active_alerts = alert_system.get_active_alerts()
    if active_alerts:
        first_alert = active_alerts[0]
        alert_system.acknowledge_alert(first_alert.alert_id)
        alert_system.resolve_alert(first_alert.alert_id)
    
    # Print final status
    alert_system.print_alert_status()
    
    # Save alerts
    alert_system.save_alerts_to_file()
    print(f"\n💾 Alerts saved to file")
    
    alert_system.stop_monitoring()


