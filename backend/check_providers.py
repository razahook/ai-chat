from ai_model_manager import get_ai_model_manager_instance

manager = get_ai_model_manager_instance()
print('Configured AI Providers:')
for provider, config in manager.configs.items():
    print(f'- {provider.value}: {config.model_name}')

print('\nProvider Priority Order:')
print('- Streaming: OpenAI, GLM, Gemini')
print('- Non-streaming: OpenAI, Claude, Gemini')

print('\nTools enabled by default:', manager.configs[list(manager.configs.keys())[0]].enable_tools if manager.configs else 'No providers configured')