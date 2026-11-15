from pathlib import Path
from unittest.mock import Mock, call

import pytest

from internal.commands.task import RunTaskCommand
from internal.models import Agents, AgentTestResultStatus


@pytest.fixture
def setup_command():
    task = "task content"
    root = "/project"
    constitution = "project constitution"

    participants = [
        {
            "fqn": "app.services.UserService",
            "type": "target",
            "interface": {"language": "python", "code": "class UserService: ..."},
        },
        {
            "fqn": "app.repositories.UserRepository",
            "type": "related",
            "interface": {
                "language": "python",
                "code": "class UserRepository: ...",
            },
        },
    ]
    sequence = {"language": "mermaid", "code": "sequenceDiagram"}
    gherkin = [
        {
            "scenario": "Create user",
            "fqns": ["app.services.UserService"],
            "given": ["user data"],
            "when": ["create user"],
            "then": ["user is created"],
        },
    ]

    build_result = {
        "participants": participants,
        "sequence": sequence,
        "gherkin": gherkin,
    }

    task_id_parser = Mock()
    task_id_parser.parse.return_value = "001"
    task_goal_parser = Mock()
    task_goal_parser.parse.return_value = "Create a user"
    participants_parser = Mock()
    participants_parser.parse.return_value = participants
    sequence_language_parser = Mock()
    sequence_language_parser.parse.return_value = "mermaid"
    sequence_code_parser = Mock()
    sequence_code_parser.parse.return_value = "sequenceDiagram"
    gherkin_scenarios_parser = Mock()
    gherkin_scenarios_parser.parse.return_value = gherkin

    builder = Mock()
    builder.build.return_value = build_result

    project_tree = Mock()
    project_tree.get.return_value = "project tree"

    file_reader = Mock()
    file_reader.read.side_effect = lambda path: f"content of {path}"

    researcher_agent = Mock()
    researcher_agent.run.return_value = {
        "final": {"research": "results"},
        "messages": ["researcher message"],
        "metrics": [{"agent": "researcher"}],
    }

    implementer_agent = Mock()
    implementer_agent.run.return_value = {
        "final": {"target_file": "/project/app/services/user.py"},
        "messages": ["implementer message"],
        "metrics": [{"agent": "implementer"}],
    }

    tester_agent = Mock()
    tester_agent.run.return_value = {
        "final": {
            "status": AgentTestResultStatus.PASSED,
            "target_file": "/project/tests/test_user.py",
        },
        "messages": ["tester message"],
        "metrics": [{"agent": "tester"}],
    }

    fixer_agent = Mock()
    fixer_agent.run.return_value = {
        "final": {},
        "messages": ["fixer message"],
        "metrics": [{"agent": "fixer"}],
    }

    command = RunTaskCommand(
        task_id_parser=task_id_parser,
        task_goal_parser=task_goal_parser,
        participants_parser=participants_parser,
        sequence_language_parser=sequence_language_parser,
        sequence_code_parser=sequence_code_parser,
        gherkin_scenarios_parser=gherkin_scenarios_parser,
        builder=builder,
        project_tree=project_tree,
        file_reader=file_reader,
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )

    skills = {
        Agents.RESEARCHJER: [{"name": "researcher skill"}],
        Agents.IMPLEMENTER: [{"name": "implementer skill"}],
        Agents.TESTER: [{"name": "tester skill"}],
        Agents.FIXER: [{"name": "fixer skill"}],
    }

    return {
        "command": command,
        "task": task,
        "root": root,
        "constitution": constitution,
        "skills": skills,
        "participants": participants,
        "sequence": sequence,
        "gherkin": gherkin,
        "task_id_parser": task_id_parser,
        "task_goal_parser": task_goal_parser,
        "participants_parser": participants_parser,
        "sequence_language_parser": sequence_language_parser,
        "sequence_code_parser": sequence_code_parser,
        "gherkin_scenarios_parser": gherkin_scenarios_parser,
        "builder": builder,
        "project_tree": project_tree,
        "file_reader": file_reader,
        "researcher_agent": researcher_agent,
        "implementer_agent": implementer_agent,
        "tester_agent": tester_agent,
        "fixer_agent": fixer_agent,
    }


