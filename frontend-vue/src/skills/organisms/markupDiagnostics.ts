/**
 * Structured diagnostics for browser markup notes.
 *
 * A markup note is only useful if the person fixing the UI can tell what
 * Fred actually saw: which browser, at what viewport, on which element,
 * at what rendered size, and — for icon-font elements — whether the
 * ligature became a glyph or stayed visible as text (e.g. a large
 * "view_list" button instead of a small list icon).
 */

export type JsonValue =
  | string
  | number
  | boolean
  | null
  | JsonValue[]
  | { [key: string]: JsonValue };

export interface IconAssessment {
  rendering: "glyph" | "text-fallback" | "unknown";
  evidence: string[];
}

const MAX_TEXT = 300;
const MAX_CLASSES = 24;

function round(value: number): number {
  return Math.round(value * 100) / 100;
}

function cleanText(value: string | null | undefined, max = MAX_TEXT): string {
  return (value ?? "").replace(/\s+/g, " ").trim().slice(0, max);
}

function rectOf(rect: DOMRect): { [key: string]: JsonValue } {
  return {
    x: round(rect.x),
    y: round(rect.y),
    width: round(rect.width),
    height: round(rect.height),
    top: round(rect.top),
    right: round(rect.right),
    bottom: round(rect.bottom),
    left: round(rect.left),
  };
}

function cssEscape(value: string): string {
  if (typeof CSS !== "undefined" && typeof CSS.escape === "function") {
    return CSS.escape(value);
  }
  return value.replace(/([^a-zA-Z0-9_-])/g, "\\$1");
}

/** A stable-enough selector path for the pointed-at element. */
export function buildSelector(element: Element): string {
  const parts: string[] = [];
  let current: Element | null = element;

  while (current && current !== document.documentElement && parts.length < 8) {
    const tag = current.tagName.toLowerCase();
    if (current.id) {
      parts.unshift(`${tag}#${cssEscape(current.id)}`);
      break;
    }
    const classes = Array.from(current.classList)
      .slice(0, 4)
      .map((name) => `.${cssEscape(name)}`)
      .join("");
    let part = `${tag}${classes}`;
    const parent: Element | null = current.parentElement;
    if (parent) {
      const sameTag = Array.from(parent.children).filter(
        (child) => child.tagName === current!.tagName,
      );
      if (sameTag.length > 1) {
        part += `:nth-of-type(${sameTag.indexOf(current) + 1})`;
      }
    }
    parts.unshift(part);
    if (tag === "body") break;
    current = parent;
  }
  return parts.join(" > ");
}

const COMPUTED_STYLE_KEYS = [
  "display",
  "position",
  "visibility",
  "opacity",
  "fontFamily",
  "fontSize",
  "fontWeight",
  "fontStyle",
  "lineHeight",
  "letterSpacing",
  "color",
  "backgroundColor",
  "width",
  "height",
  "padding",
  "margin",
  "border",
  "borderRadius",
  "overflow",
  "cursor",
  "pointerEvents",
  "zIndex",
  "flexDirection",
  "alignItems",
  "justifyContent",
  "gap",
] as const;

function computedStyles(element: Element): { [key: string]: JsonValue } {
  const style = getComputedStyle(element);
  const out: { [key: string]: JsonValue } = {};
  for (const key of COMPUTED_STYLE_KEYS) out[key] = style[key];
  out.font = style.font;
  const before = getComputedStyle(element, "::before");
  out.pseudoBefore = {
    content: before.content,
    fontFamily: before.fontFamily,
    fontSize: before.fontSize,
  };
  return out;
}

