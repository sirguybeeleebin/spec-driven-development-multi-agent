
import * as vscode from "vscode";
import * as net from "net";
import * as path from "path";
import * as fs from "fs/promises";

enum Commands {
    RUN_TASK = "RUN_TASK",
    RUN_WORKFLOW = "RUN_WORKFLOW",
    RUN_TASK_SECTION = "RUN_TASK_SECTION",
}

enum TaskSectionActions {
    START = "START",
    DESCRIBE = "DESCRIBE",
    APPROVE = "APPROVE",
    REVISE = "REVISE",
}

enum TaskSectionStatuses {
    DESCRIPTION_REQUIRED = "DESCRIPTION_REQUIRED",
    REVIEW_REQUIRED = "REVIEW_REQUIRED",
    COMPLETED = "COMPLETED",
    FAILED = "FAILED",
}

interface IPCRequest {
    command: Commands;
    root: string;
    args: {
        task_id?: string;
        workflow_id?: string;
        action?: TaskSectionActions;
        section?: string;
        item_id?: number;
        comment?: string;
        content?: string;
    };
}

interface IPCResponse {
    error?: string;
    status?: TaskSectionStatuses;
    message?: string;
    section?: string;
    item_id?: number;
    content?: string;
    [key: string]: unknown;
}

class IPCClient {
    constructor(private readonly socketPath: string) {}

    async send(request: IPCRequest): Promise<IPCResponse> {
        return new Promise((resolve, reject) => {
            const socket = net.createConnection({
                path: this.socketPath,
            });

            let response = "";
            let settled = false;

            socket.on("connect", () => {
                socket.end(`${JSON.stringify(request)}\n`);
            });

            socket.on("data", (data) => {
                response += data.toString("utf8");

                const newlineIndex = response.indexOf("\n");

                if (newlineIndex === -1 || settled) {
                    return;
                }

                settled = true;

                try {
                    const result = JSON.parse(
                        response.slice(0, newlineIndex),
                    ) as IPCResponse;

                    resolve(result);
                } catch {
                    reject(new Error("Invalid IPC response"));
                }

                socket.destroy();
            });

            socket.on("end", () => {
                if (settled) {
                    return;
                }

                settled = true;
                reject(
                    new Error(
                        "IPC server closed the connection without a response",
                    ),
                );
            });

            socket.on("error", (error: Error) => {
                if (settled) {
                    return;
                }

                settled = true;
                reject(error);
            });
        });
    }
}

let output: vscode.OutputChannel;

function getRoot(): string {
    const workspace = vscode.workspace.workspaceFolders?.[0];

    if (!workspace) {
        throw new Error("Open a project folder first");
    }

    return workspace.uri.fsPath;
}

function getSocketPath(): string {
    return vscode.workspace
        .getConfiguration("sddma")
        .get<string>("socketPath", "/tmp/sddma.sock");
}

async function send(request: IPCRequest): Promise<IPCResponse> {
    const client = new IPCClient(getSocketPath());
    return client.send(request);
}

function showResult(title: string, result: unknown): void {
    output.appendLine("");
    output.appendLine(`=== ${title} ===`);
    output.appendLine(JSON.stringify(result, null, 4));
    output.show(true);
}

function showError(error: unknown): void {
    const message = error instanceof Error ? error.message : String(error);

    output.appendLine(`[ERROR] ${message}`);
    output.show(true);

    void vscode.window.showErrorMessage(message);
}

async function showCommands(): Promise<void> {
    const commands = [
        {
            command: "SDDMA: Show Commands",
            description: "Show available SDDMA commands",
        },
        {
            command: "SDDMA: Initialize Project",
            description: "Initialize an SDDMA project",
        },
        {
            command: "SDDMA: Create Task",
            description: "Create a task specification",
        },
        {
            command: "SDDMA: Run Task",
            description: "Execute a task",
        },
        {
            command: "SDDMA: Run Workflow",
            description: "Execute a workflow",
        },
    ];

    output.appendLine("");
    output.appendLine("SDDMA Commands");
    output.appendLine("------------------------------");

    for (const item of commands) {
        output.appendLine(`${item.command} - ${item.description}`);
    }

    output.show(true);
}

async function init(): Promise<void> {
    try {
        const selected = await vscode.window.showOpenDialog({
            canSelectFiles: false,
            canSelectFolders: true,
            canSelectMany: false,
            openLabel: "Initialize SDDMA Project",
        });

        if (!selected || selected.length === 0) {
            return;
        }

        const root = selected[0].fsPath;

        await fs.mkdir(root, { recursive: true });

        await fs.writeFile(path.join(root, "AGENT.md"), "", {
            flag: "a",
        });

        await fs.writeFile(path.join(root, "AGENT.yaml"), "", {
            flag: "a",
        });

        for (const directory of ["tasks", "workflows", "skills", "data"]) {
            await fs.mkdir(path.join(root, directory), {
                recursive: true,
            });
        }

        const message = `Initialized SDDMA project at ${root}`;

        output.appendLine(message);
        output.show(true);

        void vscode.window.showInformationMessage(message);
    } catch (error) {
        showError(error);
    }
}

