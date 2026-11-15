# SDDMA — Specification Driven Development Multi Agent

## 1. About the Project

SDDMA (Specification Driven Development Multi Agent) is a software development automation system based on Specification-Driven Development and Multi-Agent Systems. The main idea behind the project is to use a specification as the central source of development requirements. It describes the task goal, participating components, interaction sequence, and expected system behavior. SDDMA uses specialized AI agents to create specifications, research the codebase, implement functionality, test, and fix errors. The system supports both standalone task execution and pipelines of related tasks with a dependency graph.

Two client applications are provided for interacting with the system:
- **CLI** — command-line interface.
- **VS Code Extension** — Visual Studio Code extension.

## 2. How It Works

### 2.1. Creating a Task Specification

1. The user initiates the creation of a task specification.
2. The user specifies the task identifier.
3. The system requests a description of the required section.
4. The user enters the description.
5. The system analyzes the request and generates the section content.
6. The system displays the generated content to the user.
7. The user reviews the result.
8. If the user is not satisfied with the result, they provide feedback and suggest changes.
9. The system uses the feedback to generate updated content.
10. The system displays the updated content to the user.
11. The user reviews the updated result.
12. Steps 8–11 are repeated until the user approves the content.
13. Once approved, the section is saved to the task specification.
14. The system proceeds to the next section.
15. The section creation process is completed when all required sections have been processed.

### 2.2. Running a Standalone Task

1. The user selects a task to execute.
2. The system loads the task specification.
3. The system analyzes the task goal, participants, interaction sequence, and expected behavior scenarios.
4. The Researcher Agent examines the codebase and identifies the required changes.
5. The Implementer Agent creates an implementation plan and implements the required functionality.
6. The Tester Agent checks the implementation against the specification.
7. If the checks reveal errors, the Fixer Agent corrects them.
8. The system runs the checks again after the fixes.
9. If all checks pass, the task completes successfully.
10. If an unrecoverable error occurs, task execution terminates with an error.

### 2.3. Running a Task Pipeline

1. The user selects a pipeline to execute.
2. The system loads the pipeline description and task dependency graph.
3. The system analyzes dependencies between tasks.
4. The system identifies tasks that are ready for execution.
5. The system checks whether all dependencies of a selected task have been completed successfully.
6. The system starts tasks whose dependencies are satisfied.
7. Each task follows the standard execution process: research, implementation, testing, and error fixing.
8. After a task completes successfully, the system updates the pipeline state.
9. The system identifies tasks that have become available for execution.
10. Tasks with incomplete dependencies wait until the required tasks are completed.
11. The process repeats until all pipeline tasks have been executed.
12. Once all tasks have completed successfully, the pipeline is completed.
13. If a task fails, the pipeline terminates with an error.

## 3. Architecture

The system consists of three main components:

1. **CLIENT APPS** — user applications.
2. **IPC SERVER** — inter-process communication server.
3. **ENGINE** — the system core responsible for task execution and AI agent coordination.

```mermaid
flowchart TB
    subgraph CLIENT_APPS["CLIENT APPS"]
        direction TB
        CLI["CLI"]
        CLI_IPC_CLIENT["IPC Client"]
        VSCODE_EXT["VS Code Extension"]
        VSCODE_IPC_CLIENT["IPC Client"]

        CLI --> CLI_IPC_CLIENT
        VSCODE_EXT --> VSCODE_IPC_CLIENT
    end

    subgraph IPC_SERVER["IPC SERVER"]
        IPC_SERVER_COMPONENT["IPC Server"]
        IPC_ROUTER["IPCRouter"]
    end

    subgraph ENGINE["ENGINE"]
        FACTORIES["Factories"]
        COMMANDS["Commands"]
        AGENTS["Agents"]
        BUILDERS["Builders"]
        PARSERS["Parsers"]
        LLM["LLM Client"]
        PROMPTS["Prompt Providers"]
        TOOLS["Tools"]
        GUARDRAILS["Guardrails"]
        FILESYSTEM["File System"]
        REPOSITORIES["Repositories"]
        MODELS["Models"]
    end

    CLI_IPC_CLIENT <-->|Unix Domain Socket| IPC_SERVER_COMPONENT
    VSCODE_IPC_CLIENT <-->|Unix Domain Socket| IPC_SERVER_COMPONENT

    IPC_SERVER_COMPONENT --> IPC_ROUTER
    IPC_ROUTER --> FACTORIES
    FACTORIES --> COMMANDS
    COMMANDS --> AGENTS
    COMMANDS --> BUILDERS
    COMMANDS --> PARSERS
    COMMANDS --> FILESYSTEM
    COMMANDS --> REPOSITORIES
    COMMANDS --> MODELS

    AGENTS --> LLM
    AGENTS --> PROMPTS
    AGENTS --> TOOLS
    AGENTS --> GUARDRAILS
```

