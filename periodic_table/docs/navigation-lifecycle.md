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

The sidebar and outer `ft.View` are persistent. Home, Table, Laboratory, and
Settings controls are recreated when their routes are entered. Catalog is
cached because it owns an expensive integrated reaction catalog view. This is
intentional: page-local transient state is reset on re-entry, while the
Catalog view remains alive.

## Navigation handoffs

Opening an element from the table queues its atomic number before navigating
to `/laboratory`. Opening a catalog reaction queues its reaction ID, closes
the dialog, and navigates to the same route. The controller copies and clears
the queued value before constructing Laboratory, so revisiting the route does
not replay an old selection.

## Validation

Route and handoff behavior is covered by
`tests/test_sidebar_buttons.py`. Keep the controller as the single owner of
these transitions; page views should report user intent through callbacks
rather than mutate route state directly.
