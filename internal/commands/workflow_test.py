from unittest.mock import Mock, call

import pytest

from internal.commands.workflow import RunWorkflowCommand
from internal.models import Agents, AgentTestResultStatus, TaskStatus


@pytest.fixture
def setup_command():
    task_id_parser = Mock()
    task_id_parser.parse.side_effect = ["001", "002"]

    task_goal_parser = Mock()
    task_goal_parser.parse.side_effect = ["task 001 goal", "task 002 goal"]

    participants_parser = Mock()
    participants_parser.parse.return_value = []

    participant_fqn_parser = Mock()
    participant_type_parser = Mock()
    participant_description_parser = Mock()
    participant_steps_parser = Mock()
    participant_returns_parser = Mock()
    participant_interface_language_parser = Mock()
    participant_interface_code_parser = Mock()

    sequence_language_parser = Mock()
    sequence_language_parser.parse.return_value = None

    sequence_code_parser = Mock()
    sequence_code_parser.parse.return_value = None

    gherkin_scenarios_parser = Mock()
    gherkin_scenarios_parser.return_value = []
    gherkin_scenarios_parser.parse.return_value = []

    gherkin_scenario_parser = Mock()
    gherkin_fqns_parser = Mock()
    gherkin_given_parser = Mock()
    gherkin_when_parser = Mock()
    gherkin_then_parser = Mock()

    graph_nodes_parser = Mock()
    graph_nodes_parser.parse.return_value = ["001", "002"]

    graph_edges_parser = Mock()
    graph_edges_parser.parse.return_value = ["001 --> 002"]

    task_builder = Mock()
    task_builder.build.side_effect = [
        {
            "task_id": "001",
            "goal": "task 001 goal",
            "participants": [],
            "sequence": {},
            "gherkin": [],
        },
        {
            "task_id": "002",
            "goal": "task 002 goal",
            "participants": [],
            "sequence": {},
            "gherkin": [],
        },
    ]

    graph_builder = Mock()
    graph_builder.build.return_value = {
        "nodes": ["001", "002"],
        "edges": [
            {
                "source": {"task_id": "001"},
                "target": {"task_id": "002"},
            },
        ],
    }

    project_tree = Mock()
    project_tree.get.return_value = "project tree"

    researcher_agent = Mock()
    researcher_agent.run.side_effect = [
        {
            "messages": ["task 001 researcher message"],
            "metrics": [{"task_id": "001"}],
            "final": {"task_id": "001"},
        },
        {
            "messages": ["task 002 researcher message"],
            "metrics": [{"task_id": "002"}],
            "final": {"task_id": "002"},
        },
    ]

    implementer_agent = Mock()
    tester_agent = Mock()
    fixer_agent = Mock()

    command = RunWorkflowCommand(
        task_id_parser=task_id_parser,
        task_goal_parser=task_goal_parser,
        participants_parser=participants_parser,
        participant_fqn_parser=participant_fqn_parser,
        participant_type_parser=participant_type_parser,
        participant_description_parser=participant_description_parser,
        participant_steps_parser=participant_steps_parser,
        participant_returns_parser=participant_returns_parser,
        participant_interface_language_parser=participant_interface_language_parser,
        participant_interface_code_parser=participant_interface_code_parser,
        sequence_language_parser=sequence_language_parser,
        sequence_code_parser=sequence_code_parser,
        gherkin_scenarios_parser=gherkin_scenarios_parser,
        gherkin_scenario_parser=gherkin_scenario_parser,
        gherkin_fqns_parser=gherkin_fqns_parser,
        gherkin_given_parser=gherkin_given_parser,
        gherkin_when_parser=gherkin_when_parser,
        gherkin_then_parser=gherkin_then_parser,
        graph_nodes_parser=graph_nodes_parser,
        graph_edges_parser=graph_edges_parser,
        task_builder=task_builder,
        graph_builder=graph_builder,
        project_tree=project_tree,
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )

    tasks = [
        "task 001 content",
        "task 002 content",
    ]

    skills = {
        Agents.RESEARCHJER: [{"name": "researcher skill"}],
        Agents.IMPLEMENTER: [{"name": "implementer skill"}],
        Agents.TESTER: [{"name": "tester skill"}],
        Agents.FIXER: [{"name": "fixer skill"}],
    }

    return {
        "command": command,
        "task_id_parser": task_id_parser,
        "task_goal_parser": task_goal_parser,
        "participants_parser": participants_parser,
        "participant_fqn_parser": participant_fqn_parser,
        "participant_type_parser": participant_type_parser,
        "participant_description_parser": participant_description_parser,
        "participant_steps_parser": participant_steps_parser,
        "participant_returns_parser": participant_returns_parser,
        "participant_interface_language_parser": participant_interface_language_parser,
        "participant_interface_code_parser": participant_interface_code_parser,
        "sequence_language_parser": sequence_language_parser,
        "sequence_code_parser": sequence_code_parser,
        "gherkin_scenarios_parser": gherkin_scenarios_parser,
        "gherkin_scenario_parser": gherkin_scenario_parser,
        "gherkin_fqns_parser": gherkin_fqns_parser,
        "gherkin_given_parser": gherkin_given_parser,
        "gherkin_when_parser": gherkin_when_parser,
        "gherkin_then_parser": gherkin_then_parser,
        "graph_nodes_parser": graph_nodes_parser,
        "graph_edges_parser": graph_edges_parser,
        "task_builder": task_builder,
        "graph_builder": graph_builder,
        "project_tree": project_tree,
        "researcher_agent": researcher_agent,
        "implementer_agent": implementer_agent,
        "tester_agent": tester_agent,
        "fixer_agent": fixer_agent,
        "tasks": tasks,
        "skills": skills,
    }