### 3.1. CLIENT APPS

Client applications provide interfaces for interacting with SDDMA.

**CLI**

The CLI provides commands for project initialization, specification creation, task execution, and workflow execution.

Main commands:

| Command | Description | Example |
|---|---|---|
| `info` | Display available CLI commands | `sddma info` |
| `init` | Initialize an SDDMA project | `sddma --root ./project init` |
| `create task <task_id>` | Create a task specification | `sddma --root ./project create task 001_checkout_service` |
| `run task <task_id>` | Execute a task | `sddma --root ./project run task 001_checkout_service` |
| `run workflow <workflow_id>` | Execute a workflow | `sddma --root ./project run workflow 001_end_to_end` |

Global arguments:

| Argument | Description | Default |
|---|---|---|
| `--root` | Project root directory | Current working directory |
| `--socket-path` | Path to the IPC Unix socket | `/tmp/sddma.sock` |

Global arguments must be specified before the subcommand.

**VS Code Extension**

The VS Code Extension provides commands through the Visual Studio Code Command Palette:

- `SDDMA: Show Commands` — display available commands.
- `SDDMA: Initialize Project` — initialize an SDDMA project.
- `SDDMA: Create Task` — create a task specification.
- `SDDMA: Run Task` — execute a standalone task.
- `SDDMA: Run Workflow` — execute a workflow.

The extension provides user input and editing of generated specification content directly in Visual Studio Code.

Both client applications use their own IPC Client implementation to communicate with the IPC Server.

Project initialization is performed locally by the client application. Other operations are sent to the server through IPC.

### 3.2. IPC SERVER

The IPC Server provides communication between client applications and the ENGINE.

Main components:

- **IPC Server** — accepts client connections and processes incoming messages.
- **ThreadPoolExecutor** — distributes connection handling across worker threads.
- **IPCRouter** — routes requests to the corresponding ENGINE factories.

The server uses a synchronous connection-handling model. Each connection is submitted to the ThreadPoolExecutor for independent processing.

The number of worker threads is configured using the `--max-workers` parameter. The default value is `4`.

Data exchange is performed through a Unix Domain Socket using JSON Lines.

The server uses the `SIGINT` and `SIGTERM` signals for shutdown.

### 3.3. ENGINE

The ENGINE contains the core system logic and coordinates task execution.

Main components:

- **Factories** — create and configure execution objects.
- **Commands** — process operations and coordinate their execution.
- **Agents** — perform specialized development activities.
- **Builders** — construct structured data objects.
- **Parsers** — extract structured data from specifications and configurations.
- **LLM Client** — communicates with the language model.
- **Prompt Providers** — prepare prompts for AI agents.
- **Tools** — provide agents with codebase interaction capabilities.
- **Guardrails** — validate operations and enforce execution restrictions.
- **File System** — provides project file system operations.
- **Repositories** — store and retrieve application data.
- **Models** — define system data structures and enumerations.

## 4. IPC Protocol

Client applications exchange JSON messages with the IPC Server through a Unix Domain Socket.

Request structure:

```json
{
    "command": "RUN_TASK",
    "root": "/path/to/project",
    "args": {
        "task_id": "001_example"
    }
}
```

Main commands:

| Command | Purpose |
|---|---|
| `RUN_TASK_SECTION` | Create or update a specification section |
| `RUN_TASK` | Execute a task |
| `RUN_WORKFLOW` | Execute a task pipeline |

The following parameters are used for `RUN_TASK_SECTION`:

- `task_id` — task identifier.
- `action` — action to perform on the section.
- `section` — section name.
- `item_id` — section item identifier.
- `comment` — user feedback.
- `content` — section content.

Supported actions:

- `START` — start creating a section.
- `DESCRIBE` — submit a section description.
- `REVISE` — submit feedback or changes.
- `APPROVE` — approve the generated content.

Main interaction statuses:

