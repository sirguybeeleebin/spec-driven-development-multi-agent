"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
const strict_1 = __importDefault(require("node:assert/strict"));
const node_test_1 = require("node:test");
const webview_1 = require("./webview");
(0, node_test_1.test)("generates a valid HTML document", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.ok(html.startsWith("<!DOCTYPE html>"));
    strict_1.default.ok(html.includes('<html lang="en">'));
    strict_1.default.ok(html.includes("</html>"));
    strict_1.default.ok(html.includes("</body>"));
});
(0, node_test_1.test)("generates a unique nonce for the script", () => {
    const firstHtml = (0, webview_1.getWebviewHtml)();
    const secondHtml = (0, webview_1.getWebviewHtml)();
    const extractNonce = (html) => {
        const match = html.match(/script-src 'nonce-([^']+)'/);
        strict_1.default.ok(match, "CSP script nonce must exist");
        return match[1];
    };
    const firstNonce = extractNonce(firstHtml);
    const secondNonce = extractNonce(secondHtml);
    strict_1.default.ok(firstNonce.length > 0);
    strict_1.default.ok(secondNonce.length > 0);
    strict_1.default.notEqual(firstNonce, secondNonce);
});
(0, node_test_1.test)("uses the nonce in the inline script", () => {
    const html = (0, webview_1.getWebviewHtml)();
    const match = html.match(/script-src 'nonce-([^']+)'/);
    strict_1.default.ok(match, "CSP nonce must exist");
    const nonce = match[1];
    strict_1.default.ok(html.includes(`<script nonce="${nonce}">`), "Inline script must use the CSP nonce");
});
(0, node_test_1.test)("defines a restrictive Content Security Policy", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.match(html, /default-src 'none';/);
    strict_1.default.match(html, /style-src 'unsafe-inline';/);
    strict_1.default.match(html, /script-src 'nonce-[^']+';/);
});
(0, node_test_1.test)("contains the expected page metadata", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.ok(html.includes('<meta charset="UTF-8">'));
    strict_1.default.ok(html.includes('<meta name="viewport" content="width=device-width, initial-scale=1.0">'));
    strict_1.default.ok(html.includes("<title>SDDMA</title>"));
});
(0, node_test_1.test)("contains all main navigation sections", () => {
    const html = (0, webview_1.getWebviewHtml)();
    for (const section of [
        "settings",
        "tasks",
        "workflows",
        "build",
    ]) {
        strict_1.default.ok(html.includes(`data-section="${section}"`), `Navigation must contain ${section}`);
        strict_1.default.ok(html.includes(`id="${section}"`), `Page must contain ${section} section`);
    }
});
(0, node_test_1.test)("contains settings controls", () => {
    const html = (0, webview_1.getWebviewHtml)();
    for (const id of [
        "commandSocketPath",
        "saveSettings",
        "connect",
        "connectionIndicator",
        "connectionStatus",
    ]) {
        strict_1.default.ok(html.includes(`id="${id}"`), `Settings control ${id} must exist`);
    }
});
(0, node_test_1.test)("contains task controls", () => {
    const html = (0, webview_1.getWebviewHtml)();
    for (const id of [
        "refreshTasks",
        "tasksList",
        "taskDetails",
        "selectedTaskName",
        "runTask",
    ]) {
        strict_1.default.ok(html.includes(`id="${id}"`), `Task control ${id} must exist`);
    }
});
(0, node_test_1.test)("contains workflow controls", () => {
    const html = (0, webview_1.getWebviewHtml)();
    for (const id of [
        "refreshWorkflows",
        "workflowsList",
        "workflowDetails",
        "selectedWorkflowName",
        "runWorkflow",
    ]) {
        strict_1.default.ok(html.includes(`id="${id}"`), `Workflow control ${id} must exist`);
    }
});
(0, node_test_1.test)("contains all Task Builder controls", () => {
    const html = (0, webview_1.getWebviewHtml)();
    for (const id of [
        "taskId",
        "openBuild",
        "builderContent",
        "sectionStatuses",
        "itemsList",
        "addItem",
        "approveItem",
        "approveSection",
        "chatHistory",
        "userMessage",
        "sendMessage",
        "previewTask",
        "buildTask",
        "saveTask",
        "previewContainer",
        "previewContent",
        "builderResult",
    ]) {
        strict_1.default.ok(html.includes(`id="${id}"`), `Task Builder control ${id} must exist`);
    }
});
(0, node_test_1.test)("contains output and notification areas", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.ok(html.includes('id="logs"'));
    strict_1.default.ok(html.includes('id="notification"'));
});
(0, node_test_1.test)("initializes the VS Code API", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.ok(html.includes("const vscode = acquireVsCodeApi();"));
});
(0, node_test_1.test)("registers the ready message", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.ok(html.includes('post("ready")'));
});
(0, node_test_1.test)("uses the current Builder action contract", () => {
    const html = (0, webview_1.getWebviewHtml)();
    for (const action of [
        "get_state",
        "add_item",
        "message",
        "select_item",
        "approve_item",
        "approve_section",
        "preview",
        "build",
        "save",
    ]) {
        strict_1.default.ok(html.includes(`"${action}"`)
            || html.includes(`'${action}'`), `Builder action ${action} must be supported`);
    }
});
(0, node_test_1.test)("uses snake_case for Builder IPC payload fields", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.ok(html.includes("task_id: taskBuildId"), "Builder actions must send task_id");
    strict_1.default.ok(html.includes("item_id: item.id"), "Item actions must send item_id");
});
(0, node_test_1.test)("does not store Builder state outside the Webview", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.ok(html.includes("// Engine is the source of truth for Build state."));
    strict_1.default.ok(html.includes("let taskBuildState = null;"));
});
(0, node_test_1.test)("handles messages from the extension", () => {
    const html = (0, webview_1.getWebviewHtml)();
    for (const messageType of [
        "data",
        "connection",
        "taskBuildState",
        "previewResult",
        "buildResult",
        "builderResult",
        "executionStarted",
        "executionFinished",
        "executionCancelRequested",
        "log",
        "error",
    ]) {
        strict_1.default.ok(html.includes(`case "${messageType}"`), `Webview must handle ${messageType} messages`);
    }
});
(0, node_test_1.test)("uses textContent for dynamically rendered content", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.ok(html.includes("node.textContent"));
    strict_1.default.ok(html.includes("body.textContent"));
    strict_1.default.ok(html.includes("name.textContent"));
    strict_1.default.ok(html.includes("logs.textContent"));
});
(0, node_test_1.test)("contains responsive Builder layout styles", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.ok(html.includes(".builder-layout"));
    strict_1.default.ok(html.includes("@media (min-width: 600px)"));
    strict_1.default.ok(html.includes("grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr)"));
});
(0, node_test_1.test)("does not reference external scripts or stylesheets", () => {
    const html = (0, webview_1.getWebviewHtml)();
    strict_1.default.doesNotMatch(html, /<script[^>]+src=/i);
    strict_1.default.doesNotMatch(html, /<link[^>]+stylesheet/i);
});
//# sourceMappingURL=webview.test.js.map