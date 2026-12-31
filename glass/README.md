# BlueDesk offline interface

BlueDesk loads `src/bluedesk/ui/resources/overview.html` directly from its app
resources. Node.js is only needed to rebuild the interface. No web server, CDN
or network connection is required at runtime.

## Rebuild

Run these commands from this directory with Node.js 24 and npm 11.

```sh
npm ci --ignore-scripts
npm run check
npm run build
npm run verify
npm audit
```

Commit the generated HTML with any source changes. The build bundles React 19,
Tailwind CSS 4, icons and the WebGL controls. It inlines third-party notices,
hashes the only allowed script and disallows external network resources. The
native app sends data to `window.blueDeskUpdate` after the page signals readiness.
Keep device names and other runtime data out of the HTML and script.

## Upstream controls

The controls and their dependencies are copied verbatim from
[Liquid Glass UI at 64e8148](https://github.com/bilalgursen/liquid-glass/tree/64e81488d06060c6e5d3a4625a25d8fcf31afc0b/src/components/liquid-glass)
under its [MIT license](LICENSE.liquid-glass). The official registry and that
revision both use `@ui-sdk/core` and `@ui-sdk/react` at `0.1.0-beta.13`.
Customize the screen outside `src/components/liquid-glass` using component props
and classes. Both build and verify check the upstream file digests.
Verification also rebuilds in memory and compares the result to the checked-in HTML.

The overview uses `GlassSelect` for device types. Preferences and the two
inspector filters use `GlassMenu`. The device actions use `GlassDropdownMenu`.
On the Devices page, Qt sends the active filter's position and available
options to the same WebKit view as the toolbar. The view expands during the
popup and returns to toolbar height after the closing animation. The native
controls keep the selection, search text and log entries.

To check the copies against the original Git objects independently, use a
temporary upstream checkout.

```sh
upstream=$(mktemp -d)
git clone --filter=blob:none --no-checkout https://github.com/bilalgursen/liquid-glass.git "$upstream"
revision=64e81488d06060c6e5d3a4625a25d8fcf31afc0b
for file in src/components/liquid-glass/*; do
  git -C "$upstream" show "$revision:$file" | cmp "$file" - || exit 1
done
git -C "$upstream" show "$revision:LICENSE" | cmp LICENSE.liquid-glass -
```
