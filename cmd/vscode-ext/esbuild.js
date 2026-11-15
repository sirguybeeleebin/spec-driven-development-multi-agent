
const esbuild = require("esbuild");

const watch = process.argv.includes("--watch");

const options = {
    entryPoints: ["src/extension.ts"],
    bundle: true,
    platform: "node",
    format: "cjs",
    target: "node18",
    outfile: "dist/extension.js",
    external: ["vscode"],
    sourcemap: true,
};

async function build() {
    if (watch) {
        const context = await esbuild.context(options);
        await context.watch();
        console.log("Watching for changes...");
        return;
    }

    await esbuild.build(options);
    console.log("Build completed");
}

build().catch((error) => {
    console.error(error);
    process.exit(1);
});
