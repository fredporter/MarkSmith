// ovr 7.1.1 targets the latest Node LTS and uses Uint8Array base64
// (toBase64/fromBase64), which everland's Node 22 does not ship — the
// form-reject path crashes without it. This shim is the pilot's record
// of that gap: delete it when the estate's Node catches up.
// Import this module before importing ovr.

if (!Uint8Array.prototype.toBase64) {
  Uint8Array.prototype.toBase64 = function toBase64(opts = {}) {
    let b64 = Buffer.from(this).toString("base64");
    if (opts.alphabet === "base64url") {
      b64 = b64.replaceAll("+", "-").replaceAll("/", "_");
    }
    if (opts.omitPadding) b64 = b64.replace(/=+$/, "");
    return b64;
  };
}

if (!Uint8Array.fromBase64) {
  Uint8Array.fromBase64 = function fromBase64(text, opts = {}) {
    const normalised =
      opts.alphabet === "base64url"
        ? text.replaceAll("-", "+").replaceAll("_", "/")
        : text;
    return new Uint8Array(Buffer.from(normalised, "base64"));
  };
}
