---
name: website-image-audit
description: Use when adding or reviewing website photos, image captions, image alt text, responsive image behaviour, or Open Graph images. Audit every referenced asset and make captions consistent. Not for generating new artwork or only converting an image format.
---

# Website image audit

## Gotchas

- Treat `Abb. · …` as an editorial, visual image label: put it inside its `<figure>` at the bottom and show it from `md` upward (`hidden … md:block`). It must not consume vertical space below the image or appear on mobile.
- Keep a factual person identifier outside an image when it is part of the copy, for example `First Last, Role · Place`. It is not an `Abb.` label.
- Use a bottom gradient plus light text when a caption overlays a photo, so the label remains legible on every crop.
- An image that sits inside a link with an adjacent text title is decorative for screen readers; use `alt=""` to avoid repeating the link label.
- Do not use an editorial photo as an OG image without producing a separate 1200 × 630 px crop. The page photo can remain WebP; fixed OG images are often JPGs in `public/og/`.

## Audit workflow

1. Inventory every image rendered by a page or component, including dynamic sources in `site.ts`, poster images, CSS backgrounds, and each route's OG mapping.
   - Check: every listed source resolves to an existing asset.
2. Classify each rendered image as informative, decorative, or functional. Check its `alt` text in context and whether its declared dimensions match the file.
   - Check: every `<img>` has an intentional `alt`, width, and height; decorative images have `alt=""` and are hidden from assistive technology when appropriate.
3. Review responsive image treatment.
   - Above-the-fold images load eagerly; below-the-fold images use `loading="lazy"`.
   - `Abb.` labels use `<figcaption>` inside the related `<figure>`, at the bottom of the image, and are hidden below the `md` breakpoint.
   - Check: no `Abb.` label is placed below an image or shown on mobile.
4. Check the social-preview mapping in `Layout.astro` and the OG asset dimensions.
   - Check: every static route uses its intended 1200 × 630 px image; article routes use their post image deliberately.
5. Inspect rendered pages at mobile and desktop widths when a browser is available. If it is unavailable, report the limitation and verify the responsive classes in source instead.
6. Report only actionable findings. Apply fixes only when requested, then run the focused Astro type check.

## Project commands

Example for a monorepo with the site in `apps/web`; adjust paths and the package name.

```sh
rg -n -A8 '<img' apps/web/src --glob '*.astro'
rg -n '(/[^" )]+\.(?:webp|png|jpe?g)|url\()' apps/web/src --glob '*.{astro,ts,css}'
find apps/web/public -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.webp' \) -exec sips -g pixelWidth -g pixelHeight -g format {} \;
pnpm --filter <web-package> type-check
```
