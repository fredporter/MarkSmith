import { Announcer } from "../announcer/index.js";
import { validate } from "../util/validate.js";
export const Lifecycle = (Super = HTMLElement) => class Lifecycle extends Super {
    controller = new AbortController();
    constructor(...args) {
        super(...args);
    }
    safeListener(type, listener, target = document.body, options = {}) {
        target.addEventListener(type, listener, {
            ...options,
            signal: this.controller.signal,
        });
    }
    mount() { }
    connectedCallback() {
        // already aborted if the element has been moved or added back
        if (this.controller.signal.aborted) {
            this.controller = new AbortController();
        }
        const { signal } = this.controller;
        queueMicrotask(() => {
            // skip if the element was removed in the meantime
            if (!signal.aborted)
                this.mount();
        });
    }
    destroy() { }
    disconnectedCallback() {
        this.destroy();
        this.controller.abort();
    }
};
/**
 * By default, `trigger`s are selected via the `data-trigger` attribute.
 * Alternatively, you can set the `trigger` attribute to a CSS selector to
 * change the default selector from `[data-trigger]` to a selector of your
 * choosing. This can be useful if you have multiple elements within one another.
 *
 * Each element can have multiple `trigger`s.
 */
export const Trigger = (Super = HTMLElement) => class Trigger extends Super {
    constructor(...args) {
        super(...args);
    }
    get event() {
        return (this.getAttribute("event") ?? "click");
    }
    set event(value) {
        this.setAttribute("event", value);
    }
    triggers(instance = HTMLElement) {
        const triggers = this.querySelectorAll(this.getAttribute("trigger") ?? "[data-trigger]");
        for (const trigger of triggers)
            validate(trigger, instance);
        return triggers;
    }
    listener(listenerOrType, listenerOrOptions, optionsMaybe) {
        let type;
        let listener;
        let options;
        if (typeof listenerOrType === "function") {
            // (listener, options?)
            type = this.event;
            listener = listenerOrType;
            options = listenerOrOptions;
        }
        else {
            // (type, listener, options?)
            type = listenerOrType;
            listener = listenerOrOptions;
            options = optionsMaybe;
        }
        const signals = [];
        if (options?.signal)
            signals.push(options.signal);
        if ("controller" in this && this.controller instanceof AbortController) {
            // from `Lifecycle`
            signals.push(this.controller.signal);
        }
        const [signal] = signals;
        if (signal) {
            options = {
                ...options,
                // only use `any` if required, older browsers do not support it
                signal: signals.length > 1 ? AbortSignal.any(signals) : signal,
            };
        }
        for (const trigger of this.triggers()) {
            trigger.addEventListener(type, listener, options);
        }
    }
};
/**
 * By default, `content` is selected via the `data-content` attribute.
 * Alternatively, you can set the `trigger` to a CSS selector to change
 * the default selector from `[data-trigger]` to a selector of your choosing.
 * This can be useful if you have multiple elements within one another.
 *
 * Each element can only have one `content`.
 */
export const Content = (Super = HTMLElement) => class Content extends Super {
    constructor(...args) {
        super(...args);
    }
    content(instance = HTMLElement) {
        return validate(this.querySelector(this.getAttribute("content") ?? "[data-content]"), instance);
    }
    swap(revert = 800) {
        /** The swap element, used to hold the replacement contents. */
        const swapTarget = this.querySelector(this.getAttribute("swap") ?? "[data-swap]");
        if (swapTarget) {
            /** A copy of the content currently in `this.getContent()`. */
            const currentContent = this.content().childNodes;
            /**
             * The contents of the swap element, set based on whether the
             * swap is a `template` or not.
             */
            const placeholder = [];
            // Set the placeholder with the `swap` content, then replace the
            // swap content with the `currentContent`
            if (swapTarget instanceof HTMLTemplateElement) {
                // use `content` since it's a `template` element
                placeholder.push(swapTarget.content.cloneNode(true));
                swapTarget.content.replaceChildren(...currentContent);
            }
            else {
                // not a `template`, replace children directly
                placeholder.push(...swapTarget.childNodes);
                swapTarget.replaceChildren(...currentContent);
            }
            // finally, set the content to the contents of the placeholder
            this.content().replaceChildren(...placeholder);
            if (revert) {
                // wait and then run again to swap back
                setTimeout(() => this.swap(0), revert);
            }
        }
    }
};
export const Announce = (Super = HTMLElement) => class Announce extends Super {
    static announcer = Announcer.init();
    constructor(...args) {
        super(...args);
    }
    announce(message) {
        Announce.announcer.announce(message);
    }
};
