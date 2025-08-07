import os
from daytona import Daytona, DaytonaConfig

def test_auth():
    try:
        config = DaytonaConfig(
            api_key=os.getenv('DAYTONA_API_KEY'),
            api_url=os.getenv('DAYTONA_API_URL'),
            target=os.getenv('DAYTONA_TARGET')
        )
        daytona = Daytona(config)
        
        # Try to list existing sandboxes to test authentication
        print("Testing Daytona authentication...")
        sandboxes = daytona.list()
        print(f"Authentication successful! Found {len(sandboxes)} sandboxes.")
        
        for sandbox in sandboxes:
            print(f"- Sandbox ID: {sandbox.id}, State: {sandbox.state}")
            
    except Exception as e:
        print(f"Authentication test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_auth()