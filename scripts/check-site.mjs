#!/usr/bin/env node
import { existsSync } from "node:fs";
import { readFile, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const failures = [];
const check = (condition, message) => {
  if (!condition) failures.push(message);
};

const catalog = JSON.parse(
  await readFile(path.join(root, "src", "data", "catalog.json"), "utf8"),
);
const items = catalog.groups.flatMap((group) =>
  group.sections.flatMap((section) => section.items),
);

check(catalog.meta.totalCards === items.length, "meta.totalCards не совпадает с числом карточек");
check(catalog.meta.totalSkus === new Set(items.map((item) => item.sku)).size, "meta.totalSkus не совпадает");
check(
  catalog.meta.totalImages === items.reduce((sum, item) => sum + item.images.length, 0),
  "meta.totalImages не совпадает с числом изображений",
);
check(catalog.groups.length === catalog.meta.groups, "Число групп не совпадает с meta.groups");
check(catalog.groups.length === 9, "Ожидалось 9 групп каталога");
check(items.length === 104, "Ожидалось 104 карточки — по одной на артикул");
check(catalog.meta.totalImages === 143, "Ожидалось 143 изображения из прайса");
check(new Set(items.map((item) => item.id)).size === items.length, "Есть повторяющиеся id карточек");
check(new Set(items.map((item) => item.row)).size === 104, "Ожидались 104 уникальные строки прайса");

let fileCount = 0;
let bytes = 0;
for (const item of items) {
  check(Boolean(item.title && item.sku), `Пустые поля у ${item.id}`);
  check(!("variantLabel" in item) && !("fullTitle" in item), `Остались поля отдельных дизайнов у ${item.id}`);
  check(item.images?.length >= 1, `У ${item.id} нет иллюстраций`);
  check(!("pricePerPiece" in item) && !("pricePerBox" in item), `Цена попала в публичные данные ${item.id}`);
  for (const image of item.images) {
    for (const field of ["src", "src2x"]) {
      const rel = image[field].split("?")[0].replace(/^\//, "");
      const abs = path.join(root, rel);
      check(existsSync(abs), `Нет файла ${rel} для ${item.id}`);
      if (existsSync(abs)) {
        const info = await stat(abs);
        check(info.size > 100, `Пустой файл ${rel}`);
        fileCount += 1;
        bytes += info.size;
      }
    }
  }
}

for (const relative of [
  "index.html",
  "404.html",
  "assets/styles.css",
  "assets/app.js",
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
  "images/spring-wreath.svg",
  "images/spring-sprig.svg",
  "images/spring-background.svg",
  "fonts/RobotoCondensed-Variable.ttf",
  "images/og-spring-2027.jpg",
]) {
  check(existsSync(path.join(root, relative)), `Нет обязательного файла ${relative}`);
}

const html = await readFile(path.join(root, "index.html"), "utf8");
check(html.includes("Весенняя коллекция"), "В index.html нет названия весенней коллекции");
check(!html.includes("Новогод"), "В index.html осталось новогоднее название");
check(!html.includes("garlyanda"), "В index.html осталась новогодняя гирлянда");

const app = await readFile(path.join(root, "assets", "app.js"), "utf8");
check(app.includes("showModal"), "Лайтбокс не использует showModal");
check(app.includes("window.print"), "Кнопка печати не вызывает печать");
check(app.includes("updateVisibleState"), "Поиск не подключён");

const css = await readFile(path.join(root, "assets", "styles.css"), "utf8");
check(css.includes("@media print"), "Нет печатных стилей");
check(css.includes("prefers-reduced-motion"), "Нет режима уменьшенной анимации");
check(!css.includes("linear-gradient(135deg"), "В интерфейсе остался градиент из старой темы");

if (failures.length) {
  console.error("Проверка не пройдена:\n- " + failures.join("\n- "));
  process.exitCode = 1;
} else {
  console.log(
    `PASS: карточек — ${items.length}, артикулов — ${catalog.meta.totalSkus}, ` +
      `изображений — ${catalog.meta.totalImages}, групп — ${catalog.groups.length}, ` +
      `WebP-файлов — ${fileCount} (${(bytes / 1024 / 1024).toFixed(1)} МБ).`,
  );
}