def test_execute_builds_task_and_runs_agents(setup_command):
    data = setup_command

    result = data["command"].execute(
        root=data["root"],
        constitution=data["constitution"],
        task=data["task"],
        skills=data["skills"],
    )

    data["task_id_parser"].parse.assert_called_once_with(data["task"])
    data["task_goal_parser"].parse.assert_called_once_with(data["task"])
    data["participants_parser"].parse.assert_called_once_with(data["task"])
    data["sequence_language_parser"].parse.assert_called_once_with(data["task"])
    data["sequence_code_parser"].parse.assert_called_once_with(data["task"])
    data["gherkin_scenarios_parser"].parse.assert_called_once_with(data["task"])

    data["builder"].add_task_id.assert_called_once_with("001")
    data["builder"].add_task_goal.assert_called_once_with("Create a user")
    data["builder"].add_participant.assert_has_calls([call(participant) for participant in data["participants"]])
    data["builder"].add_sequence_language.assert_called_once_with("mermaid")
    data["builder"].add_sequence_code.assert_called_once_with("sequenceDiagram")
    data["builder"].add_gherkin_scenario.assert_called_once_with(data["gherkin"][0])
    data["builder"].build.assert_called_once_with()

    data["project_tree"].get.assert_called_once_with()

    data["researcher_agent"].run.assert_called_once_with(
        root=data["root"],
        tree="project tree",
        task_id="001",
        goal="Create a user",
        participants=data["participants"],
        sequence=data["sequence"],
        skills=data["skills"][Agents.RESEARCHJER],
    )

    data["implementer_agent"].run.assert_called_once_with(
        root=data["root"],
        goal="Create a user",
        current_fqn="app.services.UserService",
        current_interface=data["participants"][0]["interface"],
        related_interfaces=[data["participants"][1]],
        sequence=data["sequence"],
        constitution=data["constitution"],
        researcher_agent_results={"research": "results"},
        skills=data["skills"][Agents.IMPLEMENTER],
    )

    data["tester_agent"].run.assert_called_once_with(
        root=data["root"],
        current_gherkin=data["gherkin"][0],
        current_interfaces=data["participants"],
        sequence=data["sequence"],
        skills=data["skills"][Agents.TESTER],
    )

    data["fixer_agent"].run.assert_not_called()
    data["file_reader"].read.assert_not_called()

    assert result == {
        "messages": [
            "researcher message",
            "implementer message",
            "tester message",
        ],
        "metrics": [
            {"agent": "researcher"},
            {"agent": "implementer"},
            {"agent": "tester"},
        ],
    }


def test_execute_runs_fixer_when_tester_fails(setup_command):
    data = setup_command

    data["tester_agent"].run.return_value = {
        "final": {
            "status": AgentTestResultStatus.FAILED,
            "target_file": "/project/tests/test_user.py",
        },
        "messages": ["tester message"],
        "metrics": [{"agent": "tester"}],
    }

    result = data["command"].execute(
        root=data["root"],
        constitution=data["constitution"],
        task=data["task"],
        skills=data["skills"],
    )

    implementation_file = Path("/project/app/services/user.py")
    test_file = Path("/project/tests/test_user.py")

    data["file_reader"].read.assert_has_calls(
        [
            call(implementation_file),
            call(test_file),
        ]
    )

    data["fixer_agent"].run.assert_called_once_with(
        current_implementation_file=implementation_file,
        current_implementation=f"content of {implementation_file}",
        current_test_file=test_file,
        current_test=f"content of {test_file}",
        tester_agent_result={
            "status": AgentTestResultStatus.FAILED,
            "target_file": "/project/tests/test_user.py",
        },
        skills=data["skills"][Agents.FIXER],
    )

    assert result == {
        "messages": [
            "researcher message",
            "implementer message",
            "tester message",
            "fixer message",
        ],
        "metrics": [
            {"agent": "researcher"},
            {"agent": "implementer"},
            {"agent": "tester"},
            {"agent": "fixer"},
        ],
    }


def test_execute_skips_empty_sequence_sections(setup_command):
    data = setup_command
    data["sequence_language_parser"].parse.return_value = ""
    data["sequence_code_parser"].parse.return_value = ""

    data["command"].execute(
        root=data["root"],
        constitution=data["constitution"],
        task=data["task"],
        skills=data["skills"],
    )

    data["builder"].add_sequence_language.assert_not_called()
    data["builder"].add_sequence_code.assert_not_called()


def test_execute_does_not_run_implementer_for_related_participants(
    setup_command,
):
    data = setup_command
    data["builder"].build.return_value["participants"] = [
        data["participants"][1],
    ]

    data["command"].execute(
        root=data["root"],
        constitution=data["constitution"],
        task=data["task"],
        skills=data["skills"],
    )

    data["implementer_agent"].run.assert_not_called()


def test_execute_aggregates_messages_and_metrics_from_multiple_scenarios(
    setup_command,
):
    data = setup_command
    second_scenario = {
        "scenario": "Update user",
        "fqns": ["app.services.UserService"],
        "given": ["existing user"],
        "when": ["update user"],
        "then": ["user is updated"],
    }
    data["builder"].build.return_value["gherkin"] = [
        data["gherkin"][0],
        second_scenario,
    ]
    data["tester_agent"].run.side_effect = [
        {
            "final": {
                "status": AgentTestResultStatus.PASSED,
                "target_file": "/project/tests/test_user.py",
            },
            "messages": ["first tester message"],
            "metrics": [{"scenario": "first"}],
        },
        {
            "final": {
                "status": AgentTestResultStatus.PASSED,
                "target_file": "/project/tests/test_user.py",
            },
            "messages": ["second tester message"],
            "metrics": [{"scenario": "second"}],
        },
    ]

    result = data["command"].execute(
        root=data["root"],
        constitution=data["constitution"],
        task=data["task"],
        skills=data["skills"],
    )

    assert data["tester_agent"].run.call_count == 2
    assert result["messages"] == [
        "researcher message",
        "implementer message",
        "first tester message",
        "second tester message",
    ]
    assert result["metrics"] == [
        {"agent": "researcher"},
        {"agent": "implementer"},
        {"scenario": "first"},
        {"scenario": "second"},
    ]
