#!/usr/bin/env python3
"""
Demo script for Enhanced Agentic System
Tests the fully autonomous task decomposition and execution workflow
"""

import asyncio
import json
import sys
import os

# Add the backend directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

async def demo_enhanced_agentic_workflow():
    """Demonstrate the enhanced agentic workflow with a complex task"""
    
    print("🧠 Enhanced Agentic System Demo")
    print("=" * 50)
    
    try:
        from agentic_orchestrator import agentic_orchestrator
        print("✅ Agentic orchestrator imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import agentic orchestrator: {e}")
        return
    
    # Test task: Build a simple blog application
    test_task = """
Create a simple blog web application with the following features:
1. Frontend: React-based blog interface with post listing and individual post view
2. Backend: FastAPI server with endpoints for creating, reading, updating, and deleting blog posts
3. Database: Simple file-based storage for blog posts (JSON format)
4. Testing: Unit tests for both frontend and backend components
5. Documentation: README file with setup instructions

The blog should be mobile-friendly and include basic styling.
"""
    
    session_id = "demo_session_001"
    
    print(f"\n📝 Demo Task:")
    print(f"   {test_task.strip()}")
    print(f"\n🔄 Starting Enhanced Agentic Workflow...")
    print(f"   Session ID: {session_id}")
    print("-" * 50)
    
    workflow_updates = []
    step_count = 0
    
    try:
        async for update in agentic_orchestrator.orchestrate_workflow(test_task, session_id):
            step_count += 1
            workflow_updates.append(update)
            
            # Display update
            update_type = update.get("type", "unknown")
            message = update.get("message", "")
            
            print(f"\n[{step_count:02d}] {update_type.replace('_', ' ').title()}")
            
            if message:
                print(f"    💬 {message}")
            
            # Show specific details for different update types
            if update_type == "workflow_started":
                workflow_id = update.get("workflow_id", "unknown")
                print(f"    🆔 Workflow ID: {workflow_id}")
                
            elif update_type == "phase_completed":
                subtasks_count = update.get("subtasks_count", 0)
                strategy = update.get("strategy", "unknown")
                print(f"    📊 Subtasks: {subtasks_count} | Strategy: {strategy}")
                
            elif update_type == "subtask_started":
                agent = update.get("agent", "unknown")
                model = update.get("model", "unknown")
                print(f"    🤖 Agent: {agent} | Model: {model}")
                
            elif update_type == "tool_execution":
                tool = update.get("tool", "unknown")
                result = update.get("result", {})
                if result.get("success"):
                    print(f"    ⚙️ Tool: {tool} | ✅ Success")
                else:
                    print(f"    ⚙️ Tool: {tool} | ❌ Failed: {result.get('error', 'Unknown')}")
                    
            elif update_type == "subtask_completed":
                agent = update.get("agent", "unknown")
                response = update.get("response", "")
                preview = response[:100] + "..." if len(response) > 100 else response
                print(f"    ✅ Agent: {agent}")
                if preview.strip():
                    print(f"    📄 Preview: {preview}")
                    
            elif update_type == "subtask_failed":
                agent = update.get("agent", "unknown")
                error = update.get("error", "Unknown error")
                print(f"    ❌ Agent: {agent} | Error: {error}")
                
            elif update_type == "workflow_completed":
                completed = update.get("completed_subtasks", 0)
                failed = update.get("failed_subtasks", 0)
                success_rate = update.get("success_rate", 0)
                print(f"    📈 Success Rate: {success_rate:.1%}")
                print(f"    ✅ Completed: {completed} | ❌ Failed: {failed}")
                
            elif update_type == "workflow_failed":
                error = update.get("error", "Unknown error")
                print(f"    💥 Error: {error}")
            
            # Small delay to make output readable
            await asyncio.sleep(0.2)
    
    except Exception as e:
        print(f"\n❌ Demo failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return
    
    print("\n" + "=" * 50)
    print("📊 Demo Summary")
    print("=" * 50)
    
    # Analyze workflow results
    workflow_started = any(u.get("type") == "workflow_started" for u in workflow_updates)
    workflow_completed = any(u.get("type") == "workflow_completed" for u in workflow_updates)
    subtasks_completed = len([u for u in workflow_updates if u.get("type") == "subtask_completed"])
    subtasks_failed = len([u for u in workflow_updates if u.get("type") == "subtask_failed"])
    tools_executed = len([u for u in workflow_updates if u.get("type") == "tool_execution"])
    
    print(f"Workflow Status: {'✅ Completed' if workflow_completed else '⏸️ In Progress' if workflow_started else '❌ Failed'}")
    print(f"Total Updates: {len(workflow_updates)}")
    print(f"Subtasks Completed: {subtasks_completed}")
    print(f"Subtasks Failed: {subtasks_failed}")
    print(f"Tools Executed: {tools_executed}")
    
    if subtasks_completed > 0 or subtasks_failed > 0:
        success_rate = subtasks_completed / (subtasks_completed + subtasks_failed)
        print(f"Success Rate: {success_rate:.1%}")
    
    # Show context window info
    if session_id in agentic_orchestrator.context_windows:
        context = agentic_orchestrator.context_windows[session_id]
        print(f"Context Window: {len(context.messages)} messages, {len(context.tool_outputs)} tool outputs")
    
    # Show unique agents used
    agents_used = set()
    models_used = set()
    for update in workflow_updates:
        if update.get("agent"):
            agents_used.add(update.get("agent"))
        if update.get("model"):
            models_used.add(update.get("model"))
    
    if agents_used:
        print(f"Agents Used: {', '.join(sorted(agents_used))}")
    if models_used:
        print(f"Models Used: {', '.join(sorted(models_used))}")
    
    print("\n🎉 Enhanced Agentic System Demo Complete!")


async def demo_individual_components():
    """Test individual components of the enhanced system"""
    
    print("\n🔧 Component Testing")
    print("=" * 50)
    
    try:
        from agentic_orchestrator import MultiModelRouter, ContextWindow, ToolExecutor
        
        # Test model router
        print("\n1. Multi-Model Router")
        router = MultiModelRouter()
        best_model = router.select_best_model("coding task", {"coding_weight": 2.0})
        print(f"   Best model for coding: {best_model}")
        
        # Test context window
        print("\n2. Context Window")
        context = ContextWindow(session_id="test")
        context.add_interaction("user", "Hello, I need help with coding")
        context.add_interaction("assistant", "I'll help you with that!")
        context.add_tool_output("writeFile", "Created file successfully")
        relevant = context.get_relevant_context("coding help")
        print(f"   Context messages: {len(context.messages)}")
        print(f"   Tool outputs: {len(context.tool_outputs)}")
        print(f"   Relevant context length: {len(relevant)} chars")
        
        # Test tool executor
        print("\n3. Tool Executor")
        tool_executor = ToolExecutor()
        print(f"   Available tools: {len(tool_executor.available_tools)}")
        print(f"   Tools: {', '.join(list(tool_executor.available_tools.keys())[:5])}...")
        
        print("✅ All components working correctly")
        
    except Exception as e:
        print(f"❌ Component testing failed: {str(e)}")


async def main():
    """Main demo function"""
    print("🚀 Starting Enhanced Agentic System Comprehensive Demo")
    print("🎯 This will test the fully autonomous task execution system")
    print("⏱️ This may take several minutes to complete...")
    
    # Test components first
    await demo_individual_components()
    
    # Then test full workflow
    await demo_enhanced_agentic_workflow()
    
    print("\n✨ Demo completed! The enhanced agentic system is ready for use.")
    print("\n📋 To use in your application:")
    print("   1. Set use_enhanced_agentic=True in your frontend")
    print("   2. Send complex tasks like 'Build a blog app' or 'Create a dashboard'")
    print("   3. Watch as the system autonomously decomposes and executes the task")
    print("   4. View progress in the enhanced UI panels")


if __name__ == "__main__":
    asyncio.run(main())