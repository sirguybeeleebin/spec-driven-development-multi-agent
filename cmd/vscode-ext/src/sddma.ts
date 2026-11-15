
import * as vscode from "vscode";
import { randomUUID } from "crypto";

import { IPCChannel, IPCClient } from "./ipc";
import { getWebviewHtml } from "./webview";
import {
    Actions,
    Actors,
    Action,
    Actor,
    IPCRequest,
    IPCResponse,
    JsonObject,
    ResponseTypes,
    TaskBuildState,
    WorkspaceItem,
} from "./types";

export class SDDMAExtension implements vscode.WebviewViewProvider {
    private view: vscode.WebviewView | undefined;
    private connected = false;

    private readonly output: vscode.OutputChannel;
    private readonly clients = new Set<IPCClient>();

    constructor(private readonly context: vscode.ExtensionContext) {
        this.output = vscode.window.createOutputChannel("SDDMA");
        this.context.subscriptions.push(this.output);
    }

    register(): void {
        this.context.subscriptions.push(
            vscode.window.registerWebviewViewProvider(
                "sddma.sidebar",
                this,
                {
                    webviewOptions: {
                        retainContextWhenHidden: true,
                    },
                },
            ),
        );

        this.context.subscriptions.push(
            vscode.commands.registerCommand(
                "sddma.refresh",
                () => this.refresh(),
            ),
        );

        this.context.subscriptions.push(
            vscode.commands.registerCommand(
                "sddma.configureConnection",
                () => this.configureConnection(),
            ),
        );

        this.context.subscriptions.push({
            dispose: () => {
                void this.dispose();
            },
        });
    }

    async resolveWebviewView(view: vscode.WebviewView): Promise<void> {
        this.view = view;

        view.webview.options = {
            enableScripts: true,
        };

        view.webview.html = getWebviewHtml();

        view.webview.onDidReceiveMessage(
            (message: JsonObject) => {
                void this.handleMessage(message);
            },
            undefined,
            this.context.subscriptions,
        );

        await this.refresh();
    }

    private async dispose(): Promise<void> {
        for (const client of this.clients) {
            await client.close().catch(() => undefined);
        }

        this.clients.clear();
        this.connected = false;
    }

    // ---------------------------------------------------------------------
    // Configuration
    // ---------------------------------------------------------------------

    private getWorkspaceRoot(): string {
        const workspace = vscode.workspace.workspaceFolders?.[0];

        if (!workspace) {
            throw new Error("Open a workspace before using SDDMA.");
        }

        return workspace.uri.fsPath;
    }

    private getConfiguration(): vscode.WorkspaceConfiguration {
        return vscode.workspace.getConfiguration("sddma");
    }

    private getSocketPath(): string {
        const socketPath = this.getConfiguration()
            .get<string>("commandSocketPath", "")
            .trim();

        if (!socketPath) {
            throw new Error(
                "Configure the Command Socket Path in SDDMA Settings.",
            );
        }

        return socketPath;
    }

    private async configureConnection(): Promise<void> {
        const configuration = this.getConfiguration();

        const socketPath = await vscode.window.showInputBox({
            title: "SDDMA Engine Socket",
            prompt: "Path to the Unix Domain Socket",
            value: configuration.get<string>("commandSocketPath", ""),
            ignoreFocusOut: true,
        });

        if (socketPath === undefined) {
            return;
        }

        await this.saveSettings(socketPath);
    }

    private async saveSettings(socketPath: string): Promise<void> {
        const normalizedPath = socketPath.trim();

        if (!normalizedPath) {
            throw new Error("Socket path is required.");
        }

        await this.getConfiguration().update(
            "commandSocketPath",
            normalizedPath,
            vscode.ConfigurationTarget.Workspace,
        );

        this.postMessage({
            type: "data",
            settings: {
                commandSocketPath: normalizedPath,
            },
            connected: this.connected,
        });
    }

    // ---------------------------------------------------------------------
    // IPC
    // ---------------------------------------------------------------------

    private createClient(): IPCClient {
        return new IPCClient(
            new IPCChannel(this.getSocketPath()),
        );
    }

