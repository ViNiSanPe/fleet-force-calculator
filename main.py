"""Fleet Force Calculator 2.0 application entry point."""

from src.analysis_service import AnalysisService
from src.exceptions import FleetForceError
from src.menu import ApplicationMenu
from src.storage import JSONStorage


def main() -> None:
    storage = JSONStorage()
    storage.initialize()
    ApplicationMenu(AnalysisService(storage)).run()


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\n[INFO] Aplicação encerrada pelo usuário.")
    except FleetForceError as exc:
        print(f"[ERRO] Não foi possível iniciar a aplicação: {exc}")
