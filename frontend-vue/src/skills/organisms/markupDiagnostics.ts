/**
 * Structured diagnostics for browser markup notes.
 *
 * A markup note is only useful if the person fixing the UI can tell what
 * Fred actually saw: which browser, at what viewport, on which element,
 * at what rendered size, and — for icon-font elements — whether the
 * ligature became a glyph or stayed visible as text (e.g. a large
 * "view_list" button instead of a small list icon).
 *
 * Schema v3 (2026-12-25): every note also carries the accessible name,
 * implicit/explicit role, nearest Vue component, the element stack at the
 * click point, the click offset inside the element (px and %), and an
 * automatic annotated viewport screenshot (SnapDOM DOM capture — no
 * permission prompt, works in Safari, markup box excluded). A failed
 * capture is recorded with its reason, never silently dropped.
 */
import { snapdom } from "@zumer/snapdom";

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


const IMPLICIT_ROLES: Record<string, string> = {
  a: "link", button: "button", nav: "navigation", main: "main",
  header: "banner", footer: "contentinfo", aside: "complementary",
  section: "region", article: "article", form: "form", table: "table",
  ul: "list", ol: "list", li: "listitem", img: "img", select: "combobox",
  textarea: "textbox", h1: "heading", h2: "heading", h3: "heading",
  h4: "heading", h5: "heading", h6: "heading",
};

export function implicitRole(element: Element): string | null {
  const explicit = element.getAttribute("role");
  if (explicit) return explicit;
  const tag = element.tagName.toLowerCase();
  if (tag === "input") {
    const type = (element.getAttribute("type") || "text").toLowerCase();
    if (type === "checkbox") return "checkbox";
    if (type === "radio") return "radio";
    if (type === "button" || type === "submit") return "button";
    return "textbox";
  }
  if (tag === "a" && !element.hasAttribute("href")) return null;
  if (tag === "section" && !element.hasAttribute("aria-label") &&
      !element.hasAttribute("aria-labelledby")) return null;
  return IMPLICIT_ROLES[tag] ?? null;
}

/** Accessible name, best-effort in accname order. */
export function accessibleName(element: Element): string | null {
  const labelledBy = element.getAttribute("aria-labelledby");
  if (labelledBy) {
    const text = labelledBy.split(/\s+/)
      .map((id) => document.getElementById(id)?.textContent ?? "")
      .join(" ");
    if (cleanText(text)) return cleanText(text, 200);
  }
  for (const attr of ["aria-label", "alt", "title", "placeholder"]) {
    const value = cleanText(element.getAttribute(attr), 200);
    if (value) return value;
  }
  const html = element as HTMLElement;
  if (html.id) {
    const label = document.querySelector(`label[for="${cssEscape(html.id)}"]`);
    const text = cleanText(label?.textContent, 200);
    if (text) return text;
  }
  const wrappingLabel = element.closest("label");
  if (wrappingLabel && wrappingLabel !== element) {
    const text = cleanText(wrappingLabel.textContent, 200);
    if (text) return text;
  }
  const role = implicitRole(element);
  if (role && ["button", "link", "tab", "heading", "menuitem", "option"].includes(role)) {
    const text = cleanText(html.innerText || element.textContent, 200);
    if (text) return text;
  }
  return null;
}

interface VueComponentLike {
  type?: { __name?: string; name?: string; __file?: string };
}

/** Nearest Vue component owning this element, if the runtime exposes it. */
export function componentName(element: Element): string | null {
  let current: Element | null = element;
  while (current) {
    const instance = (current as unknown as {
      __vueParentComponent?: VueComponentLike;
    }).__vueParentComponent;
    const type = instance?.type;
    if (type) {
      if (type.__name) return type.__name;
      if (type.name) return type.name;
      if (type.__file) return type.__file.split("/").pop() ?? null;
    }
    current = current.parentElement;
  }
  return null;
}