    private async connect(socketPath: string): Promise<void> {
        const normalizedPath = socketPath.trim();

        if (!normalizedPath) {
            throw new Error("Socket path is required.");
        }

        await this.saveSettings(normalizedPath);

        const client = this.createClient();

        try {
            await client.connect();

            this.connected = true;

            this.postMessage({
                type: "connection",
                connected: true,
            });

            this.output.appendLine(
                "[SDDMA] Connected to Engine: " + normalizedPath,
            );

            vscode.window.showInformationMessage(
                "Connected to SDDMA Engine.",
            );
        } catch (error) {
            this.connected = false;

            this.postMessage({
                type: "connection",
                connected: false,
            });

            throw error;
        } finally {
            await client.close().catch(() => undefined);
        }
    }

    private async disconnect(): Promise<void> {
        for (const client of this.clients) {
            await client.close().catch(() => undefined);
        }

        this.clients.clear();
        this.connected = false;

        this.postMessage({
            type: "connection",
            connected: false,
        });

        this.output.appendLine("[SDDMA] Disconnected from Engine.");

        vscode.window.showInformationMessage(
            "Disconnected from SDDMA Engine.",
        );
    }

    private async request(
        actor: Actor,
        action: Action,
        args: JsonObject = {},
        onLog?: (message: string) => void,
    ): Promise<unknown> {
        const client = this.createClient();

        this.clients.add(client);

        try {
            try {
                await client.connect();

                this.connected = true;

                this.postMessage({
                    type: "connection",
                    connected: true,
                });

                const request: IPCRequest = {
                    actor,
                    action,
                    args,
                };

                await client.send(request);
            } catch (error) {
                this.connected = false;

                this.postMessage({
                    type: "connection",
                    connected: false,
                });

                throw error;
            }

            while (true) {
                let response: IPCResponse;

                try {
                    response = await client.receive();
                } catch (error) {
                    this.connected = false;

                    this.postMessage({
                        type: "connection",
                        connected: false,
                    });

                    throw error;
                }

                switch (response.type) {
                    case ResponseTypes.LOG: {
                        const data = response.data as
                            | JsonObject
                            | undefined;

                        const message = String(data?.message ?? "");

                        this.output.appendLine(message);
                        onLog?.(message);

                        this.postMessage({
                            type: "log",
                            message,
                        });

                        break;
                    }

                    case ResponseTypes.ERROR:
                        throw new Error(
                            response.error
                            ?? "SDDMA Engine operation failed.",
                        );

                    case ResponseTypes.RESULT:
                        return response.data;

                    default:
                        throw new Error(
                            "Unknown IPC response type: " + response.type,
                        );
                }
            }
        } finally {
            this.clients.delete(client);
            await client.close().catch(() => undefined);
        }
    }

    private workspaceArguments(args: JsonObject = {}): JsonObject {
        return {
            root: this.getWorkspaceRoot(),
            ...args,
        };
    }

    // ---------------------------------------------------------------------
    // Tasks and Workflows
    // ---------------------------------------------------------------------

    private createExecutionOutput(
        kind: "Task" | "Workflow",
        id: string,
    ): vscode.OutputChannel {
        const channel = vscode.window.createOutputChannel(
            "SDDMA " + kind + ": " + id,
        );

        this.context.subscriptions.push(channel);

        channel.show(true);
        channel.appendLine("[SDDMA] " + kind + " " + id + " started.");

        return channel;
    }

    private async getItems(
        actor: typeof Actors.TASK | typeof Actors.WORKFLOW,
    ): Promise<WorkspaceItem[]> {
        const data = await this.request(
            actor,
            Actions.LIST,
            this.workspaceArguments(),
        );

        let items: unknown[] = [];

        if (Array.isArray(data)) {
            items = data;
        } else if (data && typeof data === "object") {
            const result = data as JsonObject;

            if (Array.isArray(result.items)) {
                items = result.items;
            } else if (Array.isArray(result.tasks)) {
                items = result.tasks;
            } else if (Array.isArray(result.workflows)) {
                items = result.workflows;
            }
        }

        return items
            .map((item): WorkspaceItem | undefined => {
                if (typeof item === "string") {
                    return {
                        id: item,
                        name: item,
                    };
                }

                if (!item || typeof item !== "object") {
                    return undefined;
                }

                const value = item as JsonObject;

                const id = String(
                    value.id
                    ?? value.task_id
                    ?? value.workflow_id
                    ?? "",
                );

                if (!id) {
                    return undefined;
                }

                return {
                    id,
                    name: String(value.name ?? id),
                };
            })
            .filter(
                (item): item is WorkspaceItem => item !== undefined,
            );
    }

