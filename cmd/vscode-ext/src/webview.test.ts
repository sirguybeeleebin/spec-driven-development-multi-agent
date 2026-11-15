
import assert from "node:assert/strict";
import { test } from "node:test";

import { getWebviewHtml } from "./webview";

test("generates a valid HTML document", () => {
    const html = getWebviewHtml();

    assert.ok(html.startsWith("<!DOCTYPE html>"));
    assert.ok(html.includes('<html lang="en">'));
    assert.ok(html.includes("</html>"));
    assert.ok(html.includes("</body>"));
});

test("generates a unique nonce for the script", () => {
    const firstHtml = getWebviewHtml();
    const secondHtml = getWebviewHtml();

    const extractNonce = (html: string): string => {
        const match = html.match(/script-src 'nonce-([^']+)'/);

        assert.ok(match, "CSP script nonce must exist");

        return match[1];
    };

    const firstNonce = extractNonce(firstHtml);
    const secondNonce = extractNonce(secondHtml);

    assert.ok(firstNonce.length > 0);
    assert.ok(secondNonce.length > 0);
    assert.notEqual(firstNonce, secondNonce);
});

test("uses the nonce in the inline script", () => {
    const html = getWebviewHtml();
    const match = html.match(/script-src 'nonce-([^']+)'/);

    assert.ok(match, "CSP nonce must exist");

    const nonce = match[1];

    assert.ok(
        html.includes(`<script nonce="${nonce}">`),
        "Inline script must use the CSP nonce",
    );
});

test("defines a restrictive Content Security Policy", () => {
    const html = getWebviewHtml();

    assert.match(html, /default-src 'none';/);
    assert.match(html, /style-src 'unsafe-inline';/);
    assert.match(html, /script-src 'nonce-[^']+';/);
});

test("contains the expected page metadata", () => {
    const html = getWebviewHtml();

    assert.ok(html.includes('<meta charset="UTF-8">'));
    assert.ok(
        html.includes(
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        ),
    );
    assert.ok(html.includes("<title>SDDMA</title>"));
});

test("contains all main navigation sections", () => {
    const html = getWebviewHtml();

    for (const section of [
        "settings",
        "tasks",
        "workflows",
        "build",
    ]) {
        assert.ok(
            html.includes(`data-section="${section}"`),
            `Navigation must contain ${section}`,
        );

        assert.ok(
            html.includes(`id="${section}"`),
            `Page must contain ${section} section`,
        );
    }
});

test("contains settings controls", () => {
    const html = getWebviewHtml();

    for (const id of [
        "commandSocketPath",
        "saveSettings",
        "connect",
        "connectionIndicator",
        "connectionStatus",
    ]) {
        assert.ok(
            html.includes(`id="${id}"`),
            `Settings control ${id} must exist`,
        );
    }
});

test("contains task controls", () => {
    const html = getWebviewHtml();

    for (const id of [
        "refreshTasks",
        "tasksList",
        "taskDetails",
        "selectedTaskName",
        "runTask",
    ]) {
        assert.ok(
            html.includes(`id="${id}"`),
            `Task control ${id} must exist`,
        );
    }
});

test("contains workflow controls", () => {
    const html = getWebviewHtml();

    for (const id of [
        "refreshWorkflows",
        "workflowsList",
        "workflowDetails",
        "selectedWorkflowName",
        "runWorkflow",
    ]) {
        assert.ok(
            html.includes(`id="${id}"`),
            `Workflow control ${id} must exist`,
        );
    }
});

test("contains all Task Builder controls", () => {
    const html = getWebviewHtml();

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
        assert.ok(
            html.includes(`id="${id}"`),
            `Task Builder control ${id} must exist`,
        );
    }
});

test("contains output and notification areas", () => {
    const html = getWebviewHtml();

    assert.ok(html.includes('id="logs"'));
    assert.ok(html.includes('id="notification"'));
});

test("initializes the VS Code API", () => {
    const html = getWebviewHtml();

    assert.ok(html.includes("const vscode = acquireVsCodeApi();"));
});

test("registers the ready message", () => {
    const html = getWebviewHtml();

    assert.ok(html.includes('post("ready")'));
});

test("uses the current Builder action contract", () => {
    const html = getWebviewHtml();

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
        assert.ok(
            html.includes(`"${action}"`)
                || html.includes(`'${action}'`),
            `Builder action ${action} must be supported`,
        );
    }
});

test("uses snake_case for Builder IPC payload fields", () => {
    const html = getWebviewHtml();

    assert.ok(
        html.includes("task_id: taskBuildId"),
        "Builder actions must send task_id",
    );

    assert.ok(
        html.includes("item_id: item.id"),
        "Item actions must send item_id",
    );
});

test("does not store Builder state outside the Webview", () => {
    const html = getWebviewHtml();

    assert.ok(
        html.includes(
            "// Engine is the source of truth for Build state.",
        ),
    );

    assert.ok(html.includes("let taskBuildState = null;"));
});

test("handles messages from the extension", () => {
    const html = getWebviewHtml();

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
        assert.ok(
            html.includes(`case "${messageType}"`),
            `Webview must handle ${messageType} messages`,
        );
    }
});

test("uses textContent for dynamically rendered content", () => {
    const html = getWebviewHtml();

    assert.ok(html.includes("node.textContent"));
    assert.ok(html.includes("body.textContent"));
    assert.ok(html.includes("name.textContent"));
    assert.ok(html.includes("logs.textContent"));
});

test("contains responsive Builder layout styles", () => {
    const html = getWebviewHtml();

    assert.ok(html.includes(".builder-layout"));
    assert.ok(html.includes("@media (min-width: 600px)"));
    assert.ok(
        html.includes(
            "grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr)",
        ),
    );
});

test("does not reference external scripts or stylesheets", () => {
    const html = getWebviewHtml();

    assert.doesNotMatch(html, /<script[^>]+src=/i);
    assert.doesNotMatch(html, /<link[^>]+stylesheet/i);
});
