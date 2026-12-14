import { build } from "esbuild";

await build({
  entryPoints: ["frontend/site.js", "frontend/site.css"],
  outdir: "static/dist",
  bundle: true,
  minify: true,
  target: "es2021",
  assetNames: "fonts/[name]",
  loader: { ".woff2": "file", ".woff": "file", ".ttf": "file" },
});