    private async getTasks(): Promise<WorkspaceItem[]> {
        return this.getItems(Actors.TASK);
    }

    private async getWorkflows(): Promise<WorkspaceItem[]> {
        return this.getItems(Actors.WORKFLOW);
    }

    private async refresh(): Promise<void> {
        if (!this.view) {
            return;
        }

        try {
            const tasks = await this.getTasks();
            const workflows = await this.getWorkflows();

            this.postMessage({
                type: "data",
                tasks,
                workflows,
                settings: {
                    commandSocketPath: this.getConfiguration()
                        .get<string>("commandSocketPath", ""),
                },
                connected: this.connected,
            });
        } catch (error) {
            this.showError(error);
        }
    }

    private async runTask(taskId: string): Promise<void> {
        await this.runExecution(
            "Task",
            Actors.TASK,
            taskId,
            "task_id",
        );
    }

    private async runWorkflow(workflowId: string): Promise<void> {
        await this.runExecution(
            "Workflow",
            Actors.WORKFLOW,
            workflowId,
            "workflow_id",
        );
    }

    private async runExecution(
        kind: "Task" | "Workflow",
        actor: typeof Actors.TASK | typeof Actors.WORKFLOW,
        targetId: string,
        argumentName: "task_id" | "workflow_id",
    ): Promise<void> {
        const id = targetId.trim();

        if (!id) {
            throw new Error(kind + " ID is required.");
        }

        const operationId = randomUUID();
        const channel = this.createExecutionOutput(kind, id);

        this.postMessage({
            type: "executionStarted",
            kind,
            id,
            operationId,
        });

        try {
            const result = await this.request(
                actor,
                Actions.RUN,
                this.workspaceArguments({
                    [argumentName]: id,
                }),
                (message) => channel.appendLine(message),
            );

            channel.appendLine("");
            channel.appendLine(kind + " completed.");
            channel.appendLine(JSON.stringify(result, null, 2));

            this.postMessage({
                type: "executionFinished",
                kind,
                id,
                operationId,
                result,
            });
        } catch (error) {
            const message = this.errorMessage(error);

            channel.appendLine("[ERROR] " + message);

            this.postMessage({
                type: "executionFinished",
                kind,
                id,
                operationId,
                error: message,
            });

            throw error;
        }
    }

    private async cancelTask(executionId: string): Promise<void> {
        await this.cancelExecution(executionId, "Task");
    }

    private async cancelWorkflow(executionId: string): Promise<void> {
        await this.cancelExecution(executionId, "Workflow");
    }

    private async cancelExecution(
        executionId: string,
        expectedKind: "Task" | "Workflow",
    ): Promise<void> {
        const id = executionId.trim();

        if (!id) {
            throw new Error("Execution ID is required.");
        }

        const result = await this.request(
            expectedKind === "Task"
                ? Actors.TASK
                : Actors.WORKFLOW,
            Actions.CANCEL,
            this.workspaceArguments({
                execution_id: id,
            }),
        );

        this.postMessage({
            type: "executionCancelRequested",
            kind: expectedKind,
            executionId: id,
            result,
        });
    }

    // ---------------------------------------------------------------------
    // Build
    // ---------------------------------------------------------------------

    private async getTaskBuildState(taskId: string): Promise<void> {
        const id = taskId.trim();

        if (!id) {
            throw new Error("Task ID is required.");
        }

        const state = await this.request(
            Actors.BUILDER,
            Actions.GET_STATE,
            this.workspaceArguments({
                task_id: id,
            }),
        );

        if (!state || typeof state !== "object") {
            throw new Error(
                "Engine returned an invalid task build state.",
            );
        }

        this.postMessage({
            type: "taskBuildState",
            state: state as TaskBuildState,
        });
    }

