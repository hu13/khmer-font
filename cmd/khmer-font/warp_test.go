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

func TestWarpDirIsFile(t *testing.T) {
	dir := filepath.Join(t.TempDir(), "warp")
	must(t, os.WriteFile(dir, []byte("keep"), 0o600))
	if err := installWarpTab(dir); err == nil {
		t.Fatal("expected an error when the Warp folder is a file")
	}
	if string(read(t, dir)) != "keep" {
		t.Fatal("replaced the user's file")
	}
}

func TestUnreadableWarpTab(t *testing.T) {
	dir := t.TempDir()
	must(t, installWarpTab(dir))
	path := warpTabPath(dir)
	must(t, os.Chmod(path, 0))
	t.Cleanup(func() { must(t, os.Chmod(path, 0o600)) })
	if _, err := os.ReadFile(path); err == nil {
		t.Skip("this account can still read the tab")
	}
	if err := removeWarpTab(dir); !os.IsPermission(err) {
		t.Fatalf("expected a permission error, got %v", err)
	}
	if _, err := os.Stat(path); err != nil {
		t.Fatalf("unreadable tab should be kept: %v", err)
	}
}
