import * as vscode from "vscode";
import { SDDMAExtension } from "./sddma";

export function activate(context: vscode.ExtensionContext): void {
    const extension = new SDDMAExtension(context);
    extension.register();
}

export function deactivate(): void {}