    private async buildTask(
        taskId: string,
        action: Action,
        args: JsonObject = {},
    ): Promise<void> {
        const id = taskId.trim();

        if (!id) {
            throw new Error("Task ID is required.");
        }

        const result = await this.request(
            Actors.BUILDER,
            action,
            this.workspaceArguments({
                task_id: id,
                ...args,
            }),
        );

        // The result of MESSAGE is not used to render chat messages.
        // The conversation is rendered only from GET_STATE.
        if (action !== Actions.MESSAGE) {
            this.postMessage({
                type: "builderResult",
                action,
                data: result,
            });
        }

        switch (action) {
            case Actions.ADD_ITEM:
            case Actions.MESSAGE:
            case Actions.SELECT_ITEM:
            case Actions.APPROVE_ITEM:
            case Actions.APPROVE_SECTION:
                await this.getTaskBuildState(id);
                return;

            case Actions.PREVIEW:
                this.postMessage({
                    type: "previewResult",
                    data: result,
                });
                return;

            case Actions.BUILD:
                this.postMessage({
                    type: "buildResult",
                    data: result,
                });
                return;

            case Actions.SAVE:
                vscode.window.showInformationMessage(
                    "Task " + id + " saved.",
                );

                await this.getTaskBuildState(id);
                return;

            default:
                throw new Error(
                    "Unsupported builder action: " + action,
                );
        }
    }

    private async handleBuilderAction(
        message: JsonObject,
    ): Promise<void> {
        const taskId = String(message.taskId ?? "");
        const action = String(message.action ?? "") as Action;

        const section = String(message.section ?? "");
        const itemId = String(
            message.itemId
            ?? message.item_id
            ?? "",
        );

        const args: JsonObject = {};

        if (section) {
            args.section = section;
        }

        switch (action) {
            case Actions.MESSAGE: {
                const text = String(message.message ?? "").trim();

                if (!text) {
                    throw new Error("Builder message cannot be empty.");
                }

                try {
                    await this.buildTask(taskId, action, {
                        ...args,
                        message: text,
                    });
                } catch (error) {
                    this.postMessage({
                        type: "builderMessageFailed",
                        taskId,
                        message: text,
                        error: this.errorMessage(error),
                    });

                    throw error;
                }

                return;
            }

            case Actions.ADD_ITEM:
            case Actions.APPROVE_SECTION:
                await this.buildTask(taskId, action, args);
                return;

            case Actions.SELECT_ITEM:
            case Actions.APPROVE_ITEM:
                if (!itemId) {
                    throw new Error("Item ID is required.");
                }

                await this.buildTask(taskId, action, {
                    ...args,
                    item_id: itemId,
                });
                return;

            case Actions.PREVIEW:
            case Actions.BUILD:
            case Actions.SAVE:
                await this.buildTask(taskId, action);
                return;

            default:
                throw new Error(
                    "Unsupported builder action: " + action,
                );
        }
    }

    // ---------------------------------------------------------------------
    // Webview messages
    // ---------------------------------------------------------------------

    private async handleMessage(
        message: JsonObject,
    ): Promise<void> {
        try {
            switch (message.type) {
                case "ready":
                case "refresh":
                    await this.refresh();
                    return;

                case "connect":
                    await this.connect(
                        String(message.commandSocketPath ?? ""),
                    );
                    return;

                case "disconnect":
                    await this.disconnect();
                    return;

                case "configureConnection":
                    await this.configureConnection();
                    return;

                case "runTask":
                    await this.runTask(
                        String(message.taskId ?? ""),
                    );
                    return;

                case "cancelTask":
                    await this.cancelTask(
                        String(
                            message.executionId
                            ?? message.operationId
                            ?? "",
                        ),
                    );
                    return;

                case "runWorkflow":
                    await this.runWorkflow(
                        String(message.workflowId ?? ""),
                    );
                    return;

                case "cancelWorkflow":
                    await this.cancelWorkflow(
                        String(
                            message.executionId
                            ?? message.operationId
                            ?? "",
                        ),
                    );
                    return;

                case "openTaskBuilder":
                    await this.getTaskBuildState(
                        String(message.taskId ?? ""),
                    );
                    return;

                case "builderAction":
                    await this.handleBuilderAction(message);
                    return;
            }
        } catch (error) {
            this.showError(error);
        }
    }

    // ---------------------------------------------------------------------
    // Common
    // ---------------------------------------------------------------------

    private errorMessage(error: unknown): string {
        return error instanceof Error
            ? error.message
            : String(error);
    }

    private showError(error: unknown): void {
        const message = this.errorMessage(error);

        this.output.appendLine("[ERROR] " + message);

        this.postMessage({
            type: "error",
            message,
        });

        void vscode.window.showErrorMessage(message);
    }

    private postMessage(message: JsonObject): void {
        void this.view?.webview.postMessage(message);
    }
}
