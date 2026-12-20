{
  "name": "Omarchy",
  "extends": "opencode",
  "{{ mode }}": {
    "page": "{{ background }}",
    "sidebar": "{{ dark_background }}",
    "raised": "{{ mix background foreground 6% }}",
    "text": "{{ foreground }}",
    "muted": "{{ mix foreground background 28% }}",
    "faint": "{{ mix foreground background 40% }}",
    "rule": "{{ mix background foreground 13% }}",
    "edge": "{{ mix background foreground 20% }}",
    "accent": "{{ accent }}",
    "hover": "{{ mix background foreground 8% }}",
    "selected": "{{ selection }}",
    "selection": "{{ selection }}",
    "list_cursor": "{{ mix background accent 22% }}",
    "cursor": "{{ mix background accent 22% }}"
  }
}
