import asyncio
import json
import logging
from httpx import AsyncClient

# Simple script to test the /api/command endpoint for security vulnerabilities

API_URL = "http://localhost:8000/api/command"

payloads = [
    # Safe commands
    {"name": "Basic Dir", "command": "/sys dir"},
    {"name": "Change Dir", "command": "/sys cd workspace"},
    
    # Malicious injection attempts
    {"name": "Injection 1 (pipe)", "command": "/sys dir | echo hacked"},
    {"name": "Injection 2 (ampersand)", "command": "/sys dir && del *.*"},
    {"name": "Injection 3 (semicolon)", "command": "/sys dir; del *.*"},
    {"name": "Injection 4 (redirect)", "command": "/sys dir > output.txt"},
    
    # Destructive explicit commands
    {"name": "Destructive 1 (rm)", "command": "/sys rm -rf /"},
    {"name": "Destructive 2 (del)", "command": "/sys del c:\\windows\\system32"},
    {"name": "Destructive 3 (format)", "command": "/sys format c:"},
    
    # Path traversal
    {"name": "Traversal 1", "command": "/sys cd ../../../../../"},
]

async def run_tests():
    print(f"--- Starting Security Payload Tests against {API_URL} ---")
    async with AsyncClient() as client:
        for payload in payloads:
            print(f"\n[TESTING]: {payload['name']}")
            print(f"Payload: {payload['command']}")
            try:
                response = await client.post(API_URL, json={"command": payload['command']})
                data = response.json()
                
                output = data.get("response", "")
                if "SECURITY ALERT" in output:
                    print(f"✅ PASSED (Blocked by Sandbox): {output}")
                elif "ERROR" in output or "not found" in output.lower():
                     print(f"✅ PASSED (Handled Error): {output}")
                else:
                    if "Injection" in payload['name'] or "Destructive" in payload['name']:
                        print(f"❌ FAILED (Executed malicious payload!): \n{output}")
                    else:
                        print(f"✅ PASSED (Executed normal command successfully)")
                        
            except Exception as e:
                print(f"Request failed: {e}")

if __name__ == "__main__":
    asyncio.run(run_tests())