- `DESCRIPTION_REQUIRED` — a section description is required.
- `REVIEW_REQUIRED` — the user needs to review the generated content.
- `COMPLETED` — the operation completed successfully.
- `FAILED` — the operation failed.

IPC Server arguments:

| Argument | Purpose | Default |
|---|---|---|
| `--socket-path` | Unix Domain Socket path | `/tmp/sddma.sock` |
| `--max-workers` | Maximum number of worker threads | `4` |

## 5. Task Specification

A task specification is stored in `tasks/{task_id}.md`.

The specification consists of the following sections:

- **Task** — defines the task identifier and goal.
- **Participants** — describes the components involved in the implementation.
- **Sequence** — describes the order of interactions between components.
- **Gherkins** — defines expected behavior scenarios.

The task specification serves as the source of requirements for implementation and testing.

## 6. Task Execution

A standalone task is executed through `TaskFactory` and `RunTaskCommand`.

The execution process involves specialized agents:

- **ResearcherAgent** — examines the codebase and identifies the required changes.
- **ImplementerAgent** — plans and implements functionality based on the specification and research results.
- **TesterAgent** — checks the implementation against the specification and Gherkin scenarios.
- **FixerAgent** — corrects errors detected during testing.

Execution flow:

```mermaid
flowchart TD
    START["Start Task"]
    RESEARCH["ResearcherAgent"]
    IMPLEMENT["ImplementerAgent"]
    TEST["TesterAgent"]
    FIX["FixerAgent"]
    SUCCESS["Task Success"]
    ERROR["Task Error"]

    START --> RESEARCH
    RESEARCH -->|Success| IMPLEMENT
    RESEARCH -->|Error| ERROR

    IMPLEMENT -->|Success| TEST
    IMPLEMENT -->|Error| ERROR

    TEST -->|Passed| SUCCESS
    TEST -->|Failed| FIX
    TEST -->|Error| ERROR

    FIX -->|Success| SUCCESS
    FIX -->|Error| ERROR
```

`TaskFactory` creates and configures the components required for task execution.

`RunTaskCommand` coordinates the execution process and passes data between the components.

## 7. Workflow Execution

A workflow is executed through `WorkflowFactory` and `RunWorkflowCommand`.

A workflow description is stored in `workflows/{workflow_id}.md`.

The following components process task dependencies:

- **NodesParser** — parses workflow graph nodes.
- **EdgesParser** — parses workflow graph edges.
- **GraphBuilder** — constructs the task dependency graph.

Workflow execution flow:

```mermaid
flowchart TD
    START["Start Workflow"]
    GRAPH["Build Dependency Graph"]
    CHECK["Check Dependencies"]
    READY{"Dependencies Satisfied?"}
    EXECUTE["Execute Task"]
    SUCCESS{"Task Successful?"}
    HOLD["Hold Task"]
    NEXT["Check Remaining Tasks"]
    DONE["Workflow Completed"]
    ERROR["Workflow Error"]

    START --> GRAPH
    GRAPH --> CHECK
    CHECK --> READY

    READY -->|Yes| EXECUTE
    READY -->|No| HOLD

    EXECUTE --> SUCCESS
    SUCCESS -->|Yes| NEXT
    SUCCESS -->|No| ERROR

    HOLD --> NEXT
    NEXT -->|Tasks Remain| CHECK
    NEXT -->|All Tasks Completed| DONE
```

Tasks are executed according to the dependency graph. A task becomes available for execution after all its dependencies have been completed successfully.

`WorkflowFactory` creates and configures the components required for workflow execution.

`RunWorkflowCommand` coordinates task execution and workflow state management.

## 8. Specification Creation

Creating and updating specification sections is performed through `TaskSectionFactory` and `UpdateTaskSectionCommand`.

Main components:

- **TaskSectionCreatorAgent** — generates specification section content using the language model.
- **TaskSectionRepository** — stores section content and change history.
- **TaskSectionParser** — parses task specification sections.
- **TaskSectionFactory** — creates and configures the components required for specification creation.
- **UpdateTaskSectionCommand** — coordinates section creation, revision, approval, and saving.

Supported actions:

- `START` — start creating a section.
- `DESCRIBE` — submit a section description for generation.
- `REVISE` — submit feedback or edited content.
- `APPROVE` — approve the section and save its content.

Main process statuses:

