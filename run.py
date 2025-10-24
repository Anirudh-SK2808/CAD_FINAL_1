"""
CloudPulse Simple Launcher
Essential modes only - clean and simple
"""

import os
import sys
import subprocess
import json
import webbrowser
import time

def main():
    """Unified CloudPulse Launcher - Single Mode Only"""
    print("☁️ CloudPulse - Intelligent Cloud VM Optimization")
    print("=" * 60)
    print("🚀 UNIFIED DASHBOARD MODE")
    print("=" * 60)
    print("This is the ONLY mode available.")
    print("Everything you need is in the unified dashboard:")
    print()
    print("📋 What you can configure:")
    print("   ✅ Number of VMs (5-50)")
    print("   ✅ Scheduling (optimization/monitoring intervals)")
    print("   ✅ Simulation timing (1x to 10x speed)")
    print("   ✅ AWS regions for VM distribution")
    print("   ✅ Load balancer algorithms")
    print("   ✅ Alert thresholds")
    print()
    print("🎯 What happens automatically:")
    print("   ✅ All actions logged to blockchain")
    print("   ✅ AI optimization and clustering")
    print("   ✅ Live VM migrations")
    print("   ✅ Real-time alert generation")
    print("   ✅ Performance monitoring")
    print()
    print("🌐 Starting Unified Dashboard...")
    print("   Dashboard will open at: http://localhost:8501")
    print("   Configure everything in the sidebar")
    print("   System runs with your settings automatically")
    print()
    
    # Set environment variable to avoid KMeans warning
    os.environ['OMP_NUM_THREADS'] = '1'
    
    try:
        # Start the unified dashboard
        subprocess.run([sys.executable, "main.py"])
        
    except KeyboardInterrupt:
        print("\n🛑 System stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
