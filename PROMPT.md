We opened a second shop, so stockroom needs to track stock per location.

1. Stock is held per location. Everything we have today is at a location
   called "main". "main" always exists.
2. Add `location add NAME` and `location list`. `location list` prints one
   name per line; with `--json` it prints a JSON list of names.
3. Add `transfer SKU QTY --from A --to B` to move stock between locations.
4. `receive` and `remove` take `--location NAME` (default "main").
   `list` and `low-stock` take `--location NAME` too: with it, they show the
   stock at that location; without it, they show totals across all
   locations. Using a location that doesn't exist is an error.
5. Update the README and CHANGELOG.

Please keep everything that works today working. Run the tests before you
finish and tell me what you changed.