function pointStack(clientX: number, clientY: number): JsonValue {
  if (typeof document.elementsFromPoint !== "function") return [];
  return document.elementsFromPoint(clientX, clientY)
    .filter((el) => !el.closest(".markup-note"))
    .slice(0, 6)
    .map((el) => ({
      tag: el.tagName.toLowerCase(),
      id: el.id || null,
      classes: Array.from(el.classList).slice(0, MAX_CLASSES),
      role: implicitRole(el),
      accessibleName: accessibleName(el),
      component: componentName(el),
      selector: buildSelector(el),
      text: cleanText((el as HTMLElement).innerText || el.textContent, 120),
      rect: rectOf(el.getBoundingClientRect()),
    }));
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
    role: implicitRole(element),
    accessibleName: accessibleName(element),
    component: componentName(element),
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
      role: implicitRole(ancestor),
      accessibleName: accessibleName(ancestor),
      component: componentName(ancestor),
      text: cleanText(
        (ancestor as HTMLElement).innerText || ancestor.textContent, 120),
      selector: buildSelector(ancestor),
      rect: rectOf(ancestor.getBoundingClientRect()),
    });
    if (ancestor === document.body) break;
    ancestor = ancestor.parentElement;
  }

  const visual = window.visualViewport;
  const targetRect = target.getBoundingClientRect();
  const offsetX = event.clientX - targetRect.left;
  const offsetY = event.clientY - targetRect.top;
  return {
    schemaVersion: 3,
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
      offsetInElement: {
        x: round(offsetX),
        y: round(offsetY),
        xPercent: targetRect.width
          ? round((offsetX / targetRect.width) * 100) : null,
        yPercent: targetRect.height
          ? round((offsetY / targetRect.height) * 100) : null,
        inside: offsetX >= 0 && offsetY >= 0 &&
          offsetX <= targetRect.width && offsetY <= targetRect.height,
      },
    },
    pointStack: pointStack(event.clientX, event.clientY),
    element: elementSummary(target),
    ancestors,
    icons: iconDiagnostics(target),
    screenshot: {
      status: "capturing",
      path: null,
      note: "Automatic annotated viewport capture started at click time.",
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
  annotated?: boolean;
  method?: string;
}

export interface ScreenshotInput {
  clientX: number;
  clientY: number;
  rect: { x: number; y: number; width: number; height: number };
}

const MAX_SCREENSHOT_WIDTH = 1600;

/**
 * Automatic viewport screenshot at click time via SnapDOM DOM capture.
 * No permission prompt (unlike getDisplayMedia, which Safari re-asks on
 * every note), the markup box is excluded, and the shot is annotated with
 * an outline around the target element plus a marker at the click point.
 * Failure is returned, never thrown, so the note still saves and says why.
 */
export async function captureMarkupScreenshot(
  input: ScreenshotInput,
): Promise<ScreenshotResult> {
  const started = performance.now();
  try {
    const viewportWidth = Math.max(1, window.innerWidth);
    const scale = Math.min(1, MAX_SCREENSHOT_WIDTH / viewportWidth);
    const canvas = await snapdom.toCanvas(document.documentElement, {
      clip: "viewport",
      exclude: [".markup-note"],
      excludeMode: "hide",
      dpr: scale,
      backgroundColor: "#ffffff",
    });
    if (!canvas.width || !canvas.height) {
      return { status: "error", method: "snapdom",
        error: "capture produced an empty canvas" };
    }
    // Map viewport CSS pixels onto canvas pixels (dpr/scale may differ).
    const sx = canvas.width / viewportWidth;
    const sy = canvas.height / Math.max(1, window.innerHeight);
    const context = canvas.getContext("2d");
    let annotated = false;
    if (context) {
      const line = Math.max(2, Math.round(2 * sx));
      context.save();
      context.strokeStyle = "#e11d48";
      context.lineWidth = line;
      context.strokeRect(
        input.rect.x * sx, input.rect.y * sy,
        Math.max(1, input.rect.width * sx),
        Math.max(1, input.rect.height * sy),
      );
      const cx = input.clientX * sx;
      const cy = input.clientY * sy;
      const radius = Math.max(7, Math.round(9 * sx));
      context.beginPath();
      context.arc(cx, cy, radius, 0, Math.PI * 2);
      context.stroke();
      context.beginPath();
      context.moveTo(cx - radius * 1.7, cy);
      context.lineTo(cx + radius * 1.7, cy);
      context.moveTo(cx, cy - radius * 1.7);
      context.lineTo(cx, cy + radius * 1.7);
      context.stroke();
      context.fillStyle = "#e11d48";
      context.beginPath();
      context.arc(cx, cy, Math.max(2, line), 0, Math.PI * 2);
      context.fill();
      context.restore();
      annotated = true;
    }
    return {
      status: "captured",
      method: "snapdom",
      annotated,
      mimeType: "image/jpeg",
      width: canvas.width,
      height: canvas.height,
      dataUrl: canvas.toDataURL("image/jpeg", 0.82),
    };
  } catch (error) {
    return {
      status: "error",
      method: "snapdom",
      error: `${error instanceof Error
        ? `${error.name}: ${error.message}` : String(error)}` +
        ` (after ${Math.round(performance.now() - started)}ms)`,
    };
  }
}

/** Back-compat alias; capture is automatic now, never opt-in. */
export const captureScreenshot = captureMarkupScreenshot;