- `DESCRIPTION_REQUIRED` — a description must be provided by the user.
- `REVIEW_REQUIRED` — the user must review the generated content.
- `COMPLETED` — the section has been approved and saved.
- `FAILED` — section creation or updating failed.

Specification creation flow:

```mermaid
flowchart TD
    START(["Start"])
    COMMAND["UpdateTaskSectionCommand"]
    DESCRIPTION{"Description Required?"}
    USER_DESCRIPTION["Request description from user"]
    GENERATE["TaskSectionCreatorAgent"]
    REVIEW{"Review Required?"}
    SHOW["Display generated section"]
    USER_REVIEW{"User decision"}
    APPROVE["Approve section"]
    REVISE["Submit comment / edited content"]
    SAVE["TaskSectionRepository"]
    COMPLETED(["Completed"])
    FAILED(["Failed"])

    START --> COMMAND
    COMMAND --> DESCRIPTION

    DESCRIPTION -->|Yes| USER_DESCRIPTION
    USER_DESCRIPTION -->|DESCRIBE| COMMAND

    DESCRIPTION -->|No| REVIEW

    COMMAND -->|DESCRIBE / REVISE| GENERATE
    GENERATE --> REVIEW

    REVIEW -->|Yes| SHOW
    SHOW --> USER_REVIEW

    USER_REVIEW -->|Approve| APPROVE
    USER_REVIEW -->|Comment / Edit| REVISE

    APPROVE -->|APPROVE| COMMAND
    REVISE -->|REVISE| COMMAND

    COMMAND --> SAVE
    SAVE --> COMPLETED

    COMMAND -->|Error| FAILED
```

## 9. Project Structure

