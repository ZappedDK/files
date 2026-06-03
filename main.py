"""
main.py - Ponto de entrada do AnyDesk Manager Pro
Execute este arquivo para iniciar o sistema.

Requisitos:
    pip install customtkinter

Uso:
    python main.py
"""

import sys
import os

# Garantir que o diretório do projeto está no path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import database as db
from interface import AnyDeskManagerApp


def main():
    # 1. Inicializar banco de dados (cria tabelas se necessário)
    db.initialize_database()

    # 2. Criar e iniciar a janela principal
    app = AnyDeskManagerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
