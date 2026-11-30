# Motion rules

## Essential versus nonessential

Motion is essential only when removing it would fundamentally change the
information or operation and no equivalent presentation can preserve it.

Examples that may be essential:

- previewing an animation in an animation-authoring tool;
- showing the trajectory required by a task;
- a transition whose direction is the information being taught.

Most page reveals, parallax, decorative loops, and hover flourishes are
nonessential.

Essential motion may convey information that has no static equivalent. Record
why in the pattern's `essential_reason`; without it, information carried only
by motion is a hard failure. Removing such a pattern still removes its
information, so `remove` is a hard failure either way.

## Functional motion examples

### Input feedback

A pressed state confirms activation. An instant visual state may be sufficient;
large travel is rarely required.

### State change

A panel transition can explain where content came from. In reduced motion,
replace travel with an immediate or short opacity change when appropriate.

### Causality

Moving an item into a cart may connect action and result. Preserve the updated
cart count and status text statically.

### Progress

A progress indicator conveys ongoing work. Avoid indefinite animation as the
only status; expose status semantics and text.

## Height and layout transitions on interactive containers

When a container's height or layout animates while people operate controls on
it—a tabbed dialog switching panels, a filter bar above a result list, a
composer growing upward—the animation must not move the controls:

- Do not animate height or layout symmetrically from a centered axis when
  controls sit on an edge that would move. A centered container animates both
  edges, so the controls travel with every change.
- Anchor the transition to the edge next to the controls, so only the far edge
  moves. Pinning that edge is a layout fix owned by `review-components`;
  animate only after the edge is pinned. When `review-components` is not
  installed, pin the edge yourself—for example `top: max(1rem, 12dvh)` with
  `translate: -50% 0` in place of `top: 50%` with a `-50%` translate—or record
  the layout fix as a follow-up.
- Set `transform-origin` to the pinned edge—`top` for controls above the
  changing content, `bottom` for controls below it. A scale-based open or close
  animation then keeps that edge still. With the default centered origin, the
  edge and the controls next to it travel during the animation even when the
  settled layout is pinned.
- `transform-origin` holds only the container's own edge. Scaling the whole
  container still moves controls that sit away from that edge, in proportion
  to their distance from it. Do not animate a height change by scaling the
  whole container when controls must stay still; animate the growing region
  itself, for example its `height` or `clip-path`, or change the size
  instantly.
- Keep or define `prefers-reduced-motion` behavior. With reduced motion, the
  size change may be instant, but the pinned edge still stays still.

Record the edge the transition is anchored to in `anchored_edge` and the
control it protects in `protected_control`. Whether a control actually stays in
place is verified with the `control-anchor-stability` test in `verify-changes`.
When `verify-changes` is not installed, read the control's
`getBoundingClientRect()` before the change, on each animation frame during the
transition (for example with `requestAnimationFrame`; it includes transforms),
and after it settles, with normal and reduced-motion preferences; the control
passes only if no reading moves more than 1px. Reading only the settled layout
misses a centered `transform-origin` that moves the control while the animation
runs. When you cannot run the interface, record the check as a follow-up.

## Scroll

Native scrolling is user-controlled movement. Do not remap wheel, touch, or
keyboard input to forced slides or a different speed without an equivalent
path.

Scroll-triggered decoration should be removable. Content must not remain
invisible if scripts fail or motion is reduced.

## Reduced motion

Prefer a positive baseline:

```css
/* Essential state change works without motion. */
.component {
  opacity: 1;
}

@media (prefers-reduced-motion: no-preference) {
  .component[data-transitioning="true"] {
    transition: opacity 160ms ease;
  }
}
```

Do not rely only on a broad `transition: none !important` reset when an
alternative state or timing behavior is required.

## Additional checks

- Moving, blinking, or scrolling content that starts automatically, lasts
  more than five seconds, and is presented in parallel with other content needs
  a mechanism to pause, stop, or hide it, unless the movement is essential to
  the activity (WCAG 2.2.2, Level A). Autoplaying carousels, marquees, and
  looping background video are the usual cases.
- Flashing needs a flash analysis of the rendered content (WCAG 2.3.1,
  Level A); flashing that exceeds the criterion is a hard failure.
  `check-accessibility` owns the full accessibility audit.
- Motion actuation needs a conventional input alternative.
- Carousels need user control, status, labels, and keyboard operation.
- Loading skeletons should not shimmer indefinitely when a static indicator
  can serve.
