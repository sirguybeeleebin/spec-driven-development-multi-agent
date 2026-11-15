from internal.builders.task import TaskBuilder


def test_init_creates_empty_task_data():
    builder = TaskBuilder()

    assert builder.data == {
        "task": {},
        "participants": [],
        "sequence": {},
        "gherkin": [],
    }


def test_add_task_id():
    builder = TaskBuilder()

    builder.add_task_id("001")

    assert builder.data["task"]["id"] == "001"


def test_add_task_goal():
    builder = TaskBuilder()

    builder.add_task_goal("Implement user authentication")

    assert builder.data["task"]["goal"] == "Implement user authentication"


def test_add_participant_returns_reference():
    builder = TaskBuilder()

    participant_ref = builder.add_participant()

    assert participant_ref == 0


def test_add_participant_creates_empty_participant():
    builder = TaskBuilder()

    builder.add_participant()

    assert builder.data["participants"] == [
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
    ]


def test_add_participant_returns_incremental_references():
    builder = TaskBuilder()

    first_ref = builder.add_participant()
    second_ref = builder.add_participant()

    assert first_ref == 0
    assert second_ref == 1


def test_add_participant_fqn():
    builder = TaskBuilder()
    participant_ref = builder.add_participant()

    builder.add_participant_fqn(participant_ref, "internal.services.UserService")

    assert builder.data["participants"][participant_ref]["fqn"] == ("internal.services.UserService")


def test_add_participant_type():
    builder = TaskBuilder()
    participant_ref = builder.add_participant()

    builder.add_participant_type(participant_ref, "target")

    assert builder.data["participants"][participant_ref]["type"] == "target"


def test_add_participant_description():
    builder = TaskBuilder()
    participant_ref = builder.add_participant()

    builder.add_participant_description(
        participant_ref,
        "Handles user authentication",
    )

    assert builder.data["participants"][participant_ref]["description"] == ("Handles user authentication")


def test_add_participant_steps():
    builder = TaskBuilder()
    participant_ref = builder.add_participant()
    steps = [
        "Validate credentials",
        "Create authentication token",
    ]

    builder.add_participant_steps(participant_ref, steps)

    assert builder.data["participants"][participant_ref]["steps"] == steps


def test_add_participant_returns():
    builder = TaskBuilder()
    participant_ref = builder.add_participant()

    builder.add_participant_returns(participant_ref, "Authentication token")

    assert builder.data["participants"][participant_ref]["returns"] == ("Authentication token")


def test_add_participant_returns_none_does_not_add_field():
    builder = TaskBuilder()
    participant_ref = builder.add_participant()

    builder.add_participant_returns(participant_ref, None)

    assert "returns" not in builder.data["participants"][participant_ref]


def test_add_participant_interface_language():
    builder = TaskBuilder()
    participant_ref = builder.add_participant()

    builder.add_participant_interface_language(participant_ref, "python")

    assert builder.data["participants"][participant_ref]["interface"]["language"] == ("python")


def test_add_participant_interface_code():
    builder = TaskBuilder()
    participant_ref = builder.add_participant()
    code = "def authenticate(username: str, password: str) -> str: ..."

    builder.add_participant_interface_code(participant_ref, code)

    assert builder.data["participants"][participant_ref]["interface"]["code"] == code


def test_add_sequence_language():
    builder = TaskBuilder()

    builder.add_sequence_language("mermaid")

    assert builder.data["sequence"]["language"] == "mermaid"


def test_add_sequence_code():
    builder = TaskBuilder()
    code = "sequenceDiagram\n    Client->>Server: Request"

    builder.add_sequence_code(code)

    assert builder.data["sequence"]["code"] == code


def test_add_gherkin_scenario_returns_reference():
    builder = TaskBuilder()

    scenario_ref = builder.add_gherkin_scenario()

    assert scenario_ref == 0


def test_add_gherkin_scenario_creates_empty_scenario():
    builder = TaskBuilder()

    builder.add_gherkin_scenario()

    assert builder.data["gherkin"] == [
        {
            "scenario": "",
            "fqn": [],
            "given": [],
            "when": [],
            "then": [],
        }
    ]