def execute(data, tasks=None, graph="workflow graph"):
    return data["command"].execute(
        root="/project",
        constitution="project constitution",
        tasks=tasks if tasks is not None else data["tasks"],
        graph=graph,
        skills=data["skills"],
    )


def test_execute_parses_tasks_and_builds_task_graph(setup_command):
    data = setup_command

    execute(data)

    data["graph_nodes_parser"].parse.assert_called_once_with("workflow graph")
    data["graph_edges_parser"].parse.assert_called_once_with("workflow graph")

    data["task_id_parser"].parse.assert_has_calls(
        [
            call("task 001 content"),
            call("task 002 content"),
        ],
    )
    data["task_goal_parser"].parse.assert_has_calls(
        [
            call("task 001 content"),
            call("task 002 content"),
        ],
    )

    data["task_builder"].add_task_id.assert_has_calls(
        [
            call("001"),
            call("002"),
        ],
    )
    data["task_builder"].add_task_goal.assert_has_calls(
        [
            call("task 001 goal"),
            call("task 002 goal"),
        ],
    )
    data["task_builder"].build.assert_has_calls(
        [
            call(),
            call(),
        ],
    )

    data["graph_builder"].add_node.assert_has_calls(
        [
            call("001"),
            call("002"),
        ],
    )
    data["graph_builder"].add_edge.assert_called_once_with("001 --> 002")
    data["graph_builder"].build.assert_called_once_with()


def test_execute_runs_researcher_in_dependency_order(setup_command):
    data = setup_command

    result = execute(data)

    assert data["researcher_agent"].run.call_args_list == [
        call(
            root="/project",
            tree="project tree",
            task_id="001",
            goal="task 001 goal",
            participants=[],
            sequence={},
            skills=data["skills"][Agents.RESEARCHJER],
        ),
        call(
            root="/project",
            tree="project tree",
            task_id="002",
            goal="task 002 goal",
            participants=[],
            sequence={},
            skills=data["skills"][Agents.RESEARCHJER],
        ),
    ]

    assert result["task_statuses"] == {
        "001": TaskStatus.SUCCESS,
        "002": TaskStatus.SUCCESS,
    }

    assert [task["task_id"] for task in result["task_results"]] == [
        "001",
        "002",
    ]


def test_execute_returns_task_results(setup_command):
    data = setup_command

    result = execute(data)

    assert result["task_results"] == [
        {
            "task_id": "001",
            "status": TaskStatus.SUCCESS,
            "messages": ["task 001 researcher message"],
            "metrics": [{"task_id": "001"}],
        },
        {
            "task_id": "002",
            "status": TaskStatus.SUCCESS,
            "messages": ["task 002 researcher message"],
            "metrics": [{"task_id": "002"}],
        },
    ]


def test_execute_returns_task_metrics(setup_command):
    data = setup_command

    result = execute(data)

    assert result["task_metrics"] == [
        [{"task_id": "001"}],
        [{"task_id": "002"}],
    ]


