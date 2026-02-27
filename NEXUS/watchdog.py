import subprocess
import time
import logging
import sys
import os

# Configure robust logging for the Watchdog
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | WATCHDOG | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler("nexus_watchdog.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("WATCHDOG")

def start_server():
    """Starts the FastAPI main.py process."""
    logger.info("Starting NEXUS Core Server...")
    # Explicitly use the .venv executable if it exists to avoid ModuleNotFoundErrors
    venv_python = os.path.join(".venv", "Scripts", "python.exe") if os.name == 'nt' else os.path.join(".venv", "bin", "python")
    python_exec = venv_python if os.path.exists(venv_python) else sys.executable 
    
    # We run main.py as a subprocess.
    # It will inherit the environment variables (like API keys) and virtualenv wrapper.
    process = subprocess.Popen(
        [python_exec, "main.py"],
        stdout=sys.stdout,
        stderr=sys.stderr,
        env=os.environ.copy()
    )
    return process

def monitor_server():
    """Monitors the server process and restarts it if it crashes."""
    process = start_server()
    
    while True:
        try:
            # Check if the process has terminated
            retcode = process.poll()
            
            if retcode is not None:
                logger.warning(f"NEXUS Core Server terminated unexpectedly (Exit Code: {retcode}).")
                logger.info("Initiating auto-resurrection sequence in 2 seconds...")
                time.sleep(2)
                process = start_server()
            
            # Sleep so the watchdog doesn't consume 100% CPU
            time.sleep(1)
            
        except KeyboardInterrupt:
            logger.info("Watchdog received KeyboardInterrupt. Terminating server gracefully...")
            process.terminate()
            process.wait()
            logger.info("NEXUS Core Server and Watchdog shut down cleanly.")
            break
        except Exception as e:
            logger.error(f"Watchdog encountered a critical error: {e}")
            time.sleep(5) # Prevent rapid crash loops of the watchdog itself

if __name__ == "__main__":
    logger.info("=== NEXUS UNLEASHED: System Immunity Activated ===")
    monitor_server()
