import subprocess
import sys
import os
import shutil

def run_command(command, description):
    print(f"--- {description} ---")
    try:
        subprocess.check_call(command, shell=True)
        print(f"Successfully completed: {description}\n")
    except subprocess.CalledProcessError as e:
        print(f"Error during: {description}")
        print(f"Command failed with return code {e.returncode}\n")
        return False
    return True

def check_ollama():
    print("--- Checking for Ollama ---")
    if shutil.which("ollama"):
        print("Ollama is installed (found in PATH).\n")
        return "ollama"
    
    # Common Windows install paths
    possible_paths = [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe"),
        os.path.join(os.environ.get("ProgramFiles", ""), "Ollama", "ollama.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Ollama", "ollama.exe"),
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            print(f"Ollama is installed (found at {path}).\n")
            return path

    print("Ollama not found.")
    print("Please download and install it from https://ollama.com\n")
    return None

def print_header(title):
    print("\n" + "="*50)
    print(f" {title}")
    print("="*50 + "\n")

def initialize():
    print_header("Initializing Gemma-Flow Translator")
    
    # 1. Python Dependencies
    run_command([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], "Installing requirements")
    
    # 2. Ollama
    ollama_path = check_ollama()
    if ollama_path:
        run_command(f'"{ollama_path}" pull gemma3:1b', "Pulling gemma3:1b model")
    else:
        print("NOTE: Ollama not found. The app will use Online Fallback until Ollama is installed.")
    
    print("\nInitialization Complete!")
    print("To start the app: python setup.py --run")
    print("To build EXE:     python setup.py --build")
    print("To stop all:      python setup.py --stop")

def build_exe():
    print_header("Building Standalone Executable")
    if not os.path.exists("icon.png"):
        print("Error: icon.png required for build.")
        return

    run_command([sys.executable, "-m", "pip", "install", "pyinstaller"], "Installing PyInstaller")
    
    sep = ";" if os.name == 'nt' else ":"
    cmd = [
        "pyinstaller", "--noconsole", "--onefile", "--clean",
        f'--add-data="icon.png{sep}."',
        "--name=GemmaFlow", "main.py"
    ]
    
    if run_command(" ".join(cmd), "Compiling"):
        print(f"\nSUCCESS: EXE created in 'dist' folder.")

def run_app():
    print_header("Starting Gemma-Flow Translator")
    subprocess.Popen([sys.executable, "main.py"], creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == 'nt' else 0)

def stop_app():
    print_header("Stopping All Processes")
    if os.name == 'nt':
        # Kill GemmaFlow EXE
        subprocess.run("taskkill /F /IM GemmaFlow.exe /T", shell=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        # Kill Python instances running main.py
        # Using powershell for specific filtering
        cmd = 'powershell "Get-CimInstance Win32_Process -Filter \\"name = \'python.exe\' AND CommandLine LIKE \'%main.py%\'\\" | Stop-Process -Force"'
        subprocess.run(cmd, shell=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        # Kill Ollama
        subprocess.run("taskkill /F /IM ollama.exe /T", shell=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        print("Done. Stopped GemmaFlow, Python instances, and Ollama.")
    else:
        # Cross-platform basic kill
        subprocess.run("pkill -f main.py", shell=True)
        subprocess.run("pkill ollama", shell=True)
        print("Sent termination signals to processes.")

if __name__ == "__main__":
    if "--build" in sys.argv:
        build_exe()
    elif "--run" in sys.argv:
        run_app()
    elif "--stop" in sys.argv:
        stop_app()
    elif "--setup" in sys.argv:
        initialize()
    else:
        # Default to setup if no args
        initialize()
