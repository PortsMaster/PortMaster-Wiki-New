// Christmas background and logo hat (styles in assets/stylesheets/christmas.css).
// Shows through 31 December 2026 in the visitor's own time zone, then stays
// off by itself. To bring it back another year, change the date below.
if (new Date() < new Date(2027, 0, 1)) {
  document.documentElement.classList.add("christmas");
}
