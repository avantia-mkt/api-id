#!/bin/bash
cd /home/falcon; pip3 install -r requirements.txt; gunicorn  --bind 0.0.0.0:8000 main:app; #--keyfile=ssl/privkey..pem --certfile=ssl/fullchain.pem server:app;
