import os
import sys
import subprocess
import shutil
from datetime import datetime

def build_release():
    # 1. Get Version
    version = input("Enter version number (e.g., 1.0.0): ").strip()
    if not version:
        print("Version is required.")
        return

    project_dir = os.path.dirname(os.path.abspath(__file__))
    dist_dir = os.path.join(project_dir, "dist")
    release_dir = os.path.join(project_dir, "Releases", f"v{version}")
    
    # 2. Clean previous build
    if os.path.exists(dist_dir):
        shutil.rmtree(dist_dir)
    
    print(f"Building version {version}...")
    
    # 3. Run PyInstaller
    # Using sys.executable to ensure we use the current python environment
    work_dir = os.path.join(project_dir, "build")
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconsole",
        "--onefile",
        "--name", "GraphEmailCleaner",
        "--hidden-import=azure.identity",
        "--hidden-import=tkcalendar",
        "--distpath", dist_dir,
        "--workpath", work_dir,
        "--specpath", project_dir,
        os.path.join(project_dir, "graph_email_cleaner.py")
    ]
    
    try:
        subprocess.check_call(cmd)
    except subprocess.CalledProcessError as e:
        print(f"Build failed: {e}")
        return

    # 4. Organize Release
    if not os.path.exists(release_dir):
        os.makedirs(release_dir)
    
    exe_path = os.path.join(dist_dir, "GraphEmailCleaner.exe")
    if os.path.exists(exe_path):
        shutil.copy2(exe_path, release_dir)
        print(f"Successfully created release at: {release_dir}")
        
        # Create a simple info file
        with open(os.path.join(release_dir, "release_info.txt"), "w") as f:
            f.write(f"Version: {version}\n")
            f.write(f"Build Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"File: GraphEmailCleaner.exe\n")
            
        # Open the folder
        os.startfile(release_dir)
    else:
        print("Error: EXE file not found after build.")

if __name__ == "__main__":
    build_release()
