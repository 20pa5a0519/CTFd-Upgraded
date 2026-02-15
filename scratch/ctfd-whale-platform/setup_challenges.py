"""
Setup script to register all vulnerable banking challenges in CTFd.
Run inside the CTFd container or from host with API access.

Usage: python setup_challenges.py [CTFD_URL] [API_TOKEN]
"""
import requests
import sys

CTFD_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
TOKEN = sys.argv[2] if len(sys.argv) > 2 else ""

CHALLENGES = [
    {
        "name": "SecureBank Web",
        "category": "Web Exploitation",
        "description": """🏦 **SecureBank** — Secure Online Banking Portal

A modern web banking application with *several* security flaws. Your mission is to find and exploit each vulnerability to capture the flags.

**Target:** Access the banking portal and look for weaknesses.
**Hints:**
- Can you bypass the login?
- What happens when you inspect other accounts?
- Are there any hidden endpoints?

**6 flags hidden** — each worth partial credit.
Difficulty: ⭐⭐ Easy to ⭐⭐⭐ Medium""",
        "value": 500,
        "initial": 500,
        "decay": 50,
        "minimum": 100,
        "docker_image": "securebank-web",
        "redirect_type": "direct",
        "redirect_port": 80,
        "memory_limit": "128m",
        "cpu_limit": 0.5,
    },
    {
        "name": "PayFlow API",
        "category": "API Security",
        "description": """🔗 **PayFlow API** — REST Banking API Service

A RESTful banking API with comprehensive documentation. But the developers made critical security mistakes in the API design.

**Target:** Explore the API endpoints and find authorization flaws.
**Hints:**
- Read the API docs at the root URL
- Try accessing resources that don't belong to you
- The authentication might be forgeable
- Some endpoints lack rate limiting

**6 flags hidden** — OWASP API Security Top 10 focused.
Difficulty: ⭐⭐⭐ Medium to ⭐⭐⭐⭐ Hard""",
        "value": 600,
        "initial": 600,
        "decay": 40,
        "minimum": 150,
        "docker_image": "payflow-api",
        "redirect_type": "direct",
        "redirect_port": 80,
        "memory_limit": "128m",
        "cpu_limit": 0.5,
    },
    {
        "name": "MobilePay Backend",
        "category": "Mobile Security",
        "description": """📱 **MobilePay** — Mobile Banking API Backend

The backend API for a mobile banking app. Designed for speed, not security.

**Target:** Analyze the API responses, headers, and authentication mechanism.
**Hints:**
- Check the response headers carefully after login
- The "encryption" is suspicious
- Some admin endpoints forgot auth checks
- How are sessions serialized?

**6 flags hidden** — Mobile OWASP Top 10 focused.
Difficulty: ⭐⭐⭐ Medium to ⭐⭐⭐⭐ Hard""",
        "value": 550,
        "initial": 550,
        "decay": 45,
        "minimum": 120,
        "docker_image": "mobilepay-backend",
        "redirect_type": "direct",
        "redirect_port": 80,
        "memory_limit": "128m",
        "cpu_limit": 0.5,
    },
    {
        "name": "CryptVault",
        "category": "Advanced Exploitation",
        "description": """🔐 **CryptVault** — Secure Digital Vault

An advanced banking vault application with complex features. Multiple attack surfaces for experienced hackers.

**Target:** Login (analyst/analyst123) and explore the vault features.
**Hints:**
- What format does the import feature accept?
- Where does the file download endpoint actually read from?
- What template engine renders your display name?
- Can you upload anything?

**6 flags hidden** — Advanced exploitation techniques required.
Difficulty: ⭐⭐⭐⭐ Hard""",
        "value": 700,
        "initial": 700,
        "decay": 30,
        "minimum": 200,
        "docker_image": "cryptvault",
        "redirect_type": "direct",
        "redirect_port": 80,
        "memory_limit": "128m",
        "cpu_limit": 0.5,
    },
    {
        "name": "LegacyCore Banking",
        "category": "Forensics & Misc",
        "description": """🏛️ **LegacyCore** — Legacy Banking Management System

An old banking system that was never properly secured. Classic vulnerabilities from a bygone era.

**Target:** Find your way into the system and escalate privileges.
**Hints:**
- Legacy systems often have default credentials
- Check robots.txt
- How is your role stored?
- Can you read files from the server?

**6 flags hidden** — Beginner-friendly, great for warming up.
Difficulty: ⭐⭐ Easy to ⭐⭐⭐ Medium""",
        "value": 450,
        "initial": 450,
        "decay": 60,
        "minimum": 80,
        "docker_image": "legacycore",
        "redirect_type": "direct",
        "redirect_port": 80,
        "memory_limit": "128m",
        "cpu_limit": 0.5,
    },
]

def get_session():
    """Login and get session with CSRF token."""
    s = requests.Session()
    r = s.get(f"{CTFD_URL}/login")
    # Extract nonce
    import re
    nonce = re.search(r'name="nonce" value="([^"]+)"', r.text)
    if nonce:
        nonce = nonce.group(1)
    else:
        print("Could not find nonce. Is CTFd running?")
        sys.exit(1)
    
    s.post(f"{CTFD_URL}/login", data={
        "name": "sai_udiga",
        "password": "sai_udiga",
        "nonce": nonce,
    })
    return s

def create_challenge(s, challenge):
    """Create a dynamic_docker challenge via CTFd API."""
    # Get fresh nonce
    r = s.get(f"{CTFD_URL}/admin/challenges/new")
    import re
    nonce = re.search(r'name="nonce" value="([^"]+)"', r.text)
    nonce = nonce.group(1) if nonce else ""

    data = {
        "name": challenge["name"],
        "category": challenge["category"],
        "description": challenge["description"],
        "value": challenge["value"],
        "initial": challenge["initial"],
        "decay": challenge["decay"],
        "minimum": challenge["minimum"],
        "docker_image": challenge["docker_image"],
        "redirect_type": challenge["redirect_type"],
        "redirect_port": challenge["redirect_port"],
        "memory_limit": challenge.get("memory_limit", "128m"),
        "cpu_limit": challenge.get("cpu_limit", 0.5),
        "type": "dynamic_docker",
        "state": "visible",
        "nonce": nonce,
    }

    r = s.post(f"{CTFD_URL}/api/v1/challenges", json=data,
               headers={"Content-Type": "application/json", "CSRF-Token": nonce})
    
    if r.status_code == 200:
        result = r.json()
        if result.get("success"):
            print(f"  ✅ Created: {challenge['name']} (ID: {result['data']['id']})")
            return True
        else:
            print(f"  ❌ Failed: {challenge['name']} - {result}")
    else:
        print(f"  ❌ HTTP {r.status_code}: {challenge['name']}")
    return False

def main():
    print("🏦 Banking CTF Challenge Setup")
    print("=" * 40)
    print(f"CTFd URL: {CTFD_URL}")
    print()

    s = get_session()
    print("✅ Logged into CTFd\n")

    created = 0
    for ch in CHALLENGES:
        if create_challenge(s, ch):
            created += 1

    print(f"\n{'=' * 40}")
    print(f"✅ Created {created}/{len(CHALLENGES)} challenges")
    print("\nDon't forget to verify them in the Admin Panel!")

if __name__ == "__main__":
    main()