def test_execute_passes_project_tree_to_researcher(setup_command):
    data = setup_command

    execute(data)

    data["project_tree"].get.assert_called_once_with()

    assert all(call_args.kwargs["tree"] == "project tree" for call_args in data["researcher_agent"].run.call_args_list)


def test_execute_passes_skills_to_agents(setup_command):
    data = setup_command

    execute(data)

    assert all(
        call_args.kwargs["skills"] == data["skills"][Agents.RESEARCHJER]
        for call_args in data["researcher_agent"].run.call_args_list
    )


def test_execute_ignores_tasks_not_present_in_graph(setup_command):
    data = setup_command
    data["tasks"].append("task 003 content")
    data["task_id_parser"].parse.side_effect = ["001", "002", "003"]

    result = execute(data)

    assert result["task_statuses"] == {
        "001": TaskStatus.SUCCESS,
        "002": TaskStatus.SUCCESS,
    }

    assert data["task_builder"].build.call_count == 2


def test_execute_marks_dependent_tasks_as_hold_when_dependency_fails(
    setup_command,
):
    data = setup_command
    data["researcher_agent"].run.side_effect = RuntimeError("Task failed")

    result = execute(data)

    assert result["task_statuses"] == {
        "001": TaskStatus.ERROR,
        "002": TaskStatus.HOLD,
    }

    assert result["task_results"] == [
        {
            "task_id": "001",
            "status": TaskStatus.ERROR,
            "messages": [],
            "metrics": [],
        },
    ]

    data["researcher_agent"].run.assert_called_once()


def test_execute_runs_independent_tasks(setup_command):
    data = setup_command
    data["graph_edges_parser"].parse.return_value = []
    data["graph_builder"].build.return_value = {
        "nodes": ["001", "002"],
        "edges": [],
    }

    result = execute(data)

    assert result["task_statuses"] == {
        "001": TaskStatus.SUCCESS,
        "002": TaskStatus.SUCCESS,
    }

    assert data["researcher_agent"].run.call_count == 2


def test_execute_marks_only_failed_task_as_error(setup_command):
    data = setup_command
    data["graph_nodes_parser"].parse.return_value = ["001"]
    data["graph_edges_parser"].parse.return_value = []
    data["graph_builder"].build.return_value = {
        "nodes": ["001"],
        "edges": [],
    }
    data["task_id_parser"].parse.side_effect = ["001", "002"]
    data["task_builder"].build.side_effect = [
        {
            "task_id": "001",
            "goal": "task 001 goal",
            "participants": [],
            "sequence": {},
            "gherkin": [],
        },
    ]
    data["researcher_agent"].run.side_effect = RuntimeError("Task failed")

    result = execute(data, tasks=["task 001 content"])

    assert result["task_statuses"] == {
        "001": TaskStatus.ERROR,
    }

    assert result["task_results"] == [
        {
            "task_id": "001",
            "status": TaskStatus.ERROR,
            "messages": [],
            "metrics": [],
        },
    ]


def test_execute_does_not_run_dependent_task_after_failure(setup_command):
    data = setup_command
    data["researcher_agent"].run.side_effect = RuntimeError("Task failed")

    execute(data)

    data["researcher_agent"].run.assert_called_once()


def test_execute_handles_empty_graph(setup_command):
    data = setup_command
    data["graph_nodes_parser"].parse.return_value = []
    data["graph_edges_parser"].parse.return_value = []
    data["graph_builder"].build.return_value = {
        "nodes": [],
        "edges": [],
    }

    result = execute(data)

    assert result == {
        "task_statuses": {},
        "task_results": [],
        "task_metrics": [],
    }

    data["researcher_agent"].run.assert_not_called()
    data["task_builder"].build.assert_not_called()


def test_execute_passes_empty_messages_and_metrics(setup_command):
    data = setup_command
    data["graph_nodes_parser"].parse.return_value = ["001"]
    data["graph_edges_parser"].parse.return_value = []
    data["graph_builder"].build.return_value = {
        "nodes": ["001"],
        "edges": [],
    }
    data["researcher_agent"].run.side_effect = None
    data["researcher_agent"].run.return_value = {
        "messages": [],
        "metrics": [],
        "final": {},
    }

    result = execute(data, tasks=["task 001 content"])

    assert data["researcher_agent"].run.call_count == 1
    assert result["task_results"] == [
        {
            "task_id": "001",
            "status": TaskStatus.SUCCESS,
            "messages": [],
            "metrics": [],
        },
    ]


