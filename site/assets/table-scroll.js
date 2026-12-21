// Skip tables in the tab order when every column already fits.
const tables = document.querySelectorAll("main table.table");
function updateFocus(table) {
  if (table.scrollWidth > table.clientWidth) {
    table.tabIndex = 0;
  } else {
    table.removeAttribute("tabindex");
  }
}

const observer = new ResizeObserver(entries => {
  for (const {target} of entries) updateFocus(target);
});
for (const table of tables) {
  updateFocus(table);
  observer.observe(table);
}
