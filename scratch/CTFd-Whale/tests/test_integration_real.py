import docker
import time
import requests

def test_deploy_banking_app():
    print("Testing deployment of 'vulnerable-bank'...")
    
    client = docker.from_env()
    
    # 1. Start Container
    try:
        container = client.containers.run(
            "vulnerable-bank:latest",
            detach=True,
            ports={'80/tcp': None}, # Bind to random port
            environment={'FLAG': 'ctf{integration_test_flag}'}
        )
        
        print(f"Container started: {container.short_id}")
        
        # 2. Get Details
        container.reload()
        port_data = container.attrs['NetworkSettings']['Ports']['80/tcp'][0]
        host_port = port_data['HostPort']
        host_ip = port_data['HostIp'] or 'localhost'
        
        print(f"Redirect Info: {host_ip}:{host_port}")
        
        # 3. Verify Connection
        url = f"http://localhost:{host_port}/login"
        print(f"Checking URL: {url}")
        
        # Wait a sec for app to be ready
        time.sleep(2)
        
        response = requests.get(url)
        if response.status_code == 200:
            print("SUCCESS: Vulnerable App is reachable!")
        else:
            print(f"FAILURE: App returned status {response.status_code}")
            
    except Exception as e:
        print(f"ERROR: {e}")
    finally:
        # 4. Stop/Remove
        if 'container' in locals():
            print("Stopping container...")
            container.stop()
            container.remove()
            print("Container removed.")

if __name__ == "__main__":
    test_deploy_banking_app()
