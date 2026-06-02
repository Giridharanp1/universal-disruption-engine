#!/usr/bin/env python3

import os

import uvicorn


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    print("=" * 68)
    print("Gaseous Air Pollutant Forecast API")
    print("=" * 68)
    print("API docs:  http://127.0.0.1:8000/docs")
    print("Frontend:  python serve_dashboard.py")
    print("")

    uvicorn.run("backend.api:app", host="127.0.0.1", port=8000, reload=True, log_level="info")
