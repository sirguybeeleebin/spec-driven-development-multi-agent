from pathlib import Path
from typing import Protocol

from internal.models import Agents, AgentTestResultStatus, TaskStatus


class StringParser(Protocol):
    def parse(self, text: str) -> str: ...


class OptionalStringParser(Protocol):
    def parse(self, text: str) -> str | None: ...


class ListParser(Protocol):
    def parse(self, text: str) -> list[str]: ...


class ProjectTree(Protocol):
    def get(self) -> str: ...


class TaskBuilder(Protocol):
    def add_task_id(self, task_id: str) -> None: ...

    def add_task_goal(self, goal: str) -> None: ...

    def add_participant(self) -> int: ...

    def add_participant_fqn(self, participant_ref: int, fqn: str) -> None: ...

    def add_participant_type(
        self,
        participant_ref: int,
        participant_type: str,
    ) -> None: ...

    def add_participant_description(
        self,
        participant_ref: int,
        description: str,
    ) -> None: ...

    def add_participant_steps(
        self,
        participant_ref: int,
        steps: list[str],
    ) -> None: ...

    def add_participant_returns(
        self,
        participant_ref: int,
        returns: str,
    ) -> None: ...

    def add_participant_interface_language(
        self,
        participant_ref: int,
        language: str,
    ) -> None: ...

    def add_participant_interface_code(
        self,
        participant_ref: int,
        code: str,
    ) -> None: ...

    def add_sequence_language(self, language: str) -> None: ...

    def add_sequence_code(self, code: str) -> None: ...

    def add_gherkin_scenario(self) -> int: ...

    def add_gherkin_scenario_name(
        self,
        scenario_ref: int,
        scenario: str,
    ) -> None: ...

    def add_gherkin_fqns(
        self,
        scenario_ref: int,
        fqns: list[str],
    ) -> None: ...

    def add_gherkin_given(
        self,
        scenario_ref: int,
        given: list[str],
    ) -> None: ...

    def add_gherkin_when(
        self,
        scenario_ref: int,
        when: list[str],
    ) -> None: ...

    def add_gherkin_then(
        self,
        scenario_ref: int,
        then: list[str],
    ) -> None: ...

    def build(self) -> dict: ...


class GraphBuilder(Protocol):
    def add_node(self, node: str) -> None: ...

    def add_edge(self, edge: str) -> None: ...

    def build(self) -> dict: ...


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