function elementSummary(element: Element): { [key: string]: JsonValue } {
  const html = element as HTMLElement;
  const attributes: { [key: string]: JsonValue } = {};
  for (const name of [
    "role",
    "type",
    "title",
    "aria-label",
    "aria-pressed",
    "aria-expanded",
    "aria-hidden",
    "href",
    "disabled",
  ]) {
    const value = element.getAttribute(name);
    if (value !== null) attributes[name] = value.slice(0, 200);
  }
  return {
    tag: element.tagName.toLowerCase(),
    id: element.id || null,
    classes: Array.from(element.classList).slice(0, MAX_CLASSES),
    selector: buildSelector(element),
    attributes,
    text: cleanText(html.innerText || element.textContent),
    rect: rectOf(element.getBoundingClientRect()),
    offset: {
      width: html.offsetWidth ?? null,
      height: html.offsetHeight ?? null,
      left: html.offsetLeft ?? null,
      top: html.offsetTop ?? null,
    },
    scroll: {
      width: html.scrollWidth ?? null,
      height: html.scrollHeight ?? null,
      left: html.scrollLeft ?? null,
      top: html.scrollTop ?? null,
    },
    computedStyle: computedStyles(element),
  };
}

/** Actual rendered bounds of the first text node (glyph vs ligature text). */
function textRangeRect(element: Element): DOMRect | null {
  const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  let node = walker.nextNode();
  while (node && !(node.textContent ?? "").trim()) node = walker.nextNode();
  if (!node) return null;
  const range = document.createRange();
  range.selectNodeContents(node);
  const rect = range.getBoundingClientRect();
  return rect.width || rect.height ? rect : null;
}

/**
 * Decide whether an icon-font element rendered as a glyph or fell back to
 * visible ligature text. Width relative to font size is the tell: a glyph
 * is roughly one em wide, "view_list" as text is several ems wide.
 */
export function assessIconRendering(input: {
  text: string;
  classes: string[];
  fontFamily: string;
  fontSizePx: number;
  renderedTextWidth: number | null;
  fontCheck: boolean | null;
}): IconAssessment {
  const evidence: string[] = [];
  const ligatureLike = /^[a-z][a-z0-9_]*$/.test(input.text);
  const materialClass = input.classes.some((name) =>
    name.includes("material-symbols"),
  );
  const materialFont = /material symbols/i.test(input.fontFamily);
  const ratio =
    input.renderedTextWidth !== null && input.fontSizePx > 0
      ? input.renderedTextWidth / input.fontSizePx
      : null;

  if (ligatureLike) evidence.push(`text "${input.text}" is ligature-shaped`);
  if (materialClass) evidence.push("has a material-symbols class");
  if (materialFont) evidence.push("computed font-family is Material Symbols");
  else evidence.push(`computed font-family is not Material Symbols: ${input.fontFamily}`);
  if (input.fontCheck === true) evidence.push("document.fonts.check passed for Material Symbols Outlined");
  if (input.fontCheck === false) evidence.push("document.fonts.check failed for Material Symbols Outlined");
  if (ratio !== null) {
    evidence.push(
      `rendered text width is ${round(ratio)}x the ${round(input.fontSizePx)}px font size`,
    );
  }

  if (!ligatureLike && !materialClass && !materialFont) {
    return { rendering: "unknown", evidence };
  }
  if (ratio !== null && ratio > 2) return { rendering: "text-fallback", evidence };
  if (input.fontCheck === false && ligatureLike && ratio !== null && ratio > 1.6) {
    return { rendering: "text-fallback", evidence };
  }
  if ((materialClass || materialFont) && ratio !== null && ratio <= 1.6) {
    return { rendering: "glyph", evidence };
  }
  return { rendering: "unknown", evidence };
}

