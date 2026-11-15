from pathlib import Path
from typing import Protocol

from internal.models import Agents, AgentTestResultStatus, Task


class StringParser(Protocol):
    def parse(self, text: str) -> str: ...


class ListParser(Protocol):
    def parse(self, text: str) -> list[dict]: ...


class ProjectTree(Protocol):
    def get(self) -> str: ...


class FileReader(Protocol):
    def read(self, path: Path) -> str: ...


class TaskBuilder(Protocol):
    def add_task_id(self, task_id: str) -> None: ...

    def add_task_goal(self, goal: str) -> None: ...

    def add_participant(self, participant: dict) -> None: ...

    def add_participant_fqn(self, fqn: str) -> None: ...

    def add_participant_type(self, participant_type: str) -> None: ...

    def add_participant_description(self, description: str) -> None: ...

    def add_participant_steps(self, steps: list[str]) -> None: ...

    def add_participant_returns(self, returns: str) -> None: ...

    def add_participant_interface_language(self, language: str) -> None: ...

    def add_participant_interface_code(self, code: str) -> None: ...

    def add_sequence_language(self, language: str) -> None: ...

    def add_sequence_code(self, code: str) -> None: ...

    def add_gherkin_scenario(self, scenario: dict) -> None: ...

    def add_gherkin_scenario_name(self, scenario: str) -> None: ...

    def add_gherkin_scenario_fqns(self, fqns: list[str]) -> None: ...

    def add_gherkin_scenario_given(self, given: list[str]) -> None: ...

    def add_gherkin_scenario_when(self, when: list[str]) -> None: ...

    def add_gherkin_scenario_then(self, then: list[str]) -> None: ...

    def build(self) -> Task: ...


class ResearcherAgent(Protocol):
    def run(
        self,
        *,
        root: str,
        tree: str,
        task_id: str,
        goal: str,
        participants: list[dict],
        sequence: dict,
        skills: list[dict],
    ) -> dict: ...


class ImplementerAgent(Protocol):
    def run(
        self,
        *,
        root: str,
        goal: str,
        current_fqn: str,
        current_interface: dict,
        related_interfaces: list[dict],
        sequence: dict,
        constitution: str,
        researcher_agent_results: dict,
        skills: list[dict],
    ) -> dict: ...


class TesterAgent(Protocol):
    def run(
        self,
        *,
        root: str,
        current_gherkin: dict,
        current_interfaces: list[dict],
        sequence: dict,
        skills: list[dict],
    ) -> dict: ...


class FixerAgent(Protocol):
    def run(
        self,
        *,
        current_implementation_file: Path,
        current_implementation: str,
        current_test_file: Path,
        current_test: str,
        tester_agent_result: dict,
        skills: list[dict],
    ) -> dict: ...


class RunTaskCommand:
    def __init__(
        self,
        task_id_parser: StringParser,
        task_goal_parser: StringParser,
        participants_parser: ListParser,
        sequence_language_parser: StringParser,
        sequence_code_parser: StringParser,
        gherkin_scenarios_parser: ListParser,
        builder: TaskBuilder,
        project_tree: ProjectTree,
        file_reader: FileReader,
        researcher_agent: ResearcherAgent,
        implementer_agent: ImplementerAgent,
        tester_agent: TesterAgent,
        fixer_agent: FixerAgent,
    ) -> None:
        self._task_id_parser = task_id_parser
        self._task_goal_parser = task_goal_parser
        self._participants_parser = participants_parser
        self._sequence_language_parser = sequence_language_parser
        self._sequence_code_parser = sequence_code_parser
        self._gherkin_scenarios_parser = gherkin_scenarios_parser
        self._builder = builder
        self._project_tree = project_tree
        self._file_reader = file_reader
        self._researcher_agent = researcher_agent
        self._implementer_agent = implementer_agent
        self._tester_agent = tester_agent
        self._fixer_agent = fixer_agent

    def execute(
        self,
        root: str,
        constitution: str,
        task: str,
        skills: dict[Agents, list[dict]],
    ) -> dict:
        task_id = self._task_id_parser.parse(task)
        goal = self._task_goal_parser.parse(task)
        participants = self._participants_parser.parse(task)
        sequence_language = self._sequence_language_parser.parse(task)
        sequence_code = self._sequence_code_parser.parse(task)
        gherkin_scenarios = self._gherkin_scenarios_parser.parse(task)

        self._builder.add_task_id(task_id)
        self._builder.add_task_goal(goal)

        for participant in participants:
            self._builder.add_participant(participant)

        if sequence_language:
            self._builder.add_sequence_language(sequence_language)

        if sequence_code:
            self._builder.add_sequence_code(sequence_code)

        for scenario in gherkin_scenarios:
            self._builder.add_gherkin_scenario(scenario)

        build_result = self._builder.build()

        target_participants = [
            participant for participant in build_result["participants"] if participant["type"] == "target"
        ]
        related_interfaces = [
            participant for participant in build_result["participants"] if participant["type"] == "related"
        ]

        tree = self._project_tree.get()
        sequence = build_result["sequence"]
        current_interfaces = build_result["participants"]

        messages = []
        metrics = []

        researcher_agent_result = self._researcher_agent.run(
            root=root,
            tree=tree,
            task_id=task_id,
            goal=goal,
            participants=current_interfaces,
            sequence=sequence,
            skills=skills[Agents.RESEARCHJER],
        )
        messages.extend(researcher_agent_result["messages"])
        metrics.extend(researcher_agent_result["metrics"])

        for participant in target_participants:
            implementer_agent_result = self._implementer_agent.run(
                root=root,
                goal=goal,
                current_fqn=participant["fqn"],
                current_interface=participant["interface"],
                related_interfaces=related_interfaces,
                sequence=sequence,
                constitution=constitution,
                researcher_agent_results=researcher_agent_result["final"],
                skills=skills[Agents.IMPLEMENTER],
            )
            messages.extend(implementer_agent_result["messages"])
            metrics.extend(implementer_agent_result["metrics"])

        for scenario in build_result["gherkin"]:
            tester_agent_result = self._tester_agent.run(
                root=root,
                current_gherkin=scenario,
                current_interfaces=current_interfaces,
                sequence=sequence,
                skills=skills[Agents.TESTER],
            )
            messages.extend(tester_agent_result["messages"])
            metrics.extend(tester_agent_result["metrics"])

            if tester_agent_result["final"]["status"] == AgentTestResultStatus.PASSED:
                continue

            implementation_file = Path(implementer_agent_result["final"]["target_file"])
            test_file = Path(tester_agent_result["final"]["target_file"])

            fixer_agent_result = self._fixer_agent.run(
                current_implementation_file=implementation_file,
                current_implementation=self._file_reader.read(implementation_file),
                current_test_file=test_file,
                current_test=self._file_reader.read(test_file),
                tester_agent_result=tester_agent_result["final"],
                skills=skills[Agents.FIXER],
            )
            messages.extend(fixer_agent_result["messages"])
            metrics.extend(fixer_agent_result["metrics"])

        return {
            "messages": messages,
            "metrics": metrics,
        }
