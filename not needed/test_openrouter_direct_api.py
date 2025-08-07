import requests
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('backend/.env')

# Get API key from environment
api_key = os.getenv('OPENROUTER_API_KEY')

if not api_key:
    print("Error: OPENROUTER_API_KEY not found in environment variables")
    exit(1)

print(f"Using API key: {api_key[:10]}...{api_key[-4:]}")

# Test with horizon-beta (free model)
response = requests.post(
    url="https://openrouter.ai/api/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {api_key}",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "AI Chat Application",
        "Content-Type": "application/json"
    },
    data=json.dumps({
        "model": "openrouter/horizon-beta",  # Free model
        "messages": [
            {
                "role": "user",
                "content": "What is the meaning of life?"
            }
        ]
    })
)

print(f"Status Code: {response.status_code}")
print(f"Response Headers: {dict(response.headers)}")
print(f"Response Text: {response.text}")

if response.status_code == 200:
    try:
        response_json = response.json()
        print(f"Response JSON: {json.dumps(response_json, indent=2)}")
        if 'choices' in response_json and len(response_json['choices']) > 0:
            print(f"\nActual Response: {response_json['choices'][0]['message']['content']}")
    except json.JSONDecodeError:
        print("Failed to decode JSON response")
else:
    print(f"Error: {response.status_code} - {response.text}")