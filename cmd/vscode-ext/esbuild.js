const esbuild = require("esbuild");

esbuild.build({
    entryPoints: ["src/main.ts"],
    bundle: true,
    outfile: "out/extension.js",
    external: ["vscode"],
    platform: "node",
    format: "cjs",
    target: "node18",
    sourcemap: true,
}).catch((error) => {
    console.error(error);
    process.exit(1);
});