import { randomUUID } from "crypto";

export function getWebviewHtml(): string {
    const nonce = randomUUID();

    return /* html */ `<!DOCTYPE html>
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
    * {
        box-sizing: border-box;
    }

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

    input, textarea {
        width: 100%;
    }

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

    .section {
        display: none;
        padding: 12px;
    }

    .section.active {
        display: block;
    }

    .field {
        margin-bottom: 12px;
    }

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

    .actions button {
        flex: 1;
    }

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

    .item button {
        flex-shrink: 0;
    }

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

    .chat-panel {
        display: flex;
        flex-direction: column;
        min-height: 400px;
        height: 65vh;
        max-height: 700px;
    }

    .chat {
        display: flex;
        flex: 1;
        flex-direction: column;
        gap: 16px;
        min-height: 0;
        overflow-y: auto;
        padding: 12px 4px;
    }

    .chat-empty {
        margin: auto;
        padding: 20px;
        color: var(--vscode-descriptionForeground);
        text-align: center;
    }

    .chat-message {
        display: flex;
        flex-direction: column;
        gap: 5px;
        max-width: 90%;
        padding: 10px 12px;
        border-radius: 10px;
        background: var(--vscode-editor-background);
        overflow-wrap: anywhere;
        white-space: pre-wrap;
    }

    .chat-message.user {
        align-self: flex-end;
        background: var(--vscode-textBlockQuote-background);
    }

    .chat-message.agent {
        align-self: flex-start;
    }

    .chat-role {
        font-size: 11px;
        font-weight: 600;
        color: var(--vscode-descriptionForeground);
    }

    .chat-content {
        line-height: 1.5;
    }

    .chat-pending {
        align-self: flex-start;
        padding: 10px 12px;
        color: var(--vscode-descriptionForeground);
        font-size: 12px;
    }

    .chat-composer {
        display: flex;
        align-items: flex-end;
        gap: 8px;
        padding-top: 10px;
        border-top: 1px solid var(--vscode-panel-border);
    }

    .chat-composer textarea {
        flex: 1;
        min-width: 0;
        min-height: 42px;
        max-height: 160px;
        resize: vertical;
        line-height: 1.4;
    }

    .chat-composer button {
        flex-shrink: 0;
        min-height: 42px;
    }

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

    .hidden {
        display: none !important;
    }

    @media (min-width: 600px) {
        .builder-layout {
            display: grid;
            grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr);
            align-items: stretch;
        }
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
        <input
            id="commandSocketPath"
            placeholder="/tmp/sddma.command.sock"
        >
    </div>

    <div class="actions">
        <button id="connect">Connect</button>
        <button id="disconnect">Disconnect</button>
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

            <div class="builder-panel chat-panel">
                <div class="panel-title">AI Builder Chat</div>

                <div id="chatHistory" class="chat">
                    <div class="chat-empty">
                        Open a task to start building its specification.
                    </div>
                </div>

                <div class="chat-composer">
                    <textarea
                        id="userMessage"
                        placeholder="Ask Task Builder..."
                        rows="1"
                    ></textarea>

                    <button id="sendMessage" title="Send message">
                        Send
                    </button>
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

    // Engine is the source of truth for Build state and chat history.
    // The Webview stores only temporary UI selections and input.

    let taskBuildState = null;
    let taskBuildId = "";
    let selectedSection = "";
    let selectedTaskId = "";
    let selectedWorkflowId = "";

    let tasks = [];
    let workflows = [];

    let sendingMessage = false;
    let pendingMessage = "";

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

        if (!version || !Array.isArray(version.messages)) {
            return [];
        }

        return version.messages;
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
        body.className = "chat-content";
        body.textContent = String(content ?? "");

        node.append(heading, body);
        container.appendChild(node);
    }

    function appendChatPending() {
        const container = byId("chatHistory");
        const node = document.createElement("div");

        node.id = "chatPending";
        node.className = "chat-pending";
        node.textContent = "Task Builder is thinking...";

        container.appendChild(node);
    }

    function scrollChatToBottom() {
        const container = byId("chatHistory");
        container.scrollTop = container.scrollHeight;
    }

    function renderChatHistory(item) {
        const container = byId("chatHistory");
        container.replaceChildren();

        if (!item) {
            const empty = document.createElement("div");
            empty.className = "chat-empty";
            empty.textContent =
                "Select an item to view its conversation.";

            container.appendChild(empty);
            return;
        }

        const history = getItemHistory(item);

        if (!history.length) {
            const empty = document.createElement("div");
            empty.className = "chat-empty";
            empty.textContent =
                "No conversation for this item yet. Send a message to the agent.";

            container.appendChild(empty);
            return;
        }

        for (const message of history) {
            if (
                !message
                || typeof message !== "object"
                || typeof message.content !== "string"
            ) {
                continue;
            }

            const role = message.role === "user"
                ? "user"
                : "agent";

            appendChatMessage(role, message.content);
        }

        scrollChatToBottom();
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
            sendingMessage
            || !hasItem
            || !byId("userMessage").value.trim();

        byId("userMessage").disabled = sendingMessage;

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

        if (sendingMessage) {
            sendingMessage = false;
            pendingMessage = "";
        }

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
        const input = byId("userMessage");
        const message = input.value.trim();

        const sectionState =
            taskBuildState?.sections?.[selectedSection];

        if (
            sendingMessage
            || !message
            || !getCurrentItem(sectionState)
        ) {
            return;
        }

        sendingMessage = true;
        pendingMessage = message;

        input.value = "";

        appendChatPending();
        scrollChatToBottom();

        renderControls();

        postBuilderAction("message", { message });
    }

    function handleMessageError(message) {
        if (sendingMessage) {
            sendingMessage = false;

            const input = byId("userMessage");

            if (!input.value.trim()) {
                input.value = pendingMessage;
            }

            pendingMessage = "";

            const pending = byId("chatPending");

            if (pending) {
                pending.remove();
            }

            renderControls();
        }

        showNotification(message);
    }

    document.querySelectorAll(".navigation button").forEach((button) => {
        button.addEventListener("click", () => {
            showSection(button.dataset.section);
        });
    });

    byId("connect").addEventListener("click", () => {
        const commandSocketPath =
            byId("commandSocketPath").value.trim();

        if (!commandSocketPath) {
            showNotification("Command Socket Path is required.");
            return;
        }

        post("connect", { commandSocketPath });
    });

    byId("disconnect").addEventListener("click", () => {
        post("disconnect");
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
        sendingMessage = false;
        pendingMessage = "";

        byId("userMessage").value = "";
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
                handleMessageError(message.message);
                break;

            default:
                break;
        }
    });

    post("ready");
</script>
</body>
</html>`;
}