import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

interface Manifest {
  readonly display: string;
  readonly start_url: string;
  readonly icons: { readonly src: string; readonly sizes: string }[];
}

describe("app screen", () => {
  it("shows a logo that exists in the published files", () => {
    expect(readFileSync("index.html", "utf-8")).toContain('src="/logo.webp"');
    expect(readFileSync("public/logo.webp").subarray(8, 12).toString("ascii")).toBe("WEBP");
  });
});

describe("install manifest", () => {
  const manifest = JSON.parse(readFileSync("public/manifest.webmanifest", "utf-8")) as Manifest;

  it("opens as a standalone app inside its own folder", () => {
    expect(manifest.display).toBe("standalone");
    expect(manifest.start_url).toBe("./");
  });

  it("lists icons that really have the stated sizes", () => {
    expect(manifest.icons.map((icon) => icon.sizes)).toEqual(["192x192", "512x512"]);
    for (const icon of manifest.icons) {
      const png: Buffer = readFileSync(`public/${icon.src}`);
      expect(`${png.readUInt32BE(16)}x${png.readUInt32BE(20)}`).toBe(icon.sizes);
    }
  });
});
