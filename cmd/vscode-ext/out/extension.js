"use strict";
var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));
var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

// src/main.ts
var main_exports = {};
__export(main_exports, {
  activate: () => activate,
  deactivate: () => deactivate
});
module.exports = __toCommonJS(main_exports);

// src/sddma.ts
var vscode = __toESM(require("vscode"));
var import_crypto2 = require("crypto");

// src/ipc.ts
var net = __toESM(require("net"));
var IPCChannel = class {
  constructor(socketPath) {
    this.socketPath = socketPath;
  }
  socket;
  buffer = "";
  messages = [];
  receivers = [];
  closed = false;
  channelError;
  async connect() {
    if (this.socket && !this.closed) {
      return;
    }
    this.closed = false;
    this.channelError = void 0;
    this.buffer = "";
    this.messages = [];
    const socket = net.createConnection(this.socketPath);
    this.socket = socket;
    socket.on("data", (data) => {
      this.buffer += data.toString("utf-8");
      this.processMessages();
    });
    socket.on("error", (error) => {
      this.fail(error);
    });
    socket.on("close", () => {
      this.closed = true;
      this.rejectReceivers(
        this.channelError ?? new Error("IPC connection closed")
      );
    });
    await new Promise((resolve, reject) => {
      socket.once("connect", resolve);
      socket.once("error", reject);
    });
  }
  async send(message) {
    if (!this.socket || this.closed) {
      throw new Error("IPC channel is not connected");
    }
    const socket = this.socket;
    await new Promise((resolve, reject) => {
      socket.write(
        JSON.stringify(message) + "\n",
        (error) => {
          if (error) {
            reject(error);
          } else {
            resolve();
          }
        }
      );
    });
  }
  async receive() {
    if (this.messages.length > 0) {
      return this.messages.shift();
    }
    if (this.channelError) {
      throw this.channelError;
    }
    if (this.closed) {
      throw new Error("IPC connection closed");
    }
    return new Promise((resolve, reject) => {
      this.receivers.push({ resolve, reject });
    });
  }
  async close() {
    if (!this.socket) {
      return;
    }
    const socket = this.socket;
    this.socket = void 0;
    await new Promise((resolve) => {
      if (socket.destroyed) {
        resolve();
        return;
      }
      socket.end(() => resolve());
    });
  }
  processMessages() {
    let newlineIndex = this.buffer.indexOf("\n");
    while (newlineIndex !== -1) {
      const line = this.buffer.slice(0, newlineIndex);
      this.buffer = this.buffer.slice(newlineIndex + 1);
      if (line.trim()) {
        try {
          this.dispatch(JSON.parse(line));
        } catch {
          this.fail(new Error("Invalid IPC response"));
          return;
        }
      }
      newlineIndex = this.buffer.indexOf("\n");
    }
  }
  dispatch(message) {
    const receiver = this.receivers.shift();
    if (receiver) {
      receiver.resolve(message);
    } else {
      this.messages.push(message);
    }
  }
  fail(error) {
    this.channelError = error;
    this.rejectReceivers(error);
  }
  rejectReceivers(error) {
    for (const receiver of this.receivers) {
      receiver.reject(error);
    }
    this.receivers = [];
  }
};
var IPCClient = class {
  constructor(channel) {
    this.channel = channel;
  }
  async connect() {
    await this.channel.connect();
  }
  async send(request) {
    await this.channel.send(request);
  }
  async receive() {
    return this.channel.receive();
  }
  async close() {
    await this.channel.close();
  }
};