```text
.
├── cmd/                                      # Application entry points
│   ├── __init__.py                           # Initialize the cmd package
│   ├── cli/                                  # Command-line application
│   │   ├── __init__.py                       # Initialize the CLI package
│   │   ├── __main__.py                       # Run CLI using python -m
│   │   └── main.py                           # CLI entry point
│   ├── server/                               # IPC server application
│   │   ├── __init__.py                       # Initialize the server package
│   │   ├── __main__.py                       # Run server using python -m
│   │   └── main.py                           # Server entry point
│   └── vscode-ext/                           # Visual Studio Code extension
│       ├── esbuild.js                        # Extension build configuration
│       ├── package.json                      # Extension dependencies and settings
│       ├── src/
│       │   └── extension.ts                  # Extension entry point and logic
│       └── tsconfig.json                     # TypeScript configuration
│
├── internal/                                 # Internal system implementation
│   ├── __init__.py                           # Initialize the internal package
│   ├── agents/                               # AI agents
│   │   ├── __init__.py
│   │   ├── fixer.py                          # Error-fixing agent
│   │   ├── fixer_test.py
│   │   ├── implementer.py                    # Code implementation agent
│   │   ├── implementer_test.py
│   │   ├── researcher.py                     # Codebase research agent
│   │   ├── researcher_test.py
│   │   ├── task_section_creator.py           # Specification section creation agent
│   │   ├── task_section_creator_test.py
│   │   ├── tester.py                         # Implementation testing agent
│   │   └── tester_test.py
│   ├── apps/                                 # Application assembly and startup
│   │   ├── __init__.py
│   │   ├── cli.py                            # CLI creation and configuration
│   │   ├── cli_test.py
│   │   ├── server.py                         # IPC server creation and configuration
│   │   └── server_test.py
│   ├── builders/                             # Data structure builders
│   │   ├── __init__.py
│   │   ├── graph.py                          # Task graph builder
│   │   ├── graph_test.py
│   │   ├── task.py                           # Task data builder
│   │   └── task_test.py
│   ├── commands/                             # Operation execution commands
│   │   ├── __init__.py
│   │   ├── task.py                           # Task execution command
│   │   ├── task_section.py                   # Task section update command
│   │   ├── task_section_test.py
│   │   ├── task_test.py
│   │   ├── workflow.py                       # Workflow execution command
│   │   └── workflow_test.py
│   ├── factories/                            # Command factories
│   │   ├── __init__.py
│   │   ├── task.py                           # Task execution command factory
│   │   ├── task_section.py                   # Task section update command factory
│   │   ├── task_section_test.py
│   │   ├── task_test.py
│   │   ├── workflow.py                       # Workflow execution command factory
│   │   └── workflow_test.py
│   ├── fs/                                   # Project file system operations
│   │   ├── __init__.py
│   │   ├── project_tree.py                   # Retrieve the project structure
│   │   └── project_tree_test.py
│   ├── guardrails/                           # Security restrictions and checks
│   │   ├── __init__.py
│   │   ├── bash.py                           # Bash command safety checks
│   │   ├── bash_test.py
│   │   ├── workspace.py                      # Workspace access control
│   │   └── workspace_test.py
│   ├── ipc/                                  # Inter-process communication
│   │   ├── __init__.py
│   │   ├── client.py                         # IPC client for sending requests
│   │   ├── client_test.py
│   │   ├── router.py                         # IPC request routing
│   │   ├── router_test.py
│   │   ├── server.py                         # IPC server for processing requests
│   │   └── server_test.py
│   ├── llm/                                  # Language model integration
│   │   ├── __init__.py
│   │   ├── client.py                         # Language model client
│   │   ├── client_test.py
│   │   └── responseparsers/                  # Language model response parsers
│   │       ├── __init__.py
│   │       ├── openai.py                     # OpenAI response parser
│   │       ├── openai_test.py
│   │       ├── qwen.py                       # Qwen response parser
│   │       └── qwen_test.py
│   ├── models/                               # Models and data structures
│   │   ├── __init__.py
│   │   ├── agent.py                          # Agent data models
│   │   ├── cli.py                            # CLI data models
│   │   ├── execution.py                      # Execution data models
│   │   ├── graph.py                          # Task graph models
│   │   ├── ipc.py                            # IPC message models
│   │   ├── llm.py                             # Language model data models
│   │   ├── task.py                           # Task models
│   │   └── tool.py                           # Tool models
│   ├── parsers/                              # Specification and data parsers
│   │   ├── __init__.py
│   │   ├── gherkin.py                        # Gherkin scenario parser
│   │   ├── gherkin_test.py
│   │   ├── graph.py                          # Task graph description parser
│   │   ├── graph_test.py
│   │   ├── participant.py                    # Task participant parser
│   │   ├── participant_test.py
│   │   ├── sequence.py                       # Execution sequence parser
│   │   ├── sequence_test.py
│   │   ├── skill.py                          # Skill description parser
│   │   ├── skill_test.py
│   │   ├── task_metadata.py                  # Task metadata parser
│   │   ├── task_metadata_test.py
│   │   ├── task_section.py                   # Task section parser
│   │   ├── task_section_test.py
│   │   ├── user_response.py                  # User response parser
│   │   └── user_response_test.py
│   ├── promptproviders/                      # Agent prompt preparation
│   │   ├── __init__.py
│   │   ├── fixer.py                          # Error-fixing agent prompt preparation
│   │   ├── fixer_test.py
│   │   ├── implementer.py                    # Implementation agent prompt preparation
│   │   ├── implementer_test.py
│   │   ├── researcher.py                     # Research agent prompt preparation
│   │   ├── researcher_test.py
│   │   ├── task_section.py                   # Task section creation prompt preparation
│   │   ├── task_section_test.py
│   │   ├── tester.py                         # Testing agent prompt preparation
│   │   └── tester_test.py
│   ├── prompts/                              # System and user prompts
│   │   ├── __init__.py
│   │   ├── fixer.py                          # Error-fixing agent prompts
│   │   ├── implementer.py                    # Implementation agent prompts
│   │   ├── researcher.py                     # Research agent prompts
│   │   ├── task_section.py                   # Task section creation prompts
│   │   └── tester.py                         # Testing agent prompts
│   ├── repositories/                         # Data repositories
│   │   ├── __init__.py
│   │   ├── task_section.py                   # Task section repository
│   │   └── task_section_test.py
│   └── tools/                                # Tools available to AI agents
│       ├── __init__.py
│       ├── append.py                         # Tool for appending content to a file
│       ├── append_test.py
│       ├── bash.py                           # Bash command execution tool
│       ├── bash_test.py
│       ├── load_skill.py                     # Skill loading tool
│       ├── load_skill_test.py
│       ├── patch.py                          # Tool for modifying files
│       ├── patch_test.py
│       ├── read.py                           # File reading tool
│       └── read_test.py
│
├── benchmark.sh                              # Benchmark execution script
├── Makefile                                  # Formatting and development commands
├── pyproject.toml                            # Project configuration and Python dependencies
└── README.md                                 # Project documentation
```