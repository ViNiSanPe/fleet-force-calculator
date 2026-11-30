"""Interactive terminal menu and workflow orchestration."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

from src.analysis_service import AnalysisService
from src.comparison import compare_analyses
from src.exceptions import FleetForceError, OperationCancelled
from src.input import collect_fleet_data
from src.report import build_comparison_report, build_history_report, build_report
from src.validation import normalize_fleet_name

HEADER = """=======================================================
          FLEET FORCE | CALCULADORA DE FROTAS
                      VERSÃO 2.0
======================================================="""
OPTIONS = """[1] Cadastrar nova análise
[2] Listar histórico de análises
[3] Consultar análise detalhada
[4] Atualizar análise
[5] Excluir análise
[6] Comparar períodos
[0] Encerrar aplicação"""


def read_menu_option() -> str:
    while True:
        option = input("\nSelecione uma opção: ").strip()
        if option in {"0", "1", "2", "3", "4", "5", "6"}:
            return option
        print("[ERRO] Opção inválida. Escolha um número de 0 a 6.")


def select_record(records: Sequence[Mapping[str, object]], prompt: str = "Selecione uma análise") -> Mapping[str, object] | None:
    if not records:
        print("[AVISO] Nenhuma análise cadastrada no histórico.")
        return None
    print(build_history_report(records))
    while True:
        raw = input(f"{prompt} pelo número (0 para cancelar): ").strip()
        if raw == "0":
            print("[CANCELADO] Nenhum dado foi alterado.")
            return None
        try:
            index = int(raw)
            if 1 <= index <= len(records):
                return records[index - 1]
        except ValueError:
            pass
        print("[ERRO] Seleção inválida.")


class ApplicationMenu:
    def __init__(self, service: AnalysisService) -> None:
        self.service = service

    def create(self) -> None:
        data = collect_fleet_data()
        record = self.service.create(data)
        print("\n[CRIADO] Análise cadastrada e salva com sucesso.\n")
        print(build_report(record))

    def list_history(self) -> None:
        records = self.service.list_all()
        if not records:
            print("\n[AVISO] Nenhuma análise cadastrada no histórico.")
            return
        print("\n" + build_history_report(records))

    def detail(self) -> None:
        selected = select_record(self.service.list_all())
        if selected:
            print("\n" + build_report(self.service.get(selected["id"])))  

    def update(self) -> None:
        selected = select_record(self.service.list_all())
        if not selected:
            return
        print("\n[INFO] Valores atuais:\n" + build_report(selected))
        data = collect_fleet_data(selected)
        updated = self.service.update(selected["id"], data)  
        print("\n[ATUALIZADO] Análise atualizada com sucesso.\n" + build_report(updated))

    def delete(self) -> None:
        selected = select_record(self.service.list_all())
        if not selected:
            return
        print("\n[INFO] Análise selecionada:\n" + build_report(selected))
        confirmation = input("Digite EXCLUIR para confirmar a exclusão: ").strip()
        if confirmation != "EXCLUIR":
            print("[CANCELADO] Nenhum dado foi alterado.")
            return
        self.service.delete(selected["id"])  
        print("[EXCLUÍDO] Análise excluída com sucesso.")

    def compare(self) -> None:
        records = self.service.list_all()
        fleets: dict[str, list[dict[str, object]]] = {}
        for record in records:
            fleets.setdefault(normalize_fleet_name(record["fleet_name"]), []).append(record)  
        eligible = [items for items in fleets.values() if len(items) >= 2]
        if not eligible:
            print("[AVISO] É necessário ter pelo menos dois períodos da mesma frota para comparar.")
            return
        representatives = [items[0] for items in eligible]
        print("FROTAS DISPONÍVEIS PARA COMPARAÇÃO")
        for index, record in enumerate(representatives, 1):
            print(f"[{index}] {record['fleet_name']} ({len(eligible[index - 1])} períodos)")
        while True:
            raw = input("Selecione a frota (0 para cancelar): ").strip()
            if raw == "0":
                print("[CANCELADO] Nenhum dado foi alterado.")
                return
            try:
                chosen = eligible[int(raw) - 1]
                if int(raw) >= 1:
                    break
            except (ValueError, IndexError):
                pass
            print("[ERRO] Seleção inválida.")
        first = select_record(chosen, "Selecione o primeiro período")
        if not first:
            return
        remaining = [record for record in chosen if record["id"] != first["id"]]
        second = select_record(remaining, "Selecione o segundo período")
        if second:
            print("\n" + build_comparison_report(compare_analyses(first, second)))

    def run(self) -> None:
        actions: dict[str, Callable[[], None]] = {
            "1": self.create, "2": self.list_history, "3": self.detail,
            "4": self.update, "5": self.delete, "6": self.compare,
        }
        while True:
            print("\n" + HEADER + "\n\n" + OPTIONS)
            option = read_menu_option()
            if option == "0":
                print("[INFO] Aplicação encerrada.")
                return
            try:
                actions[option]()
            except OperationCancelled as exc:
                print(f"[CANCELADO] {exc}")
            except FleetForceError as exc:
                print(f"[ERRO] {exc}")
