#!/usr/bin/env node
/**
 * CPU-local thumbnail renderer for 16:9 YouTube (1280x720) and 9:16 Reels/Shorts (1080x1920).
 * Uses HyperFrames' cached Headless Chrome + bundled fonts + Sharp for <2 MB JPG export.
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";
import sharp from "sharp";

const FORMAT_SPECS = {
  youtube: { width: 1280, height: 720 },
  reel: { width: 1080, height: 1920 },
};

const MAX_JPG_BYTES = 2 * 1024 * 1024;
const JPG_QUALITY_STEPS = [92, 86, 80, 72, 64];

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".htm": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".svg": "image/svg+xml",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
  ".ttf": "font/ttf",
  ".otf": "font/otf",
};

function parseArgs(argv) {
  const args = { format: "youtube" };
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === "--help" || token === "-h") {
      args.help = true;
      continue;
    }
    if (!token.startsWith("--")) {
      throw new Error(`Unexpected positional argument: ${token}`);
    }
    const key = token.slice(2);
    const val = argv[i + 1];
    if (!val || val.startsWith("--")) {
      throw new Error(`Missing value for flag --${key}`);
    }
    args[key] = val;
    i += 1;
  }
  return args;
}

function findChromeRecursive(dir) {
  if (!fs.existsSync(dir)) return null;
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  for (const entry of entries) {
    const full = path.join(dir, entry.name);
    if (entry.isFile() && (entry.name === "chrome-headless-shell.exe" || entry.name === "chrome.exe")) {
      return full;
    }
  }
  for (const entry of entries) {
    if (entry.isDirectory()) {
      const nested = findChromeRecursive(path.join(dir, entry.name));
      if (nested) return nested;
    }
  }
  return null;
}

function resolveChromePath() {
  if (process.env.HYPERFRAMES_CHROME_PATH && fs.existsSync(process.env.HYPERFRAMES_CHROME_PATH)) {
    return process.env.HYPERFRAMES_CHROME_PATH;
  }
  const cacheRoot = path.join(os.homedir(), ".cache", "hyperframes", "chrome");
  const cached = findChromeRecursive(cacheRoot);
  if (cached) return cached;

  const fallbacks = [
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  ];
  for (const candidate of fallbacks) {
    if (fs.existsSync(candidate)) return candidate;
  }
  throw new Error(
    `Could not locate Chrome or chrome-headless-shell.exe in ${cacheRoot} or standard install paths. Run "npx hyperframes browser ensure".`
  );
}

function resolveLocalAsset(pathname, htmlDir, fontsDir) {
  let baseDir = htmlDir;
  let relPath = pathname.replace(/^\/+/, "");
  if (pathname.startsWith("/__fonts__/")) {
    baseDir = fontsDir;
    relPath = pathname.slice("/__fonts__/".length);
  }

  const resolved = path.resolve(baseDir, relPath);
  if (!resolved.startsWith(path.resolve(baseDir))) {
    return { status: 403, body: Buffer.from("Forbidden"), contentType: "text/plain" };
  }
  if (!fs.existsSync(resolved) || fs.statSync(resolved).isDirectory()) {
    return { status: 404, body: Buffer.from(`Not found: ${pathname}`), contentType: "text/plain" };
  }

  const ext = path.extname(resolved).toLowerCase();
  const contentType = MIME_TYPES[ext] || "application/octet-stream";
  return { status: 200, body: fs.readFileSync(resolved), contentType };
}

async function installInProcessAssets(page, origin, htmlDir, fontsDir) {
  await page.setRequestInterception(true);
  page.on("request", (req) => {
    const reqUrl = req.url();
    if (reqUrl.startsWith("data:") || reqUrl.startsWith("blob:")) {
      return req.continue();
    }
    if (!reqUrl.startsWith(origin)) {
      return req.abort("blockedbyclient");
    }
    try {
      const parsed = new URL(reqUrl);
      const pathname = decodeURIComponent(parsed.pathname);
      const asset = resolveLocalAsset(pathname, htmlDir, fontsDir);
      return req.respond({
        status: asset.status,
        contentType: asset.contentType,
        headers: { "Cache-Control": "no-store" },
        body: asset.body,
      });
    } catch (err) {
      return req.respond({
        status: 500,
        contentType: "text/plain",
        body: Buffer.from(String(err)),
      });
    }
  });
}

function buildSafeGuideSvg(format) {
  if (format === "youtube") {
    return `
      <svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
        <rect x="64" y="36" width="1152" height="648" fill="none" stroke="#38BDF8" stroke-width="2" stroke-dasharray="10 8"/>
        <text x="74" y="60" fill="#38BDF8" font-family="monospace" font-size="16" font-weight="700">SAFE 5% OUTER MARGIN</text>
        <rect x="1090" y="635" width="190" height="85" fill="rgba(239,68,68,0.34)" stroke="#EF4444" stroke-width="2.5"/>
        <text x="1185" y="683" text-anchor="middle" fill="#FFFFFF" font-family="monospace" font-size="15" font-weight="700">YT DURATION</text>
      </svg>
    `;
  }

  return `
    <svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920">
      <rect x="0" y="0" width="1080" height="288" fill="rgba(239,68,68,0.30)"/>
      <line x1="0" y1="288" x2="1080" y2="288" stroke="#EF4444" stroke-width="2"/>
      <text x="32" y="268" fill="#FFFFFF" font-family="monospace" font-size="22" font-weight="700">TOP UI HAZARD (0..288px)</text>

      <rect x="0" y="1480" width="1080" height="440" fill="rgba(239,68,68,0.30)"/>
      <line x1="0" y1="1480" x2="1080" y2="1480" stroke="#EF4444" stroke-width="2"/>
      <text x="32" y="1520" fill="#FFFFFF" font-family="monospace" font-size="22" font-weight="700">BOTTOM CAPTION / UI HAZARD (1480..1920px)</text>

      <rect x="888" y="840" width="192" height="1080" fill="rgba(239,68,68,0.28)" stroke="#EF4444" stroke-width="2"/>
      <text x="984" y="1160" text-anchor="middle" fill="#FFFFFF" font-family="monospace" font-size="18" font-weight="700" transform="rotate(-90 984 1160)">ACTION RAIL</text>

      <rect x="0" y="285" width="1080" height="1350" fill="none" stroke="#FBBF24" stroke-width="2.5" stroke-dasharray="14 10"/>
      <text x="24" y="320" fill="#FBBF24" font-family="monospace" font-size="22" font-weight="700">IG 4:5 GRID (y=285..1635)</text>

      <rect x="0" y="420" width="1080" height="1080" fill="none" stroke="#22D3EE" stroke-width="3.5"/>
      <text x="24" y="456" fill="#22D3EE" font-family="monospace" font-size="24" font-weight="700">IG 1:1 PROFILE GRID (y=420..1500)</text>

      <rect x="110" y="420" width="860" height="1080" fill="none" stroke="#34D399" stroke-width="2.5" stroke-dasharray="8 8"/>
      <text x="126" y="1464" fill="#34D399" font-family="monospace" font-size="20" font-weight="700">SAFE CORE BOX (x=110..970, y=420..1500)</text>
    </svg>
  `;
}

async function encodeBoundedJpg(pngBuffer) {
  for (const quality of JPG_QUALITY_STEPS) {
    const jpgBuffer = await sharp(pngBuffer).jpeg({ quality, mozjpeg: true }).toBuffer();
    if (jpgBuffer.byteLength <= MAX_JPG_BYTES) {
      return { buffer: jpgBuffer, quality };
    }
  }
  const fallbackQuality = 55;
  const fallbackBuffer = await sharp(pngBuffer).jpeg({ quality: fallbackQuality, mozjpeg: true }).toBuffer();
  if (fallbackBuffer.byteLength > MAX_JPG_BYTES) {
    throw new Error(`Unable to compress JPG below 2 MB (got ${fallbackBuffer.byteLength} bytes at q=${fallbackQuality})`);
  }
  return { buffer: fallbackBuffer, quality: fallbackQuality };
}

function ensureParentDir(filePath) {
  fs.mkdirSync(path.dirname(path.resolve(filePath)), { recursive: true });
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    console.log(
      "Usage: node studio/render_thumbnail.mjs --html <file> --format <youtube|reel> --out-png <file> [--out-jpg <file>] [--safe-guide <file>]"
    );
    return;
  }

  if (!args.html || !args["out-png"]) {
    throw new Error("Both --html and --out-png are required.");
  }

  const format = (args.format || "youtube").toLowerCase();
  const dims = FORMAT_SPECS[format];
  if (!dims) {
    throw new Error(`Unsupported --format "${args.format}". Use "youtube" or "reel".`);
  }

  const htmlAbs = path.resolve(args.html);
  if (!fs.existsSync(htmlAbs)) {
    throw new Error(`HTML file not found: ${htmlAbs}`);
  }

  const __dirname = path.dirname(fileURLToPath(import.meta.url));
  const repoRoot = path.resolve(__dirname, "..");
  const fontsDir = path.join(
    repoRoot,
    "node_modules",
    "hyperframes",
    "dist",
    "skills",
    "hyperframes",
    "assets",
    "frame-presets",
    "code-editorial",
    "fonts"
  );

  const chromePath = resolveChromePath();
  const htmlDir = path.dirname(htmlAbs);
  const htmlFileName = path.basename(htmlAbs);
  const virtualOrigin = "http://127.0.0.1";
  let browser = null;

  try {
    // Use pipe transport and request interception to render completely offline with zero loopback sockets.
    browser = await puppeteer.launch({
      executablePath: chromePath,
      headless: true,
      pipe: true,
      args: [
        "--no-sandbox",
        "--disable-setuid-sandbox",
        "--no-zygote",
        "--disable-dev-shm-usage",
        "--font-render-hinting=none",
        "--force-color-profile=srgb",
      ],
    });

    const page = await browser.newPage();
    await installInProcessAssets(page, `${virtualOrigin}/`, htmlDir, fontsDir);
    await page.setViewport({ width: dims.width, height: dims.height, deviceScaleFactor: 1 });

    const pageErrors = [];
    page.on("pageerror", (err) => pageErrors.push(err.message));

    const targetUrl = `${virtualOrigin}/${encodeURIComponent(htmlFileName)}`;
    await page.goto(targetUrl, { waitUntil: "networkidle0", timeout: 30000 });

    await page.evaluate(async () => {
      await document.fonts.ready;
      const imageTasks = Array.from(document.images).map((img) => {
        if (img.complete) {
          return typeof img.decode === "function" ? img.decode().catch(() => {}) : Promise.resolve();
        }
        return new Promise((resolve) => {
          img.addEventListener("load", resolve, { once: true });
          img.addEventListener("error", resolve, { once: true });
        });
      });
      await Promise.all(imageTasks);
    });

    await new Promise((resolve) => setTimeout(resolve, 150));
    if (pageErrors.length > 0) {
      throw new Error(`Page error while rendering thumbnail: ${pageErrors.join("; ")}`);
    }

    const pngBuffer = await page.screenshot({ type: "png" });
    const outPngAbs = path.resolve(args["out-png"]);
    ensureParentDir(outPngAbs);
    fs.writeFileSync(outPngAbs, pngBuffer);

    const statusParts = [
      `PASS`,
      `${dims.width}x${dims.height}`,
      `PNG ${(pngBuffer.byteLength / 1024).toFixed(1)} KB`,
    ];

    if (args["out-jpg"]) {
      const { buffer: jpgBuffer, quality } = await encodeBoundedJpg(pngBuffer);
      const outJpgAbs = path.resolve(args["out-jpg"]);
      ensureParentDir(outJpgAbs);
      fs.writeFileSync(outJpgAbs, jpgBuffer);
      statusParts.push(`JPG ${(jpgBuffer.byteLength / 1024).toFixed(1)} KB (q=${quality})`);
    }

    if (args["safe-guide"]) {
      const guideSvg = buildSafeGuideSvg(format);
      await page.evaluate((svgMarkup) => {
        const wrapper = document.createElement("div");
        wrapper.id = "__safe_guide_overlay__";
        wrapper.style.position = "fixed";
        wrapper.style.inset = "0";
        wrapper.style.pointerEvents = "none";
        wrapper.style.zIndex = "999999";
        wrapper.innerHTML = svgMarkup;
        document.body.appendChild(wrapper);
      }, guideSvg);
      await new Promise((resolve) => setTimeout(resolve, 50));
      const guidePng = await page.screenshot({ type: "png" });
      const guideAbs = path.resolve(args["safe-guide"]);
      ensureParentDir(guideAbs);
      fs.writeFileSync(guideAbs, guidePng);
    }

    console.log(statusParts.join(" | "));
  } finally {
    if (browser) {
      await browser.close().catch(() => {});
    }
  }
}

main().catch((err) => {
  console.error(`FAIL | ${err.message}`);
  process.exit(1);
});
