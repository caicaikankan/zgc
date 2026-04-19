---
name: "frontend-design"
description: "Applies modern, tech-style UI polish. Invoke when user asks to beautify the app UI without changing functionality or the four-quadrant design."
---

# Frontend Design

Goals
- Apply a modern, tech-style visual design: gradients, glassmorphism, subtle depth.
- Keep functionality unchanged and preserve the four-quadrant layout for tasks.
- Avoid heavy dependencies; prefer pure HTML/CSS/JS.

Checklist
- Background: non-solid (gradient or image), subtle noise/pattern allowed.
- Header/Nav: sticky, translucent backdrop, subtle blur, shadow.
- Cards/Zones: rounded corners, soft shadows, hover/drag states.
- Typography: system-ui; consistent sizes, spacing scales.
- Colors: accessible contrast; primary accent (blue), neutrals (gray).

Implementation Notes
- Use CSS variables for colors and spacing.
- Use linear/radial gradients for background; avoid remote images when offline.
- Glassmorphism: backdrop-filter blur where supported; include solid fallback.
- Smooth transitions (hover, drag) without JS frameworks.

Output
- Update styles only; do not modify core behavior or endpoints.
- Keep four-quadrant page intact; enhance visuals and interactions.

Example Prompt
- “Apply a modern tech design to tasks.html and index.html: gradient background, glass header, card hover states, and consistent spacing. Do not change features.” 