function iconDiagnostics(target: Element): JsonValue {
  const interactiveRoot =
    target.closest("button, a, [role='button'], [role='tab']") ?? target;
  const candidates = new Set<Element>();
  const selector =
    ".material-symbols-outlined, .material-symbols-rounded, .material-symbols-sharp, .u-icon, .u-icon__glyph, [class*='icon']";
  if (target.matches(selector)) candidates.add(target);
  const closestIcon = target.closest(selector);
  if (closestIcon) candidates.add(closestIcon);
  interactiveRoot.querySelectorAll(selector).forEach((el) => candidates.add(el));
  if (interactiveRoot.matches(selector)) candidates.add(interactiveRoot);

  return Array.from(candidates)
    .slice(0, 4)
    .map((element) => {
      const style = getComputedStyle(element);
      const fontSizePx = parseFloat(style.fontSize) || 0;
      const text = cleanText(element.textContent, 80);
      const rangeRect = textRangeRect(element);
      let fontCheck: boolean | null = null;
      try {
        fontCheck = document.fonts.check(
          `${fontSizePx || 16}px "Material Symbols Outlined"`,
          text || "view_list",
        );
      } catch {
        fontCheck = null;
      }
      const assessment = assessIconRendering({
        text,
        classes: Array.from(element.classList),
        fontFamily: style.fontFamily,
        fontSizePx,
        renderedTextWidth: rangeRect?.width ?? null,
        fontCheck,
      });
      return {
        text,
        tag: element.tagName.toLowerCase(),
        classes: Array.from(element.classList).slice(0, MAX_CLASSES),
        selector: buildSelector(element),
        elementRect: rectOf(element.getBoundingClientRect()),
        renderedTextRect: rangeRect ? rectOf(rangeRect) : null,
        computedFont: {
          fontFamily: style.fontFamily,
          fontSize: style.fontSize,
          fontWeight: style.fontWeight,
          lineHeight: style.lineHeight,
          fontVariationSettings: style.fontVariationSettings,
        },
        fontCheckMaterialSymbolsOutlined: fontCheck,
        fontsStatus: document.fonts.status,
        rendering: assessment.rendering,
        evidence: assessment.evidence,
      };
    });
}

interface UserAgentDataLike {
  brands?: Array<{ brand: string; version: string }>;
  mobile?: boolean;
  platform?: string;
  getHighEntropyValues?: (hints: string[]) => Promise<Record<string, unknown>>;
}

async function browserDiagnostics(): Promise<{ [key: string]: JsonValue }> {
  const nav = navigator as Navigator & { userAgentData?: UserAgentDataLike };
  const data = nav.userAgentData;
  let highEntropy: { [key: string]: JsonValue } | null = null;
  if (data?.getHighEntropyValues) {
    try {
      const values = await Promise.race([
        data.getHighEntropyValues([
          "architecture",
          "bitness",
          "model",
          "platformVersion",
          "uaFullVersion",
          "fullVersionList",
        ]),
        new Promise<Record<string, unknown>>((resolve) =>
          setTimeout(() => resolve({}), 500),
        ),
      ]);
      highEntropy = JSON.parse(JSON.stringify(values)) as {
        [key: string]: JsonValue;
      };
    } catch {
      highEntropy = null;
    }
  }
  return {
    userAgent: navigator.userAgent,
    vendor: navigator.vendor || null,
    language: navigator.language,
    languages: Array.from(navigator.languages ?? []),
    platform: navigator.platform || null,
    userAgentData: data
      ? {
          brands: (data.brands ?? []).map((brand) => ({
            brand: brand.brand,
            version: brand.version,
          })),
          mobile: data.mobile ?? null,
          platform: data.platform ?? null,
          highEntropy,
        }
      : null,
    hardwareConcurrency: navigator.hardwareConcurrency ?? null,
    maxTouchPoints: navigator.maxTouchPoints ?? null,
    devicePixelRatio: window.devicePixelRatio,
    online: navigator.onLine,
    cookieEnabled: navigator.cookieEnabled,
  };
}

