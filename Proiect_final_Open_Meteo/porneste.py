"""Pregătește datele, verifică pipeline-ul și pornește aplicația unificată."""
from pathlib import Path
import argparse,subprocess,sys
DOSAR=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument("--test",action="store_true",help="Doar rulare și verificare, fără pornirea browserului.")
p.add_argument("--port",default=8506,type=int)
args=p.parse_args()
for folder,nume in [("CP05_irigare","demo.py"),("Integrare_AI","demo_ai.py"),("Simulare_irigare","simulare.py"),("Comparatie_irigare","comparatie.py"),("Agent_MCP","agent.py")]:
    print("\n===",folder,"===",flush=True)
    opt=["--test-mcp"] if folder=="Agent_MCP" else []
    subprocess.run([sys.executable,nume,*opt],cwd=DOSAR/folder,check=True)
if not args.test:
    print(f"Dashboard: http://localhost:{args.port}",flush=True)
    subprocess.run([sys.executable,"-m","streamlit","run","app.py","--server.port",str(args.port)],cwd=DOSAR,check=True)
