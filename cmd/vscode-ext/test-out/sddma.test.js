"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
const strict_1 = __importDefault(require("node:assert/strict"));
const node_test_1 = require("node:test");
const types_1 = require("./types");
const commands = new Map();
const outputs = [];
const informationMessages = [];
const errorMessages = [];
const sentRequests = [];
const postedMessages = [];
let provider;
let responses = [];
let inputBoxValue;
let configuration = {};
function createOutputChannel(name) {
    const channel = {
        name,
        lines: [],
        shown: false,
        appendLine(message) {
            this.lines.push(message);
        },
        show() {
            this.shown = true;
        },
        dispose() { },
    };
    outputs.push(channel);
    return channel;
}
const vscodeMock = {
    window: {
        createOutputChannel,
        registerWebviewViewProvider(id, value) {
            strict_1.default.equal(id, "sddma.sidebar");
            provider = value;
            return { dispose() { } };
        },
        async showInformationMessage(message) {
            informationMessages.push(message);
            return message;
        },
        async showErrorMessage(message) {
            errorMessages.push(message);
            return message;
        },
        async showInputBox() {
            return inputBoxValue;
        },
    },
    commands: {
        registerCommand(name, handler) {
            commands.set(name, handler);
            return { dispose() { } };
        },
    },
    workspace: {
        workspaceFolders: [
            {
                uri: {
                    fsPath: "/tmp/sddma-project",
                },
            },
        ],
        getConfiguration() {
            return {
                get(key, defaultValue) {
                    return (configuration[key] ?? defaultValue);
                },
                async update(key, value) {
                    configuration[key] = value;
                },
            };
        },
    },
    ConfigurationTarget: {
        Workspace: 2,
    },
};
// -----------------------------------------------------------------------------
// IPC test double
// -----------------------------------------------------------------------------
class FakeIPCChannel {
    path;
    constructor(path) {
        this.path = path;
    }
    async connect() { }
    async send() { }
    async receive() {
        const response = responses.shift();
        if (!response) {
            throw new Error("No IPC test response configured.");
        }
        return response;
    }
    async close() { }
}
class FakeIPCClient {
    channel;
    constructor(channel) {
        this.channel = channel;
    }
    async connect() {
        await this.channel.connect();
    }
    async send(request) {
        sentRequests.push(request);
        await this.channel.send();
    }
    async receive() {
        return this.channel.receive();
    }
    async close() {
        await this.channel.close();
    }
}
// -----------------------------------------------------------------------------
// Module substitution
// -----------------------------------------------------------------------------
const Module = require("node:module");
const originalLoad = Module._load;
Module._load = function (request, parent, isMain) {
    if (request === "vscode") {
        return vscodeMock;
    }
    if (request === "./ipc") {
        return {
            IPCChannel: FakeIPCChannel,
            IPCClient: FakeIPCClient,
        };
    }
    if (request === "./webview") {
        return {
            getWebviewHtml: () => "<html>SDDMA test</html>",
        };
    }
    return originalLoad.call(this, request, parent, isMain);
};
const { SDDMAExtension } = require("./sddma");
Module._load = originalLoad;
// -----------------------------------------------------------------------------
// Test helpers
// -----------------------------------------------------------------------------
function reset() {
    commands.clear();
    outputs.length = 0;
    informationMessages.length = 0;
    errorMessages.length = 0;
    sentRequests.length = 0;
    postedMessages.length = 0;
    responses = [];
    configuration = {
        commandSocketPath: "/tmp/sddma-test.sock",
    };
    inputBoxValue = undefined;
    provider = undefined;
}
function result(data) {
    return {
        type: types_1.ResponseTypes.RESULT,
        data,
    };
}
function log(message) {
    return {
        type: types_1.ResponseTypes.LOG,
        data: { message },
    };
}
function error(message) {
    return {
        type: types_1.ResponseTypes.ERROR,
        error: message,
    };
}
function createContext() {
    return {
        subscriptions: [],
    };
}
function createWebview() {
    const webview = {
        html: "",
        messages: [],
        options: {},
        async postMessage(message) {
            this.messages.push(message);
            postedMessages.push(message);
            return true;
        },
        onDidReceiveMessage(handler) {
            this.handler = handler;
            return { dispose() { } };
        },
    };
    return {
        webview,
        view: { webview },
    };
}
function sendWebviewMessage(webview, message) {
    strict_1.default.ok(webview.handler);
    webview.handler(message);
}
async function flush() {
    await new Promise((resolve) => setImmediate(resolve));
    await new Promise((resolve) => setImmediate(resolve));
}
async function createExtension() {
    const extension = new SDDMAExtension(createContext());
    extension.register();
    const { webview, view } = createWebview();
    responses.push(result([]), result([]));
    await extension.resolveWebviewView(view);
    return { extension, webview };
}
function lastRequest() {
    const request = sentRequests.at(-1);
    strict_1.default.ok(request);
    return request;
}
function requestArguments(request) {
    strict_1.default.ok(request.args
        && typeof request.args === "object"
        && !Array.isArray(request.args));
    return request.args;
}
function lastMessage(type) {
    const message = postedMessages
        .filter((item) => item.type === type)
        .at(-1);
    strict_1.default.ok(message, `Expected Webview message: ${type}`);
    return message;
}
const workspaceRoot = "/tmp/sddma-project";
// -----------------------------------------------------------------------------
// Tests
// -----------------------------------------------------------------------------
(0, node_test_1.describe)("SDDMAExtension", () => {
    (0, node_test_1.it)("registers the Webview provider and commands", () => {
        reset();
        const extension = new SDDMAExtension(createContext());
        extension.register();
        strict_1.default.ok(provider);
        strict_1.default.ok(commands.has("sddma.refresh"));
        strict_1.default.ok(commands.has("sddma.configureConnection"));
    });
    (0, node_test_1.it)("resolves the Webview and loads initial data", async () => {
        reset();
        const { webview } = await createExtension();
        strict_1.default.equal(webview.html, "<html>SDDMA test</html>");
        strict_1.default.equal(webview.options.enableScripts, true);
        strict_1.default.equal(sentRequests.length, 2);
        strict_1.default.deepEqual(lastMessage("data").tasks, []);
        strict_1.default.deepEqual(lastMessage("data").workflows, []);
        strict_1.default.deepEqual(requestArguments(sentRequests[0]), {
            root: workspaceRoot,
        });
        strict_1.default.deepEqual(requestArguments(sentRequests[1]), {
            root: workspaceRoot,
        });
    });
    (0, node_test_1.it)("connects to the Engine", async () => {
        reset();
        const { webview } = await createExtension();
        sendWebviewMessage(webview, { type: "connect" });
        await flush();
        strict_1.default.ok(postedMessages.some((message) => message.type === "connection"
            && message.connected === true));
        strict_1.default.ok(informationMessages.includes("Connected to SDDMA Engine."));
    });
    (0, node_test_1.it)("disconnects from the Engine", async () => {
        reset();
        const { extension, webview } = await createExtension();
        await extension.connect();
        sendWebviewMessage(webview, { type: "disconnect" });
        await flush();
        strict_1.default.ok(postedMessages.some((message) => message.type === "connection"
            && message.connected === false));
    });
    (0, node_test_1.it)("loads tasks and workflows", async () => {
        reset();
        const tasks = [
            { id: "001_checkout", name: "Checkout" },
            { task_id: "002_payment" },
        ];
        const workflows = [
            { workflow_id: "001_release", name: "Release" },
        ];
        responses.push(result(tasks), result(workflows));
        const extension = new SDDMAExtension(createContext());
        extension.register();
        const { webview, view } = createWebview();
        await extension.resolveWebviewView(view);
        const data = lastMessage("data");
        strict_1.default.deepEqual(data.tasks, [
            { id: "001_checkout", name: "Checkout" },
            { id: "002_payment", name: "002_payment" },
        ]);
        strict_1.default.deepEqual(data.workflows, [
            { id: "001_release", name: "Release" },
        ]);
        strict_1.default.deepEqual(requestArguments(sentRequests[0]), {
            root: workspaceRoot,
        });
        strict_1.default.deepEqual(requestArguments(sentRequests[1]), {
            root: workspaceRoot,
        });
        strict_1.default.ok(webview);
    });
    (0, node_test_1.it)("sends workspace root when listing tasks and workflows", async () => {
        reset();
        await createExtension();
        strict_1.default.equal(sentRequests.length, 2);
        const taskRequest = sentRequests.find((request) => request.actor === types_1.Actors.TASK);
        const workflowRequest = sentRequests.find((request) => request.actor === types_1.Actors.WORKFLOW);
        strict_1.default.ok(taskRequest, "Task LIST request must be sent");
        strict_1.default.ok(workflowRequest, "Workflow LIST request must be sent");
        strict_1.default.equal(taskRequest.action, types_1.Actions.LIST);
        strict_1.default.equal(workflowRequest.action, types_1.Actions.LIST);
        strict_1.default.deepEqual(requestArguments(taskRequest), {
            root: workspaceRoot,
        });
        strict_1.default.deepEqual(requestArguments(workflowRequest), {
            root: workspaceRoot,
        });
    });
    (0, node_test_1.it)("runs a task with the workspace root and task ID", async () => {
        reset();
        const { webview } = await createExtension();
        responses.push(log("Research started"), result({ status: "success" }));
        sendWebviewMessage(webview, {
            type: "runTask",
            taskId: "001_checkout",
        });
        await flush();
        const request = lastRequest();
        strict_1.default.equal(request.actor, types_1.Actors.TASK);
        strict_1.default.equal(request.action, types_1.Actions.RUN);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });
        strict_1.default.ok(postedMessages.some((message) => message.type === "log"
            && message.message === "Research started"));
        strict_1.default.ok(postedMessages.some((message) => message.type === "executionFinished"
            && message.kind === "Task"));
    });
    (0, node_test_1.it)("runs a workflow with the workspace root and workflow ID", async () => {
        reset();
        const { webview } = await createExtension();
        responses.push(result({ status: "success" }));
        sendWebviewMessage(webview, {
            type: "runWorkflow",
            workflowId: "001_release",
        });
        await flush();
        const request = lastRequest();
        strict_1.default.equal(request.actor, types_1.Actors.WORKFLOW);
        strict_1.default.equal(request.action, types_1.Actions.RUN);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            workflow_id: "001_release",
        });
        strict_1.default.ok(postedMessages.some((message) => message.type === "executionFinished"
            && message.kind === "Workflow"));
    });
    (0, node_test_1.it)("cancels a task using execution_id", async () => {
        reset();
        const { webview } = await createExtension();
        responses.push(result({ cancelled: true }));
        sendWebviewMessage(webview, {
            type: "cancelTask",
            executionId: "execution-001",
        });
        await flush();
        const request = lastRequest();
        strict_1.default.equal(request.actor, types_1.Actors.TASK);
        strict_1.default.equal(request.action, types_1.Actions.CANCEL);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            execution_id: "execution-001",
        });
        strict_1.default.deepEqual(lastMessage("executionCancelRequested"), {
            type: "executionCancelRequested",
            kind: "Task",
            executionId: "execution-001",
            result: { cancelled: true },
        });
    });
    (0, node_test_1.it)("cancels a workflow using execution_id", async () => {
        reset();
        const { webview } = await createExtension();
        responses.push(result({ cancelled: true }));
        sendWebviewMessage(webview, {
            type: "cancelWorkflow",
            executionId: "execution-002",
        });
        await flush();
        const request = lastRequest();
        strict_1.default.equal(request.actor, types_1.Actors.WORKFLOW);
        strict_1.default.equal(request.action, types_1.Actions.CANCEL);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            execution_id: "execution-002",
        });
        strict_1.default.equal(lastMessage("executionCancelRequested").executionId, "execution-002");
    });
    (0, node_test_1.it)("gets Task Builder state with workspace root", async () => {
        reset();
        const { webview } = await createExtension();
        const state = {
            sections: {
                Goal: { status: "COMPLETED" },
                Participants: { status: "REVIEW_REQUIRED" },
            },
        };
        responses.push(result(state));
        sendWebviewMessage(webview, {
            type: "openTaskBuilder",
            taskId: "001_checkout",
        });
        await flush();
        const request = lastRequest();
        strict_1.default.equal(request.actor, types_1.Actors.BUILDER);
        strict_1.default.equal(request.action, types_1.Actions.GET_STATE);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });
        strict_1.default.deepEqual(lastMessage("taskBuildState").state, state);
    });
    (0, node_test_1.it)("performs a Task Builder MESSAGE action and reloads state", async () => {
        reset();
        const { webview } = await createExtension();
        const state = {
            sections: {
                Goal: { status: "REVIEW_REQUIRED" },
            },
        };
        responses.push(result({ accepted: true }), result(state));
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.MESSAGE,
            taskId: "001_checkout",
            section: "Goal",
            message: "Build a checkout service",
        });
        await flush();
        const request = sentRequests.at(-2);
        strict_1.default.equal(request.actor, types_1.Actors.BUILDER);
        strict_1.default.equal(request.action, types_1.Actions.MESSAGE);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            section: "Goal",
            message: "Build a checkout service",
        });
        strict_1.default.deepEqual(lastMessage("taskBuildState").state, state);
    });
    (0, node_test_1.it)("rejects an empty Task Builder MESSAGE", async () => {
        reset();
        const { webview } = await createExtension();
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.MESSAGE,
            taskId: "001_checkout",
            section: "Goal",
            message: "   ",
        });
        await flush();
        strict_1.default.equal(sentRequests.length, 2);
        strict_1.default.ok(postedMessages.some((message) => message.type === "error"
            && message.message === "Builder message cannot be empty."));
    });
    (0, node_test_1.it)("performs a Task Builder ADD_ITEM action", async () => {
        reset();
        const { webview } = await createExtension();
        const state = { sections: {} };
        responses.push(result({ accepted: true }), result(state));
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.ADD_ITEM,
            taskId: "001_checkout",
            section: "Participants",
        });
        await flush();
        const request = sentRequests.at(-2);
        strict_1.default.equal(request.actor, types_1.Actors.BUILDER);
        strict_1.default.equal(request.action, types_1.Actions.ADD_ITEM);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            section: "Participants",
        });
        strict_1.default.deepEqual(lastMessage("taskBuildState").state, state);
    });
    (0, node_test_1.it)("performs a Task Builder SELECT_ITEM action using item_id", async () => {
        reset();
        const { webview } = await createExtension();
        const state = { sections: {} };
        responses.push(result({ selected: true }), result(state));
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.SELECT_ITEM,
            taskId: "001_checkout",
            itemId: "item-1",
        });
        await flush();
        const request = sentRequests.at(-2);
        strict_1.default.equal(request.actor, types_1.Actors.BUILDER);
        strict_1.default.equal(request.action, types_1.Actions.SELECT_ITEM);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            item_id: "item-1",
        });
        strict_1.default.deepEqual(lastMessage("taskBuildState").state, state);
    });
    (0, node_test_1.it)("performs a Task Builder APPROVE_ITEM action using item_id", async () => {
        reset();
        const { webview } = await createExtension();
        const state = { sections: {} };
        responses.push(result({ approved: true }), result(state));
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.APPROVE_ITEM,
            taskId: "001_checkout",
            itemId: "item-1",
        });
        await flush();
        const request = sentRequests.at(-2);
        strict_1.default.equal(request.actor, types_1.Actors.BUILDER);
        strict_1.default.equal(request.action, types_1.Actions.APPROVE_ITEM);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            item_id: "item-1",
        });
        strict_1.default.deepEqual(lastMessage("taskBuildState").state, state);
    });
    (0, node_test_1.it)("rejects SELECT_ITEM when item_id is missing", async () => {
        reset();
        const { webview } = await createExtension();
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.SELECT_ITEM,
            taskId: "001_checkout",
        });
        await flush();
        strict_1.default.equal(sentRequests.length, 2);
        strict_1.default.ok(postedMessages.some((message) => message.type === "error"
            && message.message === "Item ID is required."));
    });
    (0, node_test_1.it)("rejects APPROVE_ITEM when item_id is missing", async () => {
        reset();
        const { webview } = await createExtension();
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.APPROVE_ITEM,
            taskId: "001_checkout",
        });
        await flush();
        strict_1.default.equal(sentRequests.length, 2);
        strict_1.default.ok(postedMessages.some((message) => message.type === "error"
            && message.message === "Item ID is required."));
    });
    (0, node_test_1.it)("performs a Task Builder APPROVE_SECTION action", async () => {
        reset();
        const { webview } = await createExtension();
        const state = { sections: {} };
        responses.push(result({ approved: true }), result(state));
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.APPROVE_SECTION,
            taskId: "001_checkout",
            section: "Goal",
        });
        await flush();
        const request = sentRequests.at(-2);
        strict_1.default.equal(request.actor, types_1.Actors.BUILDER);
        strict_1.default.equal(request.action, types_1.Actions.APPROVE_SECTION);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            section: "Goal",
        });
        strict_1.default.deepEqual(lastMessage("taskBuildState").state, state);
    });
    (0, node_test_1.it)("performs a Task Builder PREVIEW action", async () => {
        reset();
        const { webview } = await createExtension();
        responses.push(result({ preview: "Task preview" }));
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.PREVIEW,
            taskId: "001_checkout",
        });
        await flush();
        const request = lastRequest();
        strict_1.default.equal(request.actor, types_1.Actors.BUILDER);
        strict_1.default.equal(request.action, types_1.Actions.PREVIEW);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });
        strict_1.default.deepEqual(lastMessage("previewResult").data, { preview: "Task preview" });
    });
    (0, node_test_1.it)("performs a Task Builder BUILD action", async () => {
        reset();
        const { webview } = await createExtension();
        responses.push(result({ built: true }));
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.BUILD,
            taskId: "001_checkout",
        });
        await flush();
        const request = lastRequest();
        strict_1.default.equal(request.actor, types_1.Actors.BUILDER);
        strict_1.default.equal(request.action, types_1.Actions.BUILD);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });
        strict_1.default.deepEqual(lastMessage("buildResult").data, { built: true });
    });
    (0, node_test_1.it)("performs a Task Builder SAVE action and reloads state", async () => {
        reset();
        const { webview } = await createExtension();
        const state = {
            sections: {
                Goal: { status: "COMPLETED" },
            },
        };
        responses.push(result({ saved: true }), result(state));
        sendWebviewMessage(webview, {
            type: "builderAction",
            action: types_1.Actions.SAVE,
            taskId: "001_checkout",
        });
        await flush();
        const request = lastRequest();
        strict_1.default.equal(request.actor, types_1.Actors.BUILDER);
        strict_1.default.equal(request.action, types_1.Actions.GET_STATE);
        strict_1.default.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });
        strict_1.default.deepEqual(lastMessage("taskBuildState").state, state);
        strict_1.default.ok(informationMessages.includes("Task 001_checkout saved."));
    });
    (0, node_test_1.it)("saves the socket path and refreshes the Webview", async () => {
        reset();
        const { extension, webview } = await createExtension();
        inputBoxValue = "/tmp/new-sddma.sock";
        await commands.get("sddma.configureConnection")();
        strict_1.default.equal(configuration.commandSocketPath, "/tmp/new-sddma.sock");
        strict_1.default.ok(webview.messages.length > 0);
        strict_1.default.ok(postedMessages.some((message) => message.type === "connection"
            && message.connected === false));
        strict_1.default.ok(informationMessages.includes("SDDMA settings saved."));
    });
    (0, node_test_1.it)("rejects an empty socket path", async () => {
        reset();
        const { extension } = await createExtension();
        await strict_1.default.rejects(() => extension.saveSettings("   "), {
            message: "Socket path is required.",
        });
    });
    (0, node_test_1.it)("reports IPC errors to the Webview", async () => {
        reset();
        const { webview } = await createExtension();
        responses.push(error("Engine failure"));
        sendWebviewMessage(webview, {
            type: "runTask",
            taskId: "001_checkout",
        });
        await flush();
        strict_1.default.ok(postedMessages.some((message) => message.type === "error"
            && message.message === "Engine failure"));
        strict_1.default.ok(errorMessages.includes("Engine failure"));
    });
    (0, node_test_1.it)("rejects an empty task ID", async () => {
        reset();
        const { webview } = await createExtension();
        sendWebviewMessage(webview, {
            type: "runTask",
            taskId: "",
        });
        await flush();
        strict_1.default.ok(postedMessages.some((message) => message.type === "error"
            && message.message === "Task ID is required."));
    });
    (0, node_test_1.it)("rejects an empty execution ID when cancelling a task", async () => {
        reset();
        const { webview } = await createExtension();
        sendWebviewMessage(webview, {
            type: "cancelTask",
            executionId: "",
        });
        await flush();
        strict_1.default.ok(postedMessages.some((message) => message.type === "error"
            && message.message === "Execution ID is required."));
    });
    (0, node_test_1.it)("rejects an empty execution ID when cancelling a workflow", async () => {
        reset();
        const { webview } = await createExtension();
        sendWebviewMessage(webview, {
            type: "cancelWorkflow",
            executionId: "",
        });
        await flush();
        strict_1.default.ok(postedMessages.some((message) => message.type === "error"
            && message.message === "Execution ID is required."));
    });
    (0, node_test_1.it)("disconnects and closes clients when disposed", async () => {
        reset();
        const context = createContext();
        const extension = new SDDMAExtension(context);
        extension.register();
        const dispose = context.subscriptions.at(-1);
        strict_1.default.ok(dispose);
        await dispose.dispose();
    });
});
//# sourceMappingURL=sddma.test.js.map