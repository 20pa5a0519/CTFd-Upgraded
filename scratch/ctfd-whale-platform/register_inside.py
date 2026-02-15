"""Register challenges from inside CTFd container using internal API."""
import sys, os
sys.path.insert(0, '/opt/CTFd')
os.chdir('/opt/CTFd')

from CTFd import create_app
from CTFd.models import db, Challenges

app = create_app()

CHALLENGES = [
    {"name": "SecureBank Web", "category": "Web Exploitation",
     "description": "Web banking app with SQL injection, XSS, IDOR, CSRF vulnerabilities. 6 flags hidden. Find and exploit each vulnerability!",
     "value": 500, "initial": 500, "decay": 50, "minimum": 100,
     "docker_image": "securebank-web", "redirect_type": "direct", "redirect_port": 80,
     "memory_limit": "128m", "cpu_limit": 0.5},
    {"name": "PayFlow API", "category": "API Security",
     "description": "REST API banking service with BOLA, JWT flaws, mass assignment, SSRF. Explore the API docs at root URL. 6 flags hidden.",
     "value": 600, "initial": 600, "decay": 40, "minimum": 150,
     "docker_image": "payflow-api", "redirect_type": "direct", "redirect_port": 80,
     "memory_limit": "128m", "cpu_limit": 0.5},
    {"name": "MobilePay Backend", "category": "Mobile Security",
     "description": "Mobile banking API with hardcoded keys, weak encryption, pickle deserialization. 6 flags hidden.",
     "value": 550, "initial": 550, "decay": 45, "minimum": 120,
     "docker_image": "mobilepay-backend", "redirect_type": "direct", "redirect_port": 80,
     "memory_limit": "128m", "cpu_limit": 0.5},
    {"name": "CryptVault", "category": "Advanced Exploitation",
     "description": "Advanced vault with XXE, command injection, path traversal, SSTI, file upload. Login: analyst/analyst123. 6 flags hidden.",
     "value": 700, "initial": 700, "decay": 30, "minimum": 200,
     "docker_image": "cryptvault", "redirect_type": "direct", "redirect_port": 80,
     "memory_limit": "128m", "cpu_limit": 0.5},
    {"name": "LegacyCore Banking", "category": "Forensics",
     "description": "Legacy banking system with default credentials, LFI, cookie tampering, directory listing. 6 flags hidden.",
     "value": 450, "initial": 450, "decay": 60, "minimum": 80,
     "docker_image": "legacycore", "redirect_type": "direct", "redirect_port": 80,
     "memory_limit": "128m", "cpu_limit": 0.5},
]

with app.app_context():
    from CTFd.plugins.ctfd_whale.models import DynamicDockerChallenge
    for ch in CHALLENGES:
        existing = Challenges.query.filter_by(name=ch['name']).first()
        if existing:
            print(f"SKIP: {ch['name']} already exists (ID: {existing.id})")
            continue
        challenge = DynamicDockerChallenge(
            name=ch['name'], category=ch['category'], description=ch['description'],
            value=ch['value'], initial=ch['initial'], decay=ch['decay'], minimum=ch['minimum'],
            docker_image=ch['docker_image'], redirect_type=ch['redirect_type'],
            redirect_port=ch['redirect_port'], memory_limit=ch['memory_limit'],
            cpu_limit=ch['cpu_limit'], type='dynamic_docker', state='visible'
        )
        db.session.add(challenge)
        db.session.commit()
        print(f"OK: {ch['name']} (ID: {challenge.id})")
    print("DONE")
