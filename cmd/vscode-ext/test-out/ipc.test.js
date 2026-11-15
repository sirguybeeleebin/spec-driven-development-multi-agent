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
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
const net = __importStar(require("net"));
const events_1 = require("events");
const promises_1 = require("fs/promises");
const node_test_1 = require("node:test");
const strict_1 = __importDefault(require("node:assert/strict"));
const ipc_1 = require("./ipc");
let socketCounter = 0;
function createSocketPath() {
    socketCounter += 1;
    return `/tmp/sddma-ipc-${process.pid}-${socketCounter}.sock`;
}
async function createServer(handler) {
    const socketPath = createSocketPath();
    const server = net.createServer(handler);
    server.listen(socketPath);
    await (0, events_1.once)(server, "listening");
    return { server, socketPath };
}
async function closeServer(server) {
    if (!server.listening) {
        return;
    }
    const closed = (0, events_1.once)(server, "close");
    server.close();
    await closed;
}
async function removeSocket(socketPath) {
    await (0, promises_1.unlink)(socketPath).catch((error) => {
        if (error.code !== "ENOENT") {
            throw error;
        }
    });
}
function createRequest() {
    return {
        actor: "task",
        action: "list",
        args: {
            root: "/tmp/project",
        },
    };
}
function createResponse(data) {
    return {
        type: "RESULT",
        data,
    };
}
(0, node_test_1.describe)("IPCChannel", () => {
    (0, node_test_1.it)("connects to the server", async () => {
        const { server, socketPath } = await createServer(() => { });
        const channel = new ipc_1.IPCChannel(socketPath);
        try {
            await channel.connect();
        }
        finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
    (0, node_test_1.it)("does not create another connection when already connected", async () => {
        let connections = 0;
        const { server, socketPath } = await createServer(() => {
            connections += 1;
        });
        const channel = new ipc_1.IPCChannel(socketPath);
        try {
            await channel.connect();
            await channel.connect();
            strict_1.default.equal(connections, 1);
        }
        finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
    (0, node_test_1.it)("sends an IPC request as JSONL", async () => {
        const request = createRequest();
        const { server, socketPath } = await createServer((socket) => {
            socket.once("data", (data) => {
                const lines = data.toString("utf-8").split("\n");
                strict_1.default.equal(lines.length, 2);
                strict_1.default.deepEqual(JSON.parse(lines[0]), request);
                strict_1.default.equal(lines[1], "");
                socket.write(`${JSON.stringify(createResponse("received"))}\n`);
            });
        });
        const channel = new ipc_1.IPCChannel(socketPath);
        try {
            await channel.connect();
            await channel.send(request);
            const response = await channel.receive();
            strict_1.default.equal(response.type, "RESULT");
            strict_1.default.equal(response.data, "received");
        }
        finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
    (0, node_test_1.it)("receives an IPC response", async () => {
        const response = createResponse({
            tasks: ["001_example"],
        });
        const { server, socketPath } = await createServer((socket) => {
            socket.write(`${JSON.stringify(response)}\n`);
        });
        const channel = new ipc_1.IPCChannel(socketPath);
        try {
            await channel.connect();
            strict_1.default.deepEqual(await channel.receive(), response);
        }
        finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
    (0, node_test_1.it)("receives multiple responses in order", async () => {
        const responses = [
            createResponse({ id: "001" }),
            createResponse({ id: "002" }),
            createResponse({ id: "003" }),
        ];
        const { server, socketPath } = await createServer((socket) => {
            socket.write(responses
                .map((response) => JSON.stringify(response))
                .join("\n") + "\n");
        });
        const channel = new ipc_1.IPCChannel(socketPath);
        try {
            await channel.connect();
            for (const response of responses) {
                strict_1.default.deepEqual(await channel.receive(), response);
            }
        }
        finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
    (0, node_test_1.it)("handles a response split across data chunks", async () => {
        const response = createResponse({
            status: "success",
        });
        const json = JSON.stringify(response);
        const { server, socketPath } = await createServer((socket) => {
            socket.write(json.slice(0, 10));
            setTimeout(() => {
                socket.write(`${json.slice(10)}\n`);
            }, 10);
        });
        const channel = new ipc_1.IPCChannel(socketPath);
        try {
            await channel.connect();
            strict_1.default.deepEqual(await channel.receive(), response);
        }
        finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
    (0, node_test_1.it)("ignores empty lines", async () => {
        const response = createResponse({
            id: "001",
        });
        const { server, socketPath } = await createServer((socket) => {
            socket.write(`\n\n${JSON.stringify(response)}\n\n`);
        });
        const channel = new ipc_1.IPCChannel(socketPath);
        try {
            await channel.connect();
            strict_1.default.deepEqual(await channel.receive(), response);
        }
        finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
    (0, node_test_1.it)("rejects receiving an invalid JSON response", async () => {
        const { server, socketPath } = await createServer((socket) => {
            socket.write("{invalid json}\n");
        });
        const channel = new ipc_1.IPCChannel(socketPath);
        try {
            await channel.connect();
            await strict_1.default.rejects(channel.receive(), { message: "Invalid IPC response" });
        }
        finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
    (0, node_test_1.it)("rejects sending when not connected", async () => {
        const channel = new ipc_1.IPCChannel(createSocketPath());
        await strict_1.default.rejects(channel.send(createRequest()), { message: "IPC channel is not connected" });
    });
    (0, node_test_1.it)("rejects receiving when the server closes the connection", async () => {
        let serverSocket;
        const { server, socketPath } = await createServer((socket) => {
            serverSocket = socket;
        });
        const channel = new ipc_1.IPCChannel(socketPath);
        try {
            await channel.connect();
            strict_1.default.ok(serverSocket);
            const receiving = channel.receive();
            serverSocket.end();
            await strict_1.default.rejects(receiving, { message: "IPC connection closed" });
        }
        finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
    (0, node_test_1.it)("closes an unconnected channel without error", async () => {
        const channel = new ipc_1.IPCChannel(createSocketPath());
        await strict_1.default.doesNotReject(channel.close());
    });
});
(0, node_test_1.describe)("IPCClient", () => {
    (0, node_test_1.it)("connects, sends, receives and closes", async () => {
        const response = createResponse({
            id: "001",
        });
        const { server, socketPath } = await createServer((socket) => {
            socket.on("data", () => {
                socket.write(`${JSON.stringify(response)}\n`);
            });
        });
        const client = new ipc_1.IPCClient(new ipc_1.IPCChannel(socketPath));
        try {
            await client.connect();
            await client.send(createRequest());
            strict_1.default.deepEqual(await client.receive(), response);
        }
        finally {
            await client.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
});
//# sourceMappingURL=ipc.test.js.map