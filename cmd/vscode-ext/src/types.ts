export type JsonObject = Record<string, unknown>;

export const Actors = {
    TASK: "task",
    WORKFLOW: "workflow",
    BUILDER: "builder",
} as const;

export const Actions = {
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
    SAVE: "save",
} as const;

export const ResponseTypes = {
    LOG: "LOG",
    ERROR: "ERROR",
    RESULT: "RESULT",
} as const;

export type Actor = typeof Actors[keyof typeof Actors];
export type Action = typeof Actions[keyof typeof Actions];

export interface IPCRequest {
    actor: Actor;
    action: Action;
    args: JsonObject;
}

export interface IPCResponse {
    type: string;
    data?: unknown;
    error?: string;
}

export interface WorkspaceItem {
    id: string;
    name: string;
}

export interface TaskBuildMessage {
    role: "user" | "assistant";
    content: string;
}

export interface TaskBuildVersion {
    version: number;
    messages: TaskBuildMessage[];
    [key: string]: unknown;
}

export interface TaskBuildItem {
    id: string;
    current_version: number;
    versions: TaskBuildVersion[];
    [key: string]: unknown;
}

export interface TaskBuildSection {
    items?: TaskBuildItem[];
    current_item_id?: string | null;
    approved?: boolean;
    [key: string]: unknown;
}

export interface TaskBuildState {
    task_id: string;
    sections: Record<string, TaskBuildSection>;
    [key: string]: unknown;
}