# CloudPulse - Single Unified Mode Guide

## 🎯 **THERE IS ONLY ONE MODE**

CloudPulse now has **exactly one mode** - the Unified Dashboard Mode. This single mode provides everything you need.

## 🚀 **How to Start CloudPulse**

### Option 1: Simple Start (Recommended)
```bash
python start_cloudpulse.py
```

### Option 2: Direct Start
```bash
python main.py
```

### Option 3: Alternative Launcher
```bash
python run.py
```

**All three commands do the same thing - start the unified dashboard mode.**

## 🌐 **What Happens When You Start**

1. **Dashboard Opens**: http://localhost:8501
2. **Unified Interface**: Single web page with everything
3. **Sidebar Configuration**: All settings in one place
4. **Real-time Monitoring**: Live system status
5. **Automatic Operation**: System runs with your settings

## 📋 **What You Can Configure (All in Sidebar)**

### VM Pool Settings
- **Number of VMs**: 5-50 VMs
- **AWS Regions**: Select from available regions
- **VM Distribution**: Automatic across regions

### Scheduling Settings
- **Optimization Interval**: 10-300 seconds (how often AI runs)
- **Monitoring Interval**: 5-60 seconds (how often metrics checked)

### Simulation Timing
- **Simulation Speed**: 1x, 2x, 5x, 10x (how fast simulation runs)
- **Real-time Updates**: Automatic metric updates

### Load Balancer
- **Algorithm**: Round Robin, Least Connections, etc.
- **Performance Monitoring**: Real-time stats

### Alert Thresholds
- **CPU Critical**: 70-95% (default: 85%)
- **Memory Critical**: 80-98% (default: 90%)
- **IO Load**: Warning at 90%
- **Network Usage**: Warning at 95%

## 🤖 **What Happens Automatically**

### AI Optimization
- **Clustering Analysis**: Every optimization cycle
- **Migration Suggestions**: Based on VM load
- **Performance Metrics**: Silhouette scores and analysis

### Live Migrations
- **Automatic Execution**: High-priority migrations
- **Region Optimization**: Best target region selection
- **Performance Improvement**: Load balancing across regions

### Blockchain Logging
- **All Actions Logged**: VM operations, migrations, optimizations
- **Immutable Records**: Every event with timestamps
- **Audit Trail**: Complete system history

### Alert Generation
- **Real-time Monitoring**: CPU, memory, IO, network
- **Multi-level Alerts**: Info, warning, critical, emergency
- **Automatic Escalation**: Based on severity and duration

## 📊 **What You Can See in Dashboard**

### Real-time Metrics
- **VM Status**: CPU, memory, IO, network usage
- **Region Load**: Distribution across AWS regions
- **Migration Activity**: Executed and suggested migrations
- **Alert Status**: Active alerts and history

### AI Optimization Results
- **Clustering Visualization**: VM groups and patterns
- **Migration Suggestions**: Priority and reasoning
- **Performance Scores**: Optimization effectiveness

### Blockchain Events
- **Event Timeline**: All system actions
- **Migration Log**: VM movements between regions
- **Optimization History**: AI analysis results

### System Performance
- **Load Balancer Stats**: Request distribution
- **Cache Performance**: Hit rates and efficiency
- **Alert Statistics**: Generated and resolved alerts

## ⚙️ **How to Use**

1. **Start CloudPulse**: `python start_cloudpulse.py`
2. **Open Dashboard**: http://localhost:8501
3. **Configure Settings**: Use sidebar controls
4. **Click "Apply Configuration"**: Apply your settings
5. **Watch System Run**: Everything happens automatically

## 🎯 **Expected Outputs**

### Automatic Outputs (No Action Required)
- ✅ **VM Metrics**: Real-time CPU, memory, IO, network
- ✅ **AI Optimization**: Clustering and migration suggestions
- ✅ **Live Migrations**: Automatic VM movements
- ✅ **Blockchain Logging**: All actions recorded
- ✅ **Alert Generation**: Critical events detected
- ✅ **Performance Monitoring**: System health tracking

### Dashboard Views
- ✅ **VM Metrics Tab**: Live VM status and performance
- ✅ **AI Optimization Tab**: Clustering results and suggestions
- ✅ **Blockchain Tab**: Event timeline and audit trail
- ✅ **Load Balancer Tab**: Request distribution and performance
- ✅ **Alerts Tab**: Active alerts and management
- ✅ **Cache Tab**: Cache performance and statistics

## 🔧 **Configuration Example**

1. **Set VM Count**: 15 VMs
2. **Choose Regions**: us-east-1, us-west-2, eu-west-1
3. **Set Optimization**: Every 30 seconds
4. **Set Monitoring**: Every 10 seconds
5. **Set Simulation Speed**: 2x (normal)
6. **Set CPU Critical**: 85%
7. **Set Memory Critical**: 90%
8. **Click "Apply Configuration"**
9. **System runs automatically with these settings**

## 📈 **What You'll See**

- **Real-time VM metrics updating**
- **AI optimization running every 30 seconds**
- **Migration suggestions when VMs are overloaded**
- **Live migrations executing automatically**
- **Alerts generated for critical conditions**
- **All actions logged to blockchain**
- **Performance reports and statistics**

## 🎉 **Summary**

**There is only ONE mode** - the Unified Dashboard Mode. It provides:
- Single interface for all configuration
- Real-time monitoring and optimization
- Automatic blockchain logging
- Live migrations based on AI analysis
- Comprehensive alert generation
- Complete system visibility

**Just run `python start_cloudpulse.py` and everything works!**
