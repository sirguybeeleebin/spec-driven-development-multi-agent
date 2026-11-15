from copy import deepcopy

from internal.models import Task


class TaskBuilder:
    def __init__(self) -> None:
        self.data = {
            "task": {},
            "participants": [],
            "sequence": {},
            "gherkin": [],
        }

    def add_task_id(self, task_id: str) -> None:
        self.data["task"]["id"] = task_id

    def add_task_goal(self, goal: str) -> None:
        self.data["task"]["goal"] = goal

    def add_participant(self) -> int:
        participant_ref = len(self.data["participants"])

        self.data["participants"].append(
            {
                "fqn": "",
                "type": "",
                "description": "",
                "steps": [],
                "interface": {
                    "language": "",
                    "code": "",
                },
            }
        )

        return participant_ref

    def add_participant_fqn(self, participant_ref: int, fqn: str) -> None:
        self.data["participants"][participant_ref]["fqn"] = fqn

    def add_participant_type(self, participant_ref: int, participant_type: str) -> None:
        self.data["participants"][participant_ref]["type"] = participant_type

    def add_participant_description(self, participant_ref: int, description: str) -> None:
        self.data["participants"][participant_ref]["description"] = description

    def add_participant_steps(self, participant_ref: int, steps: list[str]) -> None:
        self.data["participants"][participant_ref]["steps"] = steps

    def add_participant_returns(self, participant_ref: int, returns: str | None) -> None:
        if returns is not None:
            self.data["participants"][participant_ref]["returns"] = returns

    def add_participant_interface_language(self, participant_ref: int, language: str) -> None:
        self.data["participants"][participant_ref]["interface"]["language"] = language

    def add_participant_interface_code(self, participant_ref: int, code: str) -> None:
        self.data["participants"][participant_ref]["interface"]["code"] = code

    def add_sequence_language(self, language: str) -> None:
        self.data["sequence"]["language"] = language

    def add_sequence_code(self, code: str) -> None:
        self.data["sequence"]["code"] = code

    def add_gherkin_scenario(self) -> int:
        scenario_ref = len(self.data["gherkin"])

        self.data["gherkin"].append(
            {
                "scenario": "",
                "fqn": [],
                "given": [],
                "when": [],
                "then": [],
            }
        )

        return scenario_ref

    def add_gherkin_scenario_name(self, scenario_ref: int, scenario: str) -> None:
        self.data["gherkin"][scenario_ref]["scenario"] = scenario

    def add_gherkin_fqns(self, scenario_ref: int, fqns: list[str]) -> None:
        self.data["gherkin"][scenario_ref]["fqn"] = fqns

    def add_gherkin_given(self, scenario_ref: int, given: list[str]) -> None:
        self.data["gherkin"][scenario_ref]["given"] = given

    def add_gherkin_when(self, scenario_ref: int, when: list[str]) -> None:
        self.data["gherkin"][scenario_ref]["when"] = when

    def add_gherkin_then(self, scenario_ref: int, then: list[str]) -> None:
        self.data["gherkin"][scenario_ref]["then"] = then

    def build(self) -> Task:
        data = deepcopy(self.data)

        self.data = {
            "task": {},
            "participants": [],
            "sequence": {},
            "gherkin": [],
        }

        return data
