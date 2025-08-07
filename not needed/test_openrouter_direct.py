import asyncio
import os
from openai import AsyncOpenAI

async def test_openrouter_direct():
    """Test OpenRouter API directly"""
    
    # Set API key
    api_key = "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"
    
    # Create client
    client = AsyncOpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1"
    )
    
    try:
        print("Testing OpenRouter API...")
        
        # Test non-streaming first
        print("\n=== Non-streaming test ===")
        response = await client.chat.completions.create(
            model="openrouter/horizon-beta",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Say hello and list 3 colors."}
            ],
            temperature=0.7,
            max_tokens=100,
            stream=False
        )
        
        print(f"Response: {response.choices[0].message.content}")
        
        # Test streaming
        print("\n=== Streaming test ===")
        stream = await client.chat.completions.create(
            model="openrouter/horizon-beta",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Count from 1 to 5."}
            ],
            temperature=0.7,
            max_tokens=100,
            stream=True
        )
        
        print("Streaming response: ", end="")
        async for chunk in stream:
            if chunk.choices and len(chunk.choices) > 0:
                choice = chunk.choices[0]
                if choice.delta and choice.delta.content:
                    print(choice.delta.content, end="")
        print("\n")
        
        print("OpenRouter API test completed successfully!")
        
    except Exception as e:
        print(f"OpenRouter API test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_openrouter_direct())