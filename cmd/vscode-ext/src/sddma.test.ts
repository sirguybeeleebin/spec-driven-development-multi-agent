
import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { Actions, Actors, ResponseTypes } from "./types";

// -----------------------------------------------------------------------------
// VS Code test doubles
// -----------------------------------------------------------------------------

type MessageHandler = (message: Record<string, unknown>) => void;

interface TestOutputChannel {
    name: string;
    lines: string[];
    shown: boolean;
    appendLine(message: string): void;
    show(preserveFocus?: boolean): void;
    dispose(): void;
}

interface TestWebview {
    html: string;
    messages: Record<string, unknown>[];
    handler?: MessageHandler;
    options: { enableScripts?: boolean };
    postMessage(message: Record<string, unknown>): Promise<boolean>;
    onDidReceiveMessage(handler: MessageHandler): { dispose(): void };
}

const commands = new Map<string, (...args: any[]) => unknown>();
const outputs: TestOutputChannel[] = [];
const informationMessages: string[] = [];
const errorMessages: string[] = [];
const sentRequests: Record<string, any>[] = [];
const postedMessages: Record<string, any>[] = [];

let provider: any;
let responses: any[] = [];
let inputBoxValue: string | undefined;
let configuration: Record<string, string> = {};

function createOutputChannel(name: string): TestOutputChannel {
    const channel: TestOutputChannel = {
        name,
        lines: [],
        shown: false,

        appendLine(message: string): void {
            this.lines.push(message);
        },

        show(): void {
            this.shown = true;
        },

        dispose(): void {},
    };

    outputs.push(channel);

    return channel;
}

