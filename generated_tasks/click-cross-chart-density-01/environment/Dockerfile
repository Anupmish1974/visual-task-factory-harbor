FROM python:3.11-slim

WORKDIR /workspace

# The agent only receives the rendered chart image(s) - never the source repo or the answer.
COPY loc_chart.png /workspace/loc_chart.png
COPY symbols_chart.png /workspace/symbols_chart.png
