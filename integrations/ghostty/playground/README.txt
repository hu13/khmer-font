Ghostty Khmer Zig  /  Local macOS playground  /  Apple silicon

Double-click Ghostty Khmer Zig.app. The first window opens mixed-khmer.txt.
Space advances, b goes back, / searches, and q opens a clean zsh shell.
Use Command + and Command - to zoom. Try resizing and selecting text.

To see raw terminal output from the first shell after q, run

    cat "$CORPUS"

To page through the text again, run

    less "$CORPUS"

The file alongside the app is editable. The first window uses the bundled
copy if the external file is absent. Quit the app with Command Q and reopen
to start over. New tabs open clean interactive zsh shells.

This experimental build opts into the native Zig implementation, natural Khmer placement
and automatic row height. It uses a separate bundle ID and bundled settings.
The normal Ghostty installation and shell startup files are unchanged.
The build is ad-hoc signed for local use and is not notarized.

Ghostty 3b9972e41e7644502d808d324c3ba61697d490cd