async function createTask(): Promise<void> {
    let root: string;

    try {
        root = getRoot();
    } catch (error) {
        showError(error);
        return;
    }

    const taskId = await vscode.window.showInputBox({
        prompt: "Task ID",
        validateInput: (value: string) =>
            value.trim() ? undefined : "Task ID is required",
    });

    if (!taskId) {
        return;
    }

    const request: IPCRequest = {
        command: Commands.RUN_TASK_SECTION,
        root,
        args: {
            task_id: taskId,
            action: TaskSectionActions.START,
            section: "task",
            item_id: 0,
            comment: "",
            content: "",
        },
    };

    while (true) {
        try {
            const result = await send(request);

            if (result.error) {
                showError(`Task creation failed: ${result.error}`);
                return;
            }

            const status = result.status;

            if (status === TaskSectionStatuses.DESCRIPTION_REQUIRED) {
                request.args.section = result.section;
                request.args.item_id = result.item_id;
                request.args.action = TaskSectionActions.DESCRIBE;
                request.args.comment = "";

                const content = await vscode.window.showInputBox({
                    prompt: result.message ?? "Describe the section",
                    ignoreFocusOut: true,
                });

                if (content === undefined) {
                    return;
                }

                request.args.content = content;
            } else if (status === TaskSectionStatuses.REVIEW_REQUIRED) {
                request.args.section = result.section;
                request.args.item_id = result.item_id;
                request.args.content = result.content ?? "";
                request.args.comment = "";

                const document = await vscode.workspace.openTextDocument({
                    content: result.content ?? "",
                    language: "markdown",
                });

                await vscode.window.showTextDocument(document);

                const choice = await vscode.window.showInformationMessage(
                    `Review section: ${result.section}`,
                    "Approve",
                    "Comment / Edit",
                );

                if (!choice) {
                    return;
                }

                request.args.content = document.getText();

                if (choice === "Approve") {
                    request.args.action = TaskSectionActions.APPROVE;
                } else if (choice === "Comment / Edit") {
                    request.args.action = TaskSectionActions.REVISE;

                    const comment = await vscode.window.showInputBox({
                        prompt: "Comment",
                        ignoreFocusOut: true,
                    });

                    if (comment === undefined) {
                        return;
                    }

                    request.args.comment = comment;
                }
            } else if (status === TaskSectionStatuses.COMPLETED) {
                output.appendLine("Task creation completed");
                output.show(true);

                void vscode.window.showInformationMessage(
                    "Task creation completed",
                );

                return;
            } else if (status === TaskSectionStatuses.FAILED) {
                showError(
                    `Task creation failed: ${result.error ?? JSON.stringify(result)}`,
                );
                return;
            } else {
                showResult("Create Task", result);
                return;
            }
        } catch (error) {
            showError(error);
            return;
        }
    }
}

async function runTask(): Promise<void> {
    try {
        const root = getRoot();
        const tasksDirectory = path.join(root, "tasks");

        const files: string[] = await fs.readdir(tasksDirectory);

        const taskIds = files
            .filter((file) => file.endsWith(".md"))
            .map((file) => path.basename(file, ".md"));

        if (taskIds.length === 0) {
            void vscode.window.showInformationMessage(
                "No tasks found in the tasks directory",
            );
            return;
        }

        const taskId = await vscode.window.showQuickPick(taskIds, {
            placeHolder: "Select a task",
            ignoreFocusOut: true,
        });

        if (!taskId) {
            return;
        }

        const result = await send({
            command: Commands.RUN_TASK,
            root,
            args: {
                task_id: taskId,
            },
        });

        showResult(`Run Task: ${taskId}`, result);
    } catch (error) {
        showError(error);
    }
}

async function runWorkflow(): Promise<void> {
    try {
        const root = getRoot();
        const workflowsDirectory = path.join(root, "workflows");

        const files: string[] = await fs.readdir(workflowsDirectory);

        const workflowIds = files
            .filter((file) => file.endsWith(".md"))
            .map((file) => path.basename(file, ".md"));

        if (workflowIds.length === 0) {
            void vscode.window.showInformationMessage(
                "No workflows found in the workflows directory",
            );
            return;
        }

        const workflowId = await vscode.window.showQuickPick(workflowIds, {
            placeHolder: "Select a workflow",
            ignoreFocusOut: true,
        });

        if (!workflowId) {
            return;
        }

        const result = await send({
            command: Commands.RUN_WORKFLOW,
            root,
            args: {
                workflow_id: workflowId,
            },
        });

        showResult(`Run Workflow: ${workflowId}`, result);
    } catch (error) {
        showError(error);
    }
}

export function activate(context: vscode.ExtensionContext): void {
    output = vscode.window.createOutputChannel("SDDMA");

    context.subscriptions.push(
        output,
        vscode.commands.registerCommand("sddma.showCommands", showCommands),
        vscode.commands.registerCommand("sddma.init", init),
        vscode.commands.registerCommand("sddma.createTask", createTask),
        vscode.commands.registerCommand("sddma.runTask", runTask),
        vscode.commands.registerCommand("sddma.runWorkflow", runWorkflow),
    );
}

export function deactivate(): void {}
