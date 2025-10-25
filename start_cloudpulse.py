"""
CloudPulse - Single Unified Mode Launcher
This is the ONLY way to run CloudPulse - everything is in one unified dashboard
"""

import os
import sys
import subprocess

def main():
    """Start CloudPulse in unified dashboard mode"""
    print("☁️" + "="*58 + "☁️")
    print("🚀 CLOUDPULSE - INTELLIGENT CLOUD VM OPTIMIZATION")
    print("☁️" + "="*58 + "☁️")
    print()
    print("🎯 SINGLE UNIFIED MODE - NO OTHER OPTIONS")
    print("   Everything you need is in one dashboard")
    print()
    print("📋 Configure in Dashboard:")
    print("   • Number of VMs (5-50)")
    print("   • Scheduling intervals (optimization/monitoring)")
    print("   • Simulation timing (1x to 10x speed)")
    print("   • AWS regions for VM distribution")
    print("   • Load balancer algorithms")
    print("   • Alert thresholds")
    print()
    print("🤖 Automatic Features:")
    print("   • K-Means clustering for VM pre-grouping")
    print("   • NSGA-II multi-objective optimization")
    print("   • Enhanced migration suggestions with merged insights")
    print("   • Live VM migrations with performance predictions")
    print("   • Blockchain logging of all actions")
    print("   • Real-time alert generation")
    print("   • Performance monitoring")
    print()
    print("🌐 Starting Streamlit Dashboard...")
    print("   URL: http://localhost:8501")
    print("   Configure everything in the sidebar")
    print("   System runs automatically with your settings")
    print("   Dashboard will open automatically in your browser")
    print()
    print("="*60)
    
    # Set environment variables
    os.environ['OMP_NUM_THREADS'] = '1'
    
    try:
        # Start the Streamlit dashboard
        subprocess.run([sys.executable, "-m", "streamlit", "run", "dashboard.py", "--server.port", "8501", "--server.address", "localhost"])
        
    except KeyboardInterrupt:
        print("\n🛑 CloudPulse stopped by user")
    except Exception as e:
        print(f"❌ Error starting CloudPulse: {e}")
        print("Make sure all dependencies are installed:")
        print("pip install -r requirements.txt")

if __name__ == "__main__":
    main()
