#!/usr/bin/env python3
"""
Test OpenRouter Streaming Functionality
This script tests the OpenRouter streaming implementation directly.
"""

import asyncio
import os
from openai import AsyncOpenAI

async def test_openrouter_streaming():
    """Test OpenRouter streaming directly"""
    print("Testing OpenRouter streaming...")
    
    # Get API key
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("ERROR: OPENROUTER_API_KEY not found")
        return
    
    print(f"Using API key: {api_key[:20]}...{api_key[-10:]}")
    
    # Create OpenAI client with OpenRouter endpoint
    client = AsyncOpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1"
    )
    
    try:
        print("Creating streaming completion...")
        stream = await client.chat.completions.create(
            model="openrouter/horizon-beta",
            messages=[
                {"role": "user", "content": "Hello! Please respond with a simple greeting."}
            ],
            stream=True,
            temperature=0.7,
            max_tokens=100
        )
        
        print("Streaming response:")
        response_text = ""
        
        async for chunk in stream:
            if chunk.choices and len(chunk.choices) > 0:
                choice = chunk.choices[0]
                if choice.delta and choice.delta.content:
                    content = choice.delta.content
                    print(content, end="", flush=True)
                    response_text += content
        
        print(f"\n\nComplete response: {response_text}")
        print("✅ OpenRouter streaming test successful!")
        
    except Exception as e:
        print(f"❌ OpenRouter streaming test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_openrouter_streaming())