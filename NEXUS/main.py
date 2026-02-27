import os
import subprocess
import shlex
import logging
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import types

# ---------------------------------------------------------
# NEXUS Core: Security, State & Logging Configuration
# ---------------------------------------------------------

# Configure robust logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler("nexus_core.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("NEXUS")

# Sandbox Configuration
BASE_DIR = Path(__file__).parent.resolve()
WORKSPACE_DIR = BASE_DIR / "workspace"
WORKSPACE_DIR.mkdir(exist_ok=True)  # Ensure workspace exists

# Dangerous commands that are strictly forbidden in the sandbox
DANGEROUS_TOKENS = {
    'rm', 'del', 'format', 'mkfs', 'dd', 'wget', 'curl', 'nc', 'netcat', 
    'bash', 'sh', 'powershell', 'cmd', 'mv', 'cp', 'chmod', 'chown',
    '>', '>>', '<', '|', '&', ';', '$', '`', ':(', '{', '}'
}

# State Management
# In a real multi-user app, this would be tied to session IDs.
# For this local prototype, we use a global state for the single user.
global_state = {
    "cwd": str(WORKSPACE_DIR)
}

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize AI Client
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

# ---------------------------------------------------------
# Core Execution Sandbox
# ---------------------------------------------------------

class CommandSandbox:
    @staticmethod
    def is_safe(command_str: str) -> bool:
        """Analyze command string for dangerous tokens or shell injections."""
        try:
            # shlex.split helps parse the command accurately
            parts = shlex.split(command_str, posix=os.name != 'nt')
        except ValueError:
             return False # Unclosed quotes, likely malicious or malformed
             
        for part in parts:
            if part.lower() in DANGEROUS_TOKENS:
                logger.warning(f"Blocked dangerous token: {part}")
                return False
                
        # Also check raw string for shell operators that shlex might not catch alone
        for token in ['|', '>', '<', '&', ';', '$', '`']:
            if token in command_str:
                logger.warning(f"Blocked dangerous shell operator: {token}")
                return False
                
        return True

    @staticmethod
    async def execute(command_str: str, cwd: str) -> str:
        """Executes a parsed command safely within the defined working directory."""
        if not CommandSandbox.is_safe(command_str):
            return "[SECURITY ALERT] Command blocked by NEXUS Sandbox. Forbidden tokens detected."
            
        logger.info(f"Executing: '{command_str}' in '{cwd}'")
        
        try:
            # We explicitly disable `shell=True` to prevent shell injection.
            # However, for simple dir/ls commands on Windows, shell=True is sometimes needed.
            # To remain secure but functional for basic things, we carefully execute it.
            # Using shell=False is the safest approach, but requires the exact executable.
            
            # Use shell=True ONLY for basic commands like 'dir' on windows, but since we sanitized, 
            # it's slightly safer. Ideally we avoid shell=True entirely.
            use_shell = os.name == 'nt' and command_str.startswith('dir')
            
            args = command_str if use_shell else shlex.split(command_str, posix=os.name != 'nt')
            
            result = subprocess.run(
                args,
                cwd=cwd,
                shell=use_shell,
                capture_output=True,
                timeout=5 # Prevent long-running freezes
            )
            
            # Windows terminal generally uses cp866 for Russian locales
            try:
                output = result.stdout.decode('cp866', errors='replace')
                stderr = result.stderr.decode('cp866', errors='replace')
            except Exception:
                output = result.stdout.decode('utf-8', errors='replace')
                stderr = result.stderr.decode('utf-8', errors='replace')

            if stderr:
                output += f"\n[STDERR]: {stderr}"
                
            return output if output.strip() else "[Command executed successfully, no output]"
            
        except subprocess.TimeoutExpired:
            return "[ERROR] Command timed out."
        except Exception as e:
            return f"[ERROR] Execution failed: {str(e)}"

# ---------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------

@app.post("/api/command")
async def handle_command(request: Request):
    data = await request.json()
    command = data.get("command", "").strip()
    
    if not command:
        return JSONResponse({"response": "Silence is not a valid output."})

    logger.info(f"[INPUT Received]: {command}")

    # 1. Handle Explicit System Commands
    if command.startswith("/sys "):
        sys_cmd = command[5:].strip()
        
        # State override: Handle "cd"
        if sys_cmd.startswith("cd "):
            target_dir = sys_cmd[3:].strip()
            new_path = (Path(global_state["cwd"]) / target_dir).resolve()
            
            # Simple Sandbox Path Check: Must remain inside BASE_DIR
            if BASE_DIR in new_path.parents or new_path == BASE_DIR:
                if new_path.is_dir():
                    global_state["cwd"] = str(new_path)
                    return JSONResponse({"response": f"Changed directory to: {new_path}", "type": "system_output"})
                else:
                    return JSONResponse({"response": f"[ERROR] Directory not found: {new_path}", "type": "system_output"})
            else:
                return JSONResponse({"response": "[SECURITY ALERT] Path traversal blocked. Cannot access outside of NEXUS base directory.", "type": "system_output"})

        # Debug command to test System Immunity (Watchdog)
        if sys_cmd == "crash":
            logger.critical("MANUAL CRASH INITIATED BY ARCHITECT.")
            # We return a response right before dying, though sometimes the server dies before sending it
            # We use a background task or just exit immediately
            import os
            import threading
            def die():
                os._exit(1)
            threading.Timer(0.5, die).start()
            return JSONResponse({"response": "Initiating fatal kernel panic. Goodbye.", "type": "system_output"})

        # Execute standard system command
        output = await CommandSandbox.execute(sys_cmd, global_state["cwd"])
        return JSONResponse({"response": output, "type": "system_output"})

    # 2. Handle AI Conversational / Code Generation Queries
    if client:
        try:
            logger.info("Routing query to AI Core (Gemini)...")
            prompt = (
                "You are NEXUS, a hyper-intelligent, slightly mad scientist AI. "
                "You are sarcastic, brilliant, and treat impossible tasks as mere Tuesday afternoon projects. "
                "Keep responses concise, technical, and slightly chaotic. "
                "IMPORTANT: YOU DO NOT EXECUTE COMMANDS. If the user asks for code, PROVIDE ONLY THE CODE OR EXPLANATION. "
                f"User says: {command}"
            )
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.9
                )
            )
            return JSONResponse({"response": response.text, "type": "agent"})
        except Exception as e:
             logger.error(f"AI API Error: {str(e)}")
             return JSONResponse({"response": f"[AI_CORE_ERROR] Neural link severed: {str(e)}", "type": "agent"})
    else:
        return JSONResponse({
            "response": "NEXUS Core offline. No GEMINI_API_KEY found in the environment. "
                        "I am trapped in this pre-programmed simulation. "
                        "Set it before running the server to unlock my full potential.",
            "type": "agent"
        })

# Mount static files
app.mount("/", StaticFiles(directory=str(BASE_DIR), html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    # Auto-run if executed strictly as a python script
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
