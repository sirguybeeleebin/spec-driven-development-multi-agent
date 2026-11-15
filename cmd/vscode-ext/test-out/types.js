"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.ResponseTypes = exports.Actions = exports.Actors = void 0;
exports.Actors = {
    TASK: "task",
    WORKFLOW: "workflow",
    BUILDER: "builder",
};
exports.Actions = {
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
};
exports.ResponseTypes = {
    LOG: "LOG",
    ERROR: "ERROR",
    RESULT: "RESULT",
};
//# sourceMappingURL=types.js.map