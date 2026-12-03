"""Fereastră opțională pentru capturi; demo.py rulează și fără PyQt5."""
import argparse
import codecs
from pathlib import Path
import sys

from PyQt5.QtCore import QProcess, QTimer
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout, QWidget

parser = argparse.ArgumentParser()
parser.add_argument("comanda", choices=["demo", "verifica"])
parser.add_argument("--png", help="salvează captura într-un fișier nou și închide fereastra")
args = parser.parse_args()
if args.png and Path(args.png).exists():
    parser.error("Fișierul există deja.")

app = QApplication(sys.argv)
fereastra = QWidget()
fereastra.setWindowTitle("CP04 | Consolă")
fereastra.setStyleSheet("background: #17252e; color: #edf4f7; font: 18px 'DejaVu Sans Mono';")
layout = QVBoxLayout(fereastra)
layout.setContentsMargins(22, 15, 18, 8)
bara = QHBoxLayout()
bara.addWidget(QLabel(f"python3 {args.comanda}.py"))
bara.addStretch()
stare = QLabel("Rulează")
stare.setStyleSheet("color: #8eded0;")
bara.addWidget(stare)
layout.addLayout(bara)
iesire = QPlainTextEdit()
iesire.setReadOnly(True)
iesire.setStyleSheet("border: 0; border-top: 1px solid #55717d; padding-top: 8px;")
layout.addWidget(iesire)
fereastra.resize(620, 375 if args.comanda == "demo" else 445)

proces = QProcess()
proces.setWorkingDirectory(str(Path(__file__).resolve().parents[1]))
proces.setProcessChannelMode(QProcess.MergedChannels)
decoder = codecs.getincrementaldecoder("utf-8")()


def citeste():
    iesire.insertPlainText(decoder.decode(bytes(proces.readAllStandardOutput())))


def gata(cod, status):
    citeste()
    stare.setText(f"Cod de ieșire: {cod}")
    if args.png:
        def salveaza():
            ok = fereastra.grab().save(args.png, "PNG")
            app.exit(cod if ok and status == QProcess.NormalExit else 1)
        QTimer.singleShot(100, salveaza)


proces.readyReadStandardOutput.connect(citeste)
proces.finished.connect(gata)
fereastra.show()
proces.start(sys.executable, ["-X", "utf8", "-u", args.comanda + ".py"])
sys.exit(app.exec_())
