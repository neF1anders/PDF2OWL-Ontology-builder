#!/bin/bash
docker exec ml-workspace streamlit run ./ontology-building/app.py --server.port=8501 --server.address=0.0.0.0