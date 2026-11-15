"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
exports.SDDMAExtension = void 0;
const vscode = __importStar(require("vscode"));
const crypto_1 = require("crypto");
const ipc_1 = require("./ipc");
const webview_1 = require("./webview");
const types_1 = require("./types");
class SDDMAExtension {
    context;
    view;
    connected = false;
    output;
    clients = new Set();
    constructor(context) {
        this.context = context;
        this.output = vscode.window.createOutputChannel("SDDMA");
        this.context.subscriptions.push(this.output);
    }
    register() {
        this.context.subscriptions.push(vscode.window.registerWebviewViewProvider("sddma.sidebar", this, {
            webviewOptions: {
                retainContextWhenHidden: true,
            },
        }));
        this.context.subscriptions.push(vscode.commands.registerCommand("sddma.refresh", () => this.refresh()));
        this.context.subscriptions.push(vscode.commands.registerCommand("sddma.configureConnection", () => this.configureConnection()));
        this.context.subscriptions.push({
            dispose: () => {
                void this.dispose();
            },
        });
    }
    async resolveWebviewView(view) {
        this.view = view;
        view.webview.options = {
            enableScripts: true,
        };
        view.webview.html = (0, webview_1.getWebviewHtml)();
        view.webview.onDidReceiveMessage((message) => {
            void this.handleMessage(message);
        }, undefined, this.context.subscriptions);
        await this.refresh();
    }
    async dispose() {
        for (const client of this.clients) {
            await client.close().catch(() => undefined);
        }
        this.clients.clear();
        this.connected = false;
    }
    // ---------------------------------------------------------------------
    // Configuration
    // ---------------------------------------------------------------------
    getWorkspaceRoot() {
        const workspace = vscode.workspace.workspaceFolders?.[0];
        if (!workspace) {
            throw new Error("Open a workspace before using SDDMA.");
        }
        return workspace.uri.fsPath;
    }
    getConfiguration() {
        return vscode.workspace.getConfiguration("sddma");
    }
    getSocketPath() {
        const socketPath = this.getConfiguration()
            .get("commandSocketPath", "")
            .trim();
        if (!socketPath) {
            throw new Error("Configure the Command Socket Path in SDDMA Settings.");
        }
        return socketPath;
    }
    async configureConnection() {
        const configuration = this.getConfiguration();
        const socketPath = await vscode.window.showInputBox({
            title: "SDDMA Engine Socket",
            prompt: "Path to the Unix Domain Socket",
            value: configuration.get("commandSocketPath", ""),
            ignoreFocusOut: true,
        });
        if (socketPath === undefined) {
            return;
        }
        await this.saveSettings(socketPath);
    }
    async saveSettings(socketPath) {
        const normalizedPath = socketPath.trim();
        if (!normalizedPath) {
            throw new Error("Socket path is required.");
        }
        await this.getConfiguration().update("commandSocketPath", normalizedPath, vscode.ConfigurationTarget.Workspace);
        this.connected = false;
        this.postMessage({
            type: "connection",
            connected: false,
        });
        await this.refresh();
        vscode.window.showInformationMessage("SDDMA settings saved.");
    }
    // ---------------------------------------------------------------------
    // IPC
    // ---------------------------------------------------------------------
    createClient() {
        return new ipc_1.IPCClient(new ipc_1.IPCChannel(this.getSocketPath()));
    }
    async connect() {
        const client = this.createClient();
        try {
            await client.connect();
            this.connected = true;
            this.postMessage({
                type: "connection",
                connected: true,
            });
            vscode.window.showInformationMessage("Connected to SDDMA Engine.");
        }
        catch (error) {
            this.connected = false;
            this.postMessage({
                type: "connection",
                connected: false,
            });
            throw error;
        }
        finally {
            await client.close().catch(() => undefined);
        }
    }
    async disconnect() {
        this.connected = false;
        this.postMessage({
            type: "connection",
            connected: false,
        });
    }
    async request(actor, action, args = {}, onLog) {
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
                const request = {
                    actor,
                    action,
                    args,
                };
                await client.send(request);
            }
            catch (error) {
                this.connected = false;
                this.postMessage({
                    type: "connection",
                    connected: false,
                });
                throw error;
            }
            while (true) {
                let response;
                try {
                    response = await client.receive();
                }
                catch (error) {
                    this.connected = false;
                    this.postMessage({
                        type: "connection",
                        connected: false,
                    });
                    throw error;
                }
                switch (response.type) {
                    case types_1.ResponseTypes.LOG: {
                        const data = response.data;
                        const message = String(data?.message ?? "");
                        this.output.appendLine(message);
                        onLog?.(message);
                        this.postMessage({
                            type: "log",
                            message,
                        });
                        break;
                    }
                    case types_1.ResponseTypes.ERROR:
                        throw new Error(response.error
                            ?? "SDDMA Engine operation failed.");
                    case types_1.ResponseTypes.RESULT:
                        return response.data;
                    default:
                        throw new Error("Unknown IPC response type: " + response.type);
                }
            }
        }
        finally {
            this.clients.delete(client);
            await client.close().catch(() => undefined);
        }
    }
    workspaceArguments(args = {}) {
        return {
            root: this.getWorkspaceRoot(),
            ...args,
        };
    }
    // ---------------------------------------------------------------------
    // Tasks and Workflows
    // ---------------------------------------------------------------------
    createExecutionOutput(kind, id) {
        const channel = vscode.window.createOutputChannel("SDDMA " + kind + ": " + id);
        this.context.subscriptions.push(channel);
        channel.show(true);
        channel.appendLine("[SDDMA] " + kind + " " + id + " started.");
        return channel;
    }
    async getItems(actor) {
        const data = await this.request(actor, types_1.Actions.LIST, this.workspaceArguments());
        let items = [];
        if (Array.isArray(data)) {
            items = data;
        }
        else if (data && typeof data === "object") {
            const result = data;
            if (Array.isArray(result.items)) {
                items = result.items;
            }
            else if (Array.isArray(result.tasks)) {
                items = result.tasks;
            }
            else if (Array.isArray(result.workflows)) {
                items = result.workflows;
            }
        }
        return items
            .map((item) => {
            if (typeof item === "string") {
                return {
                    id: item,
                    name: item,
                };
            }
            if (!item || typeof item !== "object") {
                return undefined;
            }
            const value = item;
            const id = String(value.id
                ?? value.task_id
                ?? value.workflow_id
                ?? "");
            if (!id) {
                return undefined;
            }
            return {
                id,
                name: String(value.name ?? id),
            };
        })
            .filter((item) => item !== undefined);
    }
    async getTasks() {
        return this.getItems(types_1.Actors.TASK);
    }
    async getWorkflows() {
        return this.getItems(types_1.Actors.WORKFLOW);
    }
    async refresh() {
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
                        .get("commandSocketPath", ""),
                },
                connected: this.connected,
            });
        }
        catch (error) {
            this.showError(error);
        }
    }
    async runTask(taskId) {
        await this.runExecution("Task", types_1.Actors.TASK, taskId, "task_id");
    }
    async runWorkflow(workflowId) {
        await this.runExecution("Workflow", types_1.Actors.WORKFLOW, workflowId, "workflow_id");
    }
    async runExecution(kind, actor, targetId, argumentName) {
        const id = targetId.trim();
        if (!id) {
            throw new Error(kind + " ID is required.");
        }
        const operationId = (0, crypto_1.randomUUID)();
        const channel = this.createExecutionOutput(kind, id);
        this.postMessage({
            type: "executionStarted",
            kind,
            id,
            operationId,
        });
        try {
            const result = await this.request(actor, types_1.Actions.RUN, this.workspaceArguments({
                [argumentName]: id,
            }), (message) => channel.appendLine(message));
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
        }
        catch (error) {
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
    async cancelTask(executionId) {
        await this.cancelExecution(executionId, "Task");
    }
    async cancelWorkflow(executionId) {
        await this.cancelExecution(executionId, "Workflow");
    }
    async cancelExecution(executionId, expectedKind) {
        const id = executionId.trim();
        if (!id) {
            throw new Error("Execution ID is required.");
        }
        const result = await this.request(expectedKind === "Task"
            ? types_1.Actors.TASK
            : types_1.Actors.WORKFLOW, types_1.Actions.CANCEL, this.workspaceArguments({
            execution_id: id,
        }));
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
    async getTaskBuildState(taskId) {
        const id = taskId.trim();
        if (!id) {
            throw new Error("Task ID is required.");
        }
        const state = await this.request(types_1.Actors.BUILDER, types_1.Actions.GET_STATE, this.workspaceArguments({
            task_id: id,
        }));
        if (!state || typeof state !== "object") {
            throw new Error("Engine returned an invalid task build state.");
        }
        this.postMessage({
            type: "taskBuildState",
            state: state,
        });
    }
    async buildTask(taskId, action, args = {}) {
        const id = taskId.trim();
        if (!id) {
            throw new Error("Task ID is required.");
        }
        const result = await this.request(types_1.Actors.BUILDER, action, this.workspaceArguments({
            task_id: id,
            ...args,
        }));
        this.postMessage({
            type: "builderResult",
            action,
            data: result,
        });
        switch (action) {
            case types_1.Actions.ADD_ITEM:
            case types_1.Actions.MESSAGE:
            case types_1.Actions.SELECT_ITEM:
            case types_1.Actions.APPROVE_ITEM:
            case types_1.Actions.APPROVE_SECTION:
                await this.getTaskBuildState(id);
                return;
            case types_1.Actions.PREVIEW:
                this.postMessage({
                    type: "previewResult",
                    data: result,
                });
                return;
            case types_1.Actions.BUILD:
                this.postMessage({
                    type: "buildResult",
                    data: result,
                });
                return;
            case types_1.Actions.SAVE:
                vscode.window.showInformationMessage("Task " + id + " saved.");
                await this.getTaskBuildState(id);
                return;
            default:
                throw new Error("Unsupported builder action: " + action);
        }
    }
    async handleBuilderAction(message) {
        const taskId = String(message.taskId ?? "");
        const action = String(message.action ?? "");
        const section = String(message.section ?? "");
        const itemId = String(message.itemId
            ?? message.item_id
            ?? "");
        const args = {};
        if (section) {
            args.section = section;
        }
        switch (action) {
            case types_1.Actions.MESSAGE: {
                const text = String(message.message ?? "").trim();
                if (!text) {
                    throw new Error("Builder message cannot be empty.");
                }
                await this.buildTask(taskId, action, {
                    ...args,
                    message: text,
                });
                return;
            }
            case types_1.Actions.ADD_ITEM:
            case types_1.Actions.APPROVE_SECTION:
                await this.buildTask(taskId, action, args);
                return;
            case types_1.Actions.SELECT_ITEM:
            case types_1.Actions.APPROVE_ITEM:
                if (!itemId) {
                    throw new Error("Item ID is required.");
                }
                await this.buildTask(taskId, action, {
                    ...args,
                    item_id: itemId,
                });
                return;
            case types_1.Actions.PREVIEW:
            case types_1.Actions.BUILD:
            case types_1.Actions.SAVE:
                await this.buildTask(taskId, action);
                return;
            default:
                throw new Error("Unsupported builder action: " + action);
        }
    }
    // ---------------------------------------------------------------------
    // Webview messages
    // ---------------------------------------------------------------------
    async handleMessage(message) {
        try {
            switch (message.type) {
                case "ready":
                case "refresh":
                    await this.refresh();
                    return;
                case "connect":
                    await this.connect();
                    return;
                case "disconnect":
                    await this.disconnect();
                    return;
                case "configureConnection":
                    await this.configureConnection();
                    return;
                case "saveSettings":
                    await this.saveSettings(String(message.commandSocketPath ?? ""));
                    return;
                case "runTask":
                    await this.runTask(String(message.taskId ?? ""));
                    return;
                case "cancelTask":
                    await this.cancelTask(String(message.executionId
                        ?? message.operationId
                        ?? ""));
                    return;
                case "runWorkflow":
                    await this.runWorkflow(String(message.workflowId ?? ""));
                    return;
                case "cancelWorkflow":
                    await this.cancelWorkflow(String(message.executionId
                        ?? message.operationId
                        ?? ""));
                    return;
                case "openTaskBuilder":
                    await this.getTaskBuildState(String(message.taskId ?? ""));
                    return;
                case "builderAction":
                    await this.handleBuilderAction(message);
                    return;
            }
        }
        catch (error) {
            this.showError(error);
        }
    }
    // ---------------------------------------------------------------------
    // Common
    // ---------------------------------------------------------------------
    errorMessage(error) {
        return error instanceof Error
            ? error.message
            : String(error);
    }
    showError(error) {
        const message = this.errorMessage(error);
        this.output.appendLine("[ERROR] " + message);
        this.postMessage({
            type: "error",
            message,
        });
        void vscode.window.showErrorMessage(message);
    }
    postMessage(message) {
        void this.view?.webview.postMessage(message);
    }
}
exports.SDDMAExtension = SDDMAExtension;
//# sourceMappingURL=sddma.js.map