def test_execute_does_not_run_agents_for_tasks_outside_graph(setup_command):
    data = setup_command
    data["graph_nodes_parser"].parse.return_value = []
    data["graph_edges_parser"].parse.return_value = []
    data["graph_builder"].build.return_value = {
        "nodes": [],
        "edges": [],
    }

    result = execute(data)

    assert result["task_statuses"] == {}
    data["researcher_agent"].run.assert_not_called()


def test_execute_runs_implementer_for_target_participants(setup_command):
    data = setup_command
    data["participants_parser"].parse.return_value = ["target participant"]
    data["participant_fqn_parser"].parse.return_value = "app.services.UserService"
    data["participant_type_parser"].parse.return_value = "target"
    data["participant_description_parser"].parse.return_value = "User service"
    data["participant_steps_parser"].parse.return_value = ["Create user"]
    data["participant_returns_parser"].parse.return_value = "User"
    data["participant_interface_language_parser"].parse.return_value = "python"
    data["participant_interface_code_parser"].parse.return_value = "class UserService: ..."
    data["task_builder"].build.side_effect = [
        {
            "task_id": "001",
            "goal": "task 001 goal",
            "participants": [
                {
                    "fqn": "app.services.UserService",
                    "type": "target",
                    "description": "User service",
                    "steps": ["Create user"],
                    "returns": "User",
                    "interface": {
                        "language": "python",
                        "code": "class UserService: ...",
                    },
                },
            ],
            "sequence": {},
            "gherkin": [],
        },
    ]
    data["graph_nodes_parser"].parse.return_value = ["001"]
    data["graph_edges_parser"].parse.return_value = []
    data["graph_builder"].build.return_value = {
        "nodes": ["001"],
        "edges": [],
    }

    execute(data, tasks=["task 001 content"])

    data["implementer_agent"].run.assert_called_once_with(
        root="/project",
        goal="task 001 goal",
        current_fqn="app.services.UserService",
        current_interface={
            "language": "python",
            "code": "class UserService: ...",
        },
        related_interfaces=[],
        sequence={},
        constitution="project constitution",
        researcher_agent_results={"task_id": "001"},
        skills=data["skills"][Agents.IMPLEMENTER],
    )


def test_execute_runs_tester_for_gherkin_scenarios(setup_command):
    data = setup_command
    data["gherkin_scenarios_parser"].parse.return_value = ["scenario"]
    data["gherkin_scenario_parser"].parse.return_value = "create user"
    data["gherkin_fqns_parser"].parse.return_value = ["app.services.UserService"]
    data["gherkin_given_parser"].parse.return_value = ["user data"]
    data["gherkin_when_parser"].parse.return_value = ["create user"]
    data["gherkin_then_parser"].parse.return_value = ["user is created"]
    data["task_builder"].build.side_effect = [
        {
            "task_id": "001",
            "goal": "task 001 goal",
            "participants": [],
            "sequence": {},
            "gherkin": [
                {
                    "scenario": "create user",
                    "fqns": ["app.services.UserService"],
                    "given": ["user data"],
                    "when": ["create user"],
                    "then": ["user is created"],
                },
            ],
        },
    ]
    data["graph_nodes_parser"].parse.return_value = ["001"]
    data["graph_edges_parser"].parse.return_value = []
    data["graph_builder"].build.return_value = {
        "nodes": ["001"],
        "edges": [],
    }
    data["tester_agent"].run.return_value = {
        "messages": ["tester message"],
        "metrics": [{"tester": "metric"}],
        "final": {"status": AgentTestResultStatus.PASSED},
    }

    result = execute(data, tasks=["task 001 content"])

    data["tester_agent"].run.assert_called_once_with(
        root="/project",
        current_gherkin={
            "scenario": "create user",
            "fqns": ["app.services.UserService"],
            "given": ["user data"],
            "when": ["create user"],
            "then": ["user is created"],
        },
        current_interfaces=[],
        sequence={},
        skills=data["skills"][Agents.TESTER],
    )

    assert result["task_results"][0]["messages"] == [
        "task 001 researcher message",
        "tester message",
    ]