// src/webview.ts
var import_crypto = require("crypto");
function getWebviewHtml() {
  const nonce = (0, import_crypto.randomUUID)();
  return (
    /* html */
    `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta
    http-equiv="Content-Security-Policy"
    content="default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-${nonce}';"
>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SDDMA</title>
<style>
    * { box-sizing: border-box; }

    body {
        margin: 0;
        padding: 0;
        color: var(--vscode-foreground);
        background: var(--vscode-sideBar-background);
        font-family: var(--vscode-font-family);
        font-size: var(--vscode-font-size);
    }

    button, input, textarea {
        color: var(--vscode-input-foreground);
        background: var(--vscode-input-background);
        border: 1px solid var(--vscode-input-border, transparent);
        border-radius: 3px;
        padding: 7px;
        font: inherit;
    }

    button {
        cursor: pointer;
        color: var(--vscode-button-foreground);
        background: var(--vscode-button-background);
        border: 0;
        padding: 7px 10px;
    }

    button:hover {
        background: var(--vscode-button-hoverBackground);
    }

    button:disabled {
        opacity: .5;
        cursor: default;
    }

    input, textarea { width: 100%; }

    textarea {
        min-height: 76px;
        resize: vertical;
    }

    h2 {
        font-size: 1.2em;
        font-weight: 600;
    }

    h3 {
        font-size: 1em;
        margin-top: 16px;
    }

    .navigation {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 3px;
        padding: 6px;
        border-bottom: 1px solid var(--vscode-panel-border);
    }

    .navigation button {
        padding: 7px 2px;
        font-size: 11px;
        color: var(--vscode-foreground);
        background: transparent;
    }

    .navigation button.active {
        color: var(--vscode-button-foreground);
        background: var(--vscode-button-background);
    }

    .section { display: none; padding: 12px; }
    .section.active { display: block; }

    .field { margin-bottom: 12px; }

    .field label {
        display: block;
        margin-bottom: 5px;
    }

    .actions {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin: 10px 0;
    }

    .actions button { flex: 1; }

    .muted {
        color: var(--vscode-descriptionForeground);
    }

    .status {
        padding: 8px;
        margin: 10px 0;
        background: var(--vscode-textBlockQuote-background);
        border-left: 2px solid var(--vscode-textBlockQuote-border);
        overflow-wrap: anywhere;
    }

    .connection {
        display: flex;
        align-items: center;
        gap: 7px;
        margin: 12px 0;
    }

    .indicator {
        width: 9px;
        height: 9px;
        border-radius: 50%;
        background: var(--vscode-descriptionForeground);
    }

    .indicator.connected {
        background: var(--vscode-testing-iconPassed);
    }

    .item {
        display: flex;
        align-items: center;
        gap: 7px;
        padding: 8px;
        margin-bottom: 5px;
        border: 1px solid var(--vscode-panel-border);
        min-width: 0;
    }

    .item.selected {
        border-color: var(--vscode-focusBorder);
        background: var(--vscode-list-activeSelectionBackground);
    }

    .item-name {
        flex: 1;
        overflow-wrap: anywhere;
        min-width: 0;
    }

    .item button { flex-shrink: 0; }

    .builder-layout {
        display: flex;
        flex-direction: column;
        gap: 12px;
    }

    .builder-panel {
        min-width: 0;
        border: 1px solid var(--vscode-panel-border);
        padding: 9px;
    }

    .panel-title {
        font-weight: 600;
        padding-bottom: 8px;
        margin-bottom: 8px;
        border-bottom: 1px solid var(--vscode-panel-border);
    }

    .section-status {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 5px;
        padding: 5px;
        border-bottom: 1px solid var(--vscode-panel-border);
    }

    .section-status button {
        flex: 1;
        text-align: left;
        color: var(--vscode-foreground);
        background: transparent;
    }

    .section-status button.active {
        color: var(--vscode-textLink-foreground);
        font-weight: 600;
    }

    .version {
        color: var(--vscode-descriptionForeground);
        font-size: 11px;
        white-space: nowrap;
    }

    .chat {
        display: flex;
        flex-direction: column;
        gap: 9px;
        max-height: 360px;
        min-height: 120px;
        overflow-y: auto;
        padding: 4px;
    }

    .chat-message {
        padding: 8px;
        border-radius: 4px;
        background: var(--vscode-editor-background);
        overflow-wrap: anywhere;
        white-space: pre-wrap;
    }

    .chat-message.user {
        border-left: 2px solid var(--vscode-textLink-foreground);
    }

    .chat-message.agent {
        border-left: 2px solid var(--vscode-charts-purple);
    }

    .chat-role {
        font-size: 11px;
        font-weight: 600;
        margin-bottom: 5px;
        color: var(--vscode-descriptionForeground);
    }

    .chat-input {
        display: flex;
        gap: 5px;
        align-items: flex-end;
    }

    .chat-input textarea {
        flex: 1;
        min-width: 0;
        min-height: 45px;
        max-height: 180px;
        resize: vertical;
    }

    .chat-input button { min-height: 40px; }

    .logs, .preview {
        max-height: 240px;
        overflow: auto;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        padding: 8px;
        background: var(--vscode-textCodeBlock-background);
        font-family: var(--vscode-editor-font-family);
        font-size: 11px;
    }

    .hidden { display: none !important; }

    @media (min-width: 600px) {
        .builder-layout {
            display: grid;
            grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr);
            align-items: start;
        }

        .chat { max-height: 480px; }
    }
</style>
</head>
<body>

<nav class="navigation">
    <button data-section="settings" class="active">Settings</button>
    <button data-section="tasks">Tasks</button>
    <button data-section="workflows">Workflows</button>
    <button data-section="build">Build</button>
</nav>

<section id="settings" class="section active">
    <h2>Settings</h2>

    <div class="field">
        <label for="commandSocketPath">Command Socket Path</label>
        <input id="commandSocketPath" placeholder="/tmp/sddma.command.sock">
    </div>

    <div class="actions">
        <button id="saveSettings">Save settings</button>
        <button id="connect">Connect</button>
    </div>

    <div class="connection">
        <span id="connectionIndicator" class="indicator"></span>
        <span id="connectionStatus">Disconnected</span>
    </div>
</section>

<section id="tasks" class="section">
    <h2>Tasks</h2>

    <div class="actions">
        <button id="refreshTasks">Refresh</button>
    </div>

    <div id="tasksList" class="muted">No tasks found.</div>

    <div id="taskDetails" class="hidden">
        <h3 id="selectedTaskName"></h3>
        <button id="runTask">Run Task</button>
    </div>
</section>

<section id="workflows" class="section">
    <h2>Workflows</h2>

    <div class="actions">
        <button id="refreshWorkflows">Refresh</button>
    </div>

    <div id="workflowsList" class="muted">No workflows found.</div>

    <div id="workflowDetails" class="hidden">
        <h3 id="selectedWorkflowName"></h3>
        <button id="runWorkflow">Run Workflow</button>
    </div>
</section>

<section id="build" class="section">
    <h2>Build</h2>

    <div class="field">
        <label for="taskId">Task ID</label>
        <input id="taskId" placeholder="004_checkout_service">
    </div>

    <div class="actions">
        <button id="openBuild">Open Task</button>
    </div>

    <div id="builderContent" class="hidden">
        <div class="builder-layout">

            <div class="builder-panel">
                <div class="panel-title">Specification</div>

                <div id="sectionStatuses"></div>

                <h3>Items</h3>
                <div id="itemsList"></div>

                <div class="actions">
                    <button id="addItem">Add item</button>
                    <button id="approveItem">Approve item</button>
                    <button id="approveSection">Approve section</button>
                </div>
            </div>

            <div class="builder-panel">
                <div class="panel-title">AI Builder Chat</div>

                <div id="chatHistory" class="chat">
                    <div class="muted">
                        Open a task to start building its specification.
                    </div>
                </div>

                <div class="field">
                    <div class="chat-input">
                        <textarea
                            id="userMessage"
                            placeholder="Describe what you want to create or change..."
                        ></textarea>
                        <button id="sendMessage">Send</button>
                    </div>
                </div>
            </div>

        </div>

        <h3>Specification Actions</h3>

        <div class="actions">
            <button id="previewTask">Preview</button>
            <button id="buildTask">Build</button>
            <button id="saveTask">Save</button>
        </div>

        <div id="previewContainer" class="hidden">
            <h3>Task Preview</h3>
            <div id="previewContent" class="preview"></div>
        </div>

        <div id="builderResult" class="status hidden"></div>
    </div>
</section>

<h3>SDDMA Output</h3>
<div id="logs" class="logs"></div>
<div id="notification" class="status hidden"></div>

<script nonce="${nonce}">
    const vscode = acquireVsCodeApi();

    // Engine is the source of truth for Build state.
    // The Webview stores only temporary UI selections and input.

    let taskBuildState = null;
    let taskBuildId = "";
    let selectedSection = "";
    let selectedTaskId = "";
    let selectedWorkflowId = "";

    let tasks = [];
    let workflows = [];

    const byId = (id) => document.getElementById(id);

    function post(type, data = {}) {
        vscode.postMessage({ type, ...data });
    }

    function showNotification(message) {
        const node = byId("notification");
        node.textContent = String(message ?? "");
        node.classList.remove("hidden");
    }

    function showResult(message) {
        const node = byId("builderResult");
        node.textContent = String(message ?? "");
        node.classList.remove("hidden");
    }

    function showSection(name) {
        document.querySelectorAll(".section").forEach((section) => {
            section.classList.toggle("active", section.id === name);
        });

        document.querySelectorAll(".navigation button").forEach((button) => {
            button.classList.toggle(
                "active",
                button.dataset.section === name,
            );
        });
    }

    function setConnectionStatus(connected) {
        byId("connectionIndicator").classList.toggle(
            "connected",
            connected,
        );

        byId("connectionStatus").textContent = connected
            ? "Connected to SDDMA Engine"
            : "Disconnected";
    }

    function renderWorkspaceItems(target, items, selectedId, onSelect) {
        target.replaceChildren();

        if (!items.length) {
            const empty = document.createElement("p");
            empty.className = "muted";
            empty.textContent = "No items found.";
            target.appendChild(empty);
            return;
        }

        for (const item of items) {
            const row = document.createElement("div");
            row.className = "item";
            row.classList.toggle("selected", item.id === selectedId);

            const name = document.createElement("span");
            name.className = "item-name";
            name.textContent = item.name;

            const select = document.createElement("button");
            select.textContent = "Select";
            select.addEventListener("click", () => onSelect(item.id));

            row.append(name, select);
            target.appendChild(row);
        }
    }

    function renderLists() {
        renderWorkspaceItems(
            byId("tasksList"),
            tasks,
            selectedTaskId,
            selectTask,
        );

        renderWorkspaceItems(
            byId("workflowsList"),
            workflows,
            selectedWorkflowId,
            selectWorkflow,
        );
    }

    function selectTask(taskId) {
        selectedTaskId = taskId;

        byId("taskDetails").classList.remove("hidden");
        byId("selectedTaskName").textContent = taskId;

        renderLists();
    }

    function selectWorkflow(workflowId) {
        selectedWorkflowId = workflowId;

        byId("workflowDetails").classList.remove("hidden");
        byId("selectedWorkflowName").textContent = workflowId;

        renderLists();
    }

    function getCurrentItem(sectionState) {
        if (!sectionState || !Array.isArray(sectionState.items)) {
            return undefined;
        }

        return sectionState.items.find(
            (item) => item.id === sectionState.current_item_id,
        );
    }

    function getCurrentVersion(item) {
        if (!item || !Array.isArray(item.versions)) {
            return undefined;
        }

        return item.versions.find(
            (version) => Number(version.version) === item.current_version,
        );
    }

    function getItemHistory(item) {
        const version = getCurrentVersion(item);

        if (!version) {
            return [];
        }

        const history =
            version.messages
            ?? version.history
            ?? version.conversation;

        return Array.isArray(history) ? history : [];
    }

    function appendChatMessage(role, content) {
        const container = byId("chatHistory");
        const node = document.createElement("div");

        node.className = "chat-message " + role;

        const heading = document.createElement("div");
        heading.className = "chat-role";
        heading.textContent = role === "user"
            ? "YOU"
            : "TASK BUILDER AGENT";

        const body = document.createElement("div");
        body.textContent = String(content ?? "");

        node.append(heading, body);
        container.appendChild(node);
    }

    function renderChatHistory(item) {
        const container = byId("chatHistory");
        container.replaceChildren();

        if (!item) {
            const empty = document.createElement("div");
            empty.className = "muted";
            empty.textContent =
                "Select an item to view its conversation.";

            container.appendChild(empty);
            return;
        }

        const history = getItemHistory(item);

        if (!history.length) {
            const empty = document.createElement("div");
            empty.className = "muted";
            empty.textContent =
                "No conversation for this item yet. Send a message to the agent.";

            container.appendChild(empty);
            return;
        }

        for (const message of history) {
            if (!message || typeof message !== "object") {
                continue;
            }

            const role = String(
                message.role
                    ?? message.actor
                    ?? message.type
                    ?? "agent",
            ).toLowerCase();

            const content = String(
                message.content
                    ?? message.message
                    ?? message.text
                    ?? "",
            );

            appendChatMessage(
                role.includes("user") ? "user" : "agent",
                content,
            );
        }

        container.scrollTop = container.scrollHeight;
    }

    function renderSectionStatuses(state) {
        const container = byId("sectionStatuses");
        container.replaceChildren();

        const sections = Object.entries(state.sections ?? {});

        for (const [name, sectionState] of sections) {
            const row = document.createElement("div");
            row.className = "section-status";

            const button = document.createElement("button");
            button.textContent = name;
            button.classList.toggle("active", selectedSection === name);

            button.addEventListener("click", () => {
                selectedSection = name;
                renderTaskBuild(taskBuildState);
            });

            const status = document.createElement("span");
            status.className = "version";
            status.textContent = sectionState.approved
                ? "Approved"
                : "Pending";

            row.append(button, status);
            container.appendChild(row);
        }
    }

    function renderTaskItems(sectionState) {
        const container = byId("itemsList");
        container.replaceChildren();

        const items = Array.isArray(sectionState?.items)
            ? sectionState.items
            : [];

        if (!items.length) {
            const empty = document.createElement("p");
            empty.className = "muted";
            empty.textContent = "No items in this section yet.";

            container.appendChild(empty);
            return;
        }

        for (const item of items) {
            const row = document.createElement("div");
            row.className = "item";

            row.classList.toggle(
                "selected",
                sectionState.current_item_id === item.id,
            );

            const name = document.createElement("span");
            name.className = "item-name";
            name.textContent = item.id;

            const version = document.createElement("span");
            version.className = "version";
            version.textContent = "v" + item.current_version;

            const select = document.createElement("button");
            select.textContent = "Select";

            select.addEventListener("click", () => {
                postBuilderAction("select_item", {
                    item_id: item.id,
                });
            });

            row.append(name, version, select);
            container.appendChild(row);
        }
    }

    function renderControls() {
        const sectionState = taskBuildState?.sections?.[selectedSection];
        const item = getCurrentItem(sectionState);

        const hasSection = Boolean(sectionState);
        const hasItem = Boolean(item);

        byId("addItem").disabled = !hasSection;
        byId("approveItem").disabled = !hasItem;

        byId("approveSection").disabled =
            !hasSection || Boolean(sectionState?.approved);

        byId("sendMessage").disabled =
            !hasItem || !byId("userMessage").value.trim();

        byId("buildTask").disabled = !taskBuildId;
        byId("previewTask").disabled = !taskBuildId;
        byId("saveTask").disabled = !taskBuildId;
    }

    function renderTaskBuild(state) {
        if (!state || typeof state !== "object") {
            return;
        }

        taskBuildState = state;
        taskBuildId = String(state.task_id ?? taskBuildId);

        byId("taskId").value = taskBuildId;
        byId("builderContent").classList.remove("hidden");

        const names = Object.keys(state.sections ?? {});

        if (!names.includes(selectedSection)) {
            selectedSection = names[0] ?? "";
        }

        renderSectionStatuses(state);

        const sectionState = state.sections?.[selectedSection];

        renderTaskItems(sectionState);
        renderChatHistory(getCurrentItem(sectionState));
        renderControls();
    }

    function postBuilderAction(action, extra = {}) {
        if (!taskBuildId) {
            return;
        }

        post("builderAction", {
            task_id: taskBuildId,
            action,
            ...(
                action === "add_item"
                || action === "message"
                || action === "approve_section"
                    ? { section: selectedSection }
                    : {}
            ),
            ...extra,
        });
    }

    function sendUserMessage() {
        const message = byId("userMessage").value.trim();

        const sectionState =
            taskBuildState?.sections?.[selectedSection];

        if (!message || !getCurrentItem(sectionState)) {
            return;
        }

        byId("userMessage").value = "";
        renderControls();

        postBuilderAction("message", { message });
    }

    document.querySelectorAll(".navigation button").forEach((button) => {
        button.addEventListener("click", () => {
            showSection(button.dataset.section);
        });
    });

    byId("saveSettings").addEventListener("click", () => {
        post("saveSettings", {
            commandSocketPath: byId("commandSocketPath").value,
        });
    });

    byId("connect").addEventListener("click", () => {
        post("connect");
    });

    byId("refreshTasks").addEventListener("click", () => {
        post("refresh");
    });

    byId("refreshWorkflows").addEventListener("click", () => {
        post("refresh");
    });

    byId("runTask").addEventListener("click", () => {
        if (selectedTaskId) {
            post("runTask", { taskId: selectedTaskId });
        }
    });

    byId("runWorkflow").addEventListener("click", () => {
        if (selectedWorkflowId) {
            post("runWorkflow", { workflowId: selectedWorkflowId });
        }
    });

    byId("openBuild").addEventListener("click", () => {
        const taskId = byId("taskId").value.trim();

        if (!taskId) {
            showNotification("Task ID is required.");
            return;
        }

        taskBuildId = taskId;
        selectedSection = "";
        taskBuildState = null;

        byId("builderContent").classList.add("hidden");
        byId("builderResult").classList.add("hidden");
        byId("previewContainer").classList.add("hidden");

        postBuilderAction("get_state");
    });

    byId("addItem").addEventListener("click", () => {
        postBuilderAction("add_item");
    });

    byId("approveItem").addEventListener("click", () => {
        const item = getCurrentItem(
            taskBuildState?.sections?.[selectedSection],
        );

        if (item) {
            postBuilderAction("approve_item", {
                item_id: item.id,
            });
        }
    });

    byId("approveSection").addEventListener("click", () => {
        postBuilderAction("approve_section");
    });

    byId("sendMessage").addEventListener("click", sendUserMessage);

    byId("userMessage").addEventListener("input", renderControls);

    byId("userMessage").addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendUserMessage();
        }
    });

    byId("previewTask").addEventListener("click", () => {
        postBuilderAction("preview");
    });

    byId("buildTask").addEventListener("click", () => {
        postBuilderAction("build");
    });

    byId("saveTask").addEventListener("click", () => {
        postBuilderAction("save");
    });

    window.addEventListener("message", (event) => {
        const message = event.data;

        if (!message || typeof message !== "object") {
            return;
        }

        switch (message.type) {
            case "data":
                tasks = Array.isArray(message.tasks) ? message.tasks : [];
                workflows = Array.isArray(message.workflows)
                    ? message.workflows
                    : [];

                byId("commandSocketPath").value =
                    message.settings?.commandSocketPath ?? "";

                setConnectionStatus(Boolean(message.connected));
                renderLists();
                break;

            case "connection":
                setConnectionStatus(Boolean(message.connected));
                break;

            case "taskBuildState":
                renderTaskBuild(message.state);
                break;

            case "previewResult": {
                const data = message.data;

                byId("previewContent").textContent =
                    typeof data?.content === "string"
                        ? data.content
                        : typeof data === "string"
                            ? data
                            : JSON.stringify(data, null, 2);

                byId("previewContainer").classList.remove("hidden");
                break;
            }

            case "buildResult":
                showResult(
                    typeof message.data?.content === "string"
                        ? message.data.content
                        : JSON.stringify(message.data, null, 2),
                );
                break;

            case "builderResult": {
                const data = message.data;

                const content = typeof data === "string"
                    ? data
                    : typeof data?.content === "string"
                        ? data.content
                        : JSON.stringify(data, null, 2);

                if (message.action !== "message") {
                    showResult(content);
                }

                break;
            }

            case "executionStarted":
                showNotification(
                    String(message.kind) + " "
                    + String(message.id) + " started.",
                );
                break;

            case "executionFinished":
                showNotification(
                    message.error
                        ? String(message.kind) + " "
                            + String(message.id) + " failed: "
                            + String(message.error)
                        : String(message.kind) + " "
                            + String(message.id) + " finished.",
                );
                break;

            case "executionCancelRequested":
                showNotification(
                    String(message.kind) + " cancellation requested.",
                );
                break;

            case "log": {
                const logs = byId("logs");
                logs.textContent += String(message.message ?? "") + "\\n";
                logs.scrollTop = logs.scrollHeight;
                break;
            }

            case "error":
                showNotification(message.message);
                break;

            default:
                break;
        }
    });

    post("ready");
</script>
</body>
</html>`
  );
}

