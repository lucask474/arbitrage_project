#!/bin/bash
cd /home/lucaskilian/arbitrage_project
export $(cat .env | xargs)
source venv/bin/activate
python3 api_server.py
