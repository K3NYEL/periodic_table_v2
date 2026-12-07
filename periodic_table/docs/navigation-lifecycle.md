# Navigation and page lifecycle

## Ownership

`periodic_app._app()` is the composition root. It configures the Flet theme,
creates the persistent sidebar and content host, and registers lifecycle
callbacks.

`shell.navigation.NavigationController` owns route resolution and navigation
state:

- It creates route-specific page controls.
- It retains the Catalog view between visits.
- It consumes selected-element and selected-reaction handoffs exactly once
  when the Laboratory route is opened.
- It owns the default visibility state for the table properties panel.
- It updates the active sidebar route and the persistent shell view.

The sidebar, outer `ft.View`, and every route page control are persistent.
The navigation controller stores one instance per route, including Home, Table,
Laboratory, Settings, and Catalog. Returning to a route reattaches its existing
control tree instead of constructing a new page, preserving search text,
selected filters, entered values, simulation output, dialogs' underlying page
state, and other page-local state.

Catalog remains cached under the same general rule. It is not a special-case
cache anymore; all registered and placeholder routes use the same route cache.
Theme changes are applied to the active page immediately. Cached pages receive
the current theme when they are opened again.

The Settings option for the default properties-panel visibility also updates an
already-cached Table instance, so its visible state stays consistent with the
setting.
## Navigation handoffs

Opening an element from the table queues its atomic number before navigating
to `/laboratory`. Opening a catalog reaction queues its reaction ID, closes
the dialog, and navigates to the same route. The controller copies and clears
the queued value before applying it to the cached Laboratory instance. A reaction
handoff replaces the elemental mixture with that reaction's reactants; an element
handoff adds the element if it is not already selected. Revisiting the route does
not replay an old selection.

## Validation

Route and handoff behavior is covered by
`tests/test_sidebar_buttons.py`. Keep the controller as the single owner of
these transitions; page views should report user intent through callbacks
rather than mutate route state directly.
