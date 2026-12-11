# OpenBoardView snap

The core24 recipe builds release 10.0.0 from upstream commit
`61ae70c2a15cd219ab74e3f8ddd0389ae370658a` and its pinned submodules. It uses
the GNOME extension and SDL2; version and source selection do not depend on Store
channel state. The grade remains stable, but this repository has no new publishing
workflow. Stable promotion remains manual.

CI builds and reviews the snap, installs it with strict confinement in a disposable
runner, then loads a synthetic board with two components and three nets. It checks
the successful-load window title, rendered board area, ten-second survival,
visible geometry changes when flipping the board, clean keyboard quit and reopening.
The fixture is original test data, not a vendor board file. Screenshots, application
logs, the result JSON and snap are retained together.

For an installed snap, run the test on an isolated X11 display with Openbox:

```sh
xvfb-run -a -s '-screen 0 1280x900x24 -ac' sh -c \
  'openbox & python3 scripts/installed-test.py -- snap run openboardview'
```

Dependencies for the test are Xvfb, Openbox, xdotool and Python Pillow. The test
uses the real user's session bus so snap-confine can create its systemd scope.
Do not wrap the installed-snap test in a private dbus-run-session bus. The test
does not validate every supported vendor format, PDF integration or hardware GPU.

The isolated X11 test verifies window focus before sending Ctrl+Q and holds each
key for 150 ms so the application can observe the chord across render frames.
Focus loss or an unclean exit fails the test; keys are released even if dispatch
fails. Run its input-boundary regressions with
`python3 -m unittest discover -s scripts -p 'test_*.py'` (also checked with `-O`).
