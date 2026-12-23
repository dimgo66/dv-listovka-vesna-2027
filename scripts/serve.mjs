#!/usr/bin/env node
import { createServer } from "node:http";
import { createReadStream } from "node:fs";
import { stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const rootDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const requestedDir = process.argv.slice(2).find((value) => !value.startsWith("--")) || ".";
const baseDir = path.resolve(rootDir, requestedDir);
const publicDir = path.join(rootDir, "public");
const portArg = process.argv.find((value) => /^--port=\d+$/.test(value));
const port = Number(portArg ? portArg.split("=")[1] : process.env.PORT || 5173);

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".ico": "image/x-icon",
  ".ttf": "font/ttf",
  ".pdf": "application/pdf",
  ".txt": "text/plain; charset=utf-8",
};

function send(res, status, text) {
  res.writeHead(status, { "Content-Type": "text/plain; charset=utf-8" });
  res.end(text);
}

const server = createServer(async (req, res) => {
  try {
    const requestUrl = new URL(req.url || "/", "http://127.0.0.1");
    let pathname = decodeURIComponent(requestUrl.pathname);
    if (pathname.endsWith("/")) pathname += "index.html";
    let filePath = path.resolve(baseDir, "." + pathname);
    if (filePath !== baseDir && !filePath.startsWith(baseDir + path.sep)) {
      send(res, 403, "Forbidden");
      return;
    }
    let info = await stat(filePath).catch(() => null);
    if (info?.isDirectory()) {
      filePath = path.join(filePath, "index.html");
      info = await stat(filePath).catch(() => null);
    }
    // The dev server runs from the project root, while Vite normally maps
    // everything in public/ to the site root. Keep the same URLs here.
    if ((!info || !info.isFile()) && baseDir === rootDir) {
      const publicPath = path.resolve(publicDir, "." + pathname);
      if (publicPath === publicDir || publicPath.startsWith(publicDir + path.sep)) {
        const publicInfo = await stat(publicPath).catch(() => null);
        if (publicInfo?.isFile()) {
          filePath = publicPath;
          info = publicInfo;
        }
      }
    }
    if (!info?.isFile()) {
      const notFound = path.join(baseDir, "404.html");
      if (await stat(notFound).catch(() => null)) {
        res.writeHead(404, { "Content-Type": "text/html; charset=utf-8" });
        createReadStream(notFound).pipe(res);
        return;
      }
      send(res, 404, "Not found");
      return;
    }
    const ext = path.extname(filePath).toLowerCase();
    res.writeHead(200, {
      "Content-Type": MIME[ext] || "application/octet-stream",
      "Content-Length": info.size,
      "Cache-Control": ext === ".html" || ext === ".json" ? "no-cache" : "public, max-age=3600",
    });
    if (req.method === "HEAD") {
      res.end();
      return;
    }
    createReadStream(filePath).pipe(res);
  } catch (error) {
    console.error(error);
    send(res, 500, "Internal server error");
  }
});

server.listen(port, "127.0.0.1", () => {
  console.log(`Dolche Vita Spring 2027 → http://127.0.0.1:${port}`);
  console.log(`Serving: ${baseDir}`);
});