def test_add_gherkin_scenario_returns_incremental_references():
    builder = TaskBuilder()

    first_ref = builder.add_gherkin_scenario()
    second_ref = builder.add_gherkin_scenario()

    assert first_ref == 0
    assert second_ref == 1


def test_add_gherkin_scenario_name():
    builder = TaskBuilder()
    scenario_ref = builder.add_gherkin_scenario()

    builder.add_gherkin_scenario_name(
        scenario_ref,
        "Successful authentication",
    )

    assert builder.data["gherkin"][scenario_ref]["scenario"] == ("Successful authentication")


def test_add_gherkin_fqns():
    builder = TaskBuilder()
    scenario_ref = builder.add_gherkin_scenario()
    fqns = [
        "internal.services.UserService",
        "internal.repositories.UserRepository",
    ]

    builder.add_gherkin_fqns(scenario_ref, fqns)

    assert builder.data["gherkin"][scenario_ref]["fqn"] == fqns


def test_add_gherkin_given():
    builder = TaskBuilder()
    scenario_ref = builder.add_gherkin_scenario()
    given = ["A registered user exists"]

    builder.add_gherkin_given(scenario_ref, given)

    assert builder.data["gherkin"][scenario_ref]["given"] == given


def test_add_gherkin_when():
    builder = TaskBuilder()
    scenario_ref = builder.add_gherkin_scenario()
    when = ["The user submits valid credentials"]

    builder.add_gherkin_when(scenario_ref, when)

    assert builder.data["gherkin"][scenario_ref]["when"] == when


def test_add_gherkin_then():
    builder = TaskBuilder()
    scenario_ref = builder.add_gherkin_scenario()
    then = ["An authentication token is returned"]

    builder.add_gherkin_then(scenario_ref, then)

    assert builder.data["gherkin"][scenario_ref]["then"] == then


def test_build_returns_task_data():
    builder = TaskBuilder()
    builder.add_task_id("001")
    builder.add_task_goal("Implement user authentication")

    participant_ref = builder.add_participant()
    builder.add_participant_fqn(
        participant_ref,
        "internal.services.UserService",
    )
    builder.add_participant_type(participant_ref, "target")

    scenario_ref = builder.add_gherkin_scenario()
    builder.add_gherkin_scenario_name(
        scenario_ref,
        "Successful authentication",
    )

    result = builder.build()

    assert result == {
        "task": {
            "id": "001",
            "goal": "Implement user authentication",
        },
        "participants": [
            {
                "fqn": "internal.services.UserService",
                "type": "target",
                "description": "",
                "steps": [],
                "interface": {
                    "language": "",
                    "code": "",
                },
            }
        ],
        "sequence": {},
        "gherkin": [
            {
                "scenario": "Successful authentication",
                "fqn": [],
                "given": [],
                "when": [],
                "then": [],
            }
        ],
    }


def test_build_returns_deep_copy_of_task_data():
    builder = TaskBuilder()
    builder.add_task_id("001")

    result = builder.build()

    assert result is not builder.data
    assert result["task"] is not builder.data["task"]
    assert result["participants"] is not builder.data["participants"]
    assert result["sequence"] is not builder.data["sequence"]
    assert result["gherkin"] is not builder.data["gherkin"]


def test_build_resets_task_data():
    builder = TaskBuilder()
    builder.add_task_id("001")
    builder.add_task_goal("Implement user authentication")
    builder.add_participant()
    builder.add_gherkin_scenario()

    builder.build()

    assert builder.data == {
        "task": {},
        "participants": [],
        "sequence": {},
        "gherkin": [],
    }


def test_build_preserves_returned_data_after_reset():
    builder = TaskBuilder()
    builder.add_task_id("001")
    builder.add_task_goal("Implement user authentication")

    result = builder.build()

    builder.add_task_id("002")

    assert result["task"] == {
        "id": "001",
        "goal": "Implement user authentication",
    }
