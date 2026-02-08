"""matsci-builder CLI 엔트리 포인트.

typer 기반으로 init, run, status, config, analyze, integrate, version 명령을 제공한다.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from matsci_builder.config.loader import ConfigLoader, ConfigNotFoundError

console = Console()

app = typer.Typer(
    name="matsci-builder",
    help="Materials Science Research Agent Builder — Multi-agent system for automated computational materials research",
    add_completion=False,
)


def _version_callback(value: bool) -> None:
    """버전 표시 콜백."""
    if value:
        console.print("matsci-builder [bold]0.3.0[/bold]")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        "-v",
        help="버전 표시",
        callback=_version_callback,
        is_eager=True,
    ),
) -> None:
    """MatSci Agent Builder CLI."""


@app.command()
def init(
    output: str = typer.Option(
        "matsci-builder.yaml",
        "--output",
        "-o",
        help="출력 설정 파일 경로",
    ),
) -> None:
    """환경 감지 + 설정 파일 생성."""
    from matsci_builder.cli.init_wizard import InitWizard

    async def _init() -> None:
        wizard = InitWizard()
        config = await wizard.run()
        wizard.save_config(config, output)
        console.print(
            f"\n[bold green]설정 파일이 생성되었습니다:[/] {output}"
        )
        console.print("[dim]'matsci-builder run'으로 세션을 시작하세요.[/]")

    asyncio.run(_init())


@app.command()
def run(
    config_path: str = typer.Option(
        "matsci-builder.yaml",
        "--config",
        "-c",
        help="설정 파일 경로",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        help="상세 로그 출력",
    ),
) -> None:
    """대화형 연구 세션 시작."""
    from matsci_builder.core.session import SessionManager

    async def _run() -> None:
        async with SessionManager(config_path) as session:
            console.print("[bold green]세션이 시작되었습니다.[/]")
            console.print(f"프로젝트: {session.config.project_name}")
            agents = session.registry.list_names() if session.registry else []
            console.print(f"활성 Agent: {', '.join(agents) if agents else '없음'}")
            console.print("[dim]'/help'로 명령어를 확인하세요. '/exit'로 종료.[/]\n")

            # 대화 루프 (F08에서 PM Agent 연동 시 완성)
            while session.is_active:
                try:
                    user_input = console.input("[bold cyan]> [/]")
                except (KeyboardInterrupt, EOFError):
                    break

                stripped = user_input.strip()
                if not stripped:
                    continue

                if stripped.lower() in ("exit", "quit", "/exit", "/quit"):
                    break

                if stripped.startswith("/"):
                    result = await session.handle_command(stripped)
                    console.print(result)
                else:
                    # F08에서 PM Agent 연동 후 처리
                    console.print(
                        "[yellow]Agent 시스템은 F08에서 활성화됩니다. "
                        "명령어는 '/'로 시작하세요.[/]"
                    )

                session.turn_count += 1

            console.print("\n[yellow]세션을 종료합니다...[/]")

    asyncio.run(_run())


@app.command()
def status(
    config_path: str = typer.Option(
        "matsci-builder.yaml",
        "--config",
        "-c",
        help="설정 파일 경로",
    ),
) -> None:
    """현재 Research Card 상태 표시."""
    from matsci_builder.memory.research_card import ResearchCardManager
    from matsci_builder.memory.session_mem import SessionMemory

    async def _status() -> None:
        try:
            config = ConfigLoader.load(config_path)
        except ConfigNotFoundError:
            console.print("[red]설정 파일을 찾을 수 없습니다. 'matsci-builder init'을 먼저 실행하세요.[/]")
            raise typer.Exit(1)

        session_mem = SessionMemory(db_path=config.memory.research_cards.db_path)
        await session_mem.init_db()

        mgr = ResearchCardManager(session_memory=session_mem)
        cards = await mgr.get_active()

        if not cards:
            console.print("[dim]활성 Research Card가 없습니다.[/]")
        else:
            table = Table(title="활성 Research Cards")
            table.add_column("ID", style="cyan", width=10)
            table.add_column("Title")
            table.add_column("Phase")
            table.add_column("SubPhase")
            table.add_column("Cycle", justify="right")
            for c in cards:
                table.add_row(
                    c.id[:8], c.title, c.current_phase,
                    c.current_sub_phase, str(c.cycle_number),
                )
            console.print(table)

        await session_mem.close()

    asyncio.run(_status())


@app.command(name="config")
def config_cmd(
    config_path: str = typer.Option(
        "matsci-builder.yaml",
        "--config",
        "-c",
        help="설정 파일 경로",
    ),
) -> None:
    """설정 파일 내용 표시."""
    path = Path(config_path)
    if not path.exists():
        console.print("[red]설정 파일을 찾을 수 없습니다.[/]")
        raise typer.Exit(1)

    content = path.read_text(encoding="utf-8")
    console.print(f"[bold]설정 파일:[/] {config_path}\n")
    console.print(content)


@app.command()
def analyze(
    path: str = typer.Argument(
        ...,
        help="스캔할 디렉토리 또는 파일 경로",
    ),
    recursive: bool = typer.Option(
        True,
        "--recursive/--no-recursive",
        "-r/-R",
        help="하위 디렉토리 포함 여부",
    ),
    validate: bool = typer.Option(
        True,
        "--validate/--no-validate",
        help="검증 실행 여부",
    ),
) -> None:
    """에이전트 소스 코드를 스캔하고 분석한다."""
    from matsci_builder.core.analyzer import AgentAnalyzer, AnalyzerError
    from matsci_builder.core.analyzer_models import ValidationSeverity

    analyzer = AgentAnalyzer()
    target = Path(path)

    try:
        if target.is_dir():
            agents = analyzer.scan_directory(target, recursive=recursive)
        elif target.is_file():
            agents = analyzer.analyze_file(target)
        else:
            console.print(f"[red]경로를 찾을 수 없습니다: {path}[/]")
            raise typer.Exit(1)
    except AnalyzerError as e:
        console.print(f"[red]분석 오류: {e}[/]")
        raise typer.Exit(1)

    if not agents:
        console.print("[dim]에이전트를 찾지 못했습니다.[/]")
        raise typer.Exit()

    # 에이전트 목록 표시
    table = Table(title=f"발견된 에이전트 ({len(agents)}개)")
    table.add_column("Class", style="cyan")
    table.add_column("Name")
    table.add_column("Category")
    table.add_column("Tools", justify="right")
    table.add_column("Actions", justify="right")
    for a in agents:
        table.add_row(
            a.class_name,
            a.name or "[dim](없음)[/]",
            a.category or "[dim](없음)[/]",
            str(len(a.tools)),
            str(len(a.actions)),
        )
    console.print(table)

    # 검증
    if validate:
        results = analyzer.validate_all(agents)
        has_issues = any(r.issues for r in results)
        if has_issues:
            console.print()
            for vr in results:
                if not vr.issues:
                    continue
                for issue in vr.issues:
                    style = {
                        ValidationSeverity.ERROR: "red",
                        ValidationSeverity.WARNING: "yellow",
                        ValidationSeverity.INFO: "dim",
                    }[issue.severity]
                    console.print(
                        f"[{style}][{issue.severity.value.upper()}] "
                        f"{issue.code}: {issue.message}[/]"
                    )

        valid_count = sum(1 for r in results if r.valid)
        console.print(
            f"\n[bold]검증 결과:[/] {valid_count}/{len(results)} 유효"
        )


@app.command()
def integrate(
    path: str = typer.Argument(
        ...,
        help="스캔할 디렉토리 또는 파일 경로",
    ),
    config_path: str = typer.Option(
        "matsci-builder.yaml",
        "--config",
        "-c",
        help="설정 파일 경로",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="실제 등록 없이 결과만 표시",
    ),
) -> None:
    """에이전트를 자동 발견, 검증, 등록한다."""
    from matsci_builder.core.analyzer import AgentAnalyzer, AnalyzerError
    from matsci_builder.core.integrator import AgentIntegrator

    analyzer = AgentAnalyzer()
    target = Path(path)

    try:
        if target.is_dir():
            agents = analyzer.scan_directory(target)
        elif target.is_file():
            agents = analyzer.analyze_file(target)
        else:
            console.print(f"[red]경로를 찾을 수 없습니다: {path}[/]")
            raise typer.Exit(1)
    except AnalyzerError as e:
        console.print(f"[red]분석 오류: {e}[/]")
        raise typer.Exit(1)

    if not agents:
        console.print("[dim]에이전트를 찾지 못했습니다.[/]")
        raise typer.Exit()

    validation_results = analyzer.validate_all(agents)

    if dry_run:
        console.print("[bold yellow]Dry run 모드 — 실제 등록 없음[/]\n")
        integrator = AgentIntegrator()
        snippet = integrator.generate_init_snippet(
            [vr.agent for vr in validation_results if vr.valid]
        )
        if snippet:
            console.print("[bold]생성될 코드:[/]")
            console.print(snippet)
        else:
            console.print("[dim]유효한 에이전트가 없습니다.[/]")
        raise typer.Exit()

    # Config 로드 (선택)
    config = None
    config_file = Path(config_path)
    if config_file.exists():
        try:
            config = ConfigLoader.load(config_path)
        except ConfigNotFoundError:
            pass

    integrator = AgentIntegrator()
    result = integrator.integrate(agents, validation_results, config=config)
    report = integrator.generate_report(result)
    console.print(report)