export async function captureMarkupDiagnostics(
  event: MouseEvent,
): Promise<{ [key: string]: JsonValue }> {
  const target =
    event.target instanceof Element ? event.target : document.body;
  const ancestors: JsonValue[] = [];
  let ancestor = target.parentElement;
  while (ancestor && ancestors.length < 6) {
    ancestors.push({
      tag: ancestor.tagName.toLowerCase(),
      id: ancestor.id || null,
      classes: Array.from(ancestor.classList).slice(0, MAX_CLASSES),
      selector: buildSelector(ancestor),
      rect: rectOf(ancestor.getBoundingClientRect()),
    });
    if (ancestor === document.body) break;
    ancestor = ancestor.parentElement;
  }

  const visual = window.visualViewport;
  return {
    schemaVersion: 2,
    capturedAt: new Date().toISOString(),
    route: location.pathname + location.search + location.hash,
    url: location.href,
    title: document.title,
    referrer: document.referrer || null,
    browser: await browserDiagnostics(),
    viewport: {
      innerWidth: window.innerWidth,
      innerHeight: window.innerHeight,
      outerWidth: window.outerWidth,
      outerHeight: window.outerHeight,
      scrollX: round(window.scrollX),
      scrollY: round(window.scrollY),
      visualViewport: visual
        ? {
            width: round(visual.width),
            height: round(visual.height),
            scale: visual.scale,
            offsetLeft: round(visual.offsetLeft),
            offsetTop: round(visual.offsetTop),
          }
        : null,
      documentClientWidth: document.documentElement.clientWidth,
      documentClientHeight: document.documentElement.clientHeight,
      documentScrollWidth: document.documentElement.scrollWidth,
      documentScrollHeight: document.documentElement.scrollHeight,
    },
    screen: {
      width: window.screen.width,
      height: window.screen.height,
      availWidth: window.screen.availWidth,
      availHeight: window.screen.availHeight,
      colorDepth: window.screen.colorDepth,
      orientation: window.screen.orientation?.type ?? null,
    },
    click: {
      clientX: round(event.clientX),
      clientY: round(event.clientY),
      pageX: round(event.pageX),
      pageY: round(event.pageY),
      screenX: round(event.screenX),
      screenY: round(event.screenY),
      button: event.button,
      altKey: event.altKey,
      metaKey: event.metaKey,
      ctrlKey: event.ctrlKey,
      shiftKey: event.shiftKey,
    },
    element: elementSummary(target),
    ancestors,
    icons: iconDiagnostics(target),
    screenshot: {
      status: "not-requested",
      path: null,
      note: "Opt in with the screenshot checkbox; browsers require permission for a real capture.",
    },
  };
}

export interface ScreenshotResult {
  status: "captured" | "unavailable" | "error";
  mimeType?: string;
  width?: number;
  height?: number;
  dataUrl?: string;
  error?: string;
}

/**
 * Real screenshot via getDisplayMedia. Explicit opt-in only: the browser
 * asks Fred to choose what to share, and the stream is stopped immediately
 * after one frame is grabbed.
 */
export async function captureScreenshot(): Promise<ScreenshotResult> {
  const mediaDevices = navigator.mediaDevices as
    | (MediaDevices & {
        getDisplayMedia?: (options?: DisplayMediaStreamOptions) => Promise<MediaStream>;
      })
    | undefined;
  if (!mediaDevices?.getDisplayMedia) {
    return {
      status: "unavailable",
      error: "getDisplayMedia is not available in this browser",
    };
  }
  let stream: MediaStream | null = null;
  try {
    stream = await mediaDevices.getDisplayMedia({
      video: { displaySurface: "browser" } as MediaTrackConstraints,
      audio: false,
    });
    const video = document.createElement("video");
    video.srcObject = stream;
    video.muted = true;
    await video.play();
    await new Promise<void>((resolve) => {
      if (video.readyState >= 2) resolve();
      else video.addEventListener("loadeddata", () => resolve(), { once: true });
    });
    const scale = Math.min(1, 1600 / Math.max(1, video.videoWidth));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(video.videoWidth * scale));
    canvas.height = Math.max(1, Math.round(video.videoHeight * scale));
    const context = canvas.getContext("2d");
    if (!context) return { status: "error", error: "canvas 2d context unavailable" };
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    return {
      status: "captured",
      mimeType: "image/jpeg",
      width: canvas.width,
      height: canvas.height,
      dataUrl: canvas.toDataURL("image/jpeg", 0.82),
    };
  } catch (error) {
    return {
      status: "error",
      error: error instanceof Error ? `${error.name}: ${error.message}` : String(error),
    };
  } finally {
    stream?.getTracks().forEach((track) => track.stop());
  }
}