// src/types.ts
var Actors = {
  TASK: "task",
  WORKFLOW: "workflow",
  BUILDER: "builder"
};
var Actions = {
  LIST: "list",
  RUN: "run",
  CANCEL: "cancel",
  GET_STATE: "get_state",
  ADD_ITEM: "add_item",
  MESSAGE: "message",
  SELECT_ITEM: "select_item",
  APPROVE_ITEM: "approve_item",
  APPROVE_SECTION: "approve_section",
  BUILD: "build",
  PREVIEW: "preview",
  SAVE: "save"
};
var ResponseTypes = {
  LOG: "LOG",
  ERROR: "ERROR",
  RESULT: "RESULT"
};

// src/sddma.ts
var SDDMAExtension = class {
  constructor(context) {
    this.context = context;
    this.output = vscode.window.createOutputChannel("SDDMA");
    this.context.subscriptions.push(this.output);
  }
  view;
  connected = false;
  output;
  clients = /* @__PURE__ */ new Set();
  register() {
    this.context.subscriptions.push(
      vscode.window.registerWebviewViewProvider(
        "sddma.sidebar",
        this,
        {
          webviewOptions: {
            retainContextWhenHidden: true
          }
        }
      )
    );
    this.context.subscriptions.push(
      vscode.commands.registerCommand(
        "sddma.refresh",
        () => this.refresh()
      )
    );
    this.context.subscriptions.push(
      vscode.commands.registerCommand(
        "sddma.configureConnection",
        () => this.configureConnection()
      )
    );
    this.context.subscriptions.push({
      dispose: () => {
        void this.dispose();
      }
    });
  }
  async resolveWebviewView(view) {
    this.view = view;
    view.webview.options = {
      enableScripts: true
    };
    view.webview.html = getWebviewHtml();
    view.webview.onDidReceiveMessage(
      (message) => {
        void this.handleMessage(message);
      },
      void 0,
      this.context.subscriptions
    );
    await this.refresh();
  }
  async dispose() {
    for (const client of this.clients) {
      await client.close().catch(() => void 0);
    }
    this.clients.clear();
    this.connected = false;
  }
  // ---------------------------------------------------------------------
  // Configuration
  // ---------------------------------------------------------------------
  getWorkspaceRoot() {
    const workspace2 = vscode.workspace.workspaceFolders?.[0];
    if (!workspace2) {
      throw new Error("Open a workspace before using SDDMA.");
    }
    return workspace2.uri.fsPath;
  }
  getConfiguration() {
    return vscode.workspace.getConfiguration("sddma");
  }
  getSocketPath() {
    const socketPath = this.getConfiguration().get("commandSocketPath", "").trim();
    if (!socketPath) {
      throw new Error(
        "Configure the Command Socket Path in SDDMA Settings."
      );
    }
    return socketPath;
  }
  async configureConnection() {
    const configuration = this.getConfiguration();
    const socketPath = await vscode.window.showInputBox({
      title: "SDDMA Engine Socket",
      prompt: "Path to the Unix Domain Socket",
      value: configuration.get("commandSocketPath", ""),
      ignoreFocusOut: true
    });
    if (socketPath === void 0) {
      return;
    }
    await this.saveSettings(socketPath);
  }
  async saveSettings(socketPath) {
    const normalizedPath = socketPath.trim();
    if (!normalizedPath) {
      throw new Error("Socket path is required.");
    }
    await this.getConfiguration().update(
      "commandSocketPath",
      normalizedPath,
      vscode.ConfigurationTarget.Workspace
    );
    this.connected = false;
    this.postMessage({
      type: "connection",
      connected: false
    });
    await this.refresh();
    vscode.window.showInformationMessage("SDDMA settings saved.");
  }
  // ---------------------------------------------------------------------
  // IPC
  // ---------------------------------------------------------------------
  createClient() {
    return new IPCClient(
      new IPCChannel(this.getSocketPath())
    );
  }
  async connect() {
    const client = this.createClient();
    try {
      await client.connect();
      this.connected = true;
      this.postMessage({
        type: "connection",
        connected: true
      });
      vscode.window.showInformationMessage(
        "Connected to SDDMA Engine."
      );
    } catch (error) {
      this.connected = false;
      this.postMessage({
        type: "connection",
        connected: false
      });
      throw error;
    } finally {
      await client.close().catch(() => void 0);
    }
  }
  async disconnect() {
    this.connected = false;
    this.postMessage({
      type: "connection",
      connected: false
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
          connected: true
        });
        const request = {
          actor,
          action,
          args
        };
        await client.send(request);
      } catch (error) {
        this.connected = false;
        this.postMessage({
          type: "connection",
          connected: false
        });
        throw error;
      }
      while (true) {
        let response;
        try {
          response = await client.receive();
        } catch (error) {
          this.connected = false;
          this.postMessage({
            type: "connection",
            connected: false
          });
          throw error;
        }
        switch (response.type) {
          case ResponseTypes.LOG: {
            const data = response.data;
            const message = String(data?.message ?? "");
            this.output.appendLine(message);
            onLog?.(message);
            this.postMessage({
              type: "log",
              message
            });
            break;
          }
          case ResponseTypes.ERROR:
            throw new Error(
              response.error ?? "SDDMA Engine operation failed."
            );
          case ResponseTypes.RESULT:
            return response.data;
          default:
            throw new Error(
              "Unknown IPC response type: " + response.type
            );
        }
      }
    } finally {
      this.clients.delete(client);
      await client.close().catch(() => void 0);
    }
  }
  workspaceArguments(args = {}) {
    return {
      root: this.getWorkspaceRoot(),
      ...args
    };
  }
  // ---------------------------------------------------------------------
  // Tasks and Workflows
  // ---------------------------------------------------------------------
  createExecutionOutput(kind, id) {
    const channel = vscode.window.createOutputChannel(
      "SDDMA " + kind + ": " + id
    );
    this.context.subscriptions.push(channel);
    channel.show(true);
    channel.appendLine("[SDDMA] " + kind + " " + id + " started.");
    return channel;
  }
  async getItems(actor) {
    const data = await this.request(
      actor,
      Actions.LIST,
      this.workspaceArguments()
    );
    let items = [];
    if (Array.isArray(data)) {
      items = data;
    } else if (data && typeof data === "object") {
      const result = data;
      if (Array.isArray(result.items)) {
        items = result.items;
      } else if (Array.isArray(result.tasks)) {
        items = result.tasks;
      } else if (Array.isArray(result.workflows)) {
        items = result.workflows;
      }
    }
    return items.map((item) => {
      if (typeof item === "string") {
        return {
          id: item,
          name: item
        };
      }
      if (!item || typeof item !== "object") {
        return void 0;
      }
      const value = item;
      const id = String(
        value.id ?? value.task_id ?? value.workflow_id ?? ""
      );
      if (!id) {
        return void 0;
      }
      return {
        id,
        name: String(value.name ?? id)
      };
    }).filter(
      (item) => item !== void 0
    );
  }
  async getTasks() {
    return this.getItems(Actors.TASK);
  }
  async getWorkflows() {
    return this.getItems(Actors.WORKFLOW);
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
          commandSocketPath: this.getConfiguration().get("commandSocketPath", "")
        },
        connected: this.connected
      });
    } catch (error) {
      this.showError(error);
    }
  }
  async runTask(taskId) {
    await this.runExecution(
      "Task",
      Actors.TASK,
      taskId,
      "task_id"
    );
  }
  async runWorkflow(workflowId) {
    await this.runExecution(
      "Workflow",
      Actors.WORKFLOW,
      workflowId,
      "workflow_id"
    );
  }
  async runExecution(kind, actor, targetId, argumentName) {
    const id = targetId.trim();
    if (!id) {
      throw new Error(kind + " ID is required.");
    }
    const operationId = (0, import_crypto2.randomUUID)();
    const channel = this.createExecutionOutput(kind, id);
    this.postMessage({
      type: "executionStarted",
      kind,
      id,
      operationId
    });
    try {
      const result = await this.request(
        actor,
        Actions.RUN,
        this.workspaceArguments({
          [argumentName]: id
        }),
        (message) => channel.appendLine(message)
      );
      channel.appendLine("");
      channel.appendLine(kind + " completed.");
      channel.appendLine(JSON.stringify(result, null, 2));
      this.postMessage({
        type: "executionFinished",
        kind,
        id,
        operationId,
        result
      });
    } catch (error) {
      const message = this.errorMessage(error);
      channel.appendLine("[ERROR] " + message);
      this.postMessage({
        type: "executionFinished",
        kind,
        id,
        operationId,
        error: message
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
    const result = await this.request(
      expectedKind === "Task" ? Actors.TASK : Actors.WORKFLOW,
      Actions.CANCEL,
      this.workspaceArguments({
        execution_id: id
      })
    );
    this.postMessage({
      type: "executionCancelRequested",
      kind: expectedKind,
      executionId: id,
      result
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
    const state = await this.request(
      Actors.BUILDER,
      Actions.GET_STATE,
      this.workspaceArguments({
        task_id: id
      })
    );
    if (!state || typeof state !== "object") {
      throw new Error(
        "Engine returned an invalid task build state."
      );
    }
    this.postMessage({
      type: "taskBuildState",
      state
    });
  }
  async buildTask(taskId, action, args = {}) {
    const id = taskId.trim();
    if (!id) {
      throw new Error("Task ID is required.");
    }
    const result = await this.request(
      Actors.BUILDER,
      action,
      this.workspaceArguments({
        task_id: id,
        ...args
      })
    );
    this.postMessage({
      type: "builderResult",
      action,
      data: result
    });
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
          data: result
        });
        return;
      case Actions.BUILD:
        this.postMessage({
          type: "buildResult",
          data: result
        });
        return;
      case Actions.SAVE:
        vscode.window.showInformationMessage(
          "Task " + id + " saved."
        );
        await this.getTaskBuildState(id);
        return;
      default:
        throw new Error(
          "Unsupported builder action: " + action
        );
    }
  }
  async handleBuilderAction(message) {
    const taskId = String(message.taskId ?? "");
    const action = String(message.action ?? "");
    const section = String(message.section ?? "");
    const itemId = String(
      message.itemId ?? message.item_id ?? ""
    );
    const args = {};
    if (section) {
      args.section = section;
    }
    switch (action) {
      case Actions.MESSAGE: {
        const text = String(message.message ?? "").trim();
        if (!text) {
          throw new Error("Builder message cannot be empty.");
        }
        await this.buildTask(taskId, action, {
          ...args,
          message: text
        });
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
          item_id: itemId
        });
        return;
      case Actions.PREVIEW:
      case Actions.BUILD:
      case Actions.SAVE:
        await this.buildTask(taskId, action);
        return;
      default:
        throw new Error(
          "Unsupported builder action: " + action
        );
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
          await this.saveSettings(
            String(message.commandSocketPath ?? "")
          );
          return;
        case "runTask":
          await this.runTask(
            String(message.taskId ?? "")
          );
          return;
        case "cancelTask":
          await this.cancelTask(
            String(
              message.executionId ?? message.operationId ?? ""
            )
          );
          return;
        case "runWorkflow":
          await this.runWorkflow(
            String(message.workflowId ?? "")
          );
          return;
        case "cancelWorkflow":
          await this.cancelWorkflow(
            String(
              message.executionId ?? message.operationId ?? ""
            )
          );
          return;
        case "openTaskBuilder":
          await this.getTaskBuildState(
            String(message.taskId ?? "")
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
  errorMessage(error) {
    return error instanceof Error ? error.message : String(error);
  }
  showError(error) {
    const message = this.errorMessage(error);
    this.output.appendLine("[ERROR] " + message);
    this.postMessage({
      type: "error",
      message
    });
    void vscode.window.showErrorMessage(message);
  }
  postMessage(message) {
    void this.view?.webview.postMessage(message);
  }
};

// src/main.ts
function activate(context) {
  const extension = new SDDMAExtension(context);
  extension.register();
}
function deactivate() {
}
// Annotate the CommonJS export names for ESM import in node:
0 && (module.exports = {
  activate,
  deactivate
});
//# sourceMappingURL=extension.js.map
