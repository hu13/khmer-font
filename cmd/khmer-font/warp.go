package main

import (
	"os"
	"path/filepath"
	"runtime"
)

// Warp runs tab commands after shell initialization. Keep the tab available
// even with automatic joining off, like the Khmer profile in Windows Terminal.
const warpTab = `# Installed by khmer-font
name = "Khmer Terminal"

[[panes]]
id = "main"
type = "terminal"
commands = ["khmer-font run"]
`

func warpDir(home string) string {
	switch runtime.GOOS {
	case "darwin":
		return filepath.Join(home, ".warp")
	case "windows":
		base := os.Getenv("APPDATA")
		if base == "" {
			base = filepath.Join(home, "AppData", "Roaming")
		}
		return filepath.Join(base, "warp", "Warp", "data")
	default:
		base := os.Getenv("XDG_DATA_HOME")
		if !filepath.IsAbs(base) {
			base = filepath.Join(home, ".local", "share")
		}
		return filepath.Join(base, "warp-terminal")
	}
}

func warpTabPath(dir string) string {
	return filepath.Join(dir, "tab_configs", "khmer-terminal.toml")
}

func installWarpTab(dir string) error {
	if _, err := os.Stat(dir); err != nil {
		if os.IsNotExist(err) {
			return nil
		}
		return err
	}
	path := warpTabPath(dir)
	if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
		return err
	}
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o644)
	if os.IsExist(err) {
		return nil
	}
	if err != nil {
		return err
	}
	_, err = f.WriteString(warpTab)
	if closeErr := f.Close(); err == nil {
		err = closeErr
	}
	if err != nil {
		os.Remove(path)
	}
	return err
}

func removeWarpTab(dir string) error {
	path := warpTabPath(dir)
	info, err := os.Lstat(path)
	if os.IsNotExist(err) || err == nil && !info.Mode().IsRegular() {
		return nil
	}
	if err != nil {
		return err
	}
	data, err := os.ReadFile(path)
	if err != nil || string(data) != warpTab {
		return err
	}
	return os.Remove(path)
}
