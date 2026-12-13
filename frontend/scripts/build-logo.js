const fs = require("fs");
const path = require("path");
const sharp = require("sharp");

const publicDir = path.join(__dirname, "..", "public");
const svg = fs.readFileSync(path.join(publicDir, "logo.svg"));

const targets = [
  ["logo.png", 512],
  ["icon-512.png", 512],
  ["icon-192.png", 192],
  ["apple-icon.png", 180],
];

(async () => {
  for (const [name, size] of targets) {
    await sharp(svg, { density: 512 })
      .resize(size, size, { fit: "contain", background: { r: 0, g: 0, b: 0, alpha: 0 } })
      .png({ compressionLevel: 9 })
      .toFile(path.join(publicDir, name));
    console.log(name, size);
  }
})();
