"""matsci-builder init 대화형 위자드.

환경 감지 → 결과 표시 → 대화형 설정 → YAML 생성.
"""

from __future__ import annotations

import structlog
from rich.console import Console
from rich.prompt import Confirm, Prompt
from rich.table import Table

from matsci_builder.config.detector import EnvironmentDetector, ToolDetectionResult
from matsci_builder.config.loader import ConfigLoader
from matsci_builder.config.schema import (
    DataConfig,
    DataSourceConfig,
    LLMConfig,
    LLMProvider,
    MatSciConfig,
    MemoryConfig,
)

logger = structlog.get_logger()
console = Console()


class InitWizard:
    """대화형 init 위자드.

    환경을 감지하고 사용자 입력을 받아 matsci-builder.yaml을 생성한다.
    """

    def __init__(self) -> None:
        """InitWizard를 초기화한다."""
        self._detector = EnvironmentDetector()
        self._logger = logger.bind(component="init_wizard")

    async def run(self) -> MatSciConfig:
        """전체 init 플로우를 실행한다.

        Returns:
            생성된 MatSciConfig
        """
        console.print("\n[bold]MatSci Agent Builder 초기화[/]\n")

        # 1. 환경 감지
        console.print("[bold cyan]환경을 감지하고 있습니다...[/]\n")
        results = await self.detect_environment()

        # 2. 결과 표시
        self.display_results(results)

        # 3. 프로젝트 설정
        project_name = self.prompt_project_name()
        llm_config = self.prompt_llm_provider()

        # 4. Config 생성
        config = self.generate_config(project_name, llm_config, results)

        return config

    async def detect_environment(self) -> dict[str, ToolDetectionResult]:
        """환경 감지를 실행한다.

        Returns:
            도구 이름 → 감지 결과
        """
        return await self._detector.detect_all()

    def display_results(self, results: dict[str, ToolDetectionResult]) -> None:
        """감지 결과를 Rich Table로 표시한다.

        Args:
            results: detect_environment()의 결과
        """
        table = Table(title="환경 감지 결과", show_lines=True)
        table.add_column("도구", style="cyan", width=15)
        table.add_column("상태", width=6)
        table.add_column("버전", width=15)

        categories = {
            "MLIP": ["mace", "chgnet", "severnet", "m3gnet", "mattersim", "orb"],
            "Simulation": ["ase", "lammps", "pymatgen"],
            "DFT": ["vasp", "qe"],
            "ML": ["pytorch", "pyg", "cuda", "optuna", "wandb", "matbench"],
            "Data": ["mp_api"],
        }

        for cat_name, tool_names in categories.items():
            table.add_row(f"[bold]{cat_name}[/]", "", "", style="bold")
            for name in tool_names:
                r = results.get(name)
                if r and r.available:
                    status_str = "[green]OK[/]"
                    version_str = r.version or "-"
                else:
                    status_str = "[dim]-[/]"
                    version_str = ""
                table.add_row(f"  {name}", status_str, version_str)

        console.print(table)
        console.print()

        available = sum(1 for r in results.values() if r.available)
        console.print(
            f"[bold]{available}[/]개 도구 감지됨 (총 {len(results)}개 확인)\n"
        )

    def prompt_project_name(self) -> str:
        """프로젝트 이름을 입력받는다.

        Returns:
            프로젝트 이름
        """
        return Prompt.ask(
            "[bold]프로젝트 이름",
            default="my-research",
        )

    def prompt_llm_provider(self) -> LLMConfig:
        """LLM 제공자를 선택받는다.

        Returns:
            LLMConfig
        """
        provider_choice = Prompt.ask(
            "[bold]LLM 제공자",
            choices=["anthropic", "openai", "ollama"],
            default="anthropic",
        )

        provider_map = {
            "anthropic": (LLMProvider.ANTHROPIC, "claude-sonnet-4-20250514", "ANTHROPIC_API_KEY"),
            "openai": (LLMProvider.OPENAI, "gpt-4o", "OPENAI_API_KEY"),
            "ollama": (LLMProvider.OLLAMA, "llama3.1", ""),
        }

        provider, model, api_key_env = provider_map[provider_choice]

        custom_model = Prompt.ask(
            "[bold]모델",
            default=model,
        )

        if api_key_env:
            custom_key = Prompt.ask(
                "[bold]API 키 환경변수",
                default=api_key_env,
            )
        else:
            custom_key = ""

        add_fallback = False
        if provider != LLMProvider.OLLAMA:
            add_fallback = Confirm.ask(
                "[bold]Fallback LLM을 추가하시겠습니까?",
                default=False,
            )

        fallback = None
        if add_fallback:
            fb_choice = Prompt.ask(
                "[bold]Fallback 제공자",
                choices=["openai", "ollama"],
                default="ollama",
            )
            fb_provider, fb_model, fb_key = provider_map[fb_choice]
            fallback = LLMConfig(
                provider=fb_provider,
                model=fb_model,
                api_key_env=fb_key or "NONE",
            )

        return LLMConfig(
            provider=provider,
            model=custom_model,
            api_key_env=api_key_env or "NONE",
            fallback=fallback,
        )

    def generate_config(
        self,
        project_name: str,
        llm_config: LLMConfig,
        results: dict[str, ToolDetectionResult],
    ) -> MatSciConfig:
        """감지 결과 + 사용자 입력으로 MatSciConfig를 생성한다.

        Args:
            project_name: 프로젝트 이름
            llm_config: LLM 설정
            results: 환경 감지 결과

        Returns:
            MatSciConfig
        """
        # Agent 추천
        agents_config = self._detector.suggest_agents(results)

        # Simulation / ML Config
        sim_config = self._detector.build_simulation_config(results)
        ml_config = self._detector.build_ml_config(results)

        # Data Config
        data_config = DataConfig()
        if self._detector._is_available(results, "mp_api"):
            data_config = DataConfig(
                materials_project=DataSourceConfig(
                    enabled=True, api_key_env="MP_API_KEY"
                )
            )

        return MatSciConfig(
            project_name=project_name,
            llm=llm_config,
            data=data_config,
            simulation=sim_config,
            ml=ml_config,
            memory=MemoryConfig(),
            agents=agents_config,
        )

    def save_config(self, config: MatSciConfig, path: str = "matsci-builder.yaml") -> None:
        """Config를 YAML 파일로 저장한다.

        Args:
            config: 저장할 MatSciConfig
            path: 저장 경로
        """
        ConfigLoader.save(config, path)
        self._logger.info("config_saved", path=path)
