import sys

print("--- SCRIPT START ---")
sys.stdout.flush()
try:
    import uvicorn
    print("--- UVICORN IMPORTED ---")
    sys.stdout.flush()
    from main import app, logger
    print("--- MAIN IMPORTED ---")
    sys.stdout.flush()

    logger.info("Starting server from start_dev_server.py")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=False
    )
except Exception as e:
    import traceback
    print(f"--- ERROR ---")
    print(str(e))
    print(traceback.format_exc())
    sys.stdout.flush()