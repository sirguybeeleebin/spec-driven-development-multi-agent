CSS = """
/* ===============================================================
   One Monokai Pastel — application
   =============================================================== */

Screen {
    layout: vertical;
    background: #282923;
    color: #F5F3E8;
}

Header {
    height: 1;
    background: #22231E;
    color: #B8B5A5;
}

Footer {
    height: 1;
    background: #22231E;
    color: #B8B5A5;
}

/* Main layout */

#main-content {
    width: 100%;
    height: 1fr;
    min-height: 8;
    layout: horizontal;
    background: #282923;
}

#tree-panel {
    width: 28%;
    min-width: 22;
    height: 1fr;
    padding: 0 1;
    background: #24251F;
    border-right: solid #515044;
}

#workspace-panel {
    width: 1fr;
    min-width: 30;
    height: 1fr;
    padding: 0 1;
    background: #282923;
}

#assistant-panel {
    width: 32%;
    min-width: 28;
    height: 1fr;
    padding: 0 1;
    background: #24251F;
    border-left: solid #515044;
    layout: vertical;
}

.panel-heading {
    width: 100%;
    height: 2;
    padding: 0 1;
    background: #303128;
    color: #E9DFA6;
    text-style: bold;
    content-align: left middle;
}

/* Explorer */

#component-tree,
Tree {
    width: 100%;
    height: 1fr;
    background: #24251F;
    color: #E8E5D8;
    scrollbar-background: #24251F;
    scrollbar-color: #666353;
    scrollbar-color-hover: #A39B7C;
    scrollbar-color-active: #D8C98D;
}

Tree > .tree--cursor {
    background: #444438;
    color: #F1DFA0;
    text-style: bold;
}

Tree > .tree--highlight {
    color: #C5DDA0;
}

Tree > .tree--guides {
    color: #85816D;
}

/* Workspace */

#workspace {
    width: 100%;
    height: 1fr;
    background: #282923;
}

.workspace-view {
    width: 100%;
    height: 1fr;
    padding: 1 2;
    overflow-y: auto;
    overflow-x: auto;
    background: #282923;
    scrollbar-background: #282923;
    scrollbar-color: #666353;
    scrollbar-color-hover: #A39B7C;
    scrollbar-color-active: #D8C98D;
}

.workspace-heading {
    width: 100%;
    height: 3;
    align: left middle;
}

.workspace-heading .component-heading {
    width: 1fr;
    height: 3;
}

.workspace-placeholder {
    width: 100%;
    height: auto;
    padding: 2;
    color: #999582;
    text-align: center;
}

.component-heading {
    width: 100%;
    height: auto;
    padding: 1 0;
    color: #E9DFA6;
    text-style: bold;
}

.section-label {
    width: 100%;
    height: auto;
    padding: 1 0;
    color: #A9D9DF;
    text-style: bold;
}

.workspace-actions {
    width: 100%;
    height: auto;
    min-height: 3;
    margin-top: 1;
    padding: 1 0;
}

.workspace-actions Button {
    width: 16;
    min-width: 16;
    height: 3;
    margin-right: 1;
    padding: 0 2;
}

/* Back navigation */

Button.back-button {
    width: 12;
    min-width: 12;
    height: 3;
    margin-left: 1;
    background: #414238;
    color: #A9D9DF;
    border: round #777460;
}

Button.back-button:hover,
Button.back-button:focus {
    background: #555647;
    color: #D3EDF0;
    border: round #A9D9DF;
}

/* Component cards */

.component-card {
    width: 100%;
    height: auto;
    min-height: 4;
    margin-bottom: 1;
    padding: 1 2;
    background: #303128;
    border: round #565548;
}

.component-card:hover {
    background: #38392F;
    border: round #A49B79;
}

.component-card-title {
    width: 100%;
    height: auto;
    margin-bottom: 1;
    color: #A9D9DF;
    text-style: bold;
    text-align: left;
}

.component-card-detail {
    width: 100%;
    height: auto;
    color: #B5B1A0;
}

.component-card-actions {
    width: 100%;
    height: auto;
    min-height: 3;
    margin-top: 1;
}

.component-card-actions Button {
    width: 14;
    min-width: 14;
    height: 3;
    margin-right: 1;
    padding: 0 1;
}

/* Fields */

.field-container {
    width: 100%;
    height: auto;
    padding: 1 0;
}

.field-label {
    width: 100%;
    height: auto;
    padding-bottom: 1;
    color: #C5DDA0;
    text-style: bold;
}

.field-input {
    width: 100%;
    background: #22231E;
    color: #F5F3E8;
}

.field-text-input,
.field-select {
    height: 3;
}

.field-text-area {
    width: 100%;
    height: 8;
    min-height: 5;
}

Input,
TextArea,
Select {
    background: #22231E;
    color: #F5F3E8;
    border: round #666353;
}

Input:focus,
TextArea:focus,
Select:focus {
    border: round #D8C98D;
}

Input > .input--placeholder {
    color: #918D7A;
}

TextArea > .text-area--placeholder {
    color: #918D7A;
}

/* Assistant panel */

#assistant-context {
    width: 100%;
    height: 3;
    padding: 1;
    background: #34312F;
    color: #D0B7E8;
    border: round #71617E;
}

#assistant-history {
    width: 100%;
    height: 1fr;
    min-height: 5;
    margin-top: 1;
    padding: 1;
    background: #292A24;
    color: #F5F3E8;
    border: round #565548;
    overflow-y: auto;
}

#assistant-input {
    width: 100%;
    height: 5;
    min-height: 3;
    margin-top: 1;
    background: #22231E;
    color: #F5F3E8;
    border: round #71617E;
}

#assistant-input:focus {
    border: round #C9A9E8;
}

#assistant-actions {
    width: 100%;
    height: 3;
    margin-top: 1;
}

#assistant-actions Button {
    width: 1fr;
    min-width: 10;
    height: 3;
    margin-right: 1;
}

/* Assistant modal */

#chat-dialog {
    width: 80%;
    max-width: 100;
    height: 85%;
    padding: 1 2;
    background: #303128;
    border: round #88836C;
}

#chat-title {
    width: 100%;
    height: 3;
    padding: 1;
    background: #414238;
    color: #E9DFA6;
    text-style: bold;
}

#chat-current-value {
    width: 100%;
    height: 6;
    background: #22231E;
    border: round #666353;
}

#chat-history {
    width: 100%;
    height: 1fr;
    min-height: 5;
    margin-top: 1;
    padding: 1;
    background: #292A24;
    border: round #666353;
}

#chat-input-row {
    width: 100%;
    height: 3;
    margin-top: 1;
}

#chat-input {
    width: 1fr;
}

#chat-send {
    width: 16;
    min-width: 16;
    margin-left: 1;
}

#chat-action-row {
    width: 100%;
    height: 3;
    margin-top: 1;
}

#chat-action-row Button {
    width: 1fr;
    margin-right: 1;
}

/* Buttons */

Button {
    width: auto;
    min-width: 12;
    height: 3;
    padding: 0 2;
    background: #414238;
    color: #F5F3E8;
    border: round #777460;
    text-style: bold;
    content-align: center middle;
}

Button:hover {
    background: #555647;
    color: #F4E7B1;
    border: round #D0C18E;
}

Button:focus {
    background: #4C4D40;
    color: #F4E7B1;
    border: round #E5D59C;
    text-style: bold;
}

/* Press feedback */

Button.pressed {
    background: #292A24;
    color: #FFFFFF;
    border: round #C5B57E;
    text-style: bold;
}

Button:disabled {
    background: #303128;
    color: #777565;
    border: round #49483E;
}

/* Primary */

Button.-primary {
    background: #A9D9DF;
    color: #282923;
    border: round #D0EDF0;
}

Button.-primary:hover,
Button.-primary:focus {
    background: #C1E7EA;
    color: #22231E;
    border: round #E5F5F5;
}

Button.-primary.pressed {
    background: #80BFC8;
    color: #22231E;
    border: round #A9D9DF;
}

/* Success */

Button.-success {
    background: #C5DDA0;
    color: #282923;
    border: round #E0EEC7;
}

Button.-success:hover,
Button.-success:focus {
    background: #D9EABF;
    color: #22231E;
    border: round #EFF7DE;
}

Button.-success.pressed {
    background: #A8C67E;
    color: #22231E;
    border: round #C5DDA0;
}

/* Error */

Button.-error {
    background: #E9A1B3;
    color: #282923;
    border: round #F3C0CC;
}

Button.-error:hover,
Button.-error:focus {
    background: #F2B9C7;
    color: #22231E;
    border: round #F9D5DE;
}

Button.-error.pressed {
    background: #D68198;
    color: #22231E;
    border: round #E9A1B3;
}

/* Assistant button */

Button.assistant-button {
    width: 16;
    min-width: 16;
    max-width: 16;
    height: 3;
    background: #C9A9E8;
    color: #282923;
    border: round #E1CCF5;
    text-style: bold;
}

Button.assistant-button:hover,
Button.assistant-button:focus {
    background: #DCC5F2;
    color: #22231E;
    border: round #F0E4FA;
}

Button.assistant-button.pressed {
    background: #AE8BCF;
    color: #22231E;
    border: round #C9A9E8;
}

/* Component buttons */

.component-button {
    width: 100%;
    min-width: 12;
    height: 3;
    margin-bottom: 1;
    padding: 0 2;
    background: #38392F;
    color: #A9D9DF;
    border: round #666353;
    text-align: left;
}

.component-button:hover,
.component-button:focus {
    background: #48493D;
    color: #D3EDF0;
    border: round #A9D9DF;
}

.component-button.pressed {
    background: #292A24;
    color: #FFFFFF;
    border: round #A9D9DF;
}

/* Activity and logs */

#activity-panel {
    width: 100%;
    height: 9;
    min-height: 4;
    padding: 0 1;
    background: #24251F;
    border-top: solid #565548;
}

#logs {
    width: 100%;
    height: 1fr;
    background: #24251F;
    color: #B5B1A0;
    overflow-y: auto;
}

#activity-panel .panel-heading {
    color: #D0B7E8;
}

/* Status bar */

#status-bar {
    width: 100%;
    height: 1;
    padding: 0 1;
    background: #414238;
    color: #F5F3E8;
}

#status {
    width: 100%;
    height: 1;
    color: #F5F3E8;
}

/* Dialogs */

AddComponentDialog,
ConfirmDialog,
PreviewDialog,
Assistant {
    align: center middle;
    background: #1D1E19 85%;
}

#add-component-dialog,
#confirm-dialog,
#preview-dialog {
    width: 80%;
    max-width: 100;
    height: auto;
    max-height: 85%;
    padding: 1 2;
    background: #303128;
    border: round #88836C;
    overflow-y: auto;
}

.dialog-title {
    width: 100%;
    height: auto;
    padding-bottom: 1;
    color: #E9DFA6;
    text-style: bold;
}

.dialog-actions {
    width: 100%;
    height: auto;
    min-height: 3;
    margin-top: 1;
}

.dialog-actions Button {
    width: 16;
    min-width: 16;
    height: 3;
    margin-right: 1;
    padding: 0 2;
}

/* Preview */

#preview-content {
    width: 100%;
    height: 1fr;
    min-height: 10;
    padding: 1;
    background: #22231E;
    color: #F5F3E8;
    border: round #565548;
    overflow-y: auto;
}

/* Scrollbars */

ScrollBar {
    background: #24251F;
    color: #666353;
}

ScrollBar:hover {
    color: #A39B7C;
}
"""