class RunWorkflowCommand:
    def __init__(
        self,
        *,
        task_id_parser: StringParser,
        task_goal_parser: StringParser,
        participants_parser: ListParser,
        participant_fqn_parser: StringParser,
        participant_type_parser: StringParser,
        participant_description_parser: StringParser,
        participant_steps_parser: ListParser,
        participant_returns_parser: StringParser,
        participant_interface_language_parser: StringParser,
        participant_interface_code_parser: StringParser,
        sequence_language_parser: OptionalStringParser,
        sequence_code_parser: OptionalStringParser,
        gherkin_scenarios_parser: ListParser,
        gherkin_scenario_parser: StringParser,
        gherkin_fqns_parser: ListParser,
        gherkin_given_parser: ListParser,
        gherkin_when_parser: ListParser,
        gherkin_then_parser: ListParser,
        graph_nodes_parser: ListParser,
        graph_edges_parser: ListParser,
        task_builder: TaskBuilder,
        graph_builder: GraphBuilder,
        project_tree: ProjectTree,
        researcher_agent: ResearcherAgent,
        implementer_agent: ImplementerAgent,
        tester_agent: TesterAgent,
        fixer_agent: FixerAgent,
    ) -> None:
        self._task_id_parser = task_id_parser
        self._task_goal_parser = task_goal_parser
        self._participants_parser = participants_parser
        self._participant_fqn_parser = participant_fqn_parser
        self._participant_type_parser = participant_type_parser
        self._participant_description_parser = participant_description_parser
        self._participant_steps_parser = participant_steps_parser
        self._participant_returns_parser = participant_returns_parser
        self._participant_interface_language_parser = participant_interface_language_parser
        self._participant_interface_code_parser = participant_interface_code_parser
        self._sequence_language_parser = sequence_language_parser
        self._sequence_code_parser = sequence_code_parser
        self._gherkin_scenarios_parser = gherkin_scenarios_parser
        self._gherkin_scenario_parser = gherkin_scenario_parser
        self._gherkin_fqns_parser = gherkin_fqns_parser
        self._gherkin_given_parser = gherkin_given_parser
        self._gherkin_when_parser = gherkin_when_parser
        self._gherkin_then_parser = gherkin_then_parser
        self._graph_nodes_parser = graph_nodes_parser
        self._graph_edges_parser = graph_edges_parser
        self._task_builder = task_builder
        self._graph_builder = graph_builder
        self._project_tree = project_tree
        self._researcher_agent = researcher_agent
        self._implementer_agent = implementer_agent
        self._tester_agent = tester_agent
        self._fixer_agent = fixer_agent

    def execute(
        self,
        *,
        root: str,
        constitution: str,
        tasks: list[str],
        graph: str,
        skills: dict[Agents, list[dict]],
    ) -> dict:
        nodes = self._graph_nodes_parser.parse(graph)
        graph_task_ids = set(nodes)

        built_tasks = []

        for task in tasks:
            task_id = self._task_id_parser.parse(task)

            if task_id not in graph_task_ids:
                continue

            self._task_builder.add_task_id(task_id)
            self._task_builder.add_task_goal(
                self._task_goal_parser.parse(task),
            )

            participants = self._participants_parser.parse(task)

            for participant in participants:
                participant_ref = self._task_builder.add_participant()

                fqn = self._participant_fqn_parser.parse(participant)
                self._task_builder.add_participant_fqn(participant_ref, fqn)

                participant_type = self._participant_type_parser.parse(participant)
                self._task_builder.add_participant_type(
                    participant_ref,
                    participant_type,
                )

                description = self._participant_description_parser.parse(participant)
                self._task_builder.add_participant_description(
                    participant_ref,
                    description,
                )

                steps = self._participant_steps_parser.parse(participant)
                self._task_builder.add_participant_steps(participant_ref, steps)

                returns = self._participant_returns_parser.parse(participant)
                self._task_builder.add_participant_returns(
                    participant_ref,
                    returns,
                )

                language = self._participant_interface_language_parser.parse(
                    participant,
                )
                self._task_builder.add_participant_interface_language(
                    participant_ref,
                    language,
                )

                code = self._participant_interface_code_parser.parse(participant)
                self._task_builder.add_participant_interface_code(
                    participant_ref,
                    code,
                )

            sequence_language = self._sequence_language_parser.parse(task)

            if sequence_language is not None:
                self._task_builder.add_sequence_language(sequence_language)

            sequence_code = self._sequence_code_parser.parse(task)

            if sequence_code is not None:
                self._task_builder.add_sequence_code(sequence_code)

            scenarios = self._gherkin_scenarios_parser.parse(task)

            for scenario in scenarios:
                scenario_ref = self._task_builder.add_gherkin_scenario()

                scenario_name = self._gherkin_scenario_parser.parse(scenario)
                self._task_builder.add_gherkin_scenario_name(
                    scenario_ref,
                    scenario_name,
                )

                fqns = self._gherkin_fqns_parser.parse(scenario)
                self._task_builder.add_gherkin_fqns(scenario_ref, fqns)

                given = self._gherkin_given_parser.parse(scenario)
                self._task_builder.add_gherkin_given(scenario_ref, given)

                when = self._gherkin_when_parser.parse(scenario)
                self._task_builder.add_gherkin_when(scenario_ref, when)

                then = self._gherkin_then_parser.parse(scenario)
                self._task_builder.add_gherkin_then(scenario_ref, then)

            built_tasks.append(self._task_builder.build())

        for node in nodes:
            self._graph_builder.add_node(node)

        edges = self._graph_edges_parser.parse(graph)

        for edge in edges:
            self._graph_builder.add_edge(edge)

        built_graph = self._graph_builder.build()
        tree = self._project_tree.get()

        task_statuses = {task["task_id"]: TaskStatus.IDLE for task in built_tasks}
        ancestors: dict[str, list[str]] = {task["task_id"]: [] for task in built_tasks}

        for edge in built_graph["edges"]:
            source_task_id = edge["source"]["task_id"]
            target_task_id = edge["target"]["task_id"]
            ancestors[target_task_id].append(source_task_id)

        results = []

        while True:
            ready_tasks = []

            for task in built_tasks:
                task_id = task["task_id"]

                if task_statuses[task_id] != TaskStatus.IDLE:
                    continue

                dependencies = ancestors[task_id]

                deps_ok = all(task_statuses[ancestor_id] is TaskStatus.SUCCESS for ancestor_id in dependencies)
                deps_failed = any(
                    task_statuses[ancestor_id] in (TaskStatus.ERROR, TaskStatus.HOLD) for ancestor_id in dependencies
                )

                if deps_failed:
                    task_statuses[task_id] = TaskStatus.HOLD
                elif deps_ok:
                    ready_tasks.append(task)

            if not ready_tasks:
                break

            for task in ready_tasks:
                task_id = task["task_id"]
                task_statuses[task_id] = TaskStatus.RUNNING

                messages = []
                metrics = []

                try:
                    researcher_agent_result = self._researcher_agent.run(
                        root=root,
                        tree=tree,
                        task_id=task_id,
                        goal=task["goal"],
                        participants=task["participants"],
                        sequence=task["sequence"],
                        skills=skills[Agents.RESEARCHJER],
                    )
                    messages.extend(researcher_agent_result["messages"])
                    metrics.extend(researcher_agent_result["metrics"])

                    researcher_agent_results = researcher_agent_result["final"]

                    target_participants = [
                        participant for participant in task["participants"] if participant["type"] == "target"
                    ]
                    related_interfaces = [
                        participant for participant in task["participants"] if participant["type"] == "related"
                    ]

                    implementation_results = {}

                    for participant in target_participants:
                        implementer_agent_result = self._implementer_agent.run(
                            root=root,
                            goal=task["goal"],
                            current_fqn=participant["fqn"],
                            current_interface=participant["interface"],
                            related_interfaces=related_interfaces,
                            sequence=task["sequence"],
                            constitution=constitution,
                            researcher_agent_results=researcher_agent_results,
                            skills=skills[Agents.IMPLEMENTER],
                        )
                        implementation_results[participant["fqn"]] = implementer_agent_result
                        messages.extend(implementer_agent_result["messages"])
                        metrics.extend(implementer_agent_result["metrics"])

                    for gherkin in task["gherkin"]:
                        tester_agent_result = self._tester_agent.run(
                            root=root,
                            current_gherkin=gherkin,
                            current_interfaces=task["participants"],
                            sequence=task["sequence"],
                            skills=skills[Agents.TESTER],
                        )
                        messages.extend(tester_agent_result["messages"])
                        metrics.extend(tester_agent_result["metrics"])

                        tester_agent_response = tester_agent_result["final"]

                        if tester_agent_response["status"] == AgentTestResultStatus.PASSED:
                            continue

                        implementation_result = next(
                            implementation_results[fqn] for fqn in gherkin["fqns"] if fqn in implementation_results
                        )

                        implementation_file = Path(
                            implementation_result["final"]["target_file"],
                        )
                        test_file = Path(tester_agent_response["target_file"])

                        fixer_agent_result = self._fixer_agent.run(
                            current_implementation_file=implementation_file,
                            current_implementation=implementation_file.read_text(
                                encoding="utf-8",
                            ),
                            current_test_file=test_file,
                            current_test=test_file.read_text(encoding="utf-8"),
                            tester_agent_result=tester_agent_response,
                            skills=skills[Agents.FIXER],
                        )
                        messages.extend(fixer_agent_result["messages"])
                        metrics.extend(fixer_agent_result["metrics"])

                except Exception:
                    task_statuses[task_id] = TaskStatus.ERROR
                else:
                    task_statuses[task_id] = TaskStatus.SUCCESS

                results.append(
                    {
                        "task_id": task_id,
                        "status": task_statuses[task_id],
                        "messages": messages,
                        "metrics": metrics,
                    },
                )

        return {
            "task_statuses": task_statuses,
            "task_results": results,
            "task_metrics": [result["metrics"] for result in results],
        }
