"""Create a dynamic_docker challenge using CTFd's internal Python API."""
import sys
import os
import importlib
sys.path.insert(0, '/opt/CTFd')
os.chdir('/opt/CTFd')

from CTFd import create_app

app = create_app()

with app.app_context():
    from CTFd.models import db
    
    # Import the whale plugin's models using importlib (directory has hyphen)
    whale_models = importlib.import_module('CTFd.plugins.ctfd-whale.models')
    DynamicDockerChallenge = whale_models.DynamicDockerChallenge
    
    # Check if challenge already exists
    existing = DynamicDockerChallenge.query.filter_by(name="Vulnerable Bank").first()
    if existing:
        print(f"Challenge 'Vulnerable Bank' already exists with ID: {existing.id}")
        sys.exit(0)
    
    # Create the challenge
    challenge = DynamicDockerChallenge(
        name="Vulnerable Bank",
        description="A vulnerable banking application. Find the hidden flag!\n\n"
                    "Login to the bank, explore the application, and discover the "
                    "security vulnerability to retrieve the flag.\n\n"
                    "**Click 'Boot a instance' to start your personal challenge container.**",
        category="Web",
        value=500,
        initial=500,
        decay=10,
        minimum=100,
        state="visible",
        docker_image="vulnerable-bank",
        redirect_type="direct",
        redirect_port=80,
        memory_limit="128m",
        cpu_limit=0.5,
    )
    
    db.session.add(challenge)
    db.session.commit()
    
    print(f"Challenge created successfully!")
    print(f"  ID: {challenge.id}")
    print(f"  Name: {challenge.name}")
    print(f"  Category: {challenge.category}")
    print(f"  Docker Image: {challenge.docker_image}")
    print(f"  Redirect Port: {challenge.redirect_port}")
    print(f"  State: {challenge.state}")
