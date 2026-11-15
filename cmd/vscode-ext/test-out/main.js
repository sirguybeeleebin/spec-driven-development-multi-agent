"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.activate = activate;
exports.deactivate = deactivate;
const sddma_1 = require("./sddma");
function activate(context) {
    const extension = new sddma_1.SDDMAExtension(context);
    extension.register();
}
function deactivate() { }
//# sourceMappingURL=main.js.map