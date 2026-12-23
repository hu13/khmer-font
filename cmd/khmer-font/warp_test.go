package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestWarpTab(t *testing.T) {
	dir := filepath.Join(t.TempDir(), "warp")
	path := warpTabPath(dir)
	must(t, installWarpTab(dir))
	if _, err := os.Stat(dir); !os.IsNotExist(err) {
		t.Fatal("created a Warp folder without Warp")
	}
	must(t, os.Mkdir(dir, 0o755))
	must(t, installWarpTab(dir))
	must(t, installWarpTab(dir))
	if !strings.Contains(string(read(t, path)), `commands = ["khmer-font run"]`) {
		t.Fatal("missing Warp startup command")
	}
	must(t, removeWarpTab(dir))
	if _, err := os.Stat(path); !os.IsNotExist(err) {
		t.Fatal("installed tab left behind")
	}
	must(t, removeWarpTab(dir))

	custom := warpTab + "# user changes\n"
	must(t, os.WriteFile(path, []byte(custom), 0o600))
	must(t, installWarpTab(dir))
	must(t, removeWarpTab(dir))
	if string(read(t, path)) != custom {
		t.Fatal("modified the user's tab")
	}
}
