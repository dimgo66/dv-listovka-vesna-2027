#!/usr/bin/env node
import { cp, mkdir, readdir, rm, stat } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const rootDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const distDir = path.join(rootDir, "dist");

const REQUIRED_FILES = [
  "index.html",
  "assets/styles.css",
  "assets/app.js",
  "src/data/catalog.json",
  "logo-dv.svg",
  "favicon.ico",
  "favicon.svg",
  "favicon-16x16.png",
  "favicon-32x32.png",
  "favicon-48x48.png",
  "favicon-192x192.png",
  "favicon-512x512.png",
  "apple-touch-icon.png",
  "site.webmanifest",
  "fonts/RobotoCondensed-Variable.ttf",
  "images/spring-wreath.svg",
  "images/spring-sprig.svg",
  "images/spring-background.svg",
  "images/products/228380-01.webp",
];

const STATIC_FILES = [
  "index.html",
  "404.html",
  "logo-dv.svg",
  "favicon.ico",
  "favicon.svg",
  "favicon-16x16.png",
  "favicon-32x32.png",
  "favicon-48x48.png",
  "favicon-192x192.png",
  "favicon-512x512.png",
  "apple-touch-icon.png",
  "site.webmanifest",
];

const STATIC_DIRS = ["assets", "src/data", "images", "fonts"];

async function countFiles(dir) {
  let count = 0;
  let bytes = 0;
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      const nested = await countFiles(full);
      count += nested.count;
      bytes += nested.bytes;
    } else {
      count += 1;
      bytes += (await stat(full)).size;
    }
  }
  return { count, bytes };
}

async function main() {
  await rm(distDir, { recursive: true, force: true });
  await mkdir(distDir, { recursive: true });
  for (const file of STATIC_FILES) {
    const src = path.join(rootDir, file);
    if (existsSync(src)) await cp(src, path.join(distDir, file));
  }
  for (const dir of STATIC_DIRS) {
    await cp(path.join(rootDir, dir), path.join(distDir, dir), { recursive: true });
  }
  const missing = REQUIRED_FILES.filter((name) => !existsSync(path.join(distDir, name)));
  if (missing.length) throw new Error(`В dist отсутствуют файлы: ${missing.join(", ")}`);
  const totals = await countFiles(distDir);
  console.log(
    `Готово: dist/ — ${totals.count} файлов, ${(totals.bytes / 1024 / 1024).toFixed(1)} МБ`,
  );
}

main().catch((error) => {
  console.error("Ошибка сборки:", error.message);
  process.exitCode = 1;
});