const vscodeMock = {
    window: {
        createOutputChannel,

        registerWebviewViewProvider(
            id: string,
            value: unknown,
        ) {
            assert.equal(id, "sddma.sidebar");
            provider = value;

            return { dispose(): void {} };
        },

        async showInformationMessage(message: string) {
            informationMessages.push(message);
            return message;
        },

        async showErrorMessage(message: string) {
            errorMessages.push(message);
            return message;
        },

        async showInputBox() {
            return inputBoxValue;
        },
    },

    commands: {
        registerCommand(
            name: string,
            handler: (...args: any[]) => unknown,
        ) {
            commands.set(name, handler);

            return { dispose(): void {} };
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
                get<T>(key: string, defaultValue?: T): T {
                    return (
                        configuration[key] ?? defaultValue
                    ) as T;
                },

                async update(
                    key: string,
                    value: string,
                ): Promise<void> {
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
    constructor(public readonly path: string) {}

    async connect(): Promise<void> {}

    async send(): Promise<void> {}

    async receive(): Promise<any> {
        const response = responses.shift();

        if (!response) {
            throw new Error("No IPC test response configured.");
        }

        return response;
    }

    async close(): Promise<void> {}
}

class FakeIPCClient {
    constructor(private readonly channel: FakeIPCChannel) {}

    async connect(): Promise<void> {
        await this.channel.connect();
    }

    async send(request: Record<string, unknown>): Promise<void> {
        sentRequests.push(request);
        await this.channel.send();
    }

    async receive(): Promise<any> {
        return this.channel.receive();
    }

    async close(): Promise<void> {
        await this.channel.close();
    }
}

// -----------------------------------------------------------------------------
// Module substitution
// -----------------------------------------------------------------------------

const Module = require("node:module") as {
    _load: (
        request: string,
        parent: unknown,
        isMain: boolean,
    ) => unknown;
};

const originalLoad = Module._load;

Module._load = function (
    request: string,
    parent: unknown,
    isMain: boolean,
): unknown {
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

const { SDDMAExtension } = require("./sddma") as {
    SDDMAExtension: new (context: any) => any;
};

Module._load = originalLoad;

// -----------------------------------------------------------------------------
// Test helpers
// -----------------------------------------------------------------------------

function reset(): void {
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

function result(data: unknown): Record<string, unknown> {
    return {
        type: ResponseTypes.RESULT,
        data,
    };
}

function log(message: string): Record<string, unknown> {
    return {
        type: ResponseTypes.LOG,
        data: { message },
    };
}

function error(message: string): Record<string, unknown> {
    return {
        type: ResponseTypes.ERROR,
        error: message,
    };
}

function createContext(): any {
    return {
        subscriptions: [],
    };
}

function createWebview(): {
    webview: TestWebview;
    view: any;
} {
    const webview: TestWebview = {
        html: "",
        messages: [],
        options: {},

        async postMessage(message): Promise<boolean> {
            this.messages.push(message);
            postedMessages.push(message);
            return true;
        },

        onDidReceiveMessage(handler): { dispose(): void } {
            this.handler = handler;
            return { dispose(): void {} };
        },
    };

    return {
        webview,
        view: { webview },
    };
}

function sendWebviewMessage(
    webview: TestWebview,
    message: Record<string, unknown>,
): void {
    assert.ok(webview.handler);
    webview.handler(message);
}

async function flush(): Promise<void> {
    await new Promise<void>((resolve) => setImmediate(resolve));
    await new Promise<void>((resolve) => setImmediate(resolve));
}

async function createExtension(): Promise<{
    extension: any;
    webview: TestWebview;
}> {
    const extension = new SDDMAExtension(createContext());

    extension.register();

    const { webview, view } = createWebview();

    responses.push(result([]), result([]));

    await extension.resolveWebviewView(view);

    return { extension, webview };
}

function lastRequest(): Record<string, any> {
    const request = sentRequests.at(-1);

    assert.ok(request);

    return request;
}

function requestArguments(
    request: Record<string, any>,
): Record<string, unknown> {
    assert.ok(
        request.args
        && typeof request.args === "object"
        && !Array.isArray(request.args),
    );

    return request.args;
}

function lastMessage(type: string): Record<string, any> {
    const message = postedMessages
        .filter((item) => item.type === type)
        .at(-1);

    assert.ok(message, `Expected Webview message: ${type}`);

    return message;
}

const workspaceRoot = "/tmp/sddma-project";

// -----------------------------------------------------------------------------
// Tests
// -----------------------------------------------------------------------------

describe("SDDMAExtension", () => {
    it("registers the Webview provider and commands", () => {
        reset();

        const extension = new SDDMAExtension(createContext());

        extension.register();

        assert.ok(provider);

        assert.ok(commands.has("sddma.refresh"));
        assert.ok(commands.has("sddma.configureConnection"));
    });

    it("resolves the Webview and loads initial data", async () => {
        reset();

        const { webview } = await createExtension();

        assert.equal(webview.html, "<html>SDDMA test</html>");
        assert.equal(webview.options.enableScripts, true);

        assert.equal(sentRequests.length, 2);

        assert.deepEqual(lastMessage("data").tasks, []);
        assert.deepEqual(lastMessage("data").workflows, []);

        assert.deepEqual(requestArguments(sentRequests[0]), {
            root: workspaceRoot,
        });

        assert.deepEqual(requestArguments(sentRequests[1]), {
            root: workspaceRoot,
        });
    });

    it("connects to the Engine", async () => {
        reset();

        const { webview } = await createExtension();

        sendWebviewMessage(webview, { type: "connect" });

        await flush();

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "connection"
                    && message.connected === true,
            ),
        );

        assert.ok(
            informationMessages.includes(
                "Connected to SDDMA Engine.",
            ),
        );
    });

    it("disconnects from the Engine", async () => {
        reset();

        const { extension, webview } = await createExtension();

        await extension.connect();

        sendWebviewMessage(webview, { type: "disconnect" });

        await flush();

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "connection"
                    && message.connected === false,
            ),
        );
    });

    it("loads tasks and workflows", async () => {
        reset();

        const tasks = [
            { id: "001_checkout", name: "Checkout" },
            { task_id: "002_payment" },
        ];

        const workflows = [
            { workflow_id: "001_release", name: "Release" },
        ];

        responses.push(
            result(tasks),
            result(workflows),
        );

        const extension = new SDDMAExtension(createContext());

        extension.register();

        const { webview, view } = createWebview();

        await extension.resolveWebviewView(view);

        const data = lastMessage("data");

        assert.deepEqual(data.tasks, [
            { id: "001_checkout", name: "Checkout" },
            { id: "002_payment", name: "002_payment" },
        ]);

        assert.deepEqual(data.workflows, [
            { id: "001_release", name: "Release" },
        ]);

        assert.deepEqual(requestArguments(sentRequests[0]), {
            root: workspaceRoot,
        });

        assert.deepEqual(requestArguments(sentRequests[1]), {
            root: workspaceRoot,
        });

        assert.ok(webview);
    });

    it("sends workspace root when listing tasks and workflows", async () => {
        reset();

        await createExtension();

        assert.equal(sentRequests.length, 2);

        const taskRequest = sentRequests.find(
            (request) => request.actor === Actors.TASK,
        );

        const workflowRequest = sentRequests.find(
            (request) => request.actor === Actors.WORKFLOW,
        );

        assert.ok(taskRequest, "Task LIST request must be sent");
        assert.ok(workflowRequest, "Workflow LIST request must be sent");

        assert.equal(taskRequest.action, Actions.LIST);
        assert.equal(workflowRequest.action, Actions.LIST);

        assert.deepEqual(requestArguments(taskRequest), {
            root: workspaceRoot,
        });

        assert.deepEqual(requestArguments(workflowRequest), {
            root: workspaceRoot,
        });
    });

    it("runs a task with the workspace root and task ID", async () => {
        reset();

        const { webview } = await createExtension();

        responses.push(
            log("Research started"),
            result({ status: "success" }),
        );

        sendWebviewMessage(webview, {
            type: "runTask",
            taskId: "001_checkout",
        });

        await flush();

        const request = lastRequest();

        assert.equal(request.actor, Actors.TASK);
        assert.equal(request.action, Actions.RUN);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "log"
                    && message.message === "Research started",
            ),
        );

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "executionFinished"
                    && message.kind === "Task",
            ),
        );
    });

    it("runs a workflow with the workspace root and workflow ID", async () => {
        reset();

        const { webview } = await createExtension();

        responses.push(result({ status: "success" }));

        sendWebviewMessage(webview, {
            type: "runWorkflow",
            workflowId: "001_release",
        });

        await flush();

        const request = lastRequest();

        assert.equal(request.actor, Actors.WORKFLOW);
        assert.equal(request.action, Actions.RUN);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            workflow_id: "001_release",
        });

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "executionFinished"
                    && message.kind === "Workflow",
            ),
        );
    });

    it("cancels a task using execution_id", async () => {
        reset();

        const { webview } = await createExtension();

        responses.push(result({ cancelled: true }));

        sendWebviewMessage(webview, {
            type: "cancelTask",
            executionId: "execution-001",
        });

        await flush();

        const request = lastRequest();

        assert.equal(request.actor, Actors.TASK);
        assert.equal(request.action, Actions.CANCEL);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            execution_id: "execution-001",
        });

        assert.deepEqual(
            lastMessage("executionCancelRequested"),
            {
                type: "executionCancelRequested",
                kind: "Task",
                executionId: "execution-001",
                result: { cancelled: true },
            },
        );
    });

    it("cancels a workflow using execution_id", async () => {
        reset();

        const { webview } = await createExtension();

        responses.push(result({ cancelled: true }));

        sendWebviewMessage(webview, {
            type: "cancelWorkflow",
            executionId: "execution-002",
        });

        await flush();

        const request = lastRequest();

        assert.equal(request.actor, Actors.WORKFLOW);
        assert.equal(request.action, Actions.CANCEL);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            execution_id: "execution-002",
        });

        assert.equal(
            lastMessage("executionCancelRequested").executionId,
            "execution-002",
        );
    });

    it("gets Task Builder state with workspace root", async () => {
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

        assert.equal(request.actor, Actors.BUILDER);
        assert.equal(request.action, Actions.GET_STATE);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });

        assert.deepEqual(lastMessage("taskBuildState").state, state);
    });

    it("performs a Task Builder MESSAGE action and reloads state", async () => {
        reset();

        const { webview } = await createExtension();

        const state = {
            sections: {
                Goal: { status: "REVIEW_REQUIRED" },
            },
        };

        responses.push(
            result({ accepted: true }),
            result(state),
        );

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.MESSAGE,
            taskId: "001_checkout",
            section: "Goal",
            message: "Build a checkout service",
        });

        await flush();

        const request = sentRequests.at(-2)!;

        assert.equal(request.actor, Actors.BUILDER);
        assert.equal(request.action, Actions.MESSAGE);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            section: "Goal",
            message: "Build a checkout service",
        });

        assert.deepEqual(lastMessage("taskBuildState").state, state);
    });

    it("rejects an empty Task Builder MESSAGE", async () => {
        reset();

        const { webview } = await createExtension();

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.MESSAGE,
            taskId: "001_checkout",
            section: "Goal",
            message: "   ",
        });

        await flush();

        assert.equal(sentRequests.length, 2);

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "error"
                    && message.message === "Builder message cannot be empty.",
            ),
        );
    });

    it("performs a Task Builder ADD_ITEM action", async () => {
        reset();

        const { webview } = await createExtension();

        const state = { sections: {} };

        responses.push(
            result({ accepted: true }),
            result(state),
        );

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.ADD_ITEM,
            taskId: "001_checkout",
            section: "Participants",
        });

        await flush();

        const request = sentRequests.at(-2)!;

        assert.equal(request.actor, Actors.BUILDER);
        assert.equal(request.action, Actions.ADD_ITEM);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            section: "Participants",
        });

        assert.deepEqual(lastMessage("taskBuildState").state, state);
    });

    it("performs a Task Builder SELECT_ITEM action using item_id", async () => {
        reset();

        const { webview } = await createExtension();

        const state = { sections: {} };

        responses.push(
            result({ selected: true }),
            result(state),
        );

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.SELECT_ITEM,
            taskId: "001_checkout",
            itemId: "item-1",
        });

        await flush();

        const request = sentRequests.at(-2)!;

        assert.equal(request.actor, Actors.BUILDER);
        assert.equal(request.action, Actions.SELECT_ITEM);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            item_id: "item-1",
        });

        assert.deepEqual(lastMessage("taskBuildState").state, state);
    });

    it("performs a Task Builder APPROVE_ITEM action using item_id", async () => {
        reset();

        const { webview } = await createExtension();

        const state = { sections: {} };

        responses.push(
            result({ approved: true }),
            result(state),
        );

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.APPROVE_ITEM,
            taskId: "001_checkout",
            itemId: "item-1",
        });

        await flush();

        const request = sentRequests.at(-2)!;

        assert.equal(request.actor, Actors.BUILDER);
        assert.equal(request.action, Actions.APPROVE_ITEM);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            item_id: "item-1",
        });

        assert.deepEqual(lastMessage("taskBuildState").state, state);
    });

    it("rejects SELECT_ITEM when item_id is missing", async () => {
        reset();

        const { webview } = await createExtension();

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.SELECT_ITEM,
            taskId: "001_checkout",
        });

        await flush();

        assert.equal(sentRequests.length, 2);

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "error"
                    && message.message === "Item ID is required.",
            ),
        );
    });

    it("rejects APPROVE_ITEM when item_id is missing", async () => {
        reset();

        const { webview } = await createExtension();

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.APPROVE_ITEM,
            taskId: "001_checkout",
        });

        await flush();

        assert.equal(sentRequests.length, 2);

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "error"
                    && message.message === "Item ID is required.",
            ),
        );
    });

    it("performs a Task Builder APPROVE_SECTION action", async () => {
        reset();

        const { webview } = await createExtension();

        const state = { sections: {} };

        responses.push(
            result({ approved: true }),
            result(state),
        );

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.APPROVE_SECTION,
            taskId: "001_checkout",
            section: "Goal",
        });

        await flush();

        const request = sentRequests.at(-2)!;

        assert.equal(request.actor, Actors.BUILDER);
        assert.equal(request.action, Actions.APPROVE_SECTION);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
            section: "Goal",
        });

        assert.deepEqual(lastMessage("taskBuildState").state, state);
    });

    it("performs a Task Builder PREVIEW action", async () => {
        reset();

        const { webview } = await createExtension();

        responses.push(result({ preview: "Task preview" }));

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.PREVIEW,
            taskId: "001_checkout",
        });

        await flush();

        const request = lastRequest();

        assert.equal(request.actor, Actors.BUILDER);
        assert.equal(request.action, Actions.PREVIEW);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });

        assert.deepEqual(
            lastMessage("previewResult").data,
            { preview: "Task preview" },
        );
    });

    it("performs a Task Builder BUILD action", async () => {
        reset();

        const { webview } = await createExtension();

        responses.push(result({ built: true }));

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.BUILD,
            taskId: "001_checkout",
        });

        await flush();

        const request = lastRequest();

        assert.equal(request.actor, Actors.BUILDER);
        assert.equal(request.action, Actions.BUILD);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });

        assert.deepEqual(
            lastMessage("buildResult").data,
            { built: true },
        );
    });

    it("performs a Task Builder SAVE action and reloads state", async () => {
        reset();

        const { webview } = await createExtension();

        const state = {
            sections: {
                Goal: { status: "COMPLETED" },
            },
        };

        responses.push(
            result({ saved: true }),
            result(state),
        );

        sendWebviewMessage(webview, {
            type: "builderAction",
            action: Actions.SAVE,
            taskId: "001_checkout",
        });

        await flush();

        const request = lastRequest();

        assert.equal(request.actor, Actors.BUILDER);
        assert.equal(request.action, Actions.GET_STATE);

        assert.deepEqual(requestArguments(request), {
            root: workspaceRoot,
            task_id: "001_checkout",
        });

        assert.deepEqual(lastMessage("taskBuildState").state, state);

        assert.ok(
            informationMessages.includes(
                "Task 001_checkout saved.",
            ),
        );
    });

    it("saves the socket path and refreshes the Webview", async () => {
        reset();

        const { extension, webview } = await createExtension();

        inputBoxValue = "/tmp/new-sddma.sock";

        await commands.get("sddma.configureConnection")!();

        assert.equal(
            configuration.commandSocketPath,
            "/tmp/new-sddma.sock",
        );

        assert.ok(webview.messages.length > 0);

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "connection"
                    && message.connected === false,
            ),
        );

        assert.ok(
            informationMessages.includes("SDDMA settings saved."),
        );
    });

    it("rejects an empty socket path", async () => {
        reset();

        const { extension } = await createExtension();

        await assert.rejects(
            () => extension.saveSettings("   "),
            {
                message: "Socket path is required.",
            },
        );
    });

    it("reports IPC errors to the Webview", async () => {
        reset();

        const { webview } = await createExtension();

        responses.push(error("Engine failure"));

        sendWebviewMessage(webview, {
            type: "runTask",
            taskId: "001_checkout",
        });

        await flush();

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "error"
                    && message.message === "Engine failure",
            ),
        );

        assert.ok(
            errorMessages.includes("Engine failure"),
        );
    });

    it("rejects an empty task ID", async () => {
        reset();

        const { webview } = await createExtension();

        sendWebviewMessage(webview, {
            type: "runTask",
            taskId: "",
        });

        await flush();

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "error"
                    && message.message === "Task ID is required.",
            ),
        );
    });

    it("rejects an empty execution ID when cancelling a task", async () => {
        reset();

        const { webview } = await createExtension();

        sendWebviewMessage(webview, {
            type: "cancelTask",
            executionId: "",
        });

        await flush();

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "error"
                    && message.message === "Execution ID is required.",
            ),
        );
    });

    it("rejects an empty execution ID when cancelling a workflow", async () => {
        reset();

        const { webview } = await createExtension();

        sendWebviewMessage(webview, {
            type: "cancelWorkflow",
            executionId: "",
        });

        await flush();

        assert.ok(
            postedMessages.some(
                (message) =>
                    message.type === "error"
                    && message.message === "Execution ID is required.",
            ),
        );
    });

    it("disconnects and closes clients when disposed", async () => {
        reset();

        const context = createContext();
        const extension = new SDDMAExtension(context);

        extension.register();

        const dispose = context.subscriptions.at(-1);

        assert.ok(dispose);

        await dispose.dispose();
    });
});
