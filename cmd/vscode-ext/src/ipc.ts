
import * as net from "net";

import { IPCRequest, IPCResponse } from "./types";

interface IPCReceiver {
    resolve: (message: IPCResponse) => void;
    reject: (error: Error) => void;
}

export class IPCChannel {
    private socket?: net.Socket;
    private buffer = "";
    private messages: IPCResponse[] = [];
    private receivers: IPCReceiver[] = [];
    private closed = false;
    private channelError?: Error;

    constructor(private readonly socketPath: string) {}

    async connect(): Promise<void> {
        if (this.socket && !this.closed) {
            return;
        }

        this.closed = false;
        this.channelError = undefined;
        this.buffer = "";
        this.messages = [];

        const socket = net.createConnection(this.socketPath);
        this.socket = socket;

        socket.on("data", (data: Buffer) => {
            this.buffer += data.toString("utf-8");
            this.processMessages();
        });

        socket.on("error", (error: Error) => {
            this.fail(error);
        });

        socket.on("close", () => {
            this.closed = true;
            this.rejectReceivers(
                this.channelError ?? new Error("IPC connection closed"),
            );
        });

        await new Promise<void>((resolve, reject) => {
            socket.once("connect", resolve);
            socket.once("error", reject);
        });
    }

    async send(message: IPCRequest): Promise<void> {
        if (!this.socket || this.closed) {
            throw new Error("IPC channel is not connected");
        }

        const socket = this.socket;

        await new Promise<void>((resolve, reject) => {
            socket.write(
                JSON.stringify(message) + "\n",
                (error?: Error | null) => {
                    if (error) {
                        reject(error);
                    } else {
                        resolve();
                    }
                },
            );
        });
    }

    async receive(): Promise<IPCResponse> {
        if (this.messages.length > 0) {
            return this.messages.shift()!;
        }

        if (this.channelError) {
            throw this.channelError;
        }

        if (this.closed) {
            throw new Error("IPC connection closed");
        }

        return new Promise<IPCResponse>((resolve, reject) => {
            this.receivers.push({ resolve, reject });
        });
    }

    async close(): Promise<void> {
        if (!this.socket) {
            return;
        }

        const socket = this.socket;
        this.socket = undefined;

        await new Promise<void>((resolve) => {
            if (socket.destroyed) {
                resolve();
                return;
            }

            socket.end(() => resolve());
        });
    }

    private processMessages(): void {
        let newlineIndex = this.buffer.indexOf("\n");

        while (newlineIndex !== -1) {
            const line = this.buffer.slice(0, newlineIndex);
            this.buffer = this.buffer.slice(newlineIndex + 1);

            if (line.trim()) {
                try {
                    this.dispatch(JSON.parse(line) as IPCResponse);
                } catch {
                    this.fail(new Error("Invalid IPC response"));
                    return;
                }
            }

            newlineIndex = this.buffer.indexOf("\n");
        }
    }

    private dispatch(message: IPCResponse): void {
        const receiver = this.receivers.shift();

        if (receiver) {
            receiver.resolve(message);
        } else {
            this.messages.push(message);
        }
    }

    private fail(error: Error): void {
        this.channelError = error;
        this.rejectReceivers(error);
    }

    private rejectReceivers(error: Error): void {
        for (const receiver of this.receivers) {
            receiver.reject(error);
        }

        this.receivers = [];
    }
}

export class IPCClient {
    constructor(private readonly channel: IPCChannel) {}

    async connect(): Promise<void> {
        await this.channel.connect();
    }

    async send(request: IPCRequest): Promise<void> {
        await this.channel.send(request);
    }

    async receive(): Promise<IPCResponse> {
        return this.channel.receive();
    }

    async close(): Promise<void> {
        await this.channel.close();
    }
}
