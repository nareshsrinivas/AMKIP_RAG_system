import sys
import asyncio
import uvicorn

# WIN32 FIX: Enforce ProactorEventLoopPolicy for Playwright/Subprocesses
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

if __name__ == "__main__":
    # DEBUG: Disable reload to fix Windows Event Loop issue with Playwright
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
