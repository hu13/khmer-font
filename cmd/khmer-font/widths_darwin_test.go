package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"testing"

	"khmer-font/internal/khmer"
)

// Exercise real process groups without launching Codex or contacting a service.
// Each read keeps the foreground job alive until the converter drew its output.
func TestCodexForegroundWidths(t *testing.T) {
	if os.Getenv("KHMER_FONT_TEST") == "redraw" {
		draw := func(label string) {
			fmt.Printf("\x1b[1;33mold text\x1b[0m\rភា\x1b[3Gសា\x1b[K %s\n", label)
			var input [1]byte
			_, err := os.Stdin.Read(input[:])
			must(t, err)
		}
		draw("launch")
		must(t, syscall.Kill(os.Getpid(), syscall.SIGSTOP))
		draw("resumed")
		return
	}
	home := t.TempDir()
	self, err := os.Executable()
	must(t, err)
	binary, err := os.ReadFile(self)
	must(t, err)
	must(t, os.WriteFile(filepath.Join(home, "codex"), binary, 0755))
	// The shell counts ភា as one column. Codex counts it as two.
	must(t, os.WriteFile(filepath.Join(home, ".zshrc"), []byte(`
KHMER_FONT_TEST=redraw "$HOME/codex" -test.run=^TestCodexForegroundWidths$
printf 'ភា\033[2Gសា shell-paused\n'
read -r answer
fg
printf 'ភា\033[2Gសា finished\n'
exit 0
`), 0600))
	t.Setenv("KHMER_FONT_TEST", "converter")
	t.Setenv("KHMER_FONT_WIDTHS", "")
	t.Setenv("TERM_PROGRAM", "rex")
	t.Setenv("TERM", "xterm-256color")
	t.Setenv("SHELL", "/bin/zsh")
	t.Setenv("ZDOTDIR", home)
	t.Setenv("HOME", home)
	c, err := startChild([]string{self, "run"}, 80, 24)
	must(t, err)
	defer c.Close()
	out, code := collectSession(t, c, map[string]string{"launch": "\r", "shell-paused": "\r", "resumed": "\r"})
	plain := khmer.Decode(out)
	for _, label := range []string{"launch", "shell-paused", "resumed", "finished"} {
		if code != 0 || !strings.Contains(plain, "ភាសា "+label) {
			t.Fatalf("missing %s (exit %d): %q", label, code, plain)
		}
	}
}
