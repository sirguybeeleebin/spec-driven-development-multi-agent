"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
exports.IPCClient = exports.IPCChannel = void 0;
const net = __importStar(require("net"));
class IPCChannel {
    socketPath;
    socket;
    buffer = "";
    messages = [];
    receivers = [];
    closed = false;
    channelError;
    constructor(socketPath) {
        this.socketPath = socketPath;
    }
    async connect() {
        if (this.socket && !this.closed) {
            return;
        }
        this.closed = false;
        this.channelError = undefined;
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
            this.rejectReceivers(this.channelError ?? new Error("IPC connection closed"));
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
            socket.write(JSON.stringify(message) + "\n", (error) => {
                if (error) {
                    reject(error);
                }
                else {
                    resolve();
                }
            });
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
        this.socket = undefined;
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
                }
                catch {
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
        }
        else {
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
}
exports.IPCChannel = IPCChannel;
class IPCClient {
    channel;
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
}
exports.IPCClient = IPCClient;
//# sourceMappingURL=ipc.js.map