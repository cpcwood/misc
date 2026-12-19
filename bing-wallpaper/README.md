# Bing wallpaper

Sets the Bing image of the day as the GNOME desktop wallpaper, checking hourly. Images are saved to `~/Pictures/Bing` with a `.txt` caption alongside each, and only the latest 30 are kept.

Needs Ubuntu (or any GNOME desktop with systemd) and `python3`, which Ubuntu ships by default. No root access required.

## Install

```sh
git clone https://github.com/cpcwood/random-things.git ~/random-things
cd ~/random-things/bing-wallpaper

install -Dm755 daily-wallpaper.py ~/.local/bin/daily-wallpaper
install -Dm644 -t ~/.config/systemd/user daily-wallpaper.service daily-wallpaper.timer
systemctl --user daemon-reload
systemctl --user enable --now daily-wallpaper.timer
```

The timer first fires a minute after login, then every hour. To set the wallpaper straight away:

```sh
systemctl --user start daily-wallpaper.service
```

## Check it

```sh
systemctl --user list-timers daily-wallpaper.timer
journalctl --user -u daily-wallpaper.service
```

## Update

```sh
cd ~/random-things && git pull
```

Then rerun the two `install` lines and `systemctl --user daemon-reload`.

## Uninstall

```sh
systemctl --user disable --now daily-wallpaper.timer
rm ~/.local/bin/daily-wallpaper ~/.config/systemd/user/daily-wallpaper.{service,timer}
systemctl --user daemon-reload
```

## Settings

`MARKET`, `KEEP` and `DIR` at the top of `daily-wallpaper.py` set the Bing region, how many images to keep and where they are stored.
