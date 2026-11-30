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
  animate only after the edge is pinned.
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
- Keep the existing `prefers-reduced-motion` behavior. With reduced motion,
  the size change may be instant, but the pinned edge still stays still.

Record the edge the transition is anchored to and the control it protects.
Whether a control actually stays in place is verified with the
`control-anchor-stability` test in `verify-changes`.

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

- Pausing, stopping, or hiding automatically moving content may be required.
- Flash thresholds require separate review.
- Motion actuation needs a conventional input alternative.
- Carousels need user control, status, labels, and keyboard operation.
- Loading skeletons should not shimmer indefinitely when a static indicator
  can serve.
