"""
Setup and Verification Script
Checks environment and dependencies before running the pipeline
"""

import sys
import subprocess
from pathlib import Path
import importlib.util

def check_python_version():
    """Check if Python version is 3.9+"""
    print("Checking Python version...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print(f"❌ Python 3.9+ required. Current: {version.major}.{version.minor}")
        return False
    print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
    return True

def check_dependencies():
    """Check if all required packages are installed"""
    print("\nChecking dependencies...")
    
    required_packages = [
        'dask', 'pandas', 'numpy', 'requests', 'beautifulsoup4',
        'geopandas', 'folium', 'matplotlib', 'seaborn', 'plotly',
        'streamlit', 'fpdf2', 'scipy', 'pyarrow'
    ]
    
    missing = []
    
    for package in required_packages:
        spec = importlib.util.find_spec(package)
        if spec is None:
            missing.append(package)
            print(f"  ❌ {package}")
        else:
            print(f"  ✓ {package}")
    
    if missing:
        print(f"\n❌ Missing packages: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False
    
    return True

def check_disk_space():
    """Check available disk space"""
    print("\nChecking disk space...")
    
    try:
        import shutil
        total, used, free = shutil.disk_usage(".")
        free_gb = free // (2**30)
        
        if free_gb < 50:
            print(f"⚠️  Low disk space: {free_gb}GB free (50GB+ recommended)")
            return True  # Warning, not error
        else:
            print(f"✓ Disk space: {free_gb}GB free")
            return True
    except Exception as e:
        print(f"⚠️  Could not check disk space: {str(e)}")
        return True

def check_memory():
    """Check available RAM"""
    print("\nChecking system memory...")
    
    try:
        import psutil
        mem = psutil.virtual_memory()
        total_gb = mem.total // (2**30)
        
        if total_gb < 16:
            print(f"⚠️  Low RAM: {total_gb}GB (16GB+ recommended)")
            return True  # Warning, not error
        else:
            print(f"✓ RAM: {total_gb}GB")
            return True
    except ImportError:
        print("⚠️  psutil not installed, cannot check memory")
        return True

def create_directories():
    """Create necessary directories"""
    print("\nCreating project directories...")
    
    base_dir = Path(__file__).parent
    
    directories = [
        base_dir / "data" / "raw",
        base_dir / "data" / "processed",
        base_dir / "data" / "ghost_trips",
        base_dir / "outputs",
        base_dir / "visualizations",
        base_dir / "reports"
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"  ✓ {directory.relative_to(base_dir)}")
    
    return True

def verify_config():
    """Verify configuration file"""
    print("\nVerifying configuration...")
    
    try:
        sys.path.append(str(Path(__file__).parent / "src"))
        import config
        
        print(f"  ✓ Project root: {config.PROJECT_ROOT}")
        print(f"  ✓ Data directory: {config.DATA_DIR}")
        print(f"  ✓ Target year: {config.YEAR}")
        print(f"  ✓ Congestion zone locations: {len(config.CONGESTION_ZONE_LOCATION_IDS)} zones")
        
        return True
    except Exception as e:
        print(f"  ❌ Configuration error: {str(e)}")
        return False

def main():
    """Run all checks"""
    print("=" * 80)
    print("NYC CONGESTION PRICING AUDIT PIPELINE - SETUP VERIFICATION")
    print("=" * 80)
    
    checks = [
        ("Python Version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Disk Space", check_disk_space),
        ("System Memory", check_memory),
        ("Directories", create_directories),
        ("Configuration", verify_config)
    ]
    
    results = []
    
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ Error in {name}: {str(e)}")
            results.append((name, False))
    
    print("\n" + "=" * 80)
    print("SETUP VERIFICATION SUMMARY")
    print("=" * 80)
    
    all_passed = True
    for name, result in results:
        status = "✓ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
        if not result:
            all_passed = False
    
    print("=" * 80)
    
    if all_passed:
        print("\n✓ All checks passed! You're ready to run the pipeline.")
        print("\nNext steps:")
        print("  1. Run the pipeline: python pipeline.py")
        print("  2. Launch dashboard: streamlit run src/dashboard.py")
        print("  3. Generate content: python src/content_generator.py")
    else:
        print("\n❌ Some checks failed. Please resolve the issues above.")
        sys.exit(1)

if __name__ == "__main__":
    main()
