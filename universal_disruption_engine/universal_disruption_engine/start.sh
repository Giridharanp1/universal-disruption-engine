#!/bin/bash

echo "============================================================"
echo "Gaseous Air Pollutant Forecast Dashboard"
echo "============================================================"
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt
echo ""
echo "If you want live place lookup, set OPENWEATHER_API_KEY first."
echo "Starting Streamlit dashboard..."
echo ""
streamlit run dashboard.py
