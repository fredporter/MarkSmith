# Prose Markdown + UI Alerts Spec

Markdown rendering: Comark (@comark/vue) preferred, vue-markdown-wasm alternative. Clean prose HTML in article.
Alerts:
- Toast popup + slide-in temporary: @soft-toast/vue / vue-toastify-next / mosha-vue-toastify
- Slide-in persistent card/stack: duration Infinity, stacked layout, fan on hover
- Full page curtain: custom Vue component, full-screen overlay, markdown prose inside
Custom components/slots required so prose article embeds in toast/card/curtain.
USX Recipe styling applies to all.
