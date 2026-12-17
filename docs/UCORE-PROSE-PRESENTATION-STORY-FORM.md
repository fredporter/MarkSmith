# uCore Prose — Presentation View & Story Form Spec
Status Final. Story Form: continuous markdown, H2=new panel, H3 sub-section, thematic breaks per ignoreRules auto, slide wrappers stripped output-only, source never mutated.
Presentation View: fixed viewport, horizontal panels, no vertical scroll, overflow error/clip/shrink, Typeform nav progress/back.
Front matter uCore.view presentation, input story-form, panel splitOn/ignoreRules/stripSlideWrappers/overflow, nav style/showProgress/allowBack.
Fallback ladder native > headingDivider > rule synthesis render-layer > document warning.
Page break logic maps prose output to GridCore panels.
