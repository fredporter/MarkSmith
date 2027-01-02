# Verify USX and GridCore recipe previews

Use the [USX recipe Skill](../skills/usx-recipe/SKILL.md) for the task list
and the uCode Gridcore page skill (`uCode/skills/gridcore-page/SKILL.md`) for
Mode 1 and Mode 7. Copyable recipes live in
`frontend-vue/src/recipes/copy/`. uEngineering owns the two JSON fixtures, test orchestration
and review evidence. uCore renders the previews with its actual components
and tokens. uCode owns the GridCore compiler and navigation behavior.

Start the uCore frontend on port 5175 with its normal Vite entry point.
With WebKit installed for the uCore Playwright toolchain, run these checks
from the uEngineering checkout:

```sh
python3 ../uCore/scripts/check_content_contract.py \
  --root frontend-vue/src/recipes --root frontend-vue/src/surfaces/recipes
node scripts/verify_recipe_previews.cjs
```

The browser check verifies that the task fixture reaches the real USX
preview, all four tasks render, and the Rows control works at 390 and
1280 pixels in light and dark browser preferences. The content contract
checks token references and theme contrast.

The GridCore preview check verifies the compiled 40 × 25 buffer, its
eight-colour indices, the fixture text and the Fastext strip. For changes
to navigation, verify page jumps and the return from companion pages in
the actual uCode reader. Record the recipe ID, viewport, target page,
observed destination and any failed check on the Engineering card.

Run these commands before involving a model. If the output needs a
summary, pipe an approved excerpt of up to 8,000 characters into
`python3 engineering.py summarise-local`. It uses the active uCore
profile and its selected Ollama model through the uCore Skill API.
Failures return to the operator. For issues that need frontier review,
provide the selected Skill, fixture, focused diff and failing evidence.
Record which tier resolved the task on the round.
