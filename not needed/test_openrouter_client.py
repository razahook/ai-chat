import os
import asyncio
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv("backend/.env")

async def test_openrouter_client():
    api_key = os.getenv("OPENROUTER_API_KEY")
    print(f"API Key loaded: {'YES' if api_key else 'NO'}")
    if api_key:
        print(f"API Key preview: {api_key[:20]}...{api_key[-20:]}")
    
    # Test client initialization
    try:
        client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={
                "HTTP-Referer": "https://localhost:8000",
                "X-Title": "Enhanced AI Agent System"
            }
        )
        print("✅ Client initialized successfully")
        
        # Test a simple completion with a different model
        response = await client.chat.completions.create(
            model="meta-llama/llama-3.2-3b-instruct:free",
            messages=[
                {"role": "user", "content": "Say hello"}
            ],
            max_tokens=50
        )
        print(f"✅ Response received: {response.choices[0].message.content}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"Error type: {type(e)}")

if __name__ == "__main__":
    asyncio.run(test_openrouter_client())