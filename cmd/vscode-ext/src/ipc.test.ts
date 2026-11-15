import * as net from "net";
import { once } from "events";
import { unlink } from "fs/promises";
import { describe, it } from "node:test";
import assert from "node:assert/strict";

import { IPCChannel, IPCClient } from "./ipc";
import { IPCRequest, IPCResponse } from "./types";

let socketCounter = 0;

function createSocketPath(): string {
    socketCounter += 1;

    return `/tmp/sddma-ipc-${process.pid}-${socketCounter}.sock`;
}

async function createServer(
    handler: (socket: net.Socket) => void,
): Promise<{ server: net.Server; socketPath: string }> {
    const socketPath = createSocketPath();
    const server = net.createServer(handler);

    server.listen(socketPath);
    await once(server, "listening");

    return { server, socketPath };
}

async function closeServer(server: net.Server): Promise<void> {
    if (!server.listening) {
        return;
    }

    const closed = once(server, "close");

    server.close();

    await closed;
}

async function removeSocket(socketPath: string): Promise<void> {
    await unlink(socketPath).catch((error: NodeJS.ErrnoException) => {
        if (error.code !== "ENOENT") {
            throw error;
        }
    });
}

function createRequest(): IPCRequest {
    return {
        actor: "task",
        action: "list",
        args: {
            root: "/tmp/project",
        },
    };
}

function createResponse(data: unknown): IPCResponse {
    return {
        type: "RESULT",
        data,
    };
}

describe("IPCChannel", () => {
    it("connects to the server", async () => {
        const { server, socketPath } = await createServer(() => {});
        const channel = new IPCChannel(socketPath);

        try {
            await channel.connect();
        } finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });

    it("does not create another connection when already connected", async () => {
        let connections = 0;

        const { server, socketPath } = await createServer(() => {
            connections += 1;
        });

        const channel = new IPCChannel(socketPath);

        try {
            await channel.connect();
            await channel.connect();

            assert.equal(connections, 1);
        } finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });

    it("sends an IPC request as JSONL", async () => {
        const request = createRequest();

        const { server, socketPath } = await createServer((socket) => {
            socket.once("data", (data) => {
                const lines = data.toString("utf-8").split("\n");

                assert.equal(lines.length, 2);
                assert.deepEqual(
                    JSON.parse(lines[0]),
                    request,
                );
                assert.equal(lines[1], "");

                socket.write(
                    `${JSON.stringify(createResponse("received"))}\n`,
                );
            });
        });

        const channel = new IPCChannel(socketPath);

        try {
            await channel.connect();
            await channel.send(request);

            const response = await channel.receive();

            assert.equal(response.type, "RESULT");
            assert.equal(response.data, "received");
        } finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });

    it("receives an IPC response", async () => {
        const response = createResponse({
            tasks: ["001_example"],
        });

        const { server, socketPath } = await createServer((socket) => {
            socket.write(`${JSON.stringify(response)}\n`);
        });

        const channel = new IPCChannel(socketPath);

        try {
            await channel.connect();

            assert.deepEqual(
                await channel.receive(),
                response,
            );
        } finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });

    it("receives multiple responses in order", async () => {
        const responses = [
            createResponse({ id: "001" }),
            createResponse({ id: "002" }),
            createResponse({ id: "003" }),
        ];

        const { server, socketPath } = await createServer((socket) => {
            socket.write(
                responses
                    .map((response) => JSON.stringify(response))
                    .join("\n") + "\n",
            );
        });

        const channel = new IPCChannel(socketPath);

        try {
            await channel.connect();

            for (const response of responses) {
                assert.deepEqual(
                    await channel.receive(),
                    response,
                );
            }
        } finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });

    it("handles a response split across data chunks", async () => {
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

        const channel = new IPCChannel(socketPath);

        try {
            await channel.connect();

            assert.deepEqual(
                await channel.receive(),
                response,
            );
        } finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });

    it("ignores empty lines", async () => {
        const response = createResponse({
            id: "001",
        });

        const { server, socketPath } = await createServer((socket) => {
            socket.write(`\n\n${JSON.stringify(response)}\n\n`);
        });

        const channel = new IPCChannel(socketPath);

        try {
            await channel.connect();

            assert.deepEqual(
                await channel.receive(),
                response,
            );
        } finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });

    it("rejects receiving an invalid JSON response", async () => {
        const { server, socketPath } = await createServer((socket) => {
            socket.write("{invalid json}\n");
        });

        const channel = new IPCChannel(socketPath);

        try {
            await channel.connect();

            await assert.rejects(
                channel.receive(),
                { message: "Invalid IPC response" },
            );
        } finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });

    it("rejects sending when not connected", async () => {
        const channel = new IPCChannel(createSocketPath());

        await assert.rejects(
            channel.send(createRequest()),
            { message: "IPC channel is not connected" },
        );
    });

    it("rejects receiving when the server closes the connection", async () => {
        let serverSocket: net.Socket | undefined;

        const { server, socketPath } = await createServer((socket) => {
            serverSocket = socket;
        });

        const channel = new IPCChannel(socketPath);

        try {
            await channel.connect();

            assert.ok(serverSocket);

            const receiving = channel.receive();

            serverSocket.end();

            await assert.rejects(
                receiving,
                { message: "IPC connection closed" },
            );
        } finally {
            await channel.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });

    it("closes an unconnected channel without error", async () => {
        const channel = new IPCChannel(createSocketPath());

        await assert.doesNotReject(
            channel.close(),
        );
    });
});

describe("IPCClient", () => {
    it("connects, sends, receives and closes", async () => {
        const response = createResponse({
            id: "001",
        });

        const { server, socketPath } = await createServer((socket) => {
            socket.on("data", () => {
                socket.write(`${JSON.stringify(response)}\n`);
            });
        });

        const client = new IPCClient(
            new IPCChannel(socketPath),
        );

        try {
            await client.connect();
            await client.send(createRequest());

            assert.deepEqual(
                await client.receive(),
                response,
            );
        } finally {
            await client.close();
            await closeServer(server);
            await removeSocket(socketPath);
        }
    });
});