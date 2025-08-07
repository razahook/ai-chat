import asyncio
import sys
import os

# Add the backend directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from ai_model_manager import AIModelManager, AIProvider, AIMessage

async def test_ai_model_manager():
    """Test the AI model manager directly"""
    
    # Set environment variables
    os.environ["OPENAI_API_KEY"] = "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"
    os.environ["OPENROUTER_API_KEY"] = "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"
    
    try:
        print("Testing AI Model Manager...")
        
        # Create AI model manager
        manager = AIModelManager()
        
        print(f"Available providers: {[p.value for p in manager.configs.keys()]}")
        
        # Create test messages in the same format as streaming chat
        messages = [
            AIMessage(role="system", content="You are a helpful assistant."),
            AIMessage(role="user", content="Please list the current directory using Daytona tools")
        ]
        
        print("\n=== Testing with OpenRouter ===")
        print("Messages to send:")
        for msg in messages:
            print(f"  {msg.role}: {msg.content}")
        
        # Test streaming
        print("\nStreaming response:")
        response_chunks = []
        async for chunk in manager.get_completion(messages, AIProvider.OPENROUTER):
            print(f"Chunk: '{chunk}'")
            response_chunks.append(chunk)
        
        full_response = ''.join(response_chunks)
        print(f"\nFull response: '{full_response}'")
        print(f"Response length: {len(full_response)}")
        
        if not full_response.strip():
            print("\n=== ISSUE FOUND: Empty response! ===")
            
            # Test with tools disabled
            print("\nTesting with tools disabled...")
            if AIProvider.OPENROUTER in manager.configs:
                config = manager.configs[AIProvider.OPENROUTER]
                original_enable_tools = config.enable_tools
                config.enable_tools = False
                
                response_chunks = []
                async for chunk in manager.get_completion(messages, AIProvider.OPENROUTER):
                    print(f"Chunk (no tools): '{chunk}'")
                    response_chunks.append(chunk)
                
                full_response_no_tools = ''.join(response_chunks)
                print(f"\nFull response (no tools): '{full_response_no_tools}'")
                
                # Restore original setting
                config.enable_tools = original_enable_tools
        
        print("\nAI Model Manager test completed!")
        
    except Exception as e:
        print(f"AI Model Manager test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_ai_model_manager())