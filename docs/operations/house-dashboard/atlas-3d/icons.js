const ICON = {
  thermometer: '<g stroke-width="2.2"><path d="M8 13V5a3 3 0 0 1 6 0v8a5 5 0 1 1-6 0ZM11 10v7M18 5h3m-3 4h2"/><circle cx="11" cy="17" r="1.9" fill="currentColor" stroke="none"/></g>',
  ajar: '<path stroke-width="2.2" d="M3 21h18M5 21V3h14v18M5 3l10 3v15M12 13v1"/>',
  unknown: '<path stroke-width="2.2" d="M7 8a5 5 0 1 1 8 4c-2 1.5-3 1.5-3 4M12 20v.3"/>',
  devices: '<g stroke-width="2.2"><rect x="2" y="3" width="8" height="8" rx="2"/><circle cx="18" cy="7" r="4"/><rect x="2" y="15" width="8" height="7" rx="3.5"/><rect x="14" y="15" width="8" height="7" rx="2"/></g>',
  person: '<circle cx="12" cy="8" r="3.6"/><path d="M5 20c.6-4 3.4-6 7-6s6.4 2 7 6"/>', parcel: '<path d="M4 8l8-4 8 4v8l-8 4-8-4zM4 8l8 4 8-4M12 12v8M8 6l8 4"/>', camera: '<path d="M3 7h12v10H3zM15 11l6-3v8l-6-3"/>', close: '<path d="M6 6l12 12M18 6L6 18"/>',
  unlocked: '<path d="M7 11V8a5 5 0 0 1 9.6-2M5 11h14v9H5z"/>', locked: '<path d="M7 11V8a5 5 0 0 1 10 0v3M5 11h14v9H5z"/>', door: '<path d="M6 21V3h12v18M4 21h16M14.5 12v1"/>',
  cover: '<path d="M4 20V9l8-5 8 5v11M7 12h10M7 15h10M7 18h10"/>', media: '<path d="M9 18V6l10-2v12M9 18a3 2 0 1 1-6 0 3 2 0 0 1 6 0zM19 16a3 2 0 1 1-6 0 3 2 0 0 1 6 0z"/>',
  tv: '<path d="M3 5h18v12H3zM8 21h8"/>', switch: '<path d="M5 9h11v6a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4zM16 10h2a2 2 0 0 1 0 5h-2M8 3v3M12 3v3"/>', robot: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2.5"/>',
  charge: '<path d="M13 3L6 13h5l-1 8 7-10h-5z"/>', heat: '<path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 1 1 2 1 2 0 0-2 0-4 1-6z"/>', power: '<path d="M12 3v8M7 6.5a7.5 7.5 0 1 0 10 0"/>',
};
export const svg = (name) => `<svg viewBox="0 0 24 24">${ICON[name]}</svg>`;
