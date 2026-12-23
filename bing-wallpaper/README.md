# Bing wallpaper

Sets the Bing image of the day as the desktop wallpaper on Ubuntu (GNOME) or macOS, checking hourly. Images are saved to `~/Pictures/Bing` with a `.txt` caption alongside each, and only the latest 30 are kept. No root access required.

## Ubuntu

Needs Ubuntu (or any GNOME desktop with systemd) and `python3`, which Ubuntu ships by default.

### Install

```sh
git clone https://github.com/cpcwood/misc.git ~/misc
cd ~/misc/bing-wallpaper

install -Dm755 daily-wallpaper.py ~/.local/bin/daily-wallpaper
install -Dm644 -t ~/.config/systemd/user daily-wallpaper.service daily-wallpaper.timer
systemctl --user daemon-reload
systemctl --user enable --now daily-wallpaper.timer
```

The timer first fires a minute after login, then every hour. To set the wallpaper straight away:

```sh
systemctl --user start daily-wallpaper.service
```

### Check it

```sh
systemctl --user list-timers daily-wallpaper.timer
journalctl --user -u daily-wallpaper.service
```

### Update

```sh
cd ~/misc && git pull
```

Then rerun the two `install` lines and `systemctl --user daemon-reload`.

### Uninstall

```sh
systemctl --user disable --now daily-wallpaper.timer
rm ~/.local/bin/daily-wallpaper ~/.config/systemd/user/daily-wallpaper.{service,timer}
systemctl --user daemon-reload
```

## macOS

Needs `/usr/bin/python3`, which comes with the Xcode Command Line Tools. If `python3 --version` offers to install them, accept, or run `xcode-select --install`.

The wallpaper is set on every display and every Space. Other Spaces are updated by rewriting the wallpaper settings in `~/Library/Application Support/com.apple.wallpaper` and restarting `WallpaperAgent` whenever the image changes.

### Install

```sh
git clone https://github.com/cpcwood/misc.git ~/misc
cd ~/misc/bing-wallpaper

mkdir -p ~/.local/bin ~/Library/LaunchAgents
install -m755 daily-wallpaper.py ~/.local/bin/daily-wallpaper
install -m644 com.cpcwood.daily-wallpaper.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.cpcwood.daily-wallpaper.plist
```

The agent runs straight away, again at each login, and then every hour. To run it now:

```sh
launchctl kickstart gui/$(id -u)/com.cpcwood.daily-wallpaper
```

### Check it

```sh
launchctl print gui/$(id -u)/com.cpcwood.daily-wallpaper
cat ~/Library/Logs/daily-wallpaper.log
```

### Update

```sh
cd ~/misc && git pull
```

Then rerun the two `install` lines. If the plist changed, also run:

```sh
launchctl bootout gui/$(id -u)/com.cpcwood.daily-wallpaper
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.cpcwood.daily-wallpaper.plist
```

### Uninstall

```sh
launchctl bootout gui/$(id -u)/com.cpcwood.daily-wallpaper
rm ~/.local/bin/daily-wallpaper ~/Library/LaunchAgents/com.cpcwood.daily-wallpaper.plist ~/Library/Logs/daily-wallpaper.log
```

## Settings

`MARKET`, `KEEP` and `DIR` at the top of `daily-wallpaper.py` set the Bing region, how many images to keep and where they are stored